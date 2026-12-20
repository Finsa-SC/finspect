import psutil


def format_cpu_load(cpu_pct: float) -> str:
    # N.N = jumlah core/load equivalent (misal 250% -> 2.5), (N%) = persentase cpu_percent
    cpu_load = cpu_pct / 100.0
    return f"{cpu_load:.1f} ({cpu_pct:.0f}%)"


def get_resource_consumption(proc: psutil.Process) -> dict:
    cpu_pct = proc.cpu_percent(interval=0.5)

    return {
        "cpu": format_cpu_load(cpu_pct),
        "memory": proc.memory_percent(),
        "memory_info": proc.memory_info(),
        "io": proc.io_counters(),
        "fds": proc.num_fds(),
        "num_threads": proc.num_threads(),
    }