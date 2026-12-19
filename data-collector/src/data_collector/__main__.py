import logging

import httpx

from data_collector.collecting.api_football import download_api_football_seasons
from data_collector.collecting.fixture_download import download_current_season_fixtures
from data_collector.collecting.football_data import download_football_data_seasons
from data_collector.config.logging_config import setup_logging
from data_collector.config.settings import Settings
from data_collector.source.api_football import (
    FIRST_FREE_PLAN_SEASON,
    LAST_FREE_PLAN_SEASON,
    create_api_football_client,
)
from data_collector.source.football_data import (
    FIRST_SEASON_WITH_STATS,
)
from data_collector.util.season import get_current_season_start_year

logger = logging.getLogger(__name__)

HTTP_TIMEOUT_SECONDS = 30


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level, settings.log_dir)
    raw_dir = settings.data_dir / "raw"

    try:
        with httpx.Client(timeout=HTTP_TIMEOUT_SECONDS, follow_redirects=True) as client:
            download_football_data_seasons(
                client,
                FIRST_SEASON_WITH_STATS,
                get_current_season_start_year(),
                raw_dir / "football-data",
            )
            download_current_season_fixtures(client, raw_dir / "fixture-download")

        with create_api_football_client(settings.api_football_key.get_secret_value()) as client:
            download_api_football_seasons(
                client,
                FIRST_FREE_PLAN_SEASON,
                LAST_FREE_PLAN_SEASON,
                raw_dir / "api-football",
            )
    except Exception:
        logger.exception("Data collector job failed.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
