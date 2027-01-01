"""実験。観測専用 / READY通知不可 / 売買未使用。手順AU: k36_v8・v8_w200・flip_mid_120 を目で確かめる絵(記録だけ。売買の線は描かない)。
場面と番号は手順AR〜AT と同じ。帯1=k36_v7 が行の答えに選んだ帯。帯2・3=残りの近い帯。single の帯が無ければ足す。4時間足の窓200本で行の答えの帯が変わる時は「帯w200」を足す。
python -B step_au_pics.py DIR list / DIR draw AU01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AO = _load("v7stepaupo", HERE / "code/step_ao_pics.py")
T_ = _load("v7stepaupt", HERE / "code/step_au_table.py")
A = T_.A
P = T_.P
Q = T_.Q
G, S, read, np, pd, END, TAB, plt, JST, jst = AO.G, AO.S, AO.read, AO.np, AO.pd, AO.END, AO.TAB, AO.plt, AO.JST, AO.jst
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_au"
COL = ("#1546d0", "#c000c0", "#00803c", "#7a5200", "#444444", "#a00000")


def picks():
    R = pd.concat([G.read_tab(TAB / f"step_au_{n}.csv.gz").assign(src=w) for n, w in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))], ignore_index=True)
    out = []
    for i, k in enumerate(G.read_tab(TAB / "step_ar_key.csv").itertuples()):
        q = R[(R.id == k.id) & (R.src == k.source)]; assert len(q) == 1
        out.append((f"AU{i + 1:02d}", k.pic, next(q.itertuples(index=False))))
    return out


def stop_bars(d, T, s, v, sg):
    """v6 の抜けより前の止め(step_aq.answer と同じ数え方)の足の番号。"""
    _o, h, l, c = d.arr["H1"]; n1 = d.n_at("H1", T); lo, hi = s["lo"], s["hi"]
    i0 = max(1, int(np.searchsorted(d.end["H1"], d.end[s["tf"]][s["a"]], "left"))); end = n1 if v["bi"] is None else min(v["bi"], n1)
    inb = lambda x: (x >= lo - read.Z - 1e-9) & (x <= hi + read.Z + 1e-9)
    q = (inb(l[i0:end]) & (c[i0:end] > hi + 1e-9)) if sg < 0 else (inb(h[i0:end]) & (c[i0:end] < lo - 1e-9))
    idx = np.flatnonzero(q) + i0
    return [int(x) for j, x in enumerate(idx) if j == 0 or x - idx[j - 1] >= 3]


def draw(d, folder, name, arpic, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns"); sg = 1 if m.side == "買い" else -1
    new, L, rep, single, W, w2, new6, new7 = T_.read_all(d, T, sg)
    assert new["k36_v8"] == m.k36_v8 and new["k36_v8_w200"] == m.k36_v8_w200 and new7["k36_v7"] == m.k36_v7
    px = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); ok = A.candidates(L, px, sg)
    wall = lambda s: "" if any(s is x for x in ok) else "(前の壁)"
    rest = [s for s in L if s is not rep][:2 if rep is not None else 3]
    show = ([("帯1★行の答え", rep, rep["v6"])] if rep is not None else [])
    show += [(f"帯{i + 2 if rep is not None else i + 1}{wall(s)}", s, s["v6"]) for i, s in enumerate(rest)]
    if single is not None: show.append(("帯s", single, single["single"]))
    same = lambda a, b: a is not None and b is not None and a["tf"] == b["tf"] and round(a["lo"], 3) == round(b["lo"], 3) and round(a["hi"], 3) == round(b["hi"], 3)
    if w2 is not None and not same(w2, rep): show.append(("帯w200★", w2, w2["v6"]))
    n1 = d.n_at("H1", T); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); _o1, h1, l1, c1 = d.arr["H1"]; e1 = d.end["H1"]
    fig = plt.figure(figsize=(20, 25.5)); ax = [fig.add_axes([.045, y, .93, .197]) for y in (.683, .468, .253)]
    band = (float(m.k31_lo), float(m.k31_hi)) if m.k31_lo else None
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (200, 240, 96)):
        o_, h, l, c, e = G.bars(d, tf, T); n = len(c); a = max(0, n - count); w = n - a
        for i in range(a, n):
            col = "#0a8a3a" if c[i] >= o_[i] else "#c22"; x = i - a
            a_.vlines(x, l[i], h[i], color=col, lw=.7); a_.add_patch(plt.Rectangle((x - .33, min(o_[i], c[i])), .66, max(abs(c[i] - o_[i]), 1e-4), color=col, lw=0))
        ys = [float(l[a:n].min()), float(h[a:n].max())] + [s[k] for _n, s, _v in show for k in ("lo", "hi")]
        pad = .06 * (max(ys) - min(ys)); a_.set_ylim(min(ys) - pad, max(ys) + pad); a_.set_xlim(-2, w * 1.09)
        if band:
            for p in band: a_.axhline(p, color="#e08a00", ls="--", lw=.9, zorder=1)
        if tf == "H4" and w > 60:
            a_.axvline(w - 60.5, color="#555", ls="-.", lw=1); a_.text(w - 60, a_.get_ylim()[1], "ここから右が今の窓60本(絵の全体が200本)", fontsize=11, va="top", color="#333")
        if tf == "H1":
            if n1 >= P.CROSS_N:
                x0 = int(np.searchsorted(e, e1[n1 - P.CROSS_N], "left")) - a
                a_.axvline(x0 - .5, color="#555", ls="-.", lw=1); a_.text(x0, a_.get_ylim()[1], "ここから右の120本でまたいだ回数を数える", fontsize=11, va="top", color="#333")
            if rep is not None:
                for p in (rep["lo"] - rep["v6"]["atr1"], rep["hi"] + rep["v6"]["atr1"]): a_.axhline(p, color=COL[0], ls=":", lw=1.4)
        left = 0
        for k, (bn, s, v) in enumerate(show):
            col = COL[k]; lo, hi = s["lo"] - read.Z, s["hi"] + read.Z
            a_.axhspan(lo, hi, color=col, alpha=.13, zorder=0)
            a_.text(-1.5 + (0 if k == 0 else .06 * w + k * w * .095), (lo + hi) / 2, f"{bn} {v['ans']}", color=col, fontsize=13, va="center", zorder=11, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec=col, lw=.8))
            def put(t, y, **kw):
                nonlocal left
                if t <= e[a - 1 if a else 0]: left += 1; return
                x = min(int(np.searchsorted(e, t, "left")), n - 1) - a; a_.plot(x, y, ls="none", zorder=9, **kw)
            for i in stop_bars(d, T, s, v, sg): put(e1[i], lo if sg < 0 else hi, marker="o", ms=6, mfc="white", mec=col, mew=1.6)
            if v["brk_t"] is not None: put(v["brk_t"], hi if sg < 0 else lo, marker="*", ms=21, mfc=col, mec="black", mew=.8)
            if v["gone"] is not None: put(e1[v["gone"]], float(l1[v["gone"]] if sg < 0 else h1[v["gone"]]), marker="v" if sg < 0 else "^", ms=10, mfc=col, mec="black", mew=.8)
            if v["kr"] is not None: put(e1[v["kr"]], float(h1[v["kr"]] if sg < 0 else l1[v["kr"]]), marker="D", ms=10, mfc=col, mec="black", mew=.8)
        a_.plot(n - 1 - a, now, "o", ms=8, color="black", zorder=10); a_.axhline(now, color="black", lw=.7, ls=":")
        a_.annotate(f"今 {now:.3f}", (n - 1 - a, now), textcoords="offset points", xytext=(14, 0), va="center", fontsize=12, zorder=12, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="black", lw=.6))
        step = max(1, w // 8); a_.set_xticks(range(0, w, step)); a_.set_xticklabels([jst(e[a + i]) for i in range(0, w, step)], fontsize=10)
        a_.set_title(f"{G.I.TFJ[tf]}足 {w}本(日本時間)" + (f"   この絵より左の印 {left}個" if left else ""), loc="left", fontsize=13)
    dash = lambda x: "-" if x == "" else x
    fig.text(.02, .981, f"{name}(= {arpic} と同じ場面)  手順AU   {m.src} {m.id} {m.side} {str(T + JST)[:16].replace('T', ' ')}(日本時間)   記録だけ。売買の線は描いていない", fontsize=16, color="#b00")
    val = lambda k: dash(new[k])
    wb = "候補なし" if w2 is None else f"{G.I.TFJ[w2['tf']]}足 {w2['lo']:.3f}〜{w2['hi']:.3f}" + ("(帯1と同じ)" if same(w2, rep) else "")
    fig.text(.02, .961, f"K36:  v7={new7['k36_v7']}    v8={new['k36_v8']}    v8_w200={new['k36_v8_w200']}    flip_mid_120={val('flip_mid_120')}", fontsize=19, color="#00506a")
    fig.text(.02, .943, f"帯1: 今の値段から{dash('' if rep is None else round(rep['dist_pips'], 1))}pips(1時間足ATR={dash('' if rep is None else round(100 * rep['v6']['atr1'], 1))}pips)   w200 の行の答えの帯: {wb}   flip_mid_120_w200={val('flip_mid_120_w200')}   single={new6['k36_single'] or '(対象の帯なし)'}", fontsize=14, color="#00506a")
    fig.text(.02, .928, f"向き={'買い(昔の天井が床になったか)' if sg > 0 else '売り(昔の床が天井になったか)'}   橙の点線=K31の帯  色の横帯=K36の帯(±3pips込み)  青の点線(1時間足)=帯1の上下に1時間足ATR1つ分", fontsize=13)
    fig.text(.02, .914, f"帯の札=帯ごとの答え(帯s は single の答え)  ○=抜ける前の止め  ★=強い抜け  {'▼' if sg < 0 else '▲'}=はっきり離れた最初の足  ◆=離れた後に戻って止まった一番新しい足  ●=今", fontsize=13)
    y = .228
    fig.text(.02, y, f"v3a の近い帯 {len(L)}本、描いた帯 {len(show)}本。時刻は足の終わり。しきい値(AIの仮): もみ合い=cross_zone {P.MOMI}回以上 / 広い=4時間足ATRの{P.WIDE}倍より大 / recross は答えに使わない", fontsize=12.5)
    for k, (bn, s, v) in enumerate(show):
        z = v["z"]; g = lambda f: "-" if z[f] == "" else z[f]; t = lambda i: "無し" if i is None else jst(e1[i])
        head = f"{bn} single={v['ans']}" if bn == "帯s" else f"{bn} 帯の答え={v['ans']} flip_mid_120={T_.flips(d, T, s)}"
        a1_ = (f"{head}  {G.I.TFJ[s['tf']]}足 {s['lo']:.3f}〜{s['hi']:.3f}  幅{v['width']}pips({v['watr']}倍)  cross={v['cross']} zone={v['cross_zone']} near={v['cross_near']}  止め{v['stops']}回  "
               f"今の距離{v['dist_now']}pips  recross_after_break={dash(A.recross(d, T, sg, s['lo'], s['hi'], v['bi']))}")
        a2_ = f"      強い抜け {'なし' if v['brk_t'] is None else jst(v['brk_t'])}   はっきり離れた {t(v['gone'])}   戻って止まった足 {t(v['kr'])}   またぎ・幅を見る前の答え={v['base']}"
        a3_ = f"      手前から={g('hold_from_near')}  手前半分で終値={g('hold_reject')}  戻ってからの本数={dash(v['age'])}  離れた一番遠く={dash(v['leave'])}pips"
        for i, tx in enumerate((a1_, a2_, a3_)): fig.text(.02, y - .0105 - k * .0325 - i * .0099, tx, fontsize=12, color=COL[k])
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, m.id, new["k36_v8"], new["k36_v8_w200"], new["flip_mid_120"], p.stat().st_size)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    Y = picks()
    if cmd == "list":
        T = pd.DataFrame([dict(pic=n, ar=a, source=r.src, id=r.id, time_utc=r.time_utc, side=r.side, v7=r.k36_v7, v8=r.k36_v8, v8_w200=r.k36_v8_w200, flip_mid_120=r.flip_mid_120) for n, a, r in Y])
        T.to_csv(TAB / "step_au_key.csv", index=False)
    if cmd == "draw":
        m1, c = S.load(Q.A.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, arpic, m in Y:
            if name in sys.argv[3:]: draw(d, folder, name, arpic, m)
