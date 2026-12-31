"""Small standard-library client for reading company-mcp event-feed pages."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

_EVENT_TYPE = re.compile(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*")
_MAX_LIMIT = 500
_MAX_TYPES = 50


class FeedHttpError(Exception):
    """Non-success HTTP response; deliberately excludes the request token and body."""

    def __init__(self, status_code: int):
        self.status_code = status_code
        super().__init__(f"Event feed returned HTTP {status_code}")


class FeedProtocolError(Exception):
    """Invalid or malformed event-feed response."""


@dataclass(frozen=True)
class FeedPage:
    events: tuple[dict, ...]
    next_cursor: int
    has_more: bool


class EventFeedClient:
    def __init__(self, base_url: str, token: str, timeout: float = 10.0):
        parts = urlsplit(base_url)
        if (
            parts.scheme not in {"http", "https"}
            or not parts.hostname
            or parts.username is not None
            or parts.password is not None
        ):
            raise ValueError("base_url must be an HTTP(S) URL without credentials")
        if parts.query or parts.fragment:
            raise ValueError("base_url cannot contain a query or fragment")
        if not isinstance(token, str) or not token.strip():
            raise ValueError("service token is required")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self._base_url = urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", ""))
        self._token = token
        self._timeout = timeout

    def read_page(
        self,
        after: int = 0,
        limit: int = 100,
        types: Sequence[str] | None = None,
        service: str | None = None,
        environment: str | None = None,
        spec_ref: str | None = None,
    ) -> FeedPage:
        if isinstance(after, bool) or not isinstance(after, int) or after < 0:
            raise ValueError("after must be a non-negative integer")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= _MAX_LIMIT:
            raise ValueError(f"limit must be between 1 and {_MAX_LIMIT}")
        event_types = tuple(types or ())
        if len(event_types) > _MAX_TYPES or any(
            not isinstance(event_type, str) or not _EVENT_TYPE.fullmatch(event_type)
            for event_type in event_types
        ):
            raise ValueError(f"types must contain at most {_MAX_TYPES} valid event types")

        query: list[tuple[str, str | int]] = [("types", value) for value in event_types]
        query.extend((("after", after), ("limit", limit)))
        for key, value in (("service", service), ("environment", environment), ("spec_ref", spec_ref)):
            if value is not None:
                query.append((key, value))
        url = f"{self._base_url}/api/v1/events?{urlencode(query)}"
        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "X-Company-Mcp-Token": self._token,
            },
            method="GET",
        )
        try:
            with urlopen(request, timeout=self._timeout) as response:
                body = response.read()
        except HTTPError as error:
            raise FeedHttpError(error.code) from None
        return self._parse_page(body)

    def iter_pages(
        self,
        after: int = 0,
        limit: int = 100,
        types: Sequence[str] | None = None,
        service: str | None = None,
        environment: str | None = None,
        spec_ref: str | None = None,
    ) -> Iterator[FeedPage]:
        cursor = after
        while True:
            page = self.read_page(cursor, limit, types, service, environment, spec_ref)
            yield page
            if not page.has_more:
                return
            if page.next_cursor <= cursor:
                raise FeedProtocolError("has_more was true but the cursor did not advance")
            cursor = page.next_cursor

    @staticmethod
    def _parse_page(body: bytes) -> FeedPage:
        try:
            payload = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise FeedProtocolError("Event feed returned invalid JSON") from error
        if not isinstance(payload, dict):
            raise FeedProtocolError("Event feed page must be an object")
        events = payload.get("events")
        next_cursor = payload.get("next_cursor")
        has_more = payload.get("has_more")
        if (
            not isinstance(events, list)
            or any(not isinstance(event, dict) for event in events)
            or isinstance(next_cursor, bool)
            or not isinstance(next_cursor, int)
            or next_cursor < 0
            or not isinstance(has_more, bool)
        ):
            raise FeedProtocolError("Event feed returned an invalid page")
        return FeedPage(tuple(events), next_cursor, has_more)
