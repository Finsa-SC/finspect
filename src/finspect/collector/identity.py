import psutil

def get_identity(proc: psutil.Process) -> dict:
    return {
        "pid": proc.pid,
        "name": proc.name(),
        "username": proc.username(),
        "uids": proc.uids(),
        "gids": proc.gids(),
        "status": proc.status(),
        "ppid": proc.ppid(),
        "create_time": proc.create_time(),
        "terminal": proc.terminal()
    }
