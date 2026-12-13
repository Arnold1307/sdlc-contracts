# Ereignisablauf: von der Spec bis zum Release

Status: Arbeitsstand · Gilt für die Ereignisse unter `fixtures/events/` und `schemas/payloads/`.

Dieses Dokument zeigt, welches System welches Ereignis sendet und wie die Ereignisse zusammenhängen. Die Payload-Schemas sind für die meisten Ereignisse **vorläufig**. Fest sind der Umschlag (`sdlc-event/v1`) und die Empfangsbestätigung (`sdlc-receipt/v1`).

Die Aussagen stützen sich auf Fixtures, Schemas und den Registry-Test `python/tests/test_event_fixtures_registry.py`. Den Code der Empfänger enthält dieses Repo nicht.

## 1. Hauptablauf

```mermaid
sequenceDiagram
    autonumber
    participant SL as SpecLab
    participant AC as ACTOR
    participant PS as Pruefstand (pipeline)
    participant GH as GitHub Actions
    participant MCP as company-mcp (Evidence)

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

Der Pfeil zu company-mcp steht für die Ereignisse, deren Payload-Form der Evidence-Code kennt. Ob company-mcp sie tatsächlich empfängt, ist offen (siehe Abschnitt 4).

## 2. Verknüpfung über Schlüssel

| Schlüssel | Verbindet |
|---|---|
| `spec_ref` (ref, version, checksum) | Spec-Version mit Ereignissen, die daraus entstehen |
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
2. **Empfänger unbekannt.** Die Schema-Beschreibungen nennen `company-mcp evidence/EvidenceBuilder` als Quelle der Payload-Form. Ob company-mcp Ereignisse empfängt, erzeugt oder nur spiegelt, steht nirgends. Zu klären mit den Teams company-mcp, ACTOR und SpecLab.
3. **Feldname `task_id` gegenüber `task_ref`.** `task.handoff` nutzt `task_id`, alle übrigen `task.*`-Ereignisse `task_ref`. Zu entscheiden: vereinheitlichen oder bewusst beibehalten.
4. **Payload-Schemas ohne Sender-Code.** Für `task.handoff` gibt es nur eine Fixture; das Schema ist als vorläufig markiert. `spec.approved` ist seit 2.2.0 vom Sender SpecLab bestätigt (WS-25). Der Senderschematest in SpecLab fehlt noch (AK-3).
5. **Vorläufige Payloads.** Fast alle Payload-Schemas tragen den Vermerk „VORLÄUFIG“. Festlegung nötig durch WS-06, WS-09, WS-10, WS-22 und WS-23.
6. **`wiki.updated` wird noch nicht gesendet.** Laut Registry-Test sendet company-brain das Ereignis noch nicht.
7. **Release-Payloads als Vorschlag.** `release.deployed` und `release.rolled_back` sind bis zur Bestätigung durch WS-06 und WS-22 Vorschläge aus `deploy.yml` (sdlc-plattform).

## 5. Was sicher ist

- Umschlag, Quittung und Zustellregeln (`sdlc-event/v1`, `sdlc-receipt/v1`, `java-outbox`)
- Die Absender-Systeme je Ereignistyp, abgesichert durch den Registry-Test
- Die Prüfung, dass Payload-Schlüssel und Fixtures übereinstimmen
- Alarm-IDs sind deterministisch
