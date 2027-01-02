from __future__ import annotations

from datetime import datetime

import numpy as np

from fx_monitor.market.events import Event, EventCalendar
from fx_monitor.research.bar_factors import bar_factors
from fx_monitor.research.context import build_context
from fx_monitor.research.factors import align, compute_factors
from fx_monitor.structure.asof import build_store
from fx_monitor.structure.waves import last_confirmed_pivots
from tests.helpers.synth import flat_bars, make_h1_from_m5, make_m5

PIP = 1e-4


def _ctx(m5, **kw):
    return build_context(build_store(m5, make_h1_from_m5(m5)), **kw)


def _t(text):
    return int(datetime.fromisoformat(text).timestamp())


def test_align():
    assert align("LONG", "LONG") == 1
    assert align("SHORT", "LONG") == 0
    assert align("NEUTRAL", "LONG") == 0
    assert align("BOTH", "SHORT") == 1
    assert align(None, "LONG") is None


def test_ma_factors_hand():
    names = ("ma_side_x", "ma_slope_x", "ma_po_x", "ema200_side_x", "rsi_side", "macd_zero")
    for step, expected in ((1, "LONG"), (-1, "SHORT")):
        closes = [1.3000 + step * i * PIP for i in range(1300)]
        bf = bar_factors(_ctx(flat_bars(closes)), "M5", 1299)
        assert [bf[n].direction for n in names] == [expected] * len(names)


def test_unknown_is_none_not_zero():
    ctx = _ctx(make_m5(400, 0))
    bf = bar_factors(ctx, "M5", 30)
    row = compute_factors(ctx, "M5", 30, "LONG")
    for name in ("ma_po_x", "ema200_side_x", "macd_zero"):
        assert bf[name].direction is None
        assert row[f"f_{name}"] is None
        assert row[f"d_{name}"] is None


def _bar_at(asof_text, **kw):
    """最後の足の終値時刻が asof の合成データ (100 本)。"""
    start = _t(asof_text) - 100 * 300
    return _ctx(flat_bars([1.1] * 100, start_t=start), **kw)


def test_time_factors_hand():
    row = compute_factors(_bar_at("2026-11-05T13:30:00Z"), "M5", 99, "LONG")
    assert row["x_session"] == "OVERLAP"
    assert row["x_hour_utc"] == 13
    assert row["x_dow_ny"] == 3
    assert row["f_time_liquid"] == 1
    cut = compute_factors(_bar_at("2026-11-05T15:00:00Z"), "M5", 99, "LONG")
    assert cut["x_fix_window"] == "NY_CUT"
    assert cut["f_time_liquid"] == 0


def test_event_factors_unknown_without_calendar():
    row = compute_factors(_bar_at("2026-11-05T13:30:00Z"), "M5", 99, "LONG")
    for col in ("f_ev_clear60", "f_ev_s_clear", "f_ev_post_clear", "grp_FUNDAMENTAL"):
        assert row[col] is None
    assert row["x_calendar_status"] == "UNKNOWN"


def test_event_factors_with_calendar():
    asof = _t("2026-11-05T13:30:00Z")
    event = Event(asof + 20 * 60, "USD", "HIGH", "Non-Farm Employment Change", "test", "test", "S")
    cal = EventCalendar("SOURCED_HISTORY", (event,), asof - 7 * 86400, asof + 7 * 86400)
    row = compute_factors(_bar_at("2026-11-05T13:30:00Z", events=cal), "M5", 99, "LONG")
    assert row["f_ev_clear60"] == 0
    assert row["f_ev_s_clear"] == 0
    assert row["x_ev_tier_near"] == "S"
    assert row["x_ev_min_to_next"] == 20.0
    far = compute_factors(_bar_at("2026-11-05T10:30:00Z", events=cal), "M5", 99, "LONG")
    assert far["f_ev_clear60"] == 1
    assert far["f_ev_s_clear"] == 1
    assert far["x_ev_tier_near"] == "NONE"


def _zigzag():
    """40 pips 上げて 20 pips 下げるを 12 回。続けて 20 pips 上げ、最後に 80 pips 下げる。"""
    closes = [1.1000]

    def leg(pips):
        step = PIP if pips > 0 else -PIP
        for _ in range(abs(pips)):
            closes.append(closes[-1] + step)

    for _ in range(12):
        leg(40)
        leg(-20)
    mark = len(closes) - 1  # 直近の確定高値 = 最後の山、確定安値 = その前の谷
    leg(10)  # 高値と安値の間
    inside = len(closes) - 1
    leg(20)  # 直前の高値を上抜け
    above = len(closes) - 1
    leg(-80)
    below = len(closes) - 1
    return closes, mark, inside, above, below


def test_wave_break_hand():
    closes, mark, inside, above, below = _zigzag()
    ctx = _ctx(flat_bars(closes))
    ws = ctx.store.tfs["M5"].waves
    high = last_confirmed_pivots(ws, inside, 1, "H", 1)[0]
    low = last_confirmed_pivots(ws, inside, 1, "L", 1)[0]
    assert low.price < closes[inside] < high.price
    assert bar_factors(ctx, "M5", inside)["wave_break_x_m"].direction == "NEUTRAL"
    assert closes[above] > last_confirmed_pivots(ws, above, 1, "H", 1)[0].price
    assert bar_factors(ctx, "M5", above)["wave_break_x_m"].direction == "LONG"
    assert closes[below] < last_confirmed_pivots(ws, below, 1, "L", 1)[0].price
    assert bar_factors(ctx, "M5", below)["wave_break_x_m"].direction == "SHORT"


def test_vol_rank_needs_10_days():
    ctx = _ctx(make_m5(6000, 0))
    t = ctx.store.tfs["M5"].bars.t
    early = int(np.searchsorted(t, t[0] + 4 * 86400))
    assert compute_factors(ctx, "M5", early, "LONG")["x_vol_rank"] is None
    late = compute_factors(ctx, "M5", 5900, "LONG")["x_vol_rank"]
    assert 0.0 <= late <= 1.0
