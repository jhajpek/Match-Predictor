from datetime import UTC, datetime

SEASON_START_MONTH = 8


def get_current_season_start_year() -> int:
    """Return the start year of the season that is being played today using UTC."""
    today = datetime.now(UTC).date()
    return today.year if today.month >= SEASON_START_MONTH else today.year - 1
