# Trailer v1 – Bezug zu Anforderung, Aufgabe und KI

Status: normativ · Version 1.0.0 · Gilt für Commit-Nachrichten und Pull-/Merge-Request-Beschreibungen, die ACTOR, `sdlc-spec` oder andere Werkzeuge der SDLC-Kette schreiben, und für alle Werkzeuge, die sie lesen (ReleaseProof, Pipeline, company-mcp).

Dieses Dokument ist die Quelle. Die Konformitätsfälle liegen unter `fixtures/trailers/`, die Referenzprüfung in `tests/test_trailers.py`. Jede Implementierung muss alle gültigen Fälle gleich auswerten und alle ungültigen mit dem angegebenen Fehlercode ablehnen.

## 1. Zweck

Aus einem Commit soll ohne Nachfrage hervorgehen, welche freigegebene Anforderung er umsetzt, zu welcher Aufgabe er gehört und ob eine KI beteiligt war. Die Trailer sind der einzige Weg, auf dem Git diese Angaben trägt. Werkzeuge dürfen dafür nichts anderes voraussetzen, etwa eine Datenbank oder einen laufenden Server.

## 2. Trailer

Trailer stehen am Ende der Nachricht. Sie bilden einen eigenen Absatz, durch eine Leerzeile vom Text getrennt, eine Angabe je Zeile.

| Schlüssel | Pflicht | Wert | Bedeutung |
|---|---|---|---|
| `Spec-Ref` | nur, wenn die Änderung eine Anforderung umsetzt | eine oder mehrere Kennungen, durch Komma getrennt | Kennung der freigegebenen Spec, wie `ref` im Format `factory-spec/v1`, z. B. `SPEC-21` |
| `Task-Ref` | empfohlen | genau eine Kennung | Aufgabe im schreibenden Werkzeug |
| `Assisted-by` | wenn eine KI beteiligt war | `<Werkzeug>` oder `<Werkzeug> (<Modell>)` | Beteiligung einer KI, mit Modell, wenn bekannt |
| `Approved-by`, `Reviewed-by` | nie als Freigabe | `<Name> <E-Mail>` | Selbstauskunft, siehe Abschnitt 5 |

Regeln für die Werte:

- **Kennung:** Sie besteht aus Buchstaben, Ziffern, `.`, `_` und `-` und beginnt mit einem Buchstaben oder einer Ziffer. Leerzeichen, `#` und Kommas innerhalb einer Kennung sind nicht erlaubt. `Spec-Ref` vergleicht die Kennung unverändert, also mit Groß- und Kleinschreibung.
- **Kein Platzhalter:** Ist keine Anforderung im Spiel, fehlt der Trailer. Werte wie `none`, `n/a`, `-`, `tbd` und `unknown` sind Fehler (`PLACEHOLDER`).
- **Mehrere Anforderungen:** `Spec-Ref: SPEC-21, SPEC-22` oder wiederholte Zeilen. Leser fassen beides zusammen; doppelte Kennungen zählen einmal.
- **Eine Aufgabe:** `Task-Ref` steht höchstens einmal. Mehrere Aufgaben sind ein Fehler (`MULTIPLE_TASK_REF`).
- **Modell:** Das Modell steht in runden Klammern und ist eine Kennung. Fehlt es, bleibt die KI-Beteiligung trotzdem sichtbar, das Modell gilt dann als unbekannt. Es wird nie geschätzt.
- **Schreibweise:** Schreiber verwenden genau die Schlüssel aus der Tabelle. Leser akzeptieren Groß- und Kleinschreibung.
- **Co-Authored-By:** Die Zeile bleibt gültig für die Angabe der Autoren. Als KI-Hinweis gilt sie nur, wenn Name oder Adresse ein bekanntes KI-Werkzeug nennt (Claude, Anthropic, Copilot, Cursor, Codex, Gemini, aider, Devin, ChatGPT, ACTOR).

## 3. Testbeleg für ein Kriterium

Ein Test belegt ein Akzeptanzkriterium nur mit der vollen Referenz `<ref>#<AK-n>`, z. B. `SPEC-21#AK-1` (bei Spec Kit `001-login#FR-001`). Dafür gilt:

- `AK-1` allein belegt nichts, weil jede Spec einen `AK-1` hat.
- Die Schreibweise ist exakt. `spec-21#ak-1`, `AK_1` und `AK-01` zählen nicht.
- Die Referenz muss in einer Testdatei stehen. Welche Datei eine Testdatei ist, legt das Werkzeug über Verzeichnis oder Namensmuster fest. Eine Nennung in Spec, Doku oder Quelltext ohne Testdatei zählt nicht.
- Ein fehlender Beleg ist eine Lücke des Kriteriums, kein Fehler der Spec.

## 4. Merge und Pull Request

Trailer, die nach einem Merge im Verlauf stehen sollen, müssen in der Commit-Nachricht oder in der Beschreibung des Pull Requests stehen. Ein Squash-Merge übernimmt beides in die Nachricht des Merge-Commits.

Liest ein Werkzeug den Pull Request, zählt eine Anforderung aus seiner Beschreibung nur für den Commit, den genau dieser Request erzeugt hat, und nur, wenn die Commits selbst keine nennen. Sie ist als solche zu kennzeichnen, weil die Beschreibung nach dem Merge noch änderbar ist.

## 5. Freigaben

Trailer sind Selbstauskunft. Eine Freigabe zählt nur aus einer dieser Quellen:

- dem Review oder der Approval der Forge (GitHub oder GitLab), gemergt, von einer anderen Person als dem Autor, auf dem letzten Stand;
- dem Freigabe-Export der Anforderung (`GET /api/export/specs/{vid}/approvals` in SpecLab).

`Approved-by` und `Reviewed-by` zählen nur, wenn der Leser das ausdrücklich zulässt, und dann als Selbstauskunft. Standardmäßig zählen sie nicht.

## 6. Fehler und Unbekanntes

- Ein Leser meldet eine Kennung, die er nicht kennt, als Befund. Er ignoriert sie nicht still.
- Ein ungültiger Wert ist ein Befund (`INVALID_REF`, `INVALID_VALUE`, `EMPTY_VALUE`, `PLACEHOLDER`, `MULTIPLE_TASK_REF`), kein Ergebnis „ohne Bezug“.
- Ein fehlender Trailer heißt „nicht genannt“ oder „unbekannt“, nie „nein“.
- Ein Schreiber setzt `Spec-Ref` nur für eine freigegebene Spec-Version, deren Inhalt noch zur Prüfsumme passt. Ändert sich der Inhalt nach der Freigabe, entfällt der Bezug, und der Schreiber meldet das.

## 7. Versionierung

Eine Änderung an Schlüsseln, Kennungsregeln oder Auswertung in den Abschnitten 2 bis 4 ist ein Bruch und erhöht die Hauptversion. Neue optionale Trailer sind eine Erweiterung. Leser ignorieren unbekannte Trailer.

## 8. Konformität

- `fixtures/trailers/valid/<name>.txt` mit `<name>.expected.json`: Die Nachricht gilt. Die Erwartung nennt `spec_refs`, `task_ref` und `ai` (Liste aus `tool` und `model`, `model` ist `null`, wenn es fehlt).
- `fixtures/trailers/invalid/<name>.txt` mit `<name>.error`: Die Nachricht gilt nicht. Die Datei nennt den Fehlercode.

Fehlercodes: `EMPTY_VALUE`, `INVALID_REF`, `INVALID_VALUE`, `PLACEHOLDER`, `MULTIPLE_TASK_REF`. `INVALID_VALUE` steht für einen `Assisted-by`-Wert, der nicht die Form `<Werkzeug>` oder `<Werkzeug> (<Modell>)` hat.

Die Trailer-Zeilen werden nur im letzten Absatz der Nachricht gelesen. Ein `Spec-Ref:` im Fließtext davor ist keine Angabe.

## 9. Bekannte Abweichungen der Werkzeuge

Diese Stellen entsprechen dem Vertrag noch nicht. Sie sind mit der Umstellung auf v1 zu korrigieren:

- **ReleaseProof** liest Trailer aus dem gesamten Text, nicht nur aus dem letzten Absatz (Abschnitt 8).
- **Pipeline** (`spec_coverage.py`) akzeptiert Kriterien-IDs ohne Beachtung der Schreibweise und in Varianten wie `AK_1` (Abschnitt 3).
- **ACTOR** schreibt `Assisted-by: ACTOR` in `main` und `Assisted-by: ACTOR (<Modell>)` im Branch `fix/commit-trailer`. Beide entsprechen dem Vertrag; die Variante mit Modell liefert mehr Angaben.
