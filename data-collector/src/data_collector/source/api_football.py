import time
from collections.abc import Callable
from typing import Any

import httpx

BASE_URL = "https://v3.football.api-sports.io"
HTTP_TIMEOUT_SECONDS = 30
REQUESTS_PER_MINUTE = 10

PREMIER_LEAGUE_ID = 39
FA_CUP_ID = 45
LEAGUE_CUP_ID = 48
CHAMPIONS_LEAGUE_ID = 2
EUROPA_LEAGUE_ID = 3
CONFERENCE_LEAGUE_ID = 848

FIRST_FREE_PLAN_SEASON = 2022
LAST_FREE_PLAN_SEASON = 2024


class ApiFootballError(Exception):
    """API-Football returned errors in the body of a successful HTTP response."""


def create_throttle(
    min_interval_seconds: float,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[httpx.Request], None]:
    """Return a request hook that waits until min_interval_seconds passed since the last request."""
    last_request_time: float | None = None

    def throttle(request: httpx.Request) -> None:
        nonlocal last_request_time
        if last_request_time is not None:
            remaining = min_interval_seconds - (clock() - last_request_time)
            if remaining > 0:
                sleep(remaining)
        last_request_time = clock()

    return throttle


def create_api_football_client(api_key: str) -> httpx.Client:
    """Return a HTTP client for API-Football endpoints.

    Every request is authenticated and respects the free plan rate limit.
    """
    return httpx.Client(
        base_url=BASE_URL,
        headers={"x-apisports-key": api_key},
        timeout=HTTP_TIMEOUT_SECONDS,
        event_hooks={"request": [create_throttle(60.0 / REQUESTS_PER_MINUTE)]},
    )


def fetch(client: httpx.Client, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
    """Return the whole response body of an endpoint.

    API-Football reports errors like plan restrictions with HTTP 200 and an "errors" field in the
    body, so they are checked separately from the HTTP status. Responses with more than one page
    are rejected. If there are too many pages, daily limit of requests could be reached and
    throttling would make data collection way longer.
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
