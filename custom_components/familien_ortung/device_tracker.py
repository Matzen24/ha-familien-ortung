"""Zusammengeführter Tracker: für Personen-Entitäten und Karten."""

from __future__ import annotations

from typing import Any

from homeassistant.components.device_tracker import SourceType, TrackerEntity
from homeassistant.const import STATE_HOME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OrtungConfigEntry, ist_apple
from .entity import OrtungEntity


async def async_setup_entry(hass: HomeAssistant, entry: OrtungConfigEntry, add: AddEntitiesCallback) -> None:
    if ist_apple(entry):
        from .apple_entity import AppleTracker  # noqa: PLC0415

        add(AppleTracker(entry.runtime_data, gid) for gid in entry.runtime_data.data)
        return
    add([OrtungTracker(entry.runtime_data)])


class OrtungTracker(OrtungEntity, TrackerEntity):
    _attr_icon = "mdi:cellphone-marker"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "ortung")

    @property
    def source_type(self) -> SourceType:
        return SourceType.GPS

    @property
    def latitude(self) -> float | None:
        return None if self.coordinator.data["zuhause"] else self.coordinator.data["latitude"]

    @property
    def longitude(self) -> float | None:
        return None if self.coordinator.data["zuhause"] else self.coordinator.data["longitude"]

    @property
    def location_accuracy(self) -> float:
        return float(self.coordinator.data["gps_accuracy"] or 0)

    @property
    def location_name(self) -> str | None:
        # Zuhause per WLAN/Bluetooth sticht GPS; sonst entscheidet HA anhand der Koordinaten über die Zone
        if self.coordinator.data["zuhause"]:
            return STATE_HOME
        if self.coordinator.data["latitude"] is None:
            return self.coordinator.data["gps_zustand"]
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data
        return {"status": d["status"], "erkannt_durch": d["quellen"]}
