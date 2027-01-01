"""実験。観測専用 / READY通知不可 / 売買未使用。手順CB 2: 200 行で、決めた時刻より後の1分足を消して s6 の損切りと t10 の利確を作り直し、step_bp_main と照らす。勝ち負けは計算しない。
python -B step_cb_repro.py part i n / merge"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


SEAL = _load("v7cbseal", HERE / "code/step_cb_seal.py")
WORK = SEAL.SCRATCH / "step_cb"


def sample():
    got, P = SEAL.rows()
    pick = np.sort(np.random.RandomState(20270103).choice(len(P), 200, replace=False))
    return [(P.iloc[k].to_dict(), got[k]["decided_utc"]) for k in pick]


def part(i, n):
    BL = _load("v7cbbl", HERE / "code/step_bl_table.py"); A, A3 = BL.A, BL.A3
    m1, _c, _d = A.load(); src = {name: A.source(name) for name in A.NAMES}
    X = {x.id: (x, G) for name in A.NAMES for X_, G in [src[name]] for x in X_.itertuples(index=False)}
    ba = {k: v for name in A.NAMES for k, v in A3._tables("step_ba", name).items()}
    tri = BL.read_tab("step_bl_tri.csv.gz").set_index("id")
    out = []; todo = sample()[i::n]; t0 = time.time(); done_path = WORK / f"part_{i}_{n}.pkl"
    if done_path.exists(): out = pickle.loads(done_path.read_bytes())
    for r, decided in todo[len(out):]:
        if time.time() - t0 > 55: break
        cut = pd.Timestamp(decided); m2 = m1[m1.t < cut].reset_index(drop=True); d = A.read.prep(A.read.v5.C(m2, cut))
        assert d.end["M5"][-1] <= np.datetime64(cut, "ns")
        sg = 1 if r["side"] == "買い" else -1; o = dict(id=r["id"], 形=r["形"], 線=r["線"], decided_utc=decided)
        if r["形"] == "e2":
            x, G = X[r["id"]]; T = np.datetime64(x.time_utc, "ns")
            rr = next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
            k = int(np.searchsorted(m2.t.values, T - np.timedelta64(1, "m"), "right")) - 1     # 表と同じ: 戻りの足の最後の1分の終値(買いは Ask)
            E = round(float((m2.AskClose if sg > 0 else m2.BidClose).values[k]), 3)
            q = A3.swing_stop(d, T, sg, A3.line_fn(d, T, rr, sg), 2); stop = None if q is None else round(q[1] - sg * BL.PIP, 3)
            tp = BL.targets(d, T, sg, E)["t10"][0]
            o.update(asof=str(T)[:16], E_asof=E, E_ba=float(ba[r["id"]]["entry"]))
        else:
            y = tri.loc[r["id"]]; tf = y.tf; Te = np.datetime64(r["入る時刻_utc"], "ns"); E = float(r["入る値段"]); end = d.end[tf]
            tag = "upper" if sg > 0 else "lower"
            ia, ib = (int(np.searchsorted(end, np.datetime64(y[f"{tag}_{k}_t"], "ns"), "left")) for k in ("a", "b"))
            pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); ln = (ia, pa, ib, (pb - pa) / (ib - ia))
            fn = lambda p: float(BL.at(ln, int(np.searchsorted(d.end[tf], d.end["M5"][p], "left"))))
            q = A3.swing_stop(d, Te, sg, fn, 2); stop = None if q is None else round(q[1] - sg * BL.PIP, 3)
            tp = BL.targets(d, Te, sg, E)["t10"][0]
            alt = BL.targets(d, Te, sg, float(y.c_break_close))["t10"][0]
            o.update(asof=str(Te)[:16], E_asof=E, 抜けた足の終値で選ぶ利確=alt)
        o.update(表_損切り=float(r["損切り"]), 作り直し_損切り=stop, 表_利確=float(r["利確"]), 作り直し_利確=tp)
        o["損切り_同じ"] = int(stop is not None and abs(stop - float(r["損切り"])) < 1e-6)
        o["利確_同じ"] = int(tp is not None and abs(tp - float(r["利確"])) < 1e-6)
        out.append(o); done_path.write_bytes(pickle.dumps(out))
    print("part", i, len(out), "/", len(todo), round(time.time() - t0), "秒")


def merge(n):
    rows = [r for i in range(n) for r in pickle.loads((WORK / f"part_{i}_{n}.pkl").read_bytes())]
    R = pd.DataFrame(rows).sort_values("id"); assert len(R) == 200 and R.id.is_unique
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CB 2: 決めた時刻より後の1分足を消して作り直した損切り(s6)と利確(t10)。勝ち負けは計算していない。\n"
    (TAB / "step_cb_repro.csv").write_text(head + R.to_csv(index=False))
    print("行", len(R), dict(R["形"].value_counts()), "損切り違い", int((R["損切り_同じ"] == 0).sum()), "利確違い", int((R["利確_同じ"] == 0).sum()))
    e = R[R["形"] == "e2"]; print("e2 の値段(戻りの足の終値)の違い", int((abs(e.E_asof - e.E_ba) > 1e-6).sum()))
    c = R[R["形"] == "c"]; print("三角: 抜けた足の終値で選ぶと利確が変わる行", int((abs(pd.to_numeric(c["抜けた足の終値で選ぶ利確"]) - c["表_利確"]) > 1e-6).sum()), "/", len(c))
    print(R[(R["損切り_同じ"] == 0) | (R["利確_同じ"] == 0)].to_string(index=False))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part": part(int(sys.argv[2]), int(sys.argv[3]))
    else: merge(int(sys.argv[2]))
