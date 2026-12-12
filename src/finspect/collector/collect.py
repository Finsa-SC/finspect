import psutil
from psutil import pid_exists

from finspect.collector.identity import get_identity


def collect_data_by_pid(pid: int):
    if not pid_exists(pid):
        raise RuntimeError(f"Process with PID {pid} does not found.")

    process = psutil.Process(pid)

    identity = get_identity(process)