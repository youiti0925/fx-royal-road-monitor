"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
降り方を何通りか並べた「出る時刻と値段の表」。合計・勝ち負けは出さない。決まりは全部 AI の仮定。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_ride as R  # noqa: E402

HEADER = (
    "# AI-assumed rules. Rows = dride2_entries.csv rows with ok2x_p4_g1=1 (row = 0-based data row). Entry at row "
    "time/price, stop p4, target g1, life 10 days, R = |entry-p4|. BUY exits on 1m Bid (SELL: 1m Ask, all mirrored); "
    "stop checked before target inside the same bar; stop/target fill at the level; else life_end at last close before "
    "life end (data before 2024-02-01 only). out_utc = open time of that 1m bar. X0 = p4/g1/life. X1/X2 = X0 but after "
    "+1R/+2R touched the stop is the entry price from the next minute (be). X3 = X0 but after +2R touched, exit at the "
    "close of the first 60m bar closing after that whose Bid close is below the Bid 60m SMA20 (SELL: above; signal on "
    "Bid, fill on Ask close) (ma20). X4 = X0 but after +1R touched, stop = max(p4, best high - 2R), updated each minute, "
    "applied from the next (trail). X5 = target entry+2R, stop p4. mfe = best favorable move before the X0 exit (exit "
    "bar excluded on stop; capped at g1 on target).\n")
NAMES = ["x0", "x1", "x2", "x3", "x4", "x5"]


def first(mask):
    w = np.nonzero(mask)[0]
    return int(w[0]) if len(w) else len(mask)


def run(adv, fav, close, sg, entry, p4, rule, rr, target, ma_exit):
    """adv/fav/close = 買いの向きに直した値(符号つき)。-> (足の番号, 値段(符号つき), 理由)"""
    e, p = sg * entry, sg * p4
    n = len(adv)
    stop = np.full(n, p)
    name = np.full(n, "stop", dtype=object)
    if rule in ("x1", "x2"):
        k = first(fav >= e + (1 if rule == "x1" else 2) * rr) + 1
        stop[k:], name[k:] = e, "be"
    if rule == "x4":
        k = first(fav >= e + rr) + 1
        if k < n:
            lv = np.maximum(p, np.maximum.accumulate(fav)[k - 1:-1] - 2 * rr)
            stop[k:] = lv
            name[k:] = np.where(lv > p + 1e-9, "trail", "stop")
    tg = e + 2 * rr if rule == "x5" else sg * target
    hs = adv <= stop + 1e-9
    ht = fav >= tg - 1e-9
    x = first(hs | ht)
    if rule == "x3":
        k = first(fav >= e + 2 * rr)
        later = np.nonzero(ma_exit[k:])[0] if k < n else []
        if len(later) and k + later[0] < x:
            m = k + int(later[0])
            return m, close[m], "ma20"
    if x == n:
        return n - 1, close[n - 1], "life_end"
    return (x, stop[x], name[x]) if hs[x] else (x, tg, "target")


def main():
    df = pd.read_csv(R.OUT / "dride2_entries.csv", comment="#", parse_dates=["time_utc"])
    df = df[df.ok2x_p4_g1 == 1]
    m1 = R.load_m1()
    T = m1.index.values
    col = {c: m1[c].to_numpy() for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose")}
    h = m1.resample("60min").agg({"BidClose": "last"}).dropna()
    diff = h.BidClose - h.BidClose.rolling(20).mean()
    # 60分足の最後の1分足の位置に、その足の「終値 - SMA20」を置く
    last = np.searchsorted(T, (h.index + pd.Timedelta("60min")).values) - 1
    d1 = np.full(len(T), np.nan)
    d1[last] = diff.to_numpy()
    rows = []
    for q in df.itertuples():
        sg = 1 if q.side == "BUY" else -1
        t0 = q.time_utc.to_datetime64()
        end = t0 + np.timedelta64(10, "D")
        i, j = np.searchsorted(T, t0), np.searchsorted(T, end)
        side = "Bid" if sg > 0 else "Ask"
        adv = sg * col[side + ("Low" if sg > 0 else "High")][i:j]
        fav = sg * col[side + ("High" if sg > 0 else "Low")][i:j]
        close = sg * col[side + "Close"][i:j]
        ma_exit = sg * d1[i:j] < 0
        entry, p4, g1 = float(q.entry), float(q.p4), float(q.g1)
        rr = abs(entry - p4)
        out = {k: run(adv, fav, close, sg, entry, p4, k, rr, g1, ma_exit) for k in NAMES}
        x, price, why = out["x0"]
        seen = fav[:x + 1] if why == "life_end" else fav[:x]
        best = max(0.0, (seen.max() if len(seen) else sg * entry) - sg * entry, price - sg * entry if why == "target"
                   else 0.0)
        if why == "target":
            best = min(best, sg * (g1 - entry))
        r = dict(row=q.Index, side=q.side, in_utc=q.time_utc, entry=entry, p4=p4, g1=g1, R_pips=round(100 * rr, 1),
                 long_pull=q.long_pull, mfe_pips=round(100 * best, 1), mfe_R=round(best / rr, 2),
                 life_end_utc=pd.Timestamp(end))
        for k in NAMES:
            x, price, why = out[k]
            r.update({f"{k}_out_utc": pd.Timestamp(T[i + x]), f"{k}_out_price": round(float(sg * price), 3),
                      f"{k}_reason": why})
        rows.append(r)
    t = pd.DataFrame(rows)
    with open(R.OUT / "dride5_exits.csv", "w") as f:
        f.write(HEADER)
        t.to_csv(f, index=False)
    print("rows", len(t), "long_pull", int((t.long_pull == 1).sum()), "life end after data cut",
          int((t.life_end_utc > R.END).sum()))
    for k in NAMES:
        print(k, t[f"{k}_reason"].value_counts().to_dict())
    g = t[(t.long_pull == 1) & (t.mfe_R >= 2) & t.x0_reason.isin(["stop", "life_end"])]
    print("give-back (long_pull)", len(g), g.x0_reason.value_counts().to_dict(), "months",
          g.in_utc.dt.to_period("M").nunique())


if __name__ == "__main__":
    main()
