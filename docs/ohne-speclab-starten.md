# Mit Dateien starten, ohne SpecLab

Für Teams, die Anforderungen und Commits verbinden wollen, bevor sie einen Server betreiben. Es braucht Git und
Python ab 3.12. Die Dateien haben das Format [`factory-spec/v1`](factory-spec-v1.md); SpecLab, ACTOR und
ReleaseProof lesen dasselbe Format.

## Einrichten

`sdlc-spec` ist noch in keinem Release enthalten. Bis dahin aus einem Checkout dieses Repos installieren:

```bash
python -m pip install ./python
```

Im eigenen Repository einen Hook anlegen und einchecken:

```bash
mkdir -p .githooks
printf '#!/bin/sh\nexec sdlc-spec commit-msg "$1" --warn\n' > .githooks/commit-msg
chmod +x .githooks/commit-msg
git config core.hooksPath .githooks   # einmal je Klon
```

`--warn` hält keinen Commit auf. Wenn sich das Team daran gewöhnt hat, die Option entfernen.

## Ablauf

```bash
sdlc-spec new SPEC-1 "Passwort-Reset"            # legt specs/SPEC-1.md an
# TODO-Stellen ausfüllen: Ziel, Nicht-Ziele, Akzeptanzkriterien
sdlc-spec approve specs/SPEC-1.md --by "Petra Beispiel"
git add specs && git commit                      # über einen Pull Request mit Review
```

Jeder zugehörige Commit endet mit dem Bezug, und ein Test nennt das Kriterium, das er belegt:

```
feat: Reset-Link versenden

Spec-Ref: SPEC-1
```

Schreibweise, mehrere Anforderungen, `Assisted-by` und die Testkennung sind in [docs/trailer-v1.md](trailer-v1.md) festgelegt.

```python
# SPEC-1#AK-1
def test_link_kommt_an(): ...
```

In der CI:

```bash
sdlc-spec check
releaseproof gaps --from v1.0.0 --approvals specs/approvals.json --out nachweis
```

## Wenn sich eine freigegebene Spec ändert

Eine Freigabe gilt für genau einen Inhalt. `sdlc-spec check` meldet eine nachträgliche Änderung als
`CHECKSUM_MISMATCH`. `sdlc-spec seal specs/SPEC-1.md` macht daraus die nächste Version im Entwurf, die wieder
freigegeben werden muss. Frühere Freigaben bleiben in `approvals.json` stehen.

## Grenzen

- `approve` hält einen Namen fest, es beweist keine Identität. Belastbar wird die Freigabe erst durch das Review
  des Pull Requests, der `specs/` ändert.
- Der Hook läuft auf dem Rechner der Entwickelnden und lässt sich mit `--no-verify` umgehen. Verbindlich ist die CI.
- Workshop-Fragen, Rollen, Audit-Log und Ticket-Plan bietet nur SpecLab.
