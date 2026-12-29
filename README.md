# DTE Current Price for Home Assistant

[![Home Assistant Marketplace][marketplace-badge]][marketplace-repository]
[![License MIT][license-badge]](LICENSE)

Get the current DTE residential electricity price in USD/kWh. **Inflow** is
what you pay for electricity from the grid. **Outflow** is the Rider 18 credit
for electricity you export. Prices are calculated offline without a DTE account.

- [Install with Marketplace](#install-with-marketplace) for updates in Home Assistant.
- [Install manually](#install-manually) to manage updates yourself.
- [Copy and paste YAML](#copy-and-paste-yaml) for standalone sensors without a custom integration.

**Already using the YAML templates?** You can keep using them or
[migrate to the integration](#migrate-from-yaml-to-the-integration).

## Choose your rate plan

Match the code on your DTE bill. The links open the standalone YAML files.
All times are local to Detroit.

| Plan | Summer months | Weekday peak hours |
| --- | --- | --- |
| [D1.2 Enhanced TOU](d1.2.yaml) | June–October | 11 am–7 pm |
| [D1.7 Geothermal](d1.7.yaml) | June–September | 11 am–7 pm |
| [D1.11 Standard TOU](d1.11.yaml) | June–September | 3 pm–7 pm |
| [D1.13 Overnight Savers](d1.13.yaml) | June–September | 3 pm–7 pm |

D1.13 also has a super off-peak price from 1 am until 7 am every day.
All remaining hours are off-peak.

## Installation

The custom integration requires Home Assistant Core 2026.12 or later.
The [standalone YAML templates](#copy-and-paste-yaml) work independently.

### Install with Marketplace

Home Assistant 2026.11 introduced [Marketplace][marketplace] as the built-in
replacement for HACS. DTE Current Price requires Home Assistant 2026.12 or
later. Sign in as an administrator and connect GitHub if prompted.

[![Open DTE Current Price in Marketplace][marketplace-repository-badge]][marketplace-repository]

If the button doesn't open the repository, add it from Home Assistant.

1. Open **Settings → Marketplace → Add from link**.
2. Paste `https://github.com/ablyler/homeassistant-dte-current-price` into
   **GitHub link** and select **Add**. If asked for a type, choose **Integration**.
3. Open **DTE Current Price** in the repository list.

Select **Install**, review the version and community warning, then confirm
**Install**. [Finish setup in Home Assistant](#finish-setup-in-home-assistant).

**Already installed from a ZIP?** Back up your configuration, install the same
repository through Marketplace and restart Home Assistant. Keep your existing
plan entries. You can verify the installed version under **Settings → Marketplace
→ DTE Current Price**.

Future releases appear under **Settings → Updates**. Restart when prompted.

### Install manually

1. Download `dte-current-price-<version>.zip` from the
   [latest release](https://github.com/ablyler/homeassistant-dte-current-price/releases/latest)
   and extract it. For an unreleased build, use **Code → Download ZIP** instead.
2. Copy the entire [dte_current_price folder](custom_components/dte_current_price)
   into `custom_components/` beside your `configuration.yaml`. Create
   `custom_components/` if needed. The resulting path should be
   `custom_components/dte_current_price/manifest.json`.
3. [Finish setup in Home Assistant](#finish-setup-in-home-assistant).

To update, replace only the `dte_current_price` folder with the new version
and restart Home Assistant. Your plan selection is retained.

### Finish setup in Home Assistant

Restart Home Assistant after installing the integration. Then use the button
below to start setup.

[![Add DTE Current Price to Home Assistant][add-integration-badge]][add-integration]

You can also open **Settings → Devices & services → Add integration** and
search for **DTE Current Price**. Select the rate plan on your bill and click
**Submit**. Repeat for any additional plans.

Each plan creates two price sensors. They update hourly using Detroit time.
Continue to the [Energy dashboard](#connect-the-energy-dashboard) or
[follow the migration steps](#migrate-from-yaml-to-the-integration).

### Copy and paste YAML

Standalone templates work without Marketplace or the integration. Set Home
Assistant's time zone to `America/Detroit` so the templates follow DTE hours.

1. Open your [plan file](#choose-your-rate-plan) and select **Raw**.
2. Back up `configuration.yaml`, then paste the sensor definitions as follows.
   - **No existing `template:` key** — Paste the entire file at the top level.
   - **Existing `template:` key** — Skip the first line and paste the
     `- sensor:` blocks under your existing key, aligned with the other list items.
   - **Using `template: !include templates.yaml`** — Paste the blocks into
     `templates.yaml` without the `template:` line. Align each `- sensor:` at
     the left margin.
3. If you only buy electricity, you can omit the entire Outflow block.
4. Open **Settings → Tools → YAML** (**Developer tools → YAML** on older
   versions). Check the configuration, then reload **Template entities** or
   restart Home Assistant.

For example, if you use a separate template file, the following line belongs
in `configuration.yaml` and the sensor blocks belong in `templates.yaml`.

```yaml
template: !include templates.yaml
```

To update, replace the old blocks with the latest ones from your plan file
and reload. Keep any custom names or schedules you still need. Integration updates
do not change copied YAML.

## Connect the Energy dashboard

Open **Settings → Dashboards → Energy** and edit your electricity grid
settings. Use your own energy meters for kWh readings.

- For grid consumption, choose **Use an entity with current price** and
  select the Inflow sensor.
- If you export electricity, under return to grid choose **Use an entity
  with current rate** and select the Outflow sensor.

The table shows the default entity IDs for D1.2.

| Grid setting | Energy meter (kWh) | YAML price entity | Integration price entity |
| --- | --- | --- | --- |
| Grid consumption | Imported energy | `sensor.d1_2_inflow` | `sensor.dte_d1_2_inflow` |
| Return to grid | Exported energy | `sensor.d1_2_outflow` | `sensor.dte_d1_2_outflow` |

Check **Settings → Tools → States** for your actual IDs. Use the price
entities from one installation method for each plan.

## Migrate from YAML to the integration

1. Back up your configuration. Leave your YAML sensors running while you
   install the integration and select the same plan.
2. Compare the old and new prices in **Settings → Tools → States**. Check
   for custom rates or schedules if they differ. The integration uses
   bundled rates and does not import YAML schedules.
3. Edit the [existing Energy dashboard entries](#connect-the-energy-dashboard).
   **Change only the price and compensation entities.** Keep the same import
   and export meters to preserve usage and cost history. Previous costs
   are not recalculated. The new price sensors start their own history.
4. Update any dashboards, automations and scripts that reference the old
   price IDs. Verify that costs and credits update as your meters report.
5. Remove only the replaced YAML blocks, check the configuration and reload
   template entities. Keep any unrelated templates.

## How integration rate changes work

Selecting a plan completes setup. An update can include future tariffs that
activate automatically at midnight in Detroit. The integration ignores any
price overrides saved in the 1.0.x preview builds. Your plan and sensor IDs stay the same.

Each sensor exposes three attributes.

| Attribute | Meaning |
| --- | --- |
| `rate_period` | Current time-of-use period, such as `summer_peak` or `super_off_peak` |
| `effective_date` | First day of the active bundled tariff for this direction |
| `next_scheduled_change` | First day of the next bundled tariff, empty if none is scheduled |

The next scheduled change refers to a tariff revision. Daily peak hours and
seasonal transitions continue automatically.

## Maintaining rate schedules

To publish a change, update the affected plan and direction in
[rates.py](custom_components/dte_current_price/rates.py). End the previous
tariff the day before the new one starts and leave the last end date as
`None`. Prices follow the order in `PERIODS`. Only D1.13 uses the fifth price.

### Stage a price change in YAML

Each sensor has its own `rates` list. Copy the current entry, separate the
entries with a comma, and edit the dates and prices. Use quoted `YYYY-MM-DD`
dates. Both dates are inclusive, and `none` leaves that side open.
The new entry takes effect at local midnight on its start date.
If zero or multiple entries match, the sensor reports unknown.

This abbreviated example shows a **fictional** D1.11 Inflow increase of
$0.01/kWh. Keep any existing future entries and adjust their dates and
prices when editing your own schedule.

```jinja
{% set rates = [
  {
    'start': none,
    'end': '2026-12-31',
    'winter_peak': 0.23149,
    'winter_off_peak': 0.21539,
    'summer_peak': 0.27237,
    'summer_off_peak': 0.21539
  },
  {
    'start': '2027-01-01',
    'end': none,
    'winter_peak': 0.24149,
    'winter_off_peak': 0.22539,
    'summer_peak': 0.28237,
    'summer_off_peak': 0.22539
  }
] %}
```

Keep the `super_off_peak` field for D1.13. Update outflow separately if
the export credit changes. Date ranges control prices only. Changes to peak
hours or seasonal boundaries require editing the time logic too.

## Rate sources

Verified against the [DTE Electric rate book](https://www.dteenergy.com/content/dam/dteenergy/deg/website/common/service-and-price/rate-cards/DTEElectricRateBook.pdf)
for December 2026. The final tariff remains active until superseded.

**Future prices are estimates.** Both installation methods include the approved
residential Investment Recovery Mechanism (IRM) changes from
[section C9.7.11](https://www.dteenergy.com/content/dam/dteenergy/deg/website/common/service-and-price/rate-cards/DTEElectricRateBook.pdf#page=110).
The surcharge rises from 0.2762¢/kWh to 0.3743¢ on January 1, 2027, then
0.4810¢ in 2028 and 0.4882¢ in 2029. It affects inflow only. Other components
retain their December 2026 values. The published PSCR table ends in December
2026, so verify the next factor before relying on 2027 prices.

- Inflow includes capacity, non-capacity, distribution and variable surcharges
  (C8.5 and C9.8). Fixed fees, customer-specific credits and taxes are excluded.
- Outflow uses Rider 18 power supply credits plus the Power Supply Cost
  Recovery (PSCR) factor. December's PSCR was $0.01877/kWh (C8.1).

## Releases

[CI and release](.github/workflows/ci.yml) checks pull requests and pushes to
`main` with lint, unit tests, Home Assistant integration tests, Hassfest and
HACS validation. Dependabot checks weekly for GitHub Actions updates.

After checks pass, the latest push to `main` publishes a GitHub release with
generated notes and a manual installation ZIP. The first release uses the
manifest version. Later releases increment the patch number unless the
manifest specifies a higher version. The workflow tags a release commit
with the versioned manifest so Marketplace and the ZIP agree without a second
push to `main`.

To retry, run **Actions → CI and release → Run workflow** on `main`.
A rerun of the same commit reuses its tag. A newer push supersedes a
pending release of an older commit.

## Tests

Run `uv run --with jinja2 --with pyyaml python -m unittest` to check both
the integration and the templates with simulated dates and times.

To test setup, template rendering, Energy dashboard price validation and
unloading in a temporary Home Assistant instance, run

```sh
uv run --no-project --python 3.14 --with homeassistant==2026.12.4 python scripts/check_home_assistant.py
```

[marketplace-badge]: https://img.shields.io/badge/Home_Assistant-Marketplace-blue.svg?style=flat
[license-badge]: https://img.shields.io/badge/License-MIT-blue.svg?style=flat
[marketplace]: https://www.home-assistant.io/integrations/marketplace/
[marketplace-repository]: https://my.home-assistant.io/redirect/marketplace_repository/?owner=ablyler&repository=homeassistant-dte-current-price&category=integration
[marketplace-repository-badge]: https://my.home-assistant.io/badges/marketplace_repository.svg
[add-integration]: https://my.home-assistant.io/redirect/config_flow_start/?domain=dte_current_price
[add-integration-badge]: https://my.home-assistant.io/badges/config_flow_start.svg
