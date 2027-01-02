"""実験。観測専用 / 売買未使用。決め 91 の K23(step_sl_k23)を、設計した AI が別の書き方で照らす。勝ち負けは読まない。
見る物: 場面の線の値段(入る根拠の線)・条件1(4 時間足の山谷で引けるか。1 分足から作る)・条件3(1 円のキリ番まで 20 pips)・条件の数と答えの決まり。
条件2(止まり 3 回)と条件4(抜け 3 回未満)は、別の点検役が作り直す。"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]; TAB = ROOT / "research_pdca/v7_scenes/tables"
rd = lambda n: pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False).set_index("id")
S, M, E = rd("step_sl_k23.csv.gz"), rd("step_dw7_main.csv.gz"), rd("step_ee_line.csv.gz")


def bars4():
    out = []
    for y in (2021, 2022, 2023, 2024):      # 2021 年は 4 時間足の助走だけ(M446)
        x = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1{'_old' if y < 2022 else ''}/USDJPY_m1_{y}.csv.gz"); x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        out.append(x[x.t < "2024-02-01"][["t", "BidOpen", "BidHigh", "BidLow", "BidClose"]])
    x = pd.concat(out).sort_values("t").drop_duplicates("t").reset_index(drop=True)
    ny = x.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")
    k = ny.dt.floor("4h"); x = x[k.groupby(k).transform("size").values >= 5]; k = k[x.index] if k.index.is_unique else k      # 金曜の終わりに 1〜2 分だけ残る足は捨てる
    g = x.groupby(k.values)
    b = pd.DataFrame(dict(h=g.BidHigh.max(), l=g.BidLow.min(), c=g.BidClose.last()))
    loc = (b.index - pd.Timedelta("7h") + pd.Timedelta("4h"))
    b["end"] = pd.DatetimeIndex(loc).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
    return b.reset_index(drop=True)


def main():
    B = bars4(); pc = B.c.shift(); tr = np.maximum(B.h - B.l, np.maximum((B.h - pc).abs(), (B.l - pc).abs())).fillna(B.h - B.l); atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    H, L, end = B.h.values, B.l.values, B.end.values
    hi = np.array([5 <= i < len(H) - 5 and H[i] == H[i - 5:i + 6].max() for i in range(len(H))]); lo = np.array([5 <= i < len(L) - 5 and L[i] == L[i - 5:i + 6].min() for i in range(len(L))])
    bad = dict(線の値段=[], 条件1=[], 条件3=[], 数=[], 答え=[], 斜め=[]); n = 0; near = []
    for i in S.index[S["形"] == "e2"]:
        s = S.loc[i]; T = np.datetime64(M.at[i, "入る時刻_utc"][:16]); kind = E.at[i, "種類"] if i in E.index else "斜め"
        if kind == "斜め":
            if s["場面の線_値段"] != "": bad["斜め"].append(i)
        else:
            n += 1; px = float(E.at[i, "値段1"])
            if abs(px - float(s["場面の線_値段"])) > 0.00051: bad["線の値段"].append((i, px, s["場面の線_値段"]))
            if (abs(px - round(px)) <= 0.2 + 1e-9) != (s["場面の線_条件3"] == "○"): bad["条件3"].append((i, px, s["場面の線_条件3"]))
            if s["場面の線_足"] != "H4":
                m = int(np.searchsorted(end, T, side="right")); a = max(0, m - 600); w = .25 * atr.values[m - 1]
                j = np.arange(a + 5, m - 5); p = np.concatenate([H[j][hi[j]], L[j][lo[j]]]); d = np.abs(p - px).min() if len(p) else 9
                if (d <= w) != (s["場面の線_条件1"] == "○"): bad["条件1"].append((i, round(float(d), 4), round(float(w), 4), s["場面の線_条件1"]))
            c = sum(s[f"場面の線_条件{k}"] == "○" for k in (1, 2, 3, 4))
            if str(c) != s["場面の線_条件数"]: bad["数"].append(i)
        full = s["場面の線_条件数"] == "4"; bands = s["K23_役割の帯_全部"]
        nb = s["役割の帯_近い"] in ("True", "○"); fb = nb and s["役割の帯_条件数"] == "4"
        want = "○" if full or fb else "対象外" if s["場面の線_値段"] == "" and not nb else "×"
        if want != s["K23"]: bad["答え"].append((i, want, s["K23"], s["K23_○の帯の本数"]))
    print("水平・首", n); [print(k, len(v), v[:8]) for k, v in bad.items()]


if __name__ == "__main__": main()
