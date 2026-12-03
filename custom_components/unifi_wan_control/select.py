"""Primary WAN selection."""
from homeassistant.components.select import SelectEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .logic import primary


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([PrimaryWAN(entry.runtime_data, entry.entry_id)])


class PrimaryWAN(CoordinatorEntity, SelectEntity):
    _attr_name = "Primary Internet"
    _attr_icon = "mdi:wan"

    def __init__(self, coordinator, entry_id):
        super().__init__(coordinator)
        self._attr_unique_id = entry_id + "_primary"

    @property
    def _choices(self):
        return {f'{n.get("name", "Internet")} ({n.get("wan_networkgroup", n["_id"])})': n["_id"]
                for n in self.coordinator.data["networks"]}

    @property
    def options(self):
        return list(self._choices)

    @property
    def current_option(self):
        selected = primary(self.coordinator.data["networks"])
        return next((name for name, key in self._choices.items() if key == selected), None)

    async def async_select_option(self, option):
        await self.coordinator.set_primary(self._choices[option])

