"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride29_stops.csv の全場面について、元の損切りだけ(利確なし)で 1 分足を歩き、1 場面 1 行の伸び幅の表を作る。
合計・勝率などの集計は出さない。
  python3 -B research_pdca/v9_maride/code/dride32_path.py"""
import glob
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
TAB = ROOT / "research_pdca/v9_maride/tables"
END = pd.Timestamp("2024-02-01")
H = pd.Timedelta("1h")
KS = {"1": 1.0, "1.5": 1.5, "2": 2.0, "3": 3.0}
NOTE = ("# EXPERIMENT ONLY / AI-assumed (観測専用). scenes = all rows of dride29_stops.csv. 1m bars late_utc <= t < time_utc+10d "
        "(data <2024-02-01); BUY Bid H/L, SELL Ask H/L; entry=late_price; R=stop_pips_orig; ORIGINAL stop only, no target, stop first "
        "within a bar (the stop bar gives no favourable excursion). stop_utc=stop bar, end_utc=stop bar or last bar. mfe_pips floored at 0 "
        "(mfe_utc blank then). t_kR_hours: first bar with favourable >= k*R. back_after_1R: 1 = after the 1R bar price touched entry "
        "(a stop counts) before 2R; 0 = 2R first (same bar included); neither = life ended with no return and no 2R; blank = no 1R. "
        "Return is checked before 2R inside a bar. mae_before_1R_pips: worst adverse from entry through the 1R bar, floored at 0. "
        "ma60: first clock-aligned Bid 60m bar ending after the 1R bar opens whose close is beyond SMA20 against the trade (BUY below, "
        "SELL above), ending no later than the stop bar/life end; ma60_exit_utc = bar end (blank if stop/life_end first); "
        "ma60_exit_price = that Bid close (else stop level / life-end close); ma60_exit_fill = same but SELL uses Ask close.")


def load():
    parts = []
    for f in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))):
        d = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"])
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.t < END])
    return pd.concat(parts).drop_duplicates("t").set_index("t").sort_index()


def main():
    t = pd.read_csv(TAB / "dride29_stops.csv", comment="#", parse_dates=["time_utc", "late_utc", "out_utc_orig"])
    c = pd.read_csv(TAB / "dride31_columns.csv", comment="#")[["row", "N", "ma60_side_pips", "ma60_slope_pips"]]
    n = len(t)
    t = t.merge(c, on=["row", "N"], how="left", validate="1:1")
    assert len(t) == n and t.ma60_side_pips.notna().all()
    m1 = load()
    h1 = m1.resample("60min").agg({"BidClose": "last", "AskClose": "last"}).dropna()
    h1["sma"] = h1.BidClose.rolling(20).mean()
    out = []
    for q in t.itertuples(index=False):
        sg = 1 if q.side == "BUY" else -1
        life = q.time_utc + pd.Timedelta("10D")
        b = m1[(m1.index >= q.late_utc) & (m1.index < life)]
        e, stop, R = q.late_price, q.stop_price_orig, q.stop_pips_orig
        fav = 100 * sg * ((b.BidHigh if sg > 0 else b.AskLow) - e).to_numpy()
        adv = 100 * sg * (e - (b.BidLow if sg > 0 else b.AskHigh)).to_numpy()
        hit = (b.BidLow <= stop + 1e-9 if sg > 0 else b.AskHigh >= stop - 1e-9).to_numpy()
        s = int(np.argmax(hit)) if hit.any() else None
        live = len(b) if s is None else s  # 損切りの足より前
        end = b.index[-1] if s is None else b.index[s]
        if q.reason_orig == "stop":
            assert s is not None and end == q.out_utc_orig, (q.row, q.N, end, q.out_utc_orig)
        f = fav[:live]
        mfe = max(f.max(), 0) if live else 0
        r = dict(row=q.row, N=q.N, side=q.side, late_utc=q.late_utc, late_price=e, g1=q.g1, stop_pips_orig=R,
                 ma60_side_pips=q.ma60_side_pips, ma60_slope_pips=q.ma60_slope_pips, hit_stop=int(s is not None),
                 stop_utc=end if s is not None else "", end_utc=end, mfe_pips=round(mfe, 1), mfe_R=round(mfe / R, 2),
                 mfe_utc=b.index[int(f.argmax())] if mfe > 0 else "")
        first = {}
        for k, v in KS.items():
            w = np.flatnonzero(f >= v * R - 1e-6)
            first[k] = int(w[0]) if len(w) else None
            r[f"t_{k}R_hours"] = "" if first[k] is None else round((b.index[first[k]] - q.late_utc) / H, 3)
        i = first["1"]
        r["back_after_1R"] = r["mae_before_1R_pips"] = ""
        if i is not None:
            r["mae_before_1R_pips"] = round(max(adv[:i + 1].max(), 0), 1)
            two = first["2"]
            back = np.flatnonzero(adv[i + 1:len(b) if s is None else s + 1] >= -1e-6)
            back = i + 1 + int(back[0]) if len(back) else None
            if two == i:
                r["back_after_1R"] = 0
            elif back is not None and (two is None or back <= two):
                r["back_after_1R"] = 1
            elif two is not None:
                r["back_after_1R"] = 0
            else:
                r["back_after_1R"] = "neither"
        exit_bar = None
        if i is not None:
            limit = b.index[s] if s is not None else life
            limit = min(limit, END)
            x = h1[(h1.index + H > b.index[i]) & (h1.index + H <= limit)]
            x = x[sg * (x.BidClose - x.sma) < 0]
            if len(x):
                exit_bar = x.iloc[0]
        if exit_bar is not None:
            r.update(ma60_exit_utc=exit_bar.name + H, ma60_exit_price=round(exit_bar.BidClose, 3),
                     ma60_exit_fill=round(exit_bar.BidClose if sg > 0 else exit_bar.AskClose, 3), ma60_exit_kind="ma60")
        else:
            bid = stop if s is not None else b.BidClose.iloc[-1]
            fill = stop if s is not None else (b.BidClose if sg > 0 else b.AskClose).iloc[-1]
            r.update(ma60_exit_utc="", ma60_exit_price=round(bid, 5), ma60_exit_fill=round(fill, 5),
                     ma60_exit_kind="stop" if s is not None else "life_end")
        out.append(r)
    o = pd.DataFrame(out)
    path = TAB / "dride32_path.csv"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        o.to_csv(fh, index=False)
    print("rows", len(o), "blank", {k: int((o[k].astype(str) == "").sum()) for k in o if (o[k].astype(str) == "").any()})
    print("back neither", int((o.back_after_1R.astype(str) == "neither").sum()),
          "life beyond data", int((t.time_utc + pd.Timedelta("10D") > END).sum()))


if __name__ == "__main__":
    main()
