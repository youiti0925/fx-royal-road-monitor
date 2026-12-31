"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 57 回:60 分足の最初の折り返しの小さい確認で、近い損切りで入る形の、場面ごとの表。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r57_turn.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from r53_stops import load, TAB, CUT                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

H = pd.Timedelta(hours=1)
RULE = ("# experiment only / not traded / AI-assumed. Scenes: all rows of r53_stops.csv; life ends signal_utc+10 days. "
        "60m bars clock-aligned from Bid; sg=+1 buy/-1 sell. Trigger = first 60m bar completing after late_utc and before "
        "life end whose close is beyond the previous 60m bar's extreme (buy close>prev high; sell close<prev low). 1m "
        "target touch from late_utc before entry (buy Bid high, sell Ask low) = target_first; else no trigger = "
        "no_trigger. entry_utc = trigger completion; entry_price = first 1m open at/after it (buy Ask, sell Bid). Stop = "
        "buy: lowest Bid low of 1m bars in the 6h before entry_utc - 2 pips; sell: highest Ask high + 2 pips. Target "
        "unchanged. Exit on 1m bars from the entry bar, stop first (buy Bid, sell Ask), fills at the level; else life_end "
        "at the last close (buy Bid, sell Ask). mfe_pips = best favourable excursion from the entry bar to the exit bar "
        "(exit bar left out on a stop). ma60_side_pips = sg*(trigger close-SMA20 of 60m). chase_pips = "
        "sg*(entry_price-late_price). wait_hours = entry_utc-late_utc. No cost subtracted. Data before 2024-02-01. UTC.\n")
COLS = ("row,N,side,signal_utc,late_utc,late_price,target,entry_utc,entry_price,wait_hours,stop_price,stop_pips,"
        "target_pips,rr,out_utc,out_price,reason,mfe_pips,ma60_side_pips,chase_pips").split(",")


def main():
    m1 = load()
    T = m1.t.values
    BO, BH, BL, BC, AO, AH, AL, AC = (m1[c].values for c in (
        "BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow", "AskClose"))
    h = m1.set_index("t").resample("60min").agg(dict(BidHigh="max", BidLow="min", BidClose="last")).dropna()
    hh, hl, hc = h.BidHigh.values, h.BidLow.values, h.BidClose.values
    side = hc - h.BidClose.rolling(20).mean().values
    done = h.index + H
    at = lambda ts: int(np.searchsorted(T, np.datetime64(ts)))
    s = pd.read_csv(TAB / "r53_stops.csv", comment="#")
    assert len(s) == 99, len(s)
    rows = []
    for q in s.itertuples():
        sg = 1 if q.side.lower() == "buy" else -1
        late, end = pd.Timestamp(q.late_utc), pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)
        i0, iend = at(late), at(end)
        r = {k: getattr(q, k) for k in COLS[:7]}
        if end > CUT:
            print("life cut by data end", q.row, q.N, end)
        first = done.searchsorted(late, side="right")                 # late_utc より後に出来上がる足
        k = next((j for j in range(max(first, 1), len(h)) if done[j] < end
                  and (hc[j] > hh[j - 1] if sg > 0 else hc[j] < hl[j - 1])), None)
        entry = None if k is None else done[k]
        ie = iend if entry is None else at(entry)
        touched = (BH[i0:ie] >= q.target) if sg > 0 else (AL[i0:ie] <= q.target)
        if touched.any() or entry is None or ie >= iend:
            r["reason"] = "target_first" if touched.any() else "no_trigger"
            rows.append(r)
            continue
        a = at(entry - 6 * H)
        assert ie > a, ("empty stop range", q.row)
        price = AO[ie] if sg > 0 else BO[ie]
        stop = round(float(BL[a:ie].min() - .02 if sg > 0 else AH[a:ie].max() + .02), 5)
        risk, gain = sg * (price - stop) * 100, sg * (q.target - price) * 100
        hs = (BL[ie:iend] <= stop) if sg > 0 else (AH[ie:iend] >= stop)
        ht = (BH[ie:iend] >= q.target) if sg > 0 else (AL[ie:iend] <= q.target)
        hit = np.flatnonzero(hs | ht)
        if len(hit):
            j = ie + hit[0]
            why = "stop" if hs[hit[0]] else "target"
            px = stop if why == "stop" else q.target
        else:
            j, why = iend - 1, "life_end"
            px = BC[j] if sg > 0 else AC[j]
        z = j if why == "stop" else j + 1
        best = 0.0 if z <= ie else (BH[ie:z].max() - price if sg > 0 else price - AL[ie:z].min()) * 100
        if pd.Timestamp(T[ie]) - entry > pd.Timedelta(minutes=5):
            print("fill after gap", q.row, q.N, entry, "->", pd.Timestamp(T[ie]))
        if not (risk > 0 and gain > 0):
            print("odd levels", q.row, q.N, side_word(sg), round(float(risk), 2), round(float(gain), 2), why)
        r.update(entry_utc=entry, entry_price=round(float(price), 5), wait_hours=round((entry - late) / H, 2),
                 stop_price=stop, stop_pips=round(float(risk), 2), target_pips=round(float(gain), 2),
                 rr=round(float(gain / risk), 3), out_utc=pd.Timestamp(T[j]), out_price=round(float(px), 5), reason=why,
                 mfe_pips=round(float(best), 2), ma60_side_pips=round(float(sg * side[k] * 100), 2),
                 chase_pips=round(float(sg * (price - q.late_price) * 100), 2))
        rows.append(r)
    with open(TAB / "r57_turn.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        pd.DataFrame(rows, columns=COLS).to_csv(fh, index=False)
    print("rows", len(rows), "entry", sum("entry_utc" in r for r in rows),
          "target_first", sum(r["reason"] == "target_first" for r in rows),
          "no_trigger", sum(r["reason"] == "no_trigger" for r in rows))


def side_word(sg):
    return "buy" if sg > 0 else "sell"


if __name__ == "__main__":
    main()
