"""実験。観測専用 / READY通知不可 / 売買未使用。手順BA の絵: 入る値段・損切り s2・利確 t2 と、ほかの候補の線を描く。勝ち負けは描かない(その時刻より後の足を使わない)。
選び方: 全部の行のうち K56(s2×t2)○ と × を、種 RandomState(2402) で順に並べ、どの2枚も時刻が24時間より離れるように6枚ずつ。
python -B step_ba_pics.py DIR list  |  DIR BA01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


A = _load("v7stepbapt", HERE / "code/step_ba_table.py")
AW = _load("v7stepbaaw", HERE / "code/step_aw_pics.py")
G, plt, picture_gate = AW.G, AW.plt, A.gate
read, np, pd, I, M, TAB = A.read, A.np, A.pd, A.I, A.M, A.TAB
OUT = ROOT / "docs/research/v7_scenes/step_ba"
JST = np.timedelta64(9, "h")


def picks():
    R = pd.concat([pd.read_csv(TAB / f"step_ba_{n}.csv.gz", comment="#").assign(src=n) for n in A.NAMES], ignore_index=True)
    rng = np.random.RandomState(2402); times = []; out = {}
    for v in ("○", "×"):
        q = R[R.K56_s2_t2 == v].reset_index(drop=True); got = []
        for i in rng.permutation(len(q)):
            T = np.datetime64(q.time_utc.iat[i], "ns")
            if all(abs(T - e) > np.timedelta64(24, "h") for e in times): got.append(q.iloc[i]); times.append(T)
            if len(got) == 6: break
        out[v] = got
    return {f"BA{i + 1:02d}": r for i, r in enumerate(out["○"] + out["×"])}


def draw(ctx, folder, name, row):
    from PIL import Image
    m1, c, d, src = ctx; X, Gr = src[row.src]
    x = next(X[X.id == row.id].itertuples(index=False)); o = A.one(m1, c, d, x, Gr, detail=True); det = o["_"]; r = det["r"]
    T = np.datetime64(x.time_utc, "ns"); sg = 1 if x.side == "買い" else -1; E = o["entry"]; st = det["st"]
    S, TP = o["s2_px"], o["t2_px"]
    ok, risk, gain, rr = picture_gate.check(sg, E, S, TP)
    assert ("○" if ok else "×") == row.K56_s2_t2
    n5 = d.n_at("M5", T)
    if r.type == "1":
        e, _w, ltf = M.row_line(d, T, r, sg); _i, _n, fn = I._after_break(dict(R=dict(T=str(T)[:19]), d=d, tf=ltf, sg=sg), e)
        born = int(e["born"]); start5 = d.n_at("M5", d.end[ltf][int(e["ln"][0])])
    else:
        fn = lambda j: float(r.line_px); start5 = 0
    jt = int(np.searchsorted(d.end["M5"], np.datetime64(r.after_touch_t, "ns"), "left"))
    fig = plt.figure(figsize=(18, 21))
    for row_, (tf, count, ja, H, y) in enumerate((("H1", 120, "1時間足", .25, .690), ("M15", 96, "15分足", .25, .405), ("M5", 48, "5分足", .34, .025))):
        ax = fig.add_axes([.045, y, .78, H]); n = d.n_at(tf, T); a = max(0, n - count)
        o_, h, l, cl = (v[a:n] for v in d.arr[tf]); ends = d.end[tf][a:n]; w = n - a
        for i in range(w):
            col = "#0a8a3a" if cl[i] >= o_[i] else "#c22"
            ax.vlines(i, l[i], h[i], color=col, lw=.8); ax.add_patch(plt.Rectangle((i - .33, min(o_[i], cl[i])), .66, max(abs(cl[i] - o_[i]), 1e-4), color=col, lw=0))
        lo, hi = float(min(l.min(), E)), float(max(h.max(), E))
        if tf == "M5":                                   # 損切りが見分けられる幅: 足と損切りの案まで
            v = [p for p in st.values() if p is not None]; lo, hi = min([lo] + v), max([hi] + v)
        else:
            lo, hi = min(lo, S), max(hi, S)
        span = hi - lo
        if tf == "H1" and lo - 1.5 * span <= TP <= hi + 1.5 * span: lo, hi = min(lo, TP), max(hi, TP)
        pad = .08 * (hi - lo); y0, y1 = lo - pad, hi + pad; ax.set_ylim(y0, y1); ax.set_xlim(-2, w + 1)
        lines = [("入る値段", E, "black", "-", 2.0)]
        for k, ja_ in (("s1", "損s1 5分足の押し戻り"), ("s2", "損切りs2 触れた所"), ("s3", "損s3 線+ATR半分"), ("s4", "損s4 遠い方")):
            if st[k] is not None: lines.append((ja_, st[k], "#e00000", "-" if k == "s2" else {"s1": ":", "s3": "--", "s4": "-."}[k], 2.4 if k == "s2" else 1.0))
        for k in ("t1", "t2", "t3", "t4"):
            if o[f"{k}_px"] != "": lines.append((("利確t2 " if k == "t2" else f"利{k} ") + str(o[f"{k}_src"]), o[f"{k}_px"], {"t1": "#c08000", "t2": "#1546d0", "t3": "#a000c0", "t4": "#008080"}[k], "-" if k == "t2" else "--", 3.0 if k == "t2" else 1.2))
        used = {round(v[1], 3) for v in lines}
        for p, s_ in det["alive"]:
            if round(p, 3) not in used and y0 <= p <= y1: lines.append((f"候補 {s_}", p, "#888", ":", .9)); used.add(round(p, 3))
        inside, out = [], []
        for nm, px, col, ls, lw in lines:
            pips = "" if nm == "入る値段" else f" {100 * sg * (px - E):+.1f}pips"
            text = f"{nm} {px:.3f}{pips}"
            if y0 <= px <= y1: ax.axhline(px, color=col, ls=ls, lw=lw, zorder=3); inside.append((px, text, col))
            else: out.append((px, text, col))
        step = (y1 - y0) / (38 if tf == "M5" else 24); ys = []; last = -1e9
        for px, _t, _c in sorted(inside):                # 名前は右の外。重なる時は上へずらし、枠の上に出たら下へ詰める
            last = max(px, last + step); ys.append(last)
        top = y1
        for i in range(len(ys) - 1, -1, -1):
            ys[i] = min(ys[i], top); top = ys[i] - step
        for (px, text, col), ty in zip(sorted(inside), ys):
            ax.annotate(text, xy=(w + 1, px), xytext=(w + 2.5 * (w / 60), ty), fontsize=12, color=col, va="center", annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=.6))
        for k, (px, text, col) in enumerate(sorted(out, key=lambda q: -q[0])):
            up = px > y1; j = sum(1 for q in sorted(out, key=lambda q: -q[0])[:k] if (q[0] > y1) == up)
            ax.text(.01, (.98 - .065 * j) if up else (.02 + .065 * j), f"{'↑' if up else '↓'} {text}", transform=ax.transAxes, fontsize=12, color=col, va="top" if up else "bottom", bbox=dict(fc="white", ec=col, lw=.8), zorder=12)
        # 場面の線(抜けて戻った線)
        jj = [d.n_at("M5", t) - 1 for t in ends]; xs = [i for i, j in enumerate(jj) if j >= start5]
        if xs: ax.plot(xs, [float(fn(jj[i])) for i in xs], color="#ff7f00", lw=2.2, zorder=4)
        ax.text(w * .5, float(np.clip(fn(n5 - 1), y0, y1)), f"場面の線({r.name})", color="#c05000", fontsize=12, va="bottom", zorder=11)
        for t, label in ((d.end["M5"][jt], "戻って触れた足"), (T, "返した足")):
            i = int(np.searchsorted(ends, t, "left"))
            if i <= w:
                i = min(i, w - 1); ax.axvline(i, color="#666", lw=.7, ls=":")
                ax.text(i, y0 + (.02 if label == "返した足" else .09) * (y1 - y0), label, fontsize=11, color="#333", ha="right")
        ax.set_title(ja + ("(縦の幅は損切りの案が見分けられる幅)" if tf == "M5" else ""), fontsize=14, loc="left")
        step_x = max(1, w // 8); ax.set_xticks(range(0, w, step_x)); ax.set_xticklabels([str(ends[i] + JST)[5:16].replace("T", " ") for i in range(0, w, step_x)], fontsize=10)
        ax.tick_params(axis="y", labelsize=11)
    head = picture_gate.headline(sg, E, S, TP) if hasattr(picture_gate, "headline") else ""
    fig.text(.01, .995, f"{name} 実験・観測専用・入ってよいではない  {row.id}  {str(T + JST)[:16].replace('T', ' ')} 日本時間  {x.side}", fontsize=18, va="top")
    fig.text(.01, .980, f"損切りs2 {risk:.1f}pips / 利確t2 {gain:.1f}pips({o['t2_src']}) = {rr:.2f}倍  {head}", fontsize=18, va="top", color="black" if ok else "#d00000")
    fig.text(.01, .964, f"K53(s2) {o['K53_s2']} / 押し戻りの外 {o['K53pull_s2']} / K57(t2) {o['K57_t2']} / K10(場面の足ATR3倍) {o['K10_tf']} / 5分足ATR {o['atr_m5_pips']}pips / t2 の近くの候補 {o['t2_cluster']}本 / 24時間のまたぎ {'対象外(キリ番でない)' if o['t2_yen_cross24h'] == '' else o['t2_yen_cross24h']}", fontsize=13, va="top")
    p = Path(folder) / f"{name}.png"; p.parent.mkdir(parents=True, exist_ok=True); fig.savefig(p, dpi=75); plt.close(fig)
    Image.open(p).convert("RGB").quantize(colors=128).save(p, optimize=True)
    print(name, row.id, row.src, x.side, row.K56_s2_t2, p.stat().st_size, flush=True)


if __name__ == "__main__":
    folder = sys.argv[1]; P = picks()
    if sys.argv[2] == "list":
        for k, r in P.items(): print(k, r.id, r.src, r.time_utc, r.side, r.K56_s2_t2, r.rep_type, r.rr_s2_t2)
    else:
        m1, c, d = A.load(); src = {n: A.source(n) for n in A.NAMES}
        for k in sys.argv[2:]: draw((m1, c, d, src), folder, k, P[k])
