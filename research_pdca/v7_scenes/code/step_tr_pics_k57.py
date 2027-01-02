"""実験・観測専用 / READY通知不可 / 売買未使用。手順TR の絵(K57): 数えなくした線で ○× が替わった場面を、人の目で照らすための絵。
勝ち負けは読まない。足は入る時刻までに閉じた物だけ(途中の足は 1 分足から作る薄い色)。絵の型は step_fy_pics に合わせる。
python3 -B code/step_tr_pics_k57.py 出す先のフォルダ"""
import importlib.util
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


DB = _load("tp_db", "step_db_tri.py"); np, pd = DB.np, DB.pd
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
SKIP = "X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split()
rd = lambda n: pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False)
H9 = np.timedelta64(9, "h")
jst = lambda t: str(np.datetime64(t, "m") + H9)[5:16].replace("T", " ")
day = lambda t: str(np.datetime64(t, "m") + H9)[:10]
TFJ = {"D": "日足", "H4": "4時間足", "M5": "5分足"}
ORANGE, BLUE, PURPLE, GREEN = "#e67e22", "#2471a3", "#6a1b9a", "#1b5e20"


def wrap(s, w=29):
    import re
    out, line, used = [], "", 0.0
    for t in re.findall(r"\d+(?:[.\-:]\d+)*(?:本|pips|円)?|[A-Za-z]+|\n|.", s):
        wd = sum(1.0 if ord(c) > 255 else .6 for c in t)
        if t == "\n" or (used + wd > w and line and t not in "。、)"):
            out.append(line); line, used = "", 0.0
            if t == "\n": continue
        line += t; used += wd
    return "\n".join(out + [line])


def scene(d, read, r, m):
    """場面の数字。線は K57_前 の近い線の全部(数えなくした物)。"""
    i = r["id"]; T = np.datetime64(m["入る時刻_utc"][:16], "ns"); sg = 1 if m["向き"] == "買い" else -1
    E, st, tp = (float(m[c]) for c in ("入る値段", "損切り", "利確"))
    assert T < np.datetime64("2024-02-01") and r["K57_近い線の全部"] == ""
    lines = []
    for item in r["K57_近い線の全部_前"].split(" / "):
        src, v = item.split(" "); v = float(v); tf = {"日足の山谷": "D", "4時間足の山谷": "H4"}[src]
        n = d.n_at(tf, T); col = 1 if sg > 0 else 2; x = d.arr[tf][col]
        qs = [int(q) for q in read.pivots(d, tf)[0 if sg > 0 else 1] if q <= n - 1 - read.WING[tf] and abs(x[q] - v) < 6e-4]
        assert len(qs) == 1, (i, v, qs)
        q = qs[0]; end = d.end[tf]; c = d.arr[tf][3]
        k = np.flatnonzero(sg * (c[q + 1:n] - v) >= .01 - 1e-9)
        own = None if not len(k) else (q + 1 + int(k[0]), round(float(100 * sg * (c[q + 1 + k[0]] - v)), 1))
        e5 = d.end["M5"]; c5 = d.arr["M5"][3]
        k5 = np.flatnonzero((e5 > end[q]) & (e5 <= T) & (sg * (c5 - v) >= .01 - 1e-9))
        back = np.flatnonzero(sg * (c[:n] - v) < 0)          # 終値が線の手前の側(入る向きの前)にあった最後の足
        lines.append(dict(v=v, tf=tf, q=q, n=n, own=own, k5=k5, back=int(back[-1]) if len(back) else None, ago=n - 1 - q))
    return dict(id=i, T=T, sg=sg, E=E, st=st, tp=tp, side=m["向き"], lines=lines, ans=r["K57"], prev=r["K57_前"])


def forming(d, tf, T):
    n = d.n_at(tf, T); e1 = d.end["M1"]
    i0 = int(np.searchsorted(e1, d.end[tf][n - 1], "right")); i1 = int(np.searchsorted(e1, T, "right"))
    if i1 <= i0: return None
    o, h, l, c = d.arr["M1"]
    return float(o[i0]), float(h[i0:i1].max()), float(l[i0:i1].min()), float(c[i1 - 1])


def candles(ax, d, tf, a, b, extra=None):
    o, h, l, c = d.arr[tf]
    bars = [(o[j], h[j], l[j], c[j], False) for j in range(a, b)] + ([(*extra, True)] if extra else [])
    wide = len(bars) < 200
    rng = max(x[1] for x in bars) - min(x[2] for x in bars)
    p = np.arange(len(bars))
    col = [("#ef9a9a" if x[3] >= x[0] else "#90caf9") if x[4] else ("#d32f2f" if x[3] >= x[0] else "#1565c0") for x in bars]
    ax.vlines(p, [x[2] for x in bars], [x[1] for x in bars], color=col, lw=.7)
    if wide:
        for q, x in enumerate(bars):
            ax.add_patch(Rectangle((q - .35, min(x[0], x[3])), .7, max(abs(x[3] - x[0]), rng / 600), color=col[q]))
    return min(x[2] for x in bars), max(x[1] for x in bars), len(bars)


def ticks(ax, d, tf, a, nx, fmt, count=6):
    step = max(1, nx // count); ps = range(0, min(nx, d.n_at(tf, np.datetime64("2024-02-01", "ns")) - a), step)
    ax.set_xticks(list(ps)); ax.set_xticklabels([fmt(d.end[tf][a + p]) for p in ps], fontsize=7.5); ax.tick_params(axis="y", labelsize=8)


def labels(ax, lo, hi, items, gap=.055):
    """右の端の札。重ならないように上下にずらす。"""
    items = sorted(items); ys = [(v - lo) / (hi - lo) for v, _t, _c in items]
    for q in range(1, len(ys)): ys[q] = max(ys[q], ys[q - 1] + gap)
    for q in range(len(ys) - 1, -1, -1): ys[q] = min(ys[q], 1.0 - gap * (len(ys) - 1 - q))
    for (v, text, col), y in zip(items, ys):
        ax.annotate(text, (1.0, (v - lo) / (hi - lo)), (1.012, y), xycoords="axes fraction", textcoords="axes fraction", fontsize=7.5, color=col,
                    va="center", annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=.6, shrinkA=0, shrinkB=0))


def long_panel(ax, d, s):
    tf = s["lines"][0]["tf"]; T = s["T"]; n = d.n_at(tf, T); sg = s["sg"]
    first = min(q["q"] for q in s["lines"])
    a = max(0, first - (20 if tf == "D" else 60))
    lo, hi, nx = candles(ax, d, tf, a, n, forming(d, tf, T))
    lo, hi = min(lo, s["tp"]), max(hi, s["tp"]); pad = .07 * (hi - lo); lo -= pad; hi += pad
    if tf == "D": hi += .16 * (hi - lo)
    else: hi += .35 * (hi - lo)
    labs = []
    for q in s["lines"]:
        ax.axhline(q["v"], color=ORANGE, lw=1.6); labs.append((q["v"], f"数えなくした線 {q['v']:.3f}", "#a04000"))
    ax.axhline(s["tp"], color=BLUE, lw=1.2, ls="--"); labs.append((s["tp"], f"利確 {s['tp']:.3f}", BLUE))
    unit = TFJ[tf]
    for r, q in enumerate(s["lines"]):
        j = q["q"] - a
        ax.plot([j], [q["v"]], "o", ms=11, mfc="none", mec="#000000", mew=1.8, zorder=5)
        name = ("山" if sg > 0 else "谷") + (str(r + 1) if len(s["lines"]) > 1 else "")
        if len(s["lines"]) == 1 or r == 0:
            tag = ("山" if sg > 0 else "谷") + ("1・2(下の絵)" if len(s["lines"]) > 1 else "")
            ax.annotate(tag, (j, q["v"]), (0, 9 if sg > 0 else -18), textcoords="offset points", fontsize=10, ha="center" if len(s["lines"]) == 1 else "left", bbox=dict(fc="white", ec="none", pad=.1), zorder=6)
        if q["own"]:
            k, pips = q["own"]
            text = f"{name}の線を越えた足\n{day(d.end[tf][k])} 終値が{pips}pips{'上' if sg > 0 else '下'}"
        else:
            t5 = d.end["M5"][q["k5"][0]]; k = int(np.searchsorted(d.end[tf], t5, "left"))
            pips = round(float(100 * sg * (d.arr["M5"][3][q["k5"][0]] - q["v"])), 1)
            text = f"越えた5分足が入っている{unit}\n{jst(t5)} 5分足の終値が{pips}pips{'上' if sg > 0 else '下'}"
        p = k - a
        ax.axvspan(p - max(.5, nx / 500), p + max(.5, nx / 500), color="#43a047", alpha=.45, zorder=0)
        x0 = min(max((p + .5) / nx - .08, .01), .74); y0 = .98 - .13 * r
        if tf != "D": x0 = .52
        ax.annotate(text, (p, q["v"]), (x0, y0), textcoords="axes fraction", fontsize=7.5, color=GREEN, va="top",
                    bbox=dict(fc="white", ec=GREEN, lw=.5, pad=1.5), arrowprops=dict(arrowstyle="->", color=GREEN, lw=.8), zorder=7)
    ax.set_xlim(-nx * .01, nx * 1.01); ax.set_ylim(lo, hi); labels(ax, lo, hi, labs)
    ticks(ax, d, tf, a, n - a, (lambda t: day(t)[:7]) if tf == "D" else jst, 8 if tf == "D" else 6)
    return tf


def zoom_panel(ax, d, s):
    """越えた所を大きく。日足の線は日足、5分足だけが越えた線は 5分足。"""
    sg = s["sg"]; q0 = s["lines"][0]
    if q0["own"]:
        tf = q0["tf"]; ks = [q["own"][0] for q in s["lines"]]; qs = [q["q"] for q in s["lines"]]
        a = max(0, min(qs) - 10); b = min(d.n_at(tf, s["T"]), max(ks) + 12)
        if b - a > 190: a = max(0, min(ks) - 60)
    else:
        tf = "M5"; ks = [int(q["k5"][0]) for q in s["lines"]]; a = ks[0] - 40; b = min(d.n_at(tf, s["T"]), ks[0] + 30)
    lo, hi, nx = candles(ax, d, tf, a, b); pad = .12 * (hi - lo); lo -= pad; hi += pad
    labs = []
    for r, q in enumerate(s["lines"]):
        ax.axhline(q["v"], color=ORANGE, lw=1.6); labs.append((q["v"], f"{q['v']:.3f}", "#a04000"))
        k = ks[r] - a; ax.axvspan(k - .5, k + .5, color="#43a047", alpha=.3, zorder=0)
        if q0["own"] and q["q"] >= a:
            name = ("山" if sg > 0 else "谷") + (str(r + 1) if len(s["lines"]) > 1 else "")
            ax.plot([q["q"] - a], [q["v"]], "o", ms=11, mfc="none", mec="#000000", mew=1.8, zorder=5)
            ax.annotate(name, (q["q"] - a, q["v"]), (0, 9 if sg > 0 else -16), textcoords="offset points", fontsize=9, ha="center", bbox=dict(fc="white", ec="none", pad=.1))
    ax.set_xlim(-1, nx); ax.set_ylim(lo, hi); labels(ax, lo, hi, labs, .08)
    ticks(ax, d, tf, a, nx, day if tf == "D" else jst, 4)
    ax.set_title(f"越えた所を大きく({TFJ[tf]})。緑=越えた足", fontsize=8.5, loc="left")


def entry_panel(ax, d, s):
    T = s["T"]; n = d.n_at("M5", T); fb = forming(d, "M5", T); a = n - (59 if fb else 60)
    lo, hi, nx = candles(ax, d, "M5", a, n, fb)
    vals = [s["E"], s["st"], s["tp"]] + [q["v"] for q in s["lines"]]
    lo, hi = min([lo] + vals), max([hi] + vals); pad = .08 * (hi - lo); lo -= pad; hi += pad
    ax.axhspan(s["tp"] - .03, s["tp"] + .03, color=BLUE, alpha=.15)
    labs = []
    for v, name, col, lw, ls in [(s["E"], PG.entry_label(s["sg"], s["E"], s["st"], s["tp"]), "black", .9, "--"), (s["st"], "損切り", PURPLE, 1.4, ":"), (s["tp"], "利確", BLUE, 1.4, "--")] + [(q["v"], "数えなくした線", ORANGE, 1.6, "-") for q in s["lines"]]:
        ax.axhline(v, color=col, lw=lw, ls=ls); labs.append((v, f"{name} {v:.3f}", "#a04000" if col == ORANGE else col))
    ax.set_xlim(-1, nx + .5); ax.set_ylim(lo, hi); labels(ax, lo, hi, labs, .075)
    ticks(ax, d, "M5", a, n - a, jst, 4)
    ax.set_title("入る所(5分足60本)。青の帯=利確±3pips" + ("。右端の薄い足=作りかけ" if fb else ""), fontsize=8.5, loc="left")


def text_panel(tx, d, s):
    tx.axis("off"); sg = s["sg"]; up = "上" if sg > 0 else "下"; peak = "山" if sg > 0 else "谷"; tf = s["lines"][0]["tf"]
    body = [(f"答え {s['ans']}(前は {s['prev']})", 15, "#b71c1c" if s["ans"] == "×" else GREEN),
            ("理由(日付と時刻は日本時間。日足の日付は閉じた朝):", 8, "gray"),
            (wrap(f"今は、利確 {s['tp']:.3f} の前後3pipsに、数える山谷も1円のキリ番も無い。"), 9, "black")]
    for r, q in enumerate(s["lines"]):
        name = peak + (str(r + 1) if len(s["lines"]) > 1 else "")
        gap = round(100 * sg * (s["tp"] - q["v"]), 1)
        where = f"利確は線を{gap}pips越えた先" if gap > 0 else f"利確は線の{-gap}pips手前"
        t = f"前に数えた線: {TFJ[q['tf']]}の{name} {q['v']:.3f}({day(d.end[q['tf']][q['q']])}、入る時から{q['ago']}本前)。{where}。"
        if q["own"]:
            k, pips = q["own"]
            t += f"\n{day(d.end[q['tf']][k])}の日足の終値が{pips}pips{up}へ越えた。800本より昔の線なので、越えた物は数えない。"
        else:
            t5 = d.end["M5"][q["k5"][0]]; pips = round(float(100 * sg * (d.arr["M5"][3][q["k5"][0]] - q["v"])), 1)
            peak_close = round(float(100 * sg * (d.arr["M5"][3][q["k5"]] - q["v"]).max()), 1)
            j = q["q"] + 1; best = round(float(100 * sg * (d.arr[q["tf"]][3][j:q["n"]] - q["v"]).max()), 1)
            t += (f"\n{jst(t5)}に閉じた5分足の終値が{pips}pips{up}へ越えた(越えた5分足は{len(q['k5'])}本、一番先で{peak_close}pips)。越えた物は数えない。"
                  f"\n4時間足の終値は一度も越えていない(一番近い終値で線の{-best}pips手前)。")
        body.append((wrap(t), 9, "black"))
        if q["own"]:
            k = q["own"][0]; c = d.arr[q["tf"]][3][:q["n"]]; side = "上" if sg < 0 else "下"
            ret = np.flatnonzero(sg * (c - q["v"]) < 0); ret = ret[ret > k]
            if len(ret):
                start = int(ret[-1])
                while start - 1 in ret: start -= 1
                note = (f"参考: 越えた後、日足の終値が線の{side}へ戻った日は{len(ret)}日ある。今は{day(d.end[q['tf']][start])}から続けて{q['n'] - start}本、終値が線の{side}。"
                        if ret[-1] == q["n"] - 1 else f"参考: 越えた後、日足の終値が線の{side}へ戻った日は{len(ret)}日。最後の日は{day(d.end[q['tf']][int(ret[-1])])}。")
            else: note = f"参考: 越えた後、日足の終値は一度も線の{side}へ戻っていない(戻ったのは今の足の中)。"
            q["ret"] = (len(ret), note)
            body.append((wrap(note), 8.5, PURPLE))
    ok, risk, gain, rr = PG.check(sg, s["E"], s["st"], s["tp"])
    body.append((wrap(f"入る {s['E']:.3f} / 損切り {s['st']:.3f}({risk}pips) / 利確 {s['tp']:.3f}({gain}pips)"), 8.5, "#263238"))
    hpt = tx.get_position().height * tx.figure.get_figheight() * 72; y = 1.0
    total = sum((t.count("\n") + 1) * z * 1.35 + 5 for t, z, _c in body); scale = min(1.0, hpt / total)
    for t, z, col in body:
        tx.text(0, y, t, transform=tx.transAxes, fontsize=z * scale, va="top", color=col, linespacing=1.25); y -= ((t.count("\n") + 1) * z * 1.35 + 5) * scale / hpt


def draw(d, rows, path, part):
    nr = len(rows); H = 6.4 * nr + 1.0
    fig = plt.figure(figsize=(16, H), dpi=88)
    g = fig.add_gridspec(nr, 1, left=.04, right=.99, top=1 - 1.05 / H, bottom=.4 / H, hspace=.2)
    for r, s in enumerate(rows):
        row = g[r].subgridspec(2, 5, width_ratios=[1.0, .34, 1.0, .34, .92], height_ratios=[1.15, 1], hspace=.27, wspace=0)
        al = fig.add_subplot(row[0, 0:3]); az = fig.add_subplot(row[1, 0]); ae = fig.add_subplot(row[1, 2]); tx = fig.add_subplot(row[:, 4])
        tf = long_panel(al, d, s); zoom_panel(az, d, s); entry_panel(ae, d, s); text_panel(tx, d, s)
        al.set_title(f"{s['id']}  {s['side']}  入る {day(s['T'])} {jst(s['T'])[6:]}(日本時間)  {TFJ[tf]}({'山' if s['sg'] > 0 else '谷'}の丸から入る時まで)   {PG.headline(s['sg'], s['E'], s['st'], s['tp'])}", fontsize=9, loc="left")
    fig.text(.04, 1 - .2 / H, f"K57 利確が意味のある線のすぐ手前か上にあるか(前後3pips)  {part}  実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。", fontsize=12, va="top")
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); data = buf.getvalue(); q = 256
    while len(data) > 300000 and q >= 16:
        t = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(t, "PNG", optimize=True); data = t.getvalue(); q //= 2
    if len(data) > 300000:
        im = Image.open(io.BytesIO(buf.getvalue())).convert("RGB"); im = im.resize((int(im.width * .85), int(im.height * .85)), Image.LANCZOS); t = io.BytesIO(); im.quantize(64).save(t, "PNG", optimize=True); data = t.getvalue()
    assert len(data) <= 300000, len(data)
    assert not path.exists(), ("上書きしない", path)
    path.write_bytes(data); print(path, len(data))


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    X = rd("step_tr_k57.csv.gz"); M = rd("step_dw7_main.csv.gz").set_index("id")
    ch = X[(X.K57 != X.K57_前)]
    ids = sorted(i for i in ch.id if M.at[i, "組_合わせ"] == "主" and i.replace("_cf", "") not in SKIP)
    order = [ids[j] for j in np.random.default_rng(SEED).permutation(len(ids))]
    csv = TAB / "step_tr_pic_scenes_k57.csv"
    d = DB.A.load()[2]; read = DB.CY.read
    for tf in d.end: assert d.end[tf][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    g = ch.set_index("id")
    S = [scene(d, read, dict(g.loc[i], id=i), M.loc[i]) for i in order]
    pd.DataFrame([dict(id=s["id"], 絵=q // 3 + 1, 種=SEED, 選び方="K57とK57_前が違う主の行の全部(除く20番は含まれない)。id順を種で並べ替え", 前=s["prev"], 後=s["ans"]) for q, s in enumerate(S)]).to_csv(csv, index=False)
    for p in range(0, len(S), 3):
        draw(d, S[p:p + 3], out / f"TR_K57_{p // 3 + 1}.png", f"{p // 3 + 1}/2")


if __name__ == "__main__":
    main(sys.argv[1])
