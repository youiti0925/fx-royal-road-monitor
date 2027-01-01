"""手順GB: K31 の流れの始点の直し。始点と端の間に、端より 3pips(read.Z)を越えて先の値段があれば、最後に越えた足の後ろの一番反対の端を始点に取り直す
(step_bi2_table.k31 の past/seg と同じ。ただし幅は bi2 の OVER=0.11pips でなく 3pips)。その後の決まりは step_fa_cols の K31(step_bd_table.a_axis、今の値段=入る値段)
と step_fa2_cols の 3 通りをそのまま使う。勝ち負けは読まない。
python -B code/step_gb_k31.py part 秒 | merge | k40 秒 | dep | check 秒 | pics"""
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
    X["K31_理由"] = X.K31_main_理由; X["K31_帯からの距離pips"] = X["軸_戻り距離pips"]                       # つなぐ側(step_ck_join3)が読む列名
    X["K31_61_8超_入る時刻"] = X.K31_61_8超; X["K31_78_6超_入る時刻"] = X.K31_78_6超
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
    AD = rd("step_fa2_add4.csv.gz").set_index("id")                  # fa2 で K09 が空の行はつなぐ側と同じ足し表で埋める
    for i in F2.index:
        if F2.at[i, "K09_main"] == "" and i in AD.index:
            for c in ("K09_main", "K09_main_届いた物"): F2.at[i, c] = AD.at[i, c]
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
    k40p = WORK / "k40side2.pkl"; k40 = pickle.loads(k40p.read_bytes())
    # つなぐ側(step_ck_join3)は K09 の 3 列を全行ぶん読むので、K09 だけは 2,892 行そろえる。K31 の答え・理由は step_gb_k31 にあるのでここには置かない
    rows_ = []
    why9 = rd("step_ck_fa2_why.csv.gz"); why9 = why9[why9["item"] == "K09"].set_index("id")["理由"]
    for i in M.index:
        v = {k: x for k, x in out.get(i, {}).items() if not k.startswith("K31_main")}
        k31_new = X.at[i, "K31_main"] == OK; dist = X.at[i, "軸_戻り距離pips"]; A = f(fl.at[i, "軸_ATRpips"])          # 全行そろえる列
        v.update(軸_戻り距離pips=dist, ax_fib=OK if k31_new and f(dist) is not None and A is not None and f(dist) <= A + 1e-9 else NG)
        a9, r9, n9 = F2.at[i, "K09_main"], why9.at[i], F2.at[i, "K09_main_届いた物"]
        if F2.at[i, "K31_main"] != OK and X.at[i, "K31_main"] == OK:              # ○になる行: 今の届いた物に 4時間足の戻りの帯を足す
            band = f"{float(X.at[i, 'K31_帯下']):.3f}〜{float(X.at[i, 'K31_帯上']):.3f}"; item = f"4時間足の戻りの帯({band})"
            had = a9 == OK and "4時間足の戻りの帯" in n9
            n9 = n9 if had else "、".join(q for q in (n9 if a9 == OK else "", "4時間足の戻りの帯") if q)
            r9 = r9 if had else (r9 + "、" + item if a9 == OK and r9 else "届いた物: " + item); a9 = OK
        B4 = "4時間足の戻りの帯"                  # 決まりを 1 つに: K09 の 4時間足の戻りの帯は K31 ○(始点・失効・触れて返した15分足24本)の行だけ
        if X.at[i, "K31_main"] != OK and (B4 in n9 or B4 in r9):
            n9 = "、".join(q for q in n9.split("、") if q and not q.startswith(B4))
            left = [q for q in r9.replace("届いた物: ", "").split("、") if q and not q.startswith(B4)] if r9.startswith("届いた物: ") else []
            a9, r9 = (OK, "届いた物: " + "、".join(left)) if left else (NG, "4時間足・日足の線にも戻りの帯にも届いていない")
            if a9 == NG: n9 = ""
        changed = a9 != F2.at[i, "K09_main"] or n9 != F2.at[i, "K09_main_届いた物"] or bool(set(out.get(i, {})) - {"K09_main", "K09_main_届いた物"}) or F2.at[i, "K31_main"] != X.at[i, "K31_main"]
        v.update(K09_main=a9, K09_理由=r9, K09_main_届いた物=n9, K09_main_前=F2.at[i, "K09_main"])
        q = dict(k40[i]); q["K40_side_前"] = q.pop("K40_side"); v.update(q); changed = changed or q["K40_side2"] != q["K40_side_前"]
        rows_.append(dict(id=i, 組=M.at[i, "組_合わせ"], 変わる=OK if changed else "", **v))
    D = pd.DataFrame(rows_).fillna("")
    bad = [(q.id, q.K09_main, X.at[q.id, "K31_main_理由"]) for q in D.itertuples() if X.at[q.id, "K31_main"] == OK and q.K09_main != OK]
    left4 = [q.id for q in D.itertuples() if X.at[q.id, "K31_main"] != OK and "4時間足の戻りの帯" in (q.K09_理由 + q.K09_main_届いた物)]
    print("K31○なのにK09が○でない", len(bad), bad[:10], "| K31が○でないのに4時間足の戻りの帯が残る", len(left4))
    for a, b in (("K09_main_前", "K09_main"), ("K40_side_前", "K40_side2")):
        for x_, y_ in ((OK, NG), (NG, OK)):
            ids = D[(D[a] == x_) & (D[b] == y_) & D.組.isin(["主", "重ね"])]
            print(b, x_, "→", y_, len(ids), "主", int((ids.組 == "主").sum()), "重ね", int((ids.組 == "重ね").sum()), list(ids.id))
    empty = {c: int((D[c] == "").sum()) for c in ("K09_main", "K09_理由", "K40_side2", "K40_side2_理由")}
    print("行", len(D), "id の重なり", int(D.id.duplicated().sum()), "空の数", empty); assert len(D) == 2892 and not D.id.duplicated().any() and not any(empty.values())
    put(D, "step_gb_dep.csv.gz", "手順GB。K31 を直すと値が変わる項目(列名は今の列名。K29_軸3つ=軸が3つそろうか)。K09 の 3 列・K40 の列・軸_戻り距離pips・ax_fib は全行(変わらない行は今の値)、ほかの列は変わる行だけ。K40_side=前の答え、K40_side2=K31 と同じ始点・失効(終値で78.6%超)の帯だけを使う答え(空=変わらないか値が空)。変わる=どれかが変わる行。")
    for c in [c for c in D.columns if c not in ("id", "組", "変わる", "軸_戻り距離pips", "ax_fib", "K09_main_前") and not c.startswith("K40")]:
        ids = [i for i in out if c in out[i]] if not c.startswith("K09") else [i for i in M.index if str(D.set_index("id").at[i, c]) != str(why9.at[i] if c == "K09_理由" else F2.at[i, c])]
        print(c, "変わる行", len(ids), "主", int(sum(M.at[i, "組_合わせ"] == "主" for i in ids)), "重ね", int(sum(M.at[i, "組_合わせ"] == "重ね" for i in ids)))
    print("今の fl の K31 が fa2 と違う行", stale["K31"], "| fl の ax_fib が自分の列の作り直しと違う行", mism["ax_fib"])


def k40(budget):
    """K40_side2: step_fg_k40 の帯のうち 4時間足の戻りの帯だけを、K31 と同じ始点(取り直し)・同じ失効(I.void_at)の物に替える。足の列(bars_for)は今のまま。"""
    FG = _load("gbfg", "step_fg_k40.py"); cur = rd("step_fg_k40.csv.gz").set_index("id"); G = rd("step_gb_k31.csv.gz").set_index("id")
    orig_zones = FG.zones; NAME = "4時間足の戻りの帯"; info = {}

    def new_band(d, Te, sg):
        MODE.update(look=read.BIG_LOOK, retake=True); w = wave(d, "H4", Te); took = bool(SEEN); MODE.update(retake=False)
        if not (w["dir"] == sg and w.get("ok")): return None, None, took
        v = BD.I.void_at(dict(d=d, R=dict(T=str(Te)[:19])), w, "H4")
        return (None if v is not None else (float(w["band_lo_px"]), float(w["band_hi_px"]), NAME, None)), v, took

    def zones(d, Te, sg):
        b = new_band(d, Te, sg)[0]
        return ([b] if b else []) + [z for z in orig_zones(d, Te, sg) if z[2] != NAME]

    p = WORK / "k40side2.pkl"; q = WORK / "k40part.pkl"; got = pickle.loads(q.read_bytes()) if q.exists() else {}
    main = FG.main_rows(); envs = {}; d0 = data(); MODE.update(retake=False)
    for r in main:
        i = r["id"]
        if i in got: continue
        if time.time() - T0 > budget: break
        sg = 1 if r["向き"] == "買い" else -1; Te = np.datetime64(r["入る時刻_utc"][:16], "ns"); before = cur.at[i, "K40_side"]
        had = [z for z in orig_zones(d0, Te, sg) if z[2] == NAME]; b, void, took = new_band(d0, Te, sg)
        same = (not had and b is None) or (had and b is not None and abs(had[0][0] - b[0]) < 1e-9 and abs(had[0][1] - b[1]) < 1e-9)
        o = dict(K40_side=before, K40_side2=before, K40_side2_理由="戻りの帯は前と同じ", K40_side2_足の時刻=cur.at[i, "足の時刻"], K40_side2_帯の名前=cur.at[i, "帯の名前"], K40_side2_帯_下=cur.at[i, "帯_下"], K40_side2_帯_上=cur.at[i, "帯_上"])
        if not same:
            why = "失効した波の帯を外した" if void is not None else "取り直した始点の帯に替えた" if took else "帯が変わった"
            form = r["形"]
            if form not in envs: envs[form] = FG.env_of([form])
            env = envs[form]; d = env["C"].d if form == "c_cf" else env["d"]
            FG.zones = orig_zones; assert FG.one(d, r, env)["K40_side"] == before, ("前の答えが作り直せない", i)
            FG.zones = zones; x = FG.one(d, r, env); FG.zones = orig_zones
            o.update(K40_side2=x["K40_side"], K40_side2_足の時刻=x.get("足の時刻", ""), K40_side2_帯の名前=x.get("帯の名前", ""), K40_side2_帯_下=x.get("帯_下", ""), K40_side2_帯_上=x.get("帯_上", ""),
                     K40_side2_理由=why + ("" if x["K40_side"] != NG else "。" + x["理由_×"]))
        o["_"] = ("" if same else "void" if void is not None else "retake" if took else "other")
        got[i] = o
    WORK.mkdir(parents=True, exist_ok=True); q.write_bytes(pickle.dumps(got)); print("k40", len(got), "/", len(main), f"{time.time() - T0:.0f}秒")
    if len(got) < len(main): return
    M = rd("step_dw7_main.csv.gz").set_index("id"); use = [i for i in M.index if M.at[i, "組_合わせ"] in ("主", "重ね")]
    for t in ("void", "retake", "other"):
        ids = [i for i in use if got[i]["_"] == t]; ch = [i for i in ids if got[i]["K40_side"] != got[i]["K40_side2"]]
        print(t, "帯が変わる(主+重ね)", len(ids), "答えが変わる", len(ch), {(got[i]["K40_side"], got[i]["K40_side2"]): sum((got[j]["K40_side"], got[j]["K40_side2"]) == (got[i]["K40_side"], got[i]["K40_side2"]) for j in ch) for i in ch}, ch[:40])
    ch = [i for i in use if got[i]["K40_side"] != got[i]["K40_side2"]]
    foot = [i for i in use if got[i]["K40_side2_足の時刻"] != cur.at[i, "足の時刻"]]
    k41 = rd("step_fd_cols.csv.gz").set_index("id"); k42 = rd("step_fo_cols.csv.gz").set_index("id").K42_main
    print("答えが変わる 主+重ね", len(ch), "主", sum(M.at[i, "組_合わせ"] == "主" for i in ch), "| 当たる足が変わる", len(foot), "そのうち K41 がその足を使う", sum(k41.at[i, "K41_source"] == "K40の足" for i in foot if i in k41.index),
          "| K40○→× で K42 も○でない", sum(got[i]["K40_side"] == OK and got[i]["K40_side2"] != OK and k42.get(i, "") != OK for i in ch))
    p.write_bytes(pickle.dumps({i: {k: v for k, v in o.items() if k != "_"} for i, o in got.items()}))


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
    if a[0] in ("part", "check", "k40"): {"part": part, "check": check, "k40": k40}[a[0]](float(a[1]))
    else: {"merge": merge, "dep": dep, "pics": pics}[a[0]]()
