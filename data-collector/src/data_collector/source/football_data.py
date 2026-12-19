import httpx

BASE_URL = "https://football-data.co.uk/mmz4281"
LEAGUE_CODE = "E0"
FIRST_AVAILABLE_SEASON = 1993
FIRST_SEASON_WITH_STATS = 2000


def format_season_code(start_year: int) -> str:
    """Return the season code given the start year of the season."""
    return f"{(start_year % 100):02d}{((start_year + 1) % 100):02d}"


def format_season_url(start_year: int) -> str:
    """Return season data URL given the start year of the season."""
    return f"{BASE_URL}/{format_season_code(start_year)}/{LEAGUE_CODE}.csv"


def fetch_season_data(client: httpx.Client, start_year: int) -> bytes:
    """Download the CSV with season data given the start year of the season."""
    response = client.get(format_season_url(start_year))
    response.raise_for_status()
    return response.content
