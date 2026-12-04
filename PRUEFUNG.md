# Automatische Fahrplan-Prüfung

Bei jedem Push prüft die GitHub Action **Fahrplan-Prüfung** (`.github/workflows/fahrplan-pruefung.yml`) alle Dateien:

- `fahrplan_config.json`: Datumsformat, keine Überschneidungen, Dateien und PDFs vorhanden (Lücken = Warnung)
- jeder Fahrplan: gültiges JSON, Zeiten im Format HH:mm und aufsteigend, alle Haltestellen in `haltestellen.json` bekannt,
  gleich viele Kurse an jeder Haltestelle, jeder Kurs läuft vorwärts, `skigebiet`-Namen existieren
- `app_version_config.json` und `poi_tipps.json`

**Wo sehe ich Fehler?**
- Rotes ✗ am Commit bzw. im Tab *Actions*
- Automatisch ein Issue **„Fahrplan-Fehler gefunden"** (Label `fahrplan-fehler`) – schliesst sich selbst, sobald alles wieder grün ist

**Lokal prüfen (vor dem Push):** `python3 scripts/pruefe_fahrplaene.py`

`haltestellen.json` ist eine Kopie der Datei aus der App und dient nur der Prüfung. Neue Haltestellen müssen in beiden Dateien ergänzt werden.
