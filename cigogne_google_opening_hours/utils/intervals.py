# Copyright 2026 La cigogne - Bar à jeux
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0)
"""Helpers working on same-day intervals expressed in minutes since midnight."""

from datetime import datetime, time, timedelta


def merge_intervals(intervals):
    """Return sorted intervals with overlapping or adjacent ones merged."""
    merged = []
    for start, end in sorted(i for i in intervals if i[0] < i[1]):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def subtract_interval(intervals, start, end):
    """Remove the [start, end) range from every interval."""
    result = []
    for istart, iend in intervals:
        if end <= istart or start >= iend:
            result.append((istart, iend))
            continue
        if istart < start:
            result.append((istart, start))
        if end < iend:
            result.append((end, iend))
    return result


def intersect_intervals(intervals, limits):
    """Return the parts of `intervals` that lie within `limits`."""
    return merge_intervals(
        (max(start, lstart), min(end, lend))
        for start, end in intervals
        for lstart, lend in limits
    )


def split_by_day(start, end):
    """Yield (date, start_minute, end_minute) for each day a naive range touches."""
    day = start.date()
    while datetime.combine(day, time.min) < end:
        day_start = datetime.combine(day, time.min)
        low = max(start, day_start)
        high = min(end, day_start + timedelta(days=1))
        if low < high:
            yield (
                day,
                int((low - day_start).total_seconds() // 60),
                int((high - day_start).total_seconds() // 60),
            )
        day += timedelta(days=1)


def to_time_of_day(minutes):
    """Convert minutes since midnight to a Google TimeOfDay (24:00 is allowed)."""
    return {"hours": minutes // 60, "minutes": minutes % 60}
