from pathlib import Path

import httpx
import pytest
import respx

from data_collector.collecting import fixture_download as collecting_fixture_download
from data_collector.collecting.fixture_download import download_current_season_fixtures
from data_collector.source.fixture_download import format_season_url
from data_collector.storage.raw import read_json_from_file, write_json_to_file

CURRENT_SEASON = 2026


def get_season_file(target_dir: Path) -> Path:
    """Return the path of the file the current season fixtures are saved to."""
    return target_dir / f"{CURRENT_SEASON}.json"


@pytest.fixture(autouse=True)
def use_fixed_current_season(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the 2026/27 season the current season in tests."""
    monkeypatch.setattr(
        collecting_fixture_download, "get_current_season_start_year", lambda: CURRENT_SEASON
    )


def test_download_current_season_fixtures_saves_fixtures(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    fixtures = [{"MatchNumber": 1, "HomeTeam": "Arsenal", "AwayTeam": "Coventry"}]
    respx_mock.get(format_season_url(CURRENT_SEASON)).respond(json=fixtures)

    # Act
    with httpx.Client() as client:
        download_current_season_fixtures(client, tmp_path)

    # Assert
    assert read_json_from_file(get_season_file(tmp_path)) == fixtures


def test_download_current_season_fixtures_overwrites_existing_file(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    old_fixtures = [{"MatchNumber": 1, "HomeTeam": "Arsenal", "AwayTeam": "Coventry"}]
    new_fixtures = [{"MatchNumber": 2, "HomeTeam": "Arsenal", "AwayTeam": "Coventry"}]
    write_json_to_file(get_season_file(tmp_path), old_fixtures)
    respx_mock.get(format_season_url(CURRENT_SEASON)).respond(json=new_fixtures)

    # Act
    with httpx.Client() as client:
        download_current_season_fixtures(client, tmp_path)

    # Assert
    assert read_json_from_file(get_season_file(tmp_path)) == new_fixtures


def test_download_current_season_fixtures_skips_season_that_is_not_available(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    respx_mock.get(format_season_url(CURRENT_SEASON)).respond(status_code=404)

    # Act
    with httpx.Client() as client:
        download_current_season_fixtures(client, tmp_path)

    # Assert
    assert respx_mock.calls.call_count == 1
    assert not get_season_file(tmp_path).exists()


def test_download_current_season_fixtures_raises_http_status_error(
    tmp_path: Path, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    respx_mock.get(format_season_url(CURRENT_SEASON)).respond(status_code=500)

    # Act & Assert
    with httpx.Client() as client, pytest.raises(httpx.HTTPStatusError):
        download_current_season_fixtures(client, tmp_path)

    assert not get_season_file(tmp_path).exists()
