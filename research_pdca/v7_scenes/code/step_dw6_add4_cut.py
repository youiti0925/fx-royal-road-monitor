"""実験。観測専用 / 売買未使用。手順DW6(add4)の後の足の確かめ(速い版)。勝ち負けは読まない。
step_dw6_add4 の表が答える列だけ(ほかの係の表が答える項目は見ない)を、4 行それぞれ「入る時刻より後の足を全部消して」1 通り作り直して比べる。
python -B step_dw6_add4_cut.py [id ...]"""
import gc
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
H = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location("a4", H / "step_dw6_add4.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
np, pd, rd, NS, OK, NG, NA, UNK = A.np, A.pd, A.rd, A.NS, A.OK, A.NG, A.NA, A.UNK
ITEMS = "K01 K02 K05 K07 K08 K13 K15 K22 K28 K42 K43 K44 K45 K59".split()
say = lambda *a: print(*a, f"{time.time() - T0:.0f}秒", flush=True)


def main(ids):
    full = pickle.loads((A.SCR / "full" / "tables.pkl").read_bytes())
    want = {k: full[t].set_index("id")[c] for k, t, c in [(k, "step_ck_items", k) for k in ITEMS] + [("K10", "step_dw6_k10", "K10"), ("K20", "step_dq2_k20", "K20_need"),
            ("K23", "step_cz_k23", "K23_entry"), ("K36", "step_ea_k36", "K36_turn"), ("足の穴", "step_ee_marks", "足の穴")]}
    B = A._load("a4ckb", "step_ck_build.py"); C = A.light_ck(B); B.prepare(C); say("まとめの準備")
    AU = B.AU; read = AU.read; m1 = AU.S.load(AU.CACHE)[0]
    mbr, mbx, mby = B.IN3.BR.minutes(), B.BX.R.minutes(), B.BY.R.minutes(); say("分足")
    K = A._load("a4k23", "step_cz_k23.py"); B5, AU5 = K.mods(); recs = K.scene_rows(B5)
    E = A._load("a4ea", "step_ea_k36.py"); W = A._load("a4k10", "step_dw6_k10.py"); CY = A._load("k10cy2", "step_cy_build.py")
    Q2 = A._load("a4dq2", "step_dq2_k20.py"); EE = A._load("a4ee", "step_ee_marks.py")
    R = A.rows().set_index("id", drop=False); tfs = pd.concat([rd(f"step_ba_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").tf
    say("部品の読み込み"); bad = []; n = 0
    for i in ids:
        r = R.loc[i].to_dict(); T = pd.Timestamp(r["入る時刻_utc"][:16]); sg = 1 if r["向き"] == "買い" else -1
        m1c = m1[m1.t < T].reset_index(drop=True); c2 = read.v5.C(m1c, T); d = read.prep(c2); assert max(d.end["M5"]) <= np.datetime64(T)
        C["d"] = d; C["c"] = c2; B.F.context.c = c2
        h1, h4 = (B.IN3.BR.bars(mbr[mbr.t < T], tf) for tf in ("H1", "H4")); h4["w"] = B.IN3.BR.wilder(h4); C["BR"] = (h1, h4, None)
        C["B"] = {tf: B.BX.R.bars(mbx[mbx.t < T], tf) for tf in ("M5", "M15", "H1", "H4", "D")}; C["dow"] = {tf: B.BX.dow_series(C["B"][tf], B.BX.WING[tf]) for tf in B.BX.WING}
        C["yB"] = {tf: B.BY.R.bars(mby[mby.t < T], tf) for tf in ("M5", "M15", "H1", "H4", "D")}; C["yP"] = {tf: B.BY.C.pivots(C["yB"][tf], B.BY.C.WING[tf]) for tf in ("H4", "D")}
        say(i, "後の足を消した")
        got, errs, _m, _w = B.all_row(C, i); got = dict(got); say(i, "45項目", "失敗:" + ";".join(errs) if errs else "")
        got["K05"] = B.N1.k02_k05(NS(r["入る時刻_utc"]), r["向き"], float(r["入る値段"]), C["news"])["K05_announced"]
        got["K02"] = full["step_cx2b_cols"].set_index("id").at[i, "K02_fix"] if got["K02"] == full["step_cx2b_cols"].set_index("id").at[i, "K02_old"] else "違う:" + got["K02"]   # K02 は予定の表だけを読む
        got["K23"] = K.one(B5, AU5, d, recs[i], r["入る時刻_utc"][:16], float(r["入る値段"]), sg)["K23_entry"]
        got["K36"] = E.one(d, r["入る時刻_utc"], r["向き"])["K36_turn"]
        got["K10"] = W.one(CY, d, r, tfs[i])["K10"]
        Q2.Q.F_.load = lambda *a, **k: d; Q2.rd = A.wrap(Q2.Q.rd, {"step_cy_trades.csv.gz": A.rows().assign(K20=got["K20"])}); X = Q2.C(); q, _mm = X.cands(i)
        hit = Q2.pick(q, "tf", ("ア", "イ", "両方")) or Q2.pick(q, "tf", ("端の後だけ浅い",)); got["K20"] = NA if not q else NG if hit else OK
        mc = m1[m1.t <= T].copy(); last = mc.index[-1]                # step_ee_marks.test と同じ: 入る足は始値だけ残す
        for s in ("Bid", "Ask"):
            for c in ("High", "Low", "Close"): mc.loc[last, s + c] = mc.at[last, s + "Open"]
        _o, _s, days = EE.at_entry(None, EE.view(EE._load("eeb", "step_bp_cards.py"), mc.reset_index(drop=True), d), r) if False else (None, None, None)
        P = EE._load("eeb", "step_bp_cards.py"); _o, _s, days = EE.at_entry(P, EE.view(P, mc.reset_index(drop=True), d), r); got["足の穴"] = "○" if days else ""
        diff = {k: (want[k][i], got[k]) for k in want if str(want[k][i]) != str(got[k])}
        n += len(want); bad += [(i, diff)] if diff else []
        say(i, "比べた列", len(want), "違い", diff); gc.collect()
    say("済 行", len(ids), "比べた値", n, "違い", bad)
    A.mem("記憶")


if __name__ == "__main__":
    main(sys.argv[1:] or A.NEW)
