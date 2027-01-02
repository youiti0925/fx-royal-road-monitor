"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride29_stops.csv の全場面について「5 分足で勢いを確かめてから入る・5 分足の山谷に損切り・損切り後に 1 回だけ入り直す」
入り方の表を作る。1 回の入り 1 行。合計・勝率は出さない。
  python3 -B research_pdca/v9_maride/code/dride35_entries.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from dride33_horizon import END, load  # noqa: E402

TAB = ROOT / "research_pdca/v9_maride/tables"
M = pd.Timedelta("1min")
FIVE = 5 * M
EPS = 1e-9
NOTE = ("# experiment only / AI-assumed (観測専用). scenes = all rows of dride29_stops.csv. FXCM 1m, data <2024-02-01. "
        "BUY uses Bid / SELL uses Ask (mirror). 5m bars clock-aligned (a bar = any 5m slot with >=1 1m row). search: bars "
        "starting >=late_utc, ending <=late_utc+24h and <time_utc+10d. signal = first bar closing above the highest high of the "
        "previous 12 5m bars; entry = that close, entry_utc = bar end. stop = lowest low of those 12 + signal bar - 1.0 pip. "
        "target = g1; g1 touched in [late_utc, entry_utc) -> no entry (target_before). walk 1m from entry_utc to <time_utc+10d, "
        "stop first then target, fill at level; life_end = last close (also when data ends at 2024-02-01). out_utc = 1m bar "
        "label. attempt 2: only after a stop inside the search window, signal bar starting after the stop bar label. "
        "attempt=0: no entry at all (target_before = g1 touched in the search window before any signal). wait_min from "
        "late_utc. rr = target_pips/stop_pips. mfe_pips: 1m bars before the exit bar for stop (floor 0), = target_pips for "
        "target, all bars for life_end. chase_pips = sign*(entry_price-late_price).")


def sides():
    """-> (1m, {side: 5m bars of the price used by that side})"""
    m1 = load()
    five = {}
    for s in ("Bid", "Ask"):
        five[s] = m1.resample("5min").agg({s + "High": "max", s + "Low": "min", s + "Close": "last"}).dropna()
        five[s].columns = ["High", "Low", "Close"]
        five[s]["top"] = five[s].High.rolling(12).max().shift(1)
        five[s]["bot"] = five[s].Low.rolling(12).min().shift(1)
    return m1, five


def scene(q, m1, five):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    fav, adv = s + ("High" if sg > 0 else "Low"), s + ("Low" if sg > 0 else "High")
    life = q.time_utc + pd.Timedelta("10D")
    last_end = q.late_utc + pd.Timedelta("24h")
    f = five[s]
    base = dict(row=q.row, N=q.N, side=q.side, late_utc=q.late_utc, late_price=q.late_price, target=q.g1)

    def touched(until):
        b = m1[(m1.index >= q.late_utc) & (m1.index < until)][fav]
        return bool((sg * (b - q.g1) >= -EPS).any())

    rows, start = [], q.late_utc
    for attempt in (1, 2):
        w = f[(f.index >= start) & (f.index + FIVE <= last_end) & (f.index + FIVE < life)]
        sig = w[(w.Close > w.top + EPS) if sg > 0 else (w.Close < w.bot - EPS)]
        if sig.empty:
            break
        t0 = sig.index[0]
        entry_t, entry = t0 + FIVE, sig.Close.iloc[0]
        if touched(entry_t):
            break
        i = f.index.get_loc(t0)
        box = f.iloc[i - 12:i + 1]
        stop = box.Low.min() - .01 if sg > 0 else box.High.max() + .01
        b = m1[(m1.index >= entry_t) & (m1.index < life)]
        hs = sg * (b[adv] - stop) <= EPS
        ht = sg * (b[fav] - q.g1) >= -EPS
        hit = b.index[hs | ht]
        if len(hit):
            out_t = hit[0]
            reason = "stop" if hs[out_t] else "target"
            price = stop if reason == "stop" else q.g1
        else:
            out_t, reason, price = b.index[-1], "life_end", b[s + "Close"].iloc[-1]
        stop_pips, target_pips = 100 * sg * (entry - stop), 100 * sg * (q.g1 - entry)
        if reason == "target":
            mfe = target_pips
        else:
            held = b[b.index < out_t] if reason == "stop" else b
            mfe = max((100 * sg * (held[fav] - entry)).max(), 0) if len(held) else 0
        rows.append(dict(base, attempt=attempt, entry_utc=entry_t, entry_price=round(entry, 5),
                         wait_min=int((entry_t - q.late_utc) / M), stop_price=round(stop, 5),
                         stop_pips=round(stop_pips, 1), target_pips=round(target_pips, 1),
                         rr=round(target_pips / stop_pips, 2), out_utc=out_t, out_price=round(price, 5), reason=reason,
                         mfe_pips=round(mfe, 1) + 0.0, chase_pips=round(100 * sg * (entry - q.late_price), 1) + 0.0))
        if reason != "stop":
            break
        start = out_t + M  # 次の合図の足は損切りの分より後に始まる
    if not rows:
        until = min(last_end, life, END)
        rows.append(dict(base, attempt=0, reason="target_before" if touched(until) else "no_signal"))
    return rows


def main():
    t = pd.read_csv(TAB / "dride29_stops.csv", comment="#", parse_dates=["time_utc", "late_utc"])
    m1, five = sides()
    d = pd.DataFrame([r for q in t.itertuples(index=False) for r in scene(q, m1, five)])
    cols = ("row,N,side,late_utc,late_price,target,attempt,entry_utc,entry_price,wait_min,stop_price,stop_pips,target_pips,"
            "rr,out_utc,out_price,reason,mfe_pips,chase_pips").split(",")
    d = d[cols]
    d["wait_min"] = d.wait_min.astype("Int64")
    with open(TAB / "dride35_entries.csv", "w", encoding="utf-8") as f:
        f.write(NOTE + "\n")
        d.to_csv(f, index=False)
    life = t.set_index(["row", "N"]).time_utc + pd.Timedelta("10D")
    cut = sum(r.reason == "life_end" and life[(r.row, r.N)] > END for r in d.itertuples())
    short = sum(r.attempt == 0 and r.late_utc + pd.Timedelta("24h") > END for r in d.itertuples())
    print("scenes", len(t), "lines", len(d), d.groupby(["attempt", "reason"]).size().to_dict())
    print("life_end cut by data end", cut, "| attempt0 with window cut by data end", short)


if __name__ == "__main__":
    main()
