"""DTE residential electricity prices."""

DOMAIN = "dte_current_price"
PLATFORMS = ["sensor"]


async def async_setup_entry(hass, entry) -> None:
    """Load the selected plan."""
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(hass, entry) -> None:
    """Remove the plan's sensors."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
