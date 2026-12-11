"""Findet für jede Person in Home Assistant automatisch Standort, WLAN-Sensor und Router/Bluetooth."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
import re

from homeassistant.helpers import device_registry as dr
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


_FUELLWOERTER = {"von", "apple", "iphone", "watch", "ipad", "find", "my", "s", "de", "the"}


def _woerter(text: str) -> list[str]:
    text = text.replace("‘", "'").replace("’", "'").lower()
    text = re.sub(r"'s\b", "", text)
    return [w for w in re.findall(r"[a-zäöüß]+", text) if w not in _FUELLWOERTER]


def passt_zu(person: str, geraet: str) -> bool:
    """„Nikel“ passt zu „Niklas“, „Jessica“ zu „Apple Watch von Jessica“ (gleiche ersten 3 Buchstaben)."""
    p = _woerter(person)
    if not p:
        return False
    kern = p[0][:3]
    return len(kern) >= 3 and any(w.startswith(kern) for w in _woerter(geraet))


def begleitgeraete(hass: HomeAssistant, person: str) -> list[str]:
    """Find-My-iPhones und -Uhren, deren Name zur Person passt (iPads bleiben meist zuhause liegen)."""
    from .const import DOMAIN  # noqa: PLC0415

    reg = er.async_get(hass)
    dreg = dr.async_get(hass)
    treffer: list[str] = []
    for e in reg.entities.values():
        if e.platform != DOMAIN or e.domain != "device_tracker" or not (e.unique_id or "").startswith("apple_"):
            continue
        dev = dreg.async_get(e.device_id) if e.device_id else None
        modell = (dev.model or "").lower() if dev else ""
        name = (dev.name_by_user or dev.name) if dev else (e.original_name or "")
        if ("iphone" in modell or "watch" in modell) and passt_zu(person, name or ""):
            treffer.append(e.entity_id)
    return sorted(treffer)
