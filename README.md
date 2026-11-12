# sdlc-contracts

Gemeinsame Formate zwischen SpecLab, ACTOR, ai-learning, Pontix und Pipeline. Dieses Repo ist die einzige Quelle für diese Formate.

## Inhalt

- `docs/factory-spec-v1.md`: normative Beschreibung des Markdown-Formats `factory-spec/v1`
- `docs/observability-java.md`: gemeinsames Micrometer-/OTLP-Muster für Java-Dienste (WS-02)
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

## Einbinden

Die Pakete werden bei einem Tag `v*` veröffentlicht (Workflow `.github/workflows/release.yml`).

### Maven (Java)

Koordinate: `de.sdlc:sdlc-contracts:2.0.0`. Die Pakete liegen in GitHub Packages, Lesezugriff braucht einen Token mit `read:packages`.

```xml
<repositories>
  <repository>
    <id>github</id>
    <url>https://maven.pkg.github.com/OWNER/sdlc-contracts</url>
  </repository>
</repositories>

<dependencies>
  <dependency>
    <groupId>de.sdlc</groupId>
    <artifactId>sdlc-contracts</artifactId>
    <version>2.0.0</version>
  </dependency>
</dependencies>
```

In `~/.m2/settings.xml` den Zugang hinterlegen:

```xml
<server>
  <id>github</id>
  <username>DEIN_GITHUB_USER</username>
  <password>DEIN_TOKEN_MIT_read:packages</password>
</server>
```

Lokal ohne GitHub Packages: `cd java && mvn -B -q install`, danach ist das Paket im lokalen Maven-Repository verfügbar.

### pip (Python)

Installation direkt aus dem Git-Repo (Unterverzeichnis `python`):

```bash
pip install "sdlc-contracts @ git+https://github.com/OWNER/sdlc-contracts.git@v2.0.0#subdirectory=python"
```

Oder das Wheel aus dem GitHub-Release `v2.0.0`:

```bash
pip install https://github.com/OWNER/sdlc-contracts/releases/download/v2.0.0/sdlc_contracts-2.0.0-py3-none-any.whl
```

Lokal aus dem Checkout: `python -m pip install ./python`. Voraussetzung ist Python 3.12 oder neuer.

## Parser-Entscheidungen

Die Parser in Java und Python folgen den Regeln in `docs/factory-spec-v1.md`, Abschnitt 9 (Parser-Entscheidungen). Dazu gehören leere Prüfsummen (zählen als fehlend), die Behandlung leerer und doppelter Abschnitte, Dubletten in Kriterien (der erste Eintrag gewinnt) und die strenge Kritisch-Markierung (nur exakt `ja`). Diese Regeln sind normativ und ergänzen die Fixtures.
