from typing import Any

import httpx

BASE_URL = "https://fixturedownload.com/feed/json"
LEAGUE_CODE = "epl"


def format_season_url(start_year: int) -> str:
    """Return the URL of the season fixtures given the start year of the season."""
    return f"{BASE_URL}/{LEAGUE_CODE}-{start_year}"


def fetch_season_fixtures(client: httpx.Client, start_year: int) -> list[dict[str, Any]]:
    """Return all fixtures of the season given the start year of the season."""
    response = client.get(format_season_url(start_year))
    response.raise_for_status()
    return response.json()
