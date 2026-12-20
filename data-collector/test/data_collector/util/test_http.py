import httpx
import pytest
import respx

from data_collector.util.http import HTTP_TIMEOUT_SECONDS, create_http_client


def test_create_http_client_uses_timeout() -> None:
    # Act
    with create_http_client() as client:
        # Assert
        assert client.timeout == httpx.Timeout(HTTP_TIMEOUT_SECONDS)


def test_create_http_client_passes_base_url_headers_and_event_hooks(
    respx_mock: respx.MockRouter,
) -> None:
    # Arrange
    route = respx_mock.get("https://test-base-url.com/test-path").respond(status_code=200)
    responses: list[httpx.Response] = []

    # Act
    with create_http_client(
        base_url="https://test-base-url.com",
        headers={"test-header": "test-header-value"},
        event_hooks={"response": [responses.append]},
    ) as client:
        client.get("/test-path")

    # Assert
    assert route.calls.last.request.headers["test-header"] == "test-header-value"
    assert len(responses) == 1


@pytest.mark.parametrize(
    # Arrange
    ("follow_redirects", "expected_status_code"),
    [(False, 301), (True, 200)],
)
def test_create_http_client_follows_redirects_only_when_asked(
    respx_mock: respx.MockRouter, follow_redirects: bool, expected_status_code: int
) -> None:
    # Arrange
    respx_mock.get("https://test-base-url.com/test-path").respond(
        status_code=301, headers={"Location": "https://test-base-url2.com/test-path"}
    )
    respx_mock.get("https://test-base-url2.com/test-path").respond(status_code=200)

    # Act
    with create_http_client(follow_redirects=follow_redirects) as client:
        response = client.get("https://test-base-url.com/test-path")

    # Assert
    assert response.status_code == expected_status_code
