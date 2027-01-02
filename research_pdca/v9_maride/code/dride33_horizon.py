"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride29_stops.csv の全場面について、入ってから決まった時間が経った所の位置を 1 場面 1 行で出す。合計・勝率は出さない。
  python3 -B research_pdca/v9_maride/code/dride33_horizon.py"""
import glob
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
TAB = ROOT / "research_pdca/v9_maride/tables"
END = pd.Timestamp("2024-02-01")
H = pd.Timedelta("1h")
M = pd.Timedelta("1min")
HOURS = (1, 2, 4, 6, 12, 24)
NOTE = ("# experiment only / AI-assumed (観測専用). scenes = all rows of dride29_stops.csv. entry=late_price at late_utc; "
        "R=stop_pips_orig; original stop only (target NOT applied), stop first within a bar. FXCM 1m, data <2024-02-01, "
        "BUY Bid / SELL Ask. horizon h: 1m bars with late_utc<=label<=late_utc+h (and <time_utc+10d). alive_h=0 (others blank) "
        "if the stop was hit in those bars; all h fields incl. alive_h blank if not hit and late_utc+h reaches 2024-02-01 or time_utc+10d. pl_h_R = sign*(close of last such bar - entry)/R. mfe_h_R / mae_h_R = best favourable / "
        "worst adverse so far in R, floored at 0, mae positive. bars60_for_6 = among clock-aligned 60m bars with label>=late_utc and "
        "label+60m<=late_utc+6h, number whose close moved in the trade direction vs the previous 60m close. side60_6 = "
        "sign*(close - SMA20) in pips of the last 60m bar complete at late_utc+6h.")


def load():
    cols = [s + k for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")]
    parts = []
    for f in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))):
        d = pd.read_csv(f, usecols=["DateTime"] + cols)
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.t < END])
    return pd.concat(parts).drop_duplicates("t").set_index("t").sort_index()


def main():
    t = pd.read_csv(TAB / "dride29_stops.csv", comment="#", parse_dates=["time_utc", "late_utc", "out_utc_orig"])
    m1 = load()
    h1 = {s: m1[s + "Close"].resample("60min").last().dropna() for s in ("Bid", "Ask")}
    out = []
    for q in t.itertuples(index=False):
        sg = 1 if q.side == "BUY" else -1
        s = "Bid" if sg > 0 else "Ask"
        life = q.time_utc + pd.Timedelta("10D")
        e, stop, R = q.late_price, q.stop_price_orig, q.stop_pips_orig
        r = dict(row=q.row, N=q.N, side=q.side, late_utc=q.late_utc, late_price=e, g1=q.g1, stop_pips_orig=R)
        for h in HOURS:
            b = m1[(m1.index >= q.late_utc) & (m1.index <= q.late_utc + h * H)]
            hit = (b.BidLow <= stop + 1e-9) if sg > 0 else (b.AskHigh >= stop - 1e-9)
            past = not hit.any() and q.late_utc + h * H >= min(END, life)  # データ/期限が h より前に終わる
            alive = "" if past else int(not hit.any())
            r[f"alive_{h}"] = alive
            keys = [f"pl_{h}_R", f"mfe_{h}_R", f"mae_{h}_R"]
            r.update(dict.fromkeys(keys, ""))
            if alive:
                fav = b[s + ("High" if sg > 0 else "Low")]
                adv = b[s + ("Low" if sg > 0 else "High")]
                best = fav.max() if sg > 0 else fav.min()
                worst = adv.min() if sg > 0 else adv.max()
                vals = (sg * (b[s + "Close"].iloc[-1] - e), max(sg * (best - e), 0), max(sg * (e - worst), 0))
                r.update({k: round(100 * v / R, 2) + 0.0 for k, v in zip(keys, vals)})
            if h == 6:
                r["bars60_for_6"] = r["side60_6"] = ""
                if alive:
                    c = h1[s]
                    done = c[c.index + H <= q.late_utc + 6 * H]
                    since = (done.index >= q.late_utc)
                    r["bars60_for_6"] = int((sg * done.diff()[since] > 1e-9).sum())
                    r["side60_6"] = round(100 * sg * (done.iloc[-1] - done.iloc[-20:].mean()), 1) + 0.0
        out.append(r)
    path = TAB / "dride33_horizon.csv"
    with open(path, "w", encoding="utf-8") as f:
        f.write(NOTE + "\n")
        pd.DataFrame(out).to_csv(f, index=False)
    d = pd.DataFrame(out)
    print("rows", len(d), "blank alive", {h: d[d[f"alive_{h}"].astype(str) == ""][["row", "N"]].values.tolist() for h in HOURS})


if __name__ == "__main__":
    main()
