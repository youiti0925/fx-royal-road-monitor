"""実験・観測専用 / READY通知不可 / 売買未使用。手順TR: K22(斜めの線がすぐ近くにあるか)の ○× が替わった場面の絵。勝ち負けは読まない。
足は入る時刻より前の物だけ(作りかけの足は 1 分足から)。場面は替わった主の行を id の順に並べ、種 20270112 の乱数で ×→○ 4 つ・○→× 4 つ。
python3 -B step_tr_pics_K22.py 置くフォルダ [後ろに付ける字]"""
import importlib.util
import io
import random
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


DB = _load("trp_db", "step_db_tri.py"); np, pd = DB.np, DB.pd
J3 = _load("trp_j3", "step_ck_join3.py")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image
for _f in fm.findSystemFonts():
    if "gothic" in _f.lower() or "cjk" in _f.lower():
        fm.fontManager.addfont(_f); plt.rcParams["font.family"] = fm.FontProperties(fname=_f).get_name(); break

SEED = 20270112
BAN = set("X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split())
TFW = {"M5": "5分足", "M15": "15分足", "H1": "1時間足"}
LINE, OLD = "#6a1b9a", "#757575"


def jst(t, year=False):
    s = str(np.datetime64(t, "m") + np.timedelta64(9, "h"))
    return s[:16].replace("T", " ") if year else s[5:16].replace("T", " ")


def select():
    X = pd.read_csv(TAB / "step_tr_k23k22.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "組_合わせ", "K22_前", "K22_新", "K22_場面の足", "K22_距離_終値から", "K22_距離_入る値段から"])
    c = X[(X["組_合わせ"] == "主") & (X.K22_新 != X.K22_前)]
    c = c[~c.id.str.replace("_cf", "").isin(BAN)].sort_values("id")
    rng = random.Random(SEED); out = []
    for old, new in (("×", "○"), ("○", "×")):
        ids = list(c[(c.K22_前 == old) & (c.K22_新 == new)].id)
        out.append((old, new, len(ids), rng.sample(ids, 4)))
    return out, c.set_index("id")


def ratio(x):
    return f"{x:.3f}" if abs(x - 2) < .005 else f"{x:.2f}"


def forming(d, tf, T):
    """入る時刻より前に閉じた 1 分足だけで作る、作りかけの足。"""
    n = d.n_at(tf, T); e1 = np.asarray(d.end["M1"], "datetime64[ns]")
    i0 = int(np.searchsorted(e1, np.asarray(d.end[tf], "datetime64[ns]")[n - 1], "right")); i1 = int(np.searchsorted(e1, T, "right"))
    if i1 <= i0: return None
    o, h, l, c = d.arr["M1"]
    return float(o[i0]), float(h[i0:i1].max()), float(l[i0:i1].min()), float(c[i1 - 1])


def candles(ax, o, h, l, c, fb, unit):
    for p in range(len(o)):
        col = "#d32f2f" if c[p] >= o[p] else "#1565c0"; ax.plot([p, p], [l[p], h[p]], color=col, lw=.7)
        ax.add_patch(Rectangle((p - .35, min(o[p], c[p])), .7, max(abs(c[p] - o[p]), unit), color=col))
    if fb:
        fo, fh, fl, fc = fb; p = len(o); col = "#ef9a9a" if fc >= fo else "#90caf9"
        ax.plot([p, p], [fl, fh], color=col, lw=1); ax.add_patch(Rectangle((p - .35, min(fo, fc)), .7, max(abs(fc - fo), unit), color=col))


def scene(d, read, r, t, i):
    tf = t["K22_場面の足"]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); E = float(r["入る値段"]); sg = 1 if r["向き"] == "買い" else -1
    q = read.pattern(d, T, tf); S = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, S, q)
    n = d.n_at(tf, T); n5 = d.n_at("M5", T); A = float(d.X["atr"]["M5"][n5 - 1]); close = float(d.arr["M5"][3][n5 - 1])
    L = [(side, e["ln"], float(read.v6h.at(e["ln"], n))) for side in ("upper", "lower") for e in S[side]]
    new = min(L, key=lambda x: abs(x[2] - E)); old = min(L, key=lambda x: abs(x[2] - close))
    de, dc = abs(new[2] - E) / A, abs(old[2] - close) / A
    assert abs(round(de, 2) - float(t["K22_距離_入る値段から"])) < .006 and abs(round(dc, 2) - float(t["K22_距離_終値から"])) < .006, (i, de, dc)
    assert ("○" if de <= 2 + 1e-9 else "×") == t["K22_新"] and ("○" if dc <= 2 + 1e-9 else "×") == t["K22_前"], (i, de, dc)
    assert np.asarray(d.end[tf], "datetime64[ns]")[n - 1] <= T and np.asarray(d.end["M5"], "datetime64[ns]")[n5 - 1] <= T
    return dict(i=i, tf=tf, T=T, E=E, sg=sg, n=n, n5=n5, A=A, close=close, n_lines=len(L), new=new, old=old, de=de, dc=dc,
                same=new[1][0] == old[1][0] and new[1][2] == old[1][2] and new[0] == old[0], st=float(r["損切り"]), tp=float(r["利確"]), side=r["向き"], ans=t["K22_新"], was=t["K22_前"])


def points(d, s, ln):
    """線を決めた 2 つの山(上の線)/谷(下の線)。-> [(足の番号, 値段)] 値段が足の先と合わなければ止まる。"""
    _, h, l, _ = d.arr[s["tf"]]; out = []
    for j in (int(ln[0]), int(ln[2])):
        v = ln[1] + ln[3] * (j - ln[0]); assert max(float(l[j]) - v, v - float(h[j]), 0) <= .03 + 1e-9, (s["i"], "丸の足が線に届いていない")
        out.append((j, float(v)))
    return out


def side_labels(ax, rows):
    lo, hi = ax.get_ylim(); rows = sorted(rows); ys = [(v - lo) / (hi - lo) for v, _t, _c in rows]
    for q in range(1, len(ys)): ys[q] = max(ys[q], ys[q - 1] + .085)
    for (v, text, col), y in zip(rows, ys):
        ax.annotate(text, (1.0, (v - lo) / (hi - lo)), (1.015, y), xycoords="axes fraction", textcoords="axes fraction", fontsize=7.5, color=col, va="center",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=.6, shrinkA=0, shrinkB=0))


def main_panel(ax, d, s):
    end5 = np.asarray(d.end["M5"], "datetime64[ns]"); end = np.asarray(d.end[s["tf"]], "datetime64[ns]"); n5, n, E, A = s["n5"], s["n"], s["E"], s["A"]
    a0 = n5 - 70; o, h, l, c = (x[a0:n5] for x in d.arr["M5"]); fb = forming(d, "M5", s["T"]); xe = 70
    unit = (h.max() - l.min()) / 600; candles(ax, o, h, l, c, fb, unit)
    per = {"M5": 1, "M15": 3, "H1": 12}[s["tf"]]
    x_of = lambda j: xe - (n - j) * per                              # 右端 = 今の足の番号 n。上の足 1 本 = 5分足 per 本
    assert per == 1 or (np.diff(end5[a0:n5]) == np.timedelta64(5, "m")).all(), (s["i"], "絵の中に足の抜けがあり、線がまっすぐに置けない")

    def path(ln, vnow):
        jj = [j for j in range(int(ln[0]), n) if x_of(j) >= -per]
        return np.array([x_of(j) for j in jj] + [xe]), np.array([ln[1] + ln[3] * (j - ln[0]) for j in jj] + [vnow])
    new, old = s["new"], s["old"]; xs, ys = path(new[1], new[2])
    ax.fill_between(xs, ys - 2 * A, ys + 2 * A, color="#ce93d8", alpha=.28, lw=0, zorder=.5)
    ax.plot(xs, ys, color=LINE, lw=2.0, zorder=3)
    lo, hi = min(l.min(), ys.min() - 2 * A, E), max(h.max(), ys.max() + 2 * A, E)
    if fb: lo, hi = min(lo, fb[2]), max(hi, fb[1])
    side = [(E, f"{PG.entry_label(s['sg'], E, s['st'], s['tp'])} {E:.3f}", "black"), (new[2], f"測った線 {new[2]:.3f}", LINE)]
    if not s["same"]:
        xo, yo = path(old[1], old[2]); ax.plot(xo, yo, color=OLD, lw=1.2, ls="-.", zorder=2.5)
        lo, hi = min(lo, yo.min()), max(hi, yo.max()); side.append((old[2], f"前に測った別の線 {old[2]:.3f}", OLD))
    outside = []
    for k, (j, v) in enumerate(points(d, s, new[1])):
        first = int(np.searchsorted(end5, end[j - 1], "right")); last = int(np.searchsorted(end5, end[j], "right"))
        if first < a0: outside.append(k + 1); continue
        _o, H, L_, _c = d.arr["M5"]; m = min(range(first, last), key=lambda q: min(abs(H[q] - v), abs(L_[q] - v)))
        ax.plot([m - a0], [v], "o", ms=11, mfc="none", mec="#e65100", mew=1.8, zorder=5)
        ax.annotate(str(k + 1), (m - a0, v), (0, 9 if new[0] == "upper" else -16), textcoords="offset points", fontsize=10, color="#e65100", ha="center", bbox=dict(fc="white", ec="none", pad=.1), zorder=6)
        lo, hi = min(lo, v), max(hi, v)
    pad = .09 * (hi - lo); ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(-1, xe + 12)
    ax.axhline(E, color="black", lw=.9, ls="--")
    ax.plot([69], [s["close"]], "x", color="black", ms=7, mew=1.4, zorder=6)
    ax.plot([xe], [E], "o", color="black", ms=4, zorder=6)
    ax.annotate("", (xe + 1.6, new[2]), (xe + 1.6, E), arrowprops=dict(arrowstyle="<->", color="#b71c1c", lw=1.1, shrinkA=0, shrinkB=0), zorder=6)
    for v in (E, new[2]): ax.plot([xe, xe + 2.2], [v, v], color="#b71c1c", lw=.7, zorder=6)
    ax.annotate(f"{100 * abs(new[2] - E):.1f}pips\n{ratio(s['de'])}倍", (xe + 1.6, (E + new[2]) / 2), (6, 0), textcoords="offset points", fontsize=8.5, color="#b71c1c", ha="left", va="center",
                bbox=dict(fc="white", ec="#b71c1c", lw=.5, pad=1.5), zorder=7)
    side_labels(ax, side)
    step = 12; ax.set_xticks(range(0, 70, step)); ax.set_xticklabels([jst(end5[a0 + p]) for p in range(0, 70, step)], fontsize=7.5); ax.tick_params(axis="y", labelsize=8)
    return outside


def whole_panel(ax, d, s):
    tf = s["tf"]; end = np.asarray(d.end[tf], "datetime64[ns]"); n, A = s["n"], s["A"]; ln = s["new"][1]
    pts = points(d, s, ln); a0 = max(0, min(int(ln[0]) - 6, n - 60)); o, h, l, c = (x[a0:n] for x in d.arr[tf]); fb = forming(d, tf, s["T"])
    candles(ax, o, h, l, c, fb, (h.max() - l.min()) / 400); xe = n - a0
    jj = np.arange(int(ln[0]), n + 1); yy = ln[1] + ln[3] * (jj - ln[0])
    ax.fill_between(jj - a0, yy - 2 * A, yy + 2 * A, color="#ce93d8", alpha=.28, lw=0, zorder=.5); ax.plot(jj - a0, yy, color=LINE, lw=1.6, zorder=3)
    for k, (j, v) in enumerate(pts):
        ax.plot([j - a0], [v], "o", ms=10, mfc="none", mec="#e65100", mew=1.8, zorder=5)
        ax.annotate(str(k + 1), (j - a0, v), (0, 8 if s["new"][0] == "upper" else -15), textcoords="offset points", fontsize=9, color="#e65100", ha="center", bbox=dict(fc="white", ec="none", pad=.1), zorder=6)
    ax.plot([xe], [s["E"]], "o", color="black", ms=4, zorder=6)
    ax.annotate("入る", (xe, s["E"]), (6, 0), textcoords="offset points", fontsize=7.5, va="center")
    lo, hi = min(l.min(), yy.min() - 2 * A, s["E"]), max(h.max(), yy.max() + 2 * A, s["E"])
    if fb: lo, hi = min(lo, fb[2]), max(hi, fb[1])
    pad = .24 * (hi - lo); ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(-1, xe + 5)
    m5 = s["n5"] - 70; first = int(np.searchsorted(end, np.asarray(d.end["M5"], "datetime64[ns]")[m5], "left")) - a0
    ax.axvspan(max(first, 0) - .5, xe + .5, color="#fff3c4", alpha=.5, lw=0, zorder=0)
    step = max(1, (n - a0) // 6); ax.set_xticks(range(0, n - a0, step)); ax.set_xticklabels([jst(end[a0 + p]) for p in range(0, n - a0, step)], fontsize=7); ax.tick_params(axis="y", labelsize=7.5)
    ax.set_title(f"線の全体({TFW[tf]})。黄色い所が上の絵の範囲", fontsize=8, loc="left")


def wrap(s, w=30):
    out, line, used = [], "", 0.0
    import re
    for t in re.findall(r"\d+(?:[.:-]\d+)*(?:pips|倍|本|つ)?|[A-Za-z]+|.", s):
        wd = sum(1.0 if ord(c) > 255 else .6 for c in t)
        if used + wd > w and line and t not in "。、)」": out.append(line); line, used = "", 0.0
        line += t; used += wd
    return "\n".join(out + [line])


def text(ax, d, s, outside):
    ax.axis("off"); ln = s["new"][1]; end = np.asarray(d.end[s["tf"]], "datetime64[ns]"); pts = points(d, s, ln)
    word = "山" if s["new"][0] == "upper" else "谷"; pips = lambda v: f"{100 * v:.1f}pips"
    gap = abs(s["new"][2] - s["E"]); gapc = abs(s["old"][2] - s["close"])
    body = [(f"答え {s['ans']}", 15, "#1b5e20" if s["ans"] == "○" else "#b71c1c"),
            (f"前の答え {s['was']} → 今の答え {s['ans']}", 10, "black"),
            (wrap(f"今の測り方: 入る値段 {s['E']:.3f} から線 {s['new'][2]:.3f} まで {pips(gap)} = 普段の値幅の {ratio(s['de'])}倍") + f"\n2倍({pips(2 * s['A'])})までなら「近い」", 9, "black"),
            (wrap(f"前の測り方(黒い×。直前の5分足の終値 {s['close']:.3f} から): {pips(gapc)} = {ratio(s['dc'])}倍"), 9, "#263238"),
            (wrap(f"普段の値幅(5分足)= {pips(s['A'])}。薄い紫の帯 = 線から上下に2倍ずつ"), 8.5, "#263238"),
            (wrap(f"測った線: {TFW[s['tf']]}の{word}2つを結んだ{'右下がり' if ln[3] < 0 else '右上がり' if ln[3] > 0 else '平ら'}の線"), 8.5, LINE),
            ("\n".join(f"{word}{k + 1}: {jst(end[j])} に閉じた足 {v:.3f}" for k, (j, v) in enumerate(pts)), 8.5, LINE)]
    if not s["same"]: body.append((wrap(f"前の測り方で一番近かったのは別の線(灰色の点と線の線。右端 {s['old'][2]:.3f})"), 8.5, OLD))
    if outside: body.append((wrap(f"{word}{'・'.join(map(str, outside))} の丸は上の70本より前(下の絵)"), 8.5, "#4a148c"))
    body.append((f"引けている斜めの線は全部で {s['n_lines']}本", 8.5, "gray"))
    y = 1.0; hpt = ax.get_position().height * ax.figure.get_figheight() * 72
    total = sum((b.count("\n") + 1) * z * 1.35 + 5 for b, z, _c in body); scale = min(1.0, hpt / total)
    for b, z, col in body:
        ax.text(0, y, b, transform=ax.transAxes, fontsize=z * scale, va="top", color=col, linespacing=1.25); y -= ((b.count("\n") + 1) * z * 1.35 + 5) * scale / hpt


def main(folder, tag=""):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    sel, T_ = select(); B = J3.load(TAB, "step_dw7_main").set_index("id")
    d = DB.A.load()[2]; read = DB.CY.read
    assert max(np.asarray(d.end[k], "datetime64[ns]").max() for k in ("M1", "M5", "M15", "H1")) <= np.datetime64("2024-02-01T00:00")
    rows = []
    for old, new, total, ids in sel:
        H = 20.5; fig = plt.figure(figsize=(15, H), dpi=88)
        outer = fig.add_gridspec(4, 1, left=.05, right=.985, top=1 - .95 / H, bottom=.4 / H, hspace=.27)
        for k, i in enumerate(ids):
            s = scene(d, read, B.loc[i], T_.loc[i], i)
            g = outer[k].subgridspec(2, 3, width_ratios=[2.0, .36, 1], height_ratios=[2.1, 1], hspace=.36, wspace=.02)
            ax = fig.add_subplot(g[0, 0]); aw = fig.add_subplot(g[1, 0]); tx = fig.add_subplot(g[:, 2])
            outside = main_panel(ax, d, s); whole_panel(aw, d, s); text(tx, d, s, outside)
            ok = PG.check(s["sg"], s["E"], s["st"], s["tp"])[0]; fb = forming(d, "M5", s["T"])
            ax.set_title(f"{i}  {s['side']}  入る {jst(s['T'], True)}(日本時間)  5分足70本   {PG.headline(s['sg'], s['E'], s['st'], s['tp'])}" + ("   右端の薄い足=作りかけ" if fb else ""),
                         fontsize=9, loc="left", color="black" if ok else "#b71c1c")
            rows.append(dict(絵=f"K22_{'x_to_o' if old == '×' else 'o_to_x'}{tag}.png", 順=k + 1, id=i, 前=old, 新=new, 替わった主の行の数=total, 種=SEED,
                             選び方="組_合わせ=主でK22_新とK22_前が違う行から指定の20番号(_cf含む)を除き、id順に並べてrandom.Random(種).sample(4)。×→○を先に引く"))
            print(i, old, new, s["tf"], s["side"], "入る", s["E"], "終値", s["close"], "線", round(s["new"][2], 3), "前の線", round(s["old"][2], 3), "値幅pips", round(100 * s["A"], 2),
                  "今pips", round(100 * abs(s["new"][2] - s["E"]), 1), ratio(s["de"]), "前pips", round(100 * abs(s["old"][2] - s["close"]), 1), ratio(s["dc"]), "同じ線", s["same"], "丸が外", outside,
                  PG.headline(s["sg"], s["E"], s["st"], s["tp"]), flush=True)
        fig.text(.05, 1 - .22 / H, f"K22  斜めの線がすぐ近くにあるか。前の答え {old} → 今の答え {new} の4場面。実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。", fontsize=12, va="top")
        buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
        t = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(64).save(t, "PNG", optimize=True); data = t.getvalue()
        p = folder / f"K22_{'x_to_o' if old == '×' else 'o_to_x'}{tag}.png"; assert not ("docs" in p.parts and p.exists()), "置いた絵は上書きしない"
        p.write_bytes(data); print(p, len(data))
    pd.DataFrame(rows).to_csv(folder / "scenes.csv" if "docs" not in folder.parts else TAB / "step_tr_pic_scenes_K22.csv", index=False)


if __name__ == "__main__":
    main(*sys.argv[1:])
