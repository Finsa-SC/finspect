from pathlib import Path
import psutil


def is_cgroup_v2() -> bool:
    return Path("/sys/fs/cgroup/cgroup.controllers").exists()


def _read_int(path: Path) -> int | None:
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return None


def _format_bytes(num_bytes: int | None) -> str | None:
    if num_bytes is None:
        return None
    units = ["B", "KB", "MB", "GB", "TB"]
    val = float(num_bytes)
    for unit in units:
        if val < 1024 or unit == units[-1]:
            return f"{val:.1f} {unit}" if unit != "B" else f"{int(val)} B"
        val /= 1024
    return None


def get_cgroup_limits_and_usage(pid: int) -> dict:
    cg_raw = get_cgroup(pid)
    v2 = is_cgroup_v2()

    data = {
        "version": "v2" if v2 else "v1",
        "path": None,
        "memory": None,
        "cpu": None,
        "pids": None,
    }

    if not cg_raw:
        return data

    lines = cg_raw.splitlines()

    if v2:
        for line in lines:
            if line.startswith("0::"):
                data["path"] = line.split("::", 1)[1]
                break

        if not data["path"]:
            return data

        base = Path("/sys/fs/cgroup") / data["path"].lstrip("/")

        # Memory limit & usage (cgroup v2)
        mem_max_raw = _read_text(base / "memory.max")
        mem_cur = _read_int(base / "memory.current")
        if mem_max_raw and mem_max_raw != "max":
            mem_limit = int(mem_max_raw)
            pct = round((mem_cur / mem_limit) * 100, 1) if (mem_cur is not None and mem_limit > 0) else None
            data["memory"] = {
                "limit_bytes": mem_limit,
                "limit": _format_bytes(mem_limit),
                "usage_bytes": mem_cur,
                "usage": _format_bytes(mem_cur),
                "usage_percent": pct,
            }

        # CPU quota/period & usage (cgroup v2)
        cpu_max_raw = _read_text(base / "cpu.max")
        cpu_stat_raw = _read_text(base / "cpu.stat")
        usage_usec = None
        if cpu_stat_raw:
            for sline in cpu_stat_raw.splitlines():
                parts = sline.split()
                if len(parts) == 2 and parts[0] == "usage_usec":
                    usage_usec = int(parts[1])
                    break

        if cpu_max_raw:
            parts = cpu_max_raw.split()
            if len(parts) == 2 and parts[0] != "max":
                quota = int(parts[0])
                period = int(parts[1])
                if period > 0:
                    cpu_limit_cores = round(quota / period, 2)
                    data["cpu"] = {
                        "limit_cores": cpu_limit_cores,
                        "quota_us": quota,
                        "period_us": period,
                        "total_cpu_time_sec": round(usage_usec / 1_000_000, 2) if usage_usec is not None else None,
                    }

        # PIDs limit & usage (cgroup v2)
        pids_max_raw = _read_text(base / "pids.max")
        pids_cur = _read_int(base / "pids.current")
        if pids_max_raw and pids_max_raw != "max":
            data["pids"] = {
                "limit": int(pids_max_raw),
                "current": pids_cur,
            }

    else:
        # cgroup v1 fallback
        mem_path = None
        cpu_path = None
        pids_path = None
        for line in lines:
            parts = line.split(":", 2)
            if len(parts) == 3:
                controllers = set(parts[1].split(","))
                if "memory" in controllers:
                    mem_path = parts[2]
                if "cpu" in controllers or "cpuacct" in controllers:
                    cpu_path = parts[2]
                if "pids" in controllers:
                    pids_path = parts[2]

        data["path"] = mem_path or cpu_path or pids_path

        if mem_path:
            mbase = Path("/sys/fs/cgroup/memory") / mem_path.lstrip("/")
            mem_limit = _read_int(mbase / "memory.limit_in_bytes")
            mem_cur = _read_int(mbase / "memory.usage_in_bytes")
            if mem_limit is not None and mem_limit < (1 << 60):
                pct = round((mem_cur / mem_limit) * 100, 1) if (mem_cur is not None and mem_limit > 0) else None
                data["memory"] = {
                    "limit_bytes": mem_limit,
                    "limit": _format_bytes(mem_limit),
                    "usage_bytes": mem_cur,
                    "usage": _format_bytes(mem_cur),
                    "usage_percent": pct,
                }

        if cpu_path:
            cbase = Path("/sys/fs/cgroup/cpu") / cpu_path.lstrip("/")
            quota = _read_int(cbase / "cpu.cfs_quota_us")
            period = _read_int(cbase / "cpu.cfs_period_us")
            if quota is not None and period is not None and quota > 0 and period > 0:
                data["cpu"] = {
                    "limit_cores": round(quota / period, 2),
                    "quota_us": quota,
                    "period_us": period,
                }

        if pids_path:
            pbase = Path("/sys/fs/cgroup/pids") / pids_path.lstrip("/")
            pids_max_raw = _read_text(pbase / "pids.max")
            pids_cur = _read_int(pbase / "pids.current")
            if pids_max_raw and pids_max_raw != "max":
                data["pids"] = {
                    "limit": int(pids_max_raw),
                    "current": pids_cur,
                }

    # Remove key with None value
    return {k: v for k, v in data.items() if v is not None}


def get_cgroup(pid: int) -> str:
    cg_path = Path(f"/proc/{pid}/cgroup")
    try:
        return cg_path.read_text(encoding="utf-8")
    except OSError as exc:
        return f"unavailable ({exc})"


def get_parent_relationship(proc: psutil.Process) -> dict:
    info = {
        "parent": proc.parent(),
        "cgroup": get_cgroup(proc.pid),
        "parents": proc.parents(),
        "children": proc.children(),
        "is_running": "running" if proc.is_running() else "not running",
    }

    cg_limits = get_cgroup_limits_and_usage(proc.pid)
    active_limits = {k: v for k, v in cg_limits.items() if k in ("memory", "cpu", "pids")}
    if active_limits:
        info["cgroup_limits"] = {
            "version": cg_limits.get("version"),
            "path": cg_limits.get("path"),
            **active_limits,
        }

    return info