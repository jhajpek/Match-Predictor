from pathlib import Path


def write_bytes_to_file(path: Path, data: bytes) -> None:
    """
    Write to a temporary file first and then rename it.
    If the write fails half way, only the temporary file is left behind.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f"{path.name}.tmp")
    temp_path.write_bytes(data)
    temp_path.replace(path)
