import psutil


def get_resource_consumption(proc: psutil.Process) -> dict:
    return {
        "cpu": proc.cpu_percent(interval=0.5),
        "memory": proc.memory_percent(),
        "memory_info": proc.memory_info(),
        "io": proc.io_counters(),
        "fds": proc.num_fds(),
        "num_threads": proc.num_threads()
    }
