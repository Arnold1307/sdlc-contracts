---
format: factory-spec/v1
ref: 'SPEC-30'
title: 'Größenänderung für Übersichten'
version: 1
state: approved
checksum: sha256:0beb14c45fa79dbe324878178a661dba6d5f1cbb2b97afeab445b03928b12fdd
---

## Ziel

Übersichten lassen sich für Büros in Österreich, Bayern und der Schweiz getrennt anzeigen.

## Nicht-Ziele

## Akzeptanzkriterien

### AK-1

- **Gegeben** die Nutzerin wählt die Ansicht „Übersicht Süd“
- **Wenn** sie die Größe der Spalten über die Schaltfläche „Änderen“ anpasst
- **Dann** bleibt die Breite für Grüße, Straßen und Preise erhalten

### AK-2

- **Gegeben** ein Eintrag mit dem Titel „Für Kundinnen & Kunden“
- **Wenn** die Liste nach dem Titel sortiert wird
- **Dann** erscheint er zwischen „Fürsorge“ und „Gäste“

## Hintergrund

Die Wörter „Größe“, „Änderung“ und „übergeben“ dienen als Prüfung für UTF-8-Bytes.
