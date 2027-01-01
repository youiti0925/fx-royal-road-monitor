"""手順GB: K31 の流れの始点の直し。始点と端の間に、端より 3pips(read.Z)を越えて先の値段があれば、最後に越えた足の後ろの一番反対の端を始点に取り直す
(step_bi2_table.k31 の past/seg と同じ。ただし幅は bi2 の OVER=0.11pips でなく 3pips)。その後の決まりは step_fa_cols の K31(step_bd_table.a_axis、今の値段=入る値段)
と step_fa2_cols の 3 通りをそのまま使う。勝ち負けは読まない。
python -B code/step_gb_k31.py part 秒 | merge | dep | check 秒 | pics"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
HERE = Path(__file__).resolve().parents[1]; TAB, ROOT = HERE / "tables", HERE.parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/gb")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


FA = _load("gbfa", "step_fa_cols.py"); BD, S, read, np, pd, rd = FA.BD, FA.S, FA.read, FA.np, FA.pd, FA.rd
B2 = _load("gbbi2", "step_bi2_table.py")
OK, NG, NA = "○", "×", "対象外"
PAST = read.Z
ORIG = read.wave_big
MODE = dict(look=read.BIG_LOOK, retake=False)
SEEN = {}                                     # 直前の呼び出しで取り直したか・越えた所


def wave(d, tf, T, look=None):
    w = ORIG(d, tf, T, MODE["look"]); SEEN.clear()
    if tf != "H4" or not MODE["retake"] or w["dir"] == 0 or not w.get("ok"): return w
    st, Fp = w["dir"], w["end_px"]; t, hi, lo, k = B2.span(d, T, w); far, near = (hi, lo) if st > 0 else (lo, hi)
    past = np.flatnonzero(st * (far[:k] - Fp) > PAST + 1e-9)
    if not len(past): return w
    i = past[-1] + 1; seg = near[i:]; j = i + int(np.argmin(st * seg)); start = float(near[j]); size = st * (Fp - start)
    p = past[int(np.argmax(st * far[past]))]
    SEEN.update(retake=True, over_px=float(far[p]), over_t=t[p], old_start=w["start_px"], old_start_t=w["start_t"])
    if size <= 0: return dict(dir=st, ok=0)
    pb = B2.pull_back(d, T, w); band = sorted([Fp - st * .5 * size, Fp - st * .618 * size])
    return dict(w, start_px=start, start_t=str(t[j])[:16], depth=round(float(st * (Fp - pb) / size), 3), band_lo_px=band[0], band_hi_px=band[1], edge=0)


read.wave_big = wave; BD.read.wave_big = wave


def answer(d, T, sg, px, look=read.BIG_LOOK, retake=True):
    """step_fa_cols の a_axis(今の値段=入る値段)+ step_fa2_cols の 3 通り。"""
    MODE.update(look=look, retake=retake)
    w = wave(d, "H4", T); seen = dict(SEEN)
    now = BD.now_px; BD.now_px = lambda d_, T_: px
    try: x = BD.a_axis(d, T, sg, "H4")
    finally: BD.now_px = now
    ok = bool(w["dir"] != 0 and w.get("ok"))
    if not ok or w["dir"] != sg: main, why, edge = NA, "戻りを測る4時間足の波が入る向きに無い(" + ("波が読めない" if not ok else "波の向きが逆") + ")", ""
    else:
        edge = OK if w["edge"] else NG
        main, why = (OK, "今の値段が帯の中か、帯に触れて返した") if x["h"] == OK else (NG, "波はあるが帯に居ない: " + x["why"])
    return dict(main=main, why=why, edge=edge, w=w, x=x, ok=ok, seen=seen)


def one(d, r):
    T = np.datetime64(r["T"], "ns"); sg = 1 if r["side"] == "買い" else -1; px = r["px"]
    old = answer(d, T, sg, px, retake=False); new = answer(d, T, sg, px)
    w, x, same = new["w"], new["x"], new["ok"] and new["w"]["dir"] == sg
    st = w["dir"]
    o = dict(id=r["id"], K31_main=new["main"], K31_main_理由=new["why"], K31_始点="", K31_始点_t="", K31_端の値段="", K31_端_t="", K31_帯下="", K31_帯上="", K31_深さ_入る時刻="",
             K31_61_8超=NA, K31_78_6超=NA, K31_取り直した=OK if new["seen"] else NG, K31_前=old["main"], K31_端=new["edge"], 軸_戻り距離pips=x["dist"], K31_値段の深さ="",
             越えた値段=round(new["seen"]["over_px"], 3) if new["seen"] else "", 越えた時刻=str(new["seen"]["over_t"])[:16] + " UTC" if new["seen"] else "",
             前の始点=round(old["w"]["start_px"], 3) if old["ok"] else "", 前の始点_t=old["w"]["start_t"] + " UTC" if old["ok"] else "",
             _old_h=old["x"]["h"], _old_why=old["why"], _old_edge=old["edge"], _old_dist=old["x"]["dist"], _old_f=old["x"]["f_px"])
    if new["ok"]:
        o.update(K31_始点=round(w["start_px"], 3), K31_始点_t=w["start_t"] + " UTC", K31_端の値段=round(w["end_px"], 3), K31_端_t=w["end_t"] + " UTC",
                 K31_帯下=round(w["band_lo_px"], 3), K31_帯上=round(w["band_hi_px"], 3))
    if same:
        o.update(K31_深さ_入る時刻=f"{w['depth']:.3f}", K31_61_8超=OK if w["depth"] > .618 + 1e-9 else NG, K31_78_6超=OK if w["depth"] > .786 + 1e-9 else NG,
                 K31_値段の深さ=round(float(st * (w["end_px"] - px) / (st * (w["end_px"] - w["start_px"]))), 3))
    for n in (500, 1000):
        a = answer(d, T, sg, px, look=n)
        diff = (a["ok"] and round(a["w"]["start_px"], 3)) != (new["ok"] and round(w["start_px"], 3))
        o[f"切れた_{n}"] = OK if diff else NG; o[f"K31_{n}本"] = a["main"]
    return o


def data():
    m1, c = S.load(FA.CACHE); assert str(m1.t.max()) < "2024-02-01"
    return read.prep(c)


def rows():
    R = FA.base(); M = rd("step_dw7_main.csv.gz").set_index("id")
    for r in R: assert M.at[r["id"], "入る時刻_utc"] == r["T"] and abs(float(M.at[r["id"], "入る値段"]) - r["px"]) < 1e-9, r["id"]
    assert len(R) == len(M) == 2892
    return R


def part(budget):
    WORK.mkdir(parents=True, exist_ok=True); p = WORK / "p.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    R = rows(); d = data()
    for r in R:
        if r["id"] in got: continue
        if time.time() - T0 > budget: break
        got[r["id"]] = one(d, r)
    p.write_bytes(pickle.dumps(got)); print("済み", len(got), "/", len(R), f"{time.time() - T0:.0f}秒")


def put(X, name, head):
    (TAB / name).write_bytes(gzip.compress(("# 実験・観測専用。勝ち負けは読んでいない。" + head + " 作り方 code/step_gb_k31.py\n" + X.to_csv(index=False)).encode(), mtime=0))


def merge():
    got = pickle.loads((WORK / "p.pkl").read_bytes()); M = rd("step_dw7_main.csv.gz"); X = pd.DataFrame([got[i] for i in M.id])
    F2 = rd("step_fa2_cols.csv.gz").set_index("id"); F1 = rd("step_fa_cols.csv.gz").set_index("id"); G = M.組_合わせ.values
    bad = [i for i, o in got.items() if o["K31_前"] != F2.at[i, "K31_main"] or o["_old_why"] != F2.at[i, "K31_main_理由"] or o["_old_h"] != F1.at[i, "K31_new"] or o["_old_edge"] != F2.at[i, "K31_端"]
           or str(o["_old_dist"]) != F1.at[i, "K31_帯からの距離pips"]]
    print("直す前の作り直しと今の表(fa・fa2)の違い", len(bad), bad[:5])
    nr = X[X.K31_取り直した == NG]
    print("取り直さない行", len(nr), "今の表と答え・理由・端の違い", int(sum(a != F2.at[i, "K31_main"] or b != F2.at[i, "K31_main_理由"] or c != F2.at[i, "K31_端"] for i, a, b, c in zip(nr.id, nr.K31_main, nr.K31_main_理由, nr.K31_端))))
    put(X[[c for c in X.columns if not c.startswith("_")]], "step_gb_k31.csv.gz", "手順GB。K31 の始点を、端より 3pips を越えて先の値段があれば取り直した答え。時刻は UTC。K31_前=直す前の主。切れた_N=始点を探す本数を N にすると始点が変わる(主は 250 本のまま)。")
    for nm, use in (("主+重ね(2575)", np.isin(G, ["主", "重ね"])), ("主", G == "主"), ("重ね", G == "重ね")):
        Y = X[use]; r = Y[Y.K31_取り直した == OK]; ch = Y[Y.K31_main != Y.K31_前]
        v = pd.to_numeric(r.K31_値段の深さ, errors="coerce")
        print(nm, len(Y), "取り直し", len(r), "(向きが合う", int((r.K31_main != NA).sum()), ") 前の答え", r.K31_前.value_counts().to_dict(), "新", r.K31_main.value_counts().to_dict(),
              "答えが変わる", len(ch), ch.groupby(["K31_前", "K31_main"]).size().to_dict(), "値段の深さ0.45〜0.79", int(((v >= .45) & (v < .79)).sum()))
        print("   切れた500", int((Y.切れた_500 == OK).sum()), "答えが違う", int((Y.K31_500本 != Y.K31_main).sum()), Y[Y.K31_500本 != Y.K31_main].groupby(["K31_main", "K31_500本"]).size().to_dict(),
              "| 切れた1000", int((Y.切れた_1000 == OK).sum()), "答えが違う", int((Y.K31_1000本 != Y.K31_main).sum()), "| 今の K31_端○", int((Y.K31_端 == OK).sum()), "切れた500で端×", int(((Y.切れた_500 == OK) & (Y.K31_端 == NG)).sum()))
    r = X[(X.K31_取り直した == OK) & np.isin(G, ["主", "重ね"]) & (X.K31_main != NA)]; print("取り直し後に × の理由", r[r.K31_main == NG].K31_main_理由.value_counts().head(8).to_dict())


def check(budget):
    """別の書き方: 取り直しを生の H4・M5 の足の繰り返しで書き直し、K31 は step_fa_check.k31。全行。"""
    CK = _load("gbck", "step_fa_check.py")

    def wave2(d, tf, T, look=None):
        w = ORIG(d, tf, T)
        if w["dir"] == 0 or not w.get("ok"): return w
        st, F = w["dir"], w["end_px"]; t0, t1 = np.datetime64(w["start_t"], "ns"), np.datetime64(w["end_t"], "ns"); first5 = d.end["M5"][0]
        seq = [(d.end["H4"][k], d.arr["H4"][1][k], d.arr["H4"][2][k]) for k in range(d.n_at("H4", T)) if t0 < d.end["H4"][k] < t1 and d.end["H4"][k] <= first5]
        seq += [(d.end["M5"][k], d.arr["M5"][1][k], d.arr["M5"][2][k]) for k in range(int(np.searchsorted(d.end["M5"], t0, "right")), d.n_at("M5", T)) if d.end["M5"][k] <= t1]
        last = None
        for k, (e, h, l) in enumerate(seq):
            if e < t1 and ((h - F > PAST + 1e-9) if st > 0 else (F - l > PAST + 1e-9)): last = k
        if last is None: return w
        best = None
        for e, h, l in seq[last + 1:]:
            v = l if st > 0 else h
            if best is None or st * (v - best[0]) < 0: best = (v, e)
        start, se = float(best[0]), best[1]; size = st * (F - start)
        if size <= 0: return dict(dir=st, ok=0)
        band = sorted([F - st * .5 * size, F - st * .618 * size]); deep = st * (F - w["start_px"]) * w["depth"]
        return dict(w, start_px=start, start_t=str(se)[:16], depth=round(float(deep / size), 3), band_lo_px=band[0], band_hi_px=band[1])

    p = WORK / "ck.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}; R = rows(); d = data()
    CK.read.wave_big = wave2
    for r in R:
        if r["id"] in got: continue
        if time.time() - T0 > budget: break
        T = np.datetime64(r["T"], "ns"); sg = 1 if r["side"] == "買い" else -1; w = wave2(d, "H4", T)
        got[r["id"]] = dict(K31=CK.k31(d, T, sg, r["px"]), start=round(w["start_px"], 3) if w["dir"] and w.get("ok") else "", lo=round(w["band_lo_px"], 3) if w["dir"] and w.get("ok") else "")
    p.write_bytes(pickle.dumps(got)); print("check", len(got), "/", len(R), f"{time.time() - T0:.0f}秒")
    if len(got) == len(R):
        X = rd("step_gb_k31.csv.gz").set_index("id")
        a = [i for i, o in got.items() if (o["K31"] == OK) != (X.at[i, "K31_main"] == OK)]
        s = [i for i, o in got.items() if str(o["start"]) != X.at[i, "K31_始点"]]; lo = [i for i, o in got.items() if o["start"] != "" and abs(float(o["lo"]) - float(X.at[i, "K31_帯下"])) > 2e-3]
        print("別の書き方との違い: ○か否か", len(a), a[:6], "始点", len(s), s[:6], "帯下", len(lo), lo[:6])


def dep():
    X = rd("step_gb_k31.csv.gz").set_index("id"); M = rd("step_dw7_main.csv.gz").set_index("id"); fl = rd("step_fl_items.csv.gz").set_index("id")
    F2 = rd("step_fa2_cols.csv.gz").set_index("id"); F1 = rd("step_fa_cols.csv.gz").set_index("id"); out = {}
    import importlib
    A2 = _load("gbfa2", "step_fa2_cols.py")
    why = {r["id"]: (r["K09"], r["K09_why"]) for r in A2.base()}
    def put_(i, col, old, new):
        if str(old) != str(new): out.setdefault(i, {})[col] = new
    f = lambda s: float(s) if s not in ("", None) else None
    stale = dict(K31=0, K09=0); mism = dict(ax_fib=0, axis_n=0)
    for i in X.index:
        r = X.loc[i]
        near0 = f(fl.at[i, "軸_戻り距離pips"]) is not None and f(fl.at[i, "軸_ATRpips"]) is not None and f(fl.at[i, "軸_戻り距離pips"]) <= f(fl.at[i, "軸_ATRpips"]) + 1e-9
        again = OK if fl.at[i, "K31"] == OK and near0 else NG
        mism["ax_fib"] += fl.at[i, "ax_fib"] != again
        stale["K31"] += fl.at[i, "K31"] != F2.at[i, "K31_main"]
        if r.K31_取り直した != OK: continue
        put_(i, "K31_main", F2.at[i, "K31_main"], r.K31_main); put_(i, "K31_main_理由", F2.at[i, "K31_main_理由"], r.K31_main_理由); put_(i, "K31_端", F2.at[i, "K31_端"], r.K31_端)
        add = r.K31_main == OK; k09, w9 = why[i]; names = w9.replace("届いた線: ", "").replace("無し", "")
        put_(i, "K09_main", F2.at[i, "K09_main"], OK if add else k09)
        if (F2.at[i, "K31_main"] == OK) != add:
            put_(i, "K09_main_届いた物", F2.at[i, "K09_main_届いた物"], "、".join(x for x in (names, "4時間足の戻りの帯") if x) if add else names)
        dist = r.軸_戻り距離pips
        put_(i, "軸_戻り距離pips", F1.at[i, "K31_帯からの距離pips"], dist)
        A = f(fl.at[i, "軸_ATRpips"]); near = f(dist) is not None and A is not None and f(dist) <= A + 1e-9
        fib = OK if add and near else NG
        n = [fib, fl.at[i, "ax_pat_m162"], fl.at[i, "ax_flip"]].count(OK)
        put_(i, "ax_fib", fl.at[i, "ax_fib"], fib); put_(i, "axis_n", fl.at[i, "axis_n"], str(n)); put_(i, "K30", fl.at[i, "K30"], OK if n >= 2 else NG)
        put_(i, "K29_軸3つ", OK if fl.at[i, "axis_n"] == "3" else NG, OK if n == 3 else NG)
        put_(i, "item_n", fl.at[i, "item_n"], str([r.K31_main, fl.at[i, "K33"], fl.at[i, "K36"]].count(OK)))
    # K40: 戻りの帯を使う(step_fg_k40.zones)。取り直した行だけ、同じ関数で前と後を作り直す
    FG = _load("gbfg", "step_fg_k40.py"); cur = rd("step_fg_k40.csv.gz").set_index("id"); T1 = time.time()
    FG.read.wave_big = wave
    todo = [i for i in X.index if X.at[i, "K31_取り直した"] == OK and X.at[i, "K31_main"] != NA]
    envs = {}; p = WORK / "k40.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    main = {r["id"]: r for r in FG.main_rows()}
    for i in todo:
        if i in done: continue
        if time.time() - T1 > 45: break
        form = main[i]["形"]
        if form not in envs: envs[form] = FG.env_of([form])
        env = envs[form]; d = env["C"].d if form == "c_cf" else env["d"]
        MODE.update(look=read.BIG_LOOK, retake=False); a = FG.one(d, main[i], env); MODE.update(retake=True); b = FG.one(d, main[i], env); done[i] = (a, b)
    WORK.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done))
    if len(done) < len(todo): print("K40 の作り直し", len(done), "/", len(todo), "(もう一度 dep)"); return
    bad40 = [i for i in todo if done[i][0]["K40_side"] != cur.at[i, "K40_side"]]
    barch = []
    for i in todo:
        a, b = done[i]
        put_(i, "K40_side", a["K40_side"], b["K40_side"])
        keys = ("足の時刻", "足の分足", "帯の名前", "帯_下", "帯_上", "理由_×")
        if any(a.get(k, "") != b.get(k, "") for k in keys):
            barch.append(i)
            for k in keys: out.setdefault(i, {})[k] = b.get(k, "")
    K41 = rd("step_fd_cols.csv.gz").set_index("id")
    k41 = [i for i in barch if i in K41.index and K41.at[i, "K41_source"] == "K40の足" and (done[i][0].get("足の時刻", ""), done[i][0].get("足の分足", "")) != (done[i][1].get("足の時刻", ""), done[i][1].get("足の分足", ""))]
    D = pd.DataFrame([dict(id=i, 組=M.at[i, "組_合わせ"], **v) for i, v in sorted(out.items())]).fillna("")
    put(D, "step_gb_dep.csv.gz", "手順GB。K31 を直すと値が変わる項目だけ(列名は今の列名。K29_軸3つ=軸が3つそろうか。空=変わらないか、その値が空)。")
    for c in D.columns[2:]:
        ids = [i for i in out if c in out[i]]; print(c, "変わる行", len(ids), "主", int(sum(M.at[i, "組_合わせ"] == "主" for i in ids)), "重ね", int(sum(M.at[i, "組_合わせ"] == "重ね" for i in ids)))
    print("K40 直す前の作り直しと今の表の違い", len(bad40), bad40[:5], "| 足か帯が変わる", len(barch), "| K41 がその足を使っていて足が変わる(要作り直し)", len(k41), k41[:8])
    print("今の fl の K31 が fa2 と違う行", stale["K31"], "| fl の ax_fib が自分の列の作り直しと違う行", mism["ax_fib"])


def pics():
    sys.path.insert(0, str(ROOT / "scripts"))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "IPAGothic"
    X = rd("step_gb_k31.csv.gz").set_index("id"); M = rd("step_dw7_main.csv.gz").set_index("id"); d = data(); rs = np.random.RandomState(20270141)
    r = X[(X.K31_取り直した == OK) & (X.K31_main != NA) & M.loc[X.index].組_合わせ.isin(["主", "重ね"]).values]
    ch = r[r.K31_main != r.K31_前]; chm = [i for i in ch.index if M.at[i, "組_合わせ"] == "主"]; cho = [i for i in ch.index if i not in chm]
    def spread(ids):                      # 同じ波ばかりにならないよう、始点と端の組が違う物から
        seen, a, b = set(), [], []
        for i in rs.permutation(ids):
            k = (X.at[i, "K31_始点"], X.at[i, "K31_端の値段"]); (b if k in seen else a).append(i); seen.add(k)
        return a + b
    pool = (spread(chm) + spread(cho))[:12]; groups = [pool[k:k + 4] for k in range(0, len(pool), 4)] + [spread([i for i in r.index if r.at[i, "K31_main"] == r.at[i, "K31_前"]])[:4]]
    n_changed = len(groups) - 1
    for g, ids in enumerate(groups, 1):
        fig, axes = plt.subplots(2, 2, figsize=(15, 9.5))
        for ax in axes.ravel()[len(ids):]: ax.axis("off")
        for ax, i in zip(axes.ravel(), ids):
            x = X.loc[i]; q = M.loc[i]; T = np.datetime64(q.入る時刻_utc, "ns"); px = float(q.入る値段)
            t_ = lambda s: np.datetime64(s.replace(" UTC", ""), "ns")
            e4 = d.end["H4"]; n = d.n_at("H4", T); o, h, l, c = (v[:n].copy() for v in d.arr["H4"]); end = e4[:n]
            j = d.n_at("M5", end[-1]); n5 = d.n_at("M5", T)
            if n5 > j:                                   # 作りかけの4時間足(入る時刻まで)
                o = np.append(o, d.arr["M5"][0][j]); h = np.append(h, d.arr["M5"][1][j:n5].max()); l = np.append(l, d.arr["M5"][2][j:n5].min()); c = np.append(c, d.arr["M5"][3][n5 - 1]); end = np.append(end, T)
            pos = lambda t: int(np.searchsorted(end, t, "left"))
            a = max(0, min(pos(t_(x.前の始点_t)), pos(t_(x.K31_始点_t))) - 8)
            for k in range(a, len(c)):
                col = "#c33" if c[k] >= o[k] else "#36c"; ax.plot([k - a, k - a], [l[k], h[k]], color=col, lw=.7); ax.plot([k - a, k - a], [o[k], c[k]], color=col, lw=2.2)
            w = len(c) - a; ax.axhspan(float(x.K31_帯下), float(x.K31_帯上), color="#a855f7", alpha=.18)
            ax.axhline(float(x.K31_端の値段), color="#999", lw=.7, ls=":")
            for lab, t, v, col, mk in (("前の始点", x.前の始点_t, x.前の始点, "#888", "o"), ("新しい始点", x.K31_始点_t, x.K31_始点, "#1033cc", "o"), ("端", x.K31_端_t, x.K31_端の値段, "#000", "s"), ("越えた所", x.越えた時刻, x.越えた値段, "#e07000", "x")):
                k, v = pos(t_(t)) - a, float(v); ax.plot([k], [v], mk, color=col, ms=9, mfc="none", mew=2); ax.annotate(f"{lab} {v:.3f}", (k, v), fontsize=8.5, color=col, xytext=(3, 5), textcoords="offset points")
            ax.plot([w - 1], [px], ">", color="black", ms=9); ax.annotate(f"入る {px:.3f}", (w - 1, px), fontsize=9, xytext=(8, -3), textcoords="offset points")
            ax.set_xlim(-2, w + w * .16 + 4); ax.set_xticks([])
            ax.set_title(f"{i} {q.向き} {q.組_合わせ} {q.入る時刻_utc[:16]} UTC  K31 {x.K31_前} → {x.K31_main}\n深さ(一番深い戻り) {x.K31_深さ_入る時刻} / 入る値段の深さ {x.K31_値段の深さ}  帯 {x.K31_帯下}〜{x.K31_帯上}"
                         + ("" if x.K31_main == OK else "\n" + x.K31_main_理由.replace("波はあるが帯に居ない: ", "×の理由: ")[:60]), fontsize=9)
        fig.suptitle(("K31 の答えが変わる行" if g <= n_changed else "始点は取り直すが答えは変わらない行") + "(4時間足。右端が入る時刻。その先は描かない。紫=取り直した波の戻りの帯 50〜61.8%)", fontsize=12); fig.tight_layout()
        d_ = ROOT / "docs/research/v7_scenes/step_gb"; d_.mkdir(parents=True, exist_ok=True); p = d_ / f"GB_{g:02d}.png"; v = 1
        while p.exists(): v += 1; p = d_ / f"GB_{g:02d}_v{v}.png"
        fig.savefig(p, dpi=78); plt.close(fig); print(p, ids, p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] in ("part", "check"): {"part": part, "check": check}[a[0]](float(a[1]))
    else: {"merge": merge, "dep": dep, "pics": pics}[a[0]]()
