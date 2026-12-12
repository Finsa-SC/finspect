import psutil

def get_identity(proc: psutil.Process) -> dict:
    return {
        "pid": proc.pid,
        "name": proc.name(),
        "username": proc.username(),
        "uid": f"real={proc.uids().real}, effective={proc.uids().effective}, saved={proc.uids().saved}",
        "gid": f"real={proc.gids().real}, effective={proc.gids().effective}, saved={proc.gids().saved}",
        "status": proc.status(),
        "ppid": proc.ppid(),
        "create_time": proc.create_time(),
        "terminal": proc.terminal()
    }
