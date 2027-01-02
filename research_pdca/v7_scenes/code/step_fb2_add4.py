"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB2: 増えた4行(R0625 R2410 R2444 X5027)の K33・軸・K34・K38・K39・K23 を、add4 の表を待たずに材料から作る。勝ち負けは読まない。
式は step_dw6_add4.py の関数をそのまま呼ぶ。add4 の作業場からは ck.pkl・k36.pkl を読むだけ(写しを自分の作業場に置く。書くのも自分の作業場だけ)。
python -B step_fb2_add4.py k38 | k23 | axes"""
import shutil
import sys
import time
from pathlib import Path
import step_fb_common as C
np, pd = C.np, C.pd
NEW = ["R0625", "R2444", "X5027", "R2410"]
WD = C.WORK.parent / "fb2" / "add4"


def a4():
    A = C.load("fb2a4", "step_dw6_add4.py"); WD.mkdir(parents=True, exist_ok=True)
    for n in ("ck", "k36"):
        if not (WD / f"{n}.pkl").exists(): shutil.copy(A.SCR / "full" / f"{n}.pkl", WD / f"{n}.pkl")
    A.WD = WD
    return A


def k38():
    A = a4(); A.st_k38()


def k23():
    A = a4(); K = C.load("fb2k23", "step_cz_k23.py"); B5, AU = K.mods(); recs = K.scene_rows(B5); d = B5.B.load(); out = {}
    for r in A.rows().to_dict("records"):
        out[r["id"]] = K.one(B5, AU, d, recs[r["id"]], r["入る時刻_utc"][:16], float(r["入る値段"]), 1 if r["向き"] == "買い" else -1)
    A.save("k23my", out); print({i: v["K23_entry"] for i, v in out.items()})


def axes():
    A = a4(); R = A.rows(); ids = list(R.id); ck = A.got("ck"); k36 = A.got("k36"); I, W = A.items_reasons()
    D3 = C.load("fb2d3", "step_dn3_build.py"); d = D3.context(); TF = C.tfs()
    meta = {r["id"]: r for r in R.to_dict("records")}
    X = {}
    X["step_ea_k36"] = A.strs([dict(id=i, 形="e2", 向き=meta[i]["向き"], 入る時刻_utc=meta[i]["入る時刻_utc"], K36_kept=k36[i]["cx"]["K36_kept"], K36_kept_前の表の言葉=ck[i]["K36_before"], **k36[i]["ea"]) for i in ids])
    det = []
    for i in ids:                                              # dn3 が読むのは向き・時刻・場面の足・三つの型の名前だけ
        T = np.datetime64(meta[i]["入る時刻_utc"][:16], "ns"); side = 1 if meta[i]["向き"] == "買い" else -1
        det.append(dict(id=i, 向き=meta[i]["向き"], 入る時刻_utc=meta[i]["入る時刻_utc"], 足_場=TF[i], K38_三つの型=D3.triple(d, T, TF[i], side)["tri_name"]))
    X["step_dl2_detail"] = A.strs(det).fillna("")
    A.axes_tables(X, I, W, R, ck)
    A.save("axes", {k: X[k] for k in ("step_ea_axes", "step_dn3_k33", "step_dn3_k34", "step_dn3_axes", "step_dt_k33")}); A.save("ckA", {i: ck[i]["A"] for i in ids})
    y = X["step_dn3_k33"]; print(y[["id", "足", "K33_main", "型_main", "K33_tri3", "K33_all"]].to_string(index=False))
    print(X["step_dn3_axes"][["id", "ax_pat", "axis_n", "K30", "K29"]].to_string(index=False)); print(X["step_dn3_k34"].to_string())


if __name__ == "__main__":
    t0 = time.time(); {"k38": k38, "k23": k23, "axes": axes}[sys.argv[1]](); print(f"{time.time() - t0:.0f}秒")
