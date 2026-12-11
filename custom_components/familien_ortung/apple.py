"""Find-My-Ortung über ein Apple-Konto (für Geräte ohne Companion-App: Watch, iPad)."""

from __future__ import annotations

import logging
from datetime import timedelta
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_APPLE_ID, CONF_PASSWORT, DOMAIN

_LOGGER = logging.getLogger(__name__)

APPLE_UPDATE_MINUTEN = 5


def cookie_ordner(hass: HomeAssistant) -> str:
    pfad = Path(hass.config.path(".storage", f"{DOMAIN}_apple"))
    pfad.mkdir(parents=True, exist_ok=True)
    return str(pfad)


def _sprache_setzen(hass: HomeAssistant) -> None:
    """pyicloud meldet sich als „en-US“ an – dann fragt Apple auf dem iPhone auf Englisch.

    Wir geben die Sprache und Zeitzone von Home Assistant mit (z. B. de-DE).
    """
    import json  # noqa: PLC0415

    from pyicloud import base  # noqa: PLC0415

    sprache = (hass.config.language or "de").replace("_", "-")
    if "-" not in sprache:
        sprache = f"{sprache}-{(hass.config.country or sprache).upper()}"
    if hasattr(base, "_HEADERS"):
        base._HEADERS["Accept-Language"] = f"{sprache},{sprache.split('-')[0]};q=0.9"  # noqa: SLF001
    kopf = getattr(base, "_AUTH_HEADERS_JSON", None)
    if isinstance(kopf, dict) and "X-Apple-FD-Client-Info" in kopf:
        try:
            info = json.loads(kopf["X-Apple-FD-Client-Info"])
        except ValueError:
            return
        info["L"] = sprache
        kopf["X-Apple-FD-Client-Info"] = json.dumps(info, separators=(",", ":"))
        kopf["Accept-Language"] = f"{sprache},{sprache.split('-')[0]};q=0.9"


def anmelden(hass: HomeAssistant, apple_id: str, passwort: str):
    """Blockierend: meldet an (nutzt gespeicherte Sitzung, wenn vorhanden)."""
    from pyicloud import PyiCloudService  # noqa: PLC0415 - erst bei Bedarf laden

    try:
        _sprache_setzen(hass)
    except Exception:  # noqa: BLE001 - Sprache ist Komfort, Anmeldung geht vor
        _LOGGER.debug("Sprache für Apple-Anmeldung nicht gesetzt", exc_info=True)

    return PyiCloudService(apple_id, passwort, cookie_directory=cookie_ordner(hass), refresh_interval=None)


def geraete_lesen(api) -> dict[str, dict[str, Any]]:
    """Blockierend: frische Standorte aller Geräte holen."""
    api.devices.refresh(locate=True)
    ergebnis: dict[str, dict[str, Any]] = {}
    for geraet in api.devices:
        daten = geraet.data
        ort = geraet.location or {}
        akku = daten.get("batteryLevel")
        ergebnis[daten["id"]] = {
            "name": daten.get("name") or geraet.name,
            "modell": daten.get("deviceDisplayName") or daten.get("deviceModel"),
            "latitude": ort.get("latitude"),
            "longitude": ort.get("longitude"),
            "genauigkeit": ort.get("horizontalAccuracy"),
            "zeitpunkt": ort.get("timeStamp"),
            "akku": round(akku * 100) if isinstance(akku, (int, float)) else None,
            "akku_status": daten.get("batteryStatus"),
            "klasse": daten.get("deviceClass"),
            "roh_modell": daten.get("rawDeviceModel"),
            "farbe": daten.get("deviceColor"),
        }
    return ergebnis


class AppleCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, name=f"{DOMAIN}_apple_{entry.entry_id}",
            update_interval=timedelta(minutes=APPLE_UPDATE_MINUTEN), config_entry=entry,
        )
        self.entry = entry
        self.api = None

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            if self.api is None:
                self.api = await self.hass.async_add_executor_job(
                    anmelden, self.hass, self.entry.data[CONF_APPLE_ID], self.entry.data[CONF_PASSWORT])
            if self.api.requires_2fa:
                raise ConfigEntryAuthFailed("Apple verlangt einen neuen Bestätigungscode")
            return await self.hass.async_add_executor_job(geraete_lesen, self.api)
        except ConfigEntryAuthFailed:
            raise
        except Exception as err:  # noqa: BLE001 - pyicloud wirft viele eigene Fehler
            name = type(err).__name__
            if "Login" in name or "Auth" in name:
                self.api = None
                raise ConfigEntryAuthFailed(f"Apple-Anmeldung fehlgeschlagen: {err}") from err
            self.api = None
            raise UpdateFailed(f"Find My nicht erreichbar: {err}") from err
