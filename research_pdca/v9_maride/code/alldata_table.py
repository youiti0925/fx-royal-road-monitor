"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。所有者 M692。数字の決め方は AI の仮。合計・勝率は出さない。
USDJPY の 5 分足の終わり T ごとに、買い・売りの両方で「T の値段で入ったら」の表(2022-02-11〜2024-01-31)。
入る値段:T より前の最後の 1 分足の終値(買いは Ask で入り Bid で出る。売りは Bid で入り Ask で出る)。
s10 / s20:損切り 10・20 pips、利確はその 2 倍。T から時計 24 時間の 1 分足で先に届いた方(win / loss / none)。同じ足は loss。
 min = 届いた足の、T からの分。best / worst = 届いた足まで(none は 24 時間)の一番進んだ・一番逆の pips(逆はマイナス)。
 best24 / worst24 = 損切りに関係なく 24 時間。bars_ahead = その 24 時間にある 1 分足の本数。cut24 = データの終わりで 24 時間に足りない。
列(すべて T より前の足だけ。プラス = 値段が上。向き side では反転しない):
 h1/h4/d1_slope = 閉じた足の 20 本平均が 1 本で動いた pips。h1/h4/d1_diff = 今の Bid − その平均。日足の区切りはニューヨーク 17 時、4 時間足は UTC。
 move30/120/24h・range30/120/24h = 時計の窓の最初の始値からの動きと高値−安値。24h は足が 720 本未満なら空。
 pos3d = 直近 4,320 本(3 営業日)の値幅の中の位置 0〜1。to_high24 / to_low24 = 24h の高値・安値まで。atr14_5m = 5 分足 14 本の TR の平均。
 swing12 = 直近 5 分足 12 本の後半 6 本と前半 6 本で、高値も安値も上なら 切り上げ、両方下なら 切り下げ、ほかは まちまち。
 hour_utc・weekday(0=月)。event_min・event_kind = T 以後の次の発表(news_surprise の events.csv 全種類)まで(dride107 と同じ)。
  python -B research_pdca/v9_maride/code/alldata_table.py"""
import glob
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "research_pdca/v9_maride/tables/alldata_5m.csv.gz"
START, END, PIP = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01"), 0.01
MIN = np.timedelta64(1, "m")


def load():
    parts = []
    for year in (2022, 2023, 2024):
        f = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{year}.csv.gz")
        f.index = pd.to_datetime(f.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(f[f.index < END])  # 2024-02-01 以降はここで捨てる
    m = pd.concat(parts).sort_index()
    return m[~m.index.duplicated()]


def bars(m, key, end):
    g = m.groupby(key)
    b = pd.DataFrame(dict(close=g.BidClose.last()))
    sma = b.close.rolling(20).mean()
    return end(b.index).to_numpy(), sma.to_numpy(), (sma.diff() / PIP).to_numpy()


def events():
    e = pd.read_csv(ROOT / "research_pdca/news_surprise/data/events.csv")
    t = pd.to_datetime(e.date + " " + e.ny_time).dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)
    e = e.assign(utc=t)
    g = e.groupby("utc").kind.agg(lambda s: "+".join(sorted(set(s))))
    return g.index.to_numpy(), g.to_numpy()


def main():
    t0 = time.time()
    m = load()
    idx = m.index.to_numpy()
    bo, bh, bl, bc = (m[c].to_numpy() for c in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
    ah, al, ac = (m[c].to_numpy() for c in ("AskHigh", "AskLow", "AskClose"))

    f5 = m.resample("5min").agg({"BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    prev = f5.BidClose.shift()
    tr = pd.concat([f5.BidHigh - f5.BidLow, (f5.BidHigh - prev).abs(), (f5.BidLow - prev).abs()], axis=1).max(axis=1)
    f5["atr"] = tr.rolling(14).mean() / PIP
    hi_new, hi_old = f5.BidHigh.rolling(6).max(), f5.BidHigh.rolling(6).max().shift(6)
    lo_new, lo_old = f5.BidLow.rolling(6).min(), f5.BidLow.rolling(6).min().shift(6)
    f5["swing"] = np.where((hi_new > hi_old) & (lo_new > lo_old), "切り上げ", np.where((hi_new < hi_old) & (lo_new < lo_old), "切り下げ", "まちまち"))
    f5 = f5[(f5.index >= START) & (f5.index < END)]
    T = (f5.index + pd.Timedelta("5min")).to_numpy()
    n = len(T)
    J = idx.searchsorted(T, side="left")  # [0, J) が T より前
    J24 = idx.searchsorted(T + np.timedelta64(24, "h"), side="left")
    price = bc[J - 1]

    cols = {}
    ny = m.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    htf = dict(
        h1=bars(m, m.index.floor("60min"), lambda k: k + pd.Timedelta("1h")),
        h4=bars(m, m.index.floor("4h"), lambda k: k + pd.Timedelta("4h")),
        d1=bars(m, (ny + pd.Timedelta("7h")).floor("D"),
                lambda k: (k + pd.Timedelta("17h")).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)))
    for name, (ends, sma, slope) in htf.items():
        k = ends.searchsorted(T, side="right") - 1  # T までに閉じた最後の足
        assert (k >= 20).all() and (ends[k] <= T).all()
        cols[f"{name}_slope"] = slope[k].round(2)
        cols[f"{name}_diff"] = ((price - sma[k]) / PIP).round(1)

    for lab, w, need in (("30", np.timedelta64(30, "m"), 1), ("120", np.timedelta64(120, "m"), 1), ("24h", np.timedelta64(24, "h"), 720)):
        I = idx.searchsorted(T - w, side="left")
        move, high, low = (np.full(n, np.nan) for _ in range(3))
        for r in range(n):
            i, j = I[r], J[r]
            if j - i >= need:
                move[r], high[r], low[r] = price[r] - bo[i], bh[i:j].max(), bl[i:j].min()
        cols[f"move{lab}"] = (move / PIP).round(1)
        cols[f"range{lab}"] = ((high - low) / PIP).round(1)
        if lab == "24h":
            cols["to_high24"] = ((high - price) / PIP).round(1)
            cols["to_low24"] = ((price - low) / PIP).round(1)
    top = m.BidHigh.rolling(4320).max().to_numpy()[J - 1]
    bot = m.BidLow.rolling(4320).min().to_numpy()[J - 1]
    cols["pos3d"] = ((price - bot) / (top - bot)).round(3)
    cols["atr14_5m"] = f5.atr.to_numpy().round(2)
    cols["swing12"] = f5.swing.to_numpy()
    Ts = pd.DatetimeIndex(T)
    cols["hour_utc"], cols["weekday"] = Ts.hour.to_numpy(), Ts.weekday.to_numpy()
    et, ek = events()
    e = et.searchsorted(T, side="left")
    has = e < len(et)
    ev = np.where(has, (et[np.minimum(e, len(et) - 1)] - T) / MIN, np.nan)
    cols["event_min"] = pd.array(np.round(ev), dtype="Int64")
    cols["event_kind"] = np.where(has, ek[np.minimum(e, len(et) - 1)], "")

    sides = []
    for side, sg in (("買い", 1), ("売り", -1)):
        entry = (ac if sg > 0 else bc)[J - 1]
        # 進んだ向き・逆の向き(pips に直す前の値段の差)
        fav_src, adv_src = (bh, bl) if sg > 0 else (al, ah)
        out = {f"s{s}_{k}": (np.full(n, "none", dtype=object) if k == "result" else np.full(n, np.nan)) for s in (10, 20) for k in ("result", "min", "best", "worst")}
        best24, worst24 = np.full(n, np.nan), np.full(n, np.nan)
        for r in range(n):
            i, j = J[r], J24[r]
            if j == i:
                continue
            fav = (fav_src[i:j] - entry[r]) * sg / PIP
            adv = (adv_src[i:j] - entry[r]) * sg / PIP
            best24[r], worst24[r] = fav.max(), adv.min()
            for s in (10, 20):
                stop, win = adv <= -s + 1e-6, fav >= 2 * s - 1e-6
                a = stop.argmax() if stop.any() else j - i
                b = win.argmax() if win.any() else j - i
                h = min(a, b)
                if h < j - i:
                    out[f"s{s}_result"][r] = "loss" if a <= b else "win"
                    out[f"s{s}_min"][r] = (idx[i + h] - T[r]) / MIN
                    out[f"s{s}_best"][r], out[f"s{s}_worst"][r] = fav[:h + 1].max(), adv[:h + 1].min()
                else:
                    out[f"s{s}_best"][r], out[f"s{s}_worst"][r] = best24[r], worst24[r]
        t = pd.DataFrame(dict(time_utc=Ts, side=side, price_bid=price, entry=entry))
        for s in (10, 20):
            t[f"s{s}_result"] = out[f"s{s}_result"]
            t[f"s{s}_min"] = pd.array(out[f"s{s}_min"], dtype="Int64")
            t[f"s{s}_best"], t[f"s{s}_worst"] = out[f"s{s}_best"].round(1), out[f"s{s}_worst"].round(1)
        t["best24"], t["worst24"] = best24.round(1), worst24.round(1)
        t["bars_ahead"] = J24 - J
        t["cut24"] = (T + np.timedelta64(24, "h") > idx[-1] + MIN).astype(int)
        for k, v in cols.items():
            t[k] = v
        sides.append(t)
    full = pd.concat(sides).sort_values(["time_utc", "side"], kind="stable").reset_index(drop=True)
    full.to_csv(OUT, index=False, compression=dict(method="gzip", mtime=0))
    print("rows", len(full), "times", n, "from", full.time_utc.iat[0], "to", full.time_utc.iat[-1], "sec", round(time.time() - t0))
    print("columns", len(full.columns), list(full.columns))
    print("empty", {k: int(v) for k, v in full.isna().sum().items() if v and not k.startswith("s")})
    print("bars_ahead 0:", int((full.bars_ahead == 0).sum()), "| <720:", int((full.bars_ahead < 720).sum()), "| cut24:", int(full.cut24.sum()))
    d = m.index.to_series().diff()
    gap = d[(d > pd.Timedelta("3h")) & (m.index >= START)]
    normal = [(t - v).weekday() == 4 and pd.Timedelta("44h") < v < pd.Timedelta("52h") for t, v in gap.items()]
    print("weekend gaps", sum(normal), "| other gaps >3h:")
    for (t, v), w in zip(gap.items(), normal):
        if not w:
            print("  ", t - v, "->", t)
    sm = d[(d > pd.Timedelta("10min")) & (d <= pd.Timedelta("3h")) & (m.index >= START)]
    print("gaps 10min-3h:", len(sm))


if __name__ == "__main__":
    main()
