"""Findet für jede Person in Home Assistant automatisch Standort, WLAN-Sensor und Router/Bluetooth."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import CONF_ANWESENHEIT, CONF_GPS, CONF_LOGBUCH, CONF_NAME, CONF_SSID, CONF_TYP, TYP_PERSON

LOKALE_QUELLEN = ("router", "bluetooth", "bluetooth_le")


def _quelle(hass: HomeAssistant, eid: str) -> str | None:
    s = hass.states.get(eid)
    return s.attributes.get("source_type") if s else None


def _wlan_sensor(reg: er.EntityRegistry, device_id: str | None) -> str | None:
    if not device_id:
        return None
    for e in er.async_entries_for_device(reg, device_id):
        if e.domain == "sensor" and not e.disabled_by and (
            e.entity_id.endswith("_ssid") or "_ssid_" in e.entity_id or (e.original_name or "").upper() == "SSID"
            or e.translation_key == "ssid"
        ):
            return e.entity_id
    return None


def vorschlag_fuer_person(hass: HomeAssistant, person_eid: str) -> dict[str, Any] | None:
    """Einrichtungsdaten für eine HA-Person oder None, wenn sie keinen GPS-Tracker hat."""
    person = hass.states.get(person_eid)
    if not person:
        return None
    reg = er.async_get(hass)
    tracker = list(person.attributes.get("device_trackers") or [])
    gps = [t for t in tracker if _quelle(hass, t) == "gps"]
    if not gps:
        return None

    def rang(t: str) -> tuple[int, int]:
        e = reg.async_get(t)
        app = 0 if e and e.platform == "mobile_app" else 1
        icloud = 1 if e and e.platform in ("icloud3", "icloud") else 0
        return (app, icloud)

    gps.sort(key=rang)
    haupt = gps[0]
    e = reg.async_get(haupt)
    daten: dict[str, Any] = {
        CONF_TYP: TYP_PERSON,
        CONF_NAME: person.name,
        CONF_GPS: haupt,
        CONF_LOGBUCH: True,
    }
    if ssid := _wlan_sensor(reg, e.device_id if e else None):
        daten[CONF_SSID] = ssid
    lokal = [t for t in tracker if _quelle(hass, t) in LOKALE_QUELLEN]
    if lokal:
        daten[CONF_ANWESENHEIT] = lokal
    return daten


def alle_vorschlaege(hass: HomeAssistant, schon_da: set[str]) -> tuple[list[dict[str, Any]], list[str]]:
    """(einrichtbar, übersprungen) über alle Personen."""
    neu: list[dict[str, Any]] = []
    ohne: list[str] = []
    for s in sorted(hass.states.async_all("person"), key=lambda s: s.name):
        v = vorschlag_fuer_person(hass, s.entity_id)
        if v is None:
            ohne.append(s.name)
        elif v[CONF_GPS] not in schon_da:
            neu.append(v)
    return neu, ohne
