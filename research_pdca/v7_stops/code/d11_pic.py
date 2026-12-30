"""実験。観測専用 / READY通知不可 / 売買未使用。
D11 の絵を1枚: 目では下向きのくさびに見えるのに、今の読みでは型の名前が付かない場面。
場面 = 前の絵 docs/research/v6/contact_item_g_02.png の K38 の「×の例」(entries_g.csv の G005、5分足)。
点線 = その絵の2本(左右5本の山谷の、確定した新しい2つずつ。v6c.k38 と同じ拾い方)。実線 = read.py が決まりで引いた線。
決まり(v6h.line_of_side)は変えない。勝ち負けと、場面の時刻より後の足は読まない。
python -B d11_pic.py DIR   (DIR は test_read.load の置き場)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


sys.path.insert(0, str(HERE.parent / "v7_reading/code"))
import test_read                                              # noqa: E402
import read                                                   # noqa: E402
P = _load("v7pics", HERE.parent / "v7_reading/code/pics.py")
zdow = _load("zdow", ROOT / "research_pdca/zone_scenes/code/dow.py")
np, pd, v6h, plt = read.np, read.pd, read.v6h, P.plt
ID, TF = "G005", "M5"
EYE_K = 5                                                     # 前の絵の山谷(zone_scenes/code/dow.py の K)


def check(d, n, up, a, b):
    """点線を持ち主の決まりに当てる(v6h.line_of_side と同じ数字)。"""
    o, h, l, c = d.arr[TF]; px = h if up else l; s = 1 if up else -1
    sl = (px[b] - px[a]) / (b - a); line = lambda i: px[a] + sl * (i - a)
    loc = v6h.local(d, TF, up); tol = .25 * float(d.X["atr"][TF][n - 1]); touches = []
    for i in loc[(loc >= a + 4) & (loc <= b - 4)]:
        if abs(px[i] - line(i)) <= tol and (not touches or i - touches[-1] >= 4): touches.append(int(i))
    outer = False
    for N in v6h.WINDOWS:
        L = loc[(loc >= n - N) & (loc <= n - 3)]
        outer |= int(L[np.argmax(s * px[L])]) in (a, b)
    i = np.arange(a, b + 1)
    return dict(px=px, line=line, length=b - a, touches=len(touches), outer=outer, crossed=bool((s * c[i] > s * line(i) + .001).any()))


def main(folder):
    from PIL import Image
    row = pd.read_csv(HERE.parent / "v6/tables/entries_g.csv", comment="#").set_index("name").loc[ID]
    m1, c = test_read.load(folder); d = read.prep(c); R = read.read(c, row["time_utc"])
    T = np.datetime64(R["T"], "ns"); n = d.n_at(TF, T); o, h, l, cl = d.arr[TF]
    top, bot = zdow.pivots(pd.DataFrame(dict(h=h[:n], l=l[:n])))
    eye = []
    for up, piv in ((True, top), (False, bot)):
        a, b = [j for j in sorted(piv) if j + EYE_K < n][-2:]
        eye.append((up, a, b, check(d, n, up, a, b)))
    solid = [(k == "upper", R["slant"][TF][k][0]) for k in ("upper", "lower") if R["slant"][TF][k]]
    name = R["pattern"][TF]["name"]; neck = [v["name"] for v in R["neck"][TF].values()]
    start = min([int(e["ln"][0]) for _, e in solid] + [a for _, a, _, _ in eye]) - 6

    fig = plt.figure(figsize=(22, 13))
    named = name != "なし" or any(x != "なし" for x in neck)
    fig.text(.01, .963, "下向きのくさびではない例。点線の間は 10.2→14.7 pips に広がる", fontsize=24, fontweight="bold")
    fig.text(.01, .935, f"{P.TFJ[TF]}  {P.jst(R['T'], '%Y-%m-%d %H:%M')}(日本時間)まで。これより後の足は描かない。 実験。観測専用 / READY通知不可 / 売買未使用", fontsize=15)
    way = lambda e: "右上がり" if e["ln"][3] > 0 else "右下がり"
    fig.text(.01, .900, "実線 = 決まりで引けた線(" + "、".join(f"{'上' if up else '下'}は{way(e)}" for up, e in solid) + "。下向きのくさびではない)", fontsize=17, color=P.PUR)
    mark = lambda good: "○" if good else "×"
    for y, (up, a, b, k) in zip((.872, .844), eye):
        fig.text(.01, y, f"{'上' if up else '下'}の点線: 両端の間 {k['length']}本(20本以上 {mark(k['length'] >= 20)})、間に触れた {k['touches']}回(2回以上 {mark(k['touches'] >= 2)})、"
                         f"端が一番外の山谷({mark(k['outer'])})" + ("、途中で終値が線の外に出た(×)" if k["crossed"] else ""), fontsize=17, color=P.RED)
    short = [("上" if up else "下") for up, _, _, k in eye if k["length"] < 20]
    few = all(k["touches"] < 2 for *_, k in eye)
    why = ([f"{'と'.join(short)}の点線が20本に足りない"] if short else []) + (["2本とも間の触れが2回に足りない"] if few else []) + \
          (["端が一番外の山谷ではない"] if not any(k["outer"] for *_, k in eye) else [])
    fig.text(.01, .812, "足りない決まり: " + "。".join(why), fontsize=18, fontweight="bold")

    p = P.Panel(fig, [.045, .055, .945, .735], d, TF, T, start)
    width = p.n - p.a; p.ax.set_xlim(-2, width + 9)
    for up, e in solid:
        xs = np.arange(int(e["ln"][0]), p.n + 1); p.ax.plot(xs - p.a, v6h.at(e["ln"], xs), color=P.PUR, lw=2.6)
    ys = []
    for up, a, b, k in eye:
        xs = np.arange(a, p.n); p.ax.plot(xs - p.a, k["line"](xs), color=P.RED, lw=2.6, ls=(0, (4, 3)))
        for j in (a, b):
            p.ax.plot(j - p.a, k["px"][j], "o", ms=12, mfc="none", mec=P.RED, mew=2.4)
            p.ax.annotate(f"{P.jst(str(d.end[TF][j]), '%H:%M')} {k['px'][j]:.3f}", (j - p.a, k["px"][j]), xytext=(0, 16 if up else -22),
                          textcoords="offset points", ha="center", fontsize=13, color=P.RED, bbox=dict(fc="white", ec="none", pad=1, alpha=.85))
        ys += list(k["px"][[a, b]])
    pad = .06 * (p.hi - p.lo); p.ax.set_ylim(p.lo - pad, p.hi + pad)
    out = ROOT / "docs/research/v7_stops/d11"; out.mkdir(parents=True, exist_ok=True); out = out / f"D11_{ID}.png"
    fig.savefig(out, dpi=75); plt.close(fig)
    P.dr.fixed(Image.open(out).convert("RGB"), out, 300_000)
    print(out, out.stat().st_size)
    print("5分足の型", name, "首の型", neck, "15分足の型", R["pattern"]["M15"]["name"])
    for up, a, b, k in eye: print("上" if up else "下", {x: k[x] for x in ("length", "touches", "outer", "crossed")})


if __name__ == "__main__":
    main(sys.argv[1])
