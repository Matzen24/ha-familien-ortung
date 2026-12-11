"""Sensoren: Status, Entfernung, Richtung, Fahrtzeit, Ankunft, letztes Ereignis."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfLength, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import OrtungConfigEntry, ist_apple
from .entity import OrtungEntity


@dataclass(frozen=True, kw_only=True)
class OrtungSensorBeschreibung(SensorEntityDescription):
    wert: Callable[[dict[str, Any]], Any]
    attribute: Callable[[dict[str, Any]], dict[str, Any]] | None = None


SENSOREN = (
    OrtungSensorBeschreibung(
        key="status", icon="mdi:account-marker",
        wert=lambda d: d["status"],
        attribute=lambda d: {"seit": d["status_seit"], "erkannt_durch": ", ".join(d["quellen"]) or "GPS",
                             "wlan": d["ssid"], "heim_wlan": d.get("heim_wlan", [])},
    ),
    OrtungSensorBeschreibung(
        key="status_seit", device_class=SensorDeviceClass.TIMESTAMP,
        wert=lambda d: d["status_seit"],
    ),
    OrtungSensorBeschreibung(
        key="entfernung", icon="mdi:map-marker-distance",
        device_class=SensorDeviceClass.DISTANCE, state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfLength.KILOMETERS, suggested_display_precision=1,
        wert=lambda d: d["entfernung_km"],
    ),
    OrtungSensorBeschreibung(
        key="richtung", icon="mdi:compass-outline",
        wert=lambda d: d["richtung"],
    ),
    OrtungSensorBeschreibung(
        key="fahrtzeit", icon="mdi:car-clock",
        device_class=SensorDeviceClass.DURATION, native_unit_of_measurement=UnitOfTime.MINUTES,
        wert=lambda d: d["fahrtzeit_min"],
    ),
    OrtungSensorBeschreibung(
        key="ankunft", device_class=SensorDeviceClass.TIMESTAMP,
        wert=lambda d: d["ankunft"],
    ),
    OrtungSensorBeschreibung(
        key="letztes_ereignis", icon="mdi:history",
        wert=lambda d: d["ereignisse"][0]["text"][:255] if d["ereignisse"] else None,
        attribute=lambda d: {"verlauf": d["ereignisse"]},
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: OrtungConfigEntry, add: AddEntitiesCallback) -> None:
    if ist_apple(entry):
        from .apple_entity import AppleAkku  # noqa: PLC0415

        add(AppleAkku(entry.runtime_data, gid) for gid in entry.runtime_data.data)
        return
    add(OrtungSensor(entry.runtime_data, b) for b in SENSOREN)


class OrtungSensor(OrtungEntity, SensorEntity):
    entity_description: OrtungSensorBeschreibung

    def __init__(self, coordinator, beschreibung: OrtungSensorBeschreibung) -> None:
        super().__init__(coordinator, beschreibung.key)
        self.entity_description = beschreibung

    @property
    def native_value(self) -> Any:
        return self.entity_description.wert(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        f = self.entity_description.attribute
        return f(self.coordinator.data) if f else None
