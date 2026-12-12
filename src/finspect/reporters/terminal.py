
from datetime import datetime
from typing import Any

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


console = Console()


def format_value(value: Any) -> str:
    """Convert values into readable terminal strings."""

    if value is None:
        return "-"

    if isinstance(value, bool):
        return "Yes" if value else "No"

    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")

    if isinstance(value, (list, tuple, set)):
        if not value:
            return "-"

        return ", ".join(format_value(item) for item in value)

    if isinstance(value, dict):
        if not value:
            return "-"

        return ", ".join(
            f"{key}={format_value(item)}"
            for key, item in value.items()
        )

    return str(value)


def create_section(title: str) -> Table:
    """Create a consistent section table."""

    table = Table(
        title=title,
        title_style="bold cyan",
        box=box.SIMPLE,
        show_header=False,
        expand=True,
        padding=(0, 1),
    )

    table.add_column("Property", style="bold white", width=18)
    table.add_column("Value", style="white")

    return table


def add_key_values(table: Table, data: dict) -> None:
    """Add dictionary entries as property-value rows."""

    for key, value in data.items():
        # Environment variables can contain credentials and API keys.
        if key.lower() in {"env", "environ", "environment"}:
            continue

        table.add_row(
            key.replace("_", " ").title(),
            format_value(value),
        )


def render_identity(data: dict) -> None:
    table = create_section("PROCESS OVERVIEW")
    add_key_values(table, data)
    console.print(table)


def render_execution(data: dict) -> None:
    table = create_section("EXECUTION")
    add_key_values(table, data)
    console.print(table)


def render_network(data: dict) -> None:
    connections = data.get("net_connections", [])

    table = Table(
        title="NETWORK",
        title_style="bold cyan",
        box=box.SIMPLE,
        expand=True,
    )

    table.add_column("LOCAL ADDRESS", style="white")
    table.add_column("REMOTE ADDRESS", style="white")
    table.add_column("TYPE", style="cyan")
    table.add_column("STATUS", style="green")

    for connection in connections:
        local = (
            f"{connection.get('local_address', '-')}:"
            f"{connection.get('local_port', '-')}"
        )

        remote_address = connection.get("remote_address")
        remote_port = connection.get("remote_port")

        remote = (
            f"{remote_address}:{remote_port}"
            if remote_address
            else "-"
        )

        table.add_row(
            local,
            remote,
            connection.get("type", "-"),
            connection.get("status", "-"),
        )

    if not connections:
        table.add_row("-", "-", "-", "No connections")

    console.print(table)


def render_files(data: dict) -> None:
    table = create_section("FILE DESCRIPTORS")

    for key, value in data.items():
        if isinstance(value, (list, tuple)):
            table.add_row(
                key.replace("_", " ").title(),
                "\n".join(format_value(item) for item in value) or "-",
            )
        else:
            table.add_row(
                key.replace("_", " ").title(),
                format_value(value),
            )

    console.print(table)


def render_parents(data: dict) -> None:
    table = create_section("PROCESS RELATIONSHIPS")
    add_key_values(table, data)
    console.print(table)


def render_resources(data: dict) -> None:
    table = create_section("RESOURCES")
    add_key_values(table, data)
    console.print(table)


def render_errors(errors: dict) -> None:
    table = create_section("COLLECTION ERRORS")
    table.title_style = "bold red"

    for category, error in errors.items():
        table.add_row(category.title(), str(error))

    console.print(table)


def render_terminal(data: dict) -> None:
    """Render collected process information in the terminal."""

    title = Text("FinSpect", style="bold bright_cyan", justify="center")
    subtitle = Text(
        "Linux Process Inspector",
        style="dim",
        justify="center",
    )

    console.print(
        Panel(
            Text.assemble(title, "\n", subtitle),
            border_style="bright_blue",
            box=box.ROUNDED,
            padding=(1, 2),
        )
    )

    sections = [
        ("identity", render_identity),
        ("execution", render_execution),
        ("network", render_network),
        ("files", render_files),
        ("parents", render_parents),
        ("resources", render_resources),
    ]

    for category, renderer in sections:
        section_data = data.get(category)

        if section_data is not None:
            renderer(section_data)

    errors = data.get("_errors")

    if errors:
        render_errors(errors)
