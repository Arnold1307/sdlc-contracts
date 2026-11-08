# sdlc-contracts

Gemeinsame Formate zwischen SpecLab, ACTOR, ai-learning, Pontix und Pipeline. Dieses Repo ist die einzige Quelle für diese Formate.

## Inhalt

- `docs/factory-spec-v1.md`: normative Beschreibung des Markdown-Formats `factory-spec/v1`
- `schemas/`: JSON Schemas (zunächst das kanonische Modell `factory-spec/v1`)
- `fixtures/factory-spec/`: Konformitätsdateien. Gültige Specs mit `*.expected.json`, ungültige mit `*.error`
- `tools/rechecksum.py`: setzt `checksum` in einer Spec-Datei neu (nur zum Erstellen von Fixtures)
- `tests/`: Prüfung, dass die Fixtures zu den Schemas passen

## Tests

```bash
pip install jsonschema pytest
pytest tests -v
```

Die Parser-Bibliotheken für Java und Python kommen in späteren Schritten dazu.
