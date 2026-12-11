"""Reine Rechenlogik der Familien-Ortung (ohne Home Assistant, damit testbar)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

STATUS_ZUHAUSE = "Zuhause"
STATUS_UNTERWEGS = "Unterwegs"
STATUS_STEHT = "Steht"
STATUS_UNBEKANNT = "Unbekannt"

RICHTUNG_ZUHAUSE = "Zuhause"
RICHTUNG_NAEHER = "Kommt näher"
RICHTUNG_WEG = "Entfernt sich"
RICHTUNG_GLEICH = "Unverändert"

STEHT_RADIUS_M = 150        # weniger Bewegung als das in STEHT_MINUTEN -> „Steht“
STEHT_MINUTEN = 10
RICHTUNG_SCHWELLE_KM = 0.2  # kleinere Änderungen gelten als „Unverändert“
RICHTUNG_FENSTER_MIN = 5
UMWEG_FAKTOR = 1.3          # Luftlinie -> Straße
STANDARD_KMH = 40.0
MIN_KMH, MAX_KMH = 15.0, 110.0


def entfernung_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Luftlinie nach Haversine."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


@dataclass
class Punkt:
    zeit: float   # Unix-Sekunden
    lat: float
    lon: float
    km: float     # Entfernung nach Hause


@dataclass
class Verlauf:
    """Kurzer Positionsverlauf (ca. 30 Minuten) für Steht/Richtung/Tempo."""

    punkte: list[Punkt] = field(default_factory=list)
    max_alter_s: float = 1800

    def add(self, p: Punkt) -> None:
        if self.punkte and abs(self.punkte[-1].zeit - p.zeit) < 1 and self.punkte[-1].lat == p.lat \
                and self.punkte[-1].lon == p.lon:
            return
        self.punkte.append(p)
        grenze = p.zeit - self.max_alter_s
        self.punkte = [x for x in self.punkte if x.zeit >= grenze]

    def _vor(self, jetzt: float, minuten: float) -> Punkt | None:
        """Jüngster Punkt, der mindestens `minuten` alt ist."""
        ziel = jetzt - minuten * 60
        alt = [x for x in self.punkte if x.zeit <= ziel]
        return alt[-1] if alt else None

    def steht(self, jetzt: float) -> bool:
        if not self.punkte:
            return False
        letzter = self.punkte[-1]
        ref = self._vor(jetzt, STEHT_MINUTEN)
        if ref is None:
            return False
        fenster = [x for x in self.punkte if x.zeit >= ref.zeit]
        return all(entfernung_km(x.lat, x.lon, letzter.lat, letzter.lon) * 1000 <= STEHT_RADIUS_M
                   for x in fenster)

    def richtung(self, jetzt: float) -> str:
        if not self.punkte:
            return RICHTUNG_GLEICH
        ref = self._vor(jetzt, RICHTUNG_FENSTER_MIN) or self.punkte[0]
        diff = self.punkte[-1].km - ref.km
        if diff <= -RICHTUNG_SCHWELLE_KM:
            return RICHTUNG_NAEHER
        if diff >= RICHTUNG_SCHWELLE_KM:
            return RICHTUNG_WEG
        return RICHTUNG_GLEICH

    def annaeherung_kmh(self, jetzt: float) -> float | None:
        """Wie schnell die Entfernung nach Hause schrumpft (nur wenn positiv)."""
        if len(self.punkte) < 2:
            return None
        ref = self._vor(jetzt, RICHTUNG_FENSTER_MIN) or self.punkte[0]
        letzter = self.punkte[-1]
        dt_h = (letzter.zeit - ref.zeit) / 3600
        if dt_h <= 0:
            return None
        kmh = (ref.km - letzter.km) * UMWEG_FAKTOR / dt_h
        return kmh if kmh > 0 else None


def fahrtzeit_min(km: float | None, kmh: float | None, zuhause: bool) -> int | None:
    """Grobe Fahrtzeit nach Hause in Minuten."""
    if zuhause:
        return 0
    if km is None:
        return None
    tempo = min(max(kmh, MIN_KMH), MAX_KMH) if kmh else STANDARD_KMH
    return max(1, round(km * UMWEG_FAKTOR / tempo * 60))


def lokal_zuhause(ssid: str | None, heim_ssids: list[str], anwesenheit: list[str | None]) -> tuple[bool, list[str]]:
    """Ob WLAN oder Bluetooth/Router das Gerät im Haus sehen. Gibt (ja/nein, Quellen) zurück."""
    quellen: list[str] = []
    if ssid and any(ssid.strip().casefold() == h.strip().casefold() for h in heim_ssids if h.strip()):
        quellen.append("WLAN")
    if any(s in ("home", "on", "Zuhause") for s in anwesenheit):
        quellen.append("Bluetooth/Router")
    return bool(quellen), quellen


def bestimme_status(
    gps_zustand: str | None,
    zonen_name: str | None,
    lokal: bool,
    steht: bool,
) -> str:
    """Deutscher Status: Zuhause, Zonenname, Steht oder Unterwegs."""
    if lokal or gps_zustand == "home":
        return STATUS_ZUHAUSE
    if gps_zustand in (None, "unknown", "unavailable"):
        return STATUS_UNBEKANNT
    if gps_zustand != "not_home":
        return zonen_name or gps_zustand
    return STATUS_STEHT if steht else STATUS_UNTERWEGS


def ereignis_text(name: str, alt: str | None, neu: str) -> str | None:
    """Logbuch-Text für einen Statuswechsel, None wenn nicht erwähnenswert."""
    if alt is None or alt == neu or STATUS_UNBEKANNT in (alt, neu):
        return None
    bewegung = {STATUS_UNTERWEGS, STATUS_STEHT}
    if alt in bewegung and neu in bewegung:
        return None  # Ampelstopps nicht ins Logbuch
    if neu == STATUS_ZUHAUSE:
        return f"{name} ist zuhause angekommen"
    if alt == STATUS_ZUHAUSE:
        if neu in bewegung:
            return f"{name} hat das Haus verlassen"
        return f"{name} hat das Haus verlassen und ist bei {neu} angekommen"
    if neu in bewegung:
        return f"{name} hat {alt} verlassen"
    return f"{name} ist bei {neu} angekommen"


# ---------- Zuhause-Erkennung: Toleranz, gelerntes WLAN, Bestätigung ----------

NAH_RADIUS_KM = 0.15          # so nah an der Heimzone gilt GPS als „zuhause“
MAX_GENAUIGKEIT_M = 200       # schlechtere GPS-Ortung erweitert den Radius nicht weiter
WEG_BESTAETIGEN_S = 180       # „weg“ erst nach 3 Minuten ohne Zuhause-Signal …
WEG_SOFORT_KM = 1.0           # … außer man ist schon deutlich weg
LERN_MINDEST = 3              # so oft zuhause gesehen, dann gilt ein WLAN als Heim-WLAN
UNGUELTIGE_SSIDS = {"", "not connected", "<not connected>", "unknown", "unavailable", "none",
                    "nicht verbunden", "<unknown ssid>"}


def gueltige_ssid(ssid: str | None) -> bool:
    return bool(ssid) and ssid.strip().casefold() not in UNGUELTIGE_SSIDS


def nah_zuhause(km: float | None, genauigkeit_m: float | None, heim_radius_m: float | None) -> bool:
    """GPS knapp außerhalb der (oft winzigen) Heimzone zählt noch als zuhause."""
    if km is None:
        return False
    grenze = max(NAH_RADIUS_KM, ((heim_radius_m or 0) + min(genauigkeit_m or 0, MAX_GENAUIGKEIT_M)) / 1000)
    return km <= grenze


@dataclass
class WlanLerner:
    """Merkt sich, welche WLANs zuhause (und welche unterwegs) gesehen werden."""

    zuhause: dict[str, int] = field(default_factory=dict)
    unterwegs: dict[str, int] = field(default_factory=dict)

    def lernen(self, ssid: str | None, sicher_zuhause: bool, sicher_weg: bool) -> bool:
        """Gibt True zurück, wenn sich etwas geändert hat."""
        if not gueltige_ssid(ssid):
            return False
        k = ssid.strip()
        if sicher_zuhause:
            self.zuhause[k] = min(self.zuhause.get(k, 0) + 1, 1000)
            return True
        if sicher_weg:
            self.unterwegs[k] = min(self.unterwegs.get(k, 0) + 1, 1000)
            return True
        return False

    def heim_ssids(self) -> list[str]:
        return [s for s, n in self.zuhause.items()
                if n >= LERN_MINDEST and n > 3 * self.unterwegs.get(s, 0)]


def weg_bestaetigt(war_zuhause: bool, roh_zuhause: bool, km: float | None,
                   weg_seit: float | None, jetzt: float) -> tuple[bool, float | None]:
    """Hält „zuhause“ kurz fest, damit ein WLAN-/GPS-Aussetzer keinen Fehlalarm auslöst.

    Gibt (zuhause, neues weg_seit) zurück.
    """
    if roh_zuhause or not war_zuhause:
        return roh_zuhause, None
    if km is not None and km >= WEG_SOFORT_KM:
        return False, None
    seit = weg_seit if weg_seit is not None else jetzt
    if jetzt - seit < WEG_BESTAETIGEN_S:
        return True, seit
    return False, None


# ---------- Mehrere Geräte je Person: welche Ortung zählt? ----------

FRISCH_FENSTER_S = 15 * 60     # Ortungen, die höchstens so viel älter als die neueste sind, gelten als „gleich frisch“
WEG_GILT_KM = 0.5              # ab dieser Entfernung zählt ein Gerät als „unterwegs“


@dataclass
class Ortung:
    quelle: str                 # Entity-ID
    zustand: str | None         # home / not_home / Zonenname
    lat: float | None
    lon: float | None
    genauigkeit: float | None
    zeit: float | None          # Unix-Sekunden der Ortung
    km: float | None = None     # Entfernung nach Hause


def waehle_ortung(ortungen: list[Ortung]) -> Ortung | None:
    """Neueste Ortung gewinnt. Sind mehrere gleich frisch, gewinnt „unterwegs“:
    liegengelassen wird ein Gerät zuhause – die Uhr am Arm ist dann die Wahrheit."""
    gueltig = [o for o in ortungen if o.zustand not in (None, "unknown", "unavailable")]
    if not gueltig:
        return ortungen[0] if ortungen else None
    mit_zeit = [o for o in gueltig if o.zeit is not None]
    if not mit_zeit:
        return gueltig[0]
    neueste = max(o.zeit for o in mit_zeit)
    frisch = [o for o in mit_zeit if neueste - o.zeit <= FRISCH_FENSTER_S]
    weg = [o for o in frisch if o.zustand != "home" and (o.km is None or o.km >= WEG_GILT_KM)]
    pool = weg or frisch
    return max(pool, key=lambda o: o.zeit)
