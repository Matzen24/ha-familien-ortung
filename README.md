# Familien-Ortung

Deutschsprachige Home-Assistant-Integration zur Ortung der Familie – ein schlanker Ersatz für iCloud3.

## Funktionen

- **Ort & Status** je Person: Zuhause, in einer Zone, unterwegs, steht
- **Entfernung & Richtung** zu Hause (nähert sich / entfernt sich)
- **Ankunftszeit** (geschätzte Fahrtzeit und Uhrzeit)
- **Ereignisprotokoll** im Logbuch („… ist zu Hause angekommen“)
- **Im Haus**: Abgleich mit Heim-WLAN (SSID-Sensor der Companion-App) und Anwesenheits-/Bluetooth-Entitäten
- **Apple „Wo ist?“**: Geräte ohne App (Apple Watch, iPad) samt Akkustand

## Installation über HACS

1. HACS → ⋮ → **Benutzerdefinierte Repositories**
2. URL `https://github.com/Matzen24/ha-familien-ortung`, Typ **Integration**
3. „Familien-Ortung“ herunterladen, Home Assistant neu starten
4. Einstellungen → Geräte & Dienste → **Integration hinzufügen** → „Familien-Ortung“

## Einrichtung

- **Person**: Name, GPS-Tracker (z. B. Companion-App), optional SSID-Sensor, Heim-WLAN-Namen und Anwesenheits-Entitäten.
- **Apple-Konto**: Apple-ID und Passwort, danach den Bestätigungscode (2FA) eingeben. Alle Geräte des Kontos erscheinen als Tracker mit Akkusensor.
