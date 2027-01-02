"""実験。観測専用 / READY通知不可 / 売買未使用。手順BN 2回目: 三角の終値の抜け397の45項目で、まだ・付けられないの所と後で直した項目を、線の場面と同じ関数(step_bm_map.csv の指す手順)で埋める。
勝ち負けは計算しない。行は消さない。時刻は抜けた足の終わり、入る値段=次の1分足の始値(BL)、損切り=s6、利確=t10。
python -B step_bn_items2.py part i n / k44 / merge n / check i n / cut i n"""
import gzip
import importlib.util
import io
import json
import pickle
import re
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N1 = _load("v7bn2items", HERE / "code/step_bn_items.py")
T, A, read, np, pd, TAB, M, I = N1.T, N1.A, N1.read, N1.np, N1.pd, N1.TAB, N1.M, N1.I
A3 = N1.E.A3
BA2 = _load("v7bn2ba2", HERE / "code/step_ba2_table.py"); BA = BA2.A
AU = _load("v7bn2au", HERE / "code/step_au_table.py")
BD3 = _load("v7bn2bd3", HERE / "code/step_bd3_table.py"); BD = BD3.BD
K40 = _load("v7bn2k40", HERE / "code/step_bm_k40.py")
BE = _load("v7bn2be", HERE / "code/step_be_table.py"); C = BE.C
BC5 = _load("v7bn2bc5", HERE / "code/step_bc5_table.py")
gate = N1.E.gate
WORK = N1.WORK
OK, NG, UNK, NA, WAIT, NOPUT, CANNOT = "○", "×", "分からない", "対象外", "まだ", "置けない", "付けられない"
LINES = {}


def _patch(mod):
    orig = mod.row_line
    mod.row_line = lambda d, T_, r, sg: (LINES[r.line_id], "型の線", r.tf) if getattr(r, "line_id", None) in LINES else orig(d, T_, r, sg)


# step_bn_items が M.row_line を三角専用に差し替えているので、線の場面でも使えるように元の関数に戻してから被せる
_orig = _load("v7bn2orig", HERE / "code/items45.py")
M.row_line, M.touch_gap, M.after_cols = _orig.row_line, _orig.touch_gap, _orig.after_cols
for _m in (M, BA.M, K40.B.M): _patch(_m)


def xsg(side):
    return 1 if side == "買い" else -1


# ---------------- 項目ごと(三角の抜けも線の場面も同じ関数) ----------------
def money(d, c, x, G, E, stop, tp):
    """K10・K53・K54・K57・K56(step_ba・step_ba2 と step_bm_build の式)。E=入る値段、stop=s6(置けなければ None)、tp=t10(無ければ None)"""
    Tm = np.datetime64(x.time_utc, "ns"); sg = xsg(x.side)
    fake = pd.DataFrame(dict(t=[pd.Timestamp(Tm) - pd.Timedelta("1min")], AskClose=[E], BidClose=[E]))      # step_ba が入る値段を読む所にだけ使う
    b = BA.one(fake, c, d, x, G); o2 = BA2.more(fake, c, d, x, G, b=b)
    line, a5, rtype = float(b["line_now"]), float(b["atr_m5_pips"]) / 100, b["rep_type"]
    o = dict(K10=o2["K10s_tf"], K10_why=f"step_ba2: 日足・週足の線か1円が先 {o2['K10s_wall_pips']}pips({o2['K10s_wall_src']} {o2['K10s_wall_px']})。場面の足のATR×3={3 * float(o2['K10s_atr_tf_pips']):.1f}pips 以内なら×",
             K10_h1=o2["K10s_h1"], K10_h4=o2["K10s_h4"], K10_d=o2["K10s_d"], line_now=b["line_now"], atr_m5_pips=b["atr_m5_pips"], K53_s2=b["K53_s2"], K53_s5=o2["K53_s5"])
    if stop is None:
        o.update(K53=NOPUT, K53_why="s6 の損切りが置けない", K54=NOPUT, K54_why="同じ")
    else:
        out_line = sg * (line - stop)
        k = out_line >= .5 * a5 - 6e-4 if rtype == "1" else (out_line > 1e-6 if rtype == "4" else sg * (float(b["k53_right_px"]) - stop) > 1e-6)
        o.update(K53=OK if k else NG, K53_why=f"step_bm の式: 損切り s6 {stop:.3f} は今の線 {line:.3f} の外へ {100 * out_line:.1f}pips(斜めの線は 5分足ATR×0.5={50 * a5:.1f}pips 以上で○)",
                 K54=OK, K54_why=f"損切りは山谷(s6 {stop:.3f})の外に置く。固定幅・ATR だけではない")
    o["K57"], o["K57_why"] = (NOPUT, "先に線も1円も無い") if tp is None else (OK, f"利確 t10 {tp:.3f} はチャートの線か1円")
    if stop is None or sg * (E - stop) <= 1e-9: o.update(K56=NOPUT, K56_why="損切りが置けない")
    elif tp is None or sg * (tp - E) <= 1e-9: o.update(K56=NOPUT if tp is None else NG, K56_why="利確が無いか入る値段の損切り側")
    else:
        good, risk, gain, rr = gate.check(sg, E, stop, tp)
        o.update(K56=OK if good else NG, K56_why=f"入る {E:.3f} 損切り {risk}pips 利確 {gain}pips = {rr:.2f}倍(2倍以上で○)")
    return o


def grounds(d, x, sg, tf, base):
    """K29・K30・K31・K33・K36(step_au の k36_v8、step_bd の row、step_bd3 の one)。base=K33・K36 などの items45 の答えと理由"""
    Tm = np.datetime64(x.time_utc, "ns")
    new7 = AU.A.read_all(d, Tm, sg)[0]; k8 = AU.read_all(d, Tm, sg)[0]["k36_v8"]
    why = base["K33_why"]; pat = base["K33"] == OK or "型の抜け(M162)=○" in why
    pxB = ""
    if base["K33"] == OK: pxB = re.search(r"首([\d.]+)", why)[1]
    elif pat:
        B = I._axis_prices(dict(R=read.read_data(d, Tm), d=d, tf=tf, sg=sg))[1]; pxB = "" if B is None else f"{B:.3f}"
    s = lambda v: "" if v is None else str(v)
    r = SimpleNamespace(id=x.id, src="三角", time_utc=x.time_utc, side=x.side, tf=tf, K31=base["K31"], k29_h="", k31_h=BD.a_axis(d, Tm, sg, "H4")["h"], k29_pattern=OK if pat else NG, k29_pxB=pxB,
                        k36_v8=k8, k36v7_lo=s(new7["k36v7_lo"]), k36v7_hi=s(new7["k36v7_hi"]), k36v7_tf=s(new7["k36v7_tf"]), k36v7_brk_t=s(new7["k36v7_brk_t"])[:16])
    w = SimpleNamespace(**{k: base[k] for k in ("K29", "K30", "K31", "K33", "K36", "K30_why", "K33_why")})
    o = BD.row(d, r, w, None); q = BD3.one(d, SimpleNamespace(**o))
    k31w = BD.a_axis(d, Tm, sg, "H4")
    k36 = OK if k8 == OK else WAIT if k8 == WAIT else NG if k8 else ""
    return dict(K31=o["K31"], K31_why=f"step_bd(4時間足の波): {o['K31_why_no'] or '50%以上の戻りの帯の決まりに合う'}。波 {k31w['f_px']}→{k31w['t_px']} 帯まで {k31w['dist']}pips",
                K33=q["k33_now"], K33_why=q["k33_now_why"] or f"step_bd3(今も首の外側か): items45 の答えのまま。{why}",
                K36=k36, K36_why=f"step_au k36_v8={k8}(○(離れた)は×に数える)。帯 {r.k36v7_tf} {r.k36v7_lo}〜{r.k36v7_hi}",
                K29=q["k29_now_h4"], K29_why=f"step_bd3: 今の値段の近くにある根拠 {q['k30_now_h4']} 個(A=戻りの帯K31={o['K31']}、B=首か型の抜け={q['b_now']}、C=役割が変わった帯={k8})。3個で○",
                K30=(OK if int(q["k30_now_h4"]) >= 2 else NG), K30_why=f"step_bd3: 数えた根拠 {q['k30_now_h4']} 個(2個以上で○)", K30_n=q["k30_now_h4"], bd_b_now=q["b_now"])


def k40(d, x, sg, tf, rep, k31_why):
    o = K40.one(d, SimpleNamespace(time_utc=x.time_utc, side=x.side, tf=tf), rep, "失効" in k31_why)
    return o


def facts_of(d, t, sg, tf):
    xx = dict(R=read.read_data(d, np.datetime64(t, "ns")), d=d, tf=tf, sg=sg)
    f = C.facts(d, str(t).replace("T", " "), sg, tf, M.data()["daily"])
    if f.get("dwave"): f["dwave"] = {k: v for k, v in f["dwave"].items() if k != "wave"}
    f["a_wave"] = None
    return json.loads(json.dumps(dict(id="", facts=f, pattern_break=I._pattern_break(xx)[0]), ensure_ascii=False, default=BE._plain))


def summary(table, facts, m3):
    """step_be_table.recompute。m3=True は step_bm_build と同じ(場面の線を線の軸に数える)。"""
    old = C.line_axis
    if m3: C.line_axis = lambda sr, k17, k17_why: C.A(OK, "場面の線(三角の抜けた側の線)を線の軸に数える(step_bm の m3)")
    try: return BE.recompute(table, facts).iloc[0].to_dict()
    finally: C.line_axis = old


# ---------------- 三角の1行 ----------------
def tri(d, c, y, g, base, nm):
    Tm = np.datetime64(y["c_break_t"], "ns"); side = "買い" if y["c_side"] == "上" else "売り"; sg = xsg(side); tid = y["id"]; t = y["c_break_t"]
    e, _n = N1.line_entry(d, Tm, g, sg); LINES[tid] = e; N1.LINES[tid] = e
    k = "upper" if sg > 0 else "lower"; tf = base["tf"]
    row = dict(time_utc=t, side=side, line_id=tid, type="1", tf=y["tf"], name="型の線:" + y["name"], a_t=y[f"{k}_a_t"], a_px=y[f"{k}_a_px"], b_t=y[f"{k}_b_t"], b_px=y[f"{k}_b_px"],
               line_px=float(y["c_line_px"]), after_touch_t=t)
    x = SimpleNamespace(id=tid, time_utc=t, side=side, tf=tf, rep_line_id=tid); G = {(t, side, tid): pd.DataFrame([row])}; rep = SimpleNamespace(**row)
    E = float(y["c_entry_px"]); stop = float(y["c_stop_px"]) if y["c_stop_ok"] == "置ける" else None; tp = float(y["c_t10_px"]) if y["c_t10_px"] else None
    o = dict(id=tid, time_utc=t, side=side, tf=tf, line_tf=y["tf"], name=y["name"], name_b=nm["name_b"], entry_strategy="breakout",
             entry_px=E, stop_s6="" if stop is None else stop, target_t10="" if tp is None else tp)
    K = {k_: base[k_] for k_ in M.ORDER}; W = {k_: base.get(f"{k_}_why", "") for k_ in M.ORDER}
    def put(k_, v, why):
        if v != "": K[k_], W[k_] = v, why
    # 後で直した列(1回目の表に入っている)を線の場面と同じ列に
    for k_, col, src in (("K01", "K01_agree", "step_bh"), ("K02", "K02_2y", "step_bg2"), ("K05", "K05_2y", "step_bg2"), ("K06", "K06_now", "step_bf2"), ("K08", "K08_strict_fs", "step_bh"),
                         ("K15", "K15_big", "step_bf3"), ("K17", "K17_both", "step_bf2"), ("K25", "K25_clean", "step_bf3"), ("K34", "K34_body05", "step_bf5")):
        put(k_, base[col], f"{src} の列 {col}(線の場面と同じ決まり)。前の答え={base[k_]}: {W[k_]}")
    for k_, v in money(d, c, x, G, E, stop, tp).items():
        if k_ in K: K[k_] = v
        elif k_.endswith("_why") and k_[:-4] in K: W[k_[:-4]] = v
        else: o[k_] = v
    o["K53_BL"] = y["c_K53"]; o["K57_t10_major"] = NOPUT if tp is None else NG if y["c_t10_src"] == "1時間足の小さい山谷" else OK
    gr = grounds(d, x, sg, tf, base)
    for k_ in ("K29", "K30", "K31", "K33", "K36"): put(k_, gr[k_], gr[f"{k_}_why"])
    o.update(K30_n=gr["K30_n"], K29_B_now=gr["bd_b_now"])
    q = k40(d, x, sg, tf, rep, base["K31_why"]); assert q["K40_h3"] == base["K40"], (tid, q["K40_h3"], base["K40"])
    K["K40"], W["K40"] = q["K40_h56"], "step_bm の h56(場面の足の帯+失効した戻りの帯は使わない): " + q["K40_h56_why"]
    o.update(K40_h5=q["K40_h5"], K40_h6=q["K40_h6"])
    # K24: 資料は全部の入り方に掛かる(must)ので、対象外にせず関数の答えを出す
    xl = dict(R=read.read_data(d, Tm), d=d, tf=y["tf"], sg=sg, given=(e, "型の線"), flat=None)
    a, why = I.k24(xl); K["K24"], W["K24"] = a, "items の K24(帯に戻って反転)をそのまま当てた: " + why
    # K23: 抜けた側が平ら(name_b の決まり)なら水平の線として4条件を当てる
    flat = nm[f"{k}_dir"] == "平ら"
    if flat:
        ltf = y["tf"] if y["tf"] in read.LEVEL_LOOK else "M15"
        q = BC5.count5(d, Tm, ltf, float(y["c_line_px"]), np.datetime64(y["found_t"], "ns"), sg, tf)[0]; n = q["n_1_k05"]
        K["K23"], W["K23"] = OK if n == 4 else NG, f"抜けた側の線が平らなので、step_bc5 の数え方(any4_1_k05)を抜けた所の値段 {float(y['c_line_px']):.3f} に当てた: 4条件のうち {n} 個({ltf} の足で数える。5分足の三角は items45 の K23 と同じで15分足)"
    else:
        W["K23"] = "対象外: CORE K23 は水平の線を採るときの4条件。抜けた線は斜め(name_b で平らでない)"
    K["K43"], W["K43"] = NA, "対象外: CORE K43 は戻ってから入る形(retest)の条件。この行は抜けで入る形で、区分は entry_strategy=breakout の列に書いた"
    K["K52"], W["K52"] = WAIT, "数える時に封をする(v7_guard/freeze.py)"
    K["K59"], W["K59"] = WAIT, "数えた後に書く(所有者 M703)"
    K["K39"], W["K39"] = CANNOT, "step_bm_map と同じ: 型を形として認めた事の線引きが未決(FIX_HISTORY 166)。前のアプリとの比べは三角の抜けに付けていない"
    # K09・K47〜K50
    tab = {k_: base[k_] for k_ in ("K08", "K15", "K17", "K31", "K33", "K36", "K40", "K42", "K43", "K53")}
    tab.update({k_: K[k_] for k_ in tab}); tab["id"] = tid
    for k_ in ("K31", "K33", "K42", "K43", "K53"): tab[f"{k_}_why"] = W[k_] if k_ != "K31" or K["K31"] == base["K31"] else "(別の表の答え)"
    tab["K53_why"] = "損切り s6"
    F = facts_of(d, t, sg, tf); R = summary(pd.DataFrame([tab]), {tid: F}, True)
    for k_ in ("K09", "K47", "K48", "K49", "K50"):
        K[k_], W[k_] = R[k_], "step_be の recompute(直した K を入れて): " + str(R[f"{k_}_why"])
    o.update({k_: v for k_, v in R.items() if k_.split("_")[0] in ("K47", "K49", "K50") and k_.count("_") == 1 and not k_.endswith("why")})
    for k_ in M.ORDER: o[k_] = K[k_]
    for k_ in M.ORDER: o[f"{k_}_why"] = W[k_]
    for k_ in M.ORDER: o[f"{k_}_run1"] = base[k_]
    return o


def load_base():
    X = pd.read_csv(TAB / "step_bn_items.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    Nm = pd.read_csv(TAB / "step_bn_names.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    return X, Nm


def run(d, c, ids):
    R = N1.tri_rows(); order = N1.tris(d); X, Nm = load_base(); out = []
    for i in ids:
        y = R.iloc[i].to_dict(); out.append(tri(d, c, y, order[int(y["id"][2:]) - 1][1], X.loc[y["id"]].to_dict(), Nm.loc[y["id"]]))
    return out


# ---------------- K44(指標を外して探し直し) ----------------
def run_k44():  # K44
    KB = _load("v7bn2k44", HERE / "code/step_be_k44.py")
    m1, c, d = A.load(); R = N1.tri_rows(); order = N1.tris(d); d2 = KB.stripped(d); got = KB.block(); assert got
    out = {}
    for y in R.to_dict("records"):
        g = order[int(y["id"][2:]) - 1][1]; tf = g["tf"]; nf = g["n_found"]
        q = KB.read.pattern(d2, d2.end[tf][nf - 1], tf)
        same = "三角" in q["name"] and (q["U"][0], q["U"][2], q["Dn"][0], q["Dn"][2]) == (g["U"][0], g["U"][2], g["Dn"][0], g["Dn"][2])
        bk = ""
        if same:
            C_ = d2.arr[tf][3]; at = KB.read.v6h.at
            for i in range(max(nf - g["ago"], 0), len(C_)):
                if C_[i] > at(q["U"], i) + T.OVER or C_[i] < at(q["Dn"], i) - T.OVER: bk = str(d2.end[tf][i])[:16]; break
        out[y["id"]] = (OK if same and bk == y["c_break_t"] else NG, f"指標の関数を止めて探し直し: 同じ三角={'○' if same else '×'}、同じ抜けた足={'○' if bk == y['c_break_t'] else '×'}")
    (WORK / "k44.pkl").write_bytes(pickle.dumps(out)); print("K44", len(out), sum(v[0] == OK for v in out.values()), "差し替えた関数", len(got))


def merge(n):
    rows = [o for i in range(n) for o in pickle.loads((WORK / f"items2_{i}_{n}.pkl").read_bytes())]
    X = pd.DataFrame(rows).sort_values("id").reset_index(drop=True); assert len(X) == len(N1.tri_rows()) and X.id.is_unique
    k44 = pickle.loads((WORK / "k44.pkl").read_bytes())
    X["K44"] = [k44[i][0] for i in X.id]; X["K44_why"] = [k44[i][1] for i in X.id]
    X = X.fillna("")
    (TAB / "step_bn_items2.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BN 2回目: 三角の終値の抜けの45項目。_run1=1回目の答え。勝ち負けは計算していない。決め方 ../notes/step_bn.md\n" + X.to_csv(index=False)).encode(), mtime=0))
    S_ = []
    for k in M.ORDER:
        v = X[k].astype(str).value_counts().to_dict(); r = dict(item=k, **{a: v.get(a, 0) for a in (OK, NG, WAIT, UNK, NA, NOPUT, CANNOT)}); r["other"] = len(X) - sum(r[a] for a in (OK, NG, WAIT, UNK, NA, NOPUT, CANNOT))
        r["one_side"] = int(not (r[OK] and r[NG])); S_.append(r)
    S_ = pd.DataFrame(S_); S_.to_csv(TAB / "step_bn_items2_summary.csv", index=False); print(S_.to_string(index=False))
    print("K53 と BL の K53 が違う", int((X.K53 != X.K53_BL).sum()), "平らで K23 を当てた", int(X.K23.isin([OK, NG]).sum()))
    bl = N1.tri_rows().set_index("id").loc[X.id]
    print("K56 と BL の K56_t10 が違う", int((X.K56.values != bl.c_K56_t10.map({"倍率合格": OK, "見送り": NG}).fillna(NOPUT).values).sum()))


# ---------------- 線の場面の行で同じ関数が今の表と同じか ----------------
def check(i, n):
    m1, c, d = A.load(); bad = []; cnt = {}
    rd = lambda p: pd.read_csv(TAB / p, comment="#", dtype=str, keep_default_na=False).set_index("id")
    bd, bd3 = rd("step_bd_table.csv.gz"), rd("step_bd3_table.csv.gz")
    T10 = rd("step_ba5_t10.csv.gz"); per = {p: dict(i45=rd(f"items45_{p}.csv.gz"), ba=rd(f"step_ba_{p}.csv.gz"), ba2=rd(f"step_ba2_{p}.csv.gz"), ba3=rd(f"step_ba3_{p}.csv.gz"), be=rd(f"step_be_{p}.csv.gz"),
                                              facts=BE.load_facts(p), src=A3.A.source(p)) for p in ("halfyear", "2y_extra")}
    ids = [(p, k) for p in per for k in per[p]["i45"].index]
    pick = [ids[int((j + .5) * len(ids) / 100)] for j in range(100)][i::n]
    def same(key, a, b):
        cnt[key] = cnt.get(key, 0) + 1
        if str(a) != str(b):
            try:
                if abs(float(a) - float(b)) < 1e-9: return
            except ValueError: pass
            bad.append((rid, key, str(a), str(b)))
    for p, rid in pick:
        q = per[p]; X, G = q["src"]; x = next(X[X.id == rid].itertuples(index=False)); base = q["i45"].loc[rid].to_dict(); sg = xsg(x.side); tf = base["tf"]
        ba, ba3, t10 = q["ba"].loc[rid], q["ba3"].loc[rid], T10.loc[rid]
        stop = float(ba3.s6_px) if ba3.s6_ok == "置ける" else None; tp = float(t10.t10_px) if t10.t10_px else None
        m = money(d, c, x, G, float(ba.entry), stop, tp)
        same("K10", m["K10"], q["ba2"].K10s_tf[rid]); same("line_now", m["line_now"], ba.line_now); same("K53_s2", m["K53_s2"], ba.K53_s2); same("K53_s5", m["K53_s5"], q["ba2"].K53_s5[rid])
        same("K56", m["K56"] if stop is not None and tp is not None else NOPUT, t10.K56_s6_t10 if stop is not None and tp is not None and t10.K56_s6_t10 in (OK, NG) else NOPUT)
        g = grounds(d, x, sg, tf, base)
        same("K31", g["K31"], bd.K31[rid]); same("K36", g["K36"], OK if bd.K36[rid] == OK else WAIT if bd.K36[rid] == WAIT else NG if bd.K36[rid] else "")
        same("K33", g["K33"], bd3.k33_now[rid]); same("K29", g["K29"], bd3.k29_now_h4[rid]); same("K30", g["K30_n"], bd3.k30_now_h4[rid])
        T_ = np.datetime64(x.time_utc, "ns")
        rows = G[(x.time_utc, x.side, x.rep_line_id)]
        rep = M.ranked(d, T_, rows, sg, M.RANK)[0]
        same("K40_h3", k40(d, x, sg, tf, rep, base["K31_why"])["K40_h3"], base["K40"])
        F = facts_of(d, x.time_utc, sg, tf); tab = {k: base.get(k, "") for k in BE.OTHER}; tab["id"] = rid
        R = summary(pd.DataFrame([tab]), {rid: F}, False)
        for k in ("K09", "K47", "K48", "K49", "K50"): same(k, R[k], q["be"][k][rid])
    (WORK / f"check_{i}_{n}.pkl").write_bytes(pickle.dumps((bad, cnt, len(pick))))
    print("行", len(pick), "違い", len(bad), bad[:8])


def cut(i, n):
    """抜けた足より後の1分足を消して作り直し、45個の答えが同じか"""
    m1, c, d = A.load(); R = N1.tri_rows(); order = N1.tris(d); X, Nm = load_base()
    Y = pd.read_csv(TAB / "step_bn_items2.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id"); bad = []; done = 0
    for idx in [int((j + .5) * len(R) / 30) for j in range(30)][i::n]:
        y = R.iloc[idx].to_dict(); last = pd.Timestamp(y["c_break_t"])
        m2 = m1[m1.t < last].reset_index(drop=True); c2 = read.v5.C(m2, last); d2 = read.prep(c2)
        o = tri(d2, c2, y, order[int(y["id"][2:]) - 1][1], X.loc[y["id"]].to_dict(), Nm.loc[y["id"]]); done += 1
        diff = [(k, Y.loc[y["id"]][k], o[k]) for k in M.ORDER if k != "K44" and str(o[k]) != Y.loc[y["id"]][k]]
        if diff: bad.append((y["id"], diff))
    print("後の足を消して作り直し", done, "違う行", len(bad), bad[:5])


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "k44": run_k44()
    elif mode == "merge": merge(int(sys.argv[2]))
    elif mode == "check": check(int(sys.argv[2]), int(sys.argv[3]))
    elif mode == "cut": cut(int(sys.argv[2]), int(sys.argv[3]))
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); start = time.time(); ids = range(len(N1.tri_rows()))[i::n]
        if len(sys.argv) > 4: ids = ids[:int(sys.argv[4])]
        m1, c, d = A.load(); out = run(d, c, ids); (WORK / f"items2_{i}_{n}.pkl").write_bytes(pickle.dumps(out)); print(len(out), f"{time.time() - start:.0f}秒")
