"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB の3・2・5: K39(首の型の点で骨組みを照らす)、K34(確かめ後の三角に間の深さ1.5ATR)、K38 の型の向きと流れの列。勝ち負けは読まない。
新しい数字は作らない: K39 は step_dr_cols.one(点は neck_points、4分の3以上で○)、K34 は step_dn3_build.double。  python -B step_fb_b.py [k39|k34|k38]"""
import pickle
import sys
import time
import step_fb_common as C
np, pd, read = C.np, C.pd, C.read
OK, NG, NA = C.OK, C.NG, C.NA
UP = {"二つの底", "逆三尊", "三つの底", "上昇三角", "下降ウェッジ", "上昇フラッグ"}
DOWN = {"二つの山", "三尊", "三つの山", "下降三角", "上昇ウェッジ", "下降フラッグ"}
NECK = ("二つの山", "二つの底", "三尊", "逆三尊")
TOPS = ("二つの山", "三尊", "三つの山")


def save(name, obj):
    C.WORK.mkdir(parents=True, exist_ok=True); (C.WORK / f"{name}.pkl").write_bytes(pickle.dumps(obj))


def neck_row(d, r, name, tf):
    """入る時刻に read.necks が読む同じ型を引き直し、DR.neck_points が読める形にする。合わなければ None"""
    T, _s = C.when(r)
    q = read.necks(d, T, tf)["tops" if name in TOPS else "bottoms"]
    if q["name"].split("(")[0] != name: return None
    return dict(id=r["id"], 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"], tf=tf, src="首の型", scene_t=r["入る時刻_utc"][:16], neck=dict(name=name + "の首", a_t=q["a_t"], b_t=q["b_t"], a_px=q["a_px"], b_px=q["b_px"]))


def k39(d, d2, r, k, tf, DR):
    """k = dl2d の行。-> dict"""
    name = k["K38_name"].split("(")[0]
    if name not in NECK: return dict(K39_fb="対象外", why=f"K38 は○だが首の型でない(型={name}、{k['K38_kind']})。線の型の点が作れず照らせない", tf="", match="", points="")
    got = None
    for t in [tf] + [t for t in ("M5", "M15") if t != tf]:
        got = neck_row(d, r, name, t)
        if got: break
    if got is None: return dict(K39_fb="", why=f"調べられない: 入る時刻の5分足・15分足の首の型に {name} が無い", tf="", match="", points="")
    o = DR.one(d, d2, got)
    return dict(K39_fb=o["K39"], why=f"K38 が読んだ首の型({name}、{got['tf']}足)の点を骨組みと照らした。合った点 {o['K39_zz_match']}(4分の3以上で○)" + ("" if got["tf"] == tf else f"。場面の足 {tf} には型が無く {got['tf']} で読んだ"), tf=got["tf"], match=o["K39_zz_match"], points=o["K39_points"])


def run_k39():
    t0 = time.time(); DR = C.load("fbdr", "step_dr_cols.py"); d, d2 = C.DN.load(); TF = C.tfs()
    M = C.main_rows(); K = C.tab("step_dl2d_k38").set_index("id"); p = C.WORK / "k39.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    want = [r for r in M.to_dict("records") if r["id"] in K.index and K.at[r["id"], "K39"] == NA and K.at[r["id"], "K38"] == OK]
    for r in want:
        if r["id"] not in done: done[r["id"]] = k39(d, d2, r, K.loc[r["id"]], TF[r["id"]], DR)
        if time.time() - t0 > 40: break
    save("k39", done); print("K39", len(done), "/", len(want), f"{time.time() - t0:.0f}秒")


def run_k34():
    D3 = C.load("fbd3", "step_dn3_build.py"); d, _ = C.DN.load(); TF = C.tfs(); M = C.main_rows(); CF = C.tab("step_cx2_trirows5").set_index("id").K34.to_dict(); done = {}
    for r in M[M["形"] == "c_cf"].to_dict("records"):
        i = r["id"]; now = CF.get(i, "")
        if now not in (OK, NG): done[i] = dict(K34_fb=now, why="二つの山・底の型でない(間の深さは見ない)", depth=""); continue
        T, s = C.when(r); name = "二つの底" if s > 0 else "二つの山"; q = None; tf = TF[i]
        for t in [tf] + [t for t in ("M5", "M15", "H1") if t != tf]:
            x = D3.double(d, T, t, name) if t != "H1" else None
            if x is None: continue
            same = abs(x["a_px"] - x["b_px"]) <= .5 * x["atr"] + 1e-9
            if same == (now == OK): q = x; tf = t; break
        if q is None: done[i] = dict(K34_fb="", why=f"調べられない: 前の答え {now} に合う{name}が引き直せない(前の答えは残す)", depth=""); continue
        deep = q["depth_atr"] >= 1.5 - 1e-9
        done[i] = dict(K34_fb=OK if deep and now == OK else NG, why=f"{name}({tf}足)。間の振れ {q['depth_atr']:.3f}ATR・{q['depth_pips']:.1f}pips(首 {q['neck_px']:.3f}。1.5ATR 以上で深い)。深さを足す前 {now}", depth=round(q["depth_atr"], 3),
                       tf=tf, a_t=q["a_t"], b_t=q["b_t"], a_px=q["a_px"], b_px=q["b_px"], neck=q["neck_px"])
    save("k34", done); print("K34 確かめ後の三角", len(done))


def run_k38(budget=42):
    t0 = time.time(); d, _ = C.DN.load(); TF = C.tfs(); M = C.main_rows(); p = C.WORK / "k38.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    word = {1: "上", -1: "下", 0: "レンジ"}
    for r in M.to_dict("records"):
        if r["id"] in done: continue
        T, _s = C.when(r); tf = TF[r["id"]]
        done[r["id"]] = dict(場面の足=tf, 流れ_場面の足=word[read.shape(d, T, tf)], 流れ_4時間足=word[read.shape(d, T, "H4")])
        if time.time() - t0 > budget: break
    save("k38", done); print("流れ", len(done), "/", len(M), f"{time.time() - t0:.0f}秒")


if __name__ == "__main__":
    {"k39": run_k39, "k34": run_k34, "k38": run_k38}[sys.argv[1]]()
