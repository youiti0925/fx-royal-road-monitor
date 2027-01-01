"""実験。観測専用 / READY通知不可 / 売買未使用。手順BAの4回目の絵: 太い線は損切り s7 と利確 t9。s5・s6・s6b・t7 は並べて描く(どれが良いかは選ばない)。勝ち負けは描かない(T より後の足を使わない)。
BA4_01〜12 は BA3_01〜12 と同じ行。BA4_13〜24 は BA・BA2・BA3 で使っていない行を種 RandomState(2407) の順に、前の行・互いの行と24時間より離して取る。
倍率の判定は scripts/picture_gate.py の check。見出しの文は倍率を小数2桁で出す。
python -B step_ba4_pics.py DIR list  |  DIR BA4_01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F = _load("v7stepba4t", HERE / "code/step_ba4_table.py")
C = F.C
P3 = _load("v7stepba4p3", HERE / "code/step_ba3_pics.py")
P2 = _load("v7stepba3p2", HERE / "code/step_ba2_pics.py")
B = C.B
A, plt = B.A, P2.plt
read, np, pd, I, M, TAB = A.read, A.np, A.pd, A.I, A.M, A.TAB
picture_gate = A.gate                                   # scripts/picture_gate.py(見出しと赤の見送りを決める)
OUT = ROOT / "docs/research/v7_scenes/step_ba4"
JST = np.timedelta64(9, "h")


def picks():
    old3 = P3.picks()
    R = pd.concat([pd.read_csv(TAB / f"step_ba_{n}.csv.gz", comment="#", usecols=["id", "time_utc"]).assign(src=n) for n in A.NAMES], ignore_index=True)
    out = {f"BA4_{i:02d}": old3[f"BA3_{i:02d}"] for i in range(1, 13)}
    seen = {v[0] for v in old3.values()} | {v[0] for v in P2.picks().values()}
    times = [np.datetime64(t, "ns") for t in R[R.id.isin(seen)].time_utc]
    q = R[~R.id.isin(seen)].reset_index(drop=True); n = 12
    for i in np.random.RandomState(2407).permutation(len(q)):
        T = np.datetime64(q.time_utc.iat[i], "ns")
        if all(abs(T - e) > np.timedelta64(24, "h") for e in times):
            times.append(T); n += 1; out[f"BA4_{n:02d}"] = (q.id.iat[i], q.src.iat[i])
        if n == 24: break
    return out


def head_text(sg, entry, stop, target):
    ok, risk, gain, rr = picture_gate.check(sg, entry, stop, target)
    return ok, f"{'倍率は合格' if ok else '見送り'}(損切り {risk} / 利確 {gain} pips = {rr:.2f}倍{'' if ok else '。2倍に足りない'})"


def draw(ctx, folder, name, key):
    from PIL import Image
    m1, c, d, src = ctx; rid, sname = key; X, Gr = src[sname]
    x = next(X[X.id == rid].itertuples(index=False)); b = A.one(m1, c, d, x, Gr, detail=True); det = b["_"]
    o = B.more(m1, c, d, x, Gr, b, detail=True); ex = o["_"]; r, sg, T = ex["r"], ex["sg"], ex["T"]
    o3 = C.more(m1, c, d, x, Gr, b, o, detail=True); piv = o3["_"]["piv"]; skip = o3["_"]["skip"]
    o4 = F.more(m1, c, d, x, Gr, b, o, o3, detail=True); st = o4["_"]["q"]
    S7 = o4["s7_px"] if o4["s7_ok"] == "置ける" else None; T9 = None if o4["t9_px"] == "" else o4["t9_px"]
    E = b["entry"]; S0 = b["s2_px"]
    S1 = o["s5_px"] if o["s5_ok"] == "置ける" else None; S6 = o3["s6_px"] if o3["s6_ok"] == "置ける" else None
    S6b = o3["s6b_px"] if o3["s6b_ok"] == "置ける" else None; T1 = None if o3["t7_px"] == "" else o3["t7_px"]
    n5 = d.n_at("M5", T)
    if r.type == "1":
        e, _w, ltf = M.row_line(d, T, r, sg); _i, _n, fn = I._after_break(dict(R=dict(T=str(T)[:19]), d=d, tf=ltf, sg=sg), e)
        start5 = d.n_at("M5", d.end[ltf][int(e["ln"][0])])
    else:
        fn = lambda j: float(r.line_px); start5 = 0
    jt = int(np.searchsorted(d.end["M5"], np.datetime64(r.after_touch_t, "ns"), "left"))
    fig = plt.figure(figsize=(20, 21))
    back = 0 if st is None else d.n_at("M5", T) - st[0] + 6          # 5分足は一続きの始めが入るまで広げる(上限240本)
    for tf, count, ja, H, y in (("H1", 120, "1時間足", .235, .662), ("M15", 96, "15分足", .235, .39), ("M5", int(np.clip(back, 48, 240)), "5分足", .335, .022)):
        ax = fig.add_axes([.04, y, .65, H]); n = d.n_at(tf, T); a = max(0, n - count)
        o_, h, l, cl = (v[a:n] for v in d.arr[tf]); ends = d.end[tf][a:n]; w = n - a
        for i in range(w):
            col = "#0a8a3a" if cl[i] >= o_[i] else "#c22"
            ax.vlines(i, l[i], h[i], color=col, lw=.8); ax.add_patch(plt.Rectangle((i - .33, min(o_[i], cl[i])), .66, max(abs(cl[i] - o_[i]), 1e-4), color=col, lw=0))
        lo, hi = float(min(l.min(), E)), float(max(h.max(), E))
        must = [p for p in (S1, S6) if p is not None] + ([p for p in (S6b, S7) if p is not None] if tf != "H1" else ([S7] if S7 is not None else []))
        if tf == "M5" and ex["deep"] is not None: must.append(ex["deep"])
        lo, hi = min([lo] + must), max([hi] + must); span = hi - lo
        for tp_ in (T1, T9):
            if tf == "H1" and tp_ is not None and lo - 1.5 * span <= tp_ <= hi + 1.5 * span: lo, hi = min(lo, tp_), max(hi, tp_)
        pad = .08 * (hi - lo); y0, y1 = lo - pad, hi + pad; ax.set_ylim(y0, y1); ax.set_xlim(-2, w + 1)
        # (名前, 値段, 色, 線の形, 太さ, 濃さ)
        lines = [("入る値段", E, "black", "-", 2.0, 1)]
        if S7 is not None: lines.append((f"【太】s7 抜け前の一続きの端の外({o4['s7_bars']}本)", S7, "#007878", "-", 3.4, 1))
        if S1 is not None: lines.append(("s5", S1, "#e00000", "-", 1.5, 1))
        if S6 is not None: lines.append(("s6", S6, "#b000b0", "-", 1.5, 1))
        if S6b is not None: lines.append(("s6b", S6b, "#b000b0", "--", 1.5, 1))
        if T9 is not None: lines.append((f"【太】t9 {o4['t9_src']}", T9, "#1546d0", "-", 3.4, 1))
        if T1 is not None and T1 != T9: lines.append((f"t7 {o3['t7_src']}", T1, "#3070ff", "--", 1.8, 1))
        for v_ in o4["_"]["skip"]: lines.append(("t9で除いた1円(24時間に2回以上またぎ)", round(v_, 3), "#3070ff", ":", 1.2, .6))
        wp = o["K10s_wall_px"]; lines.append((f"K10の壁 {o['K10s_wall_src']}", wp, "#555", "-.", 1.2, 1))
        if r.type in "23": lines.append(("右の肩(底)", float(r.b_px), "#886600", ":", 1.6, 1))
        lines.append((f"場面の線({r.name})の今の値", round(float(fn(n5 - 1)), 3), "#d06000", "none", 0, 1))
        items = []                                       # 名前は全部、右の外の1列に。枠の外の線は端に寄せて ↑↓ を付ける
        for nm, px, col, ls, lw, al in lines:
            pips = "" if nm == "入る値段" else f" {100 * sg * (px - E):+.1f}pips"
            vis = y0 <= px <= y1
            if vis and ls != "none": ax.axhline(px, color=col, ls=ls, lw=lw, alpha=al, zorder=3)
            mark = "" if vis else ("↑枠の上 " if px > y1 else "↓枠の下 ")
            items.append((float(px), f"{mark}{nm} {px:.3f}{pips}", col, al, vis))
        items.sort(key=lambda q: q[0])
        step = (y1 - y0) / (36 if tf == "M5" else 25); ys = []; last = -1e9
        for q in items: last = max(float(np.clip(q[0], y0, y1)), last + step); ys.append(last)
        top = y1
        for i in range(len(ys) - 1, -1, -1): ys[i] = min(ys[i], top); top = ys[i] - step
        for (px, text, col, al, vis), ty in zip(items, ys):
            ax.annotate(text, xy=(w + 1, float(np.clip(px, y0, y1))), xytext=(w + 2.5 * (w / 60), ty), fontsize=12, color=col, alpha=max(al, .6), va="center", annotation_clip=False,
                        arrowprops=dict(arrowstyle="-", color=col, lw=.6, alpha=al, relpos=(0, .5)) if vis else None)
        jj = [d.n_at("M5", t) - 1 for t in ends]; xs = [i for i, j in enumerate(jj) if j >= start5]
        if xs: ax.plot(xs, [float(fn(jj[i])) for i in xs], color="#ff7f00", lw=2.2, zorder=4)
        marks = []                                    # 足の印は枠の上の外。近い足はまとめる
        for t, label in ((ex["brk"], "抜け"), (d.end["M5"][jt], "戻り"), (T, "返し")):
            i = int(np.searchsorted(ends, t, "left"))
            if t >= ends[0] and i <= w:
                i = min(i, w - 1); ax.axvline(i, color="#666", lw=.7, ls=":")
                if marks and i - marks[-1][0] <= w * .05: marks[-1][1].append(label)
                else: marks.append([i, [label]])
        for i, labs in marks: ax.text(i, 1.004, "・".join(labs), transform=ax.get_xaxis_transform(), fontsize=11, color="#333", ha="center", va="bottom")
        if st is not None:                               # s7 の一続きを薄く塗り、端に◇
            xs7 = [i for i, j in enumerate(jj) if st[0] <= j <= st[1]]
            if xs7: ax.axvspan(xs7[0] - .5, xs7[-1] + .5, color="#007878", alpha=.07, zorder=0)
            if tf == "M5":
                ext_ = d.arr["M5"][2 if sg > 0 else 1][st[0]:st[1] + 1]; p_ = st[0] + int(np.argmin(sg * ext_))
                if a <= p_ < n: ax.plot([p_ - a], [st[2]], "D", ms=12, mfc="none", mec="#007878", mew=2, zorder=12)
        if tf == "M5":
            for k_, mk, col in (("s6", "o", "#b000b0"), ("s6b", "s", "#b000b0")):
                q = piv[k_]
                if q is not None and a <= q[0] < n:
                    ax.plot([q[0] - a], [q[1]], mk, ms=13, mfc="none", mec=col, mew=1.8, zorder=12)
        ax.set_title(ja, fontsize=14, loc="left")
        step_x = max(1, w // 8); ax.set_xticks(range(0, w, step_x)); ax.set_xticklabels([str(ends[i] + JST)[5:16].replace("T", " ") for i in range(0, w, step_x)], fontsize=10)
    fig.text(.01, .995, f"{name} 実験・観測専用・入ってよいではない  {rid}  {str(T + JST)[:16].replace('T', ' ')} 日本時間  {x.side}  {o['line_class']}", fontsize=18, va="top")
    for yy, nm, stop in ((.979, "s7", S7), (.9665, "s6b", S6b), (.954, "s6", S6), (.9415, "s5", S1)):
        parts = []
        for tn, tp_ in (("t9", T9), ("t7", T1)):
            if stop is None: parts.append((False, f"{tn}: 損切りが置けない → 見送り"))
            elif tp_ is None: parts.append((False, f"{tn}: 利確の線が無い → 見送り"))
            else: ok_, txt = head_text(sg, E, stop, tp_); parts.append((ok_, f"{tn}: {txt}"))
        for xx, (ok_, txt) in zip((.01, .50), parts):
            fig.text(xx, yy, f"{nm}×{txt}", fontsize=14, va="top", color="black" if ok_ else "#d00000")
    fig.text(.01, .929, f"s7 の一続き {o4['s7_bars']}本 {o4['s7_start_t'][5:].replace('T', ' ')}〜{o4['s7_end_t'][5:].replace('T', ' ')}(UTC) 端 {o4['s7_extreme']}◇ = ATRの{o4['s7_atr']}倍 / t9で除いた線: {o4['t9_skip'] or 'なし'} / ○=s6 □=s6b の山谷", fontsize=12, va="top")
    p = Path(folder) / f"{name}.png"; p.parent.mkdir(parents=True, exist_ok=True); fig.savefig(p, dpi=72); plt.close(fig)
    Image.open(p).convert("RGB").quantize(colors=128).save(p, optimize=True)
    print(name, rid, sname, x.side, o["line_class"], "s7t9", o4["rr_s7_t9"], o4["s7_bars"], p.stat().st_size, flush=True)


if __name__ == "__main__":
    folder = sys.argv[1]; P = picks()
    if sys.argv[2] == "list":
        for k, v in P.items(): print(k, *v)
    else:
        m1, c, d = A.load(); src = {n: A.source(n) for n in A.NAMES}
        for k in sys.argv[2:]: draw((m1, c, d, src), folder, k, P[k])
