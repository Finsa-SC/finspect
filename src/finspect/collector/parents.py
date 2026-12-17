from pathlib import Path

import psutil

def get_parent_relationship(proc: psutil.Process) -> dict:
    return {
        "parent": proc.parent(),
        "cgroup": get_cgroup(proc.pid),
        "parents": proc.parents(),
        "children": proc.children(),
        "is_running": "running" if proc.is_running() else "not running"
    }

def get_cgroup(pid: int) -> str:
    cg_path = Path(f"/proc/{pid}/cgroup")
    with cg_path.open('r') as f:
        return f.read()