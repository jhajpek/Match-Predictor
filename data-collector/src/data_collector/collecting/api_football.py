import logging
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any

import httpx

from data_collector.source.api_football import (
    CHAMPIONS_LEAGUE_ID,
    CONFERENCE_LEAGUE_ID,
    EUROPA_LEAGUE_ID,
    FA_CUP_ID,
    FIRST_FREE_PLAN_SEASON,
    LAST_FREE_PLAN_SEASON,
    LEAGUE_CUP_ID,
    PREMIER_LEAGUE_ID,
    fetch_fixtures,
    fetch_injuries,
    fetch_teams,
)
from data_collector.storage.raw import write_json_to_file

logger = logging.getLogger(__name__)

COMPETITION_IDS = (
    PREMIER_LEAGUE_ID,
    FA_CUP_ID,
    LEAGUE_CUP_ID,
    CHAMPIONS_LEAGUE_ID,
    EUROPA_LEAGUE_ID,
    CONFERENCE_LEAGUE_ID,
)


def download_api_football_seasons(
    client: httpx.Client, from_season: int, to_season: int, target_dir: Path
) -> None:
    """Download raw API-Football data of every season into target_dir.

    For every season these are Premier League teams and injuries and fixtures of all
    competitions. Finished seasons never change, so they are skipped. The current season
    is not downloaded because of the free plan limitations. Raises ValueError if the range
    is empty or outside of the seasons the free plan has.
    """
    if not FIRST_FREE_PLAN_SEASON <= from_season <= to_season <= LAST_FREE_PLAN_SEASON:
        raise ValueError(
            f"Invalid season range {from_season}-{to_season}, it must satisfy "
            f"{FIRST_FREE_PLAN_SEASON} <= from_season <= to_season <= {LAST_FREE_PLAN_SEASON}."
        )

    for season in range(from_season, to_season + 1):
        download_if_missing(
            target_dir / "teams" / f"{PREMIER_LEAGUE_ID}_{season}.json",
            partial(fetch_teams, client, PREMIER_LEAGUE_ID, season),
        )
        download_if_missing(
            target_dir / "injuries" / f"{PREMIER_LEAGUE_ID}_{season}.json",
            partial(fetch_injuries, client, PREMIER_LEAGUE_ID, season),
        )
        for competition_id in COMPETITION_IDS:
            download_if_missing(
                target_dir / "fixtures" / f"{competition_id}_{season}.json",
                partial(fetch_fixtures, client, competition_id, season),
            )


def download_if_missing(path: Path, fetch_data: Callable[[], dict[str, Any]]) -> None:
    """Fetch data and write it to a path, unless path already exists."""
    if path.exists():
        logger.info("Data already downloaded.", extra={"path": path})
        return

    write_json_to_file(path, fetch_data())
    logger.info("Data downloaded.", extra={"path": path})
