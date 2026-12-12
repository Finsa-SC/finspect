
import os
import stat
import psutil


def identify_fd(target: str, mode: int | None = None) -> str:
    if target.startswith("socket:["):
        return "socket"

    if target.startswith("pipe:["):
        return "pipe"

    if target.startswith("anon_inode:"):
        return "anon_inode"

    if target.startswith("/"):
        if mode is not None:
            if stat.S_ISREG(mode):
                return "regular"
            if stat.S_ISDIR(mode):
                return "directory"
            if stat.S_ISCHR(mode):
                return "character_device"
            if stat.S_ISBLK(mode):
                return "block_device"
            if stat.S_ISFIFO(mode):
                return "pipe"

        return "file"

    return "other"


def collect_surface(proc: psutil.Process) -> dict:
    descriptors = {}
    fd_path = f"/proc/{proc.pid}/fd"

    for fd in os.listdir(fd_path):
        try:
            target = os.readlink(f"{fd_path}/{fd}")
            descriptors[identify_fd(target)] = (
                descriptors.get(identify_fd(target), 0) + 1
            )
        except (OSError, PermissionError):
            continue

    return {
        "num_fds": proc.num_fds(),
        "summary": descriptors,
    }


def collect_deep(proc: psutil.Process) -> dict:
    descriptors = []
    fd_path = f"/proc/{proc.pid}/fd"

    for fd in os.listdir(fd_path):
        path = f"{fd_path}/{fd}"

        try:
            target = os.readlink(path)
            metadata = os.stat(path)

            descriptors.append({
                "fd": int(fd),
                "type": identify_fd(target, metadata.st_mode),
                "target": target,
                "access": "unknown",
            })

        except (OSError, PermissionError):
            continue

    return {
        "num_fds": proc.num_fds(),
        "descriptors": sorted(
            descriptors,
            key=lambda item: item["fd"],
        ),
    }


def get_file_descriptor(
    proc: psutil.Process,
    depth: str = "surface",
) -> dict:
    if depth == "surface":
        return collect_surface(proc)

    if depth == "deep":
        return collect_deep(proc)

    raise ValueError(f"Unsupported depth: {depth}")
