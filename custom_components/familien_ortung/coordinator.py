"""Sammelt GPS, WLAN und Bluetooth/Router einer Person und berechnet den deutschen Status."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_LATITUDE, ATTR_LONGITUDE
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ANWESENHEIT,
    CONF_GPS,
    CONF_HEIM_SSIDS,
    CONF_LOGBUCH,
    CONF_NAME,
    CONF_SSID,
    CONF_ZUSATZ,
    DOMAIN,
    UPDATE_MINUTEN,
    VERLAUF_MAX,
)
from .logic import (
    RICHTUNG_ZUHAUSE,
    STATUS_ZUHAUSE,
    Punkt,
    WEG_GILT_KM,
    Ortung,
    Verlauf,
    WlanLerner,
    bestimme_status,
    entfernung_km,
    ereignis_text,
    fahrtzeit_min,
    gueltige_ssid,
    lokal_zuhause,
    nah_zuhause,
    waehle_ortung,
    weg_bestaetigt,
)

_LOGGER = logging.getLogger(__name__)


def heim_ssids(text: str | list[str] | None) -> list[str]:
    if not text:
        return []
    if isinstance(text, list):
        return [t.strip() for t in text if t.strip()]
    return [t.strip() for t in text.split(",") if t.strip()]


class OrtungCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Eine Person = ein Config-Entry = ein Coordinator."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(minutes=UPDATE_MINUTEN), config_entry=entry,
        )
        self.entry = entry
        self.verlauf = Verlauf()
        self.status: str | None = None
        self.status_seit: datetime | None = None
        self.ereignisse: list[dict[str, str]] = []
        self.lerner = WlanLerner()
        self._weg_seit: float | None = None
        self._zeiten: dict[str, float] = {}   # wann jeder Tracker zuletzt wirklich geortet hat
        self._store: Store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")

    @property
    def cfg(self) -> dict[str, Any]:
        # Optionen ersetzen die Einrichtung ganz (sonst bliebe ein geleertes Feld aus data stehen)
        if self.entry.options:
            return {CONF_NAME: self.entry.data[CONF_NAME], **self.entry.options}
        return dict(self.entry.data)

    @property
    def person(self) -> str:
        return self.cfg[CONF_NAME]

    def tracker(self) -> list[str]:
        """Haupt-Tracker (Companion-App) und weitere Geräte der Person (iPhone/Watch aus Find My)."""
        c = self.cfg
        zusatz = c.get(CONF_ZUSATZ)
        if zusatz is None:  # nie eingestellt -> passende iPhones/Uhren aus Find My selbst finden
            from .erkennung import begleitgeraete  # noqa: PLC0415

            zusatz = begleitgeraete(self.hass, self.person)
        return [c[CONF_GPS], *[t for t in zusatz if t != c[CONF_GPS]]]

    def _ortungszeit(self, eid: str) -> float | None:
        st = self.hass.states.get(eid)
        if st and (g := st.attributes.get("geortet")):
            if d := dt_util.parse_datetime(str(g)):
                return d.timestamp()
        return self._zeiten.get(eid)

    def quell_entitaeten(self) -> list[str]:
        c = self.cfg
        ids = self.tracker()
        if c.get(CONF_SSID):
            ids.append(c[CONF_SSID])
        ids += list(c.get(CONF_ANWESENHEIT) or [])
        return ids

    async def async_load(self) -> None:
        daten = await self._store.async_load() or {}
        self.status = daten.get("status")
        if seit := daten.get("status_seit"):
            self.status_seit = dt_util.parse_datetime(seit)
        self.ereignisse = daten.get("ereignisse", [])
        self._zeiten = {k: float(v) for k, v in (daten.get("zeiten") or {}).items()}
        wlan = daten.get("wlan") or {}
        self.lerner = WlanLerner(dict(wlan.get("zuhause", {})), dict(wlan.get("unterwegs", {})))

    def _speichern(self) -> None:
        self._store.async_delay_save(lambda: {
            "status": self.status,
            "status_seit": self.status_seit.isoformat() if self.status_seit else None,
            "ereignisse": self.ereignisse,
            "zeiten": self._zeiten,
            "wlan": {"zuhause": self.lerner.zuhause, "unterwegs": self.lerner.unterwegs},
        }, 10)

    @callback
    def async_start_listening(self) -> None:
        @callback
        def _geaendert(event: Event[EventStateChangedData]) -> None:
            alt, neu = event.data["old_state"], event.data["new_state"]
            eid = event.data["entity_id"]
            # Echte neue Ortung (nicht nur Wiederherstellung nach Neustart) -> Zeit merken
            if eid in self.tracker() and alt is not None and neu is not None and (
                alt.state != neu.state
                or alt.attributes.get(ATTR_LATITUDE) != neu.attributes.get(ATTR_LATITUDE)
                or alt.attributes.get(ATTR_LONGITUDE) != neu.attributes.get(ATTR_LONGITUDE)
            ):
                self._zeiten[eid] = dt_util.utcnow().timestamp()
                self._speichern()
            self.async_set_updated_data(self._berechne())

        self.entry.async_on_unload(
            async_track_state_change_event(self.hass, self.quell_entitaeten(), _geaendert)
        )

    async def _async_update_data(self) -> dict[str, Any]:
        return self._berechne()

    def _berechne(self) -> dict[str, Any]:
        c = self.cfg
        jetzt = dt_util.utcnow()
        ts = jetzt.timestamp()

        heim = self.hass.states.get("zone.home")
        hlat = heim.attributes[ATTR_LATITUDE] if heim else None
        hlon = heim.attributes[ATTR_LONGITUDE] if heim else None
        ortungen: list[Ortung] = []
        for eid in self.tracker():
            st = self.hass.states.get(eid)
            if st is None:
                continue
            la, lo = st.attributes.get(ATTR_LATITUDE), st.attributes.get(ATTR_LONGITUDE)
            ortungen.append(Ortung(
                eid, st.state, la, lo, st.attributes.get("gps_accuracy"), self._ortungszeit(eid),
                entfernung_km(la, lo, hlat, hlon) if None not in (la, lo, hlat, hlon) else None,
            ))
        gewaehlt = waehle_ortung(ortungen)
        gps_zustand = gewaehlt.zustand if gewaehlt else None
        lat = gewaehlt.lat if gewaehlt else None
        lon = gewaehlt.lon if gewaehlt else None
        genauigkeit = gewaehlt.genauigkeit if gewaehlt else None
        km = gewaehlt.km if gewaehlt else None
        quelle = gewaehlt.quelle if gewaehlt else c[CONF_GPS]
        if km is not None:
            self.verlauf.add(Punkt(ts, lat, lon, km))

        ssid_state = self.hass.states.get(c[CONF_SSID]) if c.get(CONF_SSID) else None
        ssid = ssid_state.state if ssid_state else None
        anwesenheit = [
            (s.state if (s := self.hass.states.get(e)) else None) for e in (c.get(CONF_ANWESENHEIT) or [])
        ]
        heim_radius = heim.attributes.get("radius") if heim else None
        nah = nah_zuhause(km, genauigkeit, heim_radius) and gps_zustand in ("home", "not_home")

        # Heim-WLAN selbst lernen: WLAN-Name merken, wenn GPS sicher zuhause oder sicher weg ist
        gut = genauigkeit is not None and genauigkeit <= 50
        sicher_zuhause = gps_zustand == "home" or (nah and gut)
        sicher_weg = km is not None and km > 1.0 and gut
        if self.lerner.lernen(ssid, sicher_zuhause, sicher_weg):
            self._speichern()
        heim_wlan = heim_ssids(c.get(CONF_HEIM_SSIDS)) + self.lerner.heim_ssids()

        lokal, quellen = lokal_zuhause(ssid, heim_wlan, anwesenheit)
        # Ein frisch geortetes Begleitgerät (Uhr, iPhone) weit weg schlägt WLAN/Router des liegengelassenen Handys
        if lokal and quelle != c[CONF_GPS] and km is not None and km >= WEG_GILT_KM:
            lokal, quellen = False, []
        # Genaues GPS deutlich weg (> 1 km) schlägt das WLAN: z. B. VPN (WireGuard) zum Heimnetz
        # oder ein hängengebliebener WLAN-Name in der App
        elif lokal and km is not None and km > 1.0 and genauigkeit is not None and genauigkeit <= 100:
            lokal, quellen = False, []
        if gps_zustand == "home":
            quellen = ["GPS", *quellen]
        elif nah:
            quellen = ["GPS (in der Nähe)", *quellen]
        roh_zuhause = lokal or gps_zustand == "home" or nah
        gehalten, self._weg_seit = weg_bestaetigt(self.status == STATUS_ZUHAUSE, roh_zuhause, km,
                                                  self._weg_seit, ts)
        if gehalten and not roh_zuhause:
            quellen = ["wird bestätigt"]

        zonen_name = gps_zustand if gps_zustand not in (None, "home", "not_home") else None
        steht = self.verlauf.steht(ts)
        status = bestimme_status(gps_zustand, zonen_name, gehalten, steht)
        zuhause = status == STATUS_ZUHAUSE

        if status != self.status:
            text = ereignis_text(self.person, self.status, status)
            if text:
                self._ereignis(text, jetzt)
            self.status = status
            self.status_seit = jetzt
            self._speichern()
        elif self.status_seit is None:
            self.status_seit = jetzt

        richtung = RICHTUNG_ZUHAUSE if zuhause else self.verlauf.richtung(ts)
        minuten = fahrtzeit_min(km, self.verlauf.annaeherung_kmh(ts), zuhause)
        return {
            "status": status,
            "status_seit": self.status_seit,
            "zuhause": zuhause,
            "quellen": quellen,
            "ssid": ssid if gueltige_ssid(ssid) else None,
            "heim_wlan": heim_wlan,
            "entfernung_km": 0.0 if zuhause else (round(km, 1) if km is not None else None),
            "richtung": richtung,
            "fahrtzeit_min": minuten,
            "ankunft": (jetzt + timedelta(minutes=minuten)) if minuten and not zuhause else None,
            "latitude": lat,
            "longitude": lon,
            "gps_accuracy": genauigkeit,
            "gps_zustand": gps_zustand,
            "quelle": quelle,
            "geortet": gewaehlt.zeit if gewaehlt else None,
            "ereignisse": list(self.ereignisse),
        }

    def _ereignis(self, text: str, zeit: datetime) -> None:
        self.ereignisse.insert(0, {"zeit": dt_util.as_local(zeit).strftime("%d.%m. %H:%M"), "text": text})
        del self.ereignisse[VERLAUF_MAX:]
        if self.cfg.get(CONF_LOGBUCH, True) and self.hass.services.has_service("logbook", "log"):
            self.hass.async_create_task(self.hass.services.async_call(
                "logbook", "log", {"name": self.person, "message": text.removeprefix(self.person).strip(),
                                   "domain": DOMAIN},
            ))
