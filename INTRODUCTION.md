# Introduction

`sdlc-contracts` ist die maßgebliche Quelle für gemeinsame Formate, die SDLC-
Dienste austauschen. Das Repository enthält JSON Schemas, Kompatibilitäts-
Fixtures, die Factory-Spec-Dokumentation und getestete Java-/Python-Helfer.

## Start here

- Das [README](README.md) beschreibt Installation, Paketkoordinaten und
  Testbefehle.
- Vor dem Ergänzen oder Ändern eines Ereignisses den
  [Ereignisablauf](docs/event-flow.md) lesen.
- Vor Änderungen an Spec-Exporten oder Parsern die
  [Factory-Spec v1](docs/factory-spec-v1.md) lesen.
- Der [Vertragsüberblick](docs/overview.svg) zeigt den Prüfpfad.

## Consumer workflow

1. Schema und repräsentative gültige/ungültige Fixtures hier definieren oder
   aktualisieren.
2. Die passenden Fixture-, Python-, Java- oder Outbox-Tests ausführen.
3. Kompatibilität mit Sendern und Empfängern abstimmen, bevor ein nicht
   abwärtskompatibles Format veröffentlicht wird.
4. Consumer-Repositories ohne Lesezugriff auf dieses private Repo können
   gepinnte CI-Snapshots enthalten. Jeden Snapshot samt dokumentiertem Quell-
   Commit aktualisieren; Snapshots werden nicht automatisch synchronisiert.

Einige Event-Payload-Schemas sind ausdrücklich vorläufig. Ein erfolgreicher
Schema-Test belegt die Konformität mit dem gepinnten Vertrag, nicht die Live-
Zustellung oder das Ende-zu-Ende-Verhalten.

## Lokale Testdaten

Das Repository enthält synthetische gültige und ungültige Vertrags-Fixtures,
keine Benutzerkonten oder Login-Oberfläche. Ausführung und Aussagegrenzen:
[docs/local-demo.md](docs/local-demo.md).

## Engineering-Leitfaden und Agenten

- [Engineering- und Spezifikationsleitfaden](docs/engineering-guide.md)
- [Agent-Anweisungen](AGENTS.md)
- [Skills](.agents/skills/) und [Agents](.agents/agents/)
