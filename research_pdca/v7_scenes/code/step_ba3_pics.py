"""実験。観測専用 / READY通知不可 / 売買未使用。手順BAの3回目の絵: 太い線は損切り s5・s6 と利確 t7 だけ。ほか(s2・s6b・t5・t8・飛ばした線など)は薄く。勝ち負けは描かない(T より後の足を使わない)。
BA3_01〜12 は BA2 の 02 03 04 05 06 09 14 19 20 21 22 24 と同じ行。BA3_13〜24 は BA・BA2 で見ていない行から、t7 が t5 と違う4・s6 が s5 と違う4・s5×t7 が2倍以上4 を、
種 RandomState(2405) の順に、前の行・互いの行と24時間より離して取る(向きや勝ち負けでは選ばない)。倍率の判定と赤の見送りは scripts/picture_gate.py。
python -B step_ba3_pics.py DIR list  |  DIR BA3_01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("v7stepba3t", HERE / "code/step_ba3_table.py")
P2 = _load("v7stepba3p2", HERE / "code/step_ba2_pics.py")
B = C.B
A, plt = B.A, P2.plt
read, np, pd, I, M, TAB = A.read, A.np, A.pd, A.I, A.M, A.TAB
picture_gate = A.gate                                   # scripts/picture_gate.py(見出しと赤の見送りを決める)
OUT = ROOT / "docs/research/v7_scenes/step_ba3"
JST = np.timedelta64(9, "h")


def picks():
    old = P2.picks()
    frames = []
    for n in A.NAMES:
        q = pd.read_csv(TAB / f"step_ba3_{n}.csv.gz", comment="#", usecols=["id", "s6_px", "t7_px", "K56_s5_t7"])
        q = q.merge(pd.read_csv(TAB / f"step_ba2_{n}.csv.gz", comment="#", usecols=["id", "s5_px", "t5_px"]), on="id")
        frames.append(q.merge(pd.read_csv(TAB / f"step_ba_{n}.csv.gz", comment="#", usecols=["id", "time_utc"]), on="id").assign(src=n))
    R = pd.concat(frames, ignore_index=True)
    out = {f"BA3_{i + 1:02d}": old[f"BA2_{k:02d}"] for i, k in enumerate((2, 3, 4, 5, 6, 9, 14, 19, 20, 21, 22, 24))}
    seen = {v[0] for v in old.values()}
    times = [np.datetime64(t, "ns") for t in R[R.id.isin(seen)].time_utc]
    differ = lambda a, b: pd.notna(R[a]) & pd.notna(R[b]) & ((R[a] - R[b]).abs() > 6e-4)
    rng = np.random.RandomState(2405); n = 12
    for mask in (differ("t7_px", "t5_px"), differ("s6_px", "s5_px"), R.K56_s5_t7 == "○"):
        q = R[mask & ~R.id.isin(seen)].reset_index(drop=True); got = 0
        for i in rng.permutation(len(q)):
            T = np.datetime64(q.time_utc.iat[i], "ns")
            if all(abs(T - e) > np.timedelta64(24, "h") for e in times):
                times.append(T); got += 1; n += 1; out[f"BA3_{n:02d}"] = (q.id.iat[i], q.src.iat[i])
            if got == 4: break
    return out


def draw(ctx, folder, name, key):
    from PIL import Image
    m1, c, d, src = ctx; rid, sname = key; X, Gr = src[sname]
    x = next(X[X.id == rid].itertuples(index=False)); b = A.one(m1, c, d, x, Gr, detail=True); det = b["_"]
    o = B.more(m1, c, d, x, Gr, b, detail=True); ex = o["_"]; r, sg, T = ex["r"], ex["sg"], ex["T"]
    o3 = C.more(m1, c, d, x, Gr, b, o, detail=True); piv = o3["_"]["piv"]; skip = o3["_"]["skip"]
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
    for tf, count, ja, H, y in (("H1", 120, "1時間足", .245, .672), ("M15", 96, "15分足", .245, .395), ("M5", 48, "5分足", .335, .022)):
        ax = fig.add_axes([.04, y, .65, H]); n = d.n_at(tf, T); a = max(0, n - count)
        o_, h, l, cl = (v[a:n] for v in d.arr[tf]); ends = d.end[tf][a:n]; w = n - a
        for i in range(w):
            col = "#0a8a3a" if cl[i] >= o_[i] else "#c22"
            ax.vlines(i, l[i], h[i], color=col, lw=.8); ax.add_patch(plt.Rectangle((i - .33, min(o_[i], cl[i])), .66, max(abs(cl[i] - o_[i]), 1e-4), color=col, lw=0))
        lo, hi = float(min(l.min(), E)), float(max(h.max(), E))
        must = [p for p in (S0, S1, S6) if p is not None] + ([S6b] if tf == "M5" and S6b is not None else [])
        if tf == "M5" and ex["deep"] is not None: must.append(ex["deep"])
        lo, hi = min([lo] + must), max([hi] + must); span = hi - lo
        if tf == "H1" and T1 is not None and lo - 1.5 * span <= T1 <= hi + 1.5 * span: lo, hi = min(lo, T1), max(hi, T1)
        pad = .08 * (hi - lo); y0, y1 = lo - pad, hi + pad; ax.set_ylim(y0, y1); ax.set_xlim(-2, w + 1)
        # (名前, 値段, 色, 線の形, 太さ, 濃さ)
        lines = [("入る値段", E, "black", "-", 2.0, 1)]
        lines.append(("s2(薄)", S0, "#e00000", ":", 1.2, .45))
        if S1 is not None: lines.append((f"【太】損切りs5 {o['s5_src']}", S1, "#e00000", "-", 3.0, 1))
        if S6 is not None: lines.append(("【太】損切りs6 直前の押し安値・戻り高値の外", S6, "#b000b0", "-", 3.0, 1))
        if S6b is not None: lines.append(("s6b 抜けた足より前の押し安値・戻り高値の外", S6b, "#b000b0", "--", 1.3, .55))
        if T1 is not None: lines.append((f"【太】利確t7 {o3['t7_src']}", T1, "#1546d0", "-", 3.4, 1))
        if o["t5_px"] != "" and o["t5_px"] != T1: lines.append((f"t5 {o['t5_src']}(5分足がもう越えた)", o["t5_px"], "#5080ff", "--", 1.2, .55))
        if o3["t8_px"] != "" and o3["t8_px"] != T1: lines.append((f"t8 {o3['t8_src']}", o3["t8_px"], "#008000", "--", 1.4, 1))
        for p_, q_ in skip: lines.append(("t8で飛ばした線", p_, "#008000", ":", 1.2, .6))
        if o["near15_px"] != "": lines.append(("near15(記録だけ)", o["near15_px"], "#008080", ":", 1.2, .6))
        if ex["deep"] is not None: lines.append(("deep 抜けた足〜返した足の一番深い端", round(ex["deep"], 3), "#7a4a00", "--", 1.4, 1))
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
        if tf == "M5":
            for k_, mk, col in (("s6", "o", "#b000b0"), ("s6b", "s", "#b000b0")):
                q = piv[k_]
                if q is not None and a <= q[0] < n:
                    ax.plot([q[0] - a], [q[1]], mk, ms=13, mfc="none", mec=col, mew=1.8, zorder=12)
        ax.set_title(ja, fontsize=14, loc="left")
        step_x = max(1, w // 8); ax.set_xticks(range(0, w, step_x)); ax.set_xticklabels([str(ends[i] + JST)[5:16].replace("T", " ") for i in range(0, w, step_x)], fontsize=10)
    fig.text(.01, .995, f"{name} 実験・観測専用・入ってよいではない  {rid}  {str(T + JST)[:16].replace('T', ' ')} 日本時間  {x.side}  {o['line_class']}", fontsize=18, va="top")
    for yy, nm, stop in ((.979, "s5×t7", S1), (.964, "s6×t7", S6)):
        if stop is None: head, red = f"{nm}: 損切りが置けない → 見送り", True
        elif T1 is None: head, red = f"{nm}: 利確の線が無い → 見送り", True
        else: head, red = f"{nm}: {picture_gate.headline(sg, E, stop, T1)}", not picture_gate.check(sg, E, stop, T1)[0]
        fig.text(.01, yy, head, fontsize=17, va="top", color="#d00000" if red else "black")
    fig.text(.01, .950, f"線から入る値段まで {o3['entry_from_line_pips']}pips(5分足ATRの{o3['entry_from_line_atr']}倍) / t8で飛ばした線: {o3['t8_skip'] or 'なし'} / ○=s6の山谷 □=s6bの山谷(5分足) / 5分足ATR {b['atr_m5_pips']}pips", fontsize=13, va="top")
    p = Path(folder) / f"{name}.png"; p.parent.mkdir(parents=True, exist_ok=True); fig.savefig(p, dpi=72); plt.close(fig)
    Image.open(p).convert("RGB").quantize(colors=128).save(p, optimize=True)
    print(name, rid, sname, x.side, o["line_class"], "s5t7", o3["rr_s5_t7"], "s6t7", o3["rr_s6_t7"], p.stat().st_size, flush=True)


if __name__ == "__main__":
    folder = sys.argv[1]; P = picks()
    if sys.argv[2] == "list":
        for k, v in P.items(): print(k, *v)
    else:
        m1, c, d = A.load(); src = {n: A.source(n) for n in A.NAMES}
        for k in sys.argv[2:]: draw((m1, c, d, src), folder, k, P[k])
