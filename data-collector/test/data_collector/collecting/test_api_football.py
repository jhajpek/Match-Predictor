from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

from data_collector.collecting.api_football import (
    COMPETITION_IDS,
    download_api_football_seasons,
)
from data_collector.source.api_football import (
    BASE_URL,
    FIRST_FREE_PLAN_SEASON,
    LAST_FREE_PLAN_SEASON,
)

SEASON = 2024


def create_errorless_body(response: list[Any]) -> dict[str, Any]:
    """Return an errorless response body in the same shape as API-Football returns it."""
    return {
        "errors": [],
        "results": len(response),
        "paging": {"current": 1, "total": 1},
        "response": response,
    }


def get_season_data_file_paths(target_dir: Path, season: int) -> list[Path]:
    """Return paths of all files that are downloaded for the season."""
    return [
        target_dir / "teams" / f"{season}.json",
        target_dir / "injuries" / f"{season}.json",
        *[target_dir / "fixtures" / f"{season}_{league_id}.json" for league_id in COMPETITION_IDS],
    ]


@pytest.mark.parametrize(
    # Arrange
    ("from_season", "to_season"),
    [
        (LAST_FREE_PLAN_SEASON, FIRST_FREE_PLAN_SEASON),
        (FIRST_FREE_PLAN_SEASON - 1, LAST_FREE_PLAN_SEASON),
        (FIRST_FREE_PLAN_SEASON, LAST_FREE_PLAN_SEASON + 1),
        (FIRST_FREE_PLAN_SEASON - 1, LAST_FREE_PLAN_SEASON + 1),
    ],
)
def test_download_api_football_seasons_raises_value_error_for_invalid_range(
    tmp_path: Path, respx_mock: respx.MockRouter, from_season: int, to_season: int
) -> None:
    # Act & Assert
    with httpx.Client() as client, pytest.raises(ValueError, match="Invalid season range"):
        download_api_football_seasons(client, from_season, to_season, tmp_path)

    assert not respx_mock.calls


def test_download_api_football_seasons_skips_every_downloaded_season(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    for season in range(FIRST_FREE_PLAN_SEASON, LAST_FREE_PLAN_SEASON + 1):
        for path in get_season_data_file_paths(tmp_path, season):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
    respx_mock.route().respond(json=create_errorless_body([]))

    # Act
    with httpx.Client(base_url=BASE_URL) as client:
        download_api_football_seasons(
            client, FIRST_FREE_PLAN_SEASON, LAST_FREE_PLAN_SEASON, tmp_path
        )

    # Assert
    assert not respx_mock.calls


def test_download_api_football_seasons_downloads_every_file_of_a_season(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    get_params = lambda league_id: {"league": league_id, "season": str(SEASON)}
    respx_mock.get(f"{BASE_URL}/teams", params=get_params(39)).respond(
        json=create_errorless_body([])
    )
    respx_mock.get(f"{BASE_URL}/injuries", params=get_params(39)).respond(
        json=create_errorless_body([])
    )
    for league_id in COMPETITION_IDS:
        respx_mock.get(f"{BASE_URL}/fixtures", params=get_params(league_id)).respond(
            json=create_errorless_body([])
        )

    # Act
    with httpx.Client(base_url=BASE_URL) as client:
        download_api_football_seasons(client, SEASON, SEASON, tmp_path)

    # Assert
    assert respx_mock.calls.call_count == len(COMPETITION_IDS) + 2
    for path in get_season_data_file_paths(tmp_path, SEASON):
        assert path.exists()
