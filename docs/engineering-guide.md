# sdlc-contracts: Engineering- und Dokumentationsleitfaden

## Zweck und Aufbau

Dieses Repository ist die gemeinsame Quelle für SDLC-Ereignis-/Evidence-Verträge, Schemas, Fixtures und Consumer-Pakete. Es enthält Python- und Java-Bibliotheken sowie Outbox-bezogene Komponenten. Eine Contract-Änderung kann daher mehr als eine Sprache und mehrere Consumer betreffen.

## Repository-Karte

- [`schemas/`](../schemas/), [`fixtures/`](../fixtures/) und [`examples/`](../examples/) definieren und demonstrieren gemeinsame Payloads.
- [`python/`](../python/) enthält das Python-Paket/CLI.
- [`java/`](../java/) und [`java-outbox/`](../java-outbox/) enthalten Java-Verträge und Outbox-Funktionen.
- [`tests/`](../tests/) und die CI prüfen Fixtures und unterstützte Implementierungen.
- [`docs/`](./) beschreibt Event-Flows, Fabrikvertrag, Consumer und Observability.
- [README](../README.md) enthält Test-, Installations- und Einbindungsbefehle; [Introduction](../INTRODUCTION.md) beschreibt den Consumer-Einstieg.

## Contract-Änderungsablauf

1. Vor Änderungen Vertrag, Schema, Fixtures und Event-Flow zusammen lesen; bestimmen, ob die Änderung rückwärtskompatibel ist.
2. Änderungen an gemeinsamen Feldern oder ihrer Semantik nicht nur in einer Sprachimplementierung nachziehen. Python, Java, Outbox, Beispiele und Consumer-Doku abstimmen.
3. Negative/ungültige Fälle sowie Kompatibilität in Fixtures und Tests abbilden. Bestehende Event-IDs und Feldbedeutungen nicht stillschweigend neu verwenden.
4. Verbraucher und Migrationsbedarf dokumentieren. Eine veröffentlichte Schnittstelle nicht als kompatibel behaupten, ohne Tests/Consumer-Beleg.
5. README-Tests ausführen; für Postgres/Testcontainers die dort genannte Docker-Voraussetzung berücksichtigen. Links und `git diff --check` prüfen.

## Sicherheits- und Qualitätsgrenzen

Verträge transportieren Daten zwischen Komponenten: keine Geheimnisse oder unnötigen personenbezogenen Daten hinzufügen. Schemas begrenzen Form und Typ, ersetzen aber nicht fachliche Validierung und Autorisierung des Consumers.

## Git-Historie und Pull Requests

Für freigegebene Historienbereinigungen gilt die lokale
[Checkliste](../.agents/skills/git-historienbereinigung/SKILL.md): Zugangsdaten zuerst
sperren oder rotieren, Referenzen und Sicherungen prüfen und GitHub-PR-Refs gesondert behandeln.
