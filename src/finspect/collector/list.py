import psutil

def get_process():
    processes = []

    for proc in psutil.process_iter(
        attrs=["pid", "name", "username", "status"]
    ):
        try:
            processes.append(proc.info)
        except psutil.Error:
            continue

    return processes