from datetime import datetime

import io, shutil, sys, psutil
from rich.console import Console
from rich.text import Text
from rich.style import Style

console = Console()

# Deep Ocean palette
COLORS = {
    "app": Style(color="#38BDF8", bold=True),
    "section": Style(color="#22D3EE", bold=True),
    "key": Style(color="#7DD3FC", bold=True),
    "muted": Style(color="#64748B"),
    "warning": Style(color="yellow"),
}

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
    console.print(
        f"\n{title}",
        style=COLORS["section"],
    )


def print_item(label, value):
    line = Text()
    line.append(f"  {label}: ", style=COLORS["key"])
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

    uids = identity.get("uids")
    gids = identity.get("gids")
    if uids:
        print_item(
            "User",
            f"{uids.real} (EUID: {uids.effective}, SUID: {uids.saved})"
        )
    if gids:
        print_item(
            "Group",
            f"{gids.real} (EGID: {gids.effective}, SGID: {gids.saved})"
        )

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
    cpu = data.get("cpu")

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


## Files
def render_files_surface(data, depth: str = "surface"):
    print_section("FILE DESCRIPTORS")

    total = data.get("num_fds", 0)
    summary = data.get("summary", {})
    unreadable = data.get("unreadable", 0)

    labels = {
        "regular": "Regular files",
        "file": "Files",
        "socket": "Sockets",
        "pipe": "Pipes",
        "anon_inode": "Anonymous inodes",
        "directory": "Directories",
        "character_device": "Character devices",
        "block_device": "Block devices",
        "other": "Other",
    }

    classified = sum(summary.values())

    print_item("Total", total)

    for fd_type, count in sorted(summary.items()):
        label = labels.get(
            fd_type,
            fd_type.replace("_", " ").capitalize(),
        )
        print_item(label, count)

    if depth != "surface":
        print_item("Classified", classified)
        print_item("Unreadable", unreadable)

    accounted = classified + unreadable

    if accounted != total:
        console.print(
            f"  Accounting mismatch: {accounted}/{total}",
            style=COLORS["warning"],
        )

def render_files_deep(data):
    print_section("FILE DESCRIPTORS")

    descriptors = data.get("descriptors", [])

    print_item("Total", data.get("num_fds", len(descriptors)))

    if not descriptors:
        console.print("  [dim]No file descriptors found[/dim]")
        return

    for descriptor in descriptors:
        fd = descriptor.get("fd", "?")
        fd_type = descriptor.get("type", "Unknown")

        console.print(f"\n  [bold]FD {fd}[/bold]")

        print_item("Type", fd_type)
        print_item("Target", descriptor.get("target", "-"))
        print_item("Access", descriptor.get("access", "-"))

def render_files(data, depth="surface"):
    if depth == "surface":
        render_files_surface(data)
    elif depth == "deep":
        render_files_deep(data)


def render_network(data):
    if not data:
        return

    connections = data.get("net_connections", [])

    print_section("NETWORK")

    namespace = data.get("namespace")
    print_item("Network Namespace", namespace or "-")

    if not connections:
        console.print("  [dim]No network connections found[/dim]")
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

    console.print(f"  Network Namespace: {data.get('namespace')}")

    if listening:
        console.print("  Listening ports", style=COLORS["key"])

        for conn in listening:
            protocol = get_protocol(conn)
            local = format_endpoint(
                conn.get("local_address"),
                conn.get("local_port"),
            )
            console.print(f"    [{protocol}] {local}")

    if established:
        console.print(
            "  Established connections",
            style=COLORS["key"],
        )

        for conn in established:
            protocol = get_protocol(conn)

            local = format_endpoint(
                conn.get("local_address"),
                conn.get("local_port"),
            )
            remote = format_endpoint(
                conn.get("remote_address"),
                conn.get("remote_port"),
            )

            console.print(f"    [{protocol}] {local} -> {remote}")

    other_count = len(connections) - len(listening) - len(established)
    if other_count > 0:
        print_item("Other connections", other_count)

def get_protocol(conn):
    protocols = {
        "SOCK_STREAM": "TCP",
        "SOCK_DGRAM": "UDP",
        "SOCK_RAW": "RAW",
    }

    return protocols.get(conn.get("type"), conn.get("type", "UNKNOWN"))


def render_parents(data, limit=5):
    parent = data.get("parent")
    cgroup = data.get("cgroup")
    cgroup_limits = data.get("cgroup_limits")
    parents = data.get("parents", [])
    children = data.get("children", [])

    if not parent and not parents and not children and not cgroup_limits:
        return

    print_section("PROCESS TREE")

    if parent:
        print_item("Parent", get_process_name(parent))

    if cgroup:
        print_item("CGroup", cgroup.strip())

    if cgroup_limits:
        console.print("  CGroup Limits", style=COLORS["key"])

        mem = cgroup_limits.get("memory")
        if mem:
            usage_str = mem.get("usage") or "-"
            limit_str = mem.get("limit") or "-"
            pct_str = f" ({mem['usage_percent']}%)" if mem.get("usage_percent") is not None else ""
            console.print(f"    └─ Memory: {usage_str} / {limit_str}{pct_str}")

        cpu = cgroup_limits.get("cpu")
        if cpu:
            limit_cores = cpu.get("limit_cores")
            cpu_time = cpu.get("total_cpu_time_sec")
            extra = f" (total CPU time: {cpu_time}s)" if cpu_time is not None else ""
            console.print(f"    └─ CPU Limit: {limit_cores} cores{extra}")

        pids = cgroup_limits.get("pids")
        if pids:
            cur = pids.get("current")
            max_pids = pids.get("limit")
            cur_str = str(cur) if cur is not None else "-"
            console.print(f"    └─ PIDs: {cur_str} / {max_pids}")

    if parents:
        console.print("  Ancestors", style=COLORS["key"])

        for proc in parents[:limit]:
            console.print(f"    └─ {get_process_name(proc)}")

        remaining = len(parents) - limit
        if remaining > 0:
            console.print(f"    [dim]+{remaining} more[/dim]")

    if children:
        console.print(
            f"  Children ({len(children)})",
            style=COLORS["key"],
        )

        for proc in children[:limit]:
            console.print(f"    └─ {get_process_name(proc)}")

        remaining = len(children) - limit
        if remaining > 0:
            console.print(
                f"    +{remaining} more",
                style=COLORS["muted"],
            )

    print_item("Status", data.get("is_running", "-"))


def render_terminal(data, pid=None, depth: str = "surface") -> str:
    global console

    previous_console = console
    buffer = io.StringIO()

    console = Console(
        file=buffer,
        width=shutil.get_terminal_size((80, 24)).columns,
        force_terminal=sys.stdout.isatty(),
    )

    try:
        console.print(
            f"FINSpect · PID {pid or '-'}",
            style=COLORS["app"],
        )

        identity = data.get("identity", {})
        execution = data.get("execution", {})
        resources = data.get("resource", {})
        network = data.get("network", {})
        parents = data.get("parent", {})
        files = data.get("files", {})

        if identity or execution:
            render_process(identity, execution, parents)

        if resources:
            render_resources(resources)

        if network:
            render_network(network)

        if files:
            render_files(files, depth)

        if parents:
            render_parents(parents)

        errors = data.get("_errors", {})
        if errors:
            print_section("WARNINGS")

            for category, error in errors.items():
                console.print(
                    f"  {category}: {error}",
                    style=COLORS["warning"],
                )

        return buffer.getvalue()

    finally:
        console = previous_console