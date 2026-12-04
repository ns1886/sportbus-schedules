# poi_tipps.json – kuratierte Tipps "In der Nähe" (SB-17)

Die App zeigt Orte im Umkreis von 300 m um eine Haltestelle (Apple Maps).
Einträge hier erscheinen zusätzlich, ganz oben und mit Badge "Tipp".
Heisst ein Tipp gleich wie ein Apple-Maps-Ort, wird dieser Ort markiert statt doppelt gezeigt.
Die App lädt die Datei höchstens alle 24 Stunden neu.

Beispiel:

```json
{
  "tipps": [
    {
      "name": "Restaurant Beispiel",
      "kategorie": "essen",
      "lat": 46.7280,
      "lon": 9.5560,
      "text_de": "Gute Pizza, 2 Min. ab Haltestelle",
      "text_en": "Great pizza, 2 min from the stop",
      "url": "https://www.example.ch"
    }
  ]
}
```

`kategorie`: essen, cafe, ski, shops, praktisch
`url` (optional): Website des Orts – erscheint als Button "Website". Hat Apple Maps schon eine Website hinterlegt, wird sie sonst automatisch verwendet.
