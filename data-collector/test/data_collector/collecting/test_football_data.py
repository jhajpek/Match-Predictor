from pathlib import Path

import httpx
import pytest
import respx

from data_collector.collecting import football_data as collecting_football_data
from data_collector.collecting.football_data import download_football_data_seasons
from data_collector.source.football_data import (
    FIRST_AVAILABLE_SEASON,
    format_season_code,
    format_season_url,
)

CURRENT_SEASON = 2024


def get_season_file(target_dir: Path, start_year: int) -> Path:
    """Return the path of the file the season data is saved to."""
    return target_dir / f"{format_season_code(start_year)}.csv"


@pytest.fixture(autouse=True)
def use_fixed_current_season(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the 2024/25 season the current season in tests."""
    monkeypatch.setattr(
        collecting_football_data, "get_current_season_start_year", lambda: CURRENT_SEASON
    )


@pytest.mark.parametrize(
    # Arrange
    ("from_season", "to_season"),
    [
        (CURRENT_SEASON, FIRST_AVAILABLE_SEASON),
        (FIRST_AVAILABLE_SEASON - 1, CURRENT_SEASON),
        (FIRST_AVAILABLE_SEASON, CURRENT_SEASON + 1),
        (FIRST_AVAILABLE_SEASON - 1, CURRENT_SEASON + 1),
    ],
)
def test_download_football_data_seasons_raises_value_error_for_invalid_range(
    tmp_path: Path, respx_mock: respx.MockRouter, from_season: int, to_season: int
) -> None:
    # Act & Assert
    with httpx.Client() as client, pytest.raises(ValueError, match="Invalid season range"):
        download_football_data_seasons(client, from_season, to_season, tmp_path)

    assert not respx_mock.calls


def test_download_football_data_seasons_accepts_first_available_season(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    get_season_file(tmp_path, FIRST_AVAILABLE_SEASON).touch()
    respx_mock.route().respond(content=b"test-content")

    # Act
    with httpx.Client() as client:
        download_football_data_seasons(
            client, FIRST_AVAILABLE_SEASON, FIRST_AVAILABLE_SEASON, tmp_path
        )

    # Assert
    assert not respx_mock.calls


def test_download_football_data_seasons_skips_all_finished_seasons_that_already_exist(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    from_season = CURRENT_SEASON - 5
    to_season = CURRENT_SEASON - 1
    for season in range(from_season, to_season + 1):
        get_season_file(tmp_path, season).touch()
    respx_mock.route().respond(content=b"test-content")

    # Act
    with httpx.Client() as client:
        download_football_data_seasons(client, from_season, to_season, tmp_path)

    # Assert
    assert not respx_mock.calls


def test_download_football_data_seasons_downloads_only_current_season(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    from_season = CURRENT_SEASON - 5
    to_season = CURRENT_SEASON
    for season in range(from_season, to_season + 1):
        get_season_file(tmp_path, season).touch()
    content = b"test-content"
    respx_mock.route().respond(content=content)

    # Act
    with httpx.Client() as client:
        download_football_data_seasons(client, from_season, to_season, tmp_path)

    # Assert
    assert respx_mock.calls.call_count == 1
    assert respx_mock.calls.last.request.url == format_season_url(CURRENT_SEASON)
    assert get_season_file(tmp_path, CURRENT_SEASON).read_bytes() == content


def test_download_football_data_seasons_downloads_every_season(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    from_season = CURRENT_SEASON - 5
    to_season = CURRENT_SEASON
    for season in range(from_season, to_season + 1):
        respx_mock.get(format_season_url(season)).respond(content=f"test-content-{season}".encode())

    # Act
    with httpx.Client() as client:
        download_football_data_seasons(client, from_season, to_season, tmp_path)

    # Assert
    assert respx_mock.calls.call_count == to_season - from_season + 1
    for season in range(from_season, to_season + 1):
        assert get_season_file(tmp_path, season).read_bytes() == f"test-content-{season}".encode()


def test_download_football_data_seasons_skips_current_season_that_is_not_available_yet(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    respx_mock.get(format_season_url(CURRENT_SEASON)).respond(status_code=404)

    # Act
    with httpx.Client() as client:
        download_football_data_seasons(client, CURRENT_SEASON, CURRENT_SEASON, tmp_path)

    # Assert
    assert respx_mock.calls.call_count == 1
    assert respx_mock.calls.last.request.url == format_season_url(CURRENT_SEASON)
    assert not get_season_file(tmp_path, CURRENT_SEASON).exists()


@pytest.mark.parametrize(
    # Arrange
    ("start_year", "status_code"),
    [
        (CURRENT_SEASON - 1, 404),
        (CURRENT_SEASON, 500),
    ],
)
def test_download_football_data_seasons_raises_http_status_error(
    tmp_path: Path, respx_mock: respx.MockRouter, start_year: int, status_code: int
) -> None:
    # Arrange
    respx_mock.get(format_season_url(start_year)).respond(status_code=status_code)

    # Act & Assert
    with httpx.Client() as client, pytest.raises(httpx.HTTPStatusError):
        download_football_data_seasons(client, start_year, start_year, tmp_path)

    assert not get_season_file(tmp_path, start_year).exists()
