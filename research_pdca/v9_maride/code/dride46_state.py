"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride44_exits.csv の 128 回それぞれに「その時の状況」の列を足した表を作る。情報だけで、入る・見送るには使わない。
合計・勝ち数・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride46_state.py [行数]   (行数を付けると試し。scratch に書く)"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from dride33_horizon import END, load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)

TAB = Path(__file__).resolve().parents[1] / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d46w")
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
PIP, EPS = .01, 1e-8
M = pd.Timedelta("1min")
AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}

NOTE = """# experiment only / not traded / AI-assumed; information only, not a filter (観測専用). Rows = dride44_exits.csv (128). FXCM 1m < 2024-02-01; BUY = Bid, SELL = Ask. No totals.
# keys: row,N,scene_side,side,rng_rule,entry_utc (UTC). "signed" = + is in the trade direction. R = stop_pips. Before-entry columns use only bars closed at or before entry_utc; bars are clock-aligned UTC.
# h1_sma20_slope_pips: 60m SMA20 now minus 5 bars ago, signed. h1_close_vs_sma20_pips: last closed 60m close minus its SMA20, signed.
# h4_sma20_slope_pips: 4h SMA20 now minus 3 bars ago, signed. d3_pos: entry_price inside high-low of the last 72 trading hours (hour buckets with data, current partial hour included; weekends skipped), 0 = adverse extreme (BUY: low, SELL: high), 1 = other side.
# pre30_move_pips / pre120_move_pips: last 1m close minus last 1m close known 30 / 120 clock minutes earlier, signed. m5_atr14_pips: mean true range of last 14 closed 5m bars. stop_over_atr = stop_pips / m5_atr14_pips.
# m1_last5_range_pips: high-low of last 5 existing 1m bars. hour_utc, weekday: of entry_utc.
# After entry: 1m bars labelled entry_utc .. orig_out_utc (original exit). Minutes = bar end minus entry_utc. Intrabar order unknown: the favourable side of a stop bar is not counted, the adverse side of a target bar is not counted, a target bar's favourable side is capped at the target.
# mfe_r_before_exit: best favourable move from entry_price in R (0 if none). mfe_min: minutes to the first bar with that best (blank if none). mae_r_before_mfe: worst adverse move in R in bars strictly before the best bar (all bars to exit if no favourable move); 0 if none.
# min_to_exit. r_at_5/15/30: 1m close position in R at 5/15/30 minutes after entry (blank if exit bar ended by then).
# reached_1r / reached_2r: yes/no before exit. back_to_entry_after_1r (only if reached_1r): a later bar touched entry_price again before/at exit.
# first_against_min: minutes to first 0.5R adverse (blank if never). after_exit_60_r: orig_reason=stop only; best move in trade direction from entry_price in the 60 minutes after the stop bar, in R, negative = 0.
# orig_reason, real_orig_pips: copied unchanged from dride44_exits.csv."""


def bars(one, dur, at):
    """at までに終わった足だけ。"""
    f = one.resample(dur).agg(AGG).dropna()
    return f[f.index + pd.Timedelta(dur) <= at]


def row(q, data):
    sg = 1 if q.side == "BUY" else -1
    x = data[q.side]
    at, end = pd.Timestamp(q.entry_utc), pd.Timestamp(q.orig_out_utc)
    e, stop, tgt = float(q.entry_price), float(q.stop_price), float(q.target_price)
    R = sg * (e - stop)
    a = x.index.searchsorted(at)
    past = x.iloc[max(a - 60 * 24 * 30, 0):a]
    assert past.index[-1] + M <= at and abs(past.Close.iat[-1] - e) < 2e-5, (q.row, q.N, q.entry_utc)

    def signed(v):
        return round(float(sg * v / PIP), 1) + 0.0

    h1, h4, m5 = bars(past, "60min", at), bars(past, "4h", at), bars(past, "5min", at)
    s1, s4 = h1.Close.rolling(20).mean(), h4.Close.rolling(20).mean()
    hours = past.index.floor("60min")
    d3 = past[hours >= hours.unique()[-72]]
    assert hours.nunique() >= 72
    hi, lo = d3.High.max(), d3.Low.min()
    pc = m5.Close.shift()
    tr = np.maximum(m5.High, pc) - np.minimum(m5.Low, pc)
    atr = float(tr.iloc[-14:].mean() / PIP)

    def move(n):
        old = past.Close[past.index + M <= at - n * M]
        return signed(past.Close.iat[-1] - old.iat[-1])

    five = past.iloc[-5:]
    r = {k: getattr(q, k) for k in KEY}
    r.update(h1_sma20_slope_pips=signed(s1.iat[-1] - s1.iat[-6]), h1_close_vs_sma20_pips=signed(h1.Close.iat[-1] - s1.iat[-1]),
             h4_sma20_slope_pips=signed(s4.iat[-1] - s4.iat[-4]),
             d3_pos=round(float(((e - lo) if sg > 0 else (hi - e)) / (hi - lo)), 3),
             pre30_move_pips=move(30), pre120_move_pips=move(120), m5_atr14_pips=round(atr, 2),
             stop_over_atr=round(float(q.stop_pips) / atr, 2),
             m1_last5_range_pips=round(float((five.High.max() - five.Low.min()) / PIP), 1),
             hour_utc=at.hour, weekday=at.day_name()[:3])

    z = x.index.searchsorted(end, side="right")
    post = x.iloc[a:z]
    assert post.index[-1] == end
    fav = (post.High if sg > 0 else post.Low).to_numpy()
    adv = (post.Low if sg > 0 else post.High).to_numpy()
    up = sg * (fav - e) / R
    dn = -sg * (adv - e) / R
    mins = ((post.index + M - at) / M).to_numpy().astype(int)
    why = q.orig_reason
    # 元の出口と合うことの確かめ
    hit_s = sg * (adv - stop) <= 1e-9
    hit_t = sg * (fav - tgt) >= -1e-9
    first = np.flatnonzero(hit_s | hit_t)
    if why == "stop":
        assert len(first) and first[0] == len(post) - 1 and hit_s[-1], (q.row, q.N, q.entry_utc, why)
        up[-1] = 0.0
        dn[-1] = min(dn[-1], 1.0)
    elif why == "target":
        assert len(first) and first[0] == len(post) - 1 and hit_t[-1] and not hit_s[-1], (q.row, q.N, q.entry_utc, why)
        up[-1] = sg * (tgt - e) / R
        dn[-1] = -np.inf
    else:
        assert why == "life_end" and not len(first), (q.row, q.N, q.entry_utc, why)
    mfe = max(float(up.max()), 0.0)
    best = int(np.argmax(up)) if mfe > 0 else None
    before = dn if best is None else dn[:best]
    mae = max(float(before.max()), 0.0) if len(before) else 0.0
    life = int(mins[-1])
    r.update(mfe_r_before_exit=round(mfe, 2), mfe_min="" if best is None else int(mins[best]),
             mae_r_before_mfe=round(mae, 2), min_to_exit=life)
    for n in (5, 15, 30):
        c = post.Close[post.index + M <= at + n * M]
        r[f"r_at_{n}"] = "" if life <= n or not len(c) else round(float(sg * (c.iat[-1] - e) / R), 2) + 0.0
    one = np.flatnonzero(up >= 1 - EPS)
    r.update(reached_1r="yes" if len(one) else "no", reached_2r="yes" if mfe >= 2 - EPS else "no")
    if len(one):
        r["back_to_entry_after_1r"] = "yes" if (dn[one[0] + 1:] >= -EPS).any() else "no"
    else:
        r["back_to_entry_after_1r"] = ""
    ag = np.flatnonzero(dn >= .5 - EPS)
    r["first_against_min"] = int(mins[ag[0]]) if len(ag) else ""
    r["after_exit_60_r"] = ""
    if why == "stop":
        aft = x[(x.index > end) & (x.index < end + 61 * M)]
        if len(aft):
            best_after = (aft.High.max() if sg > 0 else aft.Low.min())
            r["after_exit_60_r"] = round(max(float(sg * (best_after - e) / R), 0.0), 2)
    r.update(orig_reason=why, real_orig_pips=q.real_orig_pips)
    return r


def main():
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    WORK.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = pd.read_csv(TAB / "dride44_exits.csv", comment="#", dtype=str)
    assert len(d) == 128
    d = d.iloc[:n]
    m1 = load()
    assert m1.index.max() < END
    data = {side: m1[[s + k for k in AGG]].set_axis(list(AGG), axis=1) for side, s in (("BUY", "Bid"), ("SELL", "Ask"))}
    print(f"state: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    rows = []
    for i, q in enumerate(d.itertuples(index=False)):
        rows.append(row(q, data))
        if (i + 1) % 16 == 0 or i + 1 == len(d):
            print(f"state: {i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    path = (WORK if n else TAB) / "dride46_state.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("rows", len(rows), "columns", len(rows[0]), f"{time.time() - t0:.1f}s", path)


if __name__ == "__main__":
    main()
