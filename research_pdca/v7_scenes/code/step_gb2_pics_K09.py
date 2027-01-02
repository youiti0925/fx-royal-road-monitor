"""実験・観測専用 / READY通知不可 / 売買未使用。手順GB2 の K09 で ○× が替わった主の行を、人の目で確かめる絵にする。勝ち負けは読まない。
描く足は入る時刻より前だけ(作りかけの足は1分足から作り、薄い色)。線と帯は step_gb2 / step_gb2_roleD の部品で引き直し、表 step_gb2_cols と合わなければ止まる。
場面: 替わり方ごとに id 順に並べ、random.Random(20270114).sample。×→○ は「日足の役割が変わった帯で○になった行」から 2 つ、残りの ×→○ の行全部から 2 つ。指定の 20 番号(_cf も)は選ばない。
python -B step_gb2_pics_K09.py 下書きのフォルダ   /   python -B step_gb2_pics_K09.py docs  (docs に置く。上書きしない)"""
import importlib.util
import io
import random
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("gb2p_base", "step_gb2.py"); RD = _load("gb2p_rd", "step_gb2_roleD.py"); np, pd = B.np, B.pd
for _f in fm.findSystemFonts():
    if "gothic" in _f.lower() or "cjk" in _f.lower():
        fm.fontManager.addfont(_f); plt.rcParams["font.family"] = fm.FontProperties(fname=_f).get_name(); break

SEED = 20270114
BAN = set("X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split())
TFJ = {"M5": "5分足", "M15": "15分足", "H4": "4時間足", "D": "日足"}
rd = lambda n: pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False)
jst = lambda t: str(np.datetime64(t, "m") + np.timedelta64(9, "h"))[5:16].replace("T", " ")
jsty = lambda t: str(np.datetime64(t, "m") + np.timedelta64(9, "h"))[:16].replace("T", " ")
pips = lambda v: f"{100 * v:.1f}pips"


def sample(df, n, skip=()):
    ids = [i for i in sorted(df.id) if i.replace("_cf", "") not in BAN and i not in skip]
    return random.Random(SEED).sample(ids, min(n, len(ids))), len(ids)


def pick(item):
    Y = rd("step_gb2_cols.csv.gz"); m = Y[Y.組 == "主"]; new, old = m[item + "_新"], m[item + "_前"]
    down = m[(old == "○") & (new == "×")]; up = m[(old == "×") & (new == "○")]
    plan = [("○→×", down, 4, "○→× の行全部", ())]
    if item == "K09":
        band = up[up.K09_決め.str.split("・").map(lambda x: "37" in x)]
        plan += [("×→○", band, 2, "×→○ のうち日足の役割が変わった帯で○になった行", ()), ("×→○", up, 2, "×→○ の行全部(上の 2 つを除く)", None)]
    else:
        plan += [("×→○", up, 4, "×→○ の行全部", ())]
    got, log = {"○→×": [], "×→○": []}, []
    for way, df, n, name, skip in plan:
        skip = tuple(got[way]) if skip is None else skip
        s, left = sample(df, n, skip); got[way] += s
        log += [dict(替わり方=way, 順=j + 1, id=i, 選んだ元=name, 元の主の行=len(df), 除外後=left, 種=SEED, 選び方="id順に並べて random.Random(種).sample") for j, i in enumerate(s)]
    M = Y.set_index("id", drop=False)
    return {k: [M.loc[i] for i in v] for k, v in got.items()}, pd.DataFrame(log)


class Data:
    def __init__(self):
        self.d = B.G.data()
        self.m1 = B.G.S.load(B.G.FA.CACHE)[0]; assert str(self.m1.t.max()) < "2024-02-01"
        self.mt = np.asarray(self.m1.t, "datetime64[ns]")
        self.B = rd("step_dw7_main.csv.gz").set_index("id")
        self.end = {tf: np.asarray(self.d.end[tf], "datetime64[ns]") for tf in ("M5", "M15", "H4", "D")}

    def bars(self, tf, T, count):
        """-> (o,h,l,c,終わり, 作りかけが有るか, 最初の足の番号)。閉じた足 + 入る時刻より前の1分足で作った足。全部で count 本。"""
        d = self.d; n = d.n_at(tf, T); end = self.end[tf]; assert end[n - 1] <= T
        i0 = int(np.searchsorted(self.mt, end[n - 1], "left")); i1 = int(np.searchsorted(self.mt, T, "left")); part = i1 > i0
        a = max(0, n - count + (1 if part else 0))
        arr = [np.array(x[a:n], float) for x in d.arr[tf]]; e = end[a:n]
        if part:
            z = self.m1.iloc[i0:i1]
            arr = [np.append(x, v) for x, v in zip(arr, (float(z.BidOpen.iloc[0]), float(z.BidHigh.max()), float(z.BidLow.min()), float(z.BidClose.iloc[-1])))]
            e = np.append(e, T)
        return (*arr, e, part, a)

    def scene(self, i):
        m = self.B.loc[i]; T = np.datetime64(m["入る時刻_utc"][:16], "ns")
        return dict(id=i, T=T, sg=1 if m["向き"] == "買い" else -1, E=float(m["入る値段"]), side=m["向き"], stop=float(m["損切り"]), tp=float(m["利確"]))


def candles(ax, o, h, l, c, part):
    for p in range(len(c)):
        col = "#d32f2f" if c[p] >= o[p] else "#1565c0"; al = .4 if part and p == len(c) - 1 else 1
        ax.plot([p, p], [l[p], h[p]], color=col, lw=.8, alpha=al)
        ax.add_patch(Rectangle((p - .35, min(o[p], c[p])), .7, max(abs(c[p] - o[p]), 1e-4), fc=col, ec=col, lw=.5, alpha=al))


def xticks(ax, e, step, day=False):
    at = list(range(0, len(e), step)); ax.set_xticks(at); ax.set_xticklabels([jsty(e[p])[2:10] if day else jst(e[p]) for p in at], fontsize=7.5); ax.tick_params(axis="y", labelsize=8)


def side_labels(ax, items):
    """右端の札。items=[(値段, 字, 色)]。重ならないように縦にずらす。"""
    lo, hi = ax.get_ylim(); items = sorted(items); gap = .17 / (ax.get_position().height * ax.figure.get_figheight())
    hs = [gap * (1 + q[1].count("\n") * .82) for q in items]
    ys = [min(max((q[0] - lo) / (hi - lo), 0), 1) for q in items]; want = list(ys)
    for j in range(1, len(ys)): ys[j] = max(ys[j], ys[j - 1] + (hs[j] + hs[j - 1]) / 2)
    shift = sum(b - a for a, b in zip(want, ys)) / max(len(ys), 1); ys = [y - shift for y in ys]
    if ys and ys[-1] > 1 - hs[-1] / 2:
        ys[-1] = 1 - hs[-1] / 2
        for j in range(len(ys) - 2, -1, -1): ys[j] = min(ys[j], ys[j + 1] - (hs[j] + hs[j + 1]) / 2)
    if ys and ys[0] < hs[0] / 2:
        ys[0] = hs[0] / 2
        for j in range(1, len(ys)): ys[j] = max(ys[j], ys[j - 1] + (hs[j] + hs[j - 1]) / 2)
    for (v, s, col), y in zip(items, ys):
        ax.annotate(s, (1.0, min(max((v - lo) / (hi - lo), 0), 1)), (1.035, y), xycoords="axes fraction", textcoords="axes fraction", fontsize=7.5, color=col, va="center",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=.6, shrinkA=0, shrinkB=0, relpos=(0, .5)))


def wrap(s, w):
    out = []
    for part in s.split("\n"):
        line, used = "", 0.0
        for t in re.findall(r"\d{4}-\d\d-\d\d|\d\d-\d\d \d\d:\d\d|\d\d:\d\d|\d+(?:\.\d+)?(?:〜\d+\.\d+)?(?:本分|本|pips|回|個|%)?|[A-Za-z]+|.", part):
            wd = sum(1.0 if ord(c) > 255 else .6 for c in t)
            if used + wd > w and line and t not in "。、)」→": out.append(line.rstrip()); line, used = "", 0.0
            line += t; used += wd
        out.append(line)
    return "\n".join(out)


def text(tx, body):
    tx.axis("off"); W = tx.get_position().width * tx.figure.get_figwidth() * 72
    hpt = tx.get_position().height * tx.figure.get_figheight() * 72
    scale = 1.0
    while True:
        bb = [(wrap(s, W / (z * scale) - 1), z * scale, c) for s, z, c in body]
        total = sum((s.count("\n") + 1) * z * 1.38 + 5 for s, z, _c in bb)
        if total <= hpt * 1.06 or scale < .75: break
        scale -= .03
    assert total <= hpt * 1.12, ("右の字が入りきらない", total, hpt)
    y = 1.04
    for s, z, col in bb:
        tx.text(0, y, s, transform=tx.transAxes, fontsize=z, va="top", color=col, linespacing=1.25); y -= ((s.count("\n") + 1) * z * 1.38 + 5) / hpt


def figure(rows, head, draw_row, unit=4.3):
    """rows の 1 件ごとに: 見出し1行 + 左の足 + 中の足 + 右の字。-> PNG の中身(300KB 以下)"""
    nr = len(rows); H = unit * nr + .7
    fig = plt.figure(figsize=(17, H), dpi=88)
    for r, S in enumerate(rows):
        top = 1 - (.65 + unit * r) / H; h = (unit - 1.25) / H; y0 = top - .6 / H - h
        a1 = fig.add_axes([.04, y0, .345, h]); a2 = fig.add_axes([.505, y0, .19, h]); tx = fig.add_axes([.787, y0, .208, h])
        gate = PG.headline(S["sg"], S["E"], S["stop"], S["tp"]); ok = PG.check(S["sg"], S["E"], S["stop"], S["tp"])[0]
        fig.text(.04, top - .05 / H, f"{r + 1}) {S['id']}  {S['side']}  入る {jsty(S['T'])}(日本時間)  入る値段 {S['E']:.3f}   {gate}", fontsize=10.5, va="top", color="black" if ok else "#b71c1c")
        body = draw_row(S, a1, a2); text(tx, body)
    fig.text(.04, 1 - .18 / H, head, fontsize=12, va="top")
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); data = buf.getvalue(); q = 256
    while len(data) > 300000 and q >= 32:
        t = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(t, "PNG", optimize=True); data = t.getvalue(); q //= 2
    sc = .94
    while len(data) > 300000:
        im = Image.open(io.BytesIO(buf.getvalue())).convert("RGB"); im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS); t = io.BytesIO(); im.quantize(48).save(t, "PNG", optimize=True); data = t.getvalue(); sc -= .04
    return data


def put(dest, name, data):
    out = ROOT / "docs/research/v7_scenes/step_gb2" if dest == "docs" else Path(dest)
    out.mkdir(parents=True, exist_ok=True); p = out / f"{name}.png"; v = 1
    while dest == "docs" and p.exists(): v += 1; p = out / f"{name}_v{v}.png"
    p.write_bytes(data); print(p, len(data), flush=True)


# ---------------- K09 ----------------
def pivots_of(Z, T, tf, v):
    """値段 v(3桁)の山谷。-> [(山谷の足の番号, +1/-1, 終値で越えた最初の足の番号 or None, 値段)]"""
    d = Z.d; L = B.lines4(d, T) if tf == "H4" else B.linesD(d, T); out = []
    for px, s, q in L:
        if f"{px:.3f}" != f"{v:.3f}": continue
        c = d.arr[tf][3][q + 1:d.n_at(tf, T)]; k = np.flatnonzero(s * (c - px) >= .01 - 1e-6)
        out.append((q, s, q + 1 + int(k[0]) if len(k) else None, px))
    return out


def info(Z, row):
    S = Z.scene(row["id"]); T, sg, E, d = S["T"], S["sg"], S["E"], Z.d; S["r"] = row
    up = row["K09_新"] == "○"; S["up"] = up; items = []
    if up:                                                    # 新しく届いた物(表の列)。この抜き出しは役割の帯か線
        sp = lambda c: [x for x in row[c].split("、") if x]
        for kind, tf, lo, hi, p, t in zip(*(sp("K09_届いた物_" + k) for k in ("種類", "足", "下端", "上端", "値段", "時刻"))):
            it = dict(kind=kind, tf=tf, lo=float(lo), hi=float(hi), reach=float(p), reach_t=np.datetime64(t, "ns"))
            if kind == "日足の役割が変わった帯":
                x = [x for x in RD.roles(d, T, sg) if abs(x["lo"] - it["lo"]) < 6e-4 and abs(x["hi"] - it["hi"]) < 6e-4]; assert len(x) == 1, ("役割の帯が引き直せない", S["id"]); it["role"] = x[0]
            items.append(it)
        assert items
    else:                                                     # 前に届いたと数えていた物(step_gb_dep)
        D = rd("step_gb_dep.csv.gz").set_index("id")
        for name in [x for x in D.at[S["id"], "K09_main_届いた物"].split("、") if x]:
            mm = re.fullmatch(r"(4時間足|日足)の線 (\d+\.\d+)", name); assert mm, ("この絵で扱っていない物", S["id"], name)
            tf = "H4" if mm[1] == "4時間足" else "D"; v = float(mm[2]); P = pivots_of(Z, T, tf, v)
            assert P and all(k is not None for _q, _s, k, _p in P), ("越えられていない線なのに外れた", S["id"], name, P)
            q, s, k, _p = max(P)                              # 一番新しい山谷
            once = any(B.once(d, T, sg, px, s_, q_, tf) for q_, s_, _k, px in P)
            items.append(dict(kind=f"{TFJ[tf]}の線", tf=tf, lo=v, hi=v, q=q, s=s, k=k, once=once, n=len(P)))
        assert items
    S["items"] = items
    S["tf"] = "D" if all(it["tf"] == "D" for it in items) else "H4"
    return S


def dist(E, lo, hi): return max(lo - E, E - hi, 0.0)


def draw_main(Z, ax, S):
    """上の足。-> 見ている本数"""
    tf, T, E, sg = S["tf"], S["T"], S["E"], S["sg"]; d = Z.d; n = d.n_at(tf, T)
    need = [x for it in S["items"] for x in ([it["q"], it["k"]] if "q" in it else ([it["role"]["first"]] + it["role"]["stops"] + [it["role"]["brk"]]) if "role" in it else []) if it["tf"] == tf]
    count = max(120, n - min(need) + 8) if need else 120
    o, h, l, c, e, part, a = Z.bars(tf, T, count); N = len(c)
    candles(ax, o, h, l, c, part)
    vals = [float(l.min()), float(h.max()), E] + [v for it in S["items"] for v in (it["lo"], it["hi"])]
    y0, y1 = min(vals), max(vals); pad = .05 * (y1 - y0); ax.set_xlim(-1, N + 1.5); ax.set_ylim(y0 - pad, y1 + 2.2 * pad)
    ax.axhline(E, color="black", lw=.9, ls="--")
    labels = [(E, f"{PG.entry_label(sg, E, S['stop'], S['tp'])} {E:.3f}", "black")]
    for it in S["items"]:
        lo, hi = it["lo"], it["hi"]; g = dist(E, lo, hi)
        if lo != hi:
            ax.axhspan(lo, hi, color="#6a1b9a", alpha=.16, lw=0)
            for v in (lo, hi): ax.axhline(v, color="#6a1b9a", lw=.9)
            labels.append(((lo + hi) / 2, f"{TFJ[it['tf']]}の役割が\n変わった帯\n{lo:.3f}〜{hi:.3f}\n" + ("入る値段は帯の中" if g == 0 else f"帯の端まで {pips(g)}"), "#6a1b9a"))
            R = it.get("role")
            if R:
                mark = lambda j, m, col, y: ax.plot([j - a], [y], m, ms=8, mfc="none" if m == "o" else col, mec=col, mew=1.4, zorder=6)
                for j in R["stops"]: mark(j, "o", "black", d.arr[tf][1 if sg > 0 else 2][j])
                mark(R["brk"], "^" if sg > 0 else "v", "#2eac3a", d.arr[tf][2 if sg > 0 else 1][R["brk"]])
                mark(R["ret"], "D", "#b71c1c", d.arr[tf][2 if sg > 0 else 1][R["ret"]])
        else:
            col = "#e67e22" if S["up"] else "#8d6e63"
            ax.axhline(lo, color=col, lw=1.5, ls="-" if S["up"] else (0, (6, 2)))
            labels.append((lo, f"前に数えた線\n{TFJ[it['tf']]} {lo:.3f}\n入る値段から\n{pips(g)}", "#5d4037"))
            if it["tf"] == tf:
                q, k, s = it["q"] - a, it["k"] - a, it["s"]
                ax.plot([q], [lo], "o", ms=9, mfc="none", mec="black", mew=1.3, zorder=6)
                ax.plot([k], [d.arr[tf][3][it["k"]]], "x", ms=11, color="#b71c1c", mew=2.4, zorder=7)
                ax.annotate(f"終値で越えた\n{jst(d.end[tf][it['k']])}", (k, d.arr[tf][3][it["k"]]), (0, 20 if s > 0 else -20), textcoords="offset points", ha="center", va="bottom" if s > 0 else "top",
                            fontsize=7.2, color="#b71c1c", bbox=dict(fc="white", ec="#b71c1c", lw=.5, pad=1.2), arrowprops=dict(arrowstyle="-", color="#b71c1c", lw=.6), zorder=8)
    xticks(ax, e, max(1, N // 5), tf == "D")
    side_labels(ax, labels)
    mk = "丸=線の元の山谷 赤×=越えた足" if not S["up"] else "丸=止まった所 緑=抜けた足 赤ひし形=反対側から止めた足"
    ax.set_title(f"{TFJ[tf]} {N}本  {mk}" + ("  薄い足=作りかけ" if part else ""), fontsize=8.5, loc="left")
    return N


def draw_entry(Z, ax, S):
    T, E, sg = S["T"], S["E"], S["sg"]
    o, h, l, c, e, part, a = Z.bars("M5", T, 70); N = len(c)
    candles(ax, o, h, l, c, part)
    vals = [float(l.min()), float(h.max()), E]
    for it in S["items"]:
        if it["lo"] == it["hi"] and abs(it["lo"] - E) < 3 * (max(vals) - min(vals)): vals.append(it["lo"])
    y0, y1 = min(vals), max(vals); pad = .08 * (y1 - y0); y0 -= pad; y1 += pad; ax.set_xlim(-1, N + 1.5); ax.set_ylim(y0, y1)
    ax.axhline(E, color="black", lw=.9, ls="--"); labels = [(E, f"{PG.entry_label(sg, E, S['stop'], S['tp'])}\n{E:.3f}", "black")]
    for it in S["items"]:
        lo, hi = it["lo"], it["hi"]
        if lo != hi:
            ax.axhspan(lo, hi, color="#6a1b9a", alpha=.16, lw=0)
            inside = [v for v in (lo, hi) if y0 < v < y1]
            for v in inside: ax.axhline(v, color="#6a1b9a", lw=.9); labels.append((v, f"帯の端\n{v:.3f}", "#6a1b9a"))
            if not inside: ax.text(.02, .97, "この絵の値段は全部、紫の帯の中" if lo <= y0 and y1 <= hi else "紫の帯はこの絵の外", transform=ax.transAxes, va="top", fontsize=7.5, color="#6a1b9a", bbox=dict(fc="white", ec="none", pad=1))
            if it["reach_t"] >= e[0]:
                p = int(np.searchsorted(e, it["reach_t"], "left")); ax.plot([p], [it["reach"]], "o", ms=10, mfc="none", mec="#6a1b9a", mew=1.6, zorder=6)
                labels.append((it["reach"], f"帯に触れた先\n{it['reach']:.3f}", "#6a1b9a"))
        elif y0 < lo < y1:
            ax.axhline(lo, color="#e67e22" if S["up"] else "#8d6e63", lw=1.5, ls="-" if S["up"] else (0, (6, 2)))
            labels.append((lo, f"前の線\n{lo:.3f}", "#5d4037"))
        else: labels.append((lo, f"前の線 {lo:.3f}\n(絵の外)", "#5d4037"))
    xticks(ax, e, 23); side_labels(ax, labels)
    ax.set_title("5分足 70本(右端が入る時)" + ("  薄い足=作りかけ" if part else ""), fontsize=8.5, loc="left")


def why(Z, S):
    d, E, sg = Z.d, S["E"], S["sg"]; r = S["r"]; body = [(f"答え {r['K09_前']} → {r['K09_新']}", 15, "#b71c1c")]
    if S["up"]:
        for it in S["items"]:
            R = it["role"]; tf = it["tf"]; day = lambda j: jst(d.end[tf][j]); yd = lambda j: jsty(d.end[tf][j])[:10]; g = dist(E, it["lo"], it["hi"])
            was, now = ("抵抗", "支え") if sg > 0 else ("支え", "抵抗")
            body.append((f"日足の役割が変わった帯 {it['lo']:.3f}〜{it['hi']:.3f}(幅 {pips(it['hi'] - it['lo'])})。" + ("入る値段は帯の中。" if g == 0 else f"入る値段から帯の端まで {pips(g)}。"), 9, "black"))
            body.append((f"帯の歴史(日付は日足が閉じた朝、日本時間)\n・{was}として止まった {len(R['stops'])}回: " + "、".join(yd(j) for j in R["stops"]) +
                         f"\n・抜けた日足: {yd(R['brk'])}\n・反対から{now}になった日足: {yd(R['ret'])}", 8.5, "#263238"))
            body.append((f"帯に届いた所: 5分足 {jst(it['reach_t'])} の先 {it['reach']:.3f}", 8.5, "#263238"))
        body.append(("前は、この帯を見ていなかった(日足は戻りの帯と山谷の線だけ)。新は、役割が変わった日足の帯に届けば ○。", 9, "#4a148c"))
    else:
        for it in S["items"]:
            tf, v = it["tf"], it["lo"]; q, k, s = it["q"], it["k"], it["s"]; what = "山" if s > 0 else "谷"
            t = (f"前に届いたと数えた線: {TFJ[tf]}の{what} {v:.3f}(入る値段から {pips(abs(E - v))})\n・{what}の足: {jsty(d.end[tf][q])} に閉じた足\n"
                 f"・{TFJ[tf]}の終値が線の{'上' if s > 0 else '下'}に出た最初の足: {jsty(d.end[tf][k])}、終値 {d.arr[tf][3][k]:.3f}({pips(s * (d.arr[tf][3][k] - v))} 外)")
            if it["once"]: t += "\n・越えたのは一度だけで、その後は終値で戻っていない(1度だけの線は数えない)"
            body.append((t, 8.5, "#263238"))
        body.append(("新は、線の足の終値が一度でも 1pips 以上向こうへ出た線を、支え・抵抗として数えない。ほかに届いた線も帯も無いので ×。", 9, "#4a148c"))
    return body


def main(dest):
    got, log = pick("K09")
    log.to_csv(TAB / "step_gb2_pic_scenes_K09.csv", index=False)
    Z = Data()
    for way, name in (("○→×", "K09_maru_batsu"), ("×→○", "K09_batsu_maru")):
        scenes = [info(Z, r) for r in got[way]]
        def row(S, a1, a2):
            N = draw_main(Z, a1, S); draw_entry(Z, a2, S)
            print(S["id"], way, jsty(S["T"]), "E", S["E"], S["tf"], N, [{k: v for k, v in it.items() if k != "reach_t"} for it in S["items"]], flush=True)
            return why(Z, S)
        head = f"K09  上の足の支え・抵抗の線や帯に届いたか。替わり方 {way.replace('→', ' → ')}。実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。時刻は日本時間。"
        put(dest, name, figure(scenes, head, row))


if __name__ == "__main__":
    main(sys.argv[1])
