"""report.py の表を作る部品を、作り物の足と入りだけで動かして確かめる。本物の値段は読まない(読もうとしたら止める)。 python test_report.py"""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import arith
import data
import report
import run
import values as V


def stop(*a, **k):
    raise AssertionError("作り物の試験で本物の値段を読もうとした")


data._read = data.load_bars = stop


def world(seed=7, n=30000, drift=0.0):
    """作り物の1分足と、でたらめな入り(1つの波に3回ずつ)。drift は、入りの後に入る向きへ足す力(1分あたり)。"""
    rng = np.random.default_rng(seed)
    t = np.datetime64("2023-01-02T00:00", "ns") + np.arange(n) * np.timedelta64(60, "s")
    at = np.sort(rng.choice(np.arange(50, n // 60 - 30), 40, replace=False)) * 60
    push = np.zeros(n)
    side = rng.choice((-1, 1), 40)
    for a, s in zip(at, side):
        push[a:a + 60] += s * drift
    c = 100 + np.cumsum(rng.normal(0, 0.02, n) + push)
    o = np.r_[100, c[:-1]]
    q = dict(t=t, bo=o, bh=np.maximum(o, c) + 0.005, bl=np.minimum(o, c) - 0.005, bc=c)
    q.update({"a" + k[1]: q[k] + 0.01 for k in ("bo", "bh", "bl", "bc")})
    bars = {}
    for tf, m in (("M1", 1), ("M5", 5), ("M15", 15)):
        k = np.arange(0, n, m)
        bars[tf] = pd.DataFrame(dict(t=t[k], o=o[k], h=np.maximum.reduceat(q["bh"], k), l=np.minimum.reduceat(q["bl"], k), c=c[k + m - 1],
                                     atr=np.full(len(k), 0.05 * m ** 0.5), end=t[k] + np.timedelta64(60 * m, "s")))
    ctx = SimpleNamespace(ev=t[[5000]], near_release=lambda x: abs(np.datetime64(x) - t[5000]) <= np.timedelta64(60, "m"),
                          h4_end=t[::240], h4_dir=rng.choice((-1, 1), len(t[::240])))
    rows = []
    for w, (a, s) in enumerate(zip(at, side)):
        for j in range(3):
            i = (a + 5 * j) // 5 - 1                                       # 5分足の番号
            e = float(bars["M5"].c[i])
            rows.append(dict(ladder="S1", side="long" if s > 0 else "short", etype="抜け" if w % 2 else "戻り", time=str(pd.Timestamp(bars["M5"].end[i])), entry=e, stop=e - s * 0.2,
                             goal=e + s * 0.6, wave_start=100.0 + w, wave_end=200.0 + w, level=e - s * 0.02, i=i, rr=3.0 + w % 3 * 3, stop_pips=20.0 - w % 2 * 17, shape_name="二番底",
                             axes=2, h1_against=bool(w % 3 == 0), no_ind_ok=bool(w % 2), ret_ideal=None if w % 2 else bool(w % 4), wall_before_goal=False, ret_no=1,
                             axis_a=True, axis_b=True, axis_c=False, retrace=0.5, triple_as_written=False, day_range=bool(w % 2), higher_split=False,
                             eight_against=w % 2, fundamentals="未収集", lines_lost=w % 2, lines_count="H1支え2→1", lastleg_retrace=None, week_name="レンジ", day_name="不明", goal_name="波の端", rev_time="2023-01-02 00:00:00", rev_kind="pin"))
    return q, bars, ctx, pd.DataFrame(rows)


def empty_tables(d):
    names = V.words("A83")
    tables = {k: {n: d if n == "S1" else d.iloc[:0] for n in names} for k in run.TARGETS}
    return tables, {k: d for k in run.TARGETS}


def test_tables():
    q, bars, ctx, d = world()
    rng = np.random.default_rng(1)
    got = report.analyse(rng, report.Market(q, bars, ctx), *empty_tables(d), draws=5, boot=1000)
    text = "\n".join(report.show_all(got, "far", rng))
    assert text.count("  → ") == 14 and "損益がゼロになる勝率" in text and "合格(p" in text and "一番の勝ち1回を除く" in text and "にせの線" in text
    assert text.index("# 主の表") < text.index("参考") and "1時間足の向き=逆" in text and "指標を切ると=残らない" in text
    for (k, e, n), (part, c) in got.items():
        assert (part.etype == e).all()                                     # 抜けと戻りは混ざらない
        if c is None:
            continue
        assert len(c["tables"]) == 4                                       # 費用2通り × 数え方2通り
        for s in c["tables"].values():
            assert set(s["compare"]) == set(arith.CONTROLS)               # 比べる相手も、同じ費用・同じ数え方で全部の表に
            if s["breakeven"] is not None:
                assert (s["win_rate"] > s["breakeven"]) == (s["total"] > 0)
    assert "4時間" not in report.reason(d.iloc[0]) and "long" not in report.reason(d.iloc[0])


def test_same_cost():
    """上乗せの費用が、本物にも比べる相手にも同じだけ効く。"""
    q, bars, ctx, d = world()
    rows = report.to_rows(d)
    sets = arith.controls(np.random.default_rng(0), report.Market(q, bars, ctx), rows, arith.wave_ids(rows), 2)
    for t in [arith.settle_all(q, rows), *(s for v in sets.values() for s in v)]:
        ok = np.isfinite(t.r_gross.values)
        assert ok.any() and np.allclose((arith.cost_r(t, 0) - arith.cost_r(t, 1))[ok], 0.01 / 0.2)
        assert np.allclose(t.spread.values[ok], 0.01)
    assert np.isfinite(sets[arith.CONTROLS[2]][0].r_gross).mean() > 0.1    # にせの線も入っている


def test_edge():
    """力なしなら合格しない。力を植えると合格する。"""
    for drift, want in ((0.0, False), (0.006, True)):
        q, bars, ctx, d = world(11, 120000, drift)
        d = d.assign(etype="抜け")
        rng = np.random.default_rng(2)
        got = report.analyse(rng, report.Market(q, bars, ctx), *empty_tables(d), draws=60, boot=4000)
        v = report.verdict(report.primary(got, "far"))
        assert v["抜け", "S1"]["ok"] == want, v["抜け", "S1"]
        assert not any(x["ok"] for k, x in v.items() if k != ("抜け", "S1"))
        print(f"  力 {drift}: p {v['抜け', 'S1']['p']:.4f}、補正の後 {v['抜け', 'S1']['p_holm']:.4f}")


def test_stops():
    """門が通らないので、main は何も読まずに止まる。"""
    try:
        report.main()
    except BaseException as e:
        assert not isinstance(e, AssertionError), e
        print("  main は止まる:", str(e).split("\n")[0][:80])
    else:
        raise AssertionError("main が動いた")
    d = arith.DEFAULTS
    assert {k: v for k, v in report.params().items()} == d, "大きい波の既定の値と違う"


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("OK", name, flush=True)
