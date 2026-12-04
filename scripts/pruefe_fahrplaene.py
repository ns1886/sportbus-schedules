#!/usr/bin/env python3
"""
Prüft alle Fahrplan-Dateien im Repo, bevor sie bei den App-Nutzern landen.

Aufruf:  python3 scripts/pruefe_fahrplaene.py
Ergebnis: Exit-Code 0 = alles gut, 1 = Fehler gefunden.
Fehler werden zusätzlich als GitHub-Annotationen ausgegeben (::error ...).
"""
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fehler: list[str] = []
warnungen: list[str] = []
ZEIT = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
KATEGORIEN = {"essen", "cafe", "ski", "shops", "praktisch"}


def fehler_melden(datei: str, text: str) -> None:
    fehler.append(f"{datei}: {text}")
    print(f"::error file={datei}::{text}")


def warnung_melden(datei: str, text: str) -> None:
    warnungen.append(f"{datei}: {text}")
    print(f"::warning file={datei}::{text}")


def lade_json(datei: str):
    pfad = os.path.join(ROOT, datei)
    if not os.path.exists(pfad):
        fehler_melden(datei, "Datei fehlt")
        return None
    try:
        with open(pfad, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        fehler_melden(datei, f"Kein gültiges JSON (Zeile {e.lineno}, Spalte {e.colno}): {e.msg}")
        return None


def minuten(zeit: str) -> int:
    h, m = zeit.split(":")
    return int(h) * 60 + int(m)


def pruefe_haltestellen():
    daten = lade_json("haltestellen.json")
    if not daten:
        return {}
    halte = daten.get("haltestellen", {})
    for hid, h in halte.items():
        if h.get("id") != hid:
            fehler_melden("haltestellen.json", f"'{hid}': id stimmt nicht mit dem Schlüssel überein")
        if not h.get("name"):
            fehler_melden("haltestellen.json", f"'{hid}': Name fehlt")
        lat, lon = h.get("latitude"), h.get("longitude")
        if lat is not None and not (46.6 < lat < 46.8 and 9.5 < lon < 9.6):
            warnung_melden("haltestellen.json", f"'{hid}': Koordinate {lat},{lon} liegt nicht im Raum Lenzerheide")
    return halte


def pruefe_fahrplan(datei: str, halte: dict):
    d = lade_json(datei)
    if d is None:
        return
    if not isinstance(d.get("linien"), dict) or not d["linien"]:
        fehler_melden(datei, "'linien' fehlt oder ist leer")
        return
    if not d.get("gueltig"):
        fehler_melden(datei, "'gueltig' fehlt")

    alle_namen = set()
    for key, linie in d["linien"].items():
        ort = f"Linie {key}"
        for feld in ("name", "orderedHaltestellen", "haltestellen"):
            if feld not in linie:
                fehler_melden(datei, f"{ort}: Feld '{feld}' fehlt")
                return
        reihenfolge = linie["orderedHaltestellen"]
        zeiten = linie["haltestellen"]

        for hid in reihenfolge:
            if halte and hid not in halte:
                fehler_melden(datei, f"{ort}: Haltestelle '{hid}' ist in haltestellen.json unbekannt")
            else:
                alle_namen.add(halte.get(hid, {}).get("name", hid))
            if hid not in zeiten:
                fehler_melden(datei, f"{ort}: keine Zeiten für '{hid}'")
        for hid in zeiten:
            if hid not in reihenfolge:
                warnung_melden(datei, f"{ort}: '{hid}' hat Zeiten, steht aber nicht in orderedHaltestellen")

        # Format und Reihenfolge je Haltestelle
        for hid, liste in zeiten.items():
            for z in liste:
                if not isinstance(z, str) or not ZEIT.match(z):
                    fehler_melden(datei, f"{ort}, {hid}: ungültige Zeit '{z}' (erwartet HH:mm)")
            gueltige = [z for z in liste if isinstance(z, str) and ZEIT.match(z)]
            for a, b in zip(gueltige, gueltige[1:]):
                if minuten(b) <= minuten(a):
                    fehler_melden(datei, f"{ort}, {hid}: {b} kommt nach {a} (Zeiten müssen aufsteigend sein)")

        # Gleich viele Kurse an jeder Haltestelle (die App ordnet Kurse über die Position zu)
        anzahlen = {hid: len(zeiten.get(hid, [])) for hid in reihenfolge}
        if len(set(anzahlen.values())) > 1:
            details = ", ".join(f"{h}={n}" for h, n in anzahlen.items())
            fehler_melden(datei, f"{ort}: ungleiche Anzahl Kurse je Haltestelle ({details})")
            continue

        # Jeder Kurs muss entlang der Strecke vorwärts laufen
        kurse = min(anzahlen.values()) if anzahlen else 0
        for k in range(kurse):
            vorher = None
            for hid in reihenfolge:
                z = zeiten[hid][k]
                if not ZEIT.match(z):
                    break
                if vorher and minuten(z) < minuten(vorher[1]):
                    fehler_melden(datei, f"{ort}, Kurs {k + 1}: {hid} {z} liegt vor {vorher[0]} {vorher[1]}")
                    break
                vorher = (hid, z)

    # Skigebiet-Einstiege müssen echte Haltestellennamen sein
    for name, anlage in (d.get("skigebiet") or {}).items():
        if name not in alle_namen:
            fehler_melden(datei, f"skigebiet: '{name}' ist kein Haltestellenname in diesem Fahrplan")
        if not anlage:
            fehler_melden(datei, f"skigebiet: Anlage für '{name}' fehlt")

    for key, hinweis in (d.get("hinweise") or {}).items():
        if not hinweis.get("de") or not hinweis.get("en"):
            fehler_melden(datei, f"hinweise.{key}: Text 'de' oder 'en' fehlt")


def pruefe_config(halte: dict):
    config = lade_json("fahrplan_config.json")
    if not config:
        return
    perioden = config.get("fahrplaene", [])
    if not perioden:
        fehler_melden("fahrplan_config.json", "keine Perioden in 'fahrplaene'")
        return

    dateien = set()
    bereiche = []
    for i, p in enumerate(perioden, 1):
        ort = f"Periode {i} ({p.get('beschreibung', '?')})"
        try:
            von = date.fromisoformat(p["gueltigVon"])
            bis = date.fromisoformat(p["gueltigBis"])
        except (KeyError, ValueError):
            fehler_melden("fahrplan_config.json", f"{ort}: gueltigVon/gueltigBis fehlt oder ist kein Datum (JJJJ-MM-TT)")
            continue
        if bis < von:
            fehler_melden("fahrplan_config.json", f"{ort}: endet ({bis}) vor dem Start ({von})")
        if not p.get("filename"):
            fehler_melden("fahrplan_config.json", f"{ort}: filename fehlt")
            continue
        dateien.add(p["filename"])
        if p.get("pdfFilename") and not os.path.exists(os.path.join(ROOT, p["pdfFilename"])):
            fehler_melden("fahrplan_config.json", f"{ort}: PDF '{p['pdfFilename']}' fehlt im Repo")
        bereiche.append((von, bis, ort))

    bereiche.sort()
    for (v1, b1, o1), (v2, b2, o2) in zip(bereiche, bereiche[1:]):
        if v2 <= b1:
            fehler_melden("fahrplan_config.json", f"{o1} und {o2} überschneiden sich ({v2} – {b1})")
        elif (v2 - b1).days > 1:
            warnung_melden("fahrplan_config.json", f"Lücke ohne Fahrplan von {b1} bis {v2} (gewollt?)")

    heute = date.today()
    if bereiche and bereiche[-1][1] < heute:
        warnung_melden("fahrplan_config.json", f"Die letzte Periode endet am {bereiche[-1][1]} – danach zeigt die App keinen Fahrplan")

    for datei in sorted(dateien):
        pruefe_fahrplan(datei, halte)


def pruefe_app_version():
    d = lade_json("app_version_config.json")
    if not d:
        return
    for feld in ("minRequiredVersion", "latestVersion", "updateURL"):
        if not d.get(feld):
            fehler_melden("app_version_config.json", f"Feld '{feld}' fehlt")


def pruefe_tipps():
    d = lade_json("poi_tipps.json")
    if d is None:
        return
    for i, t in enumerate(d.get("tipps", []), 1):
        ort = f"Tipp {i} ({t.get('name', '?')})"
        if not t.get("name"):
            fehler_melden("poi_tipps.json", f"{ort}: name fehlt")
        if t.get("kategorie") not in KATEGORIEN:
            fehler_melden("poi_tipps.json", f"{ort}: kategorie muss eine von {sorted(KATEGORIEN)} sein")
        if not isinstance(t.get("lat"), (int, float)) or not isinstance(t.get("lon"), (int, float)):
            fehler_melden("poi_tipps.json", f"{ort}: lat/lon müssen Zahlen sein")
        if t.get("url") and not str(t["url"]).startswith("https://"):
            warnung_melden("poi_tipps.json", f"{ort}: url sollte mit https:// beginnen")


def main() -> int:
    halte = pruefe_haltestellen()
    pruefe_config(halte)
    pruefe_app_version()
    pruefe_tipps()

    print()
    print(f"Ergebnis: {len(fehler)} Fehler, {len(warnungen)} Warnungen")
    zusammenfassung = os.environ.get("GITHUB_STEP_SUMMARY")
    bericht = os.path.join(ROOT, "pruefbericht.md")
    zeilen = ["## Fahrplan-Prüfung", ""]
    zeilen += [f"- ❌ {f}" for f in fehler] or ["- ✅ Keine Fehler"]
    if warnungen:
        zeilen += ["", "### Warnungen", ""] + [f"- ⚠️ {w}" for w in warnungen]
    text = "\n".join(zeilen) + "\n"
    with open(bericht, "w", encoding="utf-8") as f:
        f.write(text)
    if zusammenfassung:
        with open(zusammenfassung, "a", encoding="utf-8") as f:
            f.write(text)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
