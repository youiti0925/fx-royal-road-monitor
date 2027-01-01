"""実験。観測専用 / READY通知不可 / 売買未使用。確かめ 1(MOMENTUM_EXIT_PLAN の最後と、その直し)。もうけ 0.6 個分以上で止まる印が出た後、先に戻るか。
王道の勝ち負けではない。前の 1 年だけ開く。後の 1 年は --second を付けた時だけ(前の 1 年が合格した時に 1 回)。"""
import glob, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; T = R / "research_pdca/v7_scenes/tables"; half = "後" if "--second" in sys.argv else "前"
L = pd.read_csv(T / "LOOK_STEP_DD_BY_DESIGNER.csv"); assert L.iloc[:, 0].str.contains(r"DD_C\d\d").sum() == 12, "絵 12 枚を先に見る"
if half == "後": assert "合格" in (T / "step_dd_c_first_by_designer.txt").read_text().split("\n")[0].split(":")[1][:2], "前の 1 年が合格していない"
m = []
for f in sorted(glob.glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz"))):
    d = pd.read_csv(f, usecols=["DateTime"] + [p + c for p in ("Bid", "Ask") for c in ("High", "Low", "Close")]); d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m.append(d[(d.t >= "2022-02-01") & (d.t < "2024-02-01")])
m = pd.concat(m).sort_values("t").drop_duplicates("t"); mt = m.t.values.astype("datetime64[ns]"); A = {c: m[c].values for c in m.columns if c not in ("DateTime", "t")}
tr = pd.read_csv(T / "step_cy_trades.csv.gz", comment="#").drop_duplicates("id").set_index("id")
cf = pd.read_csv(T / "step_cx2_tri_confirmed.csv.gz", comment="#").drop_duplicates("id").set_index("id")
if "--cols" in sys.argv: print(list(cf.columns)); print(cf.iloc[0].to_dict()); sys.exit()
def info(i):
    if i.endswith("_cf"):
        r = cf.loc[i[:-3]]; return (1 if str(r["確かめ_向き"]) in ("上", "買い") else -1), float(r["確かめ_入る値段"]), float(r["確かめ_損切り"]), float(r["確かめ_利確"]), r["確かめ_入る時刻"]
    r = tr.loc[i]; return (1 if r["向き"] == "買い" else -1), float(r["入る値段"]), float(r["損切り"]), float(r["利確"]), r["入る時刻_utc"]
def after(sg, e, st, tp, S):
    """隠した時点 S から、上の線と下の線のどちらが先か。-> (結果, 先に戻る五分の見込み, 今のもうけ)"""
    w = abs(e - st); p = "Bid" if sg > 0 else "Ask"; k = int(np.searchsorted(mt, np.datetime64(S, "ns"))); z = int(np.searchsorted(mt, np.datetime64(S, "ns") + np.timedelta64(10, "D")))
    now = sg * A[p + "Close"][k - 1]; up = min(now + w, sg * tp); dn = max(now - w, sg * st)
    hi, lo = (A[p + "High"][k:z], A[p + "Low"][k:z]) if sg > 0 else (-A[p + "Low"][k:z], -A[p + "High"][k:z])
    u, d = hi >= up - 1e-9, lo <= dn + 1e-9; iu = int(np.argmax(u)) if u.any() else 10**9; idn = int(np.argmax(d)) if d.any() else 10**9
    return ("決まらない" if iu == idn == 10**9 else "伸びた" if iu <= idn else "戻った"), (up - now) / ((up - now) + (now - dn)), (now - sg * e) / w
key = pd.read_csv(T / "step_dd_c_key_after.csv", comment="#"); print("期間の書き方", sorted(key.period.unique())); key = key[key.period.astype(str).str.startswith(half)]
o = []
for r in key.itertuples():
    sg, e, st, tp, _ = info(r.id); a, x, pl = after(sg, e, st, tp, r.S); o.append(dict(no=r.no, id=r.id, sg=sg, S=pd.Timestamp(r.S), signs=r.signs, pl=round(pl, 2), pl_key=r.S_pl_R, res=a, exp=x))
o = pd.DataFrame(o); g = o[o.res != "決まらない"]; back = (g.res == "戻った"); ok = back.mean() >= .6 and back.mean() - g.exp.mean() >= .10
print("もうけの違い(係の鍵と私)", (o.pl - o.pl_key).abs().max().round(3))
q = g.sort_values("S"); keep = []; last = {}
for r in q.itertuples():
    if r.sg not in last or r.S - last[r.sg] > pd.Timedelta("60min"): keep.append(r.Index)
    last[r.sg] = r.S
h = g.loc[keep]
txt = [f"{half}の 1 年:{'合格' if ok else '不合格'}", f"場面 {len(o)}(決まらない {len(o) - len(g)})。先に戻った {int(back.sum())}/{len(g)} = {back.mean():.1%}、五分の見込み {g.exp.mean():.1%}", f"同じ動きを 1 つに:{int((h.res == '戻った').sum())}/{len(h)} = {(h.res == '戻った').mean():.1%}、見込み {h.exp.mean():.1%}"]
if half == "前":                                                 # 横に出す相手:印で選ばない、0.6 個分に初めて届いた時点
    seen = set(pd.read_csv(T / "step_dd_blind_key_after.csv", comment="#").id) | set(key.id[:0]); fin = (R / "research_pdca/v7_scenes/FINAL32.md").read_text(); c = []
    for i in list(tr.index[tr["形"] == "e2"]) + [x + "_cf" for x in cf.index[cf["確かめ_2倍以上"] == "○"]]:
        if i in seen or i.replace("_cf", "") in fin: continue
        sg, e, st, tp, t0 = info(i); t0 = np.datetime64(t0, "ns")
        if not t0 < np.datetime64("2023-02-01"): continue
        k = int(np.searchsorted(mt, t0)); z = min(k + 14400, len(mt)); p = "Bid" if sg > 0 else "Ask"; cl = sg * A[p + "Close"][k:z]; hh, ll = (A[p + "High"][k:z], A[p + "Low"][k:z]) if sg > 0 else (-A[p + "Low"][k:z], -A[p + "High"][k:z])
        end = (hh >= sg * tp - 1e-9) | (ll <= sg * st + 1e-9); n = int(np.argmax(end)) if end.any() else len(end)
        five = ((mt[k:z] + np.timedelta64(1, "m")).astype("datetime64[m]").astype(int) % 5 == 0); f = np.flatnonzero(five[:n] & ((cl[:n] - sg * e) / abs(e - st) >= .6))
        if len(f): a, x, pl = after(sg, e, st, tp, mt[k + f[0]] + np.timedelta64(1, "m")); c.append((a, x))
    c = pd.DataFrame(c, columns=["res", "exp"]); c = c[c.res != "決まらない"]; txt.append(f"横の相手(印で選ばず 0.6 個分に初めて届いた時点):先に戻った {int((c.res == '戻った').sum())}/{len(c)} = {(c.res == '戻った').mean():.1%}、見込み {c.exp.mean():.1%}")
txt += ["印ごと(1 場面に 2 つ以上の時は両方に入る)"] + [f"  {s}: 戻った {int((g[g.signs.astype(str).str.contains(s)].res == '戻った').sum())}/{int(g.signs.astype(str).str.contains(s).sum())}" for s in ("s1", "s2", "s3", "s4")]
print("\n".join(txt)); nm = "second" if half == "後" else "first"; (T / f"step_dd_c_{nm}_by_designer.txt").write_text("\n".join(txt) + "\n"); o.to_csv(T / f"step_dd_c_{nm}_by_designer.csv", index=False)
