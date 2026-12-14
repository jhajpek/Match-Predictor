from datetime import UTC, datetime, tzinfo

import httpx
import pytest
import respx

from data_collector.source import football_data
from data_collector.source.football_data import (
    fetch_season_data,
    format_season_code,
    format_season_url,
    get_current_season_start_year,
)


@pytest.mark.parametrize(
    # Arrange
    ("now", "expected_start_year"),
    [
        (datetime(2025, 1, 1, tzinfo=UTC), 2024),
        (datetime(2025, 7, 31, 23, 30, tzinfo=UTC), 2024),
        (datetime(2025, 8, 1, tzinfo=UTC), 2025),
        (datetime(2025, 12, 31, tzinfo=UTC), 2025),
    ],
)
def test_get_current_season_start_year(
    monkeypatch: pytest.MonkeyPatch, now: datetime, expected_start_year: int
) -> None:
    # Arrange
    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            return now.astimezone(tz)

    monkeypatch.setattr(football_data, "datetime", FixedDatetime)

    # Act & Assert
    assert get_current_season_start_year() == expected_start_year


@pytest.mark.parametrize(
    # Arrange
    ("start_year", "expected_code"),
    [
        (1993, "9394"),
        (1995, "9596"),
        (1999, "9900"),
        (2000, "0001"),
        (2008, "0809"),
        (2024, "2425"),
    ],
)
def test_format_season_code(start_year: int, expected_code: str) -> None:
    # Act & Assert
    assert format_season_code(start_year) == expected_code


@pytest.mark.parametrize(
    # Arrange
    ("start_year", "expected_url"),
    [
        (1994, "https://football-data.co.uk/mmz4281/9495/E0.csv"),
        (1999, "https://football-data.co.uk/mmz4281/9900/E0.csv"),
        (2003, "https://football-data.co.uk/mmz4281/0304/E0.csv"),
        (2025, "https://football-data.co.uk/mmz4281/2526/E0.csv"),
    ],
)
def test_format_season_url(start_year: int, expected_url: str) -> None:
    # Act & Assert
    assert format_season_url(start_year) == expected_url


def test_fetch_season_data_returns_content(respx_mock: respx.MockRouter) -> None:
    # Arrange
    content = b"test-content"
    respx_mock.get(format_season_url(2024)).respond(content=content)

    # Act & Assert
    with httpx.Client() as client:
        assert fetch_season_data(client, 2024) == content


def test_fetch_season_data_raises_on_error_status(respx_mock: respx.MockRouter) -> None:
    # Arrange
    respx_mock.get(format_season_url(2024)).respond(status_code=500)

    # Act & Assert
    with httpx.Client() as client, pytest.raises(httpx.HTTPStatusError):
        fetch_season_data(client, 2024)
