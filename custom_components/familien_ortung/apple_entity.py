"""Entitäten der Find-My-Geräte: Tracker und Akku je Gerät."""

from __future__ import annotations

from typing import Any

from homeassistant.components.device_tracker import SourceType, TrackerEntity
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .apple import AppleCoordinator
from .const import DOMAIN


class AppleGeraetEntity(CoordinatorEntity[AppleCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: AppleCoordinator, geraet_id: str, key: str) -> None:
        super().__init__(coordinator)
        self.geraet_id = geraet_id
        g = coordinator.data[geraet_id]
        self._attr_unique_id = f"apple_{geraet_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"apple_{geraet_id}")},
            name=g["name"], manufacturer="Apple", model=g["modell"],
        )

    @property
    def g(self) -> dict[str, Any]:
        return self.coordinator.data.get(self.geraet_id, {})

    @property
    def available(self) -> bool:
        return super().available and self.geraet_id in self.coordinator.data


class AppleTracker(AppleGeraetEntity, TrackerEntity):
    _attr_icon = "mdi:apple"

    def __init__(self, coordinator: AppleCoordinator, geraet_id: str) -> None:
        super().__init__(coordinator, geraet_id, "find_my")

    @property
    def source_type(self) -> SourceType:
        return SourceType.GPS

    @property
    def latitude(self) -> float | None:
        return self.g.get("latitude")

    @property
    def longitude(self) -> float | None:
        return self.g.get("longitude")

    @property
    def location_accuracy(self) -> float:
        return float(self.g.get("genauigkeit") or 0)

    @property
    def battery_level(self) -> int | None:
        return self.g.get("akku")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        zeit = self.g.get("zeitpunkt")
        if not isinstance(zeit, (int, float)):
            return {}
        from homeassistant.util import dt as dt_util  # noqa: PLC0415

        return {"geortet": dt_util.utc_from_timestamp(zeit / 1000).isoformat()}


class AppleAkku(AppleGeraetEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(self, coordinator: AppleCoordinator, geraet_id: str) -> None:
        super().__init__(coordinator, geraet_id, "akku")

    @property
    def native_value(self) -> int | None:
        return self.g.get("akku")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        status = {"Charging": "Lädt", "NotCharging": "Entlädt", "Charged": "Voll"}
        return {"ladezustand": status.get(self.g.get("akku_status"), self.g.get("akku_status"))}
