---
name: contracts-release
description: "Neue Version von sdlc-contracts oder sdlc-outbox veröffentlichen und in ACTOR, SpecLab und den anderen Nutzern einspielen."
---

# Release

1. Art der Änderung bestimmen: Bruch → Hauptversion, neues Optionales → Nebenversion.
2. Version in `python/pyproject.toml` und `java/pom.xml` gleich setzen, `CHANGELOG.md` und README nachziehen. Die Outbox (`java-outbox/`) hat eine eigene Version.
3. Alle Tests grün, PR gemergt.
4. Das Tag (`v…`, für die Outbox `sdlc-outbox-v…`) setzt ein Mensch oder du nach ausdrücklicher Bestätigung: Es startet die Veröffentlichung, und eine veröffentlichte Version bleibt unverändert.
5. Nutzer einzeln per PR anheben: ACTOR (`scripts/vendor-contracts.ps1`), SpecLab (`backend/libs/maven-repo`), danach `rg "sdlc-contracts"` über alle Repos für weitere Pins.

Fertig, wenn die Suche keine alte Version mehr zeigt oder jede verbliebene begründet ist.
