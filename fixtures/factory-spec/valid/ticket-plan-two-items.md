---
format: factory-spec/v1
ref: 'SPEC-17'
title: 'Passwort-Reset'
version: 2
state: approved
checksum: sha256:be1b8fff3a87796d3544fb4ceddcdad8f9e0e491aa75405b4b0a473792c99ab0
---

## Ziel

Nutzer können ihr Passwort per E-Mail-Link zurücksetzen.

## Nicht-Ziele

- Keine SMS-Verifikation in dieser Version

## Akzeptanzkriterien

### AK-1

- **Gegeben** ein registrierter Nutzer hat sein Passwort vergessen
- **Wenn** er die Zurücksetzen-Funktion mit seiner E-Mail-Adresse auslöst
- **Dann** erhält er innerhalb von 5 Minuten einen Link

### AK-2

- **Gegeben** ein abgelaufener Reset-Link
- **Wenn** der Nutzer den Link öffnet
- **Dann** sieht er eine Fehlermeldung und keinen Formularzugriff

## Hintergrund

Freigegebene Spec mit Ticket-Plan als eigenem Abschnitt.

## Ticket-Plan

### TP-1

- **Titel** Reset-Link senden
- **Requirement** REQ-1
- **Aktion** create
- **Szenarien** AK-1, AK-2
- **Blockiert durch** 
- **Ticket** 

### TP-2

- **Titel** Abgelaufenen Link prüfen
- **Requirement** REQ-1
- **Aktion** create
- **Szenarien** AK-2
- **Blockiert durch** TP-1
- **Ticket** OPS-40
