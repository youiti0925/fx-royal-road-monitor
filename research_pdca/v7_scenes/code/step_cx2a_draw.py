"""手順CX-2a の絵(線の場面)。step_cx2a_pics.py draw から呼ぶ。勝ち負けは計算しない。"""
import pickle
import re
import sys
from collections import namedtuple
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import picture_gate as PG  # noqa: E402  入る・損切り・利確の門


class Ctx:
    def __init__(self, P):
        self.P = P; C1, np, rd = P.C1, P.np, P.rd
        self.J = P._load("cx2aj", "step_cu_join.py")
        self.BB6 = P._load("cx2abb6", "step_bb6_table.py"); self.BC5 = P._load("cx2abc5", "step_bc5_table.py"); self.BI3 = P._load("cx2abi3", "step_bi3_table.py")
        self.d = P._load("cx2ak", "step_bk4_keypoints.py").A.load()[2]
        self.I, self.read = self.BB6.I, self.BI3.read
        one = lambda f: rd(f).set_index("id")
        self.M = P._load("cx2abm3", "step_bm3_inputs.py"); self.bi2 = one("step_bi2_table.csv.gz")
        self.X = one(C1.ITEMS); self.c2b = one("step_cx2b_cols.csv.gz"); self.join = one("step_cu_join.csv.gz"); self.bm3 = one("step_bm3_items.csv.gz")
        self.it = P.pd.concat([rd("items45_halfyear.csv.gz"), rd("items45_2y_extra.csv.gz")]).set_index("id")
        self.bc = P.pd.concat([rd("step_bc_halfyear.csv.gz"), rd("step_bc_2y_extra.csv.gz")]).set_index("id")
        self.rows = {}
        for name in ("halfyear", "2y_extra"):
            A, V = self.BC5.B.rows_of(name)
            for r, v in zip(A.itertuples(), V.itertuples()): self.rows[r.id] = (r, v)
        sys.modules.setdefault("read", self.read)
        self.facts = pickle.loads((P.WORK / "facts_scene.pkl").read_bytes())


def draw(K, no):
    P = K.P; np, plt, C1, JST = P.np, P.plt, P.C1, P.JST
    d, I, read = K.d, K.I, K.read
    i = P.ids([no])[0]; x = K.X.loc[i]; F = K.facts[i]; q = K.join.loc[i]
    sg = 1 if x["向き"] == "買い" else -1; up = sg > 0
    Ts = np.datetime64(F["T"], "ns"); Te = np.datetime64(x["入る時刻_utc"], "ns")
    E, stop, tp = (float(x[k]) for k in ("入る値段", "損切り", "利確"))
    rep = F["rep"]; ev = F["ev"]; ln = F["ln"]; ltf, stf = F["ltf"], F["stf"]; f = F["F"]
    differ = [k for k in P.KS if k != "K23" and F["A"].get(k) not in (None, x[k])]   # K23 の表は手順CL の決まり。下で作り直して比べる
    J = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足", "D": "日足"}
    stamp = lambda t: str(np.datetime64(t, "ns") + JST)[5:16].replace("T", " ")

    fig = plt.figure(figsize=(24, 14), dpi=72)
    axes = [fig.add_axes([.027 + c * .31, .53 - r * .47, .25, .40]) for r in (0, 1) for c in (0, 1)]

    def panel(ax, tf, a, Tend, title):
        """絶対番号 a から Tend までに閉じた足。x = 絶対番号 - a。"""
        o, h, l, c = d.arr[tf]; end = d.end[tf]; n = int(np.searchsorted(end, Tend, "right")); a = max(0, a)
        C1.candles(ax, o[a:n], h[a:n], l[a:n], c[a:n], end[a:n], slice(5, 16) if tf != "D" else slice(2, 10))
        lo, hi = l[a:n].min(), h[a:n].max(); pad = (hi - lo) * .08; ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(-1, n - a + 1)
        ax.set_title(title, fontsize=10.5, loc="left")
        return a, n, h, l

    def lab(ax, v, word, col, n, ls="-", lw=1.1): C1.level(ax, v, word, col, n, ls, lw)

    def xpos(tf, t, a):
        """時刻 t(5分足の時刻)が入る足の位置。"""
        return int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "right")) - a

    def curve(ax, a, n, fun, col, lw=1.4, ls="-", z=3):
        xs = np.arange(0, n - a + 1); ax.plot(xs, [fun(a + k) for k in xs], color=col, lw=lw, ls=ls, zorder=z)

    # ---- 1: 場面の線(線の足) ----
    e5 = d.end["M5"]
    slant = rep["type"] == "1" and ln is not None
    if slant:
        born, N = ev["born"], ev["N"]; ia, pa, ib = int(ln[0]), float(ln[1]), int(ln[2]); slope = float(ln[3]); touch = list(ln[4]) if len(ln) > 4 else []
        a0 = min(born - N, ia) - 3
    else:
        a0 = int(np.searchsorted(d.end[ltf], Ts, "right")) - 100
    ax = axes[0]
    a, n, h, l = panel(ax, ltf, a0, Te, f"1) 場面の線({J[ltf]}) {q.line_kind}" + (f"  窓 {N}本" if slant else ""))
    if slant:
        val = lambda k: float(read.v6h.at(ln, k)); curve(ax, a, n, val, "#222222")
        for k, px, w in ((ia, pa, "端1"), (ib, pa + slope * (ib - ia), "端2")):
            ax.plot(k - a, px, "o", ms=9, mfc="none", mec="#c62828", mew=2, zorder=4); ax.annotate(w, (k - a, px), (0, 10 if up else -14), textcoords="offset points", ha="center", fontsize=9, color="#c62828")
        for m, k in enumerate(touch): ax.plot(k - a, (h if up else l)[k], "D", ms=7, color="#2e7d32", zorder=4); ax.annotate(f"触{m + 1}", (k - a, (h if up else l)[k]), (0, 8 if up else -14), textcoords="offset points", ha="center", fontsize=8.5, color="#2e7d32")
        ax.axvline(born - N - a, color="#6d4c41", lw=1, ls=":"); ax.text(born - N - a, .01, "窓の始まり", fontsize=8, color="#6d4c41", transform=ax.get_xaxis_transform())
        # 窓の一番外
        seg = (h if up else l)[born - N:born]; kx = born - N + int(np.argmax(seg) if up else np.argmin(seg))
        ax.plot(kx - a, (h if up else l)[kx], "*", ms=12, color="#ff8f00", zorder=4); ax.annotate("窓の一番外", (kx - a, (h if up else l)[kx]), (8, 4), textcoords="offset points", fontsize=8.5, color="#e65100")
    else:
        lab(ax, float(q.line_px_entry), "場面の線", "#222222", n - a)
    # K27 の箱
    k27 = f.get("k27")
    if k27 and k27.get("k27_brk"):
        brk = np.datetime64(k27["k27_brk"], "ns"); ref = d.n_at(k27["k27_line_tf"], brk - np.timedelta64(5, "m"))
        if k27["k27_line_tf"] == ltf:
            _o, hh, ll, _c = d.arr[ltf]
            for z0, z1, col, w in ((ref - 20, ref - 10, "#90a4ae", "前の10本"), (ref - 10, ref, "#0288d1", "抜ける前10本")):
                lo, hi = ll[z0:z1].min(), hh[z0:z1].max()
                ax.add_patch(plt.Rectangle((z0 - a - .5, lo), z1 - z0, hi - lo, fill=False, ec=col, lw=1.6, zorder=3.5))
                ax.text(z1 - a, lo if z1 == ref else hi, f"K27 {w} {100 * (hi - lo):.1f}p", fontsize=8.5, color=col, va="top" if z1 == ref else "bottom", ha="right")

    # ---- 2: 引ける線の全部(場面の足) ----
    ax = axes[1]
    ref = d.n_at(stf, np.datetime64(rep["time_utc"], "ns") - np.timedelta64(5, "m"))
    owner = {}
    for W in I.v6h.WINDOWS:
        for k, v in K.BI3.owner(d, stf, up, ref, W).items(): owner.setdefault(k, v)
    real = {k: v for k, v in owner.items() if v["touches"] >= 2 or v["within"] >= 2}
    a1 = min([k[0] for k in real] + [ref - 80]) - 3
    a, n, h, l = panel(ax, stf, a1, Ts, f"2) {J[stf]}: 所有者の引き方で引ける線(K18・K20)と型の線(K25)・今の斜めの線(K22)")
    base = d.arr[stf][1] if up else d.arr[stf][2]
    cnt = {}
    for (ka, kb), v in sorted(real.items()):
        why = K.BI3.why_lost(v); cnt[why or "残った"] = cnt.get(why or "残った", 0) + 1
        col, ls, lw = ("#2e7d32", "-", 1.8) if not why else ("#c9a227", ":", 1.1) if why == "後で割れた" else ("#9e9e9e", "--", .9)
        price = lambda k, ka=ka, v=v: float(base[ka] + sg * v["slope"] * (k - ka))
        xs = np.arange(ka, n); ax.plot(xs - a, [price(k) for k in xs], color=col, ls=ls, lw=lw, zorder=3.8 if not why else 1.5)
        ax.plot([ka - a, kb - a], [base[ka], base[kb]], ".", color=col, ms=6, zorder=2)
    # K25: 数える表と同じ2本(step_bm3_inputs.line_pattern と同じ作り方)
    k25t = "場面の足に狭まる型の2本が無い"
    name25 = K.bm3.at[i, "pattern_name"]
    if name25 and K.M.isline(name25) and i in K.rows:
        r25, _v = K.rows[i]; itf = K.it.at[i, "tf"]; T25 = np.datetime64(r25.time_utc, "ns"); M_ = K.M
        pq = M_.read.pattern(d, T25, itf); kinds = K.bi2.at[i, "k38_lines"]
        LL = dict(upper=[], lower=[]) if kinds.startswith("型の2本") else M_.read.slants(d, T25, itf)
        M_.read.add_pattern_lines(d, T25, itf, LL, pq); U_, D_ = LL["upper"][0], LL["lower"][0]
        for e_, w in ((U_, "K25 上の線"), (D_, "K25 下の線")):
            pl = e_["ln"]; z = int(np.searchsorted(d.end[itf], Ts, "right"))
            if itf == stf:
                curve(ax, a, n, lambda k, pl=pl: float(read.v6h.at(pl, k)) if k >= pl[0] else np.nan, "#7b1fa2", 1.8, z=3.5)
                ax.annotate(f"{w}: {e_['state']}", (n - a, float(read.v6h.at(pl, n))), (-6, 12 if "上" in w else -16), textcoords="offset points", fontsize=8.5, color="#7b1fa2", ha="right")
                lo_, hi_ = ax.get_ylim(); v_ = float(read.v6h.at(pl, n)); m_ = (hi_ - lo_) * .05; ax.set_ylim(min(lo_, v_ - m_), max(hi_, v_ + m_))
        mine = U_ if sg > 0 else D_
        k25t = f"{name25}({J[itf]}・{kinds})。上の線={U_['state']} 下の線={D_['state']} → 入る向き({'上' if sg > 0 else '下'})の線を{'抜けたので○' if mine['state'] not in ('抜けていない', '抜け失敗') else '抜けていないので×'}"
        if kinds.startswith("型なし"): k25t += "。型の読みは「なし」。今の斜めの上と下の線が狭まる組なので型として扱う(BM3)"
        if "型の線:" in str(q.line_kind) and name25 not in str(q.line_kind): k25t += "。見出しの型の名前は前の付け方で、K25 は線の傾きで付け直した名前"
    Sl = read.slants(d, Ts, stf)
    A5 = float(d.X["atr"]["M5"][d.n_at("M5", Ts) - 1]); now = float(d.arr["M5"][3][d.n_at("M5", Ts) - 1])
    for e in Sl["upper"] + Sl["lower"]:
        v = float(read.v6h.at(e["ln"], d.n_at(stf, Ts))); lo, hi = ax.get_ylim()
        if lo <= v <= hi: ax.plot(n - a, v, "<", ms=10, color="#00838f", zorder=5)
    ax.add_patch(plt.Rectangle((n - a - 1.5, now - 2 * A5), 2.5, 4 * A5, color="#00acc1", alpha=.25, zorder=0))
    ax.text(.01, .99, "緑=残った線 灰=条件で消えた線 黄点線=後で割れた(数えない) 紫=型の線\n青い三角=今の斜めの線の値 水色の帯=今の値段±2×5分足ATR(K22)", transform=ax.transAxes, fontsize=8.5, va="top")

    # ---- 3: 5分足の帯と反転の足(K24) ----
    ax = axes[2]
    R = namedtuple("R", list(rep))(**rep)
    xx, ee = K.BB6.N.moment(d, R, Ts)
    back = int(np.searchsorted(e5, np.datetime64(ee["back_t"], "ns"), "left")) if ee.get("back_t") else d.n_at("M5", Ts) - 1
    brk = int(np.searchsorted(e5, np.datetime64(ee["brk_t"], "ns"), "left"))
    a = max(0, min(brk - 12, back - 60)); nE = int(np.searchsorted(e5, Te, "right"))
    a, n, h, l = panel(ax, "M5", a, Te, f"3) 5分足: 線の帯に戻って反転したか(K24) {q.line_kind}")
    w = float(I.line_band(xx)); line = I._after_break(xx, ee)[2]
    xs = np.arange(a, n); lv = np.array([line(min(k, d.n_at("M5", Ts) - 1)) for k in xs])
    ax.plot(xs - a, lv, color="#222222", lw=1.2, zorder=2.5); ax.fill_between(xs - a, lv - w, lv + w, color="#fdd835", alpha=.35, zorder=.5)
    touch_j, hits, _info = K.BB6.pushes(d, xx, ee, back, w, w)
    kc = I.confirm_bar(xx)
    mark = lambda j, word, col, off: (ax.annotate(word, (j - a, (l if up else h)[j]), (0, off), textcoords="offset points", ha="center", fontsize=9, color=col, arrowprops=dict(arrowstyle="->", color=col, lw=1)) if j is not None and a <= j < n else None)
    off = -30 if up else 30
    mark(brk, "抜け", "#1565c0", off); mark(kc, "確かめ", "#6d4c41", int(off * 1.7)); mark(touch_j, "帯に戻る", "#e65100", int(off * 2.4))
    for j in hits["05"]: ax.plot(j - a, (l if up else h)[j], "^" if up else "v", ms=10, color="#d50000", zorder=5)
    if hits["05"]: mark(hits["05"][0], "反転の足", "#d50000", -off)
    lo, hi = ax.get_ylim(); lo, hi = min(lo, stop, E), max(hi, stop, E); pad = (hi - lo) * .1; ax.set_ylim(lo - pad, hi + pad)
    lab(ax, E, PG.entry_label(sg, E, stop, tp), "#1b5e20", n - a, "--"); lab(ax, stop, "損切り", "#c62828", n - a, "-."); lab(ax, tp, "利確", "#6a1b9a", n - a, "-.")
    C1.labels(ax)

    # ---- 4: 水平の線の4条件(K23) ----
    ax = axes[3]
    r, v = K.rows[i]; T0 = np.datetime64(r.time_utc, "ns")
    L = K.BC5.N.lines2(d, T0, sg, r, v)
    got = []
    for key, item in L.items():
        tf, px, lt = item[:3]; s2 = L["a"][0] if "a" in L else tf
        o, info = K.BC5.count5(d, T0, tf, px, lt, sg, s2)
        m = K.BC5.N.measure(d, T0, tf, px, sg, lt); sc = I.score4(d, T0, tf, px); ball = K.BC5.T3.breaks_all(d, tf, px, m["C"])[0]
        g = info[("1", "k05")][0]
        got.append(dict(key=key, tf=tf, px=px, n=o["n_1_k05"], f=(sc["f"][0], len(g) >= 3, sc["f"][2], ball < 3), stops=len(g), breaks=ball, g=g, name=item[3] if len(item) > 3 else ""))
    want = ["a", "b", "c1h", "c4h", "cyen", "d"]
    got = [g for g in got if g["key"] in want]
    main_tf = (next((g for g in got if g["key"] == "a"), got[0]))["tf"]
    main = next((g for g in got if g["key"] == "a"), got[0])
    tf = main["tf"]; firsts = [t[0]["first"] for g in got if g["tf"] == tf for t in g["g"]]
    n4 = d.n_at(tf, T0); a4 = max(0, n4 - 600, min(firsts + [n4 - 80]) - 5)
    a, n, h, l = panel(ax, tf, a4, T0, f"4) {J[tf]}: 水平の線の4条件(K23)。丸=その線で止まった点")
    cols = dict(a="#c62828", b="#1565c0", c1h="#ef6c00", c4h="#2e7d32", cyen="#6a1b9a", d="#455a64")
    out_n = {}
    name = dict(a="場面の水平の線", b="参考:先の壁", c1h="参考:1時間の山谷", c4h="参考:4時間の山谷", cyen="参考:キリ番", d="役割が変わった帯")
    for g in got:
        col = cols[g["key"]]
        lab(ax, g["px"], f"{name[g['key']]}({J[g['tf']][:-1]}) {g['n']}/4", col, n - a, "-" if g["key"] == "a" else "--")
        if g["tf"] == tf:
            for t in g["g"]:
                k = t[0]["first"]
                if a <= k < n: ax.plot(k - a, g["px"], "o", ms=7, mfc="none", mec=col, mew=1.5, zorder=4)
                else: out_n[g["key"]] = out_n.get(g["key"], 0) + 1
        if g["key"] == "d":
            m_ = re.search(r"帯 ([\d.]+)〜([\d.]+)", g["name"])
            if m_: ax.axhspan(float(m_[1]), float(m_[2]), color=col, alpha=.18, zorder=0)
    C1.labels(ax)
    for ax_ in (axes[0], axes[1]): C1.labels(ax_)

    # ---- 右の列 ----
    k20, k22, k25 = f.get("k20", {}), f.get("k22", {}), f.get("k25", {})
    why = lambda k: K.it.at[i, k + "_why"]
    ends = "" if not slant else f"端1 {stamp(ev['a_t'])} {pa:.3f} / 端2 {stamp(ev['b_t'])} {pa + slope * (ib - ia):.3f} / 端の間 {ib - ia}本 / 間の触れ {len(touch)}回"
    na = "場面の線が水平・首の線なので対象外"
    ga = next((g for g in got if g["key"] == "a"), None); gd = next((g for g in got if g["key"] == "d"), None)
    dist, near = None, False
    if gd is not None:
        A1 = float(read.atr_i(d, "H1", d.n_at("H1", T0) - 1 - d.off.get("H1", 0))); dist = abs(E - gd["px"]) / A1; near = dist < 1 - 1e-9
    calc23 = "対象外" if ga is None and not near else "○" if (ga is not None and ga["n"] == 4) or (near and gd["n"] == 4) else "×"
    if calc23 != x["K23"]: differ.append(f"K23(作り直し{calc23})")
    K23t = " / ".join(f"{name[g['key']]} {g['px']:.3f}: {''.join('○' if t else '×' for t in g['f'])}(止め{g['stops']}回{'・うち画面の左の外に' + str(out_n[g['key']]) + '回' if g['key'] in out_n else ''}{'・丸は' + J[g['tf']] + 'なので描いていない' if g['tf'] != main_tf else ''} 抜け{g['breaks']}回)" for g in got)
    K23head = ("" if ga is not None else "場面に水平の線は無い(斜めの線だけ)。") + ("役割が変わった帯は無い。" if gd is None else f"役割が変わった帯は入る値段から1時間足ATR{dist:.2f}本→{'数える' if near else '離れているので数えない'}。")
    if slant and any(g["key"] == "a" for g in got): K23t = "場面の線は斜めだが4条件は水平の線の決まりなので、同じ場面にある水平の線(別の線)で数える。" + K23t
    hit_t = "、".join(stamp(e5[j]) for j in hits["05"][:3]) or "なし"
    c2 = K.c2b.loc[i]
    x = x.copy(); x["K25"] = c2.K25_fix
    if c2.K25_src:
        jp = lambda t: "無し" if not t else stamp(np.datetime64(t, "ns"))
        judge = (f"対象外: {c2.K25_why_na}" if c2.K25_fix == "対象外" else
                 f"{c2.K25_brk_line}の線(入る向き{'と同じ' if c2.K25_brk_line == ('上' if sg > 0 else '下') else 'の反対'})を交わる前に抜けた→{c2.K25_fix}" if c2.K25_brk_line else "抜けず、交わってもいない(中)→×")
        k25t = (f"{judge}。抜けた足 {c2.K25_brk_line or ''}{jp(c2.K25_brk_t)} / 2本が交わる {jp(c2.K25_cross_t)}(日本時間)。1回目の直し {c2.K25_fix1}・元の答え {c2.K25_pair}。" + k25t.split(" → 入る向き")[0].split("。上の線=")[0] +
                f"。入る時刻の値は上の線 {float(c2.K25_upper_at_entry):.3f}・下の線 {float(c2.K25_lower_at_entry):.3f}")
    rows = [
        ("K17", na if x["K17"] == "対象外" else ends, "斜め: 窓の一番外の山谷から始まる(終わり側でもよい)・端の間20本以上・端を除く触れ2回以上で○"),
        ("K18", na if x["K18"] == "対象外" else why("K18"), "同じ窓で引ける線の中で、一番急か一番外から始まる線なら○(どちらか)"),
        ("K20", f"{stf} で引ける線 {len(real)}本: " + "、".join(f"{k} {v}本" for k, v in cnt.items()), "触れの間の決まりか、端の間の終値割れで消えた線が1本も無ければ○(後で割れた線は数えない)。K18 の本数と違うのは、K18 は場面の線の窓1つで触れ2回以上の線だけ、K20 は210・120・60本の窓を全部足し、間4本の決まりで消える線も数えるため"),
        ("K22", f"{x.get('K22_by', '') or K.bm3.at[i, 'K22_by'] or ('場面の線が斜め' if slant else '場面の線は水平・首')} / 斜めの線までの距離 {k22.get('k22_slant_dist_atr5', '') or '線が無い'}×5分足ATR({k22.get('k22_atr5_pips', '')}pips)", "場面の線が斜めなら○。ほかは今の斜めの線が2×5分足ATR以内なら○(2はAIの仮)"),
        ("K23", f"{K23head}印は順に 上の足で引ける・止め3回以上・キリ番・抜け3回未満。{K23t}", "数える線は場面の水平の線(首)と、役割が変わった帯(入る値段から1時間足ATR1本より近い時)だけ。どちらかが4条件そろえば○。どちらも無ければ対象外。ほかの線は参考(手順CL)"),
        ("K24", f"帯=線±{100 * w:.1f}pips(0.25×場面の足ATR)。抜け {stamp(ee['brk_t'])} / 帯に戻った足 {stamp(e5[touch_j]) if touch_j is not None else 'なし'} / 反転の足 {hit_t}", "抜けた後、帯に戻り、終値が帯の外で、線の側のひげが実体の半分以上の足があれば○。まだ戻っていなければ「まだ」"),
        ("K25", k25t, "2本が交わる前に入る向きの線を抜けていれば○、反対の線なら×、抜けず交わってもいなければ中で×。抜ける前に交わった・抜けないまま交わっている・型が無いは対象外。型の名前の無い組は、抜けた時刻までに両方の線に触れ、狭まる形の時だけ型"),
        ("K27", "抜けが無い" if not k27 else f"(1)ため: 抜ける前10本÷前の10本の値幅={k27['k27_squeeze_ratio_10']}→{k27['k27_squeeze_10']} (2)上の足と同じ向き={k27['k27_dir_brk']} (3)線の先の損切り(線の触れ以外の山谷){k27['k27_stops_other_n']}個→{k27['k27_stops_other']}", "3つ全部○なら○(10本はAIの仮)"),
    ]
    y = .94
    for key, measured, rule in rows:
        val = x[key]; colr = "#1b5e20" if val == "○" else "#c62828" if val == "×" else "#6d4c41"
        fig.text(.638, y, f"{key} {val}", fontsize=13, color=colr, va="top", fontweight="bold")
        for t in C1.chunks(str(measured), 58)[:10]: fig.text(.69, y, t, fontsize=9.5, va="top"); y -= .0125
        for t in C1.chunks("決: " + rule, 58): fig.text(.69, y, t, fontsize=9, va="top", color="#555555"); y -= .0118
        y -= .012
    assert y > 0, y
    jst = lambda t: str(t + JST)[:16].replace("T", " ")
    fig.text(.008, .975, f"CX2a_{no:02d}  {i}  {x['向き']}  {q.line_kind}  場面の足 {stf}・線の足 {ltf}  入る {jst(Te)}(日本時間) {E:.3f}   {PG.headline(sg, E, stop, tp)}", fontsize=15)
    fig.text(.008, .953, f"足は描く時刻までに閉じた物だけ(後の足は無い)。判定の時刻 {jst(Ts)}。○×の表: {C1.ITEMS}" + (f"  ※作り直した答えと表が違う項目: {differ}" if differ else ""), fontsize=10, color="#555555")
    P.OUT.mkdir(parents=True, exist_ok=True); p = P.OUT / f"CX2a_{no:02d}_k25v2.png"; fig.savefig(p); plt.close(fig)
    from PIL import Image  # 300KB 以下にする(色の数を減らす。大きさは変えない)
    Image.open(p).convert("RGB").quantize(96, dither=Image.Dither.NONE).save(p, optimize=True)
    print(p.name, i, p.stat().st_size, "違う項目", differ)

