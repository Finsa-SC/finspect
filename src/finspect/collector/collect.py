from psutil import pid_exists

def collect_data_by_pid(pid: int):
    if not pid_exists(pid):
        raise RuntimeError(f"Process with PID {pid} does not found.")
    print("Match")