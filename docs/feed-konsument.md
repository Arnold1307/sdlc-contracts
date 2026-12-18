# company-mcp Ereignis-Feed konsumieren

Der Feed ist ein mandantengebundener Polling-Lesepfad für gespeicherte `sdlc-event/v1`-Ereignisse. Er ersetzt keine Übergabe mit Empfangsbestätigung: Für solche Übergaben weiterhin `POST /api/v1/events` verwenden.

## Authentisierung und Berechtigungen

Der Aufruf verwendet einen tenant-scoped `X-Company-Mcp-Token`. Der Mandant wird aus dem Token ermittelt; ein Mandanten-Header ist für den Feed nicht erforderlich. Der globale Kompatibilitätstoken ist nicht zugelassen.

Ein Token benötigt den Scope `events.read` und einen Filter `types`. Ein ungefilterter Abruf benötigt zusätzlich `events.read.all`. Bis Portcullis diese App-Rollen bereitstellt, vergibt ein Mandanten-ADMIN die Scopes beim Erstellen des Dienst-Tokens:

```json
{
  "name": "tidemark-feed",
  "scopes": ["events.read", "events.read.all"]
}
```

Scopes sind fest definiert; unbekannte Werte werden abgelehnt. Tokens ohne passende Scopes erhalten HTTP 403. Token-Werte werden nur einmal zurückgegeben und sollten in einem Secret Store liegen.

## Abruf und Cursor

```http
GET /api/v1/events?types=release.deployed&after=0&limit=100
X-Company-Mcp-Token: cst_...
```

Mehrere Typen können wiederholt oder kommasepariert angegeben werden (höchstens 50). Optional sind `service`, `environment` und `spec_ref`; `environment` wird gegen `payload.environment` gefiltert. `limit` muss zwischen 1 und 500 liegen.

Antwort:

```json
{
  "events": [
    {
      "seq": 42,
      "event_id": "00000000-0000-4000-8000-000000000001",
      "event_type": "release.deployed",
      "occurred_at": "2026-12-18T07:00:00Z",
      "received_at": "2026-12-18T07:00:02Z",
      "envelope": {}
    }
  ],
  "next_cursor": 42,
  "has_more": false
}
```

`seq` ist die mandantenspezifische Speicherreihenfolge und nicht `occurred_at`. Speichere `next_cursor` dauerhaft und rufe die nächste Seite mit `after=<next_cursor>` ab. Cursor dürfen Lücken enthalten; sie sind normal und müssen nicht lückenlos sein. Bei gefiltertem Abruf kann eine Seite weniger als `limit` Ereignisse enthalten, wenn der Feed keine weiteren Treffer hat (`has_more: false`).

## Sichere Verarbeitung

1. Verarbeite jedes Ereignis idempotent anhand von `event_id`.
2. Schreibe die fachliche Verarbeitung und den neuen Cursor atomar in den eigenen Speicher. Aktualisiere den Cursor erst, wenn alle zurückgegebenen Ereignisse dauerhaft verarbeitet oder in eine eigene Inbox übernommen wurden.
3. Frage alle 30–60 Sekunden ab. Bei HTTP 429 oder 5xx nutze exponentielles Backoff mit Jitter; bei Authentisierungs- oder Berechtigungsfehlern nicht endlos wiederholen.
4. Bei einem Rebuild beginne mit `after=0` und verwende einen dedizierten Konsumentenspeicher. Der Mandantenspeicher hält Ereignisse standardmäßig unbefristet.

## Betriebsmetriken

Verwende einen eigenen Feed-Token je Konsumenten-Anwendung. company-mcp persistiert nach
erfolgreichem Feed-Abruf den Zeitpunkt und den zurückgegebenen Cursor und exportiert je aktiver
Token-ID:

- `sdlc_event_feed_last_poll_timestamp_seconds`: Unix-Zeit des letzten Abrufs; `0` bedeutet, dass der Token noch nie erfolgreich abgefragt hat.
- `sdlc_event_feed_backlog_events`: höchste Mandanten-Sequenz minus zuletzt zurückgegebenem Cursor. Bei gefilterten Feeds ist dies die Sequenzdistanz, nicht notwendigerweise die Anzahl passender Ereignisse.

Beide Prometheus-Metriken tragen das Label `consumer_id` (Token-UUID, kein Token-Geheimnis).
Der zentrale Alert `SDLC_event_feed_consumer_stalled` wird ausgelöst, wenn ein aktiver
Konsument mehr als 15 Minuten nicht abgerufen hat. Widerrufene Tokens werden aus den aktiven
Metriken entfernt. Für produktive Inbetriebnahme bleiben Live-Scrape und Alert-Zustellung
separat zu prüfen.

## Beispielablauf

```text
cursor = dauerhaft gespeicherter Cursor oder 0
repeat:
    page = GET /api/v1/events?types=...&after=cursor&limit=500
    in einer eigenen Transaktion:
        für event in page.events:
            falls event_id noch nicht verarbeitet:
                verarbeite event
        speichere page.next_cursor
    wenn page.has_more:
        sofort nächste Seite lesen
    sonst:
        bis zum nächsten Poll-Intervall warten
```

Getestete HTTP-Beispiele (Java 21 und Python 3.12+) liegen in
[`examples/feed-clients`](../examples/feed-clients/README.md). Der Python-Client kann
mit `iter_pages()` vorhandene Seiten bis `has_more=false` abrufen; der Java-Client liefert
eine Seite pro Aufruf. Beide überlassen dauerhafte Cursor-Speicherung, atomare
Ereignisverarbeitung und Backoff ausdrücklich dem aufrufenden Dienst.

## Verbleibende Betriebschecks

Der lokale PostgreSQL-16-Testcontainer-Nachweis für 1 Mio. Ereignisse und `limit=500` liegt bei p95 4,67 ms (100 Messungen nach 10 Warmups). Das ist kein produktionsnaher Hardware- oder Netzwerknachweis. Konsumentenmetriken und die Alarmregel sind lokal implementiert; Live-Scrape und Alertmanager-Zustellung sind noch separat abzunehmen.
