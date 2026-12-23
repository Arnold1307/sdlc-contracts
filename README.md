# sdlc-contracts

**Lokale Testdaten:** Dieses Vertrags-Repository hat keine Nutzerkonten oder
Login-UI. Verwende die synthetischen Gueltig-/Ungueltig-Fixtures unter
[`fixtures/`](fixtures/) und fuehre die Schema-Tests aus `tests/` aus; eine
Oberfläche zum Anmelden gibt es nicht. [Details](docs/local-demo.md).

Gemeinsame Formate zwischen SpecLab, ACTOR, ai-learning, company-mcp, company-brain und Pipeline. Dieses Repo ist die einzige Quelle für diese Formate.

> Einstieg: [Introduction](INTRODUCTION.md) · [Vertragsübersicht](docs/overview.svg) · [Event-Flow](docs/event-flow.md) · [Factory-Spec](docs/factory-spec-v1.md)

## So sieht es aus

![sdlc-spec: Entwurf anlegen, freigeben, prüfen und eine nachträgliche Änderung erkennen](docs/screenshots/sdlc-spec.png)

**Was du siehst:** Eine Anforderung lebt als Datei im Repo. Unfertige Specs lassen sich nicht freigeben, und eine Änderung nach der Freigabe fällt als `CHECKSUM_MISMATCH` auf. Anleitung: [Mit Dateien starten](docs/ohne-speclab-starten.md).

## Inhalt

- `docs/factory-spec-v1.md`: normative Beschreibung des Markdown-Formats `factory-spec/v1`
- `docs/observability-java.md`: gemeinsames Micrometer-/OTLP-Muster für Java-Dienste (WS-02)
- `docs/event-flow.md`: Ablauf der Ereignisse von `spec.approved` bis `release.deployed`, Zustellung und offene Punkte
- `docs/trailer-v1.md`: normative Trailer `Spec-Ref`, `Task-Ref`, `Assisted-by` für Commits und Pull Requests, Testbeleg `SPEC-21#AK-1` und Freigaben als Selbstauskunft. Konformität: `fixtures/trailers/`, `tests/test_trailers.py`
- `docs/feed-konsument.md`: Authentisierung, Cursor-Verarbeitung und Betriebsregeln für den company-mcp Feed
- `examples/feed-clients/`: getestete Java- und Python-HTTP-Beispiele für den Feed (ohne Cursor-Datenbank oder Retry-Policy)
- `schemas/`: JSON Schemas
  - `factory-spec-v1.schema.json`: kanonisches Modell `factory-spec/v1`
  - `sdlc-event-v1.schema.json` und `sdlc-receipt-v1.schema.json`: Ereignis-Umschlag und Empfangsbestätigung
  - `sdlc-evidence-v1.schema.json`: Nachweis pro Release, `sdlc-evidence/v1` (WS-06). Enthält nur Hashes und Metadaten, keine Prompt- oder Quellcodeinhalte.
  - `agent-handoff.schema.json`: Übergabe Pruefstand an Agenten-Review. Optionales Feld `source.merge_commit` (Hex, 7 bis 64 Zeichen).
  - `payloads/`: Payload-Schemas für 18 Ereignistypen, einschließlich der vorläufigen Lodestar-Payloads `idea.accepted` und `idea.rejected`.
- `fixtures/factory-spec/`: Konformitätsdateien. Gültige Specs mit `*.expected.json`, ungültige mit `*.error`
- `fixtures/events/`: Ereignis-Fixtures (`valid/`, `invalid/`) gegen den Umschlag und die Payload-Schemas
- `Lodestar` und `SpecLab` enthalten versionierte CI-Snapshots von `sdlc-event/v1` und den vorläufigen `idea.accepted`-/`idea.rejected`-Verträgen unter `contracts/lodestar/`, damit ihre CI ohne Zugriff auf dieses Repo läuft. Sie werden nach einem Contract-Commit bewusst per lokalem Synchronisierungsskript aktualisiert.
- Nach einem Contract-Commit lassen sich die zwei Snapshots mit `python tools/sync_event_snapshots.py --write --source-commit <40-stellige-sha>` gemeinsam aktualisieren; `--check` prüft Dateien und Commit-Pins ohne Änderungen.
- `fixtures/evidence/`: Nachweis-Fixtures (`valid/`, `invalid/`) für `sdlc-evidence/v1`
- `python/src/sdlc_contracts/evidence_cli.py`: CLI `sdlc-evidence verify <nachweis.json> [--previous <voriger-nachweis.json>]`. Prüft Hash, Verkettung mit dem Vorgänger und Status gegen Lücken. Das JSON-Schema prüft sie nicht; das leistet die Testsuite (`tests/test_evidence_invalid_reasons.py`). Exit 0 = in Ordnung, 1 = Befund, 2 = Aufruffehler. Die Prüfung gegen SpecLab ist nicht enthalten.
- `python/src/sdlc_contracts/events_cli.py`: CLI `sdlc-events check|send`. Prüft Ereignisdateien gegen Umschlag und Payload-Schema und stellt sie an company-mcp zu (`SDLC_EVENTS_TOKEN`, `SDLC_TENANT_ID`, `--url`). Gemeinsamer Weg für alle Werkzeuge, die JSON-Zeilen schreiben
- `python/src/sdlc_contracts/spec_cli.py`: CLI `sdlc-spec` (`new`, `approve`, `seal`, `check`, `commit-msg`). Führt Specs als Dateien, ohne SpecLab-Server; Einstieg: [Mit Dateien starten](docs/ohne-speclab-starten.md)
- `java-outbox/`: Maven-Artefakt `de.sdlc:sdlc-outbox:0.3.0` mit atomaren PostgreSQL-Leases (`SKIP LOCKED`), Receipt-Korrelation, Backoff, Dead-Letter und transaktionsgebundenem `enqueue(Connection, entry)`. GitHub-Package-Publishing ist fuer explizite Versionstags vorbereitet, aber die Version ist nicht veroeffentlicht.
- `tools/rechecksum.py`: setzt `checksum` in einer Spec-Datei neu (nur zum Erstellen von Fixtures)
- `tests/`: Prüfung, dass Fixtures zu den Schemas passen (Factory-Spec, Ereignisse, Handoff)

## Tests

```bash
# Fixtures und Schemas (Wurzel des Repos, so läuft auch die CI-Stufe "fixtures")
pip install jsonschema pytest
pytest tests -v

# Python-Paket inkl. evidence_cli
cd python && python -m pytest -v

# Java-Vertragspaket
cd java && mvn -B verify

# Outbox (Postgres-Tests über Testcontainers, dafür ist Docker nötig)
cd java-outbox && mvn -B verify
```

Die CI (`.github/workflows/ci.yml`) führt `fixtures`, `python`, `java` und `java-outbox` aus. Der Outbox-Job verwendet PostgreSQL-Tests über Testcontainers auf dem GitHub-Runner.

Die Java- und Python-Parser liegen in `java/` und `python/` (Paket `sdlc_contracts`). Die Regeln stehen unter „Parser-Entscheidungen“.

## Einbinden

Die Contracts-Pakete werden bei einem Tag `v*` veroeffentlicht (Workflow `.github/workflows/release.yml`). Der Outbox-Client wird getrennt erst bei einem ausdruecklichen Tag `sdlc-outbox-v<version>` veroeffentlicht (`.github/workflows/publish-java-outbox.yml`).

### Maven (Java)

Koordinate: `de.sdlc:sdlc-contracts:2.2.0` (Release `v2.2.0`). Die Pakete liegen in GitHub Packages, Lesezugriff braucht einen Token mit `read:packages`.

```xml
<repositories>
  <repository>
    <id>github</id>
    <url>https://maven.pkg.github.com/OWNER/sdlc-contracts</url>
  </repository>
</repositories>

<dependencies>
  <dependency>
    <groupId>de.sdlc</groupId>
    <artifactId>sdlc-contracts</artifactId>
    <version>2.2.0</version>
  </dependency>
</dependencies>
```

In `~/.m2/settings.xml` den Zugang hinterlegen:

```xml
<server>
  <id>github</id>
  <username>DEIN_GITHUB_USER</username>
  <password>DEIN_TOKEN_MIT_read:packages</password>
</server>
```

Lokal ohne GitHub Packages: `cd java && mvn -B -q install`, danach ist das Paket im lokalen Maven-Repository verfügbar.

### pip (Python)

Installation direkt aus dem Git-Repo (Unterverzeichnis `python`):

```bash
pip install "sdlc-contracts @ git+https://github.com/OWNER/sdlc-contracts.git@v2.2.0#subdirectory=python"
```

Oder das Wheel aus dem GitHub-Release `v2.2.0`:

```bash
pip install https://github.com/OWNER/sdlc-contracts/releases/download/v2.2.0/sdlc_contracts-2.2.0-py3-none-any.whl
```

Lokal aus dem Checkout: `python -m pip install ./python`. Voraussetzung ist Python 3.12 oder neuer.

## Parser-Entscheidungen

Die Parser in Java und Python folgen den Regeln in `docs/factory-spec-v1.md`, Abschnitt 9 (Parser-Entscheidungen). Dazu gehören leere Prüfsummen (zählen als fehlend), die Behandlung leerer und doppelter Abschnitte, Dubletten in Kriterien (der erste Eintrag gewinnt) und die strenge Kritisch-Markierung (nur exakt `ja`). Diese Regeln sind normativ und ergänzen die Fixtures.

## Dokumentation

- [Introduction](INTRODUCTION.md) - Einstieg für Verbraucher und Beitragsleistende
- [Vertragsübersicht](docs/overview.svg) - Schema-, Fixture- und Consumer-Prüfpfad
- [Event-Flow](docs/event-flow.md)
- [Feed-Konsument](docs/feed-konsument.md)
- [Factory-Spec v1](docs/factory-spec-v1.md)

## Mitwirken und Sicherheit

- **`main` ist geschützt.** Nur der Inhaber `Arnold1307` kann dort pushen oder Pull Requests mergen. Force-Push und Löschen von `main` sind für alle gesperrt.
- **Änderungen von anderen** laufen über einen eigenen Branch oder Fork und einen Pull Request. Zuständig für das Review ist laut [CODEOWNERS](.github/CODEOWNERS) der Inhaber.
- **Keine Geheimnisse ins Repo.** `.env`-Dateien und private Schlüssel sind per `.gitignore` ausgeschlossen; Secret Scanning mit Push Protection ist eingeschaltet.
- **Sicherheitslücken** bitte vertraulich melden: [SECURITY.md](SECURITY.md).

## Engineering-Leitfaden und Agenten

- [Engineering- und Spezifikationsleitfaden](docs/engineering-guide.md)
- [Agent-Anweisungen](AGENTS.md)
- [Skills](.agents/skills/) und [Agents](.agents/agents/)
