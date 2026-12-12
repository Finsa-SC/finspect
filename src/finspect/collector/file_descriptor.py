
import psutil


def get_file_descriptor(proc: psutil.Process) -> dict:
    return {
        "num_fds": proc.num_fds(),
        "num_open_files": len(proc.open_files()),
        "num_memory_maps": len(proc.memory_maps()),
    }
