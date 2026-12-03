"""UniFi WAN Control integration."""
from __future__ import annotations

from datetime import timedelta
import asyncio
import logging

from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import UniFiAPI, UniFiError
from .logic import FIELDS, plan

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
                desired = plan(networks, selected)
                old = {n["_id"]: {f: n[f] for f in FIELDS} for n in networks}
                if old == desired:
                    return
                # Promote before demoting, to avoid intentionally leaving no primary.
                attempted = []
                try:
                    for key in [selected] + [k for k in desired if k != selected]:
                        if desired[key] != old[key]:
                            attempted.append(key)
                            await self.api.update(key, desired[key])
                    actual = {n["_id"]: {f: n.get(f) for f in FIELDS}
                              for n in await self.api.networks()}
                    if actual != desired:
                        raise UniFiError("Controller did not persist requested WAN order")
                except Exception:
                    # Best-effort restore of changed fields only.
                    rollback_failed = False
                    for key in reversed(attempted):
                        try:
                            await self.api.update(key, old[key])
                        except Exception:
                            rollback_failed = True
                    try:
                        actual = {n["_id"]: {f: n.get(f) for f in FIELDS}
                                  for n in await self.api.networks()}
                        rollback_failed |= actual != old
                    except Exception:
                        rollback_failed = True
                    if rollback_failed:
                        raise HomeAssistantError("WAN switch failed; rollback not verified. Check UniFi manually.")
                    raise HomeAssistantError("WAN switch failed; previous settings restored.")
            except HomeAssistantError:
                raise
            except Exception as exc:
                raise HomeAssistantError("WAN switch rejected: " + type(exc).__name__) from exc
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

