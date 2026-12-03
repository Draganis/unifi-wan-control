"""Configuration flow."""
import re
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from . import DOMAIN
from .api import UniFiAPI, AuthenticationError


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            data = dict(user_input)
            data["host"] = data["host"].strip()
            if not re.fullmatch(r"[a-zA-Z0-9.-]+", data["host"]) or not re.fullmatch(r"[a-zA-Z0-9_-]+", data["site"]):
                errors["base"] = "invalid_host"
            else:
                api = UniFiAPI(**data)
                try:
                    networks = await api.networks()
                    if not networks:
                        errors["base"] = "no_wan"
                    else:
                        await self.async_set_unique_id(f'{data["host"]}:{data["port"]}/{data["site"]}'.lower())
                        self._abort_if_unique_id_configured()
                        return self.async_create_entry(title=data["host"], data=data)
                except AuthenticationError:
                    errors["base"] = "invalid_auth"
                except Exception:
                    errors["base"] = "cannot_connect"
                finally:
                    await api.close()
        schema = vol.Schema({
            vol.Required("host"): str,
            vol.Required("port", default=443): vol.All(vol.Coerce(int), vol.Range(min=1, max=65535)),
            vol.Required("username"): str,
            vol.Required("password"): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Required("site", default="default"): str,
            vol.Required("verify_ssl", default=True): bool,
        })
        return self.async_show_form(step_id="user", data_schema=self.add_suggested_values_to_schema(schema, {k:v for k,v in (user_input or {}).items() if k != "password"}), errors=errors)

