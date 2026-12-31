# Changelog – sdlc-contracts

Alle wesentlichen Änderungen an diesem Projekt werden in dieser Datei dokumentiert.
Das Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.1.0/).

## [Unreleased]

### Sicherheit

- Java-Beispiel für den Feed nutzt `jackson-databind` 2.23.1 statt 2.17.2 (12 gemeldete Lücken).

### Hinzugefügt
- Vertrag `docs/trailer-v1.md` (normativ) für die Trailer der SDLC-Kette: `Spec-Ref` (eine oder mehrere Anforderungen), `Task-Ref`, `Assisted-by` mit optionalem Modell, Testbeleg nur mit voller Referenz `<ref>#<AK-n>`, Freigaben nur aus Forge oder Freigabe-Export. Konformität: 6 gültige und 6 ungültige Fälle unter `fixtures/trailers/`, Referenzauswertung in `tests/test_trailers.py` (20 Prüfungen). Bekannte Abweichungen von ReleaseProof und Pipeline stehen in Abschnitt 9.

### Geändert
- `release.deployed` und `release.rolled_back`: neue Ereignisse verwenden `release_id` im dienstbezogenen Format `<service>@<semver>` und ein explizites `service`-Feld. Die bisherigen version-only IDs bleiben während der Migration schema-valid; Sender und Verbraucher können damit gestaffelt aktualisiert werden.
- `task.handoff`: Payload-Kennung von `task_id` auf `task_ref` angeglichen; es gibt noch keinen aktiven Event-Sender, daher betrifft dies nur den vorläufigen Vertrag und seine Fixture.

### Hinzugefügt
- `sdlc-events check|send`: prüft Ereignisdateien (JSON-Zeilen) gegen Umschlag und Payload-Schema und stellt sie an company-mcp zu. Wiederholt nur bei Netzfehlern, 429 und 5xx, folgt keinen Redirects, sendet jedes Ereignis einmal. Token und Mandant nur aus `SDLC_EVENTS_TOKEN` und `SDLC_TENANT_ID`. `check` braucht das Extra `check` (jsonschema).
- Vorläufige Payload-Schemas und Fixtures für zehn Ereignisse der Phasenwerkzeuge: `design.approved`, `risk.accepted`, `build.completed`, `test.flaky_detected`, `security.gate_evaluated`, `release.blocked`, `slo.budget_exhausted`, `incident.opened`, `incident.resolved`, `postmortem.published`.
- CLI `sdlc-spec`: Specs im Format `factory-spec/v1` ohne SpecLab-Server anlegen, freigeben und prüfen; dazu ein Git-Hook, der `Spec-Ref:` gegen freigegebene Specs prüft. Freigaben stehen in `specs/approvals.json`, das ReleaseProof mit `--approvals` liest. Anleitung: `docs/ohne-speclab-starten.md`.
- Vorläufige Payload-Schemas und Event-Fixtures für `idea.accepted` und `idea.rejected` (Lodestar → SpecLab); Registry-Tests prüfen Umschlag, Quelle, Schlüssel und Schema.
- `spec-approved.payload` (WS-25 T9, additiv, noch nicht veröffentlicht): optionale boolesche Felder `threat_model_required` und `threat_model_present`. company-mcp leitet daraus die Lücke `THREAT_MODEL_MISSING` ab. Der Sender setzt die Felder erst mit T10. Tests in `tests/test_threat_model_payload.py`.
- `java-outbox` 0.3.0 (noch nicht veröffentlicht): `JdbcOutboxStore.enqueue(Connection, entry)` reiht Ereignisse in der vom Sender verwalteten Transaktion ein; Commit und Rollback sind mit PostgreSQL-Integrationstests abgedeckt.

## [2.2.0] – 2026-12-13

### Geändert
- Vertrag 2.2.0 (additiv, WS-25 T1): optionale Felder `test-completed` (`test_run_id`, `artifact_digest`, `counts.quarantined`), `release-deployed` (`deployment_id`, `policy`, `flags_active[]`, `spec_refs[]`), `release-rolled-back` (`trigger`, `from_digest`, `to_digest`, `deployment_id`), `incident-closed` (`follow_up_ideas[]`, `caused_by_deployment`, `deployment_id`). Bestehende Fixtures bleiben gültig.
- Nachweis `sdlc-evidence/v1`: neue Lückencodes `DESIGN_NOT_APPROVED`, `PROVENANCE_MISSING`, `SECURITY_GATE_FAILED`, `EXCEPTION_EXPIRED`, `DEPLOYED_WITHOUT_GATE3`.
- `spec-approved.payload` (Vertrag 2.2.0, additiv): optional `work_item_id`, `spec_version_id`, `self_approved` (boolean). Der Sender SpecLab sendet diese Felder bereits (WS-25 A-2); das Schema hat sie bisher abgelehnt. `spec-approved.payload` ist damit vom Sender bestätigt und nicht mehr „vorläufig“. `task-handoff.payload` bleibt vorläufig.

### Hinzugefügt
- `docs/event-flow.md`: Sequenzdiagramm des Ereignisablaufs von `spec.approved` bis `release.deployed`, Zustellregeln und offene Punkte.
- Vorläufige Payload-Schemas `schemas/payloads/task-handoff.payload.schema.json` und `schemas/payloads/spec-approved.payload.schema.json`, abgeleitet aus den vorhandenen Fixtures. Es gibt keinen Sender-Code im Repo; die Schemas sind nicht vom Sender bestätigt.
- Tests `tests/test_handoff_and_spec_payloads.py` für beide Payloads (Pflichtfelder, unbekannte Felder, Kennzeichnung „vorläufig“, `example.org`-Regel).

## [2.1.0] – 2026-12-02

### Hinzugefügt
- Optionaler Abschnitt `## Design` in `factory-spec/v1` (WS-20 A-1): `### ADRs`, `### Schnittstellen`, `### Risiken` (STRIDE light), ergänzt in JSON Schema, Java-Parser (`DesignSection`, `DesignRisk`, abwärtskompatibler 11-Arg-Konstruktor auf `FactorySpec`), Python-Parser sowie Fixture `fixtures/factory-spec/valid/with-design.md`. Bestehende Specs ohne `## Design` behalten `null` und identisches kanonisches JSON.
- `incident.closed`: vorläufiges Payload-Schema (`schemas/payloads/incident-closed.payload.schema.json`), gültiges Fixture (`fixtures/events/valid/incident-closed.json`) und Registry-Tests (WS-10 A-1).
- `THREAT_MODEL_MISSING` als erlaubter Lücken-Code in `schemas/sdlc-evidence-v1.schema.json` (WS-20 A-6).

### Versionen
- Java `de.sdlc:sdlc-contracts`, Python `sdlc-contracts` und `docs/factory-spec-v1.md` auf `2.1.0` angehoben.

### Übernommen aus Unreleased
- `sdlc-evidence/v1`: Schema `schemas/sdlc-evidence-v1.schema.json` für den Nachweis pro Release (WS-06). Nur Hashes und Metadaten. Fixtures unter `fixtures/evidence/` (gültig und ungültig).
- CLI `sdlc-evidence verify` im Python-Paket: prüft Hash, Verkettung mit dem Vorgänger (`--previous`) und Status gegen Lücken. Exit 0, 1 oder 2.
- Ereignis-Fixtures unter `fixtures/events/` für `test.completed`, `release.deployed`, `release.rolled_back`, `alert.firing`, `alert.resolved`, `budget.warning`, `llm.run`, `review.completed` und `wiki.updated`. Ungültige Fixtures prüfen den Umschlag (Event-ID, Trace-ID).
- Payload-Schemas unter `schemas/payloads/` für neun Ereignistypen. Vorläufig: Die Spec legt die Payloads noch nicht fest.
- Registry-Vertragstests erfassen nun auch die vom GitHub-Deploy-Workflow gesendeten Schlüssel für `release.deployed` und `release.rolled_back`; die Payloads bleiben bis zur formalen WS-06/WS-22-Abstimmung als vorläufig markiert.
- `java-outbox/` (Maven `de.sdlc:sdlc-outbox`, 0.2.0): versionierbares, noch nicht veroeffentlichtes Artefakt fuer Java-Absender; JDBC-Leases ueber `FOR UPDATE SKIP LOCKED`, Receipt-Event-ID-Pruefung, exponentieller Backoff, Dead-Letter und Tag-ausgeloestes GitHub-Package-Publishing.
- `skill.publish_requested`: vorläufiges Payload-Schema (`schemas/payloads/skill-publish-requested.payload.schema.json`), gültiges Event-Fixture (`fixtures/events/valid/skill-publish-requested.json`) und Registry-Vertragstests für `company-mcp` -> WS-11-Regressionstrigger.

### Geändert
- `tests/test_event_fixtures.py` nach `tests/test_root_event_fixtures.py` umbenannt, um pytest-Modulkollisionen beim gemeinsamen Lauf von `tests/` und `python/tests/` zu vermeiden.
- `schemas/agent-handoff.schema.json`: neues optionales Feld `source.merge_commit` (Hex, 7 bis 64 Zeichen, nur Kleinbuchstaben). Bestehende Dokumente bleiben gültig. Tests für gültige und ungültige Werte.
- `review.completed`-Payload: optionale Felder `task_ref` und `merge_commit` (fehlen, wenn der Sender sie nicht kennt).
- `fixtures/events/valid/spec-approved.json`: Testdaten nutzen die Beispieladresse `freigabe@example.org` statt einer echten Adresse (Datenschutz, WS-21 T5).

## [2.0.0] – 2026-11-12

### Geändert (inkompatibel)
- `FactorySpec` (Java-Record) hat einen zusätzlichen Konstruktorparameter `ticketPlan` (Liste von `TicketPlanItem`). Jeder Aufrufer, der `FactorySpec` selbst konstruiert, muss ihn übergeben (leere Liste). Das ist der Grund für die Major-Version; lesende Konsumenten sind nicht betroffen.
- Neuer Fehlercode `TICKET_PLAN_INVALID`. Wer `ErrorCode` in Java exhaustiv per `switch`-Ausdruck ohne `default` behandelt, bricht beim Kompilieren, bis der Code ergänzt ist. Switch-Anweisungen fallen den Code dagegen still durch und müssen manuell geprüft werden.

### Versionen
- Java `de.sdlc:sdlc-contracts`, Python `sdlc-contracts` und `docs/factory-spec-v1.md` auf 2.0.0 angehoben.

## [1.1.0] – 2026-11-12

### Hinzugefügt
- Optionaler Abschnitt `## Ticket-Plan` in factory-spec/v1 (`TicketPlanItem`, Fehlercode `TICKET_PLAN_INVALID`, Fixtures für gültigen Plan, unbekannte AK und Zyklus). Alte Fixtures ohne Abschnitt behalten leeren Plan (WS-15 T1/T2).
- `docs/observability-java.md`: Vorlage für Micrometer Tracing (OTLP), Prometheus-Actuator, Log-Pattern mit `traceId`/`spanId`, Baggage `sdlc.spec_ref` und Datenschutzregeln (WS-02 T2).

### Hinweis für Konsumenten
- Wer `ErrorCode` in Java exhaustiv per `switch` behandelt, muss `TICKET_PLAN_INVALID` ergänzen. Switch-Ausdrücke ohne `default` brechen beim Kompilieren; Switch-Anweisungen fallen den neuen Code dagegen still durch.
- `FactorySpec` (Java-Record) hat einen zusätzlichen Konstruktorparameter `ticketPlan`. Code, der `FactorySpec` selbst konstruiert, muss ihn übergeben (leere Liste). Lesende Konsumenten sind nicht betroffen.

## [1.0.0] – 2026-11-08

Erste stabile Version des gemeinsamen Vertragspakets (`sdlc-contracts`) für den SDLC-Workspace.

### Hinzugefügt
- **Spezifikationsformat `factory-spec/v1`:** Normative Spezifikation in `docs/factory-spec-v1.md` mit YAML-Frontmatter (`ref`, `title`, `version`, `state`, `checksum`), Pflichtabschnitten `## Ziel`, `## Nicht-Ziele`, `## Akzeptanzkriterien` (`### AK-n` mit Gegeben/Wenn/Dann) und optionalem `## Hintergrund`.
- **JSON-Schemas:**
  - `factory-spec-v1.schema.json`: Kanonisches Modell für Factory-Specs.
  - `sdlc-event-v1.schema.json`: Gemeinsamer Handoff-Event-Umschlag.
  - `sdlc-receipt-v1.schema.json`: Idempotente Empfangsbestätigung mit Status (`accepted`, `rejected`, `duplicate`).
- **Konformitätsfixtures:**
  - 4 valide Fixtures (`minimal.md`, `with-background.md`, `two-criteria.md`, `critical-flag.md`) mit normativen `*.expected.json` Zielen.
  - 12 invalide Fixtures (`missing-checksum.md`, `body-modified.md`, `draft-state.md`, `bad-ak-syntax.md`, etc.) mit `*.error` Fehlercodes.
- **Java-Parser & Utilities (`de.sdlc:sdlc-contracts`):**
  - `FactorySpecParser` zur deterministischen Validierung und Deserialisierung nach `FactorySpecDocument`.
  - `Checksums` für SHA-256-Körperprüfung (`bodyDigest`, `seal`).
  - Datentypen für `SdlcEvent` und `SdlcReceipt`.
- **Python-Parser & Utilities (`sdlc_contracts`):**
  - `sdlc_contracts.factory_spec.parse` und `FactorySpecDocument`.
  - `sdlc_contracts.checksum.body_checksum`.
  - Dataclasses für `SdlcEvent` und `SdlcReceipt`.
- **Automatisierte Konformitätstests:** Vollständige Test-Suites in Java (JUnit 5) und Python (pytest) gegen dieselben Fixture-Dateien.
- **Tools & CI:** `tools/rechecksum.py`, GitHub Actions CI- und Release-Workflows.
