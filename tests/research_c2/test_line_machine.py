"""線の状態機械 (CYCLE2_PLAN 2.4)。"""

import subprocess
from pathlib import Path

import numpy as np

from fx_monitor.research.c2 import params_c2 as P2
from fx_monitor.research.c2.line_machine import (
    LineBook,
    get_line_book,
    line_expired,
    new_line_object,
    step_line,
)
from fx_monitor.research.c2.lines import Line
from fx_monitor.research.c2.profiles import P_H1
from fx_monitor.research.level_objects import is_terminal, new_object, step_object
from fx_monitor.structure.level_sets import Level
from fx_monitor.structure.waves import gap_flags, wilder_atr14
from tests.helpers.c2 import small_h1_ctx
from tests.helpers.synth import bars_from_ohlc, make_m5

ROOT = Path(__file__).resolve().parents[2]
PIP = 0.0001


def _line(p0, slope, n=0):
    return Line(f"T|{n}", "P3", "HIGH", "REAL", "M5", 0, 40, 0, p0, slope, 0, 3, 0)


def _arrays(bars):
    return bars.o.tolist(), bars.h.tolist(), bars.l.tolist(), bars.c.tolist()


def test_flat_line_equals_level_machine():
    bars = make_m5(500, 7, sigma_pips=4.0)
    atr = wilder_atr14(bars, gap_flags(bars)).tolist()
    o, h, l, c = _arrays(bars)
    kinds = set()
    for n, q in enumerate((0.1, 0.3, 0.5, 0.7, 0.9)):
        price = float(np.quantile(bars.c[100:], q))
        level = Level(price, "x", "SW_HTF", "REAL", 0, 0, f"flat{n}")
        start = 80
        obj = new_object(level, 0, start, c[start], atr[start], PIP)
        lo = new_line_object(_line(price, 0.0, n), 0, start, c[start], atr[start], PIP, 0)
        a, b = [], []
        for k in range(start + 1, 500):
            a += [(k, e.kind, e.side, e.stop) for e in step_object(obj, o, h, l, c, atr, k, PIP)]
            b += [(k, e.kind[1:], e.side, e.stop)
                  for e in step_line(lo, o, h, l, c, atr, k, PIP)]
            if is_terminal(obj):
                obj = new_object(level, obj.gen + 1, k, c[k], atr[k], PIP)
            if is_terminal(lo.obj):
                lo = new_line_object(lo.line, lo.gen + 1, k, c[k], atr[k], PIP, 0)
        assert a == b
        kinds |= {x[1] for x in a}
    assert {"B1_TOUCH", "B2_BREAK"} <= kinds


def _run(line, rows, start):
    bars = bars_from_ohlc(rows)
    o, h, l, c = _arrays(bars)
    atr = [10 * PIP] * len(rows)
    lo = new_line_object(line, 0, start, c[start], atr[start], PIP, 0)
    out = []
    for k in range(start + 1, len(rows)):
        out += [(k, e) for e in step_line(lo, o, h, l, c, atr, k, PIP)]
    return out


def test_sloped_touch_uses_line_price():
    line = _line(1.1000, PIP)  # 1 本 1 pip の上向き
    rows = []
    for k in range(52):
        base = line.price_at(k) + 20 * PIP
        low = line.price_at(k) if k == 50 else base - 2 * PIP
        rows.append((base, base + 2 * PIP, low, base))
    events = _run(line, rows, 10)
    assert [(k, e.kind, e.side) for k, e in events if e.kind == "LB1_TOUCH"] == [
        (50, "LB1_TOUCH", "LONG")]
    bars = bars_from_ohlc(rows)
    o, h, l, c = _arrays(bars)
    atr = [10 * PIP] * len(rows)
    obj = new_object(Level(1.1000, "x", "SW_HTF", "REAL", 0, 0, "h"), 0, 10, c[10], atr[10], PIP)
    assert not [e for k in range(11, 52) for e in step_object(obj, o, h, l, c, atr, k, PIP)]


def test_break_then_retest():
    line = _line(1.1000, 0.2 * PIP)
    rows = []
    for k in range(30):
        p = line.price_at(k)
        rows.append((p + 15 * PIP, p + 17 * PIP, p + 13 * PIP, p + 15 * PIP))
    p = line.price_at(30)
    rows.append((p + 10 * PIP, p + 11 * PIP, p - 9 * PIP, p - 8 * PIP))  # ブレイク
    for k in range(31, 35):
        p = line.price_at(k)
        rows.append((p - 7 * PIP, p - 6 * PIP, p - 9 * PIP, p - 7 * PIP))
    p = line.price_at(35)
    rows.append((p - 1 * PIP, p + 1 * PIP, p - 13 * PIP, p - 12 * PIP))  # 戻って陰線
    events = _run(line, rows, 10)
    got = {(k, e.kind, e.side) for k, e in events}
    assert (30, "LB2_BREAK", "SHORT") in got and (35, "LT1_BREAK_RETEST", "SHORT") in got
    stop = next(e.stop for k, e in events if e.kind == "LT1_BREAK_RETEST")
    assert stop > line.price_at(35)


def test_touch_and_break_exclusive():
    bars = make_m5(2000, 11, sigma_pips=4.0)
    atr = wilder_atr14(bars, gap_flags(bars)).tolist()
    o, h, l, c = _arrays(bars)
    seen = set()
    for n, start in enumerate(range(100, 1900, 60)):
        slope = (n % 5 - 2) * 0.05 * PIP
        line = Line(f"T|{n}", "P3", "HIGH", "REAL", "M5", start, start + 1, start, c[start]
                    + (n % 3 - 1) * 3 * PIP, slope, start, 3, 0)
        lo = new_line_object(line, 0, start, c[start], atr[start], PIP, 0)
        for k in range(start + 1, min(start + 200, 2000)):
            kinds = {e.kind for e in step_line(lo, o, h, l, c, atr, k, PIP)}
            seen |= kinds
            assert not {"LB1_TOUCH", "LB2_BREAK"} <= kinds
    assert {"LB1_TOUCH", "LB2_BREAK"} <= seen


def test_attrs_rewritten():
    book = get_line_book(small_h1_ctx(), P_H1, "H1")
    events = [e for bar in book.events for e in bar]
    assert events
    for e in events:
        attrs = dict(e.attrs)
        assert attrs["t_family"] in ("TL_OWNER", "TL_P3")
        assert attrs["t_origin"] == "LINE"
        assert attrs["ln_slope_with"] in (0, 1, None)


def test_max_live_and_expiry():
    book = LineBook(small_h1_ctx(), P_H1, "H1")
    for k in range(1200):
        book.step(k)
        counts = {}
        for ln in book.live[k]:
            key = (ln.source, ln.gen, ln.kind)
            counts[key] = counts.get(key, 0) + 1
        assert all(v <= P2.LINE_MAX_LIVE for v in counts.values())
        assert not any(line_expired(lo, k) for lo in book.objects.values())
        assert all(lo.gen <= P2.LINE_MAX_GEN for lo in book.objects.values())
    assert book.created


def test_level_machine_file_untouched():
    out = subprocess.run(
        ["git", "diff", "786f3e0", "--", "src/fx_monitor/research/level_objects.py"],
        cwd=ROOT, capture_output=True, text=True, check=True)
    assert out.stdout == ""
