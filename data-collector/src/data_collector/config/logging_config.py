import datetime as dt
import json
import logging
import logging.config
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import override

CONFIG_FILE = Path(__file__).with_name("logging_config.json")
LOG_RECORD_BUILTIN_ATTRS = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    """Extends Formatter class. Converts logging records to JSON objects."""

    @override
    def format(self, record: logging.LogRecord) -> str:
        new_record = {
            "timestamp": dt.datetime.fromtimestamp(record.created, tz=dt.UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "message": record.getMessage(),
        }

        if record.exc_info:
            new_record["exception_info"] = self.formatException(record.exc_info)
        if record.stack_info:
            new_record["stack_info"] = self.formatStack(record.stack_info)

        for key, value in vars(record).items():
            if key in LOG_RECORD_BUILTIN_ATTRS:
                continue
            new_record[key] = value

        return json.dumps(new_record, default=str, ensure_ascii=False)


class ExtensionPreservingTimedRotatingFileHandler(TimedRotatingFileHandler):
    """
    Extends TimedRotatingFileHandler class.
    Ensures that logging backup filename keeps the original extension.
    """

    def __init__(self, filename: str, **kwargs):
        super().__init__(filename, **kwargs)
        self.namer = self._keep_extension_namer

    @staticmethod
    def _keep_extension_namer(default_name: str) -> str:
        path = Path(default_name)
        if len(path.suffixes) < 2:
            return default_name

        path_without_date = path.with_suffix("")
        return str(path_without_date.with_suffix(path.suffix + path_without_date.suffix))


def setup_logging(log_level: str, log_dir: Path) -> None:
    config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))

    log_dir.mkdir(parents=True, exist_ok=True)
    config["handlers"]["file_jsonl"]["filename"] = str(log_dir / "data-collector.jsonl")
    config["loggers"]["root"]["level"] = log_level.upper()

    logging.config.dictConfig(config)
