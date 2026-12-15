"""Einrichtung über die Oberfläche."""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.helpers import selector

from .acp import AcpAuthError, AcpClient, AcpError
from .const import DOMAIN

SCHEMA = vol.Schema({
    vol.Required(CONF_HOST): str,
    vol.Required(CONF_PASSWORD): selector.TextSelector(
        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
    ),
})


class TimeCapsuleConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_HOST])
            self._abort_if_unique_id_configured()
            try:
                props = await AcpClient(user_input[CONF_HOST], user_input[CONF_PASSWORD]).get_properties(["syNm"])
            except AcpAuthError:
                errors["base"] = "invalid_auth"
            except AcpError:
                errors["base"] = "cannot_connect"
            else:
                name = props.get("syNm")
                return self.async_create_entry(
                    title=(name.as_str() if name else None) or "Time Capsule", data=user_input
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(SCHEMA, user_input),
            errors=errors,
        )
