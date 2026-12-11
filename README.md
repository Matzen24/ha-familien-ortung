# Familien-Ortung

Deutschsprachige Home-Assistant-Integration zur Ortung der Familie – ein schlanker Ersatz für iCloud3.

## Funktionen

- **Ort & Status** je Person: Zuhause, in einer Zone, unterwegs, steht
- **Entfernung & Richtung** zu Hause (nähert sich / entfernt sich)
- **Ankunftszeit** (geschätzte Fahrtzeit und Uhrzeit)
- **Ereignisprotokoll** im Logbuch („… ist zu Hause angekommen“)
- **Im Haus**: Abgleich mit Heim-WLAN (SSID-Sensor der Companion-App) und Anwesenheits-/Bluetooth-Entitäten
- **Apple „Wo ist?“**: Geräte ohne App (Apple Watch, iPad) samt Akkustand

## Dashboard

Nach der Installation erscheint in der Seitenleiste **Familien-Ortung**: Radar mit Entfernung und Richtung, Karten je Person (Status, Akku, Fahrtzeit/Ankunft), weitere Apple-Geräte (Watch, iPad) mit Akku und ein gemeinsames Ereignisprotokoll. Keine Karte und keine YAML-Konfiguration nötig.

## Installation über HACS

1. HACS → ⋮ → **Benutzerdefinierte Repositories**
2. URL `https://github.com/Matzen24/ha-familien-ortung`, Typ **Integration**
3. „Familien-Ortung“ herunterladen, Home Assistant neu starten
4. Einstellungen → Geräte & Dienste → **Integration hinzufügen** → „Familien-Ortung“

## Einrichtung

**Empfohlen:** Integration hinzufügen → **„Familie automatisch einrichten“**. Alle Personen mit Companion-App werden auf einmal angelegt, WLAN-Sensor und Router/Bluetooth-Tracker werden selbst zugeordnet. Das Heim-WLAN muss niemand eintragen: Die Integration lernt es, sobald das Handy per GPS sicher zuhause ist.

Zuhause-Erkennung: WLAN, Router/Bluetooth oder GPS (mit Toleranz um die Heimzone). „Weg“ wird erst nach 3 Minuten ohne Zuhause-Signal gemeldet – kurze WLAN-Aussetzer lösen keinen Fehlalarm aus.

Von Hand:

- **Person**: Name, GPS-Tracker (z. B. Companion-App), optional SSID-Sensor, Heim-WLAN-Namen und Anwesenheits-Entitäten.
- **Apple-Konto**: Apple-ID und Passwort, danach den Bestätigungscode (2FA) eingeben. Alle Geräte des Kontos erscheinen als Tracker mit Akkusensor.
