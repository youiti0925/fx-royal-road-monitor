"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。所有者 M692。王道の検証ではない。
全部の時刻(5 分ごと、買い・売り)の勝ち負けの表から、2022 年だけで傾向を読む。決まりは PREREG_dride108.md。
  python -B research_pdca/v9_maride/code/dride108_read.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/v8_timing116/code"))
import pic_first  # noqa: E402

TAB = ROOT / "research_pdca/v9_maride/tables"
DIRC = ["h1_slope", "h1_diff", "h4_slope", "h4_diff", "d1_slope", "d1_diff", "move30", "move120", "move24h"]
FLAT = ["range30", "range120", "range24h", "atr14_5m", "hour_utc", "weekday", "event_min"]


def load():
    d = pd.read_csv(TAB / "alldata_5m.csv.gz", parse_dates=["time_utc"])
    buy = d.side == "買い"
    spread = (d.entry - d.price_bid).where(buy)
    spread = spread.groupby(d.time_utc).transform("max") * 100
    d = d[(d.cut24 == 0) & (spread <= 5) & d.move24h.notna() & d.to_high24.notna()].copy()
    buy = d.side == "買い"
    sg = np.where(buy, 1.0, -1.0)
    for c in DIRC:
        d["a_" + c] = d[c] * sg
    d["a_pos3d"] = np.where(buy, d.pos3d, 1 - d.pos3d)
    d["wall_ahead"] = np.where(buy, d.to_high24, d.to_low24).astype(float)
    d["wall_behind"] = np.where(buy, d.to_low24, d.to_high24).astype(float)
    up = d.swing12 == "切り上げ"; dn = d.swing12 == "切り下げ"
    d["a_swing"] = np.where((up & buy) | (dn & ~buy), "同じ", np.where(up | dn, "逆", "まちまち"))
    d["month"] = d.time_utc.dt.to_period("M").astype(str)
    return d


def rate(g, s):
    r = g[f"{s}_result"]
    w, l, n = (r == "win").sum(), (r == "loss").sum(), (r == "none").sum()
    return w, l, n, (100 * w / (w + l) if w + l else float("nan"))


def months_over(g, s):
    k = 0; m = 0
    for _, x in g.groupby("month"):
        w, l, _, p = rate(x, s)
        if w + l >= 30:
            m += 1; k += p > 33.3
    return f"{k}/{m}"


def line(name, g):
    out = f"  {name:<34} 行 {len(g):>6}"
    for s in ("s10", "s20"):
        w, l, n, p = rate(g, s)
        out += f" | {s} 勝ち {p:5.1f}% 届かず {n:>5} 月 {months_over(g, s)}"
    return out


def main():
    pic_first.require("dride108_blind")
    pic_first.require("dride108_reveal")
    d = load()
    r = d[(d.time_utc >= "2022-02-11") & (d.time_utc < "2023-01-01")]
    print(f"読む期間 2022-02-11〜2022-12-31。行 {len(r)}(時刻 {r.time_utc.nunique()})。月は「33.3% を超えた月 / 数えた月」")
    print(line("全部", r)); print(line("買い", r[r.side == "買い"])); print(line("売り", r[r.side == "売り"]))
    spreadv = {}
    cols = ["a_" + c for c in DIRC] + ["a_pos3d", "wall_ahead", "wall_behind"] + FLAT
    cuts = {}
    for c in cols:
        print(f"\n[{c}]")
        try:
            q = pd.qcut(r[c], 10, duplicates="drop")
        except ValueError:
            continue
        ps = []
        for iv, g in r.groupby(q, observed=True):
            print(line(f"{iv.left:.2f}〜{iv.right:.2f}", g)); ps.append(rate(g, "s10")[3])
        spreadv[c] = max(ps) - min(ps)
        cuts[c] = pd.qcut(r[c], 3, retbins=True, duplicates="drop")[1]
    print("\n[a_swing]")
    for k, g in r.groupby("a_swing"):
        print(line(k, g))
    top = sorted(spreadv, key=spreadv.get, reverse=True)[:6]
    print("\n1 列で差が大きかった上位 6 列(s10 の一番良い組 − 一番悪い組):", [(c, round(spreadv[c], 1)) for c in top])
    found = []
    for i, a in enumerate(top):
        for b in top[i + 1:]:
            print(f"\n[{a} × {b}]")
            qa = pd.cut(r[a], cuts[a], include_lowest=True); qb = pd.cut(r[b], cuts[b], include_lowest=True)
            for (ia, ib), g in r.groupby([qa, qb], observed=True):
                nm = f"{ia.left:.1f}〜{ia.right:.1f} × {ib.left:.1f}〜{ib.right:.1f}"
                print(line(nm, g))
                for s in ("s10", "s20"):
                    w, l, n, p = rate(g, s); k, m = months_over(g, s).split("/")
                    if len(g) >= 2000 and p >= 40 and int(k) >= 8:
                        found.append((a, b, nm, s, len(g), round(p, 1), f"{k}/{m}"))
    print("\n傾向として書く条件(2,000 行以上・勝ち 40% 以上・8 か月以上)に合う 2 列の組:", found if found else "無い")
    print("(1 列の組で条件に合う物は、上の表の行で 40% 以上かつ月 8 以上の行)")


if __name__ == "__main__":
    main()
