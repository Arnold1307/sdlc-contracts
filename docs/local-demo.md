# sdlc-contracts: lokale Testdaten

Contract-Änderungsablauf und Quellen: [Engineering-Leitfaden](engineering-guide.md).

Dieses Repository enthält Vertragsdateien und synthetische Fixtures, keine
Anwendung, Nutzerkonten oder Login-Oberfläche.

- `fixtures/events/`, `fixtures/evidence/` und `fixtures/factory-spec/`
  enthalten gültige und ungültige Beispiele.
- `tests/` prüft die Fixtures gegen die Schemas und die dokumentierten
  Ablehnungsfälle.

Die Tests belegen Schema-/Fixture-Konformität, nicht Live-Zustellung oder
Ende-zu-Ende-Integration. Ausführungsbefehle stehen in der
[README](../README.md).
