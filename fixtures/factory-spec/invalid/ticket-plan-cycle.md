---
format: factory-spec/v1
ref: 'SPEC-17'
title: 'Passwort-Reset'
version: 2
state: approved
checksum: sha256:76462ae0ee94572c25a0a2e3e27d873ed45e057254c354695315b5b3a9acbd28
---

## Ziel

Nutzer können ihr Passwort per E-Mail-Link zurücksetzen.

## Nicht-Ziele

## Akzeptanzkriterien

### AK-1

- **Gegeben** ein registrierter Nutzer hat sein Passwort vergessen
- **Wenn** er die Zurücksetzen-Funktion mit seiner E-Mail-Adresse auslöst
- **Dann** erhält er innerhalb von 5 Minuten einen Link

## Hintergrund

Zyklische Blockier-Kanten im Ticket-Plan.

## Ticket-Plan

### TP-1

- **Titel** Reset-Link senden
- **Requirement** REQ-1
- **Aktion** create
- **Szenarien** AK-1
- **Blockiert durch** TP-2
- **Ticket** 

### TP-2

- **Titel** Abgelaufenen Link prüfen
- **Requirement** REQ-1
- **Aktion** create
- **Szenarien** AK-1
- **Blockiert durch** TP-1
- **Ticket** 
