import argparse

from finspect.collector.collect import collect_data_by_pid
from finspect.collector.list import get_process
from finspect.reporters.json import render_json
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
            description="Linux service inspection and information collector",
        )

        parser.add_argument(
            "-l",
            "--list",
            nargs="?",
            const="",
            type=str,
            default=None,
            help="Listing a running process"
        )

        parser.add_argument(
            "-c",
            "--collect",
            nargs="+",
            choices=["all", "identity", "execution", "network", "files", "parent", "resource"],
            default=["all"],
            help="Data collection"
        )

        parser.add_argument(
            "-o",
            "--output",
            choices=["terminal", "json"],
            type=str,
            default="terminal"
        )

        parser.add_argument(
            "pid",
            nargs="?",
            type=int,
            help="PID process to be checked"
        )

        args = parser.parse_args()

        # List process
        if args.list is not None:
            processes = get_process()
            print_process(args, processes)
            return None

        data = collect_data_by_pid(args.pid, args.collect)

        match args.output:
            case "terminal"|"term"|"t":
                render_terminal(data)
            case "json":
                render_json(data)
            case _:
                raise ValueError(f"Not supported output type: {args.output}")

    except Exception as e:
        print(e)

    return None