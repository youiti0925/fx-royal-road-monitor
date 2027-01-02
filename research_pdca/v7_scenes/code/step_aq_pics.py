"""実験。観測専用 / READY通知不可 / 売買未使用。手順AQ: v3a の帯と足した列を目で確かめる絵(記録だけ。売買の線は描かない)。
選び方(固定): AQ01〜51 = AP01〜51 と同じ行。AQ52〜75 = AN・AO・AP で絵にした波(K31 の脚)以外から、k36_v4 ○・ゆるい○・k36_v4_add ○ を各8枚、時刻順に等間隔(同じ波は2枚まで)。
帯は v3a を3本まで(○→まだ→割れた→×、近い順)。k36_v4 をそろえた帯、k36_v4_add を○にした帯がその中に無ければ足す。
python -B step_aq_pics.py DIR list / DIR draw AQ01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AO = _load("v7stepaqpo", HERE / "code/step_ao_pics.py")
Q = _load("v7stepaqpt", HERE / "code/step_aq_table.py")
A = Q.A
G, S, read, np, pd, END, TAB, plt, JST, jst = AO.G, AO.S, AO.read, AO.np, AO.pd, AO.END, AO.TAB, AO.plt, AO.JST, AO.jst
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_aq"
COL = ("#1546d0", "#c000c0", "#00803c", "#7a5200", "#444444", "#a00000")


def picks(log=print):
    R = pd.concat([G.read_tab(TAB / f"step_aq_{n}.csv.gz").assign(src=w) for n, w in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))], ignore_index=True)
    R = R.sort_values(["time_utc", "side", "id"], kind="stable")
    wave = lambda r: (r.k31_leg_from_t, r.k31_leg_to_t)
    K = G.read_tab(TAB / "step_ap_key.csv"); out = []
    for i, k in enumerate(K.itertuples()):
        q = R[(R.id == k.id) & (R.src == k.source)]; assert len(q) == 1
        out.append((f"AQ{i + 1:02d}", f"前に見た組({k.pic} と同じ行)", next(q.itertuples(index=False))))
    used = set()
    for n in ("an", "ao", "ap"):
        for k in G.read_tab(TAB / f"step_{n}_key.csv").itertuples():
            q = R[(R.time_utc == k.time_utc) & (R.side == k.side)]
            used |= {wave(r) for r in q.itertuples()}
    free = R[(R.k31_leg_from_t != "") & np.array([wave(r) not in used for r in R.itertuples()])]
    count, taken = {}, set()
    for tag, mask in (("k36_v4=○", free.k36_v4 == "○"), ("k36_v4=ゆるい○", free.k36_v4 == "ゆるい○"), ("k36_v4_add=○", free.k36_v4_add == "○")):
        q = list(free[mask].itertuples(index=False)); got = 0
        for i in AO.AM.even(list(range(len(q))), 8):
            for j in list(range(i, len(q))) + list(range(i - 1, -1, -1)):
                r = q[j]
                if (r.src, r.id) not in taken and count.get(wave(r), 0) < 2:
                    taken.add((r.src, r.id)); count[wave(r)] = count.get(wave(r), 0) + 1; got += 1
                    out.append((f"AQ{len(out) + 1:02d}", f"見ていない波 {tag}(時刻順に等間隔)", r)); break
        log(tag, "欲しい 8 取った", got, "候補の行", len(q))
    return out


def draw(d, folder, name, label, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns"); sg = 1 if m.side == "買い" else -1
    o, La = Q.read_all(d, T, sg); ansa = La[0]["ans"] if La else "×"
    assert ansa == m.k36_v3a and o["k36_v4"] == m.k36_v4 and o["k36_v4_add"] == m.k36_v4_add
    show = [("帯" + str(i + 1), s) for i, s in enumerate(La[:3])]
    extra = [("帯v4", next((s for s in La if s["pass4"]), None))]
    if m.k36_v4_add == "○":
        key = "h1_ans" if ansa == "まだ" else "g_ans"
        extra.append(("帯h1" if ansa == "まだ" else "帯g1", next((s for s in La if s[key] == "○"), None)))
    for bn, x in extra:
        if x is not None and all(x is not s for _n, s in show): show.append((bn, x))
    now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); _o1, h1, l1, c1 = d.arr["H1"]; e1 = d.end["H1"]
    fig = plt.figure(figsize=(20, 24)); ax = [fig.add_axes([.045, y, .93, .205]) for y in (.685, .46, .235)]
    band = (float(m.k31_lo), float(m.k31_hi)) if m.k31_lo else None
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (200, 240, 96)):
        o, h, l, c, e = G.bars(d, tf, T); n = len(c); a = max(0, n - count); w = n - a
        for i in range(a, n):
            col = "#0a8a3a" if c[i] >= o[i] else "#c22"; x = i - a
            a_.vlines(x, l[i], h[i], color=col, lw=.7); a_.add_patch(plt.Rectangle((x - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), 1e-4), color=col, lw=0))
        ys = [float(l[a:n].min()), float(h[a:n].max())] + [s[k] for _n, s in show for k in ("lo", "hi")]
        pad = .06 * (max(ys) - min(ys)); a_.set_ylim(min(ys) - pad, max(ys) + pad); a_.set_xlim(-2, w * 1.09)
        if band:
            for p in band: a_.axhline(p, color="#e08a00", ls="--", lw=.9, zorder=1)
        left = 0
        for k, (bn, s) in enumerate(show):
            col = COL[k]; lo, hi = s["lo"] - read.Z, s["hi"] + read.Z
            a_.axhspan(lo, hi, color=col, alpha=.13, zorder=0)
            a_.text(-1.5 + k * w * .065, (lo + hi) / 2, f"{bn[:2]} {s['ans']}", color=col, fontsize=13, va="center", zorder=11, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec=col, lw=.8))
            def put(t, y, **kw):
                nonlocal left
                if t <= e[a - 1 if a else 0]: left += 1; return
                x = min(int(np.searchsorted(e, t, "left")), n - 1) - a; a_.plot(x, y, ls="none", zorder=9, **kw)
            for i in s["stops_i"]: put(e1[i], lo if sg < 0 else hi, marker="o", ms=6, mfc="white", mec=col, mew=1.6)     # 抜ける前の止め(元の側=売りは下側の帯の端)
            if s["brk_t"] is not None: put(s["brk_t"], hi if sg < 0 else lo, marker="*", ms=21, mfc=col, mec="black", mew=.8)
            if s["kr"] is not None: put(e1[s["kr"]], float(h1[s["kr"]] if sg < 0 else l1[s["kr"]]), marker="D", ms=10, mfc=col, mec="black", mew=.8)
        a_.plot(n - 1 - a, now, "o", ms=8, color="black", zorder=10); a_.axhline(now, color="black", lw=.7, ls=":")
        a_.annotate(f"今 {now:.3f}", (n - 1 - a, now), textcoords="offset points", xytext=(14, 0), va="center", fontsize=12, zorder=12, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="black", lw=.6))
        step = max(1, w // 8); a_.set_xticks(range(0, w, step)); a_.set_xticklabels([jst(e[a + i]) for i in range(0, w, step)], fontsize=10)
        a_.set_title(f"{G.I.TFJ[tf]}足 {w}本(日本時間)" + (f"   この絵より左の印 {left}個" if left else ""), loc="left", fontsize=13)
    fig.text(.02, .981, f"{name}  手順AQ   {m.src} {m.id} {m.side} {str(T + JST)[:16].replace('T', ' ')}(日本時間)   記録だけ。売買の線は描いていない", fontsize=16, color="#b00")
    fig.text(.02, .961, f"K36:  v3a={ansa}   k36_v4={m.k36_v4}(v3a が選んだ帯だけ={m.k36_v4_chosen})   k36_v4_add={m.k36_v4_add or '-'}   1時間足だけの抜け={m.k36_brk_h1_only}   止め1回も帯={m.k36_one_stop_band}", fontsize=16, color="#00506a")
    fig.text(.02, .944, f"選んだ組: {label}    K31 の h={m.k31_h}  g={m.k31_g}   k29_pattern={m.k29_pattern}", fontsize=13)
    fig.text(.02, .928, f"向き={'買い(昔の天井が床になったか)' if sg > 0 else '売り(昔の床が天井になったか)'}   橙の点線=K31の帯  色の横帯=K36の帯(±3pips込み)  ○=抜ける前の止め  ★=強い抜け  ◆=反対の役で止まった一番新しい1時間足  ●=今", fontsize=13)
    y = .2
    fig.text(.02, y, f"v3a の近い帯 {len(La)}本(○{sum(s['ans'] == '○' for s in La)}・まだ{sum(s['ans'] == 'まだ' for s in La)}・割れた{sum(s['ans'] == '割れた' for s in La)}・×{sum(s['ans'] == '×' for s in La)})、描いた帯 {len(show)}本。時刻は足の終わり。印は v3a の決め方の物", fontsize=12.5)
    for k, (bn, s) in enumerate(show):
        j, z = s["kr"], s["z"]; v = lambda f: "-" if z[f] == "" else z[f]
        a1_ = (f"{bn} v3a={s['ans']}  {G.I.TFJ[s['tf']]}足 {s['lo']:.3f}〜{s['hi']:.3f}(幅{100 * (s['hi'] - s['lo']):.1f}pips) 今から{s['dist_pips']:.1f}pips  止め{s['stops']}回  "
               f"強抜け {'なし' if s['brk_t'] is None else jst(s['brk_t']) + '(' + s['brk_by'] + ')'}  抜けの後に向こうへ終値 {s['back_n']}本")
        a2_ = "      反対の役で止まった足: " + ("まだ無い" if j is None else f"{jst(e1[j])}  高値{h1[j]:.3f} 安値{l1[j]:.3f} 終値{c1[j]:.3f}") + ("   割れた=はい" if s["ans"] == "割れた" else "")
        a3_ = (f"      手前から={v('hold_from_near')}  手前半分で終値={v('hold_reject')}  行き来(後/前120本)={v('cross_after')}/{v('cross_before')}  幅÷4hATR={v('band_w_atr')}  本数={v('hold_age_h1')}  →5つそろう={'○' if s['pass4'] else '×'}"
               f"   1hだけの抜け {'なし' if s['h1_t'] is None else jst(s['h1_t'])} で {s['h1_ans']}   止め1回も帯: {s['g_ans']}")
        for i, t in enumerate((a1_, a2_, a3_)): fig.text(.02, y - .0107 - k * .034 - i * .0103, t, fontsize=12, color=COL[k])
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, m.id, ansa, m.k36_v4, m.k36_v4_add, p.stat().st_size)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    Y = picks(print if cmd == "list" else lambda *a: None)
    if cmd == "list":
        T = pd.DataFrame([dict(pic=n, group=g, source=r.src, id=r.id, time_utc=r.time_utc, side=r.side, h=r.k31_h, g=r.k31_g, v3a=r.k36_v3a, v4=r.k36_v4, v4_add=r.k36_v4_add, brk_h1=r.k36_brk_h1_only, one_stop=r.k36_one_stop_band) for n, g, r in Y])
        T.to_csv(TAB / "step_aq_key.csv", index=False); print(T.drop(columns=["group"]).to_string(index=False))
    if cmd == "draw":
        m1, c = S.load(A.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, label, m in Y:
            if name in sys.argv[3:]: draw(d, folder, name, label, m)
