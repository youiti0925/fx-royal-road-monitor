"""両側と印の表の数を、study の表のコードを使わずに数え直す。使い方: python counts.py studyの出力(dw_repair)"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
G = Path(sys.argv[1]); TB = Path(__file__).resolve().parents[2] / "tables"; read = lambda n: pd.read_csv(TB / f"{n}.csv", encoding="utf-8-sig")
T4 = ["SYM", "WEDGE", "FLAT_TOP", "FLAT_BOTTOM"]; NAME = {"三角とウェッジ": T4, "対称の三角": ["SYM"], "ウェッジ": ["WEDGE"], "上が平らな三角": ["FLAT_TOP"], "下が平らな三角": ["FLAT_BOTTOM"], "箱(両方平ら)": ["BOX"], "旗(棒あり)": ["FLAG"], "平行の帯(棒なし)": ["CHANNEL"], "もみ合い(値幅が小さい)": ["SQUEEZE"]}
PAIR = {"大: 4時間→15分": ["H4-M15"], "大: 1時間→15分": ["H1-M15"], "大: 2組を合わせて": ["H4-M15"], "小: 1時間→5分": ["H1-M5"], "小: 15分→5分": ["M15-M5"], "小: 15分→1分": ["M15-M1"], "小: 5分で入る2組を合わせて": ["H1-M5"], "小: 3組を合わせて": ["H1-M5", "M15-M1"]}   # 同じ入る足は1つの組だけ
def get(l, n="base"): return pd.read_pickle(G / f"both/USDJPY_{l}_{n}.pkl")
D = {l: get(l) for l in ("H4-M15", "H1-M15", "H1-M5", "M15-M5", "M15-M1")}
def merged(x):
    n = 0; e = pd.Timestamp(0)
    for a, b in sorted(zip(pd.to_datetime(x.shape_start), pd.to_datetime(x.time))): n += a >= e; e = max(e, b)
    return n
def week(t): t = pd.to_datetime(t) + pd.Timedelta("7h"); d = t.dt.floor("D"); return (d - pd.to_timedelta(d.dt.weekday, unit="D")).nunique()
def sel(f, kinds): return [D[l][D[l].kind.isin(kinds)] for l in PAIR[f]]
bad = {}; seen = {}
def cmp(t, key, a, b): seen[t] = seen.get(t, 0) + 1; ok = (pd.isna(a) and (b == 0 or pd.isna(b))) or abs(float(a) - float(b)) <= 6e-3 * max(1, abs(b) * .02); None if ok else bad.setdefault(t, []).append((key, a, b))
for r in read("both_counts").itertuples():
    x = [y if r.reading == "asis" else y[y.first_plain == 1] for y in sel(r.frame, NAME[r.shape])]; z = pd.concat(x); k = (r.frame, r.shape, r.reading)
    for a, b in ((r.scenes, len(z)), (r.contractions, sum(map(merged, x))), (r.scenes_per_week, len(z) / 177), (r.contractions_per_day, sum(map(merged, x)) / 873), (r.weeks_none, 177 - week(z.time)), (r.scenes_outside_news, (z.news == 0).sum())): cmp("both_counts", k, a, b)
for r in read("both_k27").itertuples():
    z = pd.concat(sel(r.frame, NAME[r.shape])); s = "buy" if "買い" in r.side else "sell"
    for a, b in ((r.scenes, len(z)), (r.buildup, z[f"k27_{s}_buildup"].sum()), (r.same_way, z[f"k27_{s}_same_way"].sum()), (r.three, z[f"k27_{s}_three"].sum())): cmp("both_k27", (r.frame, r.shape, s), a, b)
RD = {"線+売値と買値の差": "spread"}
for r in read("both_readings").itertuples():
    z = pd.concat(sel(r.frame, NAME[r.shape])); s = "buy" if "買い" in r.side else "sell"; rd = "spread" if "差" in r.trigger else "atr03" if "0.3" in r.trigger else "widest"; st = "opp" if "反対" in r.stop else "mid"
    for a, b in ((r.scenes, len(z)), (r.height_target_rr_2_or_more, (z[f"{rd}_{s}_rr_{st}_height"] >= 2).sum())): cmp("both_readings", (r.frame, r.shape, rd, s, st), a, b)
for r in read("both_size").itertuples():
    z = pd.concat(sel(r.frame, T4)); z = z if r.reading == "asis" else z[z.first_plain == 1]; f = z[["touches_up", "touches_down"]].min(axis=1); c = r.cut; n = float("".join(q for q in c if q.isdigit()) or 0)
    m = len(z) if c == "全部" else (z.width_bars >= n).sum() if "幅" in c else (z.height_atr >= n).sum() if "高さ" in c else (f <= 2).sum() if "以下" in c else (f >= 3).sum(); cmp("both_size", (r.frame, r.reading, c), r.scenes, m)
h = read("both_hours")
for r in h.itertuples(): z = pd.concat([D[l][D[l].kind.isin(T4)] for l in (["H4-M15"] if r.size == "big" else ["H1-M5", "M15-M1"])]); cmp("both_hours", (r.size, r.hour_utc), r.triangle_scenes, (z.hour_utc == r.hour_utc).sum())
for r in read("both_sensitivity").itertuples():
    x = [get(l, r.change) for l in PAIR[r.frame]]; x = [y[y.kind.isin(NAME[r.shape])] for y in x]; cmp("both_sensitivity", (r.change, r.frame, r.shape), r.scenes, sum(map(len, x))); cmp("both_sensitivity", (r.change, r.frame, r.shape), r.contractions, sum(map(merged, x)))
for r in read("both_touches").itertuples():
    x = [y[y.first_plain == 1] for y in sel(r.frame, T4)]; c = r.cut; a, b = ("sep_up", "sep_down") if "端の間" in c and "0.6" in c else ("sep_up_03", "sep_down_03") if "0.3" in c else ("sep_up_to_now", "sep_down_to_now"); x = x if c == "今のまま" else [y[(y[a] >= 2) & (y[b] >= 2)] for y in x]; cmp("both_touches", (r.frame, c), r.scenes, sum(map(len, x))); cmp("both_touches", (r.frame, c), r.contractions, sum(map(merged, x)))
b = read("both_scenes_big"); a = D["H4-M15"]; cmp("both_scenes_big", "行", len(b), len(a)); cmp("both_scenes_big", "重なり", b.duplicated(["time", "kind"]).sum(), 0); cmp("both_scenes_big", "時刻と形", len(set(zip(b.time, b.kind)) ^ set(zip(a.time, a.kind))), 0)
s = read("signs_counts"); p = pd.read_pickle(G / "signs/both.pkl"); print("signs/both.pkl 行", len(p), "同じ場面の重なり", p.assign(l=p.ladder.str.split(">").str[1]).duplicated(["l", "time", "kind", "side"]).sum())
for r in s[s.method == "both_sides"].itertuples():
    kinds = ["SQUEEZE"] if r.shapes == "もみ合い" else T4; z = pd.concat([D[l][D[l].kind.isin(kinds)] for l in (["H4-M15"] if r.size == "big" else ["H1-M5", "M15-M1"])]); sd = "buy" if "買い" in r.group else "sell"
    col = {"k27_buildup": "buildup", "k27_same_way_htf": "same_way", "k27_all_three": "three"}.get(r.sign)
    if r.sign == "全部": cmp("signs_counts both", (r.size, r.shapes, r.sign), r.scenes, len(z))
    elif col and r.value == "yes": cmp("signs_counts both", (r.size, r.group, r.shapes, r.sign), r.scenes, z[f"k27_{sd}_{col}"].sum())
g = s[s.method == "both_sides"]; tot = g[g.sign == "全部"].set_index(["size", "group", "shapes"]).scenes; q = g[g.sign != "全部"].groupby(["size", "group", "shapes", "sign"]).scenes.sum(); print("印ごとの合計が全部と違う", int((q != q.index.map(lambda i: tot[i[:3]])).sum()), "/", len(q))
f = read("signs_distribution"); print("signs_distribution 両側の n", f[f.method == "both_sides"].groupby(["size", "shapes"]).n.unique().to_dict())
for t in seen: print(t, "比べた数", seen[t], "違い", len(bad.get(t, [])), bad.get(t, [])[:3])
