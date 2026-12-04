"""UniFi WAN Control integration."""
from __future__ import annotations

from datetime import timedelta
import asyncio
import logging

from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import UniFiAPI, UniFiError
from .logic import configuration_signature, plan_configuration

DOMAIN = "unifi_wan_control"
PLATFORMS = ["select", "sensor", "binary_sensor"]
_LOGGER = logging.getLogger(__name__)


class WANCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, api):
        super().__init__(hass, _LOGGER, config_entry=entry,
                         name=DOMAIN, update_interval=timedelta(seconds=30))
        self.api = api
        self.switch_lock = asyncio.Lock()

    async def _async_update_data(self):
        try:
            networks = await self.api.networks()
            devices = await self.api.devices()
            gateway = next((d for d in devices if d.get("type") == "udm"), {})
            return {"networks": networks, "gateway": gateway}
        except Exception as exc:
            raise UpdateFailed(type(exc).__name__) from exc

    async def set_primary(self, selected):
        async with self.switch_lock:
            try:
                networks = await self.api.networks()
                target = next((n for n in networks if n["_id"] == selected), None)
                if target is None:
                    raise ValueError("Unknown WAN")
                group = target["wan_networkgroup"]
                devices = await self.api.devices()
                gateway = next((d for d in devices if d.get("type") == "udm"), {})
                if gateway.get("last_wan_interfaces", {}).get(group, {}).get("alive") is not True:
                    raise ValueError("Target WAN is not confirmed online")
                old = await self.api.wan_configuration()
                old_sig = configuration_signature(old)
                desired = plan_configuration(old, group)
                desired_sig = configuration_signature(desired)
                if old_sig == desired_sig:
                    return
                try:
                    await self.api.update_wan_configuration(desired)
                    for delay in (1, 2, 4):
                        await asyncio.sleep(delay)
                        if configuration_signature(await self.api.wan_configuration()) == desired_sig:
                            return
                    raise UniFiError("Controller did not persist requested WAN order")
                except Exception as exc:
                    detail = str(exc) if isinstance(exc, UniFiError) else type(exc).__name__
                    _LOGGER.warning("WAN switch failed: %s", detail)
                    try:
                        actual = configuration_signature(await self.api.wan_configuration())
                        if actual != old_sig:
                            # Do not overwrite an unexpected concurrent configuration.
                            if actual != desired_sig:
                                raise UniFiError("Unexpected WAN configuration; manual inspection required")
                            await self.api.update_wan_configuration(old)
                            await asyncio.sleep(2)
                        if configuration_signature(await self.api.wan_configuration()) != old_sig:
                            raise UniFiError("Rollback not verified")
                    except Exception:
                        raise HomeAssistantError(f"WAN switch failed ({detail}); rollback not verified. Check UniFi manually.") from exc
                    raise HomeAssistantError(f"WAN switch failed ({detail}); previous settings verified.") from exc
            except HomeAssistantError:
                raise
            except Exception as exc:
                detail = str(exc) if isinstance(exc, (UniFiError, ValueError)) else type(exc).__name__
                _LOGGER.warning("WAN switch rejected: %s", detail)
                raise HomeAssistantError(f"WAN switch rejected: {detail}") from exc
            finally:
                await self.async_request_refresh()


async def async_setup_entry(hass, entry):
    api = UniFiAPI(**entry.data)
    coordinator = WANCoordinator(hass, entry, api)
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception:
        await api.close()
        raise
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.api.close()
        return True
    return False

