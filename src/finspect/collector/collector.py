import psutil
from psutil import pid_exists

from finspect.collector.identity import get_identity
from finspect.collector.execution import get_process_execution
from finspect.collector.list import get_process
from finspect.collector.networks import get_network_connection
from finspect.collector.file_descriptor import get_file_descriptor
from finspect.collector.parents import get_parent_relationship
from finspect.collector.resources import get_resource_consumption


def collect_data_by_pid(
    pid: int,
    collect: list[str] | None = None,
    depth: str = "surface",
) -> dict:

    if not pid_exists(pid):
        raise ProcessLookupError(f"Process with PID {pid} does not exist.")

    process = psutil.Process(pid)

    # Default: collect everything
    requested = set(collect or ["all"])

    data = {}
    errors = {}

    # Identity
    if "identity" in requested or "all" in requested:
        try:
            data["identity"] = get_identity(process)
        except psutil.Error as e:
            errors["identity"] = str(e)

    # Execution
    if "execution" in requested or "all" in requested:
        try:
            data["execution"] = get_process_execution(process)
        except psutil.Error as e:
            errors["execution"] = str(e)

    # Network
    if "network" in requested or "all" in requested:
        try:
            data["network"] = get_network_connection(process)
        except psutil.Error as e:
            errors["network"] = str(e)

    # Files and file descriptors
    if "files" in requested or "all" in requested:
        try:
            data["files"] = get_file_descriptor(process, depth)
        except psutil.Error as e:
            errors["files"] = str(e)

    # Parent-child relationships
    if "parent" in requested or "all" in requested:
        try:
            data["parent"] = get_parent_relationship(process)
        except psutil.Error as e:
            errors["parent"] = str(e)

    # Resource consumption
    if "resource" in requested or "all" in requested:
        try:
            data["resource"] = get_resource_consumption(process)
        except psutil.Error as e:
            errors["resource"] = str(e)

    if errors:
        data["_errors"] = errors

    return data


def collect_data_by_sorted(arg: str) -> int:
    if arg == "cpu":
        return get_process("cpu", reversed_list=True)[0]['pid']
    elif arg == "mem":
        return get_process("mem", reversed_list=True)[0]['pid']

    raise Exception(f"Unknow argument: %{arg}")

def collect_data(
    arg: str,
    collect: list[str] | None = None,
    depth: str = "surface"
) -> dict:

    pid = None

    if arg.startswith("%"):
        p = arg.lstrip("%")
        pid = collect_data_by_sorted(p)
    elif arg.isdigit():
        pid = int(arg)

    print(pid)
    if pid is not None:
        return collect_data_by_pid(pid, collect, depth)

    raise RuntimeError(f"No process found with {arg}.")

if __name__  == "__main__":
    print(get_process("mem", reversed_list=False)[0]['pid'])