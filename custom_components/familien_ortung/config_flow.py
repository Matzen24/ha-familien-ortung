"""Einrichtung über die Oberfläche: Person (Companion-App) oder Apple-Konto (Find My)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_ANWESENHEIT,
    CONF_APPLE_ID,
    CONF_CODE,
    CONF_GPS,
    CONF_HEIM_SSIDS,
    CONF_LOGBUCH,
    CONF_NAME,
    CONF_PASSWORT,
    CONF_SSID,
    CONF_TYP,
    CONF_ZUSATZ,
    DOMAIN,
    TYP_APPLE,
    TYP_PERSON,
)


def _vorschlag(key: str, werte: dict[str, Any]) -> dict[str, Any]:
    wert = werte.get(key)
    return {"suggested_value": wert} if wert not in (None, "", []) else {}


def _schema(werte: dict[str, Any], mit_name: bool) -> vol.Schema:
    felder: dict[Any, Any] = {}
    if mit_name:
        felder[vol.Required(CONF_NAME, default=werte.get(CONF_NAME, ""))] = selector.TextSelector()
    # Jeder Tracker geht: Companion-App, Find-My-Gerät dieser Integration usw.
    felder[vol.Required(CONF_GPS, default=werte.get(CONF_GPS, vol.UNDEFINED))] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="device_tracker")
    )
    felder[vol.Optional(CONF_ZUSATZ, description=_vorschlag(CONF_ZUSATZ, werte))] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="device_tracker", multiple=True)
    )
    felder[vol.Optional(CONF_SSID, description=_vorschlag(CONF_SSID, werte))] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="sensor", integration="mobile_app")
    )
    felder[vol.Optional(CONF_HEIM_SSIDS, description=_vorschlag(CONF_HEIM_SSIDS, werte))] = selector.TextSelector()
    felder[vol.Optional(CONF_ANWESENHEIT, description=_vorschlag(CONF_ANWESENHEIT, werte))] = \
        selector.EntitySelector(selector.EntitySelectorConfig(
            domain=["device_tracker", "binary_sensor"], multiple=True))
    felder[vol.Optional(CONF_LOGBUCH, default=werte.get(CONF_LOGBUCH, True))] = selector.BooleanSelector()
    return vol.Schema(felder)


def _bereinigen(eingabe: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in eingabe.items() if v not in (None, "", [])} | {
        CONF_LOGBUCH: eingabe.get(CONF_LOGBUCH, True)}


APPLE_SCHEMA = vol.Schema({
    vol.Required(CONF_APPLE_ID): selector.TextSelector(selector.TextSelectorConfig(type="email")),
    vol.Required(CONF_PASSWORT): selector.TextSelector(selector.TextSelectorConfig(type="password")),
})
CODE_SCHEMA = vol.Schema({vol.Required(CONF_CODE): selector.TextSelector()})


class OrtungConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._api = None
        self._apple: dict[str, Any] = {}
        self._reauth: ConfigEntry | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="user", menu_options=["auto", "person", "apple"])

    async def async_step_auto(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Alle Personen mit Companion-App auf einmal einrichten."""
        from .erkennung import alle_vorschlaege  # noqa: PLC0415

        schon_da = {e.unique_id for e in self._async_current_entries(include_ignore=False) if e.unique_id}
        neu, ohne = alle_vorschlaege(self.hass, schon_da)
        if not neu:
            return self.async_abort(reason="nichts_gefunden",
                                    description_placeholders={"ohne": ", ".join(ohne) or "–"})
        if user_input is None:
            return self.async_show_form(
                step_id="auto", data_schema=vol.Schema({}),
                description_placeholders={
                    "liste": "\n".join(f"- {v[CONF_NAME]}" for v in neu),
                    "ohne": ", ".join(ohne) or "–",
                })
        erste, *rest = neu
        for daten in rest:
            self.hass.async_create_task(self.hass.config_entries.flow.async_init(
                DOMAIN, context={"source": "import"}, data=daten))
        await self.async_set_unique_id(erste[CONF_GPS])
        return self.async_create_entry(title=erste[CONF_NAME], data=erste)

    async def async_step_import(self, daten: dict[str, Any]) -> ConfigFlowResult:
        await self.async_set_unique_id(daten[CONF_GPS])
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=daten[CONF_NAME], data=daten)

    async def async_step_person(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        fehler: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            if not name:
                fehler[CONF_NAME] = "name_leer"
            else:
                await self.async_set_unique_id(user_input[CONF_GPS])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=name, data=_bereinigen({**user_input, CONF_NAME: name, CONF_TYP: TYP_PERSON}))
        return self.async_show_form(step_id="person", data_schema=_schema(user_input or {}, True), errors=fehler)

    async def async_step_apple(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        fehler: dict[str, str] = {}
        if user_input is not None:
            from .apple import anmelden  # noqa: PLC0415

            self._apple = {CONF_APPLE_ID: user_input[CONF_APPLE_ID].strip(),
                           CONF_PASSWORT: user_input[CONF_PASSWORT]}
            try:
                self._api = await self.hass.async_add_executor_job(
                    anmelden, self.hass, self._apple[CONF_APPLE_ID], self._apple[CONF_PASSWORT])
            except Exception as err:  # noqa: BLE001
                fehler["base"] = "gesperrt" if "lock" in str(err).lower() else "anmeldung"
            else:
                if self._api.requires_2fa:
                    return await self.async_step_code()
                return await self._apple_fertig()
        return self.async_show_form(step_id="apple", data_schema=APPLE_SCHEMA, errors=fehler)

    async def async_step_code(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        fehler: dict[str, str] = {}
        if user_input is not None:
            code = user_input[CONF_CODE].replace(" ", "")
            ok = await self.hass.async_add_executor_job(self._api.validate_2fa_code, code)
            if ok:
                await self.hass.async_add_executor_job(self._api.trust_session)
                return await self._apple_fertig()
            fehler["base"] = "code_falsch"
        return self.async_show_form(step_id="code", data_schema=CODE_SCHEMA, errors=fehler)

    async def _apple_fertig(self) -> ConfigFlowResult:
        daten = {**self._apple, CONF_TYP: TYP_APPLE}
        if self._reauth is not None:
            return self.async_update_reload_and_abort(self._reauth, data=daten)
        await self.async_set_unique_id(f"apple_{self._apple[CONF_APPLE_ID].lower()}")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=f"Apple-Konto {self._apple[CONF_APPLE_ID]}", data=daten)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        self._reauth = self._get_reauth_entry()
        return await self.async_step_apple()

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return OrtungOptionsFlow()

    @classmethod
    @callback
    def async_supports_options_flow(cls, config_entry: ConfigEntry) -> bool:
        return config_entry.data.get(CONF_TYP) != TYP_APPLE


class OrtungOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=_bereinigen(user_input))
        werte = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(werte, False))
