"""Exercise both installation methods in a temporary Home Assistant instance."""

import asyncio
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock, patch

import yaml
from homeassistant import bootstrap, core, loader
from homeassistant.components.energy import validate
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.setup import async_setup_component

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "dte_current_price"


async def check(config_dir):
    hass = core.HomeAssistant(config_dir)
    loader.async_setup(hass)
    hass.config.skip_pip = True
    assert await bootstrap.async_from_config_dict(
        {"homeassistant": {"time_zone": "America/Detroit", "currency": "USD"}}, hass
    )
    blocks = []
    for path in sorted(ROOT.glob("d*.yaml")):
        blocks.extend(yaml.safe_load(path.read_text())["template"])
    assert await async_setup_component(hass, "template", {"template": blocks})
    await hass.async_start()
    await hass.async_block_till_done()
    entries = hass.config_entries
    listeners = {}

    def track(instance, action, *, minute, second):
        assert (minute, second) == (0, 0)
        cancel = async_track_utc_time_change(
            instance, action, minute=minute, second=second
        )
        listeners[action] = cancel

        def remove():
            listeners.pop(action)()

        return remove

    for plan in ("D1.2", "D1.7", "D1.11", "D1.13"):
        base = plan.lower().replace(".", "_")
        form = await entries.flow.async_init(DOMAIN, context={"source": "user"})
        result = await entries.flow.async_configure(form["flow_id"], {"plan": plan})
        entry = result["result"]
        await hass.async_block_till_done()
        assert not entry.supports_options
        duplicate = await entries.flow.async_init(DOMAIN, context={"source": "user"})
        aborted = await entries.flow.async_configure(
            duplicate["flow_id"], {"plan": plan}
        )
        assert aborted["reason"] == "already_configured"
        # Older installs can still have a saved price override.
        row = dict.fromkeys(
            (
                "winter_peak",
                "winter_off_peak",
                "summer_peak",
                "summer_off_peak",
                "super_off_peak",
            ),
            0.42,
        )
        entries.async_update_entry(
            entry, options={"rates": [dict(row, direction="inflow")]}
        )

        with patch(
            f"custom_components.{DOMAIN}.sensor.async_track_utc_time_change", track
        ):
            assert await entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        for direction in ("inflow", "outflow"):
            suffix = f"{base}_{direction}"
            price = hass.states.get("sensor.dte_" + suffix)
            template = hass.states.get("sensor." + suffix)
            assert price and template, (price, template)
            assert float(price.state) == float(template.state), (price, template)
            assert price.attributes["rate_period"]
            for state in (price, template):
                assert state.attributes["unit_of_measurement"] == "USD/kWh"
                issues = Mock()
                validate._async_validate_price_entity(
                    hass,
                    state.entity_id,
                    issues,
                    validate.ENERGY_PRICE_UNITS,
                    validate.ENERGY_PRICE_UNIT_ERROR,
                )
                issues.add_issue.assert_not_called()
        assert len(listeners) == 2
        # Monday in July, when Detroit is four hours behind UTC.
        peak_utc = 15 if plan in ("D1.2", "D1.7") else 19
        for hour, period in [
            (peak_utc - 1, "summer_off_peak"),
            (peak_utc, "summer_peak"),
        ]:
            for callback in listeners:
                callback(datetime(2026, 7, 6, hour, tzinfo=UTC))
            for direction in ("inflow", "outflow"):
                state = hass.states.get(f"sensor.dte_{base}_{direction}")
                assert state.attributes["rate_period"] == period
        assert await entries.async_unload(entry.entry_id)
        assert not listeners
        for direction in ("inflow", "outflow"):
            unloaded = hass.states.get(f"sensor.dte_{base}_{direction}")
            assert unloaded is None or unloaded.state == "unavailable", unloaded
        print(plan, "passed")
    await hass.async_stop()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as config_dir:
        shutil.copytree(
            ROOT / "custom_components", Path(config_dir) / "custom_components"
        )
        asyncio.run(check(config_dir))
