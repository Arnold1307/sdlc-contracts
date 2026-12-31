# Ereignisablauf: von der Spec bis zum Release

Status: Arbeitsstand · Gilt für die Ereignisse unter `fixtures/events/` und `schemas/payloads/` · zuletzt am 19.12.2026 mit den lokalen Sendern und Vertragsprüfungen abgeglichen.

Projektüberblick: [README](../README.md) · [Introduction](../INTRODUCTION.md) · [Vertragsübersicht](overview.svg)

Dieses Dokument zeigt, welches System welches Ereignis sendet und wie die Ereignisse zusammenhängen. Die Payload-Schemas sind für mehrere Ereignisse weiterhin **vorläufig**. Fest sind der Umschlag (`sdlc-event/v1`) und die Empfangsbestätigung (`sdlc-receipt/v1`).

Die Aussagen stützen sich auf Fixtures, Schemas, Sender-Tests und den Registry-Test `python/tests/test_event_fixtures_registry.py`. Der company-mcp-Feed ist lokal implementiert; der dokumentierte PostgreSQL-Testcontainer-Benchmark ist kein Produktionsnachweis. Lodestar und SpecLab prüfen versionierte CI-Snapshots der von ihnen verwendeten Umschlag- und Payload-Verträge. Snapshot-Änderungen müssen zusammen mit dem Quell-Commit aktualisiert werden.

## 1. Hauptablauf

```mermaid
sequenceDiagram
    autonumber
    participant LD as Lodestar
    participant SL as SpecLab
    participant AC as ACTOR
    participant PS as Pruefstand (pipeline)
    participant GH as GitHub Actions
    participant MCP as company-mcp (Evidence)

    LD->>SL: idea.accepted / idea.rejected (idea_ref)
    SL-->>LD: sdlc-receipt/v1 (accepted / duplicate)
    Note over SL: idea.accepted legt Work Item + DRAFT-Spec an; idea.rejected wird ohne Work Item quittiert
    SL->>AC: spec.approved (spec_ref: ref, version, checksum)
    AC->>AC: task.created (task_ref, title, column)
    PS->>AC: task.handoff (task_ref, target)
    PS->>PS: review.started (run_id)
    PS->>AC: review.completed (run_id, findings, report_sha256, task_ref, merge_commit)
    Note over PS: bei Fehler: review.failed (run_id, failure_code)
    AC->>AC: review.feedback (task_ref, id, decision, by)
    AC->>AC: merge.approved (task_ref, merge_commit, approved_by)
    AC->>AC: task.done (task_ref, commits, merge_commit)
    GH->>MCP: test.completed (repo, commit, stage, criteria_evidence)
    GH->>MCP: release.deployed (release_id, environment, commit_range, merged_tasks)
    Note over GH: bei Rollback: release.rolled_back (from_version, to_version, reason)
    MCP-->>MCP: sdlc-evidence/v1 (verkettet, mit Lücken)
```

company-mcp nimmt Ereignisse über `POST /api/v1/events` an, prüft den Umschlag gegen `sdlc-contracts` 2.2.0, speichert ihn mandantenisoliert und quittiert ihn mit `sdlc-receipt/v1`. Für einzelne gespeicherte IDs existiert `GET /api/v1/events/{eventId}`; der mandantengebundene Polling-Feed `GET /api/v1/events` ist lokal implementiert. Die Feed-Details und Clientregeln stehen in `feed-konsument.md`.

## 2. Verknüpfung über Schlüssel

| Schlüssel | Verbindet |
|---|---|
| `spec_ref` (ref, version, checksum) | Spec-Version mit Ereignissen, die daraus entstehen |
| `idea_ref` | Lodestar-Idee mit dem von SpecLab angelegten Work Item |
| `task_ref` | `task.created`, `review.completed`, `review.feedback`, `merge.approved`, `task.done` |
| `task_ref` | `task.handoff` (wie die übrigen `task.*`-Ereignisse; siehe Abschnitt 4) |
| `merge_commit` | `review.completed`, `merge.approved`, `task.done` |
| `run_id` | `review.started`, `review.completed`, `review.failed` |
| `commit_range`, `merged_tasks` | `release.deployed` mit den Tasks eines Releases |
| `criteria_evidence[].criterion_id` | `test.completed` mit Akzeptanzkriterien `AK-n` aus der Spec |
| `trace_id` | Verteiltes Tracing über alle Systeme |

Fehlt ein Glied, entsteht im Nachweis eine Lücke, z. B. `MERGE_WITHOUT_REVIEW_REPORT`, `MERGE_WITHOUT_HUMAN_APPROVAL` oder `CRITERION_WITHOUT_EVIDENCE`.

## 3. Zustellung und Quittung

1. Sender mit persistentem Relay speichern Ereignisse in einer Outbox. Fachänderung und Outbox-Zeile müssen dieselbe Datenbanktransaktion teilen.
2. Das Relay (`OutboxRelay.runOnce`) holt fällige Einträge mit einer Lease von 2 Minuten (`FOR UPDATE SKIP LOCKED`) und schickt sie ab.
3. Der Empfänger antwortet mit `sdlc-receipt/v1`:

| Ergebnis | Reaktion des Relays |
|---|---|
| `accepted` oder `duplicate`, `event_id` passt | Eintrag gelöscht, zugestellt |
| `accepted` oder `duplicate`, `event_id` passt nicht | Dead Letter |
| Netzfehler, Timeout, HTTP 5xx, 429 | erneuter Versuch, Backoff 2 s, 4 s, 8 s … max. 5 min |
| `rejected` oder permanenter HTTP-4xx | Dead Letter |
| ungültige Quittung | Dead Letter |

Die Zustellung über das Relay erfolgt **mindestens einmal**. Empfänger müssen deshalb über `event_id` deduplizieren. Nicht alle derzeitigen Event-Sender verwenden dieses Relay; direkte HTTP-Sender und Datei-Fallbacks haben diese Retry-Garantie nicht.

### Idempotenz bei Alarmen

Die Alarm-Ereignisse sind deterministisch gebaut (siehe Registry-Test):

- `trace_id` = MD5 des `fingerprint`
- `event_id` = UUID v3 aus `fingerprint + Status + startsAt`
- `occurred_at` = `startsAt`

Derselbe Alarm ergibt also immer dieselbe `event_id`. Wiederholungen werden als `duplicate` erkannt.

## 4. Implementierungsstand und offene Punkte

Diese Punkte sind im Repo nicht entschieden. Sie betreffen die Empfänger- und Senderseiten.

1. **Outbox-API:** `JdbcOutboxStore.enqueue(entry)` nutzt weiterhin eine eigene Autocommit-Verbindung. Die neue Überladung `enqueue(connection, entry)` schreibt in die vom Sender verwaltete Transaktion und wird durch Commit-/Rollback-Integrationstests abgesichert. Sie muss von jedem Sender explizit verwendet werden; die API allein macht direkte HTTP-Sender nicht dauerhaft zustellbar.
2. **Senderabdeckung:** Sender- und Fixture-Konformitätstests existieren in den jeweiligen Repositories, sind aber kein zentraler Laufzeitnachweis und decken keine Zustellung ab. Für neue Sender muss CI sowohl den Umschlag als auch die Payload gegen den gepinnten Vertrag prüfen.
3. **Snapshot-Pflege:** Lodestar und SpecLab halten versionierte Vertrags-Snapshots. Änderungen am Quellvertrag müssen mit Snapshot, Fixture und Quell-Commit aktualisiert werden; die Snapshots werden nicht automatisch aus dem privaten Vertrags-Repository gezogen.
4. **Vorläufige Payloads:** Mehrere Payload-Schemas tragen weiterhin den Vermerk „VORLÄUFIG“. `spec.approved` ist seit 2.2.0 vom Sender SpecLab bestätigt. Andere vorläufige Verträge brauchen die Bestätigung der jeweiligen Sender und Empfänger.
5. **Feed-Betriebsnachweis:** Metriken, 15-Minuten-Alarm und Java-/Python-Beispielclients sind lokal implementiert. Der lokale Testcontainer-Benchmark für 1 Mio. Ereignisse mit `limit=500` ergab p95 4,67 ms; Live-Scrape, Alertmanager-Zustellung und produktionsnahe Lastmessung bleiben offen.
6. **Release-Kennungen:** Neue Deploy-Ereignisse verwenden `service@semver` plus `service`. Version-only Kennungen bleiben während der Migration schema-valid. Die endgültige Ablehnung des Altformats ist eine inkompatible Vertragsänderung und erfordert eine neue Major-Version.

## 5. Was sicher ist

- Umschlag, Quittung und Zustellregeln (`sdlc-event/v1`, `sdlc-receipt/v1`, `java-outbox`); die JDBC-Outbox kann nun innerhalb der Caller-Transaktion einreihen
- company-mcp empfängt und speichert Ereignisse mandantenisoliert; `GET /api/v1/events/{eventId}` ist der WS-25-Einzelereignis-Lesepfad
- Die Absender-Systeme je Ereignistyp, abgesichert durch den Registry-Test
- Die Prüfung, dass Payload-Schlüssel und Fixtures übereinstimmen
- Alarm-IDs sind deterministisch
