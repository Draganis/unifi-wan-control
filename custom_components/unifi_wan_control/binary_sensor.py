"""WAN health sensors."""
from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities([WANOnline(c, entry.entry_id, n) for n in c.data["networks"]])


class WANOnline(CoordinatorEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator, entry_id, network):
        super().__init__(coordinator)
        self.group = network.get("wan_networkgroup")
        self._attr_name = network["name"] + " online"
        self._attr_unique_id = entry_id + "_" + network["_id"] + "_online"

    @property
    def is_on(self):
        return self.coordinator.data["gateway"].get("last_wan_interfaces", {}).get(self.group, {}).get("alive")

