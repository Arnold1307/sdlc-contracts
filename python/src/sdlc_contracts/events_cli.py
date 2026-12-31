"""Ereignisse prüfen und zustellen: ein Weg für alle Werkzeuge der Kette.

Aufruf:
    sdlc-events check <datei.jsonl> …
    sdlc-events send <datei.jsonl> … --url https://… [--state out/sent.txt]

check prüft Umschlag und, wenn es ein Schema gibt, den Inhalt. Braucht das Extra `check` (jsonschema).
send prüft den Umschlag und stellt an company-mcp zu. Zugestellte Kennungen stehen in der State-Datei, ein zweiter
Lauf sendet sie nicht noch einmal. Token und Mandant kommen nur aus SDLC_EVENTS_TOKEN und SDLC_TENANT_ID.

Exit-Code: 0 = in Ordnung, 1 = Befund oder nicht alles zugestellt, 2 = Aufruffehler.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .events import SdlcEvent

EVENTS_PATH = "/api/v1/events"
LOOPBACK = {"localhost", "127.0.0.1", "::1"}
ATTEMPTS, TIMEOUT_SECONDS = 3, 10


def schema_folder() -> Path:
    """Im installierten Paket liegen die Schemas daneben, im Repo in der Wurzel."""
    packaged = Path(__file__).parent / "schemas"
    return packaged if packaged.is_dir() else Path(__file__).resolve().parents[3] / "schemas"


def read(paths: list[Path]) -> Iterator[tuple[str, dict]]:
    for path in paths:
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            yield str(path), json.loads(text)
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if line.strip():
                yield f"{path}:{number}", json.loads(line)


def check(paths: list[Path]) -> tuple[list[str], int, set[str]]:
    """Befunde, Anzahl der Ereignisse und Typen ohne eigenes Payload-Schema."""
    import jsonschema

    folder = schema_folder()
    envelope = jsonschema.Draft202012Validator(json.loads((folder / "sdlc-event-v1.schema.json").read_text("utf-8")))
    payloads, problems, unknown, count = {}, [], set(), 0
    for where, event in read(paths):
        count += 1
        found = [("Umschlag", error) for error in envelope.iter_errors(event)]
        if not found:
            kind = event["event_type"]
            path = folder / "payloads" / f"{kind.replace('.', '-').replace('_', '-')}.payload.schema.json"
            if kind not in payloads and path.is_file():
                payloads[kind] = jsonschema.Draft202012Validator(json.loads(path.read_text("utf-8")))
            if kind in payloads:
                found = [(kind, error) for error in payloads[kind].iter_errors(event["payload"])]
            else:
                unknown.add(kind)
        # error.message enthält den Wert. Der könnte vertraulich sein, deshalb nur Ort und Regel.
        problems += [f"{where}: {part}, Feld {'/'.join(map(str, error.absolute_path)) or '(Wurzel)'}: "
                     f"verletzt {error.validator}" for part, error in found]
    return problems, count, unknown


def endpoint(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in LOOPBACK):
        raise ValueError("--url braucht https, http geht nur für localhost")
    path = parsed.path.rstrip("/")
    return parsed._replace(path=path if path.endswith(EVENTS_PATH) else path + EVENTS_PATH).geturl()


class _NoRedirect(HTTPRedirectHandler):
    """Ein Redirect könnte das Token an einen fremden Host geben."""

    def redirect_request(self, *args, **kwargs):
        return None


def _post(url: str, token: str, tenant: str, event: dict) -> int:
    headers = {"Content-Type": "application/json", "X-Company-Mcp-Token": token, "X-SDLC-Tenant-Id": tenant}
    request = Request(url, json.dumps(event, ensure_ascii=False).encode(), headers)
    try:
        with build_opener(_NoRedirect).open(request, timeout=TIMEOUT_SECONDS) as response:
            return response.status
    except HTTPError as error:
        return error.code
    except (URLError, TimeoutError):
        return 0


def deliver(event: dict, post: Callable[[dict], int], sleep: Callable[[float], None] = time.sleep) -> int:
    """Wiederholt nur, was sich durch Warten bessern kann. Doppelte erkennt der Empfänger an der event_id."""
    status = 0
    for attempt in range(ATTEMPTS):
        if attempt:
            sleep(2 ** attempt)
        status = post(event)
        if status and status != 429 and status < 500:
            break
    return status


def _send(args) -> int:
    token, tenant = os.environ.get("SDLC_EVENTS_TOKEN"), os.environ.get("SDLC_TENANT_ID")
    if not token or not tenant:
        raise ValueError("SDLC_EVENTS_TOKEN oder SDLC_TENANT_ID fehlt")
    url = endpoint(args.url)
    done = set(args.state.read_text("utf-8").split()) if args.state.is_file() else set()
    items = list(read(args.files))
    for _, event in items:
        SdlcEvent.from_dict(event)
    args.state.parent.mkdir(parents=True, exist_ok=True)
    sent = failed = 0
    with args.state.open("a", encoding="utf-8") as state:
        for where, event in items:
            if event["event_id"] in done:
                continue
            status = deliver(event, lambda item: _post(url, token, tenant, item))
            if 200 <= status < 300:
                state.write(event["event_id"] + "\n")
                state.flush()
                done.add(event["event_id"])
                sent += 1
            else:
                failed += 1
                print(f"{where}: {event['event_type']} nicht zugestellt ({status or 'keine Verbindung'})", file=sys.stderr)
    print(f"{sent} zugestellt, {failed} offen, {len(items) - sent - failed} schon vorher zugestellt")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="sdlc-events", description="Ereignisse prüfen und zustellen")
    commands = parser.add_subparsers(dest="command", required=True)
    checking = commands.add_parser("check", help="gegen die Schemas prüfen")
    checking.add_argument("files", nargs="+", type=Path)
    sending = commands.add_parser("send", help="an company-mcp zustellen")
    sending.add_argument("files", nargs="+", type=Path)
    sending.add_argument("--url", required=True)
    sending.add_argument("--state", type=Path, default=Path("out/events-sent.txt"))
    args = parser.parse_args(argv)
    try:
        if args.command == "send":
            return _send(args)
        problems, count, unknown = check(args.files)
    except ModuleNotFoundError:
        print('jsonschema fehlt: pip install "sdlc-contracts[check]"', file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem)
    for kind in sorted(unknown):
        print(f"Hinweis: {kind} hat noch kein Payload-Schema")
    print(f"{count} Ereignisse, {len(problems)} Befunde")
    return 1 if problems else 0


def run() -> None:
    sys.exit(main(sys.argv[1:]))


if __name__ == "__main__":
    run()
