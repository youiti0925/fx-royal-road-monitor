"""実験。観測専用 / READY通知不可 / 売買未使用。手順DW6(K10): 日足・週足の主な線と節目が、入る値段の先 ATR×3 以内なら ×。
今の作り(step_ba2_table K10s_tf: stops.dw_swings の山谷 + 先の最初の 1 円、場面の足の ATR)に、日足 800 本より昔の、終値でまだ越えられていない日足の山谷(step_cy_build.old_daily と同じ決まり)と、
週足 200 本より昔の、週足の終値(と今の週の 5 分足の終値)でまだ越えられていない週足の山谷を足す。K10_日足だけ = 日足の古い壁だけを足した答え。
入る値段・入る時刻で全行。勝ち負けは読まない。
python -B step_dw6_k10.py build [秒] [土台の表] / test"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; HERE = CODE.parent; TAB = HERE / "tables"
OUT = TAB / "step_dw6_k10.csv.gz"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dw6")
NS = lambda s: np.datetime64(str(s)[:16], "ns")
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
EPS = 1e-9


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def setup(base):
    CY = _load("k10cy", "step_cy_build.py")
    M = rd(base)
    tf = pd.concat([rd(f"step_ba_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").tf
    bl = rd("step_bl_tri.csv.gz").set_index("id").tf
    now = rd("step_dw5_cols.csv.gz").set_index("id").K10; tr = rd("step_cx2_trirows5.csv.gz").set_index("id").K10
    return CY, M, tf, bl, now, tr


def old_walls(CY, d, T, sg, E):
    """-> [(値段, 足の番号)] 800本より昔の、まだ越えられていない日足の山谷(入る向きの先)。old_daily と同じ絞り。"""
    n = d.n_at("D", T); P = np.array(sorted(CY.read.pivots(d, "D")[0 if sg > 0 else 1]), int); P = P[P < n - CY.AV.LOOK["D"]]
    px = d.arr["D"][1 if sg > 0 else 2][P]; ok = sg * (px - E) > CY.EPS; P, px = P[ok], px[ok]
    if not len(P): return []
    keep = ~CY.AV.broken_mask(d, "D", T, P, px, sg); P, px = P[keep], px[keep]
    gone = CY.A3.beyond_after(d, T, sg, "D", P, px, d.end["M5"][0]) if len(P) else []
    return [(float(p), int(q)) for p, q, g in zip(px, P, gone) if not g]


def old_weeks(CY, d, T, sg, E):  # K58
    """-> [(値段, 足の番号)] 200本より昔の、まだ越えられていない週足の山谷(入る向きの先)。越えたの決まりは週足の終値(AV.broken_mask)。"""
    n = d.n_at("W", T); P = np.array(sorted(CY.read.pivots(d, "W")[0 if sg > 0 else 1]), int); P = P[P < n - 200]
    px = d.arr["W"][1 if sg > 0 else 2][P]; ok = sg * (px - E) > CY.EPS; P, px = P[ok], px[ok]
    if not len(P): return []
    keep = ~CY.AV.broken_mask(d, "W", T, P, px, sg)
    return [(float(p), int(q)) for p, q in zip(px[keep], P[keep])]


def one(CY, d, r, tf):  # K10
    T = NS(r["入る時刻_utc"]); E = float(r["入る値段"]); sg = 1 if r["向き"] == "買い" else -1
    yen = float(np.floor(E + 1e-9) + 1 if sg > 0 else np.ceil(E - 1e-9) - 1)
    day = lambda t, q: str(d.end[t][q])[:10]
    walls = [(m["px"], m["name"], day(m["tf"], m["q"])) for m in CY.ST.dw_swings(d, T) if sg * (m["px"] - E) > 5e-4] + [(yen, "1円のキリ番", "")]
    old = [(p, "800本より昔の日足の山谷", day("D", q)) for p, q in old_walls(CY, d, T, sg, E) if sg * (p - E) > 5e-4]
    oldw = [(p, "200本より昔の週足の山谷", day("W", q)) for p, q in old_weeks(CY, d, T, sg, E) if sg * (p - E) > 5e-4]
    a = float(d.X["atr"][tf][d.n_at(tf, T) - 1 - d.off.get(tf, 0)])
    near = lambda L: min(L, key=lambda w: (sg * w[0], w[1]))
    w0 = near(walls); wd = near(walls + old); w = near(walls + old + oldw)
    ans = lambda x: "×" if sg * (x[0] - E) <= 3 * a + EPS else "○"
    dist = sg * (w[0] - E)
    return dict(K10_足さない=ans(w0), K10_日足だけ=ans(wd), K10=ans(w), K10_壁=round(w[0], 3), K10_壁の種類=w[1], K10_壁の日付=w[2], K10_距離pips=round(100 * dist, 1), K10_距離ATR=round(dist / a, 2),
                K10_足=tf, K10_ATR_pips=round(100 * a, 2), K10_昔の壁の数=len(old), K10_昔の週足の壁の数=len(oldw), _w=[(p, day_) for p, _s, day_ in oldw],
                K10_理由=f"入る値段 {E:.3f} の先の一番近い壁は {w[1]} {w[0]:.3f}{'(' + w[2] + ')' if w[2] else ''}。{100 * dist:.1f}pips = {tf} の ATR の {dist / a:.2f} 倍(3 倍以内なら ×)")


def build(budget, base="step_dw5_main.csv.gz", out=None):
    t0 = time.time(); CY, M, tf, bl, now, tr = setup(base); d = CY.A.load()[2]; WORK.mkdir(parents=True, exist_ok=True)
    p = WORK / f"k10w_{Path(base).name.split('.')[0]}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in M.to_dict("records"):
        i = r["id"]
        if i in done: continue
        if time.time() - t0 > budget: break
        t = bl[i.replace("_cf", "")] if r["形"] in ("c", "c_cf") else tf[i]
        o = dict(id=i, 形=r["形"], 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"], 入る値段=r["入る値段"])
        o["K10_前"] = tr[i] if r["形"] == "c_cf" and i in tr.index else now.get(i, ""); o.update(one(CY, d, r, t)); done[i] = o
    p.write_bytes(pickle.dumps(done)); print("作った", len(done), "/", len(M))
    if all(i in done for i in M.id):
        X = pd.DataFrame([done[i] for i in M.id]).drop(columns="_w"); X.to_csv(out or OUT, index=False, compression="gzip")
        print("K10", X.K10.value_counts().to_dict(), "前と違う", int((X.K10 != X.K10_前).sum()), X[X.K10 != X.K10_前].groupby(["K10_前", "K10"]).size().to_dict())
        print("昔の壁を足さない作り直しが前の答えと違う", int((X.K10_足さない != X.K10_前).sum()), "昔の壁で変わる", int((X.K10_足さない != X.K10).sum()), "日足だけの答えと違う", int((X.K10_日足だけ != X.K10).sum()))
        g = M.set_index("id").組_合わせ
        for x in X[(X.K10 != X.K10_前)].itertuples(): print(x.id, g[x.id], x.K10_前, "→", x.K10, x.K10_壁, x.K10_壁の日付, x.K10_壁の種類, x.K10_距離pips, x.K10_距離ATR, "日足だけ", x.K10_日足だけ)


def test():
    """後の足を消して 30 行(変わった行を先に選ぶ)。"""
    CY, M, tf, bl, _n, _t = setup("step_dw5_main.csv.gz"); m1 = CY.A.load()[0]; X = rd(OUT.name).set_index("id", drop=False); M = M.set_index("id", drop=False)
    rs = np.random.RandomState(20270160); ch = X[X.K10 != X.K10_前].id.values
    pick = list(rs.choice(ch, min(10, len(ch)), replace=False)); pick += list(rs.choice(X[~X.id.isin(pick)].id.values, 30 - len(pick), replace=False))
    bad = []; n = 0; t0 = time.time()
    for i in pick[int(sys.argv[2]) if len(sys.argv) > 2 else 0:]:
        if time.time() - t0 > 40: break
        r = M.loc[i].to_dict(); T = pd.Timestamp(r["入る時刻_utc"]); d2 = CY.A.read.prep(CY.A.read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
        o = one(CY, d2, r, bl[i.replace("_cf", "")] if r["形"] in ("c", "c_cf") else tf[i])
        if any(str(o[k]) != X.at[i, k] for k in ("K10", "K10_日足だけ", "K10_昔の週足の壁の数", "K10_足さない", "K10_壁", "K10_壁の日付", "K10_距離ATR")): bad.append(i)
        n += 1
    print("後の足を消す試験", n, "行 違う", bad)


if __name__ == "__main__":
    if sys.argv[1] == "build": build(float(sys.argv[2]) if len(sys.argv) > 2 else 40, *sys.argv[3:5])
    else: test()
