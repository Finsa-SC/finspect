import argparse

from finspect.collector.collector import collect_data_by_pid
from finspect.collector.list import get_process
from finspect.reporters.json import render_json
from finspect.reporters.pager import display_output
from finspect.reporters.terminal import render_terminal


def print_process(args, processes: list[dict[str, str]]):
    for proc in processes:
        if args.list.strip() and args.list not in proc['name']:
            continue
        print(
            f"PID: {proc['pid']:<8} Status: {proc['status']:<10} Process: {proc['name']:<30} User: {proc['username']}")

    return None

def main() -> None:
    try:

        parser = argparse.ArgumentParser(
            prog="finspect",
            description=(
                "FinSpect - Linux process inspection tool.\n"
                "Inspect process identity, execution, network connections, "
                "file descriptors, parent relationships, and resource usage."
            ),
            epilog=(
                "Examples:\n"
                "  finspect 4586\n"
                "  finspect 4586 -c network resource\n"
                "  finspect --list\n"
                "  finspect --list python\n"
                "  finspect 4586 -o json"
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )

        parser.add_argument(
            "-l", "--list",
            metavar="FILTER",
            nargs="?",
            const="",
            default=None,
            type=str,
            help="List running processes. Optionally filter by process name."
        )

        parser.add_argument(
            "-c", "--collect",
            metavar="CATEGORY",
            nargs="+",
            choices=[
                "all",
                "identity",
                "execution",
                "network",
                "files",
                "parent",
                "resource",
            ],
            default=["all"],
            help=(
                "Select data categories to collect. "
                "Available: all, identity, execution, network, "
                "files, parent, resource. (default: all)"
            )
        )

        parser.add_argument(
            "-o", "--output",
            metavar="FORMAT",
            choices=["terminal", "json"],
            default="terminal",
            help="Output format: terminal or json. (default: terminal)"
        )

        parser.add_argument(
            "--depth",
            metavar="DEPTH",
            choices=["surface", "deep"],
            default="surface",
            help="Inspection depth: surface or deep. (default: surface)",
        )

        pager_group = parser.add_mutually_exclusive_group()
        pager_group.add_argument(
            "--pager",
            dest="pager",
            action="store_true",
            help="Display terminal output using less.",
        )
        pager_group.add_argument(
            "--no-pager",
            dest="pager",
            action="store_false",
            help="Display output directly without a pager.",
        )
        parser.set_defaults(pager=False)

        parser.add_argument(
            "pid",
            metavar="PID",
            nargs="?",
            type=int,
            help="Process ID to inspect. Required unless --list is used."
        )

        args = parser.parse_args()

        if args.list is not None:
            processes = get_process()
            print_process(args, processes)
            return

        if args.pid is None:
            parser.error("PID is required unless --list is used")

        data = collect_data_by_pid(
            args.pid,
            args.collect,
            depth=args.depth,
        )

        match args.output:
            case "terminal"|"term"|"t":
                output = render_terminal(
                    data,
                    pid=args.pid,
                    depth=args.depth
                )

                display_output(
                    output, use_pager=args.pager
                )
            case "json":
                render_json(data)
            case _:
                raise ValueError(f"Not supported output type: {args.output}")

    except Exception as e:
        print(e)

    return