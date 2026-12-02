# factory-spec/v1 – Formatbeschreibung

Status: normativ · Version 2.1.0 · Gilt für Markdown-Dateien, die zwischen SpecLab, ACTOR, ai-learning, Pontix und Pipeline übergeben werden.

Dieses Dokument ist die Quelle. Die Konformitätsdateien unter `fixtures/factory-spec/` sind die Prüfung dafür. Jede Implementierung muss alle gültigen Fixtures in das kanonische Modell überführen und alle ungültigen mit dem angegebenen Fehlercode ablehnen.

## 1. Aufbau

Eine Datei besteht aus einem Frontmatter und einem Körper.

```
---
format: factory-spec/v1
ref: 'SPEC-17'
title: 'Passwort-Reset'
version: 2
state: approved
checksum: sha256:1b7f463fc698b8a00d4eb242fab6947fa27ccef6e8eebbcb8af166361566312a
---

## Ziel

…

## Nicht-Ziele

- …

## Akzeptanzkriterien

### AK-1

- **Gegeben** …
- **Wenn** …
- **Dann** …
- **Kritisch** ja

## Hintergrund

…
```

### 1.1 Frontmatter

Das Frontmatter beginnt mit der Zeile `---` am Dateianfang und endet mit der nächsten Zeile `---`. Jede Zeile dazwischen ist `schlüssel: wert`.

| Feld | Pflicht | Regel |
|---|---|---|
| `format` | ja | exakt `factory-spec/v1` |
| `ref` | ja | nicht leer; Kennung der Spec, z. B. `SPEC-17` |
| `title` | ja | nicht leer |
| `version` | ja | Ganzzahl ≥ 1 |
| `state` | ja | `draft` oder `approved` |
| `checksum` | ja | Form `sha256:<64 Kleinbuchstaben-Hex>`, siehe Abschnitt 2 |

Werte in einfachen Anführungszeichen sind YAML-Skalare. Ein `'` im Wert wird als `''` geschrieben. Ohne Anführungszeichen gilt der getrimmte Rohtext.

Andere Schlüssel im Frontmatter sind nicht Teil des Formats und werden ignoriert. Ersatzschlüssel wie `sha256` oder `hash` sind **kein** Ersatz für `checksum`.

### 1.2 Abschnitte

Abschnitte beginnen mit `## ` und enden an der nächsten Zeile, die mit `## ` beginnt. Eine Zeile `---` im Körper ist eine normale Zeile.

| Abschnitt | Pflicht | Inhalt |
|---|---|---|
| `## Ziel` | ja | Getrimmter Rohtext. Leer oder fehlend → Fehler. |
| `## Nicht-Ziele` | nein | Zeilen `- …`; jede wird ohne `- ` übernommen. Leerer Abschnitt → `[]`. |
| `## Akzeptanzkriterien` | ja | Mindestens ein Kriterium, siehe 1.3. |
| `## Design` | nein | Optionaler Abschnitt für Architektur/Risiken (`### ADRs`, `### Schnittstellen`, `### Risiken`), siehe 1.5. |
| `## Hintergrund` | nein | Getrimmter Rohtext. Fehlt der Abschnitt, ist der Hintergrund `null`. |
| `## Ticket-Plan` | nein | Positionen `### TP-<n>`, siehe 1.4. Fehlt der Abschnitt oder ist er leer → `[]`. |

`## Ticket-Plan` ist normativ optional. Alle anderen, unbekannten `## `-Abschnitte werden weiterhin ignoriert.

### 1.3 Akzeptanzkriterien

Ein Kriterium beginnt mit einer Überschrift `### AK-<n>` unter `## Akzeptanzkriterien`. `<n>` ist eine Folge von Ziffern. Darunter stehen die Zeilen:

- `- **Gegeben** <text>` (Pflicht)
- `- **Wenn** <text>` (Pflicht)
- `- **Dann** <text>` (Pflicht)
- `- **Kritisch** ja` (optional)

Regeln:

- Die drei Pflichtzeilen müssen vorhanden und nicht leer sein.
- Fehlt die Zeile `Kritisch`, ist das Kriterium nicht kritisch. Der Wert `ja` macht es kritisch. Jeder andere Wert gilt als nicht kritisch.
- Kriterien behalten die Reihenfolge der Datei.
- IDs müssen innerhalb der Datei eindeutig sein.
- Aufzählungspunkte ohne `### AK-<n>`-Überschrift sind **keine** Kriterien.

`Kritisch` ist eine abwärtskompatible Ergänzung. SpecLab erzeugt die Zeile heute nicht. Die Pipeline kannte `critical` bisher nur aus dem JSON-Format.

### 1.4 Ticket-Plan

Ein optionaler Abschnitt `## Ticket-Plan` enthält Arbeitspakete. Jede Position beginnt mit `### TP-<n>`. `<n>` ist eine Folge von Ziffern. Darunter stehen die Zeilen:

- `- **Titel** <text>` (Pflicht)
- `- **Requirement** <text>` (Pflicht)
- `- **Aktion** create` oder `- **Aktion** link` (Pflicht)
- `- **Szenarien** AK-1, AK-2` (optional; kommagetrennte `AK-<n>`)
- `- **Blockiert durch** TP-1` (optional; kommagetrennte andere `TP-<n>`)
- `- **Ticket** <schlüssel>` (optional; darf leer sein)

Regeln:

- IDs `TP-<n>` müssen innerhalb der Datei eindeutig sein. Positionen behalten die Reihenfolge der Datei.
- `Titel`, `Requirement` und `Aktion` müssen vorhanden und nicht leer sein. `Aktion` ist exakt `create` oder `link`.
- `Szenarien` verweist nur auf `AK-<n>`, die unter `## Akzeptanzkriterien` stehen. Unbekannte oder falsch geformte IDs → `TICKET_PLAN_INVALID`.
- `Blockiert durch` verweist nur auf andere `TP-<n>` derselben Datei. Selbstbezug, unbekannte IDs oder Zyklen → `TICKET_PLAN_INVALID`.
- Fehlt `## Ticket-Plan`, ist der Plan leer (`[]`). Ein vorhandener, aber leerer Abschnitt ist ebenfalls `[]`, kein Fehler.
- Ein `### Ticket-Plan (SpecLab-Snapshot)` unter `## Hintergrund` gehört zum Freitext des Hintergrunds und ist kein `## Ticket-Plan`.

### 1.5 Design (WS-20, ab Version 2.1.0)

Der optionale Abschnitt `## Design` dokumentiert Architekturbezug, Schnittstellen und Risiken (STRIDE light):

- `### ADRs`: Aufzählung `- ADR-<NNN> ...` — die erkannten IDs `ADR-<NNN>` werden dedupliziert in Dateireihenfolge in `design.adrs` übernommen.
- `### Schnittstellen`: Aufzählung `- <Text>` — jeder nichtleere Listenpunkt in `design.interfaces`.
- `### Risiken`: Markdown-Tabelle mit Spalten `Bedrohung | Schwere | Maßnahme | Owner` — Zeilen werden in `design.risks` als `{threat, impact, mitigation, owner}` übernommen.

Fehlt `## Design`, ist `design` im Modell `null` (und im JSON weggelassen). Ist der Abschnitt leer vorhanden, sind die drei Listen leer (`[]`).

## 2. Prüfsumme

`checksum` ist der SHA-256-Hash des UTF-8-Körpers. Berechnung:

1. Die Datei als UTF-8 lesen. Ein führendes BOM (U+FEFF) entfernen.
2. `\r\n` und `\r` durch `\n` ersetzen.
3. Der Körper ist der Text **nach** der schließenden Zeile `---` des Frontmatters, einschließlich des Zeilenumbruchs nach dieser Zeile.
4. Hash über die UTF-8-Bytes des Körpers bilden; Ergebnis als `sha256:` + 64 Kleinbuchstaben-Hex schreiben.

Die Zeile `checksum:` selbst gehört nicht zum Körper. Umlaute werden über ihre UTF-8-Bytes gehasht, nicht über Zeichen.

SpecLab berechnet dieselbe Prüfsumme in `FactorySpecMarkdownRenderer.withChecksum`.

## 3. Prüfreihenfolge

Jeder Parser prüft in dieser Reihenfolge und bricht beim ersten Fehler ab:

1. Größe > 200 000 Byte (UTF-8) → `TOO_LARGE`.
2. Führendes BOM entfernen; Zeilenenden normalisieren.
3. Text beginnt nicht mit `---\n` oder es fehlt ein schließendes `\n---\n` → `MISSING_FRONTMATTER`.
4. `format` ≠ `factory-spec/v1` → `UNSUPPORTED_FORMAT`. Fehlt `format` → `MISSING_FIELD`.
5. `ref`, `title`, `version`, `state` fehlen oder sind leer → `MISSING_FIELD`. `version` ist keine Ganzzahl ≥ 1, oder `state` ist nicht `draft`/`approved` → `MISSING_FIELD`.
6. `checksum` fehlt → `MISSING_CHECKSUM`. Passt der Wert nicht auf `^sha256:[0-9a-f]{64}$` → `MALFORMED_CHECKSUM`. Weicht er vom berechneten Wert ab → `CHECKSUM_MISMATCH`.
7. `## Ziel` fehlt oder ist leer → `MISSING_GOAL`.
8. Kein `### AK-<n>` unter `## Akzeptanzkriterien` → `MISSING_CRITERIA`. Doppelte ID → `DUPLICATE_CRITERION`. Gegeben/Wenn/Dann fehlt oder ist leer → `INCOMPLETE_CRITERION`.
9. `## Ticket-Plan` ungültig (Pflichtfelder, Aktion, Szenarien-, Blocker-Referenzen, Zyklen, doppelte `TP-<n>`) → `TICKET_PLAN_INVALID`.

Die Prüfsumme (Schritt 6) wird vor dem Körper geprüft. Ein Körper mit fehlendem Ziel und gültiger Prüfsumme liefert also `MISSING_GOAL`.

## 4. Freigabe

Der Parser liest `draft` und `approved` gleichermaßen. Die Entscheidung, ob eine Spec verwendet werden darf, trifft der Empfänger:

- `requireApproved()` wirft für `state: draft` den Fehler `NOT_APPROVED`.
- Importe in ACTOR, Pipeline und ai-learning rufen `requireApproved()` auf.

## 5. Fehlercodes

Die Codes sind fest. Jede Implementierung liefert genau diese Zeichenkette.

| Code | Bedeutung |
|---|---|
| `MISSING_FRONTMATTER` | Kein gültiges Frontmatter |
| `UNSUPPORTED_FORMAT` | `format` ist nicht `factory-spec/v1` |
| `MISSING_FIELD` | Pflichtfeld fehlt, ist leer oder hat einen ungültigen Wert |
| `MISSING_CHECKSUM` | `checksum` fehlt |
| `MALFORMED_CHECKSUM` | `checksum` hat nicht die Form `sha256:<64 Hex>` |
| `CHECKSUM_MISMATCH` | Prüfsumme passt nicht zum Körper |
| `MISSING_GOAL` | `## Ziel` fehlt oder ist leer |
| `MISSING_CRITERIA` | Keine `### AK-<n>`-Kriterien |
| `DUPLICATE_CRITERION` | Kriterien-ID kommt mehrfach vor |
| `INCOMPLETE_CRITERION` | Gegeben, Wenn oder Dann fehlt oder ist leer |
| `TOO_LARGE` | Datei größer als 200 000 Byte |
| `NOT_APPROVED` | Nur aus `requireApproved()`: Spec ist `draft` |
| `TICKET_PLAN_INVALID` | `## Ticket-Plan` verletzt die Regeln aus Abschnitt 1.4 |

## 6. Kanonisches Modell

Das geparste Ergebnis ist im JSON-Schema `schemas/factory-spec-v1.schema.json` (JSON Schema 2020-12) beschrieben:

```json
{
  "format": "factory-spec/v1",
  "ref": "SPEC-17",
  "title": "Passwort-Reset",
  "version": 2,
  "state": "approved",
  "checksum": "sha256:…",
  "goal": "…",
  "non_goals": ["…"],
  "acceptance_criteria": [
    {"id": "AK-1", "given": "…", "when": "…", "then": "…", "critical": false}
  ],
  "background": "… oder null",
  "ticket_plan": [
    {
      "id": "TP-1",
      "title": "…",
      "requirement": "REQ-1",
      "action": "create",
      "scenarios": ["AK-1"],
      "blocked_by": [],
      "ticket": ""
    }
  ]
}
```

`goal` ist der getrimmte Rohtext des Abschnitts `## Ziel`. `background` ist der getrimmte Rohtext unter `## Hintergrund` oder `null`. `ticket_plan` ist die Liste der Positionen in Dateireihenfolge; fehlt der Abschnitt, ist sie `[]`.

## 7. Versionierung

Eine inkompatible Änderung am Format wird `factory-spec/v2`, nicht eine neue Hauptversion des Pakets allein. Abwärtskompatible Ergänzungen wie `Kritisch` bleiben in v1.

## 8. Konformität

`fixtures/factory-spec/valid/*.md` mit `*.expected.json`: Der Parser muss die Datei in genau das kanonische Modell überführen.

`fixtures/factory-spec/invalid/*.md` mit `*.error`: Der Parser muss mit genau diesem Fehlercode abbrechen.

Java- und Python-Tests laufen über dieselben Dateien.

## 9. Parser-Entscheidungen

Die folgenden Regeln sind normativ und gelten für jeden Parser. Sie ergänzen Abschnitt 3 und sind von den Fixtures allein nicht festgelegt.

1. **Leere Prüfsumme.** Ein `checksum:` ohne Wert (auch nur mit Leerraum) zählt als fehlend und ergibt `MISSING_CHECKSUM`.
2. **Hintergrund.** Ein vorhandener, aber leerer Abschnitt `## Hintergrund` ergibt `background = ""`. Fehlt der Abschnitt, ist `background` `null`.
3. **Dubletten.** Bei doppelten Frontmatter-Schlüsseln, doppelten `## `-Abschnitten sowie doppelten Zeilen `- **Gegeben**`, `- **Wenn**`, `- **Dann**` oder `- **Kritisch**` innerhalb eines Kriteriums gewinnt jeweils der erste Eintrag; spätere Dubletten werden verworfen. Ein erster leerer Frontmatter-Wert gilt auch dann, wenn ein späterer Eintrag einen Wert hat. Doppelte `### AK-<n>`-Überschriften fallen nicht unter diese Regel, sondern ergeben `DUPLICATE_CRITERION`.
4. **Kritisch.** Ein Kriterium ist nur dann kritisch, wenn der Wert der Zeile `- **Kritisch**` nach Entfernen des Leerraums am Rand exakt `ja` ist. Groß- und Kleinschreibung zählen: `Ja`, `JA` oder `yes` sind nicht kritisch.
5. **Reihenfolge in Schritt 8.** Zuerst wird über alle Kriterien auf doppelte IDs geprüft, danach auf unvollständige Kriterien. Ein Dokument mit doppelter ID und einem unvollständigen Kriterium liefert also `DUPLICATE_CRITERION`.
6. **Version.** `version` ist eine Ganzzahl von 1 bis 2147483647 (`Integer.MAX_VALUE`). Null, negative Werte und Werte oberhalb von 2147483647 ergeben `MISSING_FIELD`.
