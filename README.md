# Familien-Ortung

**Family location tracking for Home Assistant – a simple iCloud3 replacement** · [Deutsch ↓](#deutsch)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/Matzen24/ha-familien-ortung/actions/workflows/validate.yml/badge.svg)](https://github.com/Matzen24/ha-familien-ortung/actions/workflows/validate.yml)

Familien-Ortung shows where everybody in the family is: at home, in a zone, on the way, how far and when they will arrive. It combines the **Home Assistant companion app**, **home Wi-Fi / router / Bluetooth** and **Apple Find My** (iPhone, Apple Watch, iPad) – and always uses the freshest location.

- **Status per person**: Home, zone name (e.g. School, Work), On the way, Stopped
- **Distance, direction** (approaching / moving away), **travel time and ETA**
- **Several devices per person**: phone app plus iPhone/Watch from Find My – a phone left at home no longer means "home"
- **Robust home detection**: learns your home Wi-Fi by itself, tolerance around a small home zone, "away" only after 3 minutes without a home signal
- **Event log** in the logbook ("… arrived home")
- **Sidebar dashboard** with radar, person cards, map on click, other Apple devices with product pictures and battery

## Requirements
- Home Assistant 2025.1 or newer
- The Home Assistant companion app on the phones (recommended) and/or an Apple account for Find My

## Installation (HACS)
[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Matzen24&repository=ha-familien-ortung&category=integration)

1. HACS → ⋮ → *Custom repositories* → add `https://github.com/Matzen24/ha-familien-ortung`, category *Integration*.
2. Install **Familien-Ortung**, restart Home Assistant.
3. *Settings → Devices & services → Add integration → Familien-Ortung → Set up family automatically*.
4. Optional: add the integration again → *Connect Apple account* for Watch, iPad and phones without the app.

Automatic setup finds every `person` with a companion app GPS tracker and assigns the Wi-Fi sensor, router/Bluetooth trackers and matching Find My devices. The only thing you type yourself is the Apple ID (with its 2FA code).

## Dashboard
After setup a **Familien-Ortung** page appears in the sidebar – no cards, no resources, no YAML.

## Privacy
Everything runs locally in Home Assistant. Find My data comes directly from Apple via [pyicloud](https://github.com/timlaing/pyicloud); the session is stored in `.storage/familien_ortung_apple`. Product pictures are loaded from Apple's image server, the map from OpenStreetMap.

---

<a id="deutsch"></a>
# Deutsch

**Familien-Ortung zeigt, wo die Familie ist:** zuhause, in einer Zone, unterwegs – mit Entfernung, Richtung und Ankunftszeit. Genutzt werden die **Home-Assistant-App**, **Heim-WLAN / Router / Bluetooth** und **Apple „Wo ist?“** (iPhone, Apple Watch, iPad). Es zählt immer die frischeste Ortung.

- **Status je Person**: Zuhause, Zonenname (z. B. Schule, Arbeit), Unterwegs, Steht
- **Entfernung, Richtung** (kommt näher / entfernt sich), **Fahrtzeit und Ankunft**
- **Mehrere Geräte je Person**: Handy-App plus iPhone/Uhr aus „Wo ist?“ – ein liegengelassenes Handy bedeutet nicht mehr „zuhause“
- **Sichere Zuhause-Erkennung**: Heim-WLAN wird selbst gelernt, Toleranz um eine kleine Heimzone, „weg“ erst nach 3 Minuten ohne Zuhause-Signal
- **Ereignisprotokoll** im Logbuch („… ist zuhause angekommen“)
- **Dashboard in der Seitenleiste**: Radar, Personenkarten, Karte beim Klick, weitere Apple-Geräte mit Produktbild und Akku

## Installation über HACS
1. HACS → ⋮ → **Benutzerdefinierte Repositories** → `https://github.com/Matzen24/ha-familien-ortung`, Typ **Integration**.
2. **Familien-Ortung** herunterladen, Home Assistant neu starten.
3. *Einstellungen → Geräte & Dienste → Integration hinzufügen → Familien-Ortung →* **Familie automatisch einrichten**.
4. Optional: Integration noch einmal hinzufügen → **Apple-Konto verbinden** (für Uhr, iPad und Handys ohne App).

Die automatische Einrichtung findet jede Person mit Companion-App und ordnet WLAN-Sensor, Router-/Bluetooth-Tracker und passende „Wo ist?“-Geräte selbst zu. Von Hand eingeben muss man nur die Apple-ID (mit Bestätigungscode).

Einzelne Personen lassen sich auch von Hand anlegen und unter **Konfigurieren** anpassen (GPS-Tracker, weitere Geräte, WLAN-Sensor, Heim-WLAN, Anwesenheit, Logbuch).

## Datenschutz
Alles läuft lokal in Home Assistant. „Wo ist?“-Daten kommen direkt von Apple; die Sitzung liegt in `.storage/familien_ortung_apple`. Produktbilder kommen von Apples Bildserver, die Karte von OpenStreetMap.

## Lizenz
MIT
