import json as jsonlib
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

import psutil


def normalize_value(value: Any) -> Any:
    """Convert unsupported Python objects into JSON-compatible values."""

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, Enum):
        return value.name

    if isinstance(value, Path):
        return str(value)

    # psutil named tuples, such as memory_info() and io_counters().
    if hasattr(value, "_asdict"):
        return {
            key: normalize_value(item)
            for key, item in value._asdict().items()
        }

    # psutil.Process objects.
    if isinstance(value, psutil.Process):
        try:
            return {
                "pid": value.pid,
                "name": value.name(),
            }
        except psutil.Error:
            return {"pid": value.pid}

    if isinstance(value, dict):
        return {
            str(key): normalize_value(item)
            for key, item in value.items()
            if str(key).lower() not in {
                "env",
                "environ",
                "environment",
            }
        }

    if isinstance(value, (list, tuple, set)):
        return [normalize_value(item) for item in value]

    return str(value)


def render_json(data: dict, indent: int = 2) -> None:
    """Print collected process information as JSON."""

    normalized_data = normalize_value(data)

    output = jsonlib.dumps(
        normalized_data,
        indent=indent,
        ensure_ascii=False,
    )

    print(output)
