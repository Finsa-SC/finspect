
from datetime import datetime

import psutil
from rich.console import Console
from rich.text import Text

console = Console()


def format_bytes(value):
    if value is None:
        return "-"

    size = float(value)

    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(size) < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024

    return f"{size:.1f} PiB"


def get_field(value, key, default=None):
    if isinstance(value, dict):
        return value.get(key, default)

    return getattr(value, key, default)


def format_started(timestamp):
    if timestamp is None:
        return "-"

    return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")


def format_endpoint(ip, port):
    if not ip:
        return "-"

    # IPv6 addresses need brackets when displaying a port.
    if ":" in ip and not ip.startswith("["):
        return f"[{ip}]:{port}"

    return f"{ip}:{port}"


def print_section(title):
    console.print(f"\n[bold cyan]{title}[/bold cyan]")


def print_item(label, value):
    line = Text()
    line.append(f"  {label}: ", style="bold")
    line.append(str(value))
    console.print(line)


def get_process_name(process):
    if process is None:
        return "-"

    try:
        return f"{process.name()} ({process.pid})"
    except psutil.Error:
        return f"PID {process.pid}"


def render_process(identity, execution, relationships):
    print_section("PROCESS")

    pid = identity.get("pid", "-")
    name = identity.get("name", "-")
    status = identity.get("status", "-")
    username = identity.get("username", "-")

    console.print(
        f"  [bold]{name} ({pid})[/bold] · {status} · {username}"
    )

    parent = relationships.get("parent")
    if parent is not None:
        print_item("Parent", get_process_name(parent))
    elif identity.get("ppid") is not None:
        print_item("Parent PID", identity["ppid"])

    print_item("Executable", execution.get("exe") or "-")
    print_item("Command", " ".join(execution.get("cmdline") or []) or "-")
    print_item("Working directory", execution.get("cwd") or "-")
    print_item("Started", format_started(identity.get("create_time")))


def render_resources(data):
    print_section("RESOURCE")

    memory_info = data.get("memory_info")
    io = data.get("io")

    rss = get_field(memory_info, "rss")
    memory_percent = data.get("memory")
    cpu_percent = data.get("cpu")

    cpu = f"{cpu_percent:.1f}%" if cpu_percent is not None else "-"
    memory = (
        f"{format_bytes(rss)} ({memory_percent:.1f}%)"
        if rss is not None and memory_percent is not None
        else "-"
    )

    print_item("CPU", cpu)
    print_item("Memory", memory)
    print_item("Threads", data.get("num_threads", "-"))
    print_item("File descriptors", data.get("fds", "-"))

    read_bytes = get_field(io, "read_bytes")
    write_bytes = get_field(io, "write_bytes")

    if read_bytes is not None or write_bytes is not None:
        print_item(
            "I/O",
            f"Read {format_bytes(read_bytes)} · "
            f"Written {format_bytes(write_bytes)}",
        )


def render_network(data):
    connections = data.get("net_connections", [])

    if not connections:
        return

    listening = [
        conn for conn in connections
        if conn.get("status") == "LISTEN"
    ]

    established = [
        conn for conn in connections
        if conn.get("status") == "ESTABLISHED"
    ]

    print_section("NETWORK")

    if listening:
        console.print("  [bold]Listening ports[/bold]")

        for conn in listening:
            local = format_endpoint(
                conn.get("local_address"),
                conn.get("local_port"),
            )
            console.print(f"    {local}")

    if established:
        console.print("  [bold]Established connections[/bold]")

        for conn in established:
            local = format_endpoint(
                conn.get("local_address"),
                conn.get("local_port"),
            )
            remote = format_endpoint(
                conn.get("remote_address"),
                conn.get("remote_port"),
            )
            console.print(f"    {local} -> {remote}")

    other_count = len(connections) - len(listening) - len(established)
    if other_count > 0:
        print_item("Other connections", other_count)

def render_parents(data, limit=5):
    parent = data.get("parent")
    parents = data.get("parents", [])
    children = data.get("children", [])

    if not parent and not parents and not children:
        return

    print_section("PROCESS TREE")

    if parent:
        print_item("Parent", get_process_name(parent))

    if parents:
        console.print("  [bold]Ancestors[/bold]")

        for proc in parents[:limit]:
            console.print(f"    └─ {get_process_name(proc)}")

        remaining = len(parents) - limit
        if remaining > 0:
            console.print(f"    [dim]+{remaining} more[/dim]")

    if children:
        console.print(f"  [bold]Children ({len(children)})[/bold]")

        for proc in children[:limit]:
            console.print(f"    └─ {get_process_name(proc)}")

        remaining = len(children) - limit
        if remaining > 0:
            console.print(f"    [dim]+{remaining} more[/dim]")

    print_item("Status", data.get("is_running", "-"))

def render_terminal(data, pid=None):
    console.print(
        f"[bold cyan]FinSpect[/bold cyan] · PID {pid or '-'}"
    )

    identity = data.get("identity", {})
    execution = data.get("execution", {})
    resources = data.get("resource", {})
    network = data.get("network", {})
    parents = data.get("parent", {})

    if identity or execution:
        render_process(identity, execution, parents)

    if resources:
        render_resources(resources)

    if network:
        render_network(network)

    if parents:
        render_parents(parents)

    errors = data.get("_errors", {})
    if errors:
        print_section("WARNINGS")

        for category, error in errors.items():
            console.print(f"  [yellow]{category}: {error}[/yellow]")