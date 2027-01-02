"""実験。観測専用 / READY通知不可 / 売買未使用。場面の1日分の絵(上=5分足、下=15分足)。勝ち負けも、入る値段も、出る値段(負けて出る所・勝って出る所)も描かない。
python -B scene_pics.py DIR [番号 ...]   (DIR は scenes.py と同じ。tables/scene_lines_5days.csv と日ごとの控えを使う)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


S = _load("v7scenes", HERE / "code/scenes.py")
P = _load("v7pics", HERE.parent / "v7_reading/code/pics.py")
read, np, pd, v6h, plt, dr = S.read, S.np, S.pd, S.v6h, P.plt, P.dr
from PIL import Image                                        # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_a"
UP, DOWN, ORG = "#1565c0", "#ad1457", "#ef6c00"


def short(e):
    t = e["type"]; n = e["name"]
    if t == 1: return "型" if e["pat"] else "斜"
    if t == 2: return "山" if "二つの山" in n else "底"
    if t == 3: return "逆尊" if "逆三尊" in n else "尊"
    return "水" if t == 4 else "返"


def full(e):
    tf = {"H4": "4h", "H1": "1h", "M15": "15分", "M5": "5分"}[e["tf"]]
    n = e["name"]
    if e["type"] in (4, 5): n = n.split("の")[-1].rstrip(")") + ("返し" if e["type"] == 5 else "抜け") + f"{e['line_px']:.2f}"
    else: n = n.replace("型の線:", "型:").replace("斜めの線(", "斜め(")
    return f"{tf}{n}" + (f"({e['no']}回目)" if e["no"] > 1 else "")


def lines(p, d, E):
    """抜けた(返した)線。斜め・首はその足のパネルに、水平は両方に短く。"""
    for e in E:
        t = np.datetime64(e["T"], "ns"); j = p.x(e["T"])
        col = UP if e["sg"] > 0 else DOWN
        if e["type"] <= 3:
            if e["tf"] != p.tf: continue
            ln = e["ln"]; end = d.n_at(p.tf, t); a = max(int(ln[0]), p.a); xs = np.arange(a, end + 2)
            p.ax.plot(xs - p.a, v6h.at(ln, xs), color=col, lw=1.3, alpha=.8, ls="-" if e["type"] == 1 else "-.")
        else:
            w = 14 if p.tf == "M5" else 5
            p.ax.plot([max(j - w, 0), j + 2], [e["line_px"]] * 2, color=ORG, lw=1.6 if e["type"] == 4 else 2.6, alpha=.85)


def marks(p, d, G):
    _, h, l, c = d.arr[p.tf]; span = p.hi - p.lo
    for no, (T, sg, E) in enumerate(G, 1):
        j = p.x(T)
        if j < 0: continue
        i = p.a + j; y = float(l[i] - .018 * span if sg > 0 else h[i] + .018 * span)
        col = UP if sg > 0 else DOWN
        p.ax.plot(j, y, "^" if sg > 0 else "v", ms=8, color=col, zorder=5)
        p.ax.plot(j, float(d.arr["M5"][3][E[0]["i5"]]), "o", ms=4, mfc="none", mec="black", zorder=6)
        word = f"{no}" + "".join(dict.fromkeys(short(e) for e in E))
        up = sg < 0
        p.label(word, (j, y), col, 11, [(0, 9 if up else -9, "center", "bottom" if up else "top")] + P.around(up, "center"))


def one(k, folder, d):
    day = S.DAYS[k]; D = S.keep(Path(folder) / f"day{k}.pkl")
    E = [e for i in sorted(x for x in D if isinstance(x, int)) for e in D[i][0]]
    G = {}
    for e in E: G.setdefault((e["T"], -e["sg"]), []).append(e)
    G = [(T, -m, v) for (T, m), v in sorted(G.items())]
    bars = S.day_bars(d, day); T_end = d.end["M5"][bars[-1]]
    fig = plt.figure(figsize=(28, 17)); fig.canvas.draw()
    fig.text(.008, .975, f"{day}(日本時間)の場面 {len(G)} 個(線は {len(E)} 本)   実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは見ていない。試しの5日。止める条件は無い", fontsize=19)
    fig.text(.008, .951, "番号の字: 型=型の線の抜け 斜=斜めの線の抜け 底・山=二つの底/山の首 尊・逆尊=三尊の首 水=水平の線の抜け 返=水平の線で止まって返した。▲買い ▼売り。○=その足の終値。橙=水平の線、青/赤の線=抜けた斜め・首", fontsize=13)
    for tf, rect in (("M5", [.03, .40, .72, .525]), ("M15", [.03, .04, .72, .32])):
        first = int(np.searchsorted(d.end[tf], d.end["M5"][bars[0]], "left"))
        p = P.Panel(fig, rect, d, tf, T_end, first)
        for _ in (0,):
            lines(p, d, E)
        p.ax.set_ylim(p.lo - .03 * (p.hi - p.lo), p.hi + .03 * (p.hi - p.lo))
        marks(p, d, G)
        p.ax.set_title(f"{P.TFJ[tf]}(横軸は日本時間。足が閉じた時刻)", fontsize=14, loc="left")
        P.place(fig, p)
    n = len(G); cols = 1 if n <= 62 else 2; per = max((n + cols - 1) // cols, 1); step = min(.0185, .90 / per); fs = min(11.5, step * 17 * 72 * .72)
    for no, (T, sg, v) in enumerate(G, 1):
        col, row = divmod(no - 1, per)
        text = f"{no} {P.jst(T, '%H:%M')} {S.SIDE[sg]} " + " / ".join(dict.fromkeys(full(e) for e in v))
        width = 62 if cols == 1 else 30
        if len(text) > width: text = text[:width - 3] + f"…計{len(v)}本"
        fig.text(.757 + .122 * col, .925 - step * row, text, fontsize=fs if cols == 1 else min(fs, 8.5), color=UP if sg > 0 else DOWN, va="top")
    OUT.mkdir(parents=True, exist_ok=True); out = OUT / f"{day}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(day, "場面", n, "線", len(E), out.stat().st_size, flush=True)


if __name__ == "__main__":
    folder = sys.argv[1]; _, c = S.load(folder); d = read.prep(c)
    for k in [int(x) for x in sys.argv[2:]] or range(len(S.DAYS)): one(k, folder, d)
