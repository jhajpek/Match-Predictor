import json
from pathlib import Path
from typing import Any


def write_bytes_to_file(path: Path, data: bytes) -> None:
    """Write to a temporary file first and then rename it.

    If the write fails half way, only the temporary file is left behind.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f"{path.name}.tmp")
    temp_path.write_bytes(data)
    temp_path.replace(path)


def write_json_to_file(path: Path, data: dict[str, Any]) -> None:
    """Write a JSON object as UTF-8 file."""
    write_bytes_to_file(path, json.dumps(data, ensure_ascii=False, indent=4).encode("utf-8"))


def read_json_from_file(path: Path) -> dict[str, Any]:
    """Read a JSON object from a UTF-8 file."""
    return json.loads(path.read_bytes())
