import json
import logging
import os
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from data_collector.config.logging_config import (
    ExtensionPreservingTimedRotatingFileHandler,
    JsonFormatter,
    setup_logging,
)

TEST_LOGGER = logging.getLogger("test-logger")


def create_test_log_record(
    message: str = "Hello world!", level: int = logging.INFO, **extra: object
) -> logging.LogRecord:
    """Create a log record from TEST_LOGGER."""
    return TEST_LOGGER.makeRecord(
        TEST_LOGGER.name, level, __file__, 1, message, (), None, extra=extra
    )


@pytest.fixture
def reset_root_logger() -> Iterator[None]:
    """Reset the root logger's handlers and level after test."""
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level

    yield

    for handler in root.handlers:
        handler.close()
    root.handlers[:] = handlers
    root.setLevel(level)


def test_json_formatter_outputs_valid_json_log() -> None:
    # Arrange
    log_record = create_test_log_record()

    # Act
    log = json.loads(JsonFormatter().format(log_record))

    # Assert
    assert log["timestamp"].endswith("+00:00")
    assert log["level"] == "INFO"
    assert log["logger"] == "test-logger"
    assert log["module"] == "test_logging_config"
    assert log["function"] is None
    assert log["line"] == 1
    assert log["message"] == "Hello world!"


def test_json_formatter_includes_exception_info() -> None:
    # Arrange
    try:
        raise ZeroDivisionError("Test error")
    except ZeroDivisionError:
        log_record = create_test_log_record()
        log_record.exc_info = sys.exc_info()

    # Act
    log = json.loads(JsonFormatter().format(log_record))

    # Assert
    assert "ZeroDivisionError" in log["exception_info"]


def test_json_formatter_includes_extra_fields() -> None:
    # Arrange
    log_record = create_test_log_record(season="2324", no_games=380)

    # Act
    log = json.loads(JsonFormatter().format(log_record))

    # Assert
    assert log["season"] == "2324"
    assert log["no_games"] == 380


def test_json_formatter_converts_non_json_types_to_str() -> None:
    # Arrange
    log_record = create_test_log_record(data_dir=Path("data"))

    # Act
    log = json.loads(JsonFormatter().format(log_record))

    # Assert
    assert log["data_dir"] == str(Path("data"))


def test_json_formatter_keeps_non_ascii_characters() -> None:
    # Arrange
    message = "Martin Ødegaard - man of the match against Brøndby."
    log_record = create_test_log_record(message)

    # Act
    log_as_str = JsonFormatter().format(log_record)

    # Assert
    assert message in log_as_str


@pytest.mark.parametrize(
    # Arrange
    ("default_name", "expected_name"),
    [
        ("logs/data-collector-log.2026-11-27", "logs/data-collector-log.2026-11-27"),
        ("logs/data-collector.jsonl.2026-11-27", "logs/data-collector.2026-11-27.jsonl"),
        ("logs/data-collector.log.2026-11-27", "logs/data-collector.2026-11-27.log"),
        ("logs/data.collector.jsonl.2026-11-27", "logs/data.collector.2026-11-27.jsonl"),
    ],
)
def test_handler_keeps_log_file_extension(default_name: str, expected_name: str) -> None:
    # Act
    new_name = ExtensionPreservingTimedRotatingFileHandler._keep_extension_namer(default_name)

    # Assert
    assert Path(new_name) == Path(expected_name)


def test_handler_rotates_old_file_and_keeps_log_file_extension(tmp_path: Path) -> None:
    # Arrange
    log_file = tmp_path / "data-collector.jsonl"
    log_file.write_text("old\n")
    day_ago = time.time() - 24 * 60 * 60
    os.utime(log_file, (day_ago, day_ago))

    # Act
    handler = ExtensionPreservingTimedRotatingFileHandler(log_file, when="midnight", utc=True)
    handler.emit(create_test_log_record("new"))
    handler.close()

    # Assert
    backups = [path for path in tmp_path.iterdir() if path != log_file]
    assert len(backups) == 1
    assert backups[0].suffix == ".jsonl"
    assert backups[0].read_text() == "old\n"
    assert log_file.suffix == ".jsonl"
    assert log_file.read_text() == "new\n"


def test_setup_logging_writes_to_file_and_to_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], reset_root_logger: None
) -> None:
    # Arrange
    log_dir = tmp_path / "logs"
    setup_logging("INFO", log_dir)

    # Act
    logger = logging.getLogger("test")
    logger.debug("debug message")
    logger.info("info message")
    logger.warning("warning message")

    lines = (log_dir / "data-collector.jsonl").read_text(encoding="utf-8").splitlines()
    messages = [json.loads(line)["message"] for line in lines]
    stderr = capsys.readouterr().err

    # Assert
    assert messages == ["info message", "warning message"]
    assert "debug message" not in stderr
    assert "info message" not in stderr
    assert "warning message" in stderr


def test_setup_logging_raises_error_when_given_unknown_level(
    tmp_path: Path, reset_root_logger: None
) -> None:
    with pytest.raises(ValueError):
        setup_logging("non-existing-level", tmp_path)
