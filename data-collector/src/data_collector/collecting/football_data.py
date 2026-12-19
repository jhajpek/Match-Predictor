import logging
from pathlib import Path

import httpx

from data_collector.source.football_data import (
    FIRST_AVAILABLE_SEASON,
    fetch_season_data,
)
from data_collector.storage.raw import write_bytes_to_file
from data_collector.util.season import get_current_season_start_year

logger = logging.getLogger(__name__)


def download_football_data_seasons(
    client: httpx.Client, from_season: int, to_season: int, target_dir: Path
) -> None:
    """Download every season between from_season and to_season into target_dir.

    Finished seasons never change, so they are skipped.
    The current season is downloaded every time because of possible new matches.
    Raises ValueError if the range is empty or outside of the available seasons.
    """
    current_season = get_current_season_start_year()
    if not FIRST_AVAILABLE_SEASON <= from_season <= to_season <= current_season:
        raise ValueError(
            f"Invalid season range {from_season}-{to_season}, it must satisfy "
            f"{FIRST_AVAILABLE_SEASON} <= from_season <= to_season <= {current_season}."
        )

    for season in range(from_season, to_season + 1):
        path = target_dir / f"{season}.csv"
        is_current = season == current_season

        if not is_current and path.exists():
            logger.info("Season data already downloaded.", extra={"season": season, "path": path})
            continue

        try:
            season_data = fetch_season_data(client, season)
        except httpx.HTTPStatusError as error:
            if is_current and error.response.status_code == httpx.codes.NOT_FOUND:
                logger.warning(
                    "Current season data is not available yet.", extra={"season": season}
                )
                continue
            raise

        write_bytes_to_file(path, season_data)
        logger.info(
            "Season data downloaded.",
            extra={"season": season, "path": path},
        )
