"""実験。観測専用 / READY通知不可 / 売買未使用。手順EE(3): xD で使う線(抜けた線)の値段。作り方は step_dz2b_cols と同じ(step_dz_cols.Ctx)。勝ち負けは読まない。
value(行, d, j) = 5分足の番号 j の所の線の値段。行は tables/step_ee_line.csv.gz の1行。d は end[足] を持つ物。
  水平: 値段1つ(値段1)。
  斜め: 2点(時刻1・値段1/時刻2・値段2)。時刻は線の足 tf の番号の所。今の番号 = 1本前の5分足が閉じた時までに閉じた tf の本数(step_ba3_table.line_fn と同じ)。
  型: 2点。今の番号 = その5分足を含む tf の足の番号(step_d65_cols.Ctx.tri_fn と同じ)。
python -B step_ee_line.py build [秒] / test"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
CODE = HERE / "code"; TAB = HERE / "tables"
OUT = TAB / "step_ee_line.csv.gz"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ee")
NS = lambda s: np.datetime64(str(s)[:16], "ns")


def value(r, d, j):
    if r["種類"] == "水平": return float(r["値段1"])
    end = d.end[r["tf"]]; e5 = d.end["M5"]
    k = lambda t: int(np.searchsorted(end, NS(t), "left"))
    if r["種類"] == "型": x = int(np.searchsorted(end, e5[j], "left"))
    else: x = int(np.searchsorted(end, e5[j - 1] if j > 0 else e5[0] - np.timedelta64(5, "m"), "right"))
    p1, p2, k1, k2 = float(r["値段1"]), float(r["値段2"]), k(r["時刻1"]), k(r["時刻2"])
    return p1 + (p2 - p1) / (k2 - k1) * (x - k1)


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def row_of(Z, c, L, d, i, form, side):
    """線1本の行。"""
    A3 = Z.D65.A3
    t = lambda tf, k: str(d.end[tf][k])[:16]
    if form in ("c", "c_cf"):
        q = c.bl.loc[i.replace("_cf", "")]; k = "upper" if side == "買い" else "lower"
        return dict(id=i, 種類="型", tf=q.tf, 時刻1=q[f"{k}_a_t"], 値段1=float(q[f"{k}_a_px"]), 時刻2=q[f"{k}_b_t"], 値段2=float(q[f"{k}_b_px"]))
    T, sd, q = L.L[i]; r = Z.SimpleNamespace(**q); sg = 1 if sd == "買い" else -1
    if r.type != "1": return dict(id=i, 種類="水平", tf="", 時刻1="", 値段1=float(r.line_px), 時刻2="", 値段2="")
    e, _w, ltf = A3.M.row_line(d, NS(T), r, sg); ln = e["ln"]; a, b = int(ln[0]), int(ln[2])
    return dict(id=i, 種類="斜め", tf=ltf, 時刻1=t(ltf, a), 値段1=float(ln[1]), 時刻2=t(ltf, b), 値段2=float(ln[1] + ln[3] * (b - a)))


def setup():
    Z = _load("eez", "step_dz_cols.py"); c = Z.D65.Ctx(); L = Z.Lines(c)
    main = pd.read_csv(TAB / "step_dw5_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return Z, c, L, main


def direct(Z, c, L, i, form, side):
    return c.tri_fn(i.replace("_cf", ""), side == "買い") if form in ("c", "c_cf") else L(i, side)


def build(budget):
    t0 = time.time(); Z, c, L, main = setup(); WORK.mkdir(parents=True, exist_ok=True); p = WORK / "line_rows.pkl"
    done = pickle.loads(p.read_bytes()) if p.exists() else {}
    dz = pd.read_csv(TAB / "step_dz2b_cols.csv.gz", comment="#", usecols=["id", "pre_抜けた線の値段"], dtype=str).set_index("id")["pre_抜けた線の値段"]
    e5 = c.d.end["M5"]
    for r in main.to_dict("records"):
        i = r["id"]
        if i in done: continue
        if time.time() - t0 > budget: break
        o = row_of(Z, c, L, c.d, i, r["形"], r["向き"]); fn = direct(Z, c, L, i, r["形"], r["向き"])
        n = int(np.searchsorted(e5, NS(r["入る時刻_utc"]), "right")); v = value(o, c.d, n - 1)
        o["入る時の値段"] = round(v, 3); o["dz2bと違う"] = int(abs(round(v, 3) - float(dz.loc[i])) > 5e-4)
        o["後の足で元の関数と違う"] = sum(abs(value(o, c.d, j) - fn(j)) > 1e-6 for j in (n - 1, n + 12, n + 300) if j < len(e5))
        done[i] = o
    p.write_bytes(pickle.dumps(done)); print("作った", len(done), "/", len(main))
    if len(done) == len(main):
        X = pd.DataFrame([done[i] for i in main.id])
        X.to_csv(OUT, index=False, compression="gzip")
        print(X.種類.value_counts().to_dict(), "dz2bと違う", int(X["dz2bと違う"].sum()), "元の関数と違う行", int((X["後の足で元の関数と違う"] > 0).sum()))


def test():
    """後の足を消して 30 行: 切った足で線を作り直し、入る時の値段を比べる。"""
    Z, c, L, main = setup(); A = Z.D65.A; m1 = A.load()[0]; X = pd.read_csv(OUT, dtype=str, keep_default_na=False).set_index("id", drop=False)
    rs = np.random.RandomState(20270150); M = main.set_index("id", drop=False)
    slant = X[X.種類 == "斜め"].id.values; pick = list(rs.choice(slant, min(20, len(slant)), replace=False)) + list(rs.choice(X[X.種類 != "斜め"].id.values, 30 - min(20, len(slant)), replace=False))
    full = c.d; bad = []; t0 = time.time(); n_done = 0
    for i in pick[int(sys.argv[2]) if len(sys.argv) > 2 else 0:]:
        if time.time() - t0 > 40: break
        r = M.loc[i]; T = pd.Timestamp(r["入る時刻_utc"]); d2 = A.read.prep(A.read.v5.C(m1[m1.t < T].reset_index(drop=True), T))
        o = row_of(Z, c, L, d2, i, r["形"], r["向き"]); n = int(np.searchsorted(d2.end["M5"], NS(T), "right"))
        if round(value(o, d2, n - 1), 3) != float(X.at[i, "入る時の値段"]): bad.append(i)
        n_done += 1
    assert str(full.end["M5"][-1]) < "2024-02-01T00:06"
    print("後の足を消す試験", n_done, "行", "違う", bad)


if __name__ == "__main__":
    build(float(sys.argv[2]) if len(sys.argv) > 2 else 35) if sys.argv[1] == "build" else test()
