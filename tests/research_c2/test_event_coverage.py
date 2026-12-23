"""範囲の申告つきイベント表 (CYCLE2_PLAN 1.2)。"""

import csv
import json
from datetime import datetime
from pathlib import Path

from fx_monitor.market.event_coverage import (
    EMPTY_CALENDAR,
    event_factors,
    legacy_calendar,
    load_covered_calendar,
)
from fx_monitor.market.events import event_tier

ROOT = Path(__file__).resolve().parents[2]
_NONE_COLS = ("f_ev2_s_clear", "x_ev2_min_to_next_s", "x_ev2_min_since_s", "x_ev2_regime",
              "x_ev2_kind_near")
_NFP = ("2025-01-10T13:30:00Z", "USD", "HIGH", "Non-Farm Employment Change")


def _t(text: str) -> int:
    return int(datetime.fromisoformat(text).timestamp())


def _decl(file, start="2025-01-01T00:00:00Z", end="2025-02-01T00:00:00Z", tiers=("S",)):
    return {"file": file, "start_utc": start, "end_utc": end, "tiers": list(tiers),
            "source": "test", "compiled_by": "test", "compiled_on": "2025-01-01",
            "owner_verified": False, "note": ""}


def _write(tmp_path: Path, decls, files) -> Path:
    (tmp_path / "event_coverage.json").write_text(
        json.dumps({"schema_version": 1, "declarations": decls}), encoding="utf-8")
    for name, rows in files.items():
        with open(tmp_path / name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["ts_utc", "currency", "impact", "name", "source", "checked_by"])
            for row in rows:
                ts, cur, impact, title, *src = row
                w.writerow([ts, cur, impact, title, src[0] if src else "src-" + name, "t"])
    return tmp_path


def _one(tmp_path, rows=(_NFP,)):
    return load_covered_calendar(_write(tmp_path, [_decl("a.csv")], {"a.csv": rows}))


def test_missing_coverage_file_gives_empty(tmp_path):
    cal = load_covered_calendar(tmp_path)
    assert cal == EMPTY_CALENDAR
    f = event_factors(cal, _t("2025-01-15T12:00:00Z"))
    assert f["x_ev2_cov_s"] == 0
    assert [f[c] for c in _NONE_COLS] == [None] * 5


def test_outside_coverage_is_none(tmp_path):
    cal = _one(tmp_path)
    assert event_factors(cal, _t("2025-03-01T00:00:00Z"))["f_ev2_s_clear"] is None
    assert event_factors(cal, _t("2025-01-15T12:00:00Z"))["f_ev2_s_clear"] is not None


def test_window_must_be_fully_covered(tmp_path):
    f = event_factors(_one(tmp_path), _t("2025-01-01T12:00:00Z"))
    assert f["x_ev2_cov_s"] == 0
    assert [f[c] for c in _NONE_COLS] == [None] * 5


def test_tier_not_declared_is_dropped(tmp_path):
    a_row = ("2025-01-03T15:00:00Z", "USD", "HIGH", "ISM Manufacturing PMI")
    assert event_tier(a_row[3], "USD", "HIGH") == "A"
    cal = _one(tmp_path, (_NFP, a_row))
    assert [e.name for e in cal.events] == [_NFP[3]]


def test_missing_long_file_falls_back(tmp_path):
    decls = [_decl("history_events_long.csv", "2024-03-01T00:00:00Z"),
             _decl("short.csv")]
    cal = load_covered_calendar(_write(tmp_path, decls, {"short.csv": [_NFP]}))
    assert cal.missing_files == ("history_events_long.csv",)
    f = event_factors(cal, _t("2024-06-03T12:00:00Z"))
    assert f["x_ev2_cov_s"] == 0 and f["f_ev2_s_clear"] is None


def test_merge_dedup(tmp_path):
    decls = [_decl("first.csv"), _decl("second.csv")]
    cal = load_covered_calendar(_write(tmp_path, decls,
                                       {"first.csv": [_NFP], "second.csv": [_NFP]}))
    assert len(cal.events) == 1
    assert cal.events[0].source == "src-first.csv"


def test_regime_rules(tmp_path):
    cal = _one(tmp_path)

    def f(text):
        return event_factors(cal, _t(text))

    a = f("2025-01-10T12:00:00Z")
    assert (a["x_ev2_regime"], a["x_ev2_min_to_next_s"]) == ("PRE_2H", 90.0)
    b = f("2025-01-10T11:00:00Z")
    assert (b["x_ev2_regime"], b["x_ev2_min_to_next_s"]) == ("EVENT_DAY_PRE", 150.0)
    assert f("2025-01-10T14:00:00Z")["x_ev2_regime"] == "POST_2H"
    assert f("2025-01-10T16:00:00Z")["x_ev2_regime"] == "POST_DAY"
    c = f("2025-01-12T14:00:00Z")
    assert c["x_ev2_regime"] == "CLEAR"
    assert (c["x_ev2_min_to_next_s"], c["x_ev2_min_since_s"]) == (1440.0, 1440.0)
    assert c["x_ev2_kind_near"] == "NONE"
    assert a["x_ev2_kind_near"] == "NFP"


def test_s_clear_calls_existing_rule(tmp_path):
    cal = _one(tmp_path)

    def clear(hhmm):
        return event_factors(cal, _t(f"2025-01-10T{hhmm}:00Z"))["f_ev2_s_clear"]

    assert clear("13:05") == 0
    assert clear("12:55") == 1
    assert clear("14:35") == 1


def _s_keys(path: Path, start: str, end: str) -> set:
    out = set()
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ts = _t(r["ts_utc"])
            if (_t(start) <= ts < _t(end)
                    and event_tier(r["name"], r["currency"], r["impact"]) == "S"):
                out.add((ts, r["currency"], r["name"].lower()))
    return out


def test_real_files_declared():
    owner = ROOT / "owner_inputs"
    cal = load_covered_calendar(owner)
    t0, t1 = _t("2025-06-01T00:00:00Z"), _t("2025-06-02T00:00:00Z")
    assert cal.covered("S", t0, t1)
    assert not cal.covered("A", t0, t1)
    assert cal.missing_files == ()
    end = "2026-12-24T00:00:00Z"
    keys = (_s_keys(owner / "history_events_long.csv", "2024-03-01T00:00:00Z", end)
            | _s_keys(owner / "history_events.csv", "2026-09-28T00:00:00Z", end))
    assert len(cal.events) == len(keys) >= 204
    assert {e.tier for e in cal.events} == {"S"}


def test_legacy_calendar_single_interval(tmp_path):
    cal = _one(tmp_path)
    legacy = legacy_calendar(cal)
    assert legacy.status == "SOURCED_HISTORY"
    assert (legacy.cover_start, legacy.cover_end) == (_t("2025-01-01T00:00:00Z"),
                                                      _t("2025-02-01T00:00:00Z"))
    two = tmp_path / "two"
    two.mkdir()
    decls = [_decl("a.csv"), _decl("b.csv", "2025-03-01T00:00:00Z", "2025-04-01T00:00:00Z")]
    split = load_covered_calendar(_write(two, decls, {"a.csv": [_NFP], "b.csv": []}))
    assert legacy_calendar(split).status == "NOT_APPLIED"
