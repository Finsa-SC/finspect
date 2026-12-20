import argparse, signal

from finspect.collector.collector import collect_data_by_pid, collect_data
from finspect.collector.list import get_process, print_process
from finspect.reporters.json import render_json
from finspect.reporters.pager import display_output
from finspect.reporters.terminal import render_terminal


signal.signal(signal.SIGPIPE, signal.SIG_DFL)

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
            "process",
            metavar="PROCESS",
            nargs="?",
            type=str,
            help="Process to inspect. Required unless --list is used."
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
            "--column",
            metavar="COLUMN",
            nargs="+",
            choices=["pid", "username", "cpu", "memory", "status", "name"],
            default=["pid", "username", "cpu", "memory", "status", "name"],
            help="Kolom yang ditampilkan",
        )

        parser.add_argument(
            "--sort",
            metavar="SORT",
            nargs="?",
            choices=["cpu", "mem", "name", "pid", "username"],
            type=str,
            default="pid",
            help=""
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

        args = parser.parse_args()


        ## List ==================================
        ## =======================================
        if args.list is not None:
            reversed_list = True if args.sort in ("cpu", "mem") else False
            processes = get_process(args.sort, reversed_list=reversed_list)
            print_process(args, processes)
            return

        if args.process is None:
            parser.error("Process argument is required unless --list is used")

        data = collect_data(
            args.process,
            args.collect,
            depth=args.depth,
        )

        match args.output:
            case "terminal"|"term"|"t":
                output = render_terminal(
                    data,
                    pid=args.process,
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