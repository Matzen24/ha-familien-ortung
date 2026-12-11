"""Echter HA-Test: Person einrichten, Zustände ändern, deutsche Sensoren prüfen; Apple-Konto mit Fake-API."""

from unittest.mock import MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

DOMAIN = "familien_ortung"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


async def _zone(hass):
    hass.config.latitude, hass.config.longitude = 51.0, 13.0
    assert await async_setup_component(hass, "zone", {"zone": [
        {"name": "Schülerhilfe", "latitude": 51.05, "longitude": 13.0, "radius": 100}]})
    await hass.async_block_till_done()


async def test_person(hass: HomeAssistant):
    await _zone(hass)
    hass.states.async_set("device_tracker.leonie_app", "home", {"latitude": 51.0, "longitude": 13.0, "gps_accuracy": 5})
    hass.states.async_set("sensor.leonie_ssid", "Matzen")
    entry = MockConfigEntry(domain=DOMAIN, title="Leonie", data={
        "typ": "person", "name": "Leonie", "gps_tracker": "device_tracker.leonie_app",
        "ssid_sensor": "sensor.leonie_ssid", "heim_ssids": "Matzen", "logbuch": False})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    ids = {e.entity_id for e in hass.states.async_all() if "ortung_leonie" in e.entity_id}
    assert "sensor.ortung_leonie_status" in ids, ids
    assert hass.states.get("sensor.ortung_leonie_status").state == "Zuhause"
    assert hass.states.get("binary_sensor.ortung_leonie_im_haus_erkannt").state == "on"
    assert hass.states.get("device_tracker.ortung_leonie_ortung").state == "home"

    # Haus verlassen, WLAN weg, Zone Schülerhilfe
    hass.states.async_set("sensor.leonie_ssid", "Not Connected")
    hass.states.async_set("device_tracker.leonie_app", "Schülerhilfe",
                          {"latitude": 51.05, "longitude": 13.0, "gps_accuracy": 5})
    await hass.async_block_till_done()
    assert hass.states.get("sensor.ortung_leonie_status").state == "Schülerhilfe"
    assert float(hass.states.get("sensor.ortung_leonie_entfernung_nach_hause").state) == pytest.approx(5.6, abs=0.1)
    assert hass.states.get("device_tracker.ortung_leonie_ortung").state == "Schülerhilfe"
    ereignis = hass.states.get("sensor.ortung_leonie_letztes_ereignis")
    assert ereignis.state == "Leonie hat das Haus verlassen und ist bei Schülerhilfe angekommen", ereignis
    assert len(ereignis.attributes["verlauf"]) == 1


async def test_apple(hass: HomeAssistant):
    await _zone(hass)
    geraet = MagicMock()
    geraet.data = {"id": "abc", "name": "Jessicas Watch", "deviceDisplayName": "Apple Watch",
                   "batteryLevel": 0.42, "batteryStatus": "NotCharging"}
    geraet.location = {"latitude": 51.05, "longitude": 13.0, "horizontalAccuracy": 20}
    api = MagicMock(requires_2fa=False)
    api.devices.__iter__.return_value = iter([geraet])
    entry = MockConfigEntry(domain=DOMAIN, title="Apple-Konto x", unique_id="apple_x",
                            data={"typ": "apple", "apple_id": "x@y.de", "passwort": "p"})
    entry.add_to_hass(hass)
    with patch("custom_components.familien_ortung.apple.anmelden", return_value=api):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    tracker = hass.states.get("device_tracker.jessicas_watch_find_my")
    assert tracker is not None, [s.entity_id for s in hass.states.async_all()]
    assert tracker.state == "Schülerhilfe"
    assert hass.states.get("sensor.jessicas_watch_akku").state == "42"


async def test_config_flow_apple_2fa(hass: HomeAssistant):
    api = MagicMock(requires_2fa=True)
    api.validate_2fa_code.return_value = True
    with patch("custom_components.familien_ortung.apple.anmelden", return_value=api), \
         patch("custom_components.familien_ortung.async_setup_entry", return_value=True):
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        assert r["type"] == "menu"
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"next_step_id": "apple"})
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"apple_id": "x@y.de", "passwort": "p"})
        assert r["step_id"] == "code"
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"code": "123 456"})
        assert r["type"] == "create_entry", r
    api.validate_2fa_code.assert_called_once_with("123456")


async def test_panel_daten(hass: HomeAssistant, hass_ws_client):
    await _zone(hass)
    hass.states.async_set("device_tracker.matze_app", "not_home",
                          {"latitude": 51.05, "longitude": 13.0, "gps_accuracy": 5, "battery_level": 64})
    entry = MockConfigEntry(domain=DOMAIN, title="Matze", data={
        "typ": "person", "name": "Matze", "gps_tracker": "device_tracker.matze_app", "logbuch": False})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert "familien-ortung" in hass.data["frontend_panels"]
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "familien_ortung/daten"})
    res = await client.receive_json()
    assert res["success"], res
    p = res["result"]["personen"][0]
    assert p["name"] == "Matze" and p["akku"] == 64 and p["zuhause"] is False
    assert p["km"] == pytest.approx(5.6, abs=0.1)
    assert p["tracker"] == "device_tracker.ortung_matze_ortung"
    assert res["result"]["geraete"] == []


async def test_auto_einrichtung(hass: HomeAssistant):
    from homeassistant.helpers import entity_registry as er
    await _zone(hass)
    reg = er.async_get(hass)
    from pytest_homeassistant_custom_component.common import MockConfigEntry as _M
    app = _M(domain="mobile_app"); app.add_to_hass(hass)
    from homeassistant.helpers import device_registry as dr
    dev = dr.async_get(hass).async_get_or_create(config_entry_id=app.entry_id, identifiers={("mobile_app", "x")})
    reg.async_get_or_create("device_tracker", "mobile_app", "t1", suggested_object_id="anna_app", device_id=dev.id)
    reg.async_get_or_create("sensor", "mobile_app", "s1", suggested_object_id="anna_ssid", device_id=dev.id)
    hass.states.async_set("device_tracker.anna_app", "home", {"source_type": "gps", "latitude": 51.0, "longitude": 13.0})
    hass.states.async_set("sensor.anna_ssid", "Heimnetz")
    hass.states.async_set("device_tracker.anna_fritz", "home", {"source_type": "router"})
    hass.states.async_set("device_tracker.ben_app", "not_home", {"source_type": "gps", "latitude": 51.1, "longitude": 13.0})
    hass.states.async_set("person.anna", "home", {"friendly_name": "Anna",
                          "device_trackers": ["device_tracker.anna_app", "device_tracker.anna_fritz"]})
    hass.states.async_set("person.ben", "not_home", {"friendly_name": "Ben", "device_trackers": ["device_tracker.ben_app"]})
    hass.states.async_set("person.oma", "unknown", {"friendly_name": "Oma", "device_trackers": []})

    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"next_step_id": "auto"})
    assert r["step_id"] == "auto" and "Anna" in r["description_placeholders"]["liste"]
    assert r["description_placeholders"]["ohne"] == "Oma"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    await hass.async_block_till_done()
    entries = {e.title: e for e in hass.config_entries.async_entries(DOMAIN)}
    assert set(entries) == {"Anna", "Ben"}
    a = entries["Anna"].data
    assert a["ssid_sensor"] == "sensor.anna_ssid" and a["anwesenheit"] == ["device_tracker.anna_fritz"]
    # zweiter Durchlauf findet nichts Neues
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"next_step_id": "auto"})
    assert r["type"] == "abort" and r["reason"] == "nichts_gefunden"


async def test_begleitgeraet_frischer(hass: HomeAssistant):
    """Handy-App steht alt auf „home“, die Uhr ist frisch in Leipzig -> unterwegs."""
    from datetime import timedelta
    from homeassistant.util import dt as dt_util
    await _zone(hass)
    hass.states.async_set("device_tracker.jess_app", "home", {"latitude": 51.0, "longitude": 13.0, "gps_accuracy": 10})
    hass.states.async_set("device_tracker.jess_uhr", "not_home", {
        "latitude": 51.3, "longitude": 12.4, "gps_accuracy": 10,
        "geortet": dt_util.utcnow().isoformat()})
    entry = MockConfigEntry(domain=DOMAIN, title="Jessica", data={
        "typ": "person", "name": "Jessica", "gps_tracker": "device_tracker.jess_app",
        "weitere_tracker": ["device_tracker.jess_uhr"], "logbuch": False})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.ortung_jessica_status").state in ("Unterwegs", "Steht")
    assert float(hass.states.get("sensor.ortung_jessica_entfernung_nach_hause").state) > 30


def test_passt_zu():
    from custom_components.familien_ortung.erkennung import passt_zu
    assert passt_zu("Nikel", "Niklas")
    assert passt_zu("Jessica", "Apple Watch von Jessica")
    assert passt_zu("Leonie", "Leonie‘s Iphone (2)")
    assert passt_zu("Rosie", "iPhone von ROSI (2)")
    assert not passt_zu("Oma", "DOROTHEAs iPhone")


async def test_vpn_wlan_schlaegt_gps_nicht(hass: HomeAssistant):
    """Heim-WLAN-Name per VPN gemeldet, GPS aber 6 km weg -> nicht zuhause."""
    await _zone(hass)
    hass.states.async_set("device_tracker.vpn_app", "not_home", {"latitude": 51.05, "longitude": 13.0, "gps_accuracy": 6})
    hass.states.async_set("sensor.vpn_ssid", "Heimnetz")
    entry = MockConfigEntry(domain=DOMAIN, title="Vpn", data={
        "typ": "person", "name": "Vpn", "gps_tracker": "device_tracker.vpn_app",
        "ssid_sensor": "sensor.vpn_ssid", "heim_ssids": "Heimnetz", "weitere_tracker": [], "logbuch": False})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.ortung_vpn_status").state != "Zuhause"
