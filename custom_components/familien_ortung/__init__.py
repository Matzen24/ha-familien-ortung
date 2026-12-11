"""Familien-Ortung: deutsche Anwesenheit und Ortung aus Companion-App, WLAN, Bluetooth und Find My."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import CONF_TYP, TYP_APPLE, VERSION

PLATFORMS = [Platform.DEVICE_TRACKER, Platform.SENSOR, Platform.BINARY_SENSOR]

type OrtungConfigEntry = ConfigEntry


def ist_apple(entry: ConfigEntry) -> bool:
    return entry.data.get(CONF_TYP) == TYP_APPLE


async def async_setup_entry(hass: HomeAssistant, entry: OrtungConfigEntry) -> bool:
    from .panel import async_panel_einrichten  # noqa: PLC0415

    await async_panel_einrichten(hass, VERSION)
    if ist_apple(entry):
        from .apple import AppleCoordinator  # noqa: PLC0415

        coordinator = AppleCoordinator(hass, entry)
        await coordinator.async_config_entry_first_refresh()
    else:
        from .coordinator import OrtungCoordinator  # noqa: PLC0415

        coordinator = OrtungCoordinator(hass, entry)
        await coordinator.async_load()
        await coordinator.async_config_entry_first_refresh()
        coordinator.async_start_listening()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: OrtungConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: OrtungConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
