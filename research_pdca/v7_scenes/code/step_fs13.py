"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS13(決め 74): 前の表の答えを使っている所を今の決まりの答えに替える。
1 見る型の順(FS2 の (b))を古い K33・FB7 でなく今の抜け(state3)で選ぶ。2 K25 の二つ目の見方の門を K25_fix(0.001 円の抜け)でなく今の決まりの抜けで読み直す。三角の確かめ後の一つ目も今の決まり。
3 三角の確かめ後の逆の型でも首の型を見る。step_fs12 の上に乗せる。fs12 の表は変えない。勝ち負けは読まない。表はまず scratch に作る。
python -B step_fs13.py run k n [off] | table [off] | names(決め 74 の 4: 名前の幅をそろえた時の数だけ)"""
import gzip
import inspect
import pickle
import sys
import time
from pathlib import Path
ARGS = sys.argv[1:]; sys.argv = sys.argv[:1]          # step_fs11 は import 時に引数を読む
import step_fs12 as G
F, S4, S2, F7, C, np, pd, read = G.F, G.S4, G.S2, G.F7, G.C, G.np, G.pd, G.read
OK, NG, NA, WAIT = G.OK, G.NG, G.NA, G.WAIT
OUT = Path("/tmp/claude-0/s/297670254253/scratchpad/bb_fs13")
KS = ("K25", "K33", "K34", "K38", "K39", "逆の型")


# ---------------- 1 見る型の順 ----------------
def chosen_now(d, r, c, old_i):
    """FS2 の順 (b)(c)(d)。(b) は今の決まりの抜けが ○ の型。首の線の場面は S4.pick が今の決まりで選ぶので前のまま。"""
    i = r["id"]
    if i in c["N"]: return old_i
    T, s = C.when(r); tf = c["TF"][i]; tf = tf if tf in ("M5", "M15") else "M15"; tf3 = c["D33"].足.get(i, tf)
    cand = {"線": S2.line_type(d, r, c), "首": S2.neck_type(d, r, tf, s), "三つ": S2.tri_type(d, r, tf3, s), "首逆": S2.neck_type(d, r, tf, -s), "三つ逆": S2.tri_type(d, r, tf3, -s)}
    seen, _sc = S2.seen_types(d, r, c, cand); t, rule = None, ""
    F.patch(True)
    try:
        for k in ("線", "首", "三つ"):
            if cand[k] and S4.state3(d, r, cand[k])[0] == OK: t, rule = cand[k], "b"; break
    finally:
        F.patch(False); F.LOG.clear()
    if t is None:
        pool = [cand[k] for k in ("首", "三つ") if cand[k]] + ([cand["線"]] if cand["線"] and cand["線"]["side"] in (0, s) else [])
        x = seen["K38"]
        if x and x["side"] in (0, s) and x["last"] and S2.sig(x) not in [S2.sig(y) for y in pool]: pool.append(x)
        if pool: t, rule = max(pool, key=lambda y: y["last"]), "c"
    if t is None:
        pool = [cand[k] for k in ("首逆", "三つ逆", "線") if cand[k]]
        if pool: t, rule = max(pool, key=lambda y: y["last"]), "d"
    return dict(old_i, chosen=S2.sig(t) if t else "", rule=rule or "型なし")


# ---------------- 2 K25(決め 74・81) ----------------
def tri_lines_of(d, X, j):
    """三角の表の 2 本。-> (足, 上, 下)"""
    q = X["bl"].loc[j]; tf = q.tf; end = d.end[tf]
    def line(tag):
        ia, ib = (int(np.searchsorted(end, np.datetime64(q[f"{tag}_{e}_t"], "ns"))) for e in "ab")
        a, b = float(q[f"{tag}_a_px"]), float(q[f"{tag}_b_px"]); return (ia, a, ib, (b - a) / (ib - ia))
    return tf, line("upper"), line("lower")


def gate_now(d, X, r, T, tf, U, D, src, plain):
    """門: step_cx2b と同じ条件を、抜けだけ今の決まり(決め 15・38)の読み(確かめ済みか確かめ前)で読む。
    外すのは: 抜けが交わった後だけ・抜けが無く今は交わっている・型なしの組で三角/くさびの条件が欠ける。抜けていなくて間に居る行は通す(=×になる)。"""
    i = r["id"]; s = 1 if r["向き"] == "買い" else -1; width = lambda n: float(read.v6h.at(U, n) - read.v6h.at(D, n)); ne = d.n_at(tf, T); brks = {}
    for tag, ln, sg in (("上", U, 1), ("下", D, -1)):
        got, e = F.conf(d, T, tf, ln, sg)
        if got != "none": brks[tag] = (e["brk_t"], d.n_at(tf, np.datetime64(e["brk_t"], "ns") - np.timedelta64(5, "m")))
    valid = {k: v for k, v in brks.items() if width(v[1]) > 0}
    mine, other = ("上", "下") if s > 0 else ("下", "上")
    pick = mine if mine in valid else other if other in valid else None
    n = valid[pick][1] if pick else min(brks.values())[1] if brks else ne
    if src == "線" and plain:
        left = max(U[0], D[0])
        if width(n) > 0 and read.v6h.classify(d, tf, U, D, n)[0] == "なし": return False
        if min(sum(left <= int(k) <= n for k in (ln[0], ln[2], *ln[4])) for ln in (U, D)) < 1: return False
    return bool(pick) or (not brks and width(ne) > 0)


def k25_now(d, d2, X, r):  # K25
    i = r["id"]; T, s = C.when(r); price = float(r["入る値段"]); a = X["fa2"].at[i, "K25_main"]; parts, why, bad = [], [], []
    tf_tri = None
    if r["形"] == "c_cf":
        tf, U, D = tri_lines_of(d, X, i[:-3]); v, w = F.fix_path(d, X, r, tf, U, D, "")
        parts.append(v); why.append(f"三角の抜け({tf}足)={v}: {w}"); tf_tri = tf
    elif i in X["cy"].index and X["cy"].at[i, "K25"] in (OK, NG):          # 場面の時刻に 2 本の型がある行
        tf, U, D, src = F.fix_lines(d, X, i)
        if src == "三角": tf_tri = tf
        plain, have = False, True
        if src == "線":                                                    # 決め 81: 線は入る時刻で引く(収束の P3・K33 と同じ)
            name, u, l = C.pattern_lines(d, T, tf); have = u is not None and C.isline(name)
            if have: U, D = u["ln"], l["ln"]; plain = read.pattern(d, T, tf)["name"] == "なし"
        if have and gate_now(d, X, r, T, tf, U, D, src, plain):
            v, w = F.fix_path(d, X, r, tf, U, D, "")
            parts.append(v); why.append(f"抜け(2本の線 {tf}足)={v}: {w}")
    if i in X["DN"]:
        tf = X["tf"][i]; st1 = F.line_path(d, d2, X, T, (tf, X["UPPER"][tf]), s, price, True)
        parts.append(F.ANS[st1[0]]); why.append(f"収束の線={F.ANS[st1[0]]}(足={st1[1]}、形={st1[2]}、状態={st1[0]})")
    else:
        if tf_tri is None:
            j = i[:-3] if r["形"] == "c_cf" else i
            j = (X["tri"].get(j, "").split() or [j])[0]
            tf_tri = X["bl"].tf.get(j, "")
        if tf_tri in X["UPPER"]:
            st1 = F.line_path(d, d2, X, T, (X["UPPER"][tf_tri],), s, price, True)
            parts.append(F.ANS[st1[0]]); why.append(f"上の足の収束={F.ANS[st1[0]]}(足={st1[1]}、形={st1[2]}、状態={st1[0]})")
    new = NG if NG in parts else WAIT if WAIT in parts else OK if OK in parts else NA
    return dict(new=new, why=" / ".join(why) or "2 本の線が無い", hit=["74"] if new != a else [], bad=bad, n=len(parts))


# ---------------- 3 三角の確かめ後の逆の型に首の型 ----------------
_READ_SIDE = F7.read_side


def read_side_neck(d, r, s, tf, tf3):
    q = _READ_SIDE(d, r, s, tf, tf3)
    if r["形"] == "c_cf":
        q["首"] = F7.neck(d, r, s, tf); v = [q[k]["ans"] for k in ("首", "三つ", "線")]; q["ans"] = OK if OK in v else WAIT if WAIT in v else NG
    return q


def one(d, X, r, c, old, Y, T3, base, off=False):
    i = r["id"]; tf = c["TF"][i]; tf3 = T3.get(i, tf)
    if off: return G.one(d, X, r, c, old, Y, T3, base)
    F7.read_side = read_side_neck
    try:
        d2 = base["_d2"]; oi = chosen_now(d, r, c, old[i])
        F.patch(True); q = k25_now(d, d2, X, r); F.patch(False); F.LOG.clear()
        rev = base["rev"]
        if r["形"] == "c_cf":
            rv, cut = G.reverse55(d, r, c, tf, tf3); rev = (None, None, rv, cut)
        o = G.one(d, X, r, c, {i: oi}, Y, T3, dict({k: v for k, v in base.items() if k != "_d2"}, k25=q, rev=rev))
        o["chosen"] = oi["chosen"]; return o
    finally:
        F7.read_side = _READ_SIDE


def load_run(off=False):
    done = {}
    for q in sorted(OUT.glob(("off" if off else "run") + "_*.pkl")):
        try: done.update(pickle.loads(q.read_bytes()))
        except Exception: pass
    return done


def run(budget, k, n, off=False):
    c, old, Y, d, d2, X, T3, base = G.context(); t0 = time.time(); p = OUT / f"{'off' if off else 'run'}_{k}of{n}.pkl"
    mine = pickle.loads(p.read_bytes()) if p.exists() else {}; print("setup", flush=True); last = time.time()
    for j, r in enumerate(c["M"].to_dict("records")):
        if j % n != k or r["id"] in mine: continue
        mine[r["id"]] = one(d, X, r, c, old, Y, T3, dict(base[r["id"]], **({} if off else {"_d2": d2})), off)
        if time.time() - last > 30: p.write_bytes(pickle.dumps(mine)); print(len(mine), flush=True); last = time.time()
        if time.time() - t0 > budget: break
    p.write_bytes(pickle.dumps(mine)); print("済", len(mine), f"{time.time() - t0:.0f}秒", flush=True)


def note53(Z):
    """首の線の場面で、場面の首の型でない型を見ている行の K38_理由 に、決め 53 と首の型が落ちた数字を足す(答えは替えない。D70)。"""
    c, old, _Y, d, _d2, _X, _T3, _base = G.context(); F.patch(True); n = 0
    Z = Z.set_index("id")
    for i in sorted(c["N"]):
        r = c["G"].loc[i].to_dict(); c2 = G.fix_scene(d, r, c); q = c2["Q"][i]; sc = G.cands(d, r, c2)[0]; t, _rl, _why = G.choose(d, r, c2, old[i])
        if t and S2.sig(t) == S2.sig(sc): continue
        a, w = S4.k38(d, r, sc); assert a == NG, (i, w)                     # 形を通る首の型を別の型に替えた行は無い
        top = "山" in q["name"] or q["name"] == "三尊"; tf = q["tf"]; lim = []
        if not q["extreme"]:
            first = int(np.searchsorted(d.end[tf], np.datetime64(q["tops"][0][0], "ns"))); seg = d.arr[tf][1 if top else 2][max(first - 20, 0):first]
            px = [p for _t, p in q["tops"]]; tip = max(px) if top else min(px); ext = float(seg.max() if top else seg.min())
            lim.append(f"左の20本の{'高値' if top else '安値'} {ext:.3f} が型の{'高値' if top else '安値'} {tip:.3f} を {abs(ext - tip) * 100:.1f}pips 越える")
        if q["head"] is not None and q["head"] < .5 - read.EPS: lim.append(f"頭が肩より {q['head']:.2f}ATR(0.5 以上が要る)")
        if q["broke"]: lim.append("崩れている")
        assert lim, (i, w)
        tail = "決め 53 で、形も抜けも通る別の型を見る" if G.passes(d, r, t) else "形も抜けも通る型は無く、決め 53 の「無ければ今の順」で抜けが○の型を見る"
        Z.at[i, "K38_理由"] += f"。場面の首の型({q['name']} {tf}足)は形の決まりを通らない({'・'.join(lim)})ので、{tail}"; n += 1
    F.patch(False); F.LOG.clear(); print("決め 53 の文を足した行", n)
    return Z.reset_index()


def table(off=False):
    """fs11 の table() と同じ作り方。出す先は scratch。_前 は fs12 の答え、_決め は 74。"""
    path = OUT / "step_fs13_off.csv.gz" if off else C.TAB / "step_fs13_cols.csv.gz"
    src = inspect.getsource(F.table)
    for a, b in (('C.TAB / "step_fs11_cols.csv.gz"', "OUTPATH"), ("手順FS11(code/step_fs11.py)。TWO_RULES_DECISIONS の担当 BB の 7 件。", "手順FS13(code/step_fs13.py)。決め 74・81。_前=step_fs12_cols の答え、_決め=74 は fs12 と答えが違う行(K25 は決め 81)。")):
        assert src.count(a) == 1, a; src = src.replace(a, b)
    ns = dict(F.__dict__); ns["load_run"] = lambda: load_run(off); ns["WD"] = F.WD; ns["OUTPATH"] = path; ns["USED"] = list(F.USED) + [("step_fs12_cols", [f"{k}_main" for k in KS])]; exec(src, ns); ns["table"]()
    text = gzip.decompress(path.read_bytes()).decode(); head = text[:text.index("\nid,") + 1]
    Z = pd.read_csv(path, comment="#", dtype=str, keep_default_na=False); A = C.tab("step_fs12_cols").set_index("id")
    assert list(Z.columns) == ["id", *A.columns]
    for k in KS:
        Z[f"{k}_前"] = A[f"{k}_main"].reindex(Z.id).to_numpy(); Z[f"{k}_決め"] = np.where(Z[f"{k}_main"] != Z[f"{k}_前"], "81" if k == "K25" else "74", "")
    if not off: Z = note53(Z)
    path.write_bytes(gzip.compress((head + Z.to_csv(index=False)).encode(), mtime=0))
    if off:
        cols = [x for x in A.columns if not x.endswith(("_前", "_決め"))]
        B = Z.set_index("id")[cols].reindex(A.index); print("全部外すと fs12 と違い", {x: int((B[x] != A[x]).sum()) for x in cols if (B[x] != A[x]).any()} or 0)
        return
    main = Z.組_合わせ == "主"; way = Z.id.map(C.tab("step_dw7_main").set_index("id").向き)
    for k in KS:
        ch = Z[f"{k}_main"] != Z[f"{k}_前"]
        print("FS13", k, "全部", int(ch.sum()), "主", int((ch & main).sum()), "主の買い", int((ch & main & (way == "買い")).sum()), "主の売り", int((ch & main & (way == "売り")).sum()),
              (Z[ch & main][f"{k}_前"] + "→" + Z[ch & main][f"{k}_main"]).value_counts().to_dict())
    done = load_run(); old = pickle.loads((S2.WD / "run.pkl").read_bytes())
    obj = Z.id.map(lambda i: done[i]["chosen"] != old[i]["chosen"]) & ~Z.id.isin(S2.ctx()["N"])
    print("選ぶ型(FS2 の順)が変わった行", int(obj.sum()), "主", int((obj & main).sum()), "買い", int((obj & main & (way == "買い")).sum()), "売り", int((obj & main & (way == "売り")).sum()))


def pics():
    """FS13_01: 答えが替わった場面(三角の確かめ後の逆の型に首の型を足した行)。入る時刻までの足だけ。緑=上げ、赤=下げ。日本時間。"""
    import importlib.util
    import re
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["IPAGothic"]
    root = C.HERE.parents[1]
    sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    c, old, Y, d, _d2, X, T3, base = G.context()
    Z = pd.read_csv(C.TAB / "step_fs13_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    held = set(re.findall(r"\b(?:BL|R|X)\d{4}(?:_cf)?\b", (C.HERE / "FINAL32.md").read_text())); held = {x.replace("_cf", "") for x in held}
    ids = [i for i in Z.index if Z.at[i, "逆の型_決め"] and i.replace("_cf", "") not in held]
    ids = sorted(ids, key=lambda i: (Z.at[i, "組_合わせ"] != "主", i))[:6]
    fig, axes = plt.subplots(len(ids), 1, figsize=(13, 3.9 * len(ids)), dpi=85, squeeze=False)
    jst = lambda t: str(np.datetime64(t, "m") + np.timedelta64(9, "h"))[5:16].replace("T", " ")
    for ax, i in zip(axes[:, 0], ids):
        r = c["G"].loc[i].to_dict(); T, s = C.when(r); tf = c["TF"][i]; key = "bottoms" if -s > 0 else "tops"; q = read.necks(d, T, tf)[key]
        n = d.n_at(tf, T); a = int(np.searchsorted(d.end[tf], np.datetime64(q["a_t"], "ns"))); lo = max(0, min(a - 20, n - 80))
        op, h, l, cl = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; assert ends[-1] <= T
        for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, cl)):
            col = "#2e9d4e" if cc >= oo else "#d6453d"
            ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        for tk, pk in (("a_t", "a_px"), ("b_t", "b_px")):
            k = int(np.searchsorted(d.end[tf], np.datetime64(q[tk], "ns"))) - lo; ax.plot(k, q[pk], "o", mfc="none", mec="#111", ms=13, mew=1.8)
        ax.plot([a - lo, n - lo + 3], [q["neck_px"]] * 2, color="#6a2fbf", lw=1.8); ax.text(n - lo + 4, q["neck_px"], f"首の線 {q['neck_px']:.3f}", color="#6a2fbf", va="center", fontsize=10)
        E = float(r["入る値段"]); ax.plot(n - lo - 1, E, marker="<" , color="#111", ms=10); ax.text(n - lo + 4, E + (.004 if E >= q["neck_px"] else -.004), f"入る値段 {E:.3f}", va="bottom" if E >= q["neck_px"] else "top", fontsize=10)
        ax.set_xlim(-1, (n - lo) * 1.2); ticks = sorted({int(v) for v in np.linspace(0, n - lo - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([jst(ends[v]) for v in ticks], fontsize=8)
        way = "下" if s > 0 else "上"; name = q["name"].split("(")[0]
        ax.set_title(f"{i}({r['組_合わせ']})  {r['向き']}  {tf[1:]}分足  入る時刻 {jst(T)}(日本時間)\n逆向きの{name}がある。首の線(紫)を{way}へまだ抜けていない → 逆の型は 前「×」・今「まだ」", fontsize=11, loc="left")
    fig.suptitle("実験・観測専用。三角の確かめの後の場面でも、逆向きの首の型を見るようにして答えが替わった所\n" + gate.NOTICE + "。緑=上げの足、赤=下げの足", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 1 - .9 / (3.9 * len(ids))))
    path = root / "docs/research/v7_scenes/step_fs13/FS13_01.png"; path.parent.mkdir(parents=True, exist_ok=True); fig.savefig(path); plt.close(fig); print(path, ids)


def pics2():
    """FS13_02: 決め 81 の 2 場面。入る時刻で引いた 2 本の線。入る時刻までの足だけ。緑=上げ、赤=下げ。日本時間。"""
    import importlib.util
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["IPAGothic"]
    root = C.HERE.parents[1]
    sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    c, _old, _Y, d, _d2, X, _T3, _base = G.context()
    fig, axes = plt.subplots(2, 1, figsize=(13, 10), dpi=85)
    jst = lambda t: str(np.datetime64(t, "m") + np.timedelta64(9, "h"))[5:16].replace("T", " ")
    for ax, i in zip(axes, ("X0405", "X5599")):
        r = c["G"].loc[i].to_dict(); T, s = C.when(r); tf = F.fix_lines(d, X, i)[0]; name, u, l = C.pattern_lines(d, T, tf)
        n = d.n_at(tf, T); first = int(max(u["ln"][0], l["ln"][0])); lo = max(0, min(first - 10, n - 70))
        op, h, lw, cl = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; N = n - lo; assert ends[-1] <= T
        for j, (oo, hh, ll, cc) in enumerate(zip(op, h, lw, cl)):
            col = "#2e9d4e" if cc >= oo else "#d6453d"
            ax.plot([j, j], [ll, hh], color=col, lw=.8); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        vals = []
        for ln in (u["ln"], l["ln"]):
            a = max(lo, int(ln[0])); xs = np.arange(a, n + 1); ys = read.v6h.at(ln, xs); ax.plot(xs - lo, ys, color="#6a2fbf", lw=1.6); vals.append(float(ys[-1]))
        E = float(r["入る値段"]); ax.plot(N, E, marker="<", color="#111", ms=11); ax.text(N + 2, E, f"入る値段 {E:.3f}", va="center", fontsize=11)
        for v, lab, va, x in ((vals[0], "上の線", "bottom", N + 2), (vals[1], "下の線", "top", N + 2 if E - vals[1] > .01 else N + 15)): ax.text(N + 2, v if va == "bottom" else min(v, E - .02 * (ax.get_ylim()[1] - ax.get_ylim()[0]) * 2), f"{lab} {v:.3f}", color="#6a2fbf", va=va, fontsize=10)
        ax.set_xlim(-1, N * 1.2 + 4); ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)}); ax.set_xticks(ticks); ax.set_xticklabels([jst(ends[v]) for v in ticks], fontsize=8)
        ax.set_title(f"{i}  {r['向き']}  {tf[1:]}分足  入る時刻 {jst(T)}(日本時間)\n入る時刻で引いた 2 本の線(紫・{name})の間にまだ居る → この 2 本の見方は ×(線を場面の時刻で引いていた前は ○)", fontsize=11, loc="left")
    fig.suptitle("実験・観測専用。抜けたかを見る 2 本の線を、入る時刻で引くようにした 2 場面(項目全体の答えは前も今も ×)\n" + gate.NOTICE + "。緑=上げの足、赤=下げの足", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, .93))
    path = root / "docs/research/v7_scenes/step_fs13/FS13_02.png"; fig.savefig(path); plt.close(fig); print(path)


if __name__ == "__main__":
    if ARGS[0] == "run": run(int(ARGS[1]), int(ARGS[2]), int(ARGS[3]), "off" in ARGS)
    elif ARGS[0] == "pics": pics()
    elif ARGS[0] == "pics2": pics2()
    else: table("off" in ARGS)
