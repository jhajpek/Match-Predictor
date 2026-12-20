import json

import httpx
import pytest
import respx

from data_collector.source.fixture_download import fetch_season_fixtures, format_season_url


@pytest.mark.parametrize(
    # Arrange
    ("start_year", "expected_url"),
    [
        (2024, "https://fixturedownload.com/feed/json/epl-2024"),
        (2026, "https://fixturedownload.com/feed/json/epl-2026"),
    ],
)
def test_format_season_url(start_year: int, expected_url: str) -> None:
    # Act & Assert
    assert format_season_url(start_year) == expected_url


def test_fetch_season_fixtures_returns_fixtures(respx_mock: respx.MockRouter) -> None:
    # Arrange
    fixtures = [{"MatchNumber": 1, "RoundNumber": 1, "HomeTeam": "Arsenal", "AwayTeam": "Coventry"}]
    respx_mock.get(format_season_url(2026)).respond(json=fixtures)

    # Act & Assert
    with httpx.Client() as client:
        assert fetch_season_fixtures(client, 2026) == fixtures


def test_fetch_season_fixtures_raises_on_error_status(respx_mock: respx.MockRouter) -> None:
    # Arrange
    respx_mock.get(format_season_url(2026)).respond(status_code=500)

    # Act & Assert
    with httpx.Client() as client, pytest.raises(httpx.HTTPStatusError):
        fetch_season_fixtures(client, 2026)


def test_fetch_season_fixtures_raises_when_response_is_not_json(
    respx_mock: respx.MockRouter,
) -> None:
    # Arrange
    respx_mock.get(format_season_url(2026)).respond(text="not-json")

    # Act & Assert
    with httpx.Client() as client, pytest.raises(json.JSONDecodeError):
        fetch_season_fixtures(client, 2026)
