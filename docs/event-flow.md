# Ereignisablauf: von der Spec bis zum Release

Status: Arbeitsstand · Gilt für die Ereignisse unter `fixtures/events/` und `schemas/payloads/` · zuletzt gegen den lokalen company-mcp-Stand am 18.12.2026 abgeglichen.

Projektüberblick: [README](../README.md) · [Introduction](../INTRODUCTION.md) · [Vertragsübersicht](overview.svg)

Dieses Dokument zeigt, welches System welches Ereignis sendet und wie die Ereignisse zusammenhängen. Die Payload-Schemas sind für mehrere Ereignisse weiterhin **vorläufig**. Fest sind der Umschlag (`sdlc-event/v1`) und die Empfangsbestätigung (`sdlc-receipt/v1`).

Die Aussagen stützen sich auf Fixtures, Schemas und den Registry-Test `python/tests/test_event_fixtures_registry.py`. Der Empfänger-Code liegt in company-mcp. Der WS-24-Feed ist dort am 18.12. lokal umgesetzt und committed (lokaler Branch `main`, ein Commit vor `origin/main`); sein Performance- und Betriebsnachweis steht aus. Die Lodestar- und SpecLab-Repositories halten versionierte CI-Snapshots von Umschlag, Payload-Schemas und Fixtures; die vollständigen Envelope- und Payload-Tests bestehen lokal.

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
    PS->>AC: task.handoff (task_id, target)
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
| `task_id` | `task.handoff` (anderer Name, siehe Abschnitt 4) |
| `merge_commit` | `review.completed`, `merge.approved`, `task.done` |
| `run_id` | `review.started`, `review.completed`, `review.failed` |
| `commit_range`, `merged_tasks` | `release.deployed` mit den Tasks eines Releases |
| `criteria_evidence[].criterion_id` | `test.completed` mit Akzeptanzkriterien `AK-n` aus der Spec |
| `trace_id` | Verteiltes Tracing über alle Systeme |

Fehlt ein Glied, entsteht im Nachweis eine Lücke, z. B. `MERGE_WITHOUT_REVIEW_REPORT`, `MERGE_WITHOUT_HUMAN_APPROVAL` oder `CRITERION_WITHOUT_EVIDENCE`.

## 3. Zustellung und Quittung

1. Der Sender legt das Ereignis in die Outbox (`java-outbox`, Klasse `JdbcOutboxStore`). Der Eintrag wird im Autocommit geschrieben, siehe Abschnitt 4.
2. Das Relay (`OutboxRelay.runOnce`) holt fällige Einträge mit einer Lease von 2 Minuten (`FOR UPDATE SKIP LOCKED`) und schickt sie ab.
3. Der Empfänger antwortet mit `sdlc-receipt/v1`:

| Ergebnis | Reaktion des Relays |
|---|---|
| `accepted` oder `duplicate`, `event_id` passt | Eintrag gelöscht, zugestellt |
| `accepted` oder `duplicate`, `event_id` passt nicht | Dead Letter |
| Netzfehler, Timeout, HTTP 5xx, 429 | erneuter Versuch, Backoff 2 s, 4 s, 8 s … max. 5 min |
| `rejected` oder permanenter HTTP-4xx | Dead Letter |
| ungültige Quittung | Dead Letter |

Die Zustellung erfolgt **mindestens einmal**. Empfänger müssen deshalb über `event_id` deduplizieren.

### Idempotenz bei Alarmen

Die Alarm-Ereignisse sind deterministisch gebaut (siehe Registry-Test):

- `trace_id` = MD5 des `fingerprint`
- `event_id` = UUID v3 aus `fingerprint + Status + startsAt`
- `occurred_at` = `startsAt`

Derselbe Alarm ergibt also immer dieselbe `event_id`. Wiederholungen werden als `duplicate` erkannt.

## 4. Offene Punkte

Diese Punkte sind im Repo nicht entschieden. Sie betreffen die Empfänger- und Senderseiten.

1. **Atomarität von Ereignis und Geschäftsänderung ist nicht gelöst.** `JdbcOutboxStore.enqueue` läuft im Autocommit auf einer eigenen Verbindung. Ein Sender kann das Ereignis deshalb nicht im selben Commit wie seine fachliche Änderung speichern. Die API bietet dafür keinen Weg. Zu klären: Soll die Outbox eine Verbindung oder Transaktion übernehmen können?
2. **Atomare Geschäftsänderung und Outbox.** Die company-mcp-Empfangsseite speichert atomar; die gemeinsame `java-outbox` muss für Sender ihre Verbindung/Transaktion übernehmen können, damit Fachänderung und Outbox-Eintrag gemeinsam committen.
3. **Feldname `task_id` gegenüber `task_ref`.** `task.handoff` nutzt `task_id`, alle übrigen `task.*`-Ereignisse `task_ref`. Zu entscheiden: vereinheitlichen oder bewusst beibehalten.
4. **Payload-Schemas ohne vollständige Senderabdeckung.** Für `task.handoff` gibt es nur eine Fixture; das Schema ist als vorläufig markiert. `spec.approved` ist seit 2.2.0 vom Sender SpecLab bestätigt. Sender-Konformität muss je Ereignistyp im jeweiligen CI-Gate nachgewiesen werden.
5. **Vorläufige Payloads.** Mehrere Payload-Schemas tragen weiterhin den Vermerk „VORLÄUFIG“. Die Lodestar- und SpecLab-CI prüfen den `sdlc-event/v1`-Umschlag sowie die Payloads `idea.accepted` und `idea.rejected` gegen versionierte Snapshots aus diesem Repo (`contracts/lodestar/`, Quellstand `036bfe5`). Die Snapshots werden nicht automatisch aktualisiert und belegen keine Live-Zustellung. Normative Freigabe der Payloads bleibt offen; weitere vorläufige Verträge müssen mit den jeweiligen Sendern abgeglichen werden.
6. **Feed-Betriebsnachweis fehlt.** Konsumentenmetriken, Sentinel-Alarm bei 15 Minuten Inaktivität, Java-/Python-Beispielclients und Lastmessung mit 1 Mio. Ereignissen sind offen. Die lokale WS-24-Implementierung ist nicht als produktionsbereit zu werten.
7. **Release-Payloads als Vorschlag.** `release.deployed` und `release.rolled_back` müssen mit dem echten Deploy-Verhalten von Slipway abgeglichen werden.

## 5. Was sicher ist

- Umschlag, Quittung und Zustellregeln (`sdlc-event/v1`, `sdlc-receipt/v1`, `java-outbox`)
- company-mcp empfängt und speichert Ereignisse mandantenisoliert; `GET /api/v1/events/{eventId}` ist der WS-25-Einzelereignis-Lesepfad
- Die Absender-Systeme je Ereignistyp, abgesichert durch den Registry-Test
- Die Prüfung, dass Payload-Schlüssel und Fixtures übereinstimmen
- Alarm-IDs sind deterministisch
