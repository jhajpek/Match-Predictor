from data_collector.config.logging_config import setup_logging
from data_collector.config.settings import Settings


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level, settings.log_dir)


if __name__ == "__main__":
    main()
