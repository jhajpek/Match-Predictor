import logging

import httpx

from data_collector.collecting.football_data import download_football_data_seasons
from data_collector.config.logging_config import setup_logging
from data_collector.config.settings import Settings
from data_collector.source.football_data import (
    FIRST_SEASON_WITH_STATS,
)
from data_collector.util.season import get_current_season_start_year

logger = logging.getLogger(__name__)

HTTP_TIMEOUT_SECONDS = 30


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level, settings.log_dir)

    try:
        with httpx.Client(timeout=HTTP_TIMEOUT_SECONDS, follow_redirects=True) as client:
            download_football_data_seasons(
                client,
                FIRST_SEASON_WITH_STATS,
                get_current_season_start_year(),
                settings.data_dir / "raw" / "football-data",
            )
    except Exception:
        logger.exception("Data collector job failed.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
