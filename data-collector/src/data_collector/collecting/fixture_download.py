import logging
from pathlib import Path

import httpx

from data_collector.source.fixture_download import fetch_season_fixtures
from data_collector.storage.raw import write_json_to_file
from data_collector.util.season import get_current_season_start_year

logger = logging.getLogger(__name__)


def download_current_season_fixtures(client: httpx.Client, target_dir: Path) -> None:
    """Download all fixtures of the current season into target_dir.

    The file is downloaded every time because kick-off times change during the season and
    postponed matches get new dates.
    """
    season = get_current_season_start_year()
    path = target_dir / f"{season}.json"

    try:
        fixtures = fetch_season_fixtures(client, season)
    except httpx.HTTPStatusError as error:
        if error.response.status_code == httpx.codes.NOT_FOUND:
            logger.warning(
                "Current season fixtures are not available yet.", extra={"season": season}
            )
            return
        raise

    write_json_to_file(path, fixtures)
    logger.info("Current season fixtures downloaded.", extra={"season": season, "path": path})
