"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 64 回:第 59 回の入り 1 行ずつに、入った瞬間のチャートの様子を列として足す表(止める条件ではない)。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r64_columns.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from r53_stops import load, TAB, CUT                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

MI = pd.Timedelta(minutes=1)
COLS = ("brk_body_pips,brk_body_vs_avg,brk_over_pips,run_15m_pips,run_60m_pips,rng_60m_pips,rng_240m_pips,"
        "pos_in_240m,m60_sma_side_pips,m60_sma_slope_pips,m60_bandwidth_pips,stop_vs_bandwidth,stop_vs_rng60,"
        "touches_12,hour_utc,minutes_since_prev_entry_same_row").split(",")
RULE = ("# experiment only / not traded / AI-assumed. Columns only, not filters. One line per line of r61_path.csv. "
        "fast_stop=1 if alive_120=0 and reason=stop. Only bars ending at or before entry_utc. BUY Bid, SELL Ask; "
        "signed: positive = trade direction. brk_body = close-open of the 5m bar ending at entry_utc; vs_avg = that / "
        "mean |body| of the previous 24 existing 5m bars; brk_over = its close beyond the high (sell: low) of the "
        "previous 12 existing 5m bars. run_N = last 1m close minus last 1m close ending <= entry-N min. rng_N = 1m "
        "high-low in clock window [entry-N, entry). pos_in_240m: 0..1, 1 = top of range for BUY, bottom for SELL. "
        "m60_*: clock-aligned 60m bars complete by entry_utc; SMA20; slope = SMA20 now minus SMA20 5 bars ago; "
        "bandwidth = 4 x population sd of 20 closes. touches_12 = bars among those 12 with high (sell: low) within "
        "2 pips of the broken extreme (the extreme bar itself counts). minutes_since_prev = since the previous "
        "attempt's entry_utc in the same row. Data before 2024-02-01. UTC.\n")


def frames(m1):
    """-> {sg: (1分足, 5分足, 60分足)}。index は足の始まり。"""
    m = m1.set_index("t")
    out = {}
    for sg, p in ((1, "Bid"), (-1, "Ask")):
        one = m[[p + c for c in ("Open", "High", "Low", "Close")]].set_axis(list("ohlc"), axis=1)
        rs = [one.resample(f"{n}min").agg(dict(o="first", h="max", l="min", c="last")).dropna() for n in (5, 60)]
        out[sg] = (one, *rs)
    return out


def measure(fr, q, sg):
    """入り 1 つ分の列と、破った 12 本の高値(安値)。entry_utc より後に終わる足は使わない。"""
    one, five, hour = fr[sg]
    t = q.t

    def past(f, minutes):
        g = f.iloc[:f.index.searchsorted(t - minutes * MI, side="right")]
        assert len(g) and g.index[-1] + minutes * MI <= t, ("future bar", q.row, q.N, minutes)
        return g

    f1, f5, f60 = past(one, 1), past(five, 5), past(hour, 60)
    brk, prev12, prev24 = f5.iloc[-1], f5.iloc[-13:-1], f5.iloc[-25:-1]
    assert f5.index[-1] == t - 5 * MI and abs(brk.c - q.entry_price) < 1e-4, ("breakout bar", q.row, q.N)
    ext = prev12.h.max() if sg > 0 else prev12.l.min()
    pips = lambda v: round(float(v) * 100, 2)
    body = sg * (brk.c - brk.o)
    r = dict(brk_body_pips=pips(body),
             brk_body_vs_avg=round(float(body / (prev24.c - prev24.o).abs().mean()), 2),
             brk_over_pips=pips(sg * (brk.c - ext)))
    assert r["brk_over_pips"] > 0, ("no break", q.row, q.N)
    for n in (15, 60):
        r[f"run_{n}m_pips"] = pips(sg * (f1.c.iat[-1] - past(f1, 1).c.loc[:t - (n + 1) * MI].iat[-1]))
    for n in (60, 240):
        w = f1[f1.index >= t - n * MI]
        r[f"rng_{n}m_pips"] = pips(w.h.max() - w.l.min())
    lo, hi = w.l.min(), w.h.max()                      # 240 分
    pos = (q.entry_price - lo) / (hi - lo)
    r["pos_in_240m"] = round(float(pos if sg > 0 else 1 - pos), 3)
    c = f60.c
    sma = c.rolling(20).mean()
    r["m60_sma_side_pips"] = pips(sg * (q.entry_price - sma.iat[-1]))
    r["m60_sma_slope_pips"] = pips(sg * (sma.iat[-1] - sma.iat[-6]))
    bw = 4 * c.iloc[-20:].std(ddof=0)
    r["m60_bandwidth_pips"] = pips(bw)
    r["stop_vs_bandwidth"] = round(float(q.stop_pips / (bw * 100)), 3)
    r["stop_vs_rng60"] = round(float(q.stop_pips / r["rng_60m_pips"]), 3)
    near = (prev12.h >= ext - .02 - 1e-9) if sg > 0 else (prev12.l <= ext + .02 + 1e-9)
    r["touches_12"] = int(near.sum())
    r["hour_utc"] = t.hour
    return r, float(ext)


def table():
    m1 = load()
    assert m1.t.max() < CUT
    fr = frames(m1)
    d = pd.read_csv(TAB / "r61_path.csv", comment="#",
                    usecols=["row", "N", "side", "attempt", "entry_utc", "entry_price", "stop_price", "stop_pips",
                             "target", "reason", "alive_120"])
    d["t"] = pd.to_datetime(d.entry_utc)
    when = {(q.row, q.N, q.attempt): q.t for q in d.itertuples()}
    rows = []
    for q in d.itertuples(index=False):
        r, ext = measure(fr, q, 1 if q.side.lower() == "buy" else -1)
        prev = when.get((q.row, q.N, q.attempt - 1))
        assert (prev is None) == (q.attempt == 1), (q.row, q.N)
        r["minutes_since_prev_entry_same_row"] = None if prev is None else int((q.t - prev) / MI)
        key = dict(row=q.row, N=q.N, side=q.side, attempt=q.attempt, entry_utc=q.entry_utc,
                   fast_stop=int(q.alive_120 == 0 and q.reason == "stop"))
        rows.append(dict(key, **r))
    return fr, d, pd.DataFrame(rows), m1


def main():
    o = table()[2]
    o["minutes_since_prev_entry_same_row"] = o["minutes_since_prev_entry_same_row"].astype("Int64")
    o = o[["row", "N", "side", "attempt", "entry_utc", "fast_stop"] + COLS]
    with open(TAB / "r64_columns.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        o.to_csv(fh, index=False)
    print("lines", len(o))
    print("blank cells", o.drop(columns=COLS[-1]).isna().sum().sum())


if __name__ == "__main__":
    main()
