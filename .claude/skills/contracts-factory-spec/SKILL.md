---
name: contracts-factory-spec
description: "factory-spec/v1, Nachweis-, Quittungs- oder Trailer-Format ändern – Parser in Java und Python, Fehlercode, Prüfsumme, Konformitäts-Fixtures."
---

# Format und Parser

Java und Python sind **zwei Umsetzungen eines Vertrags**: gleiche Eingabe, gleiches Ergebnis, gleicher Fehlercode.

1. Zuerst das Beispiel unter `fixtures/factory-spec/valid` oder `invalid` (entsprechend bei `evidence`, `receipts`, `trailers`).
2. Prüfsummen mit `python tools/rechecksum.py` setzen, nicht von Hand.
3. Feste Anzahlen und Fehlercodes in `tests/test_fixtures_valid_against_schema.py` und `tests/test_evidence_invalid_reasons.py` nachziehen. Sie sind Absicht: Ein vergessenes Beispiel soll auffallen.
4. Beide Parser ändern, danach die Beschreibung (`docs/factory-spec-v1.md` oder `docs/trailer-v1.md`).

Fertig, wenn Python-Tests und `mvn -B verify` in `java/` dieselben Beispiele grün durchlaufen.
