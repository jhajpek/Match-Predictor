from datetime import UTC, datetime, tzinfo

import pytest

from data_collector.util import season
from data_collector.util.season import get_current_season_start_year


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

    monkeypatch.setattr(season, "datetime", FixedDatetime)

    # Act & Assert
    assert get_current_season_start_year() == expected_start_year
