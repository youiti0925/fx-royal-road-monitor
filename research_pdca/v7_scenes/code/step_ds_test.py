"""実験。観測専用 / READY通知不可 / 売買未使用。手順DS の確かめ: 入る時刻より後に閉じる足を全部消して作り直し、答えが変わらないか。30 行(旗3・線の型12・三角の行15。首の型の K38 は手順CK の写しなので対象外)。"""
import importlib.util
from pathlib import Path
import sys
import time
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("dsc", "step_ds_cols.py"); T_ = _load("dnt", "step_dn_test.py"); np = C.np


def main():
    d, d2 = C.DN.load(); R = C.rows(); rng = np.random.RandomState(20270107); t0 = time.time(); n = bad = 0; got = {}
    flags = [r for r in R if r["id"] in ("X1822", "X1824", "X1825")]
    line = [r for r in R if r["src"] != "三角の行" and r["bin"].split("(")[0] not in C.NECK and r["name"] and C.isline(r["name"]) and r not in flags]
    tri = [r for r in R if r["src"] == "三角の行"]
    plan = flags + [line[i] for i in rng.permutation(len(line))[:12]] + [tri[i] for i in rng.permutation(len(tri))[:15]]
    for r in plan:
        T = np.datetime64(r["入る時刻_utc"][:16], "ns"); x, x2 = T_.cut(d, T), T_.cut(d2, T)
        L = lambda z: (lambda q: None if q is None else (q["ok"], q["up_n"], q["dn_n"]))(C.loose(z, r))
        a = (C.k38(d, r), C.DR.one(d, d2, r)["K39_zz_match"], L(d)); b = (C.k38(x, r), C.DR.one(x, x2, r)["K39_zz_match"], L(x))
        n += 1; bad += a != b; got[r["形"]] = got.get(r["形"], 0) + 1
        if a != b: print("違う", r["id"], a, b)
        if time.time() - t0 > 60: break
    print("確かめた行", n, "違った行", bad, got)


if __name__ == "__main__":
    main()
