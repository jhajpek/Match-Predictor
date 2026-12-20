from pathlib import Path

import pytest

from data_collector.storage.raw import (
    JsonType,
    read_json_from_file,
    write_bytes_to_file,
    write_json_to_file,
)

ORIGINAL_WRITE_BYTES = Path.write_bytes


def write_and_raise_error(path: Path, data: bytes) -> int:
    """Simulate a write that fails half way."""
    ORIGINAL_WRITE_BYTES(path, data[: len(data) // 2])
    raise OSError("No space left on device.")


def test_write_bytes_to_file_creates_missing_directories(tmp_path: Path) -> None:
    # Arrange
    path = tmp_path / "child-path" / "test.csv"
    data = b"data"

    # Act
    write_bytes_to_file(path, data)

    # Assert
    assert path.read_bytes() == data


def test_write_bytes_to_file_overwrites_existing_file(tmp_path: Path) -> None:
    # Arrange
    path = tmp_path / "test.csv"
    old_data = b"old_data"
    new_data = b"new_data"

    # Act
    write_bytes_to_file(path, old_data)
    write_bytes_to_file(path, new_data)

    # Assert
    assert path.read_bytes() == new_data


def test_write_bytes_to_file_leaves_no_temporary_file(tmp_path: Path) -> None:
    # Arrange
    path = tmp_path / "test.csv"
    data = b"data"

    # Act
    write_bytes_to_file(path, data)

    # Assert
    assert [file.name for file in tmp_path.iterdir()] == ["test.csv"]


def test_write_bytes_to_file_leaves_no_partial_file_when_write_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange
    path = tmp_path / "test.csv"
    monkeypatch.setattr(Path, "write_bytes", write_and_raise_error)

    # Act
    with pytest.raises(OSError):
        write_bytes_to_file(path, b"new_data")

    # Assert
    assert not path.exists()


def test_write_bytes_to_file_keeps_existing_file_when_write_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange
    path = tmp_path / "test.csv"
    old_data = b"old_data"
    path.write_bytes(old_data)
    monkeypatch.setattr(Path, "write_bytes", write_and_raise_error)

    # Act
    with pytest.raises(OSError):
        write_bytes_to_file(path, b"new_data")

    # Assert
    assert path.read_bytes() == old_data


@pytest.mark.parametrize(
    # Arrange
    "data",
    [
        {"player": {"name": "Martin Ødegaard"}, "errors": []},
        [{"player": {"name": "Martin Ødegaard"}}, {"player": {"name": "Bukayo Saka"}}],
    ],
)
def test_write_json_to_file_and_read_json_from_file_keep_data_unchanged(
    tmp_path: Path, data: JsonType
) -> None:
    # Arrange
    path = tmp_path / "test.json"

    # Act
    write_json_to_file(path, data)

    # Assert
    assert read_json_from_file(path) == data
    assert "Ødegaard" in path.read_text(encoding="utf-8")


def test_write_json_to_file_keeps_existing_file_when_data_is_not_serializable(
    tmp_path: Path,
) -> None:
    # Arrange
    path = tmp_path / "test.json"
    old_data = {"player": {"name": "Martin Ødegaard"}}
    write_json_to_file(path, old_data)

    # Act
    with pytest.raises(TypeError):
        write_json_to_file(path, {"path": tmp_path})

    # Assert
    assert read_json_from_file(path) == old_data
