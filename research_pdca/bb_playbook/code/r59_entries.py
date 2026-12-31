"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 59 回:5 分足の勢いを確かめてから入り、5 分足の山谷に損切り、損切りなら 1 回だけ入り直す形の表。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r59_entries.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from r53_stops import load, TAB, CUT                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

M5 = pd.Timedelta(minutes=5)
RULE = ("# experiment only / not traded / AI-assumed. Scenes: all rows of r53_stops.csv; life ends signal_utc+10 days. "
        "BUY uses Bid for signal/entry/stop/target/exit, SELL uses Ask (mirror). 5m bars clock-aligned from 1m; search "
        "window = bars starting >= late_utc, ending <= late_utc+24h and before life end. Signal = first bar whose close "
        "is beyond the highest high (sell: lowest low) of the previous 12 existing 5m bars (may predate late_utc; gaps "
        "are skipped). entry = that close, entry_utc = bar end. stop = lowest low (sell: highest high) of those 12 bars "
        "and the signal bar -/+ 1.0 pip. Target from r53. Target touched on 1m from late_utc before entry_utc = no entry. "
        "Exit on 1m from entry_utc before life end, stop first, fills at the level; else life_end at the last close. "
        "Attempt 2 only after a stop with out_utc < late_utc+24h: next signal bar starting after out_utc; max 2. "
        "attempt=0 line = no attempt 1: target_before (target touched before the signal, or within the window when there "
        "is no signal) or no_signal. mfe_pips = best favourable 1m excursion from entry to exit bar (exit bar left out on "
        "a stop). wait_min = entry_utc-late_utc. chase_pips = sign*(entry_price-late_price). No cost subtracted. "
        "Data before 2024-02-01. UTC.\n")
COLS = ("row,N,side,late_utc,late_price,target,attempt,entry_utc,entry_price,wait_min,stop_price,stop_pips,"
        "target_pips,rr,out_utc,out_price,reason,mfe_pips,chase_pips").split(",")


def five(m1, px):
    return m1.set_index("t").resample("5min").agg(
        {f"{px}High": "max", f"{px}Low": "min", f"{px}Close": "last"}).dropna()


def main():
    m1 = load()
    assert m1.t.max() < CUT
    T = m1.t.values
    one, bars = {}, {}
    for sg, px in ((1, "Bid"), (-1, "Ask")):
        one[sg] = tuple(m1[px + c].values for c in ("High", "Low", "Close"))
        f = five(m1, px)
        h, l, c = (f[px + k].values for k in ("High", "Low", "Close"))
        hi = pd.Series(h).rolling(12).max().shift(1).values
        lo = pd.Series(l).rolling(12).min().shift(1).values
        sig = (c > hi) if sg > 0 else (c < lo)
        stop = (np.minimum(lo, l) - .01) if sg > 0 else (np.maximum(hi, h) + .01)
        bars[sg] = (f.index, c, stop, np.flatnonzero(sig))
    at = lambda ts: int(np.searchsorted(T, np.datetime64(ts)))
    s = pd.read_csv(TAB / "r53_stops.csv", comment="#")
    assert len(s) == 99, len(s)
    rows = []
    for q in s.itertuples():
        sg = 1 if q.side.lower() == "buy" else -1
        late, end = pd.Timestamp(q.late_utc), pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)
        stop_search = late + pd.Timedelta(hours=24)
        if end > CUT:
            print("life cut by data end", q.row, q.N, end)
        idx, close, stops, sigs = bars[sg]
        BH, BL, BC = one[sg]
        i0, iend = at(late), at(end)
        base = {k: getattr(q, k) for k in ("row", "N", "side", "late_utc", "late_price", "target")}

        def touched(i1):
            return bool(((BH[i0:i1] >= q.target) if sg > 0 else (BL[i0:i1] <= q.target)).any())

        after = None                                              # 前の損切りの時刻
        for attempt in (1, 2):
            k = next((j for j in sigs[idx[sigs].searchsorted(late):]
                      if (after is None or idx[j] > after) and idx[j] + M5 <= stop_search and idx[j] + M5 < end), None)
            entry = None if k is None else idx[k] + M5
            gone = touched(at(entry) if entry is not None else at(min(stop_search, end)))
            if entry is None or gone:
                if attempt == 1:
                    rows.append(dict(base, attempt=0, reason="target_before" if gone else "no_signal"))
                break
            price, stop = round(float(close[k]), 5), round(float(stops[k]), 5)
            ie = at(entry)
            assert ie < iend, ("no 1m after entry", q.row, entry)
            risk, gain = sg * (price - stop) * 100, sg * (q.target - price) * 100
            assert risk > 0 and gain > 0, ("odd levels", q.row, q.N, risk, gain)
            hs = (BL[ie:iend] <= stop) if sg > 0 else (BH[ie:iend] >= stop)
            ht = (BH[ie:iend] >= q.target) if sg > 0 else (BL[ie:iend] <= q.target)
            hit = np.flatnonzero(hs | ht)
            if len(hit):
                j = ie + hit[0]
                why = "stop" if hs[hit[0]] else "target"
                px = stop if why == "stop" else q.target
            else:
                j, why, px = iend - 1, "life_end", BC[iend - 1]
            z = j if why == "stop" else j + 1
            best = 0.0 if z <= ie else max(0.0, (BH[ie:z].max() - price if sg > 0 else price - BL[ie:z].min()) * 100)
            out = pd.Timestamp(T[j])
            if pd.Timestamp(T[ie]) - entry > M5:
                print("gap after entry", q.row, q.N, attempt, entry, "->", pd.Timestamp(T[ie]))
            rows.append(dict(base, attempt=attempt, entry_utc=entry, entry_price=price,
                             wait_min=int((entry - late).total_seconds() // 60), stop_price=stop,
                             stop_pips=round(float(risk), 2), target_pips=round(float(gain), 2),
                             rr=round(float(gain / risk), 3), out_utc=out, out_price=round(float(px), 5), reason=why,
                             mfe_pips=round(float(best), 2), chase_pips=round(float(sg * (price - q.late_price) * 100), 2)))
            if why != "stop" or out >= stop_search:
                break
            after = out
    with open(TAB / "r59_entries.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        pd.DataFrame(rows, columns=COLS).to_csv(fh, index=False)
    d = pd.DataFrame(rows)
    print("lines", len(d), "scenes", len(d.drop_duplicates(["row", "N"])))
    print(d.groupby(["attempt", "reason"]).size().to_string())


if __name__ == "__main__":
    main()
