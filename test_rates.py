"""Run with uv run --with jinja2 --with pyyaml python -m unittest."""

import unittest
from datetime import date, datetime, timedelta
from itertools import pairwise
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

import yaml
from jinja2 import StrictUndefined
from jinja2.sandbox import ImmutableSandboxedEnvironment

from custom_components.dte_current_price.rates import SCHEDULES, Tariff, current_rate

# Winter peak/off-peak, summer peak/off-peak, then super off-peak if applicable.
EXPECTED = {
    "D1.2 Inflow": (0.264274, 0.179814, 0.289434, 0.181964),
    "D1.2 Outflow": (0.15564, 0.07118, 0.18080, 0.07333),
    "D1.7 Inflow": (0.18677, 0.17398, 0.26524, 0.17284),
    "D1.7 Outflow": (0.07847, 0.06568, 0.15694, 0.06454),
    "D1.11 Inflow": (0.23149, 0.21539, 0.27237, 0.21539),
    "D1.11 Outflow": (0.12196, 0.10586, 0.16284, 0.10586),
    "D1.13 Inflow": (0.22162, 0.18656, 0.38663, 0.28564, 0.14848),
    "D1.13 Outflow": (0.11151, 0.10091, 0.17868, 0.12661, 0.08729),
}


class RateTests(unittest.TestCase):
    def setUp(self):
        self.env = ImmutableSandboxedEnvironment(undefined=StrictUndefined)
        self.states = {}
        for path in Path(__file__).parent.glob("d*.yaml"):
            for block in yaml.safe_load(path.read_text())["template"]:
                for sensor in block["sensor"]:
                    self.states[sensor["name"]] = sensor["state"]
        self.assertEqual(self.states.keys(), EXPECTED.keys())

    def test_periods(self):
        for name, state in self.states.items():
            template = self.env.from_string(state)
            plan = name.split()[0]
            start = 11 if plan in ("D1.2", "D1.7") else 15
            direction = name.split()[1].lower()
            for year, delta in [(2026, 0), (2027, 981), (2028, 2048), (2029, 2120)]:
                adjustment = delta / 1_000_000 if direction == "inflow" else 0
                for month in (5, 6, 9, 10, 11):
                    summer = month in (6, 9) or (month == 10 and plan == "D1.2")
                    for day in range(1, 8):
                        for hour in range(24):
                            t = datetime(year, month, day, hour)
                            peak = t.weekday() < 5 and start <= hour < 19
                            index = (2 if summer else 0) + (0 if peak else 1)
                            if plan == "D1.13" and hour in range(1, 7):
                                index = 4
                            actual = float(template.render(now=lambda t=t: t))
                            expected = round(EXPECTED[name][index] + adjustment, 6)
                            self.assertEqual(actual, expected, (name, t))

                            self.assertEqual(
                                current_rate(plan, direction, t)[0], actual, (name, t)
                            )

    def test_bundled_schedules(self):
        for plan, directions in SCHEDULES.items():
            self.assertEqual(set(directions), {"inflow", "outflow"})
            for rows in directions.values():
                for row in rows:
                    self.assertEqual(len(row.prices), 5 if plan == "D1.13" else 4)
                    self.assertTrue(
                        all(0 <= value < float("inf") for value in row.prices)
                    )
                    if row.end:
                        self.assertGreaterEqual(row.end, row.start)
                for old, new in pairwise(rows):
                    self.assertEqual(old.end, new.start - timedelta(days=1))
                self.assertIsNone(rows[-1].end)

    def test_detroit_midnight(self):
        old = Tariff(date(2026, 4, 1), date(2026, 12, 31), (0.2,) * 5)
        new = Tariff(date(2027, 1, 1), None, (0.3,) * 5)
        zone = ZoneInfo("America/Detroit")
        with patch.dict(SCHEDULES["D1.13"], inflow=(old, new)):
            before = datetime.fromisoformat("2027-01-01T04:59+00:00").astimezone(zone)
            after = before + timedelta(minutes=1)
            self.assertEqual(
                current_rate("D1.13", "inflow", before),
                (
                    0.2,
                    {
                        "rate_period": "winter_off_peak",
                        "effective_date": "2026-04-01",
                        "next_scheduled_change": "2027-01-01",
                    },
                ),
            )
            self.assertEqual(
                current_rate("D1.13", "inflow", after),
                (
                    0.3,
                    {
                        "rate_period": "winter_off_peak",
                        "effective_date": "2027-01-01",
                        "next_scheduled_change": None,
                    },
                ),
            )
            self.assertEqual(current_rate("D1.13", "outflow", after)[0], 0.10091)
            overnight = after + timedelta(hours=1)
            self.assertEqual(
                current_rate("D1.13", "inflow", overnight)[1]["rate_period"],
                "super_off_peak",
            )

    def test_detroit_daylight_saving(self):
        zone = ZoneInfo("America/Detroit")
        for stamp, expected_hour, fold in [
            ("2026-11-01T05:00+00:00", 1, 0),
            ("2026-11-01T06:00+00:00", 1, 1),
            ("2027-03-14T06:00+00:00", 1, 0),
            ("2027-03-14T07:00+00:00", 3, 0),
        ]:
            local = datetime.fromisoformat(stamp).astimezone(zone)
            self.assertEqual((local.hour, local.fold), (expected_hour, fold))
            value, attrs = current_rate("D1.13", "inflow", local)
            self.assertEqual(attrs["rate_period"], "super_off_peak")
            self.assertEqual(value, 0.14848 if local.year == 2026 else 0.149461)

    def test_effective_dates(self):
        for name, state in self.states.items():
            plan, direction = name.lower().split()
            template = self.env.from_string(state)
            first = (
                datetime(2026, 4, 1) if direction == "inflow" else datetime(2026, 3, 5)
            )
            before = first - timedelta(minutes=1)
            self.assertIsNone(current_rate(plan.upper(), direction, before)[0])
            self.assertEqual(template.render(now=lambda t=before: t).strip(), "None")
            for year, delta in [(2026, 0), (2027, 981), (2028, 2048), (2029, 2120)]:
                when = first if year == 2026 else datetime(year, 1, 1)
                expected = EXPECTED[name][1]
                if direction == "inflow":
                    expected = round(expected + delta / 1_000_000, 6)
                value, attrs = current_rate(plan.upper(), direction, when)
                self.assertEqual(value, expected)
                self.assertEqual(float(template.render(now=lambda t=when: t)), expected)
                upcoming = (
                    f"{year + 1}-01-01"
                    if direction == "inflow" and year < 2029
                    else None
                )
                self.assertEqual(attrs["next_scheduled_change"], upcoming)

    def test_invalid_schedules(self):
        when = datetime(2027, 1, 1)
        rate = Tariff(when.date(), None, (0.3,) * 4)
        for rows in [(), (rate, rate)]:
            with patch.dict(SCHEDULES["D1.2"], inflow=rows):
                self.assertIsNone(current_rate("D1.2", "inflow", when)[0])

    def test_staging(self):
        for name, state in self.states.items():
            before, rest = state.split("{% set rates = ")
            rates, after = rest.split("%}", 1)
            # Use a single baseline row to exercise hand-built YAML schedules.
            rates = rates.split("},", 1)[0] + "}]" if "}," in rates else rates
            rates = rates.replace("'end': '2026-12-31'", "'end': none")
            current = rates.replace("'end': none", "'end': '2026-12-31'")
            for start, expected in [
                ("2027-01-01", "0.42"),
                ("2027-01-02", "None"),
                ("2026-12-31", "None"),
            ]:
                future = (
                    f"[{{'start': '{start}', 'end': none, 'winter_off_peak': 0.42}}]"
                )
                template = self.env.from_string(
                    before + "{% set rates = " + current + " + " + future + "%}" + after
                )
                old = template.render(
                    now=lambda: datetime(2026, 12, 31, 23, 59)
                ).strip()
                new = template.render(now=lambda: datetime(2027, 1, 1)).strip()
                if start == "2026-12-31":
                    self.assertEqual(old, "None")
                    self.assertEqual(new, "0.42")
                else:
                    self.assertEqual(float(old), EXPECTED[name][1])
                    self.assertEqual(new, expected)
