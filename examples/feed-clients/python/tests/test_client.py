import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit

import pytest

from sdlc_event_feed import EventFeedClient, FeedHttpError, FeedPage, FeedProtocolError

TOKEN = "cst-test-secret"


@pytest.fixture
def feed_server():
    requests = []
    responses = [
        {"events": [{"seq": 10, "event_id": "first"}], "next_cursor": 10, "has_more": True},
        {"events": [{"seq": 12, "event_id": "second"}], "next_cursor": 12, "has_more": False},
    ]

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append((self.path, self.headers.get("X-Company-Mcp-Token")))
            response = responses.pop(0)
            body = json.dumps(response).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, _format, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", requests
    finally:
        server.shutdown()
        thread.join(timeout=2)
        server.server_close()


def test_iter_pages_carries_cursor_and_scoped_token(feed_server):
    base_url, requests = feed_server
    client = EventFeedClient(base_url, TOKEN)

    pages = list(client.iter_pages(after=0, limit=1, types=["release.deployed"]))

    assert [page.next_cursor for page in pages] == [10, 12]
    assert [page.events[0]["event_id"] for page in pages] == ["first", "second"]
    assert all(token == TOKEN for _, token in requests)
    first_query = parse_qs(urlsplit(requests[0][0]).query)
    second_query = parse_qs(urlsplit(requests[1][0]).query)
    assert first_query["after"] == ["0"]
    assert second_query["after"] == ["10"]
    assert first_query["types"] == ["release.deployed"]


def test_rejects_invalid_query_before_request():
    client = EventFeedClient("http://localhost", TOKEN)

    with pytest.raises(ValueError):
        client.read_page(after=-1)
    with pytest.raises(ValueError):
        client.read_page(limit=501)
    with pytest.raises(ValueError):
        client.read_page(types=["Release.Deployed"])


def test_rejects_page_without_cursor_progress(feed_server):
    base_url, _ = feed_server
    client = EventFeedClient(base_url, TOKEN)
    client.read_page = lambda *_args, **_kwargs: FeedPage((), 0, True)

    with pytest.raises(FeedProtocolError, match="cursor did not advance"):
        list(client.iter_pages())


def test_http_error_does_not_expose_token():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_error(403)

        def log_message(self, _format, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        client = EventFeedClient(f"http://127.0.0.1:{server.server_port}", TOKEN)
        with pytest.raises(FeedHttpError) as error:
            client.read_page()
        assert error.value.status_code == 403
        assert TOKEN not in str(error.value)
    finally:
        server.shutdown()
        thread.join(timeout=2)
        server.server_close()
