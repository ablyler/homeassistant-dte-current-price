"""Bundled DTE residential tariffs in USD/kWh."""

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class Tariff:
    start: date
    end: date | None  # Inclusive in Detroit time
    prices: tuple[float, ...]


PERIODS = (
    "winter_peak",
    "winter_off_peak",
    "summer_peak",
    "summer_off_peak",
    "super_off_peak",
)

# C9.7.11 residential IRM changes on January 1. The other components
# retain their last published values, including the December 2026 PSCR.
SCHEDULES = {
    "D1.2": {
        "inflow": (
            Tariff(
                date(2026, 4, 1),
                date(2026, 12, 31),
                (0.264274, 0.179814, 0.289434, 0.181964),
            ),
            Tariff(
                date(2027, 1, 1),
                date(2027, 12, 31),
                (0.265255, 0.180795, 0.290415, 0.182945),
            ),
            Tariff(
                date(2028, 1, 1),
                date(2028, 12, 31),
                (0.266322, 0.181862, 0.291482, 0.184012),
            ),
            Tariff(date(2029, 1, 1), None, (0.266394, 0.181934, 0.291554, 0.184084)),
        ),
        "outflow": (
            Tariff(date(2026, 3, 5), None, (0.15564, 0.07118, 0.1808, 0.07333)),
        ),
    },
    "D1.7": {
        "inflow": (
            Tariff(
                date(2026, 4, 1),
                date(2026, 12, 31),
                (0.186770, 0.173980, 0.265240, 0.172840),
            ),
            Tariff(
                date(2027, 1, 1),
                date(2027, 12, 31),
                (0.187751, 0.174961, 0.266221, 0.173821),
            ),
            Tariff(
                date(2028, 1, 1),
                date(2028, 12, 31),
                (0.188818, 0.176028, 0.267288, 0.174888),
            ),
            Tariff(date(2029, 1, 1), None, (0.188890, 0.176100, 0.267360, 0.174960)),
        ),
        "outflow": (
            Tariff(date(2026, 3, 5), None, (0.07847, 0.06568, 0.15694, 0.06454)),
        ),
    },
    "D1.11": {
        "inflow": (
            Tariff(
                date(2026, 4, 1),
                date(2026, 12, 31),
                (0.231490, 0.215390, 0.272370, 0.215390),
            ),
            Tariff(
                date(2027, 1, 1),
                date(2027, 12, 31),
                (0.232471, 0.216371, 0.273351, 0.216371),
            ),
            Tariff(
                date(2028, 1, 1),
                date(2028, 12, 31),
                (0.233538, 0.217438, 0.274418, 0.217438),
            ),
            Tariff(date(2029, 1, 1), None, (0.233610, 0.217510, 0.274490, 0.217510)),
        ),
        "outflow": (
            Tariff(date(2026, 3, 5), None, (0.12196, 0.10586, 0.16284, 0.10586)),
        ),
    },
    "D1.13": {
        "inflow": (
            Tariff(
                date(2026, 4, 1),
                date(2026, 12, 31),
                (0.221620, 0.186560, 0.386630, 0.285640, 0.148480),
            ),
            Tariff(
                date(2027, 1, 1),
                date(2027, 12, 31),
                (0.222601, 0.187541, 0.387611, 0.286621, 0.149461),
            ),
            Tariff(
                date(2028, 1, 1),
                date(2028, 12, 31),
                (0.223668, 0.188608, 0.388678, 0.287688, 0.150528),
            ),
            Tariff(
                date(2029, 1, 1),
                None,
                (0.223740, 0.188680, 0.388750, 0.287760, 0.150600),
            ),
        ),
        "outflow": (
            Tariff(
                date(2026, 3, 5), None, (0.11151, 0.10091, 0.17868, 0.12661, 0.08729)
            ),
        ),
    },
}


def rate_period(plan: str, now: datetime) -> str:
    if plan == "D1.13" and 1 <= now.hour < 7:
        return "super_off_peak"
    summer = 6 <= now.month <= (10 if plan == "D1.2" else 9)
    peak_start = 11 if plan in ("D1.2", "D1.7") else 15
    peak = now.weekday() < 5 and peak_start <= now.hour < 19
    return ("summer" if summer else "winter") + ("_peak" if peak else "_off_peak")


def current_rate(plan: str, direction: str, now: datetime):
    """Return the price and its metadata from the same Detroit timestamp."""
    today = now.date()
    period = rate_period(plan, now)
    schedule = SCHEDULES[plan][direction]
    active = [
        rate
        for rate in schedule
        if rate.start <= today and (rate.end is None or today <= rate.end)
    ]
    upcoming = min(
        (rate.start for rate in schedule if rate.start > today), default=None
    )
    rate = active[0] if len(active) == 1 else None
    return (rate.prices[PERIODS.index(period)] if rate else None), {
        "rate_period": period,
        "effective_date": rate.start.isoformat() if rate else None,
        "next_scheduled_change": upcoming.isoformat() if upcoming else None,
    }
