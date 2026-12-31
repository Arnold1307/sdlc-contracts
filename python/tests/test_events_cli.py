"""CLI `sdlc-events`: Ereignisse prüfen und zustellen."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from sdlc_contracts.events_cli import deliver, endpoint, main

VALID = Path(__file__).resolve().parents[2] / "fixtures" / "events" / "valid"


def _event(name="release-blocked.json"):
    return json.loads((VALID / name).read_text("utf-8"))


def _write(tmp_path, *events):
    path = tmp_path / "events.jsonl"
    path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n", encoding="utf-8")
    return path


def test_all_valid_fixtures_pass(capsys):
    assert main(["check", *map(str, sorted(VALID.glob("*.json")))]) == 0
    assert "0 Befunde" in capsys.readouterr().out


def test_wrong_payload_is_reported_without_its_value(tmp_path, capsys):
    event = _event()
    event["payload"]["environment"] = "geheimer-wert"
    assert main(["check", str(_write(tmp_path, _event(), event))]) == 1
    out = capsys.readouterr().out
    assert "events.jsonl:2: release.blocked, Feld environment" in out and "geheimer-wert" not in out


def test_unknown_type_is_a_hint(tmp_path, capsys):
    event = _event() | {"event_type": "neu.typ"}
    assert main(["check", str(_write(tmp_path, event))]) == 0
    assert "neu.typ hat noch kein" in capsys.readouterr().out


@pytest.mark.parametrize("url, expected", [
    ("https://mcp.example.org", "https://mcp.example.org/api/v1/events"),
    ("http://localhost:8080/api/v1/events", "http://localhost:8080/api/v1/events"),
    ("http://mcp.example.org", None), ("file:///etc/passwd", None)])
def test_token_only_travels_encrypted_or_locally(url, expected):
    if expected:
        assert endpoint(url) == expected
    else:
        with pytest.raises(ValueError):
            endpoint(url)


@pytest.mark.parametrize("answers, status, calls", [
    ([201], 201, 1), ([503, 0, 200], 200, 3), ([400, 200], 400, 1), ([500, 500, 500, 200], 500, 3), ([429, 202], 202, 2)])
def test_only_temporary_errors_are_retried(answers, status, calls):
    seen = []

    def post(event):
        seen.append(event)
        return answers[len(seen) - 1]

    assert deliver({}, post, sleep=lambda _: None) == status
    assert len(seen) == calls


@pytest.fixture
def server():
    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            received.append((self.path, self.headers["X-Company-Mcp-Token"], self.headers["X-SDLC-Tenant-Id"]))
            if body["event_type"] == "risk.accepted":
                self.send_response(302)
                self.send_header("Location", "/fremd")
            else:
                self.send_response(201)
            self.end_headers()

        def log_message(self, *args):
            pass

    http = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{http.server_port}", received
    http.shutdown()
    http.server_close()


def test_send_delivers_each_event_once(tmp_path, monkeypatch, capsys, server):
    url, received = server
    monkeypatch.setenv("SDLC_EVENTS_TOKEN", "test-token")
    monkeypatch.setenv("SDLC_TENANT_ID", "demo")
    call = ["send", str(_write(tmp_path, _event())), "--url", url, "--state", str(tmp_path / "s/sent.txt")]
    assert main(call) == 0
    assert main(call) == 0
    assert received == [("/api/v1/events", "test-token", "demo")]
    assert "test-token" not in capsys.readouterr().out


def test_redirects_are_not_followed(tmp_path, monkeypatch, server):
    url, received = server
    monkeypatch.setenv("SDLC_EVENTS_TOKEN", "test-token")
    monkeypatch.setenv("SDLC_TENANT_ID", "demo")
    path = _write(tmp_path, _event("risk-accepted.json"))
    assert main(["send", str(path), "--url", url, "--state", str(tmp_path / "sent.txt")]) == 1
    assert [path for path, _, _ in received] == ["/api/v1/events"]


@pytest.mark.parametrize("missing", ["SDLC_EVENTS_TOKEN", "SDLC_TENANT_ID"])
def test_send_needs_token_and_tenant(tmp_path, monkeypatch, missing):
    monkeypatch.setenv("SDLC_EVENTS_TOKEN", "test-token")
    monkeypatch.setenv("SDLC_TENANT_ID", "demo")
    monkeypatch.delenv(missing)
    assert main(["send", str(_write(tmp_path, _event())), "--url", "http://localhost"]) == 2
