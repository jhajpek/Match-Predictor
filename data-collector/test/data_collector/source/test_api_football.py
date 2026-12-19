from collections.abc import Callable
from typing import Any

import httpx
import pytest
import respx

from data_collector.source import api_football
from data_collector.source.api_football import (
    BASE_URL,
    RATE_LIMIT_WAIT_SECONDS,
    ApiFootballError,
    create_api_football_client,
    fetch,
    fetch_fixtures,
    fetch_injuries,
    fetch_teams,
    wait_if_rate_limit_reached,
)


def create_body(response: list[Any], errors: Any = None, total_pages: int = 1) -> dict[str, Any]:
    """Return a response body in the same shape as API-Football returns it."""
    return {
        "errors": [] if errors is None else errors,
        "results": len(response),
        "paging": {"current": 1, "total": total_pages},
        "response": response,
    }


def record_sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Replace time.sleep with a function that only records how long it was asked to sleep."""
    sleeps: list[float] = []
    monkeypatch.setattr(api_football.time, "sleep", sleeps.append)
    return sleeps


@pytest.mark.parametrize(
    # Arrange
    ("headers", "expected_sleeps"),
    [
        ({"x-ratelimit-remaining": "0"}, [RATE_LIMIT_WAIT_SECONDS]),
        ({"x-ratelimit-remaining": "1"}, []),
        ({}, []),
    ],
)
def test_wait_if_rate_limit_reached(
    monkeypatch: pytest.MonkeyPatch, headers: dict[str, str], expected_sleeps: list[float]
) -> None:
    # Arrange
    sleeps = record_sleeps(monkeypatch)
    response = httpx.Response(200, headers=headers)

    # Act
    wait_if_rate_limit_reached(response)

    # Assert
    assert sleeps == expected_sleeps


def test_create_api_football_client_returns_client_who_has_api_key_in_headers(
    respx_mock: respx.MockRouter,
) -> None:
    # Arrange
    route = respx_mock.get(f"{BASE_URL}/status").respond(json=create_body([]))

    # Act
    with create_api_football_client("test-key") as client:
        client.get("/status")

    # Assert
    assert route.calls.last.request.headers["x-apisports-key"] == "test-key"


def test_create_api_football_client_returns_client_who_waits_when_rate_limit_is_reached(
    monkeypatch: pytest.MonkeyPatch, respx_mock: respx.MockRouter
) -> None:
    # Arrange
    sleeps = record_sleeps(monkeypatch)
    respx_mock.get(f"{BASE_URL}/status").respond(
        json=create_body([]), headers={"x-ratelimit-remaining": "0"}
    )

    # Act
    with create_api_football_client("test-key") as client:
        client.get("/status")

    # Assert
    assert sleeps == [RATE_LIMIT_WAIT_SECONDS]


def test_fetch_returns_body(respx_mock: respx.MockRouter) -> None:
    # Arrange
    body = create_body([{"test-team": {"id": 1}}])
    respx_mock.get(f"{BASE_URL}/teams", params={"league": "39"}).respond(json=body)

    # Act & Assert
    with httpx.Client(base_url=BASE_URL) as client:
        assert fetch(client, "/teams", {"league": 39}) == body


@pytest.mark.parametrize(
    # Arrange
    "errors",
    [
        {"plan": "Free plans do not have access to this season, try from 2022 to 2024."},
        {"rateLimit": "Too many requests. You have reached your per-minute request limit."},
        ["first test error", "second test error"],
    ],
)
def test_fetch_raises_api_football_error_when_body_has_errors(
    respx_mock: respx.MockRouter, errors: Any
) -> None:
    # Arrange
    respx_mock.get(f"{BASE_URL}/teams").respond(json=create_body([], errors=errors))

    # Act & Assert
    with httpx.Client(base_url=BASE_URL) as client, pytest.raises(ApiFootballError):
        fetch(client, "/teams", {})


def test_fetch_raises_api_football_error_when_response_has_more_pages(
    respx_mock: respx.MockRouter,
) -> None:
    # Arrange
    respx_mock.get(f"{BASE_URL}/fixtures").respond(json=create_body([], total_pages=2))

    # Act & Assert
    with (
        httpx.Client(base_url=BASE_URL) as client,
        pytest.raises(ApiFootballError, match="pagination is not supported"),
    ):
        fetch(client, "/fixtures", {})


def test_fetch_raises_http_status_error_on_error_status(respx_mock: respx.MockRouter) -> None:
    # Arrange
    respx_mock.get(f"{BASE_URL}/fixtures").respond(status_code=500)

    # Act & Assert
    with httpx.Client(base_url=BASE_URL) as client, pytest.raises(httpx.HTTPStatusError):
        fetch(client, "/fixtures", {})


@pytest.mark.parametrize(
    # Arrange
    ("fetch_function", "endpoint"),
    [
        (fetch_teams, "/teams"),
        (fetch_injuries, "/injuries"),
        (fetch_fixtures, "/fixtures"),
    ],
)
def test_fetch_season_data_uses_league_and_season_params(
    respx_mock: respx.MockRouter,
    fetch_function: Callable[[httpx.Client, int, int], dict[str, Any]],
    endpoint: str,
) -> None:
    # Arrange
    route = respx_mock.get(
        f"{BASE_URL}{endpoint}", params={"league": "39", "season": "2024"}
    ).respond(json=create_body([]))

    # Act
    with httpx.Client(base_url=BASE_URL) as client:
        fetch_function(client, 39, 2024)

    # Assert
    assert route.call_count == 1
