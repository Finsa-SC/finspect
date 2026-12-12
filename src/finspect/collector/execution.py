import psutil


def get_process_execution(proc: psutil.Process) -> dict:
    return {
        "exe": proc.exe(),
        "cmdline": proc.cmdline(),
        "cwd": proc.cwd(),
        "threads": proc.threads(),
        "num_threads": proc.num_threads(),
        "env": proc.environ(),
    }

print(get_process_execution(psutil.Process(3851)))