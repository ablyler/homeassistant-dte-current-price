"""Choose a DTE plan."""

import probatio as vol
from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers import selector

from . import DOMAIN
from .rates import SCHEDULES

PLAN_TITLES = {
    "D1.2": "Enhanced TOU",
    "D1.7": "Geothermal Time-of-Day",
    "D1.11": "Standard TOU",
    "D1.13": "Overnight Savers",
}


class DTEConfigFlow(ConfigFlow, domain=DOMAIN):
    async def async_step_user(self, user_input=None):
        if user_input is not None:
            plan = user_input["plan"]
            await self.async_set_unique_id(plan)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=f"DTE {plan}", data=user_input)
        plan_selector = selector.SelectSelector(
            {
                "mode": selector.SelectSelectorMode.DROPDOWN,
                "options": [
                    {"value": code, "label": f"{code} — {PLAN_TITLES[code]}"}
                    for code in SCHEDULES
                ],
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required("plan"): plan_selector}),
        )
