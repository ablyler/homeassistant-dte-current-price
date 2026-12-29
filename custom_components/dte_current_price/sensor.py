"""Hourly DTE prices in Detroit local time."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.util import dt as dt_util

from .rates import SCHEDULES, current_rate


async def async_setup_entry(hass, entry, async_add_entities):
    plan = entry.data["plan"]
    zone = await dt_util.async_get_time_zone("America/Detroit")
    if zone is None:
        raise ConfigEntryNotReady("America/Detroit time zone unavailable")
    async_add_entities(DTEPrice(plan, direction, zone) for direction in SCHEDULES[plan])


class DTEPrice(SensorEntity):
    """Price of electricity consumed or exported."""

    _attr_should_poll = False
    _attr_native_unit_of_measurement = "USD/kWh"
    _attr_icon = "mdi:cash"

    def __init__(self, plan, direction, zone):
        self._attr_unique_id = f"{plan}_{direction}"
        self._attr_name = f"DTE {plan} {direction.title()}"
        self._plan = plan
        self._direction = direction
        self._zone = zone

    async def async_added_to_hass(self):
        self._refresh(dt_util.utcnow())
        self.async_on_remove(
            async_track_utc_time_change(self.hass, self._tick, minute=0, second=0)
        )

    @callback
    def _tick(self, now):
        self._refresh(now)
        self.async_write_ha_state()

    def _refresh(self, now):
        self._attr_native_value, self._attr_extra_state_attributes = current_rate(
            self._plan, self._direction, now.astimezone(self._zone)
        )
