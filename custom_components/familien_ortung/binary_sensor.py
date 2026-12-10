"""Binärsensor „Im Haus erkannt“ (WLAN, Bluetooth/Router oder GPS)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OrtungConfigEntry, ist_apple
from .entity import OrtungEntity


async def async_setup_entry(hass: HomeAssistant, entry: OrtungConfigEntry, add: AddEntitiesCallback) -> None:
    if not ist_apple(entry):
        add([ImHaus(entry.runtime_data)])


class ImHaus(OrtungEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PRESENCE

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "im_haus")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data["zuhause"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"erkannt_durch": self.coordinator.data["quellen"]}
