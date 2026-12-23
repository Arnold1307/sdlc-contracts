---
name: contracts-ereignis
description: "Ereignisvertrag anlegen oder ändern – Payload-Schema, Fixture, event_type, sdlc-event/v1, Snapshot für Lodestar und SpecLab."
---

# Ereignisvertrag

1. Sender und Empfänger suchen: `rg "<event_type>"` über alle Nachbar-Repos. Ohne Empfänger zuerst klären, wofür das Ereignis da ist.
2. **Kompatibel** ist nur ein neues optionales Feld. Pflichtfeld, Umbenennung, engerer Wertebereich oder neue Bedeutung ist ein Bruch und braucht eine neue Version.
3. Schema unter `schemas/payloads/` (Dateiname mit Bindestrichen: `build.completed` → `build-completed.payload.schema.json`), gültige und ungültige Beispiele unter `fixtures/events/`. Nur erfundene Daten und `example.com`.
4. Eintrag in `FIXTURES` in `python/tests/test_event_fixtures_registry.py`.
5. Snapshots: Nach dem Commit `python tools/sync_event_snapshots.py --write --source-commit <sha>` für Lodestar und SpecLab, dort je ein eigener PR.
6. Im Repo sdlc-plattform `docs/event-registry.md` ergänzen und `python scripts/event-registry-check.py` ausführen.

Fertig, wenn `python -m pytest tests -v` im Wurzelordner und `python -m pytest -v` in `python/` grün sind und jeder gefundene Empfänger geprüft ist.
