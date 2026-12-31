"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 61 回:第 59 回の入り 1 行ずつに、入った後の値段の道すじを決まった時刻ごとに並べる表。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r61_path.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from r53_stops import load, TAB, CUT                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

CHECK = (15, 30, 60, 120, 240, 480)
LATER = (60, 120, 240)          # newext と reentry を出す時刻
MI = pd.Timedelta(minutes=1)
M5 = 5 * MI
KEEP = ("row,N,side,attempt,entry_utc,entry_price,stop_price,stop_pips,target,out_utc,out_price,reason").split(",")
RULE = ("# experiment only / not traded / AI-assumed. One line per entry line of r59_entries.csv. BUY uses Bid, SELL Ask; "
        "pips are in trade direction, no cost subtracted. Checkpoint T = entry_utc + T minutes (clock time, weekends "
        "count); only 1m bars opening before it are used. alive_T=1 if out_utc >= entry_utc+T. pl_T = last 1m close "
        "(blank if not alive). mfe_T/mae_T = best/worst from entry price (mfe>=0, mae<=0) up to T or the exit: on a stop "
        "the exit bar gives mae=-stop_pips and its favourable side is ignored; on a target the exit bar's favourable side "
        "is capped at target. t_first_1R/2R_min = minutes to the end of the first such 1m bar reaching +1R/+2R before "
        "exit. newext_T = minutes at T since the end of the last 1m bar that made a new favourable high/low (T if never "
        "beyond entry price; blank if not alive). reentry_T (alive_T=1 only) = first 5m bar ending after entry_utc+T "
        "whose close is beyond entry_price and every earlier 5m close since entry; utc = bar end, price = close; searched "
        "while bar end <= late_utc+10 days, regardless of the r59 exit, stop or target. Data before 2024-02-01. UTC.\n")


def main():
    m1 = load()
    assert m1.t.max() < CUT
    T = m1.t.values
    one, five = {}, {}
    for sg, px in ((1, "Bid"), (-1, "Ask")):
        one[sg] = tuple(m1[px + c].values for c in ("High", "Low", "Close"))
        five[sg] = m1.set_index("t")[px + "Close"].resample("5min").last().dropna()
    at = lambda ts: int(np.searchsorted(T, np.datetime64(ts)))
    d = pd.read_csv(TAB / "r59_entries.csv", comment="#")
    d = d[d.attempt >= 1]
    rows = []
    for q in d.itertuples(index=False):
        sg = 1 if q.side.lower() == "buy" else -1
        H, L, C = one[sg]
        entry, out = pd.Timestamp(q.entry_utc), pd.Timestamp(q.out_utc)
        ie, j = at(entry), at(out)
        assert pd.Timestamp(T[j]) == out and j >= ie, (q.row, q.N)
        # 入ってから出る足まで:各 1 分足の有利な幅と不利な幅(pips)
        fav = 100 * ((H[ie:j + 1] - q.entry_price) if sg > 0 else (q.entry_price - L[ie:j + 1]))
        adv = 100 * ((L[ie:j + 1] - q.entry_price) if sg > 0 else (q.entry_price - H[ie:j + 1]))
        if q.reason == "stop":
            fav[-1], adv[-1] = 0.0, -q.stop_pips
        elif q.reason == "target":
            fav[-1] = q.target_pips
        best = np.maximum.accumulate(np.maximum(fav, 0))
        worst = np.minimum.accumulate(np.minimum(adv, 0))
        r = {k: getattr(q, k) for k in KEEP}
        for n in (1, 2):
            hit = np.flatnonzero(fav >= n * q.stop_pips - 1e-6)
            r[f"t_first_{n}R_min"] = (int((pd.Timestamp(T[ie + hit[0]]) + MI - entry) / MI) if len(hit) else None)
        for t in CHECK:
            cp = entry + t * MI
            alive = int(out >= cp)
            k = min(at(cp), j + 1) - ie            # 使う足の本数
            r[f"alive_{t}"] = alive
            r[f"pl_{t}"] = round(float(sg * (C[ie + k - 1] - q.entry_price) * 100), 2) if alive and k else None
            r[f"mfe_{t}"] = round(float(best[k - 1]), 2) if k else None
            r[f"mae_{t}"] = round(float(worst[k - 1]), 2) if k else None
            if t in LATER:
                r[f"newext_{t}"] = None
                if alive:
                    new = np.flatnonzero(np.diff(best[:k], prepend=0.0) > 1e-9)
                    last = pd.Timestamp(T[ie + new[-1]]) + MI if len(new) else entry
                    r[f"newext_{t}"] = int((cp - last) / MI)
        c5 = five[sg]
        stop_at = min(pd.Timestamp(q.late_utc) + pd.Timedelta(days=10), CUT)
        c5 = c5[(c5.index >= entry) & (c5.index + M5 <= stop_at)]
        prev = np.maximum.accumulate(np.r_[sg * q.entry_price, sg * c5.values])[:-1]
        fresh = sg * c5.values > prev + 1e-9
        for t in LATER:
            r[f"reentry_utc_{t}"] = r[f"reentry_price_{t}"] = None
            if r[f"alive_{t}"]:
                hit = np.flatnonzero(fresh & (c5.index + M5 > entry + t * MI))
                if len(hit):
                    r[f"reentry_utc_{t}"] = c5.index[hit[0]] + M5
                    r[f"reentry_price_{t}"] = round(float(c5.iloc[hit[0]]), 5)
        rows.append(r)
    cols = KEEP + ["t_first_1R_min", "t_first_2R_min"]
    for t in CHECK:
        cols += [f"{k}_{t}" for k in ("alive", "pl", "mfe", "mae")]
        if t in LATER:
            cols += [f"newext_{t}", f"reentry_utc_{t}", f"reentry_price_{t}"]
    o = pd.DataFrame(rows, columns=cols)
    for c in cols:
        if c.startswith(("t_first", "newext")):
            o[c] = o[c].astype("Int64")
    with open(TAB / "r61_path.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        o.to_csv(fh, index=False)
    print("lines", len(o))


if __name__ == "__main__":
    main()
