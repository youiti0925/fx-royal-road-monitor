"""実験。観測専用 / READY通知不可 / 売買未使用。手順DR の確かめ: 入る時刻より後に閉じる足を全部消して作り直し、答えが変わらないか。30 行(首・線の型・三角・型なしを混ぜる)。"""
import importlib.util
from pathlib import Path
import sys
import time
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("drc", "step_dr_cols.py"); T_ = _load("dnt", "step_dn_test.py"); np = C.np


def main():
    d, d2 = C.DN.load(); R = C.rows(); rng = np.random.RandomState(20270105); t0 = time.time(); n = bad = 0; got = {}
    by = {s: [r for r in R if r["src"] == s] for s in ("首の型", "線の型", "三角の行", "型なし")}
    plan = [by[s][i] for s in by for i in rng.permutation(len(by[s]))[:8]]
    plan = [plan[i] for i in rng.permutation(len(plan))][:30]
    for r in plan:
        T = np.datetime64(r["入る時刻_utc"][:16], "ns")
        a = C.one(d, d2, r); b = C.one(T_.cut(d, T), T_.cut(d2, T), r)
        n += 1; bad += a != b; got[r["src"]] = got.get(r["src"], 0) + 1
        if a != b: print("違う", r["id"], [k for k in a if a[k] != b[k]])
        if time.time() - t0 > 45: break
    print("確かめた行", n, "違った行", bad, got)


if __name__ == "__main__":
    main()
