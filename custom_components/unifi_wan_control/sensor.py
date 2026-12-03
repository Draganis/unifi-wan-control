"""WAN priority and latency sensors."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    async_add_entities([WANSensor(c, entry.entry_id, n, field)
                        for n in c.data["networks"]
                        for field in ("priority", "latency")])


class WANSensor(CoordinatorEntity, SensorEntity):
    def __init__(self, coordinator, entry_id, network, field):
        super().__init__(coordinator)
        self.network_id = network["_id"]
        self.group = network.get("wan_networkgroup")
        self.field = field
        self._attr_name = f'{network["name"]} {field}'
        self._attr_unique_id = f"{entry_id}_{self.network_id}_{field}"
        if field == "latency":
            self._attr_native_unit_of_measurement = "ms"
            self._attr_state_class = "measurement"

    @property
    def native_value(self):
        if self.field == "priority":
            return next((n.get("wan_failover_priority") for n in self.coordinator.data["networks"] if n["_id"] == self.network_id), None)
        key = "wan1" if self.group == "WAN" else self.group.lower()
        return self.coordinator.data["gateway"].get(key, {}).get("latency")

