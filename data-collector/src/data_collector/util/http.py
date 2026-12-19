from collections.abc import Callable, Mapping
from typing import Any

import httpx

HTTP_TIMEOUT_SECONDS = 30


def create_http_client(
    base_url: str = "",
    headers: Mapping[str, str] | None = None,
    follow_redirects: bool = False,
    event_hooks: Mapping[str, list[Callable[..., Any]]] | None = None,
) -> httpx.Client:
    """Return an HTTP client with the settings that are the same for every source."""
    return httpx.Client(
        base_url=base_url,
        headers=headers,
        timeout=HTTP_TIMEOUT_SECONDS,
        follow_redirects=follow_redirects,
        event_hooks=event_hooks,
    )
