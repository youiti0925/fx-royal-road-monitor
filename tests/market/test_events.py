from __future__ import annotations

import json

import pytest

from fx_monitor.market.events import (
    NO_CALENDAR,
    Event,
    calendar_status,
    event_s_block,
    event_tier,
    load_history_events,
)

# 以下の時刻・行はテスト用の作り物 (実際の発表予定ではない)
T = 1_800_000_000


def test_event_tier_table():
    cases = [
        ("Core PCE Price Index m/m", "USD", "HIGH", "A"),
        ("Final GDP q/q", "USD", "HIGH", "A"),
        ("Final GDP q/q", "GBP", "LOW", "C"),
        ("Final GDP Price Index q/q", "USD", "MEDIUM", "B"),
        ("Unemployment Claims", "USD", "LOW", "B"),
        ("ADP Weekly Employment Change", "USD", "LOW", "B"),
        ("Monetary Policy Meeting Minutes", "JPY", "LOW", "C"),
        ("BOJ Core CPI y/y", "JPY", "LOW", "C"),
        ("Bank Holiday", "USD", "HOLIDAY", "HOLIDAY"),
        ("Non-Farm Employment Change", "USD", "HIGH", "S"),
        ("ADP Non-Farm Employment Change", "USD", "HIGH", "A"),
        ("Uniform Something", "USD", "LOW", "C"),
    ]
    for title, currency, impact, expected in cases:
        assert event_tier(title, currency, impact) == expected, title


def _ev(name):
    return [Event(T, "USD", "HIGH", name, "test", "test", "S")]


def test_event_s_block_boundaries():
    nfp = _ev("Non-Farm Employment Change")
    for minutes, expected in ((-29, True), (-30, False), (0, True), (59, True), (60, False)):
        assert event_s_block(T + minutes * 60, nfp) is expected, minutes
    fomc = _ev("FOMC Statement")
    assert event_s_block(T + 119 * 60, fomc)
    assert not event_s_block(T + 120 * 60, fomc)


def test_no_file_is_not_applied(tmp_path):
    cal = load_history_events(tmp_path / "none.csv", tmp_path / "none.json")
    assert cal == NO_CALENDAR
    assert calendar_status(cal, T) == "UNKNOWN"


def test_empty_source_rejected_and_coverage(tmp_path):
    head = "ts_utc,currency,impact,name,source,checked_by\n"
    bad = tmp_path / "bad.csv"
    bad.write_text(head + "2030-01-02T13:30:00Z,USD,HIGH,CPI m/m,,x\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_history_events(bad, tmp_path / "none.json")

    good = tmp_path / "good.csv"
    good.write_text(
        head
        + "2030-01-02T13:30:00Z,USD,HIGH,CPI m/m,testsrc,x\n"
        + "2030-01-03T13:30:00Z,EUR,HIGH,Main Refinancing Rate,testsrc,x\n"
        + "2030-01-03T23:30:00Z,JPY,HIGH,BOJ Policy Rate,testsrc,x\n",
        encoding="utf-8",
    )
    cover = tmp_path / "cover.json"
    cover.write_text(json.dumps({"start_utc": "2030-01-01T00:00:00Z",
                                 "end_utc": "2030-02-01T00:00:00Z", "source": "testsrc"}),
                     encoding="utf-8")
    cal = load_history_events(good, cover)
    assert [e.currency for e in cal.events] == ["USD", "EUR"]
    assert calendar_status(cal, cal.events[0].ts_utc) == "KNOWN"
    assert calendar_status(cal, cal.cover_end) == "UNKNOWN"
    assert calendar_status(cal, cal.cover_start - 1) == "UNKNOWN"
    without = load_history_events(good, tmp_path / "none.json")
    assert without.status == "NOT_APPLIED"
    assert calendar_status(without, cal.events[0].ts_utc) == "UNKNOWN"
