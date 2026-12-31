"""Specs im Format factory-spec/v1 als Dateien führen, ohne SpecLab-Server.

Aufruf:
    sdlc-spec new <ref> <titel>              Entwurf unter specs/<ref>.md anlegen
    sdlc-spec seal <datei>                   Prüfsumme nach einer Änderung neu setzen
    sdlc-spec approve <datei> --by <person>  freigeben und in specs/approvals.json festhalten
    sdlc-spec check                          alle Specs prüfen (für die CI)
    sdlc-spec commit-msg <datei>             Git-Hook: nennt der Commit eine freigegebene Spec?

Eine Freigabe gilt für genau einen Inhalt. Ändert sich eine freigegebene Spec, setzt `seal` sie auf die
nächste Version und zurück auf Entwurf.

Grenze: `approve` hält einen Namen fest, es beweist keine Identität. Belastbar wird die Freigabe, wenn die
Änderung an specs/ über einen Pull Request mit Review einer zweiten Person läuft.

Exit-Code: 0 = in Ordnung, 1 = Befund, 2 = Aufruffehler.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

from sdlc_contracts.checksum import digest_of_body, normalize, split_frontmatter
from sdlc_contracts.factory_spec import FORMAT, FactorySpec, FactorySpecError, parse

APPROVALS = "approvals.json"
PLACEHOLDER = "TODO"

# Komma und Leerzeichen trennen im Trailer `Spec-Ref:` mehrere Kennungen.
_REF_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_TRAILER_RE = re.compile(r"^Spec-Ref:\s*(.+?)\s*$", re.MULTILINE | re.IGNORECASE)
_NO_OWN_CHANGE_RE = re.compile(r"(Merge |fixup! |squash! |amend! )")

_BODY = f"""
## Ziel

{PLACEHOLDER}: Was ist danach für wen besser?

## Nicht-Ziele

- {PLACEHOLDER}: Was gehört bewusst nicht dazu?

## Akzeptanzkriterien

### AK-1

- **Gegeben** {PLACEHOLDER}
- **Wenn** {PLACEHOLDER}
- **Dann** {PLACEHOLDER}
"""


class CliError(Exception):
    """Befund, den die Person am Terminal beheben kann."""


def _read(path: Path) -> str:
    try:
        return path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise CliError(f"{path}: nicht lesbar ({e})") from e


def _frontmatter(path: Path, text: str) -> tuple[dict[str, str], str]:
    parts = split_frontmatter(normalize(text))
    if parts is None:
        raise CliError(f"{path}: kein Frontmatter, also keine {FORMAT}-Datei")
    fields = {key.strip(): value.strip() for key, _, value in (line.partition(":") for line in parts[0].split("\n"))}
    return fields, parts[1]


def _rewrite(path: Path, text: str, **values: str) -> None:
    """Ersetzt Frontmatter-Werte. Körper und Zeilenenden bleiben, wie sie sind."""
    eol = "\r\n" if "\r\n" in text else "\n"
    block, body = split_frontmatter(normalize(text))
    for key, value in values.items():
        line = f"{key}: {value}"
        block, count = re.subn(rf"^{key}:.*$", lambda _: line, block, count=1, flags=re.MULTILINE)
        if not count:
            block += "\n" + line
    path.write_bytes(f"---\n{block}\n---\n{body}".replace("\n", eol).encode("utf-8"))


def _parse(path: Path) -> FactorySpec:
    try:
        return parse(_read(path))
    except FactorySpecError as e:
        raise CliError(f"{path}: {e}") from e


def _load_approvals(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        entries = json.loads(path.read_text("utf-8-sig"))
        if not all({"ref", "version", "by", "at"} <= entry.keys() for entry in entries):
            raise ValueError("jeder Eintrag braucht ref, version, by und at")
    except (OSError, ValueError, AttributeError, TypeError) as e:
        raise CliError(f"{path}: keine gültige Freigabeliste ({e})") from e
    return entries


def _find_specs(directory: Path) -> list[Path]:
    """Nur Dateien, die sich als factory-spec/v1 ausweisen; andere Markdown-Dateien bleiben unbeachtet."""
    found = []
    for path in sorted(directory.rglob("*.md")):
        parts = split_frontmatter(normalize(_read(path)))
        if parts and re.search(r"^format:\s*'?factory-spec/", parts[0], re.MULTILINE):
            found.append(path)
    return found


def new(ref: str, title: str, directory: Path) -> Path:
    if not _REF_RE.fullmatch(ref):
        raise CliError(f"Kennung {ref!r} ist ungültig: erlaubt sind Buchstaben, Ziffern, Punkt, _ und -")
    if not title.strip() or "\n" in title:
        raise CliError("Der Titel darf nicht leer sein und keinen Zeilenumbruch enthalten")
    path = directory / f"{ref}.md"
    if path.exists():
        raise CliError(f"{path} existiert bereits")
    quoted = title.strip().replace("'", "''")
    directory.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        f"---\nformat: {FORMAT}\nref: '{ref}'\ntitle: '{quoted}'\nversion: 1\nstate: draft\n"
        f"checksum: {digest_of_body(_BODY)}\n---\n{_BODY}".encode("utf-8"))
    return path


def seal(path: Path) -> FactorySpec:
    text = _read(path)
    fields, body = _frontmatter(path, text)
    digest = digest_of_body(body)
    if fields.get("checksum") != digest:
        values = {"checksum": digest}
        if fields.get("state") == "approved":
            if not fields.get("version", "").isdecimal():
                raise CliError(f"{path}: version ist keine ganze Zahl")
            values |= {"state": "draft", "version": str(int(fields["version"]) + 1)}
        _rewrite(path, text, **values)
    return _parse(path)


def approve(path: Path, by: str, at: str | None, approvals_file: Path) -> FactorySpec:
    if not by.strip():
        raise CliError("--by braucht einen Namen")
    entries = _load_approvals(approvals_file)
    text = _read(path)
    fields, body = _frontmatter(path, text)
    if PLACEHOLDER in body:
        raise CliError(f"{path}: enthält noch {PLACEHOLDER}; bitte zuerst ausfüllen")
    if fields.get("state") == "approved":
        if fields.get("checksum") != digest_of_body(body):
            raise CliError(f"{path}: nach der Freigabe geändert; zuerst `sdlc-spec seal {path}` für eine neue Version")
        spec = _parse(path)
    else:
        spec = seal(path)
        if any(e["ref"] == spec.ref and e["version"] == spec.version for e in entries):
            raise CliError(f"{spec.ref} v{spec.version} ist bereits freigegeben; bitte die Version erhöhen")
        _rewrite(path, _read(path), state="approved")
        spec = _parse(path)
    if not any(e["ref"] == spec.ref and e["version"] == spec.version and e["by"] == by.strip() for e in entries):
        stamp = at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        entries.append({"ref": spec.ref, "version": spec.version, "by": by.strip(), "at": stamp})
        approvals_file.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return spec


def check(directory: Path, approvals_file: Path) -> tuple[int, list[str]]:
    paths = _find_specs(directory)
    if not paths:
        raise CliError(f"keine Spec unter {directory}")
    recorded = {(e["ref"], e["version"]) for e in _load_approvals(approvals_file)}
    findings, seen = [], {}
    for path in paths:
        try:
            spec = parse(_read(path))
        except FactorySpecError as e:
            findings.append(f"{path}: {e}")
            continue
        if spec.ref in seen:
            findings.append(f"{path}: DUPLICATE_REF: {spec.ref} steht auch in {seen[spec.ref]}")
        seen.setdefault(spec.ref, path)
        if spec.state == "approved" and (spec.ref, spec.version) not in recorded:
            findings.append(f"{path}: NO_APPROVAL_RECORD: {spec.ref} v{spec.version} steht nicht in {approvals_file}")
    return len(paths), findings


def commit_msg(message_file: Path, directory: Path) -> list[str]:
    text = normalize(_read(message_file))
    text = re.split(r"^# -+ >8 -+$", text, maxsplit=1, flags=re.MULTILINE)[0]
    text = "\n".join(line for line in text.split("\n") if not line.startswith("#")).strip()
    if _NO_OWN_CHANGE_RE.match(text):
        return []
    refs = [ref.strip() for value in _TRAILER_RE.findall(text) for ref in value.split(",") if ref.strip()]
    if not refs:
        return ["Der Commit nennt keine Anforderung. Am Ende ergänzen: Spec-Ref: <Kennung>"]
    specs = {}
    for path in _find_specs(directory):
        try:
            spec = parse(_read(path))
        except FactorySpecError as e:
            # Eine defekte fremde Spec blockiert den Commit nicht; `check` meldet sie in der CI.
            print(f"Hinweis: {path}: {e}", file=sys.stderr)
            continue
        specs[spec.ref] = spec
    findings = []
    for ref in dict.fromkeys(refs):
        if ref not in specs:
            findings.append(f"Spec-Ref {ref}: keine gültige Spec unter {directory}")
        elif specs[ref].state != "approved":
            findings.append(f"Spec-Ref {ref}: v{specs[ref].version} ist noch nicht freigegeben")
    return findings


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sdlc-spec", description=f"Specs im Format {FORMAT} als Dateien führen")
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name: str, text: str) -> argparse.ArgumentParser:
        return sub.add_parser(name, help=text, description=text)

    def with_dir(target: argparse.ArgumentParser) -> None:
        target.add_argument("--dir", type=Path, default=Path("specs"), help="Ordner der Specs (Standard: specs)")

    p = command("new", "Entwurf anlegen")
    p.add_argument("ref")
    p.add_argument("title")
    with_dir(p)
    p = command("seal", "Prüfsumme nach einer Änderung neu setzen")
    p.add_argument("file", type=Path)
    p = command("approve", "Spec freigeben und die Person festhalten")
    p.add_argument("file", type=Path)
    p.add_argument("--by", required=True, help="Name der freigebenden Person")
    p.add_argument("--at", help="Zeitpunkt in ISO 8601 (Standard: jetzt)")
    p.add_argument("--approvals", type=Path, help=f"Freigabeliste (Standard: {APPROVALS} neben der Spec)")
    p = command("check", "Alle Specs prüfen")
    with_dir(p)
    p.add_argument("--approvals", type=Path, help=f"Freigabeliste (Standard: <dir>/{APPROVALS})")
    p = command("commit-msg", "Git-Hook: Bezug auf eine freigegebene Spec prüfen")
    p.add_argument("file", type=Path)
    with_dir(p)
    p.add_argument("--warn", action="store_true", help="nur hinweisen, den Commit nicht aufhalten")
    return parser


def main(argv: list[str]) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as e:
        return 0 if e.code == 0 else 2
    try:
        if args.command == "new":
            path = new(args.ref, args.title, args.dir)
            print(f"{path} angelegt. {PLACEHOLDER}-Stellen ausfüllen, dann: sdlc-spec approve {path} --by <Name>")
        elif args.command == "seal":
            spec = seal(args.file)
            print(f"{spec.ref} v{spec.version} ({spec.state}): Prüfsumme stimmt")
        elif args.command == "approve":
            spec = approve(args.file, args.by, args.at, args.approvals or args.file.parent / APPROVALS)
            print(f"{spec.ref} v{spec.version} freigegeben. Im Commit angeben: Spec-Ref: {spec.ref}")
        elif args.command == "check":
            count, findings = check(args.dir, args.approvals or args.dir / APPROVALS)
            print("\n".join(findings) if findings else f"OK: {count} Spec{'s' if count != 1 else ''} geprüft")
            return 1 if findings else 0
        else:
            findings = commit_msg(args.file, args.dir)
            for finding in findings:
                print(finding, file=sys.stderr)
            return 1 if findings and not args.warn else 0
    except CliError as e:
        print(e, file=sys.stderr)
        # Ein Hinweis-Hook hält den Commit auch dann nicht auf, wenn er selbst scheitert.
        return 0 if getattr(args, "warn", False) else 1
    return 0


def run() -> None:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))


if __name__ == "__main__":
    run()
