import time
from typing import Any

import httpx

BASE_URL = "https://v3.football.api-sports.io"
HTTP_TIMEOUT_SECONDS = 30
RATE_LIMIT_WAIT_SECONDS = 60

PREMIER_LEAGUE_ID = 39
FA_CUP_ID = 45
LEAGUE_CUP_ID = 48
CHAMPIONS_LEAGUE_ID = 2
EUROPA_LEAGUE_ID = 3
CONFERENCE_LEAGUE_ID = 848

FIRST_FREE_PLAN_SEASON = 2022
LAST_FREE_PLAN_SEASON = 2024


class ApiFootballError(Exception):
    """API-Football errors returned in the body of a successful HTTP response."""


def wait_if_rate_limit_reached(response: httpx.Response) -> None:
    """Wait for the per-minute request limit to reset if the given response used it up.

    API-Football sends the number of requests left in the current minute in the
    x-ratelimit-remaining header, so the wait adapts to the limit of any plan.
    """
    x_ratelimit_remaining = response.headers.get("x-ratelimit-remaining")
    if x_ratelimit_remaining is not None and int(x_ratelimit_remaining) <= 0:
        time.sleep(RATE_LIMIT_WAIT_SECONDS)


def create_api_football_client(api_key: str) -> httpx.Client:
    """Return a HTTP client for API-Football endpoints.

    Every request requires an API-Football api key in headers and the client waits when
    the per-minute request limit is used up.
    """
    return httpx.Client(
        base_url=BASE_URL,
        headers={"x-apisports-key": api_key},
        timeout=HTTP_TIMEOUT_SECONDS,
        event_hooks={"response": [wait_if_rate_limit_reached]},
    )


def fetch(client: httpx.Client, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
    """Return the whole response body of an endpoint.

    API-Football reports errors like plan restrictions with HTTP 200 and an "errors" field in the
    body, so they are checked separately from the HTTP status. Responses with more than one page
    are rejected. If there are too many pages, daily limit of requests and the per-minute request
    limit could be reached quickly.
    """
    response = client.get(endpoint, params=params)
    response.raise_for_status()
    body = response.json()

    if body["errors"]:
        raise ApiFootballError(f"Request to {endpoint} with {params} failed: {body['errors']}")
    if body["paging"]["total"] > 1:
        raise ApiFootballError(
            f"Request to {endpoint} with {params} has {body['paging']['total']} pages, "
            "but pagination is not supported."
        )
    return body


def fetch_teams(client: httpx.Client, league_id: int, season: int) -> dict[str, Any]:
    """Return the teams that played in the league in the season."""
    return fetch(client, "/teams", {"league": league_id, "season": season})


def fetch_fixtures(client: httpx.Client, league_id: int, season: int) -> dict[str, Any]:
    """Return all fixtures of the league in the season."""
    return fetch(client, "/fixtures", {"league": league_id, "season": season})


def fetch_injuries(client: httpx.Client, league_id: int, season: int) -> dict[str, Any]:
    """Return all injuries and suspensions of the league in the season."""
    return fetch(client, "/injuries", {"league": league_id, "season": season})
