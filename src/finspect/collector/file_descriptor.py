import psutil


def get_file_descriptor(proc: psutil.Process) -> dict:
    return {
        "open_files": proc.open_files(),
        "num_fds": proc.num_fds(),
        "memory_maps": proc.memory_maps(),
    }