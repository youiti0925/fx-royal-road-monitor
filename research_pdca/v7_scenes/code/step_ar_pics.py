"""実験。観測専用 / READY通知不可 / 売買未使用。手順AR: k36_v5 を目で確かめる絵(記録だけ。売買の線は描かない)。
選び方(固定): AR01〜75 = AQ01〜75 と同じ行・同じ順。AR76〜99 = これまでの step_*_key.csv で絵にした波(K31 の脚)以外から、k36_v5 が ○・もみ合い・その他 を各8枚、時刻順に等間隔(同じ波は2枚まで)。結果や良し悪しでは選ばない。
帯は v3a を3本まで(○→まだ→割れた→×、近い順)。v5 の答えの帯、v4 をそろえた帯がその中に無ければ足す。
python -B step_ar_pics.py DIR list / DIR draw AR01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AO = _load("v7steparpo", HERE / "code/step_ao_pics.py")
R_ = _load("v7steparpt", HERE / "code/step_ar_table.py")
Q = R_.Q
G, S, read, np, pd, END, TAB, plt, JST, jst = AO.G, AO.S, AO.read, AO.np, AO.pd, AO.END, AO.TAB, AO.plt, AO.JST, AO.jst
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_ar"
COL = ("#1546d0", "#c000c0", "#00803c", "#7a5200", "#444444", "#a00000")


def picks(log=print):
    R = pd.concat([G.read_tab(TAB / f"step_ar_{n}.csv.gz").assign(src=w) for n, w in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))], ignore_index=True)
    R = R.sort_values(["time_utc", "side", "id"], kind="stable")
    wave = lambda r: (r.k31_leg_from_t, r.k31_leg_to_t)
    out = []
    for i, k in enumerate(G.read_tab(TAB / "step_aq_key.csv").itertuples()):
        q = R[(R.id == k.id) & (R.src == k.source)]; assert len(q) == 1
        out.append((f"AR{i + 1:02d}", f"AQ と同じ場面({k.pic})", next(q.itertuples(index=False))))
    used = set()
    for p in sorted(TAB.glob("step_*_key.csv")):
        if p.name == "step_ar_key.csv": continue
        K = G.read_tab(p)
        if not {"time_utc", "side"} <= set(K.columns): continue
        for k in K.itertuples():
            q = R[(R.time_utc == k.time_utc) & (R.side == k.side)]
            used |= {wave(r) for r in q.itertuples()}
    free = R[(R.k31_leg_from_t != "") & np.array([wave(r) not in used for r in R.itertuples()], dtype=bool)]
    count, taken = {}, set()
    for tag, mask in (("k36_v5=○", free.k36_v5 == "○"), ("k36_v5=もみ合い", free.k36_v5 == "もみ合い"), ("k36_v5=その他", ~free.k36_v5.isin(["○", "もみ合い"]))):
        q = list(free[mask].itertuples(index=False)); got = 0
        for i in AO.AM.even(list(range(len(q))), 8):
            for j in list(range(i, len(q))) + list(range(i - 1, -1, -1)):
                r = q[j]
                if (r.src, r.id) not in taken and count.get(wave(r), 0) < 2:
                    taken.add((r.src, r.id)); count[wave(r)] = count.get(wave(r), 0) + 1; got += 1
                    out.append((f"AR{len(out) + 1:02d}", f"見ていない波 {tag}(時刻順に等間隔)", r)); break
        log(tag, "欲しい 8 取った", got, "候補の行", len(q), "候補の波", len({wave(r) for r in q}))
    return out


def draw(d, folder, name, label, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns"); sg = 1 if m.side == "買い" else -1
    o, new, La, rep = R_.read_all(d, T, sg); ansa = La[0]["ans"] if La else "×"
    assert ansa == m.k36_v3a and o["k36_v4"] == m.k36_v4 and new["k36_v5"] == m.k36_v5 and str(new["k36_v5_cross"]) in (str(m.k36_v5_cross), str(m.k36_v5_cross)[:-2])
    show = [("帯" + str(i + 1), s) for i, s in enumerate(La[:3])]
    for bn, x in (("帯v5", rep), ("帯v4", next((s for s in La if s["pass4"]), None))):
        if x is not None and all(x is not s for _n, s in show): show.append((bn, x))
    now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); _o1, h1, l1, c1 = d.arr["H1"]; e1 = d.end["H1"]; n1 = d.n_at("H1", T)
    fig = plt.figure(figsize=(20, 24)); ax = [fig.add_axes([.045, y, .93, .205]) for y in (.675, .45, .225)]
    band = (float(m.k31_lo), float(m.k31_hi)) if m.k31_lo else None
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (200, 240, 96)):
        o_, h, l, c, e = G.bars(d, tf, T); n = len(c); a = max(0, n - count); w = n - a
        for i in range(a, n):
            col = "#0a8a3a" if c[i] >= o_[i] else "#c22"; x = i - a
            a_.vlines(x, l[i], h[i], color=col, lw=.7); a_.add_patch(plt.Rectangle((x - .33, min(o_[i], c[i])), .66, max(abs(c[i] - o_[i]), 1e-4), color=col, lw=0))
        ys = [float(l[a:n].min()), float(h[a:n].max())] + [s[k] for _n, s in show for k in ("lo", "hi")]
        pad = .06 * (max(ys) - min(ys)); a_.set_ylim(min(ys) - pad, max(ys) + pad); a_.set_xlim(-2, w * 1.09)
        if band:
            for p in band: a_.axhline(p, color="#e08a00", ls="--", lw=.9, zorder=1)
        if tf == "H1" and n1 - R_.CROSS_N >= 0:
            x0 = int(np.searchsorted(e, e1[n1 - R_.CROSS_N], "left")) - a
            a_.axvline(x0 - .5, color="#555", ls="-.", lw=1); a_.text(x0, a_.get_ylim()[1], "ここから右の120本でまたいだ回数を数える", fontsize=11, va="top", color="#333")
        left = 0
        for k, (bn, s) in enumerate(show):
            col = COL[k]; lo, hi = s["lo"] - read.Z, s["hi"] + read.Z; v = s["v5"]
            a_.axhspan(lo, hi, color=col, alpha=.13, zorder=0)
            a_.text(-1.5 + k * w * .085, (lo + hi) / 2, f"{bn[:3]} {v['ans']}", color=col, fontsize=13, va="center", zorder=11, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec=col, lw=.8))
            def put(t, y, **kw):
                nonlocal left
                if t <= e[a - 1 if a else 0]: left += 1; return
                x = min(int(np.searchsorted(e, t, "left")), n - 1) - a; a_.plot(x, y, ls="none", zorder=9, **kw)
            for i in s["stops_i"]: put(e1[i], lo if sg < 0 else hi, marker="o", ms=6, mfc="white", mec=col, mew=1.6)
            if s["brk_t"] is not None: put(s["brk_t"], hi if sg < 0 else lo, marker="*", ms=21, mfc=col, mec="black", mew=.8)
            if v["gone"] is not None: put(e1[v["gone"]], float(l1[v["gone"]] if sg < 0 else h1[v["gone"]]), marker="v" if sg < 0 else "^", ms=10, mfc=col, mec="black", mew=.8)
            if v["kr"] is not None: put(e1[v["kr"]], float(h1[v["kr"]] if sg < 0 else l1[v["kr"]]), marker="D", ms=10, mfc=col, mec="black", mew=.8)
            if s["kr"] is not None and s["kr"] != v["kr"]: put(e1[s["kr"]], float(h1[s["kr"]] if sg < 0 else l1[s["kr"]]), marker="D", ms=13, mfc="none", mec=col, mew=1.8)
        a_.plot(n - 1 - a, now, "o", ms=8, color="black", zorder=10); a_.axhline(now, color="black", lw=.7, ls=":")
        a_.annotate(f"今 {now:.3f}", (n - 1 - a, now), textcoords="offset points", xytext=(14, 0), va="center", fontsize=12, zorder=12, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="black", lw=.6))
        step = max(1, w // 8); a_.set_xticks(range(0, w, step)); a_.set_xticklabels([jst(e[a + i]) for i in range(0, w, step)], fontsize=10)
        a_.set_title(f"{G.I.TFJ[tf]}足 {w}本(日本時間)" + (f"   この絵より左の印 {left}個" if left else ""), loc="left", fontsize=13)
    dash = lambda x: "-" if x == "" else x
    fig.text(.02, .981, f"{name}  手順AR   {m.src} {m.id} {m.side} {str(T + JST)[:16].replace('T', ' ')}(日本時間)   記録だけ。売買の線は描いていない", fontsize=16, color="#b00")
    fig.text(.02, .960, f"K36:  v4={m.k36_v4}   v5={m.k36_v5}    v5の帯: またいだ回数(120本)={dash(new['k36_v5_cross'])}   帯の幅={dash(new['k36_v5_width'])}pips(4時間足ATRの{dash(new['k36_v5_width_atr'])}倍)   v3a={ansa}", fontsize=17, color="#00506a")
    fig.text(.02, .943, f"選んだ組: {label}    K31 の h={m.k31_h}  g={m.k31_g}", fontsize=13)
    fig.text(.02, .927, f"向き={'買い(昔の天井が床になったか)' if sg > 0 else '売り(昔の床が天井になったか)'}   橙の点線=K31の帯  色の横帯=K36の帯(±3pips込み)  帯の札=v5の答え  ○=抜ける前の止め  ★=強い抜け", fontsize=13)
    fig.text(.02, .913, f"{'▼' if sg < 0 else '▲'}=はっきり離れた最初の足  ◆=離れた後に戻って来て止まった一番新しい足(v5)  白抜き◇=v3a/v4 が数えた足(v5 と違う時)  ●=今", fontsize=13)
    y = .197
    fig.text(.02, y, f"v3a の近い帯 {len(La)}本、描いた帯 {len(show)}本。時刻は足の終わり。しきい値(AIの仮): 離れた=帯から1時間足ATR{R_.LEAVE}倍以上 / もみ合い={R_.MOMI}回以上 / 広い=4時間足ATRの{R_.WIDE}倍より大", fontsize=12.5)
    for k, (bn, s) in enumerate(show):
        v = s["v5"]; z = v["z"]; g = lambda f: "-" if z[f] == "" else z[f]; t = lambda i: "無し" if i is None else jst(e1[i])
        a1_ = (f"{bn} v5={v['ans']}(v3a={s['ans']})  {G.I.TFJ[s['tf']]}足 {s['lo']:.3f}〜{s['hi']:.3f}  幅{v['width']}pips({v['watr']}倍)  またいだ{v['cross']}回  止め{s['stops']}回  "
               f"強抜け {'なし' if s['brk_t'] is None else jst(s['brk_t'])}")
        a2_ = f"      はっきり離れた {t(v['gone'])}   戻って止まった足 {t(v['kr'])}   (v3a が数えた足 {t(s['kr'])})   またぎ・幅を見る前の答え={v['base']}"
        a3_ = f"      手前から={g('hold_from_near')}  手前半分で終値={g('hold_reject')}  抜けの後の行き来={g('cross_after')}  本数={g('hold_age_h1')}"
        for i, tx in enumerate((a1_, a2_, a3_)): fig.text(.02, y - .0105 - k * .034 - i * .0103, tx, fontsize=12, color=COL[k])
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, m.id, m.k36_v4, m.k36_v5, p.stat().st_size)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    Y = picks(print if cmd == "list" else lambda *a: None)
    if cmd == "list":
        T = pd.DataFrame([dict(pic=n, group=g, source=r.src, id=r.id, time_utc=r.time_utc, side=r.side, h=r.k31_h, g=r.k31_g, v3a=r.k36_v3a, v4=r.k36_v4, v5=r.k36_v5, cross=r.k36_v5_cross, width=r.k36_v5_width) for n, g, r in Y])
        T.to_csv(TAB / "step_ar_key.csv", index=False); print(T.drop(columns=["group"]).to_string(index=False))
    if cmd == "draw":
        m1, c = S.load(Q.A.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, label, m in Y:
            if name in sys.argv[3:]: draw(d, folder, name, label, m)
