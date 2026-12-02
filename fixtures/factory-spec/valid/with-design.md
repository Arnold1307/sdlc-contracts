---
format: factory-spec/v1
ref: 'SPEC-20'
title: 'API mit OIDC und Risikoanalyse'
version: 1
state: approved
checksum: sha256:35fde78d3ec160e097158d80bd4f26d7f09ed18dbb3f59bfc5648d7acf9e3881
---

## Ziel

Geschützte HTTP-Endpunkte mit dokumentierten Architekturentscheidungen und Risiken bereitstellen.

## Nicht-Ziele

- Keine Ablösung des bestehenden Identitätsanbieters

## Akzeptanzkriterien

### AK-1

- **Gegeben** ein authentifizierter Aufrufer mit gültigem Token
- **Wenn** er den geschützten Endpunkt aufruft
- **Dann** liefert der Dienst den Status 200
- **Kritisch** ja

## Design

### ADRs

- ADR-001 (Quelle der Wahrheit für Skills)
- ADR-003 (Wissens-Plattform)

### Schnittstellen

- POST /api/v1/protected/items (JSON, Bearer PAT)
- Event outbound: spec.approved (sdlc-event/v1)

### Risiken

| Bedrohung | Schwere | Maßnahme | Owner |
|---|---|---|---|
| Spoofing über gefälschtes Token | hoch | OIDC-Signatur und Issuer prüfen | Security-Team |
| Information Disclosure im Fehlertext | mittel | Keine Stacktraces im JSON-Body | Backend-Team |

## Hintergrund

Spec mit vollständigem Design-Abschnitt gemäß WS-20.
