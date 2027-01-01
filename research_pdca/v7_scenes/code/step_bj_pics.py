"""実験。観測専用 / READY通知不可 / 売買未使用。手順BJ の 12 行の絵(確かめ用。入った後の足を描くのはこの 12 行だけ)。
python -B step_bj_pics.py 始め 終わり"""
import importlib.util
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


O = _load("v7bjop", HERE / "code/step_bj_out.py")
AW = _load("v7bjaw", HERE / "code/step_aw_pics.py")
plt, B, np, pd, TAB = AW.plt, O.B, O.np, O.pd, O.TAB
picture_gate = _load("picture_gate_bj", HERE.parents[1] / "scripts/picture_gate.py")     # 見出しと入る所の文字(2倍に足りない物は「見送り」)
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bj"
J = np.timedelta64(9, "h")


def jst(t, f="%d %H:%M"):
    return pd.Timestamp(np.datetime64(t, "ns") + J).strftime(f)


def candles(ax, o, h, l, c):
    for i in range(len(o)):
        col = "#0a8a3a" if c[i] >= o[i] else "#c22"
        ax.vlines(i, l[i], h[i], color=col, lw=.6); ax.add_patch(plt.Rectangle((i - .35, min(o[i], c[i])), .7, max(abs(c[i] - o[i]), 2e-4), color=col, lw=0))


def gate_text(sg, r, e, stop, tp, fn):
    """入る値段がある物だけ picture_gate を通す。損切りが反対側に置けない時は None。"""
    v = r.get(f"{e}_entry_px", "")
    if v == "" or stop is None or tp is None or not sg * (float(v) - stop) > 0: return None
    return fn(sg, float(v), stop, tp)


def marks(r, e_list, sg, stop, tp):
    """-> [(時刻, 値段, 名前, 色, 形)]。同じ時刻と値段はまとめる。"""
    got = {}
    def add(t, px, name, col, mk):
        if t and px not in ("", None):
            k = (t, round(float(px), 3), col, mk); got.setdefault(k, []).append(name)
    for e in e_list:
        g = lambda k: r.get(f"{e}_{k}", "")
        label = gate_text(sg, r, e, stop, tp, picture_gate.entry_label) or "入れない(損切りが置けない)"
        add(g("entry_t"), g("entry_px"), f"{e} {label}", "#1a4fd0", "^" if r["side"] == "買い" else "v")
        for s in ("xA", "xB", "xC", "xD"):
            add(g(f"{s}_t"), g(f"{s}_px"), f"{e}:{s}", "#000000", "X")
            if g(f"{s}_re") == "入り直す":
                add(g(f"{s}_re_t"), g(f"{s}_re_px"), f"{e}:{s}後入り直し", "#d07000", "D")
                for tag, ja in (("hold", "持つ"), ("same", "同じ降り方")): add(g(f"{s}_re_{tag}_t"), g(f"{s}_re_{tag}_px"), f"{e}:{s}後・{ja}の出", "#7b1fa2", "s")
    return [(k[0], k[1], " ".join(v), k[2], k[3]) for k, v in sorted(got.items())]


def draw(c, y, r, no):
    s = c.s; sg = s["sg"]; m = c.m; T = s["T"]; ms = marks(r, ("e0", "e1"), sg, s["stop"], s["tp"])
    last = max(np.datetime64(t, "ns") for t, *_ in ms); first = np.datetime64(r["e0_entry_t"], "ns")
    fig = plt.figure(figsize=(18, 12))
    fig.text(.006, .992, f"実験・観測専用・入ってよいではない   {no}  {r['id']}  {r['side']}  {r['line']}  {jst(T, '%Y-%m-%d %H:%M')}(日本時間)   降り方の確かめ用(入った後の足も描く)", fontsize=13, va="top")
    for k, e in enumerate(("e0", "e1")):
        head = gate_text(sg, r, e, s["stop"], s["tp"], picture_gate.headline)
        if head is None: txt, col = f"{e}: {r.get(e + '_status') or y[e + '_status']}", "#555"
        else:
            txt = f"{e}: {head}" + ("" if r.get(f"{e}_status") == "確かめた" else " 利確がもう手前なので確かめ無し"); col = "#c00" if head.startswith("見送り") else "#0a6"
        fig.text(.006 + .42 * k, .968, txt, fontsize=14, color=col, va="top")
    end5 = c.end
    for row, (tf, rect) in enumerate((("5分足", [.04, .52, .73, .41]), ("1分足", [.04, .05, .73, .41]))):
        ax = fig.add_axes(rect)
        if row == 0:
            a = int(np.searchsorted(end5, first - np.timedelta64(150, "m"), "left")); b = min(len(end5), int(np.searchsorted(end5, last + np.timedelta64(40, "m"), "right")))
            o_, h, l, cl = (v[a:b] for v in (c.O, c.H, c.L, c.C)); ends = end5[a:b]; candles(ax, o_, h, l, cl)
            xs = np.arange(b - a); ln = np.array([s["fn"](j) for j in range(a, b)]); atr = c.atr[a:b]
            ax.plot(xs, ln, color="#b8860b", lw=1.6); ax.plot(xs, ln - sg * .25 * atr, color="#b8860b", lw=.8, ls=":")
            ax.plot(xs, c.sma[a:b], color="#888", lw=1.0)
            at = lambda t: int(np.searchsorted(ends, np.datetime64(t, "ns"), "right"))      # 1分の開始時刻 -> その分を含む5分足
            ax.text(0, 1.01, "5分足(茶=線、点線=帯の端(xD)、灰=20本平均(xC))", transform=ax.transAxes, fontsize=11)
            labels = [jst(ends[i] - np.timedelta64(5, "m")) for i in range(b - a)]
        else:
            a = int(np.searchsorted(m["t"], first - np.timedelta64(30, "m"), "left")); b = min(len(m["t"]), int(np.searchsorted(m["t"], last + np.timedelta64(8, "m"), "right")))
            candles(ax, *(m[k_][a:b] for k_ in ("bo", "bh", "bl", "bc")))
            ln = np.array([s["fn"](int(np.searchsorted(end5, m["t"][k_], "right"))) for k_ in range(a, b)])
            ax.plot(np.arange(b - a), ln, color="#b8860b", lw=1.4)
            at = lambda t: int(np.searchsorted(m["t"][a:b], np.datetime64(t, "ns"), "left"))
            ax.text(0, 1.01, "1分足(Bid)。黒×=降りた所、青=入る、橙=入り直し、紫=入り直した後の出。丸の数字は右の表", transform=ax.transAxes, fontsize=11)
            labels = [jst(m["t"][k_]) for k_ in range(a, b)]
        n = len(labels)
        for v, col, name in ((s["stop"], "#d00", "損切り"), (s["tp"], "#080", "利確")):
            ax.axhline(v, color=col, lw=1.1, ls="--"); ax.text(n + .5, v, f"{name} {v:.3f}", color=col, fontsize=10, va="center")
        seen = []
        for num, (t, px, name, col, mk) in enumerate(ms, 1):
            x = at(t); ax.plot(x, px, marker=mk, color=col, ms=9 if mk != "X" else 10, ls="none", mfc="none" if mk in "sD" else col, mew=1.6)
            near = sum(abs(x - q) < n * .018 for q in seen); seen.append(x)
            up = 1 if near % 2 == 0 else -1
            ax.annotate(str(num), (x, px), textcoords="offset points", xytext=(5 * (near % 3 - 1), up * (13 + 11 * (near // 2))), fontsize=9.5, color=col, ha="center", va="center",
                        bbox=dict(boxstyle="circle,pad=0.15", fc="white", ec=col, lw=.8), arrowprops=dict(arrowstyle="-", color=col, lw=.5))
        ax.ticklabel_format(axis="y", useOffset=False, style="plain"); ax.set_xlim(-1, n); step = max(1, n // 10); ax.set_xticks(range(0, n, step)); ax.set_xticklabels(labels[::step], fontsize=9)
        lo, hi = ax.get_ylim(); pad = .08 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
    lines = []
    for e in ("e0", "e1"):
        g = lambda k: r.get(f"{e}_{k}", "")
        if r.get(f"{e}_status") != "確かめた": lines += [f"{e}: 確かめ無し", ""]; continue
        lines += [f"{e} {jst(g('entry_t'))} 入る {float(g('entry_px')):.3f}", f"線から {y[e + '_line_pips']}pips(ATR {y[e + '_line_atr']}倍)", f"新高値・安値 {jst(g('t_new_ext')) if g('t_new_ext') else '無し'}", f"一番先の条件: {g('first_cond')}"]
        for st in ("xA", "xB", "xC", "xD"):
            lines.append(f"{st} {g(st + '_reason')} {jst(g(st + '_t'))} {float(g(st + '_px')):.3f}" if g(st + "_px") else f"{st} {g(st + '_reason')}")
            if st != "xA" and g(st + "_re") not in ("", "対象外"): lines.append("  入り直し: " + g(st + "_re").replace("(先に元の利確か損切りに届いた)", "(先に届いた)"))
        lines.append("")
    if r.get("w_tri") == "○":
        lines += [f"三角 w1 {y['w1_px']} 損切り {y['w1_stop_px']}", f"反対側抜け {jst(r['w_reverse_t']) if r.get('w_reverse_t') else '無し'}" + ("(線が交わった後)" if r.get("w_reverse_after_apex") == "○" else "")]
    for k, t in enumerate(lines): fig.text(.845, .945 - .0158 * k, t, fontsize=9, va="top")
    rows = []
    for k, (t, px, name, col, _mk) in enumerate(ms):
        short = name.replace("後・持つの出", "後持つ").replace("後・同じ降り方の出", "後同じ").replace("後入り直し", "後再入")
        for e in ("e0", "e1"):          # 同じ e の降り方はまとめる: e0:xA e0:xB -> e0 xA・xB
            part = [w[3:] for w in short.split() if w.startswith(e + ":")]
            if part: short = " ".join(w for w in short.split() if not w.startswith(e + ":")) + f" {e} " + "・".join(part)
        words = f"{k + 1} {jst(t, '%H:%M')} {px:.3f} {short.strip()}"
        for i, w in enumerate(textwrap.wrap(words, 34)): rows.append((("   " if i else "") + w, col))
    top = .945 - .0158 * (len(lines) + 1); step = min(.0158, (top - .012) / max(len(rows), 1))
    for k, (words, col) in enumerate(rows): fig.text(.822, top - step * k, words, fontsize=7.6, va="top", color=col)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{no}.png"; fig.savefig(p, dpi=75); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(128).save(p, optimize=True)
    assert p.stat().st_size <= 300_000; print(p.name, p.stat().st_size)


def main(a, b):
    U = pd.read_csv(O.USED, comment="#", dtype=str).iloc[a - 1:b]
    R = pd.read_csv(TAB / "step_bj_check12.csv", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
    for (i, c, y), no in zip(O.context(list(U.id)), U.no): draw(c, y, R.loc[i].to_dict(), no)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
