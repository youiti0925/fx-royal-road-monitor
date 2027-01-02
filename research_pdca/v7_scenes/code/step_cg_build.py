"""実験。観測専用 / READY通知不可 / 売買未使用。手順CG: 三つの山・底、線の型は「はっきりした形」だけ、K23 は入る線か役割の線。BM3 の表は上書きしない。行は減らさない。止める条件は足さない。勝ち負け・合計は計算しない。
python -B step_cg_build.py CG_DIR BM3_DIR BM2_DIR"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


M3 = _load("v7cgm3", "step_bm3_build.py"); FA = _load("v7cgfa", "step_cg_facts.py")
B2, TB, pd, np, TAB, rd, read, convert = M3.B2, M3.TB, M3.pd, M3.np, M3.TAB, M3.rd, M3.read, M3.convert
OK, NG, UNK, PER, isline, yn = M3.OK, M3.NG, M3.UNK, M3.PER, M3.isline, M3.yn
HEAD = "# 実験。観測専用 / 売買未使用。手順CG。止める条件ではない。勝ち負けは計算していない。決め方 ../notes/step_cg.md\n"
NECK = ("二つの山", "二つの底", "三尊", "逆三尊"); TRIPLE = ("三つの山", "三つの底")
DIR = {"二つの底": "買い", "逆三尊": "買い", "三つの底": "買い", "下降ウェッジ": "買い", "上昇三角": "買い", "上昇フラッグ": "買い",
       "二つの山": "売り", "三尊": "売り", "三つの山": "売り", "上昇ウェッジ": "売り", "下降三角": "売り", "下降フラッグ": "売り"}
EXTRA = []          # 後で出る列(CC の K24、CA)を足す所: (項目, tables/ の表, 列)。K47 の式に入る項目は recompute の前に当たる。


def save(name, X):
    import gzip
    (TAB / name).write_bytes(gzip.compress((HEAD + X.to_csv(index=False)).encode(), mtime=0))


def recompute_lines(o, p, pb, why33, k33):
    ids = list(o.id); T = TB.base_table(p); assert list(T.id) == ids
    facts = TB.load_facts(p); bh = M3.read("step_bh_table.csv.gz", p); bit = M3.read("step_bi_table.csv.gz", p); W = WK
    k53 = dict(zip(ids, o.K53)); bp = B2.bp_main(); risks = {i: B2.risk(i, k53[i], o.K56.iat[n], bp) for n, i in enumerate(ids)}
    fx = {i: dict(facts[i], pattern_break=pb[i], facts=dict(B2.patched(facts[i]["facts"], bh.at[i, "K01_agree"], bit.at[i, "k45_state_verdict"]), risk=risks[i][:2], k09w=W[i])) for i in ids}
    for k in ("K08", "K15", "K17", "K31", "K33", "K36", "K40", "K42", "K43", "K53"):
        new = o[k].values if k != "K33" else np.array([k33[i] for i in ids], dtype=object)
        if k in ("K31", "K36"): new = np.where(new == "対象外", NG, new)
        if k == "K31": T["K31_why"] = np.where(new != T[k].values, "(別の表の答え)", T["K31_why"].values)
        T[k] = np.where(new != "", new, T[k].values)
    T["K33_why"] = [why33[i] for i in ids]; T["K53_why"] = "損切り s6"
    R = M3.recompute(T, fx); assert list(R.id) == ids
    return R


def recompute_tri(o, IN, X, pb, why33, k33):
    b_ = rd("step_bn_items2.csv.gz").set_index("id"); bp = B2.bp_main(); tab, facts = [], {}
    for r in o.to_dict("records"):
        i = r["id"]; x = X[i]; q = x["run1"]; b = b_.loc[i].to_dict()
        t = {k: b.get(k, "") for k in TB.OTHER}; t.update(id=i, K31=NG if r["K31"] == "対象外" else r["K31"], K33=k33[i], K40=r["K40"], K31_why="(別の表の答え)", K53_why="損切り s6")
        t["K33_why"] = why33[i]; tab.append(t); f = x["facts"]; rk = B2.risk(i, t["K53"], r["K56"], bp)
        facts[i] = dict(f, pattern_break=pb[i], facts=dict(B2.patched(f["facts"], q["K01_agree"], q["k45_state_verdict"]), risk=rk[:2], k09w=WK[i], tri=True))
    return M3.recompute(pd.DataFrame(tab), facts)


def apply_recompute(o, R):
    R = R.set_index("id")
    for c in R.columns:
        if c in M3.BMAIN or c.startswith(("K47_", "K49_", "K50_")) and not c.endswith("_why") and not c.startswith("K47_リスク"):
            o[c] = [R.at[i, c] for i in o.id]
            if c in M3.BMAIN and f"{c}_raw" in o: o[f"{c}_raw"] = o[c]


def same_as_bm3(o, R):
    R = R.set_index("id"); return {c: int((o[c].values != np.array([R.at[i, c] for i in o.id], dtype=object)).sum()) for c in ("K47", "K48", "K49", "K50", "K47_型")}


def fmt_shape(s):
    return f"重なり{s['overlap']:.2f}" + (f"・旗の柱{s['pole']:.2f}倍" if s["pole"] != "" else "")


def main(CG, BM3, BM2):
    global WK
    F = {}
    for f in Path(CG).glob("cg_*of4.pkl"): F.update(pickle.loads(f.read_bytes()))
    IN = B2.pickles(Path(BM3), "in_*of4.pkl"); X = B2.pickles(Path(BM2), "tri_*of2.pkl"); WK = B2.pickles(Path(BM2), "k09.pkl")
    assert len(F) == len(IN) == 9585 + 397
    base = rd("step_bm3_items.csv.gz"); tri = rd("step_bm3_items_tri.csv.gz")
    der = rd("step_bm2_derived.csv.gz").set_index("id"); bi = rd("step_bi_table.csv.gz").set_index("id"); b3 = rd("step_bi3_table.csv.gz").set_index("id")
    it45 = pd.concat([M3.read("items45_{p}.csv.gz", p) for p in PER]); itn = rd("step_bn_items.csv.gz").set_index("id")
    bc = pd.concat([rd(f"step_bc_{p}.csv.gz") for p in PER]).set_index("id"); bc5 = pd.concat([rd(f"step_bc5_{p}.csv.gz") for p in PER]).set_index("id")
    af = pd.concat([rd(f"step_af_{p}.csv.gz") for p in PER]).set_index("id")
    need = [i for i in tri.id if M3.neck_ok(itn.at[i, "K33_why"])]          # 首を抜けた三角の行は、首の型の形も見る(BM3 と同じ。三つの山・底も)
    N = _load("v7cgin", "step_bm3_inputs.py"); m1, cc = N.BU.S.load(N.BI.CACHE); d = N.read.prep(cc); bl = rd("step_bl_tri.csv.gz").set_index("id"); NK = {}
    for i in need:
        y = bl.loc[i]; sg = 1 if y.c_side == "上" else -1; T = y.c_break_t
        row = dict(id=i, time_utc=T, side="買い" if sg > 0 else "売り", tf=itn.at[i, "tf"])
        nk = N.neck_clear(d, row); te = FA.triple(d, N.np.datetime64(T, "ns"), row["tf"], -sg)
        if te: nk = dict(clear=yn(te["extreme"] == OK and te["broke"]))
        NK[i] = nk

    # ---- 線の行 ----
    cols = {}; pb_new, why_new, k33_new = {}, {}, {}; pb_old, why_old = {}, {}
    for r in base.to_dict("records"):
        i = r["id"]; x = IN[i]; f = F[i]; s = f["shape"]; flat = x["name"]; sg = 1 if r["side"] == "買い" else -1
        kb = bi.at[i, "k38_name"]; neck = kb.split("(")[0] in NECK; te, to = f["tri_e"], f["tri_o"]; used = None
        if neck:
            entry_side = (kb.split("(")[0] in ("二つの底", "逆三尊")) == (sg > 0); used = te if entry_side else to
        elif te and f["neck_e"] == "なし": used = te
        elif to and kb == "なし" and f["neck_o"] == "なし": used = to
        before = kb if neck else flat or "なし"; name = used["name"] if used else before
        ok_line = bool(s) and isline(flat) and FA.clear(s)
        if used: k38 = used["extreme"]
        elif neck: k38 = r["K38"]
        else: k38 = yn(isline(name) and ok_line)
        # 型の抜け(M162): 形がはっきりしない線の型は数えない
        pb0, text = x["pb"], x["pb_text"]; pb = pb0
        if s and isline(flat) and not ok_line: pb, text = NG, f"{flat}: 形がはっきりしないので型の抜けに数えない({fmt_shape(s)})"
        oldwhy = it45.at[i, "K33_why"]
        nk = x.get("neck")
        if te: nk = dict(clear=yn(te["extreme"] == OK and te["broke"]))
        hit = der.at[i, "tri_ids"].split(); k33 = r["K33"]
        if hit:
            if k33 == OK and not ((M3.neck_ok(oldwhy) and nk and nk["clear"] == OK) or any(FA.clear(F[t]["shape"]) for t in hit)): k33 = NG
        elif te: k33 = yn(r["K33_name_only"] == OK and nk["clear"] == OK)
        k33_new[i] = k33; pb_new[i] = pb; why_new[i] = M3.with_pb(oldwhy, pb, text); pb_old[i] = pb0; why_old[i] = M3.with_pb(oldwhy, pb0, x["pb_text"])
        bk, c30 = M3.k30_new(bi.at[i, "k30B_n"], bi.at[i, "k31B_reach50"], oldwhy, nk, pb, b3.at[i, "k31C_reach50_fix"])
        k29 = r["K29"]
        if k29 == OK and not ((nk and nk["clear"] == OK) or ok_line): k29 = NG
        a, dd = bc5.at[i, "bc5_a_n_1_k05"], bc5.at[i, "bc5_d_n_1_k05"]
        k23 = "対象外" if a == "" and dd == "" else yn("4" in (a, dd))
        parts = []
        if a != "":
            kind = "首の線" if "首の線" in it45.at[i, "K23_why"] else "水平の線"
            parts.append(f"場面の{kind} {float(bc.at[i, 'bc_a_px']):.3f}({bc.at[i, 'bc_a_tf']}) 4条件中{a}")
            if af.at[i, "rep_type"] == "1": parts.append(f"(線が2本ある場面。主の線は斜め {float(af.at[i, 'rep_line_px']):.3f}、これは水平の方)")
        else: parts.append("場面の線は斜めだけ")
        if dd != "": parts.append(f"役割が変わった線 {float(bc.at[i, 'bc_d_px']):.3f}({bc.at[i, 'bc_d_tf']}) 4条件中{dd}")
        k38dir = "対象外" if name not in DIR else yn(DIR[name] == r["side"])
        row = dict(K38=k38, K38_name_any=r["K38"], K38_name=name, K38_name_before=before, K38_dir=k38dir, line_name=flat, line_overlap="" if not s else s["overlap"],
                   flag_pole_ratio="" if not s else s["pole"], pattern_break=pb, K33=k33, K30=yn(c30 >= 2), k30C_n=c30, K29=k29, K23=k23, K23_any_line=r["K23"], K23_why=" / ".join(parts),
                   triple_neck="" if not used else round(used["neck_px"], 3), triple_broke="" if not used else yn(used["broke"]))
        for k, v in row.items(): cols.setdefault(k, []).append(v)
    out = base.copy()
    for k, v in cols.items(): out[k] = v
    for item, table, col in EXTRA: out[item] = rd(table).set_index("id").reindex(out.id)[col].fillna("").values
    frames = []
    for p in PER:
        o = out[out.period == p].reset_index(drop=True); b = base[base.period == p].reset_index(drop=True)
        chk = same_as_bm3(b, recompute_lines(b, p, pb_old, why_old, dict(zip(b.id, b.K33))))
        print("変える前の入力で作り直すと BM3 と違う行", p, chk); assert not any(chk.values())
        apply_recompute(o, recompute_lines(o, p, pb_new, why_new, k33_new)); frames.append(o)
    out = pd.concat(frames, ignore_index=True)
    out["K48_all8"] = [yn(all(v == OK for v in row)) for row in out[[f"K47_{k}" for k in TB.C.EIGHT]].values]
    assert list(out.id) == list(base.id)
    save("step_cg_items.csv.gz", out)

    # ---- 三角 ----
    cols = {}; pb_new, why_new, k33_new, pb_old, why_old = {}, {}, {}, {}, {}
    for r in tri.to_dict("records"):
        i = r["id"]; y = IN[i]; s = F[i]["shape"]; flat = r["pattern_name"]; ok = isline(flat) and FA.clear(s)
        oldwhy = itn.at[i, "K33_why"]; wold = itn.at[i, "K33_why"]
        pb0, text = y["pb"], y["pb_text"]; pb = pb0; tx = text
        if isline(flat) and not ok: pb, tx = NG, f"{flat}: 形がはっきりしないので型の抜けに数えない({fmt_shape(s)})"
        nk = NK.get(i); k33 = r["K33"] if ok or (nk and nk["clear"] == OK) else NG
        k33_new[i] = k33; pb_new[i] = pb; why_new[i] = M3.with_pb(wold, pb, tx); pb_old[i] = pb0; why_old[i] = M3.with_pb(wold, pb0, text)
        q = X[i]["run1"]; bk, c30 = M3.k30_new(q["k30B_n"], q["k31B_reach50"], oldwhy, nk, pb, X[i]["k31C_reach50_fix"])
        row = dict(K38=yn(ok), K38_name_any=r["K38"], K38_name=flat, K38_name_before=flat, K38_dir="対象外" if flat not in DIR else yn(DIR[flat] == ("買い" if pb_side[i] == "上" else "売り")),
                   line_name=flat, line_overlap=s["overlap"], flag_pole_ratio=s["pole"], pattern_break=pb, K33=k33, K30=yn(c30 >= 2), k30C_n=c30,
                   K29=NG if r["K29"] == OK and not (ok or (nk and nk["clear"] == OK)) else r["K29"], K23_any_line=r["K23"], K23_why="三角の平らな辺(前と同じ)" if r["K23"] != "対象外" else "")
        for k, v in row.items(): cols.setdefault(k, []).append(v)
    t = tri.copy()
    for k, v in cols.items(): t[k] = v
    R0 = recompute_tri(tri, IN, X, pb_old, why_old, dict(zip(tri.id, tri.K33))); chk = same_as_bm3(tri, R0)
    print("変える前の入力で作り直すと BM3 と違う行 三角", chk); assert not any(chk.values())
    apply_recompute(t, recompute_tri(t, IN, X, pb_new, why_new, k33_new))
    t["K48_all8"] = [yn(all(v == OK for v in row)) for row in t[[f"K47_{k}" for k in TB.C.EIGHT]].values]
    save("step_cg_items_tri.csv.gz", t.fillna(""))

    # ---- 前と後 ----
    ch = []
    for sec, a, b in (("線", base, out), ("三角", tri, t.fillna(""))):
        for k in [c for c in a.columns if c.startswith("K") and c[1:3].isdigit() and len(c) == 3] + [f"K47_{k}" for k in TB.C.EIGHT]:
            u, v = a[k].values.astype(str), b[k].values.astype(str)
            ch.append(dict(sec=sec, item=k, changed=int((u != v).sum()), maru_before=int((u == OK).sum()), maru_after=int((v == OK).sum()), batsu_before=int((u == NG).sum()), batsu_after=int((v == NG).sum())))
    c = pd.DataFrame(ch); c.to_csv(TAB / "step_cg_changes.csv", index=False); print(c[c.changed > 0].to_string(index=False))
    ren = out[out.K38_name.str.startswith("三つ")]
    print("名前が三つの山・底になった行", len(ren), pd.crosstab(ren.K38_name_before, ren.K38_name).to_dict(), "K38", ren.K38.value_counts().to_dict())
    print("線の型の名前の行", int((out.line_name != "").sum()), "三尊・二つから以外の線の型 K38", out[out.K38_name.map(isline)].K38.value_counts().to_dict(), "三角", t.K38.value_counts().to_dict())
    print("K48_all8", int((out.K48_all8 == OK).sum()), "K23", out.K23.value_counts().to_dict())


if __name__ == "__main__":
    pb_side = dict(zip(*[rd("step_bl_tri.csv.gz")[c] for c in ("id", "c_side")]))
    main(*sys.argv[1:4])
