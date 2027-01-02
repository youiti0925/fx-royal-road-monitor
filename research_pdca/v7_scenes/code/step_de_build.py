"""実験。観測専用 / READY通知不可 / 売買未使用。手順DE: 似た波形の 4 つの表し方(骨組み・勢い・足ごとの向き・言葉)を、今の数える表の全行で 1 つの表にする。勝ち負けは読まない。
対象: step_cy_trades の残る行(CY != 落ちた。三角は今の形) + 三角の確かめてから入る形で 2 倍以上の行(id の後ろに _cf。元の番号は 元id)。
決め方は手順 CJ・CO・CQ・CS のまま(式はその道具を呼ぶ)。AI が決めた所(仮): 確かめ後の三角の「抜けた足」= 入る時刻までに閉じた一番新しい三角の足。
python3 -B step_de_build.py build / check / cut"""
import gzip
import importlib.util
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Q = _load("v7deq", HERE / "code/step_cq_build.py"); CS = _load("v7decs", HERE / "code/step_cs_near.py"); CB = _load("v7decb", HERE / "code/step_co_build.py")
np, pd, TAB, NS, A = Q.np, Q.pd, Q.TAB, Q.NS, Q.A
CJ = CB.CJ
TABLE = TAB / "step_de_ways.csv.gz"
SK = ["ok", "note", "unit_pips", "slope_per_h"] + [f"{p}_{k}" for p in "ABCD" for k in ("t", "px", "line_px", "pips", "pos")] + [f"{s}_{k}" for s in ("AB", "BC", "CD") for k in ("size", "angle", "bars")] + ["bottoms"]
TR = ["tf", "start_t", "break_t", "bars", "a_u", "a_o", "b", "c", "e_body", "e_rng", "n_piv", "pivots", "upper_start", "upper_end", "lower_start", "lower_end", "atr_pips"]
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順DE: 4 つの表し方を 1 つにした表。入る時刻までに終わった足だけ。骨組み=sk_(線) と tri_(三角)。勝ち負けは読んでいない。code/step_de_build.py\n"


def targets():
    """-> (main: id を索引にした表, 三角の確かめ後の行の入力)"""
    y = Q.read("step_cy_trades.csv.gz"); y = y[y.CY != "落ちた"]
    base = pd.DataFrame(dict(id=y.id, 元id=y.id, form=y["形"], side=y["向き"], t=y["入る時刻_utc"]))
    base["入り方"] = np.where(base.form == "c", "三角・今の形", "線")
    C = Q.read("step_cx2_tri_confirmed.csv.gz"); C = C[C["確かめ_2倍以上"] == "○"]
    cf = pd.DataFrame(dict(id=C.id + "_cf", 元id=C.id, form="c", side=C["確かめ_向き"].map({"上": "買い", "下": "売り"}), t=C["確かめ_入る時刻"], 入り方="三角・確かめ後"))
    M = pd.concat([base, cf], ignore_index=True).rename(columns=dict(form="形", t="入る時刻_utc"))
    assert M.id.is_unique and M.side.isin(["買い", "売り"]).all()
    return M.set_index("id", drop=False), C.set_index("id")


def tri_new(d, ident, r, bl):
    """確かめ後の三角の比べる数。r = 確かめの表の行、bl = step_bl_tri の行。"""
    y = dict(bl); tf = y["tf"]; Te = NS(r["確かめ_入る時刻"]); end = d.end[tf]
    y.update(id=ident, c_side=r["確かめ_向き"], c_entry_t=r["確かめ_入る時刻"], c_break_t=str(end[int(np.searchsorted(end, Te, "right")) - 1])[:16])
    return CJ.tri_feats(d, y)


def inputs(d, M, C):
    """Q.row が読む 3 つ。三角の比べる数も作る。"""
    P = Q.read("step_co_points.csv.gz"); P = P[P.src == "行"].set_index("id")
    T0 = Q.read("step_cj_tri.csv.gz").set_index("id", drop=False); bl = {r["id"]: r for r in Q.read("step_bl_tri.csv.gz").to_dict("records")}
    tri = {}
    for i, q in M[M.形 == "c"].iterrows():
        if q.入り方 == "三角・今の形":
            tri[i] = T0.loc[i].to_dict(); assert tri[i]["T"] == q.入る時刻_utc[:16]
        else: tri[i] = {k: str(v) for k, v in tri_new(d, i, C.loc[q.元id], bl[q.元id]).items()}
    return dict(main=M, pts=P, tri=pd.DataFrame.from_dict(tri, orient="index"))


def one(d, m, I, i):
    q = I["main"].loc[i]; o = Q.row(d, m, I, i)
    o = {"id": i, "元id": q.元id, "入り方": q.入り方, **{k: v for k, v in o.items() if k != "id"}}
    sg = 1 if q["side"] == "買い" else -1; tri = q["形"] == "c"; end = d.end["M5"]; c = d.arr["M5"][3]; atr = d.X["atr"]["M5"]
    t = I["tri"].start_t[i] if tri else I["pts"].A_t[i]
    o.update(A_t=t, pre_move="", pre_word="", pre_word2="", pre_flag="", words5="", words5_2="")
    a = int(np.searchsorted(end, NS(t), "left")) if t else -1
    if a >= CS.PRE:
        assert end[a] == NS(t) and end[a] <= NS(q["入る時刻_utc"])
        v = float(sg * (c[a] - c[a - CS.PRE]) / atr[a])
        o.update(pre_move=f"{v:.3f}", pre_word=CS.pre_word(v, 1.5, 4), pre_word2=CS.pre_word(v, 3, 8), pre_flag=Q.flag(end, a - CS.PRE, a, 5))
        if o["words"]: o.update(words5=f"{o['pre_word']} → {o['words']}", words5_2=f"{o['pre_word2']} → {o['words']}")
    o.update({f"sk_{k}": "" if tri else I["pts"].at[i, k] for k in SK})
    o.update({f"tri_{k}": I["tri"].at[i, k] if tri else "" for k in TR})
    return o


def build():
    m1, _c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"
    M, C = targets(); I = inputs(d, M, C); m = Q.prep_m1(m1)
    R = pd.DataFrame([one(d, m, I, i) for i in M.index])
    TABLE.write_bytes(gzip.compress((HEAD + R.to_csv(index=False)).encode(), mtime=0))
    old = Q.read("step_cq_ways.csv.gz").set_index("id"); had = M.元id.isin(old.index) & (M.入り方 != "三角・確かめ後")
    chg = [i for i in M.index[had] if old.入る時刻_utc[i] != M.入る時刻_utc[i]]
    print("行", len(R), R.入り方.value_counts().to_dict(), "列", R.shape[1])
    print("前の表(CQ 2483)にある", int(had.sum()), "新しく作った", int((~had).sum()), "入る時刻が変わった", len(chg))
    print("骨組み", R.skel_ok.value_counts().to_dict(), "言葉5 が空", int((R.words5 == "").sum()), "勢いが空", int((R.m5_00 == "").sum()))
    print("確かめ後の三角: 山谷の本数", pd.Series(I["tri"].loc[M.index[M.入り方 == "三角・確かめ後"]].n_piv).value_counts().to_dict())


def read_table():
    return pd.read_csv(TABLE, comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)


def check():
    """前の表にある行(入る時刻が同じ)は、値が前と同じか。"""
    R = read_table()
    for f, cols in (("step_cq_ways.csv.gz", None), ("step_cs_words.csv.gz", None)):
        old = Q.read(f).set_index("id"); ids = [i for i in old.index if i in R.index]
        T = Q.read("step_cq_ways.csv.gz").set_index("id").入る時刻_utc
        ids = [i for i in ids if T[i] == R.at[i, "入る時刻_utc"]]
        cols = [c for c in old.columns if c in R.columns and c != "形"] + ([] if "形" not in old else ["形"])
        bad = {c: int((old.loc[ids, c].values != R.loc[ids, c].values).sum()) for c in cols}
        print(f, "比べた行", len(ids), "列", len(cols), "違う", {k: v for k, v in bad.items() if v})


def cut():
    """30 行(線 16・三角の今の形 6・確かめ後 8)。後の 1 分足を消して作り直し、同じか。線の骨組みは場面の時刻より後を消す。"""
    m1, _c, _d = A.load(); M, C = targets(); R = read_table(); rs = np.random.RandomState(20270131)
    pick = [i for kind, n in (("線", 16), ("三角・今の形", 6), ("三角・確かめ後", 8)) for i in rs.choice(M.index[M.入り方 == kind], n, replace=False)]
    rows = CJ.lines_of(); cj = Q.read("step_cj_points.csv.gz").set_index("id", drop=False); P = Q.read("step_co_points.csv.gz").set_index("id", drop=False)
    bad = []
    for i in pick:
        T = pd.Timestamp(M.入る時刻_utc[i]); mc = m1[m1.t < T].reset_index(drop=True); d2 = A.read.prep(A.read.v5.C(mc, T))
        I = inputs(d2, M.loc[[i]], C); a = one(d2, Q.prep_m1(mc), I, i)
        diff = [k for k in a if str(a[k]) != R.at[i, k]]
        if M.入り方[i] == "線":
            Ts = pd.Timestamp(cj.at[i, "T"]); assert Ts <= T; ms = m1[m1.t < Ts].reset_index(drop=True); d3 = A.read.prep(A.read.v5.C(ms, Ts))
            new = CB.co_row(d3, rows[i][1], cj.loc[i].to_dict()); diff += ["骨組み:" + k for k in CB.moved(P.loc[i].to_dict(), {k: new[k] for k in P.columns})]
        if diff: bad.append((i, diff[:5]))
    print("後の足を消して作り直し", len(pick), "違う行", len(bad), bad[:6])


if __name__ == "__main__":
    dict(build=build, check=check, cut=cut)[sys.argv[1]]()
