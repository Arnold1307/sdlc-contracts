# Changelog – sdlc-contracts

Alle wesentlichen Änderungen an diesem Projekt werden in dieser Datei dokumentiert.
Das Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.1.0/).

## [Unreleased]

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
