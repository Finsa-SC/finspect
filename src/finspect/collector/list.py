
import time
import psutil


def get_process(
    sort: str = "pid",
    reversed_list: bool = False
) -> list[dict]:

    processes = []

    # First sample: initialize CPU counters
    for proc in psutil.process_iter(
        attrs=["pid", "name", "username", "status", "memory_info"]
    ):
        try:
            proc.cpu_percent(interval=None)
            processes.append(proc)
        except (psutil.Error, AttributeError):
            continue

    # Give CPU counters time to accumulate
    time.sleep(0.5)

    # Second sample: collect actual CPU usage
    results = []

    for proc in processes:
        try:
            info = proc.info

            info["mem"] = info["memory_info"].rss
            info["cpu"] = proc.cpu_percent(interval=None)

            results.append(info)

        except (psutil.Error, AttributeError):
            continue

    results.sort(
        key=lambda p: p.get(sort, 0) or 0,
        reverse=reversed_list
    )

    return results


def print_process(args, processes):
    columns = {
        "pid": ("PID", lambda p: str(p["pid"])),
        "username": ("User", lambda p: str(p["username"] or "-")),
        "cpu": ("CPU %", lambda p: f'{p["cpu"]:.1f}'),
        "memory": ("Memory", lambda p: f'{p["mem"] / 1024**2:.1f} MB'),
        "status": ("Status", lambda p: str(p["status"])),
        "name": ("Process", lambda p: str(p["name"] or "-")),
    }

    requested = [column.strip().lower() for column in args.column]

    invalid = [column for column in requested if column not in columns]
    if invalid:
        raise ValueError(f"Unknown column: {', '.join(invalid)}")

    headers = [columns[column][0] for column in requested]

    rows = [
        [columns[column][1](proc) for column in requested]
        for proc in processes
    ]

    if not headers:
        return

    widths = [
        max(len(headers[i]), *(len(row[i]) for row in rows))
        for i in range(len(headers))
    ]

    print("  ".join(headers[i].ljust(widths[i]) for i in range(len(headers))))
    print("  ".join("-" * width for width in widths))

    for row in rows:
        print("  ".join(row[i].ljust(widths[i]) for i in range(len(row))))
