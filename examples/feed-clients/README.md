# Ereignis-Feed-Clients

Kleine Java-21- und Python-3.12+-Clients für `GET /api/v1/events`. Beide Beispiele
unterstützen Cursor, Typfilter und Paginierung; der Python-Client enthält zusätzlich
optionale Filter für Dienst, Umgebung und Spec-Referenz. HTTP-Fehler werden explizit
gemeldet, ohne den Dienst-Token in Fehlermeldungen auszugeben.

Die Clients verarbeiten keine Events automatisch und speichern den Cursor nicht. Der
Konsument muss Ereignisverarbeitung und Cursor-Commit atomar/idempotent in seiner eigenen
Datenbank durchführen. Retry und Backoff bleiben ebenfalls Verantwortung des Konsumenten.

Tests:

```powershell
Set-Location examples\feed-clients\java
mvn -B verify

Set-Location ..\python
python -m pip install -e ".[test]"
python -m pytest -v
```

Der Backend-Lasttest für den Feed liegt in `company-mcp/backend`:

```powershell
Set-Location C:\Develop\SDLC\company-mcp\backend
mvn -B -Dcompany.mcp.load-test=true -Dtest=EventFeedLoadTest test
```
