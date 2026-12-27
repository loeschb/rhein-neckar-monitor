# Rhein-Neckar Monitor

Regionales Echtzeit-Dashboard für den Korridor **Worms ↔ Karlsruhe-Knielingen** (ohne Backend direkt im Browser lauffähig, optional mit Python-Mini-Proxy).

## Enthaltene Live-Module

- **Reihe 1 (Pendler-Kerndaten):**
  - **Bahn · Abfahrten** (`Worms Hbf` & `KA-Knielingen`, inkl. `🚌 Bus`-Schalter) über [Transitous](https://transitous.org/) (DELFI + DB Echtzeit)
  - **Pendel-Verbindung** (`Worms → Knielingen` & `Knielingen → Worms`)
  - **Autobahn · Staus** (`A61`, `A65`, `A6`, `A5`) über `verkehr.autobahn.de`
- **Reihe 2 (Rheinbrücken, Wetter, Luft & Pegel):**
  - **Rheinbrücken-Fokus** (`Worms / A61`, `Mannheim / A6`, `Maxau / A65`)
  - **Regional-Wetter** (`Worms` & `Karlsruhe`) über Open-Meteo
  - **Luftqualität & Pollenflug** (`AQI`, `PM2.5`, `PM10`, `NO₂`, `UV-Index`, `Erle`, `Birke`, `Gräser`, `Ambrosia` inkl. `ⓘ Info`-Legende)
  - **Rhein-Pegel** (`Worms` & `Maxau`) über `pegelonline.wsv.de`
- **Reihe 3 (Ausklappbarer Mini-World-Monitor-Layer):**
  - **Live-Flugzeuge** (`adsb.lol` / `OpenSky`, über den optionalen Mini-Proxy `server.py`)
  - **Erdbeben Oberrheingraben** (`seismicportal.eu`)

## Optional: Mini-Proxy lokal starten

Für `NINA/MoWaS` und `Live-Flugzeuge` (die von Browser-CORS blockiert werden) liegt ein abhängigkeitsfreier Python-Proxy bei:

```bash
python3 server.py
```
