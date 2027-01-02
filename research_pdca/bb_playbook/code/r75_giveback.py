"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 75 回:元の出口より前に +1R に届いた回について、戻した深さと、降り方を変えた場合の出口を 1 回ずつ並べる。
合計・勝ち数・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r75_giveback.py [件数(時間の見積り用。表は書かない)]"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r69_cols as K                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

TAB, MI = K.TAB, K.MI
LOG = Path("/tmp/claude-0/s/297670254253/scratchpad/r75w/progress.log")
XS = (0.5, 1.0, 1.5, 2.0)
SS = (30, 60, 120)
EPS = 1e-6
NOTE = "".join("# " + s + "\n" for s in (
    "experiment only / not traded / AI-assumed; information only, not a filter. Rows of r68_all.csv whose best "
    "favourable move before the original exit is >= 1R (same bar walk as r74_state.py). No costs.",
    "BUY uses Bid, SELL Ask; pips = 0.01; R = stop_pips. 1m bars from entry_utc to out_utc. minutes = bar open minus "
    "entry_utc, clock time (weekends and missing bars included). On the original stop bar the favourable side is "
    "ignored; on a target bar the favourable side is the target fill.",
    "row,N,attempt,side,entry_utc = keys. stop_pips, reason, out_price = copied from r68_all.csv (original exit). "
    "orig_out_pips = (out_price - entry) in trade direction. min_to_exit = minutes to the original exit bar.",
    "first_1r_min = minute of the first bar touching +1R. peak_r = best favourable move before the exit. peak_min = "
    "minute of the first bar reaching peak_r.",
    "max_giveback_r_before_peak = largest drop, in R, from the running peak of EARLIER bars (starts at 0 = entry, so "
    "the dip right after entry counts) to a later bar's worst price, over all bars up to and including the final peak "
    "bar (order inside a bar unknown: the dip is taken as coming before that bar's new high).",
    "max_giveback_after_1r_before_peak = the same, only bars after the first +1R bar (blank if the peak bar is the "
    "first +1R bar). This is the number to compare with a trail distance X.",
    "min_r_after_1r_before_peak = lowest position in R (signed, from entry) in bars after the first +1R bar, up to and "
    "including the peak bar (blank if the peak bar is the first +1R bar).",
    "longest_stall_min_before_peak = longest minutes between successive new favourable extremes, from entry (minute 0) "
    "to the final peak. longest_stall_after_1r_before_peak = the same, from the first +1R bar to the final peak.",
    "stall_after_peak_min = min_to_exit - peak_min.",
    "trailX_* (X = 0.5,1.0,1.5,2.0 R): armed from the bar AFTER the first +1R bar. Level = peak of earlier bars - X*R; "
    "if a bar's worst price reaches it, exit at the level (checked before that bar's new high, before the target, and "
    "before the original stop since the level is nearer; a level equal to the original stop is reason=stop). The new "
    "peak of a bar only counts from the next bar. Otherwise the original exit applies.",
    "trailX_out_pips = pips from entry in trade direction, before cost. trailX_reason = trail / stop / target / "
    "life_end. trailX_min = minute of the exit bar. trailX_gap_pips = how far the exit bar's OPEN was already beyond "
    "the trail level (0 if not; blank if reason is not trail). out_pips still assumes a fill at the level.",
    "stallS_* (S = 30,60,120 minutes): after the first +1R bar, exit at the close of the first bar that opens S or "
    "more minutes after the last new favourable extreme and makes no new one itself (reason=stall). The original "
    "stop/target on that same bar or earlier comes first. A new extreme restarts the clock.",
))


def one(c, q):
    sg = 1 if q.side.lower() == "buy" else -1
    px = c.px[sg]
    t, out, e, sp = q.t, pd.Timestamp(q.out_utc), float(q.entry_price), float(q.stop_pips)
    w = px.iloc[c.at(t):c.at(out) + 1]
    assert w.index[0] >= t and w.index[-1] == out, (q.row, q.N)
    mins = ((w.index - t) / MI).values.astype(int)
    r_of = lambda p: sg * (p - e) * 100 / sp
    fav = r_of((w.h if sg > 0 else w.l).values)
    worst = r_of((w.l if sg > 0 else w.h).values)          # signed, R
    opn, close = r_of(w.o.values), r_of(w.c.values)
    fill = r_of(float(q.out_price))
    last = len(w) - 1
    if q.reason == "stop":
        fav[-1], worst[-1] = 0, fill
    elif q.reason == "target":
        fav[-1] = fill
    if fav.max() < 1 - EPS:
        return None
    first = int(np.argmax(fav >= 1 - EPS))
    peak = float(fav.max())
    j = int(np.argmax(fav))
    prev = np.concatenate([[0.0], np.maximum.accumulate(np.maximum(fav, 0))[:-1]])   # 前の足までの山
    drop = np.maximum(prev - worst, 0)
    new = [i for i in range(len(w)) if fav[i] > prev[i] + 1e-9]
    ups = [0] + [int(mins[i]) for i in new if i <= j]
    ups1 = [int(mins[first])] + [int(mins[i]) for i in new if first < i <= j]
    pips = lambda r: round(float(r) * sp, 1)

    r = {k: getattr(q, k) for k in K.KEYS}
    r.update(stop_pips=q.stop_pips, reason=q.reason, out_price=q.out_price, orig_out_pips=pips(fill),
             min_to_exit=int(mins[-1]), first_1r_min=int(mins[first]), peak_r=round(peak, 2), peak_min=int(mins[j]),
             max_giveback_r_before_peak=round(float(drop[:j + 1].max()), 2),
             max_giveback_after_1r_before_peak=round(float(drop[first + 1:j + 1].max()), 2) if j > first else "",
             min_r_after_1r_before_peak=round(float(worst[first + 1:j + 1].min()), 2) if j > first else "",
             longest_stall_min_before_peak=int(np.diff(ups).max()) if len(ups) > 1 else 0,
             longest_stall_after_1r_before_peak=int(np.diff(ups1).max()) if len(ups1) > 1 else 0,
             stall_after_peak_min=int(mins[-1] - mins[j]))

    for x in XS:
        res = (fill, q.reason, int(mins[-1]), "")
        for i in range(first + 1, len(w)):
            level = prev[i] - x
            hit = worst[i] <= level + 1e-9
            if i == last and q.reason == "stop":
                hit = level > fill + 1e-9                      # 損切りより手前の線を先に通る
            if hit:
                res = (level, "trail", int(mins[i]), round(max(pips(level - opn[i]), 0.0), 1))
                break
        k = f"trail{x:.1f}"
        r.update({f"{k}_out_pips": pips(res[0]), f"{k}_reason": res[1], f"{k}_min": res[2], f"{k}_gap_pips": res[3]})

    newset = set(new)
    for s in SS:
        res = (fill, q.reason, int(mins[-1]))
        since = int(mins[first])
        for i in range(first + 1, len(w)):
            if i == last and q.reason in ("stop", "target"):
                break
            if i in newset:
                since = int(mins[i])
            elif mins[i] - since >= s:
                res = (close[i], "stall", int(mins[i]))
                break
        r.update({f"stall{s}_out_pips": pips(res[0]), f"stall{s}_reason": res[1], f"stall{s}_min": res[2]})
    return r


def main():
    t0 = time.time()
    c = K.R.Ctx()
    assert c.T[-1] < np.datetime64("2024-02-01")
    d = pd.read_csv(TAB / "r68_all.csv", comment="#", usecols=K.USE + ["out_utc", "out_price", "reason"])
    d["t"] = pd.to_datetime(d.entry_utc)
    t1 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else len(d)
    rows = [one(c, q) for q in d.head(n).itertuples(index=False)]
    out = pd.DataFrame([x for x in rows if x])
    t2 = time.time()
    if n < len(d):
        msg = f"giveback estimate: load {t1 - t0:.1f}s, {n} rows {t2 - t1:.2f}s -> {len(d)} rows about {(t2 - t1) * len(d) / n:.1f}s"
    else:
        old = pd.read_csv(TAB / "r74_state.csv", comment="#")
        old = old[old.reached_1r == "yes"].merge(out, on=K.KEYS, validate="one_to_one", suffixes=("", "_75"))
        assert len(old) == len(out) == int((pd.read_csv(TAB / "r74_state.csv", comment="#").reached_1r == "yes").sum())
        assert np.allclose(old.mfe_r_before_exit, old.peak_r) and (old.mfe_min == old.peak_min).all()
        with open(TAB / "r75_giveback.csv", "w", encoding="utf-8") as fh:
            fh.write(NOTE)
            out.to_csv(fh, index=False)
        gaps = [out[f"trail{x:.1f}_gap_pips"] for x in XS]
        msg = (f"giveback done {t2 - t0:.1f}s rows {len(out)}; matches r74_state reached_1r/mfe/mfe_min; gap>0 cells "
               f"per X {[int((pd.to_numeric(g, errors='coerce') > 0).sum()) for g in gaps]} max_gap_pips "
               f"{[float(pd.to_numeric(g, errors='coerce').max()) for g in gaps]}")
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(msg + "\n")
    print(msg)


if __name__ == "__main__":
    main()
