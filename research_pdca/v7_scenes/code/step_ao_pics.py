"""実験。観測専用 / READY通知不可 / 売買未使用。手順AO: k36_v2 の帯を目で確かめる絵(記録だけ。売買の線は描かない)。古い K36 の線は描かない。
選び方(固定): AO01〜11 = AN21〜31 と同じ行。AO12〜31 = AI〜AN と AH で絵にしていない行から、z50 が○かまだの行を時刻順に等間隔で10枚、
×の行(h○ か g○)を等間隔で10枚。帯は z50 を描く(通る帯を○→まだ、近い順に3本まで。通る帯が無ければ近い順に3本)。
python -B step_ao_pics.py DIR list / DIR draw AO01 ..."""
import contextlib
import io
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AM = _load("v7stepaoam", HERE / "code/step_am_pics.py")
O = _load("v7stepaot", HERE / "code/step_ao_table.py")
P, G, S, read, np, pd, END, TAB, plt, JST = AM.P, AM.G, AM.S, AM.read, AM.np, AM.pd, AM.END, AM.TAB, AM.plt, AM.JST
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_ao"
jst = lambda t: str(np.datetime64(t, "ns") + JST)[5:16].replace("T", " ").replace("-", "/")
COL = ("#1546d0", "#c000c0", "#00803c")


def picks(log=print):
    R = pd.concat([G.read_tab(TAB / f"step_ao_{n}.csv.gz").assign(src=w) for n, w in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))], ignore_index=True)
    R = R.sort_values(["time_utc", "side", "id"], kind="stable")
    used = {(t, s) for n in ("ai", "aj", "ak", "al", "am", "an") for K in [G.read_tab(TAB / f"step_{n}_key.csv")] for t, s in zip(K.time_utc, K.side)}
    H = G.read_tab(TAB / "step_ah_halfyear.csv.gz").set_index("id")
    used |= {(H.loc[i].time_utc, H.loc[i].side) for i in ("R0372", "R0408", "R1249", "R0388", "R0401", "R1241")}
    with contextlib.redirect_stdout(io.StringIO()): used |= {(r.time_utc, r.side) for _n, _w, r in P.picks()}
    out = []
    K = G.read_tab(TAB / "step_an_key.csv"); K = K[K.pic.str[2:].astype(int) >= 21]
    for i, k in enumerate(K.itertuples()):
        q = R[(R.id == k.id) & (R.src == k.source)]; assert len(q) == 1
        out.append((f"AO{i + 1:02d}", f"前に見た組({k.pic} と同じ行)", next(q.itertuples(index=False))))
    free = R[[(t, s) not in used for t, s in zip(R.time_utc, R.side)]]
    a = free[free.k36_v2_z50 != "×"]; b = free[(free.k36_v2_z50 == "×") & ((free.k31_h == "○") | (free.k31_g == "○"))]
    for label, q in (("z50 が○かまだ(時刻順に等間隔)", a), ("z50 が×で h○か g○(時刻順に等間隔)", b)):
        q = q.iloc[AM.even(list(range(len(q))), 10)]; log(label, "取った", len(q))
        out += [(f"AO{len(out) + i + 1:02d}", label, r) for i, r in enumerate(q.itertuples(index=False))]
    return out


def draw(d, folder, name, label, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns"); sg = 1 if m.side == "買い" else -1
    ans, _best, L = O.read_row(d, T, sg, .5); assert ans == m.k36_v2_z50
    passing = sorted((s for s in L if s["ans"] != "×"), key=lambda s: s["ans"] != "○")
    show = (passing or L)[:3]; now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    fig = plt.figure(figsize=(20, 21)); ax = [fig.add_axes([.045, y, .93, .245]) for y in (.655, .37, .085)]
    band = (float(m.k31_lo), float(m.k31_hi)) if m.k31_lo else None
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (150, 240, 96)):
        o, h, l, c, e = G.bars(d, tf, T); n = len(c); a = n - count; w = count
        for i in range(a, n):
            col = "#0a8a3a" if c[i] >= o[i] else "#c22"; x = i - a
            a_.vlines(x, l[i], h[i], color=col, lw=.7); a_.add_patch(plt.Rectangle((x - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), 1e-4), color=col, lw=0))
        ys = [float(l[a:n].min()), float(h[a:n].max())] + [s[k] for s in show for k in ("lo", "hi")]
        pad = .06 * (max(ys) - min(ys)); a_.set_ylim(min(ys) - pad, max(ys) + pad); a_.set_xlim(-2, w * 1.09)
        if band:
            for p in band: a_.axhline(p, color="#e08a00", ls="--", lw=.9, zorder=1)
        left = 0
        for k, s in enumerate(show):
            col = COL[k]; off = d.off.get(s["tf"], 0); lo, hi = s["lo"] - read.Z, s["hi"] + read.Z
            a_.axhspan(lo, hi, color=col, alpha=.16, zorder=0)
            a_.text(-1.5 + k * w * .055, (lo + hi) / 2, f"帯{k + 1} {s['ans']}", color=col, fontsize=13, va="center", zorder=11, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec=col, lw=.8))
            def put(t, y, **kw):
                nonlocal left
                if t <= e[a - 1]: left += 1; return
                x = min(int(np.searchsorted(e, t, "left")), n - 1) - a; a_.plot(x, y, ls="none", zorder=9, **kw)
            frm = hi if sg < 0 else lo                                          # 止め=抜ける前に来た側(売りは上、買いは下)
            for i in s["stops_i"]: put(d.end[s["tf"]][off + i], hi if sg < 0 else lo, marker="o", ms=7, mfc="white", mec=col, mew=1.8)
            if s["z"] is not None: put(d.end["M5"][s["z"]], lo if sg < 0 else hi, marker="*", ms=22, mfc=col, mec="black", mew=.8)
            if s["react_i"] is not None: put(d.end[s["tf"]][off + s["react_i"]], lo if sg < 0 else hi, marker="D", ms=10, mfc=col, mec="black", mew=.8)
        a_.plot(n - 1 - a, now, "o", ms=8, color="black", zorder=10); a_.axhline(now, color="black", lw=.7, ls=":")
        a_.annotate(f"今 {now:.3f}", (n - 1 - a, now), textcoords="offset points", xytext=(14, 0), va="center", fontsize=12, zorder=12, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="black", lw=.6))
        step = max(1, w // 8); a_.set_xticks(range(0, w, step)); a_.set_xticklabels([jst(e[a + i]) for i in range(0, w, step)], fontsize=10)
        a_.set_title(f"{G.I.TFJ[tf]}足 {w}本(日本時間)" + (f"   この絵より左の印 {left}個" if left else ""), loc="left", fontsize=13)
    fig.text(.02, .981, f"{name}  手順AO   {m.src} {m.id} {m.side} {str(T + JST)[:16].replace('T', ' ')}(日本時間)   記録だけ。売買の線は描いていない", fontsize=16, color="#b00")
    fig.text(.02, .962, f"選んだ組: {label}", fontsize=13)
    fig.text(.02, .943, f"k36_v2: z25={m.k36_v2_z25}  z50={m.k36_v2_z50}(描くのは z50)   今の K36 の元の答えとは別の列   K31 の h={m.k31_h}  g={m.k31_g}   k29_pattern={m.k29_pattern}   はみ出し {m.k31_beyond_pips or '-'}pips", fontsize=15, color="#00506a")
    fig.text(.02, .926, f"向き={'買い(昔の天井が床になったか)' if sg > 0 else '売り(昔の床が天井になったか)'}   橙の点線=K31 の帯(50〜61.8%)   色の横帯=K36 の帯(±3pips込み)   ○=抜ける前に止めた足  ★=強く抜けた5分足  ◆=反対の役で止まった足  ●=今", fontsize=13)
    y = .052
    fig.text(.02, y, f"今から4時間足ATRの1倍以内の帯 {len(L)}本、うち○かまだ {len(passing)}本、描いた {len(show)}本", fontsize=13)
    for k, s in enumerate(show):
        off = d.off.get(s["tf"], 0)
        why = []
        if len(s["stops_i"]) < 2: why.append("2回止められていない")
        if s["z"] is None: why.append("強い抜けが無い")
        text = (f"帯{k + 1} {s['ans']}  {G.I.TFJ[s['tf']]}足の山谷 {s['lo']:.3f}〜{s['hi']:.3f}(幅{100 * (s['hi'] - s['lo']):.1f}pips)  今から{s['dist_pips']:.1f}pips={s['dist_atr']:.2f}倍  止め{len(s['stops_i'])}回  "
                f"強抜け {'なし' if s['z'] is None else jst(d.end['M5'][s['z']])}  抜けの回数 全部{s['cross_all']}/抜けの後{'-' if s['cross_after'] is None else s['cross_after']}  "
                f"反対の役 {'まだ' if s['react_i'] is None else jst(d.end[s['tf']][off + s['react_i']])}"
                + ("  [後で逆向きに強抜け]" if s["later_opp"] else "") + ("  [抜けた後に終値で戻した]" if s["closed_back"] else "") + (f"  ×の理由: {'・'.join(why)}" if why else ""))
        fig.text(.02, y - .0145 * (k + 1), text, fontsize=12.5, color=COL[k])
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, m.id, ans, p.stat().st_size)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    Y = picks(print if cmd == "list" else lambda *a: None)
    if cmd == "list":
        T = pd.DataFrame([dict(pic=n, group=g, source=r.src, id=r.id, time_utc=r.time_utc, side=r.side, h=r.k31_h, g=r.k31_g, z25=r.k36_v2_z25, z50=r.k36_v2_z50, K36_old=r.K29 and "") for n, g, r in Y]).drop(columns=["K36_old"])
        T.to_csv(TAB / "step_ao_key.csv", index=False); print(T.drop(columns=["group"]).to_string(index=False))
    if cmd == "draw":
        m1, c = S.load(O.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, label, m in Y:
            if name in sys.argv[3:]: draw(d, folder, name, label, m)
