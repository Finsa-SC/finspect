import psutil

def get_parent_relationship(proc: psutil.Process) -> dict:
    return {
        "parent": proc.parent(),
        "parents": proc.parents(),
        "children": proc.children(),
        "is_running": "running" if proc.is_running() else "not running"
    }