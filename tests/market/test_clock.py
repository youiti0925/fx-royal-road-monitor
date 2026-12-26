from __future__ import annotations

from datetime import date, datetime

import pytest

from fx_monitor.market import clock


def ts(s: str) -> int:
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def test_trading_day_start_and_ny_date():
    a, b, c = ts("2027-01-04T21:59:00Z"), ts("2027-01-04T22:01:00Z"), ts("2027-01-04T22:00:00Z")
    assert clock.ny_date(a) == date(2027, 1, 4)
    assert clock.trading_day_start(a) == ts("2027-01-03T22:00:00Z")
    assert clock.ny_date(b) == date(2027, 1, 4)
    assert clock.trading_day_start(b) == c
    assert clock.trading_day_start(c) == c
    for x in (a, b, c):
        assert clock.trading_week_start(x) == ts("2027-01-03T22:00:00Z")


@pytest.mark.parametrize(
    "day,london,ny",
    [
        ("2027-03-10", "16:00", "15:00"),
        ("2027-03-20", "16:00", "14:00"),
        ("2027-04-02", "15:00", "14:00"),
        ("2026-10-28", "16:00", "14:00"),
        ("2026-11-05", "16:00", "15:00"),
    ],
)
def test_fix_window_dst_table(day, london, ny):
    for hhmm, label in ((london, "LONDON_FIX"), (ny, "NY_CUT")):
        center = ts(f"{day}T{hhmm}:00Z")
        assert clock.fix_window(center) == label
        for sign in (-1, 1):
            assert clock.fix_window(center + sign * 15 * 60) == label
            assert clock.fix_window(center + sign * 16 * 60) == "NONE"


@pytest.mark.parametrize(
    "at,label",
    [
        ("2026-11-05T13:30:00Z", "OVERLAP"),
        ("2026-11-05T09:00:00Z", "LONDON"),
        ("2026-11-05T18:00:00Z", "NY"),
        ("2026-11-05T02:00:00Z", "TOKYO"),
        ("2026-11-05T23:00:00Z", "OFF"),
        ("2026-10-28T12:30:00Z", "OVERLAP"),
    ],
)
def test_session_label_examples(at, label):
    assert clock.session_label(ts(at)) == label


def test_week_edge_and_cutoff():
    # 2026-11-06 (金) と 11-08 (日) は NY が EST (UTC-5)
    assert clock.is_week_edge(ts("2026-11-06T19:59:00Z")) is False
    assert clock.is_week_edge(ts("2026-11-06T20:00:00Z")) is True
    assert clock.is_week_edge(ts("2026-11-06T21:59:00Z")) is True
    assert clock.is_week_edge(ts("2026-11-06T22:30:00Z")) is True
    assert clock.is_week_edge(ts("2026-11-08T23:59:00Z")) is True
    assert clock.is_week_edge(ts("2026-11-09T00:00:00Z")) is False
    assert clock.friday_cutoff(ts("2026-11-04T12:00:00Z")) == ts("2026-11-06T21:55:00Z")
    assert clock.friday_cutoff(ts("2026-10-21T12:00:00Z")) == ts("2026-10-23T20:55:00Z")


def test_rollover_month_end_thin_day():
    # 2026-11-10: NY = UTC-5
    assert clock.is_rollover(ts("2026-11-10T21:44:00Z")) is False
    assert clock.is_rollover(ts("2026-11-10T21:45:00Z")) is True
    assert clock.is_rollover(ts("2026-11-10T23:14:00Z")) is True
    assert clock.is_rollover(ts("2026-11-10T23:15:00Z")) is False
    noon = lambda d: ts(f"{d}T17:00:00Z")  # noqa: E731
    assert clock.is_month_end(noon("2026-11-27")) is True
    assert clock.is_month_end(noon("2026-11-30")) is True
    assert clock.is_month_end(noon("2026-11-26")) is False
    assert clock.fixed_thin_day(noon("2026-11-26")) is True
    assert clock.fixed_thin_day(noon("2026-11-25")) is False
    assert clock.fixed_thin_day(noon("2026-11-27")) is False
    assert clock.fixed_thin_day(noon("2026-12-23")) is False
    assert clock.fixed_thin_day(noon("2026-12-24")) is True
    assert clock.fixed_thin_day(noon("2027-01-02")) is True
    assert clock.fixed_thin_day(noon("2027-01-03")) is False


def test_d1_bucket_weekend_merge():
    monday = (ts("2026-11-08T22:00:00Z"), ts("2026-11-09T22:00:00Z"))
    for x in ("2026-11-06T22:10:00Z", "2026-11-09T00:30:00Z", "2026-11-09T15:00:00Z"):
        assert clock.d1_bucket(ts(x)) == monday
    assert clock.d1_bucket(ts("2026-11-10T10:00:00Z")) == (
        ts("2026-11-09T22:00:00Z"),
        ts("2026-11-10T22:00:00Z"),
    )


def test_d1_bucket_dst_length():
    assert clock.d1_bucket(ts("2026-11-02T10:00:00Z")) == (
        ts("2026-11-01T22:00:00Z"),
        ts("2026-11-02T22:00:00Z"),
    )
    assert clock.d1_bucket(ts("2026-10-30T10:00:00Z")) == (
        ts("2026-10-29T21:00:00Z"),
        ts("2026-10-30T21:00:00Z"),
    )


def test_h4_bucket():
    assert clock.h4_bucket(ts("2026-11-10T23:30:00Z")) == (
        ts("2026-11-10T22:00:00Z"),
        ts("2026-11-11T02:00:00Z"),
    )
    assert clock.h4_bucket(ts("2026-11-10T21:59:00Z")) == (
        ts("2026-11-10T18:00:00Z"),
        ts("2026-11-10T22:00:00Z"),
    )
    start = ts("2026-11-10T22:00:00Z")
    buckets = sorted({clock.h4_bucket(start + k * 900) for k in range(96)})
    assert len(buckets) == 6
    for a, b in zip(buckets, buckets[1:]):
        assert a[1] == b[0]
    assert buckets[0][0] == start
    assert buckets[-1][1] == clock.next_ny_17(start)


def test_w1_bucket():
    assert clock.w1_bucket(ts("2026-11-11T12:00:00Z")) == (
        ts("2026-11-08T22:00:00Z"),
        ts("2026-11-15T22:00:00Z"),
    )
