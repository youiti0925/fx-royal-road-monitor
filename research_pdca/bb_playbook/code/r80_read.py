"""ボリンジャー r80(実験)。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。決まりは PREREG_r80.md。
全部の時刻の勝ち負けに、バンドの状態の列を 1 列だけ当てて 2022 年で読む。列は重ねない(所有者 M693)。2023 年は開かない。
  python -B research_pdca/bb_playbook/code/r80_read.py
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/v9_maride/code"))
import dride108_read as R  # noqa: E402


def one(g, s):
    """1 度に 1 つだけ持つ。同じ時刻に買いと売りが両方合う時は入らない。"""
    g = g[~g.time_utc.duplicated(keep=False)].sort_values("time_utc")
    t = g.time_utc.values; res = g[f"{s}_result"].values; mo = g.month.values
    mins = np.where(res == "none", 1440, g[f"{s}_min"].values).astype(float)
    free = np.datetime64("2000-01-01"); k = []
    for i in range(len(g)):
        if t[i] >= free:
            k.append(i); free = t[i] + np.timedelta64(int(mins[i]), "m")
    r = pd.DataFrame({"r": res[k], "m": mo[k]}); w = (r.r == "win").sum(); l = (r.r == "loss").sum(); S = 10 if s == "s10" else 20
    mm = [(x.r == "win").sum() / max((x.r != "none").sum(), 1) > 1 / 3 for _, x in r.groupby("m")]
    return dict(n=len(r), w=w, l=l, p=100 * w / max(w + l, 1), net=2 * S * w - S * l - 0.5 * len(r), mon=f"{sum(mm)}/{len(mm)}", ok=sum(mm) / max(len(mm), 1))


def main():
    R.pic_first.require("dride108_blind"); R.pic_first.require("dride108_reveal")
    d = R.load(); d = d[(d.time_utc >= "2022-02-11") & (d.time_utc < "2023-01-01")]
    b = pd.read_csv(ROOT / "research_pdca/bb_playbook/tables/r80_bbcols.csv.gz", parse_dates=["time_utc"])
    n0 = len(d); d = d.merge(b, on="time_utc", how="left", validate="m:1"); assert len(d) == n0 and d.m5_z.notna().all()
    buy = (d.side == "買い").values
    d["a_m5_z"] = np.where(buy, d.m5_z, -d.m5_z); d["a_h1_z"] = np.where(buy, d.h1_z, -d.h1_z)
    d["a_since_same"] = np.where(buy, d.m5_bars_since_up, d.m5_bars_since_dn); d["a_since_opp"] = np.where(buy, d.m5_bars_since_dn, d.m5_bars_since_up)
    d["a_walk_same"] = np.where(buy, d.m5_walk_up, d.m5_walk_dn); d["a_walk_opp"] = np.where(buy, d.m5_walk_dn, d.m5_walk_up)
    print(f"2022-02-11〜2022-12-31。行 {n0}。1 列ずつ。a_ は向きにそろえた(+ が進む向き)。1 度に 1 つ・費用 0.5 引き後の pips")
    hits = []; tested = 0
    def show(name, g):
        nonlocal tested
        out = f"  {name:<30} 行 {len(g):>6}"
        for s in ("s10", "s20"):
            _, _, _, p = R.rate(g, s); o = one(g, s); tested += 1
            out += f" | {s} 行 {p:4.1f}% / 1つ {o['n']:>4}回 {o['w']}勝{o['l']}敗 {o['p']:4.1f}% {o['net']:+6.0f} 月{o['mon']}"
            if o["n"] >= 300 and o["p"] >= 38 and o["net"] > 0 and o["ok"] >= 0.6: hits.append((name, s, o))
        print(out)
    bins = {"a_since_same": [-1, 0, 2, 5, 11, 23, 47, 999], "a_since_opp": [-1, 0, 2, 5, 11, 23, 47, 999],
            "a_walk_same": [-1, 0, 1, 2, 4, 7, 99], "a_walk_opp": [-1, 0, 1, 2, 4, 7, 99]}
    for c in ("a_m5_z", "a_h1_z", "m5_width_pips", "m5_width_ratio", "h1_width_ratio", *bins):
        q = pd.cut(d[c], bins[c]) if c in bins else pd.qcut(d[c], 10, duplicates="drop")
        print(c)
        for k, g in d.groupby(q, observed=True):
            if not len(g): continue
            if c.startswith("a_"): show(f"{k}", g)
            else:                                   # 幅は買いと売りで同じ値。1 度に 1 つの形は向きごとに出す
                for sd in ("買い", "売り"): show(f"{k} {sd}", g[g.side == sd])
    print("試した組", tested, "決まりに合った組", len(hits)); [print("  ", h) for h in hits]


if __name__ == "__main__":
    main()
