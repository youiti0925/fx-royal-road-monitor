"""実験。観測専用 / READY通知不可 / 売買未使用。表 step_hn_ways の H1 H3 H5 H6 H8 H9 を、係のコードを読まずに書いた別の計算で照らす(HINT_PLAN の文だけを見て書いた)。勝ち負けは読まない。
python -B check_step_hn_by_designer.py 件数"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[3]; TAB = ROOT / "research_pdca/v7_scenes/tables"
END = pd.Timestamp("2024-02-01")


def load(pair, ask):
    out = []
    for y in (2022, 2023, 2024):
        use = ["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"] + (["AskClose"] if ask else [])
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/{pair}_m1_{y}.csv.gz", usecols=use, nrows=60000 if y == 2024 else None)
        d["DateTime"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); out.append(d[d.DateTime < END])
    d = pd.concat(out).drop_duplicates("DateTime").set_index("DateTime").sort_index(); d.columns = ["o", "h", "l", "c"] + (["a"] if ask else []); return d


def main(n):
    W = pd.read_csv(TAB / "step_hn_ways.csv.gz", comment="#", dtype=str, keep_default_na=False)
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    W = W[W["組_合わせ"] == "主"].sample(n, random_state=304)
    P = {p: load(p, p == "USDJPY") for p in ("USDJPY", "EURUSD", "GBPUSD", "AUDUSD", "EURJPY")}; J = P["USDJPY"]; t = J.index.values
    sp = ((J.a - J.c) * 100); bad = {k: [] for k in ("H1", "H3", "H5", "H6", "H8", "H9")}; seen = {k: 0 for k in bad}; unk = {k: 0 for k in bad}
    for r in W.itertuples():
        T = pd.Timestamp(M.at[r.id, "入る時刻_utc"]); sg = 1 if r.向き == "買い" else -1; k = int(np.searchsorted(t, T.to_datetime64()))   # 始まりが T より前 = T までに閉じた足
        got = {}
        # H1: 15 分の対数の動き。ドルを 0 と置いた時の 5 通貨の値段から、平均を引く
        def at(p, when):
            s = P[p]; q = int(np.searchsorted(s.index.values, when.to_datetime64())) - 1
            return np.log(s.c.values[q]) if q >= 0 and when - s.index[q] <= pd.Timedelta("4min") else np.nan
        mv = {p: at(p, T) - at(p, T - pd.Timedelta("15min")) for p in ("USDJPY", "EURUSD", "GBPUSD", "AUDUSD")}
        v = dict(ドル=0.0, 円=-mv["USDJPY"], ユーロ=mv["EURUSD"], ポンド=mv["GBPUSD"], 豪=mv["AUDUSD"]); m = np.mean(list(v.values()))
        usd, jpy = sg * (v["ドル"] - m), -sg * (v["円"] - m)
        got["H1"] = np.nan if np.isnan(usd + jpy) else "両方" if usd > 0 and jpy > 0 else "ドルだけ" if usd > 0 else "円だけ" if jpy > 0 else "どちらも逆"
        # H3: 同じ時計の 15 分を、さかのぼる 20 日で
        days, D = [], T.normalize()
        for back in range(1, 46):
            a = D - pd.Timedelta(days=back); whole = np.searchsorted(t, [a.to_datetime64(), (a + pd.Timedelta("1D")).to_datetime64()])
            if whole[1] - whole[0] < 600: continue
            e = T - pd.Timedelta(days=back); i0, i1 = np.searchsorted(t, [(e - pd.Timedelta("15min")).to_datetime64(), e.to_datetime64()])
            days.append(sp.values[i0:i1].mean() if i1 > i0 else np.nan)
            if len(days) == 20: break
        w0 = int(np.searchsorted(t, (T - pd.Timedelta("15min")).to_datetime64())); got["H3"] = sp.values[w0:k].mean() / np.nanmedian(days) if k > w0 else np.nan
        # H5 H6: 直前 30 分
        ago = lambda m: int(np.searchsorted(t, (T - pd.Timedelta(minutes=m)).to_datetime64()))          # 時刻で取る(足の無い分があるので本数では取らない)
        y = J.iloc[ago(30):k]; pc = J.c.values[ago(30) - 1:k]; st = np.diff(pc)
        got["H5"] = sg * st.sum() / np.abs(st).sum()
        b = sg * (y.c - y.o).round(3); got["H6"] = b[b > 0].mean() / -b[b < 0].mean() if (b > 0).any() and (b < 0).any() else np.nan
        # H8: 直前 1,440 本の終値が、入る〜利確・入る〜損切り に居た分 ÷ 幅
        E, S, G = (float(M.at[r.id, c]) for c in ("入る値段", "損切り", "利確")); c = J.c.values[k - 1440:k]
        up = ((sg * (c - E) > 1e-6) & (sg * (G - c) >= -1e-6)).sum() / abs(G - E); dn = ((sg * (E - c) >= -1e-6) & (sg * (c - S) >= -1e-6)).sum() / abs(E - S); got["H8"] = up / dn if dn else np.nan
        hl = (J.h - J.l).values; got["H9"] = np.median(hl[ago(15):k]) / np.median(hl[ago(240):k])
        for h, g in got.items():
            w = getattr(r, h)
            if w == "分からない": unk[h] += 1; continue
            seen[h] += 1
            if (g != w) if h == "H1" else not (abs(float(w) - g) <= .02 + .02 * abs(g)): bad[h].append((r.id, w, g if h == "H1" else round(float(g), 3)))
    for h in bad: print(h, "照らした", seen[h], "分からない", unk[h], "違い", len(bad[h]), bad[h][:6])


if __name__ == "__main__":
    main(int(sys.argv[1]))
