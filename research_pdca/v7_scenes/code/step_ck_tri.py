"""実験。観測専用 / 売買未使用。手順CK: 三角106行の K09・K47〜K50 を入る時刻で作り直す。先に表の値(前の K33・K36)を再現できるかを数える。勝ち負けは計算しない。
python -B step_ck_tri.py DIR   (結果は DIR/tri.pkl)"""
import importlib.util
import pickle
import sys
import traceback
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("ckb", HERE / "code/step_ck_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
np, pd, rd, OK, NG, NA = B.np, B.pd, B.rd, B.OK, B.NG, B.NA
M3, B2, TB, N2 = B.M3, B.B2, B.TB, B.N2

C = B.context(); B.prepare(C)
rows = rd(B.IN_ROWS).set_index("id"); bn = rd("step_bn_items.csv.gz").set_index("id"); bn2 = rd("step_bn_items2.csv.gz").set_index("id")
tfm = rd("step_bm3_items_tri.csv.gz").set_index("id").tf
k33n = rd("step_cx2_k33tri.csv.gz").set_index("id").K33_tri; k36n = rd("step_cx2_k36.csv.gz").set_index("id").K36_kept
d = C["d"]; res = {}


def run(i, r, pb, k33, k36):
    T_s = r["入る時刻_utc"][:16]; T = np.datetime64(T_s, "ns"); sg = 1 if r["向き"] == "買い" else -1; tf = tfm[i]
    b = bn2.loc[i].to_dict()
    A = {k: r[k] for k in B.ITEMS}; A["K33"] = k33; A["K36"] = k36
    F_ = N2.facts_of(d, T, sg, tf)
    w09 = B._k09(C, {i: F_["facts"]}, dict(id=i, time_utc=T_s, side=r["向き"], K31=NG if A["K31"] == NA else A["K31"]))
    t = {k: b.get(k, "") for k in TB.OTHER}; t["id"] = i
    for k in ("K08", "K15", "K17", "K31", "K33", "K36", "K40", "K42", "K43", "K53"):
        v = A[k]
        t[k] = NG if k in ("K31", "K36") and v == NA else v
    t["K31_why"] = "(別の表の答え)"; t["K53_why"] = "損切り s6"; t["K33_why"] = M3.with_pb(bn.loc[i].get("K33_why", ""), pb, "三角の抜け")
    rk = B2.risk(i, A["K53"], A["K56"], {i: r} if r["倍率"] else {})
    fx = {i: dict(F_, pattern_break=pb, facts=dict(B2.patched(F_["facts"], bn.at[i, "K01_agree"], bn.at[i, "k45_state_verdict"]), risk=rk[:2], k09w=w09, tri=True))}
    R = M3.recompute(pd.DataFrame([t]), fx).iloc[0]
    return dict({k: str(R[k]) for k in ("K47", "K48", "K49", "K50")}, K09=str(w09["K09"])), {k: str(R.get(k + "_why", "")) + " / " + rk[1] for k in ("K47", "K48", "K49", "K50")}


for i, r in rows[rows["形"] == "c"].iterrows():
    r = r.to_dict()
    try:
        old = {pb: run(i, r, pb, r["K33"], r["K36"])[0] for pb in (OK, NG)}
        new, why = run(i, r, OK, k33n[i], k36n[i])
        res[i] = dict(new=new, why=why, old=old, table={k: r[k] for k in ("K09", "K47", "K48", "K49", "K50")})
    except Exception: res[i] = dict(error=traceback.format_exc()[-900:])
(Path(sys.argv[1]) / "tri.pkl").write_bytes(pickle.dumps(res))
bad = [i for i, v in res.items() if "error" in v]
print("失敗", len(bad), res[bad[0]]["error"] if bad else "")
for k in ("K09", "K47", "K48", "K49", "K50"):
    for pb in (OK, NG):
        print(k, "型の抜け=", pb, "表と違う", sum(v["old"][pb][k] != v["table"][k] for v in res.values() if "old" in v), end=" ")
    print("→新しい K33・K36 で変わる", sum(v["new"][k] != v["old"][OK][k] for v in res.values() if "new" in v))
