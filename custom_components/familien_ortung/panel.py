"""Seitenleisten-Panel „Familien-Ortung“ und die Daten dafür (WebSocket)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components import panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import ATTR_LATITUDE, ATTR_LONGITUDE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .const import CONF_GPS, CONF_TYP, DOMAIN, TYP_APPLE
from .logic import entfernung_km

PANEL_URL = "familien-ortung"
STATIC_URL = "/familien_ortung_static"
FARBEN = ["#5ab4ff", "#ff7eb6", "#7ee08a", "#c79bff", "#ffb547", "#4fe0d2", "#ff8f6b", "#b8e05a"]
_FLAG = f"{DOMAIN}_panel"


async def async_panel_einrichten(hass: HomeAssistant, version: str) -> None:
    """Einmal pro Start: Dateien bereitstellen, Panel und WebSocket-Befehl anmelden."""
    if hass.data.get(_FLAG):
        return
    hass.data[_FLAG] = True
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "www"), cache_headers=False)]
    )
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name="familien-ortung-panel",
        sidebar_title="Familien-Ortung",
        sidebar_icon="mdi:map-marker-radius",
        module_url=f"{STATIC_URL}/familien-ortung-panel.js?v={version}",
        require_admin=False,
        config={},
    )
    websocket_api.async_register_command(hass, ws_daten)


def _eid(reg: er.EntityRegistry, domain: str, unique_id: str) -> str | None:
    return reg.async_get_entity_id(domain, DOMAIN, unique_id)


def _iso(v: Any) -> str | None:
    return v.isoformat() if hasattr(v, "isoformat") else v


def _akku(hass: HomeAssistant, quelle: str | None) -> tuple[int | None, bool]:
    """Akku einer Person: aus dem Quell-Tracker oder dem Akku-Sensor desselben Geräts."""
    if not quelle or not (s := hass.states.get(quelle)):
        return None, False
    lvl = s.attributes.get("battery_level")
    laedt = False
    reg = er.async_get(hass)
    ent = reg.async_get(quelle)
    if ent and ent.device_id:
        for e in er.async_entries_for_device(reg, ent.device_id):
            if e.domain != "sensor" or e.disabled_by:
                continue
            st = hass.states.get(e.entity_id)
            if not st:
                continue
            dc = st.attributes.get("device_class")
            if dc == "battery" and lvl is None:
                try:
                    lvl = float(st.state)
                except ValueError:
                    pass
            txt = f"{st.state} {st.attributes.get('ladezustand', '')}".lower()
            if ("battery_state" in e.entity_id or "ladezustand" in st.attributes) and (
                "lädt" in txt or ("charging" in txt and "not" not in txt) or "full" in txt or "voll" in txt
            ):
                laedt = True
    try:
        return (round(float(lvl)) if lvl is not None else None), laedt
    except (TypeError, ValueError):
        return None, laedt


def _bild(hass: HomeAssistant, name: str, quelle: str | None) -> str | None:
    for s in hass.states.async_all("person"):
        if quelle in (s.attributes.get("device_trackers") or []) or s.name == name:
            return s.attributes.get("entity_picture")
    return None


def _bilder(g: dict[str, Any]) -> list[str]:
    """Produktbilder wie in „Wo ist?“ (Apple-CDN), vom genauesten zum allgemeinsten."""
    klasse, modell, farbe = g.get("klasse"), g.get("roh_modell"), g.get("farbe")
    if not klasse or not modell:
        return []
    basis = "https://statici.icloud.com/fmipmobile/deviceImages-9.0"
    namen = [f"{modell}-{farbe}"] if farbe else []
    namen.append(modell)
    return [f"{basis}/{klasse}/{n}/online-infobox__3x.png" for n in namen]


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/daten"})
@callback
def ws_daten(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    reg = er.async_get(hass)
    heim = hass.states.get("zone.home")
    hlat = heim.attributes.get(ATTR_LATITUDE) if heim else None
    hlon = heim.attributes.get(ATTR_LONGITUDE) if heim else None
    personen: list[dict[str, Any]] = []
    geraete: list[dict[str, Any]] = []
    quellen: set[str] = set()

    eintraege = [e for e in hass.config_entries.async_entries(DOMAIN) if getattr(e, "runtime_data", None)]
    eintraege.sort(key=lambda e: e.created_at)
    for e in eintraege:
        if e.data.get(CONF_TYP) == TYP_APPLE:
            continue
        k = e.runtime_data
        d = k.data or {}
        quelle = k.cfg.get(CONF_GPS)
        quellen.update(k.tracker())
        aktiv = d.get("quelle") or quelle
        qs = hass.states.get(aktiv) if aktiv else None
        akku, laedt = _akku(hass, quelle)
        if akku is None:
            akku, laedt = _akku(hass, aktiv)
        geortet = d.get("geortet")
        personen.append({
            "name": k.person,
            "farbe": FARBEN[len(personen) % len(FARBEN)],
            "bild": _bild(hass, k.person, quelle),
            "tracker": _eid(reg, "device_tracker", f"{e.entry_id}_ortung"),
            "status": d.get("status"),
            "seit": _iso(d.get("status_seit")),
            "zuhause": d.get("zuhause"),
            "quellen": d.get("quellen") or [],
            "km": d.get("entfernung_km"),
            "richtung": d.get("richtung"),
            "fahrtzeit": d.get("fahrtzeit_min"),
            "ankunft": _iso(d.get("ankunft")),
            "lat": d.get("latitude"), "lon": d.get("longitude"),
            "geortet": dt_util.utc_from_timestamp(geortet).isoformat() if geortet
                       else (_iso(qs.last_updated) if qs else None),
            "quelle": qs.name if qs else None,
            "quelle_zustand": qs.state if qs else None,
            "akku": akku, "laedt": laedt,
            "ereignisse": d.get("ereignisse") or [],
        })

    for e in eintraege:
        if e.data.get(CONF_TYP) != TYP_APPLE:
            continue
        for gid, g in (e.runtime_data.data or {}).items():
            tid = _eid(reg, "device_tracker", f"apple_{gid}_find_my")
            if tid in quellen:
                continue
            klasse = (g.get("klasse") or g.get("modell") or "").lower()
            # iPhones gehören auf die Personenkarten; Geräte ganz ohne Standort sind Altlasten
            if "iphone" in klasse or g.get("latitude") is None:
                continue
            st = hass.states.get(tid) if tid else None
            km = None
            if hlat is not None and g.get("latitude") is not None:
                km = round(entfernung_km(g["latitude"], g["longitude"], hlat, hlon), 1)
            zeit = g.get("zeitpunkt")
            geraete.append({
                "name": g.get("name"), "modell": g.get("modell") or "",
                "bilder": _bilder(g),
                "tracker": tid, "zustand": st.state if st else None, "km": km,
                "akku": g.get("akku"), "laedt": g.get("akku_status") in ("Charging", "Charged"),
                "geortet": dt_util.utc_from_timestamp(zeit / 1000).isoformat() if isinstance(zeit, (int, float)) else None,
            })

    zonen = {s.entity_id.split(".", 1)[1]: s.name for s in hass.states.async_all("zone")}
    connection.send_result(msg["id"], {
        "heim": {"lat": hlat, "lon": hlon}, "personen": personen, "geraete": geraete, "zonen": zonen,
    })
