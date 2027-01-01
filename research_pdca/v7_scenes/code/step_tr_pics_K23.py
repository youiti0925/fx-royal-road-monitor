"""実験・観測専用 / READY通知不可 / 売買未使用。手順TR の K23 で ○× が替わった主の行を、人の目で確かめる絵にする。勝ち負けは読まない。
描く足は入る時刻より前だけ(作りかけの足は1分足から作り、薄い色)。線と条件の数は step_cz_k23 と同じ読み方で引き直し、表 step_tr_k23k22 と合わなければ止まる。
場面: 替わり方ごとに id 順に並べ、random.Random(20270112).sample で 4 個(足りなければ全部)。指定の 20 番号(_cf も)は選ばない。
python -B step_tr_pics_K23.py 下書きのフォルダ   /   python -B step_tr_pics_K23.py docs  (docs に置く。上書きしない)"""
import importlib.util
import io
import random
import re
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace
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


CZ = _load("trp_cz", "step_cz_k23.py"); B5, AU = CZ.mods(); np, pd, N = B5.np, B5.pd, B5.N
for _f in fm.findSystemFonts():
    if "gothic" in _f.lower() or "cjk" in _f.lower():
        fm.fontManager.addfont(_f); plt.rcParams["font.family"] = fm.FontProperties(fname=_f).get_name(); break

SEED = 20270112
BAN = set("X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split())
COND = ("上の足の山谷で引ける", "止まり3回以上", "キリ番から20pips以内", "抜けが3回より少ない")
TFJ = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足", "D": "日足"}
rd = lambda n: pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False)
jst = lambda t: str(np.datetime64(t, "m") + np.timedelta64(9, "h"))[5:16].replace("T", " ")


def pick():
    X = rd("step_tr_k23k22.csv.gz"); X = X[(X.K23_新 != X.K23_前) & (X.組_合わせ == "主")]
    got, log = {}, []
    for old in ("対象外", "○"):
        all_ = sorted(X[(X.K23_前 == old) & (X.K23_新 == "×")].id); ids = [i for i in all_ if i.replace("_cf", "") not in BAN]
        s = random.Random(SEED).sample(ids, min(4, len(ids)))
        got[old] = [X.set_index("id", drop=False).loc[i] for i in s]
        log += [dict(替わり方=f"{old}→×", 順=j + 1, id=i, 替わった主の行=len(all_), 番号の除外後=len(ids), 種=SEED, 選び方="id順に並べて random.Random(種).sample") for j, i in enumerate(s)]
    return got, pd.DataFrame(log)


class Scenes:
    def __init__(self):
        self.recs = CZ.scene_rows(B5); self.d = B5.B.load(); self.m1 = AU.S.load(AU.CACHE)[0]
        assert str(self.m1.t.max()) < "2024-02-01"
        self.mt = np.asarray(self.m1.t, "datetime64[ns]")
        self.B = rd("step_dw7_main.csv.gz").set_index("id")

    def bars(self, tf, T, count):
        """-> (o,h,l,c,終わり, 作りかけが有るか)。閉じた足と、入る時刻より前の1分足で作った足。"""
        d = self.d; n = d.n_at(tf, T); end = np.asarray(d.end[tf], "datetime64[ns]"); a = max(0, n - count)
        arr = [np.array(x[a:n], float) for x in d.arr[tf]]; e = end[a:n]; assert e[-1] <= T
        i0 = int(np.searchsorted(self.mt, end[n - 1], "left")); i1 = int(np.searchsorted(self.mt, T, "left"))
        part = i1 > i0
        j0, j1 = (int(np.searchsorted(self.mt, t, "left")) for t in (end[n - 2], end[n - 1])); q = self.m1.iloc[j0:j1]      # 足が Bid の1分足と同じ作りか
        if tf == "H1" and j1 > j0: assert abs(float(q.BidHigh.max()) - d.arr[tf][1][n - 1]) < 2e-3 and abs(float(q.BidClose.iloc[-1]) - d.arr[tf][3][n - 1]) < 2e-3, ("1分足と足が合わない", tf, end[n - 1])
        if part:
            z = self.m1.iloc[i0:i1]
            arr = [np.append(x, v)[-count:] for x, v in zip(arr, (float(z.BidOpen.iloc[0]), float(z.BidHigh.max()), float(z.BidLow.min()), float(z.BidClose.iloc[-1])))]
            e = np.append(e, T)[-count:]
        return (*arr, e, part)

    def scene(self, r):
        i = r["id"]; m = self.B.loc[i]; d = self.d
        T_s = m["入る時刻_utc"][:16]; T = np.datetime64(T_s, "ns"); sg = 1 if m["向き"] == "買い" else -1; E = float(m["入る値段"])
        rec = self.recs[i] if r["形"] == "e2" else dict(k23_tf="", k23_px="", k23_line_t="")
        new7 = AU.A.read_all(d, T, sg)[0]; k8 = AU.read_all(d, T, sg)[0]["k36_v8"]
        got = {c: new7[c] for c in ("k36v7_tf", "k36v7_lo", "k36v7_hi", "k36v7_brk_t")}; got["k36_v8"] = k8
        t = pd.read_csv(io.StringIO(pd.DataFrame([got]).to_csv(index=False)), dtype=str, keep_default_na=False).iloc[0]
        mv = SimpleNamespace(**t.to_dict()); rr = next(pd.DataFrame([dict(rec, time_utc=T_s)]).itertuples(index=False))
        L = N.lines2(d, T, sg, rr, mv); stf = L["a"][0] if "a" in L else None
        S = dict(id=i, m=m, T=T, sg=sg, E=E, r=r, lines={}, brk=np.datetime64(mv.k36v7_brk_t, "ns") if "d" in L else None, band_ans=k8)
        for k in ("a", "d"):
            if k not in L: continue
            tf, lv, lt = L[k][:3]; o, info = B5.count5(d, T, tf, lv, lt, sg, stf or tf)
            stops = len(info[("1", "k05")][0]); n2 = int(o["n_1_k05"]); px = float(lv)
            f1 = bool(B5.I.score4(d, T, tf, px)["f"][0]); f3 = bool(abs(px - np.round(px)) <= .2 + 1e-9); f4 = n2 - f1 - (stops >= 3) - f3
            assert f4 in (0, 1), ("条件の内訳が合わない", i, k)
            up = self.upper(T, tf, px); f1n = bool(up["hit5"]) if tf != "H4" else f1
            old = [f1, stops >= 3, f3, bool(f4)]; new = [f1n] + old[1:]
            col = "K23_場面の" if k == "a" else "K23_役割の"
            assert str(sum(old)) == r[col + "条件数_前"] and str(sum(new)) == r[col + "条件数_新"], ("表と条件の数が違う", i, k, old, new)
            S["lines"][k] = dict(px=px, tf=tf, old=old, new=new, stops=stops, up=up)
        if "d" in L:
            lo, hi = float(mv.k36v7_lo), float(mv.k36v7_hi)
            A1 = float(N.read.atr_i(d, "H1", d.n_at("H1", T) - 1 - d.off.get("H1", 0)))
            edge = max(lo - E, E - hi, 0.0); gap = abs(E - S["lines"]["d"]["px"])
            assert abs(edge / A1 - float(r["K23_距離ATR_端"])) < .0011 and abs(lo - float(r["K23_帯下"])) < 1e-3, ("表と帯が違う", i)
            S.update(lo=lo, hi=hi, A1=A1, edge=edge, gap=gap)
        return S

    def upper(self, T, tf, px):
        """条件1で使う4時間足の山谷(直近600本)。左右2本と左右5本。"""
        d = self.d; n = d.n_at("H4", T); W = .25 * B5.read.atr_i(d, "H4", n - 1 - d.off.get("H4", 0)); a = max(0, n - 600)
        o, h, l, c = (x[a:n] for x in d.arr["H4"]); F = pd.DataFrame(dict(o=o, h=h, l=l, c=c))
        P = {k: [(float(p), a + j) for p, j in B5.read.upper.pivots_k(F, k)] for k in (2, 5)}
        hit = {k: [q for q in P[k] if abs(q[0] - px) <= W + 1e-9] for k in (2, 5)}
        return dict(W=float(W), P5=P[5], hit2=hit[2], hit5=hit[5], near5=min(P[5], key=lambda q: abs(q[0] - px)))


def candles(ax, o, h, l, c, part):
    for p in range(len(c)):
        col = "#d32f2f" if c[p] >= o[p] else "#1565c0"; al = .4 if part and p == len(c) - 1 else 1
        ax.plot([p, p], [l[p], h[p]], color=col, lw=.8, alpha=al)
        ax.add_patch(Rectangle((p - .35, min(o[p], c[p])), .7, max(abs(c[p] - o[p]), 1e-4), fc=col, ec=col, lw=.5, alpha=al))


def xticks(ax, e, step):
    ax.set_xticks(range(0, len(e), step)); ax.set_xticklabels([jst(e[p]) for p in range(0, len(e), step)], fontsize=7.5); ax.tick_params(axis="y", labelsize=8)


def side_labels(ax, items):
    """右端の札。items=[(値段, 字, 色)]。重ならないように縦にずらす。"""
    lo, hi = ax.get_ylim(); items = sorted(items); gap = .044 * 4.1 / (ax.get_position().height * ax.figure.get_figheight()) * .72
    hs = [gap * (1 + q[1].count("\n")) for q in items]
    ys = [(q[0] - lo) / (hi - lo) for q in items]
    want = list(ys)
    for j in range(1, len(ys)): ys[j] = max(ys[j], ys[j - 1] + (hs[j] + hs[j - 1]) / 2)
    shift = sum(b - a for a, b in zip(want, ys)) / max(len(ys), 1); ys = [y - shift for y in ys]      # 込み合う時は上下に均す
    if ys and ys[-1] > 1:
        ys[-1] = 1
        for j in range(len(ys) - 2, -1, -1): ys[j] = min(ys[j], ys[j + 1] - (hs[j] + hs[j + 1]) / 2)
    for (v, s, col), y in zip(items, ys):
        ax.annotate(s, (1.0, (v - lo) / (hi - lo)), (1.015, y), xycoords="axes fraction", textcoords="axes fraction", fontsize=7.5, color=col, va="center",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=.6, shrinkA=0, shrinkB=0, relpos=(0, .5)))


def words(S):
    """-> (役割の言い方, 右の字の塊 [(字, 大きさ, 色)])"""
    r, sg, L = S["r"], S["sg"], S["lines"]
    role = "前は抵抗 → 今は支え" if sg > 0 else "前は支え → 今は抵抗"
    old, new = r["K23_前"], r["K23_新"]
    pips = lambda v: f"{100 * v:.1f}pips"
    body = [(f"答え {old} → {new}", 15, "#b71c1c")]
    d = L["d"]; A1 = S["A1"]
    near_old = S["gap"] < A1 - 1e-9; near_new = S["edge"] <= A1 + 1e-9
    body.append(("1時間足の普段の値幅 " + pips(A1) + "。帯が「近い」のは、この1本分以内。", 8.5, "black"))
    body.append((f"前の測り方(帯のまん中まで): {pips(S['gap'])} = {S['gap'] / A1:.2f}本分 → {'近い' if near_old else '遠いので帯は数えない'}\n"
                 f"新しい測り方(帯の端まで): {pips(S['edge'])} = {S['edge'] / A1:.2f}本分 → {'近い' if near_new else '遠いので帯は数えない'}", 9, "black"))
    for k, name in (("d", "役割が変わった帯"), ("a", "場面の線")):
        if k not in L: body.append(("場面の水平の線は無い。", 8.5, "#263238")); continue
        q = L[k]
        t = f"{name}({TFJ[q['tf']]})  {'まん中 ' if k == 'd' else ''}{q['px']:.3f}\n満たした条件: 前 {sum(q['old'])}個 → 新 {sum(q['new'])}個(4個で合格)\n"
        for j, c in enumerate(COND):
            a, b = ("○" if q["old"][j] else "×"), ("○" if q["new"][j] else "×")
            extra = f"({q['stops']}回)" if j == 1 else ""
            t += f"  {c}{extra}: {a}" + (f" → {b}" if a != b else "") + "\n"
        body.append((t.rstrip(), 8.5, "#263238"))
    if old == "対象外":
        why = "前は、場面の線が無く、帯もまん中までが1本分より遠いので「対象外」。新は端まで1本分以内なので数える。4個そろわないので ×。"
    else:
        lost = [n for k, n in (("d", "帯"), ("a", "場面の線")) if k in L and sum(L[k]["old"]) == 4 and sum(L[k]["new"]) < 4]
        why = f"前は{'と'.join(lost)}が4個そろって ○。4時間足の山谷を左右5本で数えると「上の足の山谷で引ける」が外れて {'と'.join(lost)}が3個になり ×。"
    body.append((why, 9, "#4a148c"))
    return role, body


def text(tx, body):
    tx.axis("off"); y = 1.02
    hpt = tx.get_position().height * tx.figure.get_figheight() * 72
    body = [(wrap(s, 33 * 9 / z), z, c) for s, z, c in body]
    total = sum((s.count("\n") + 1) * z * 1.35 + 5 for s, z, _c in body); scale = min(1.0, hpt * 1.04 / total)
    for s, z, col in body:
        tx.text(0, y, s, transform=tx.transAxes, fontsize=z * scale, va="top", color=col, linespacing=1.25); y -= ((s.count("\n") + 1) * z * 1.35 + 5) * scale / hpt


def wrap(s, w):
    out = []
    for part in s.split("\n"):
        line, used = "", 0.0
        for t in re.findall(r"\d+(?:\.\d+)?(?:本分|本|pips|回|個)?|[A-Za-z]+|.", part):
            wd = sum(1.0 if ord(c) > 255 else .6 for c in t)
            if used + wd > w and line and t not in "。、)」→": out.append(line); line, used = "", 0.0
            line += t; used += wd
        out.append(line)
    return "\n".join(out)


def panel(Z, ax, S, role):
    m, T, sg, E = S["m"], S["T"], S["sg"], S["E"]
    o, h, l, c, e, part = Z.bars("H1", T, 90); n = len(c)
    candles(ax, o, h, l, c, part)
    lo_, hi_ = S["lo"], S["hi"]
    vals = [float(l.min()), float(h.max()), E, lo_, hi_] + [q["px"] for q in S["lines"].values()]
    y0, y1 = min(vals), max(vals); pad = .04 * (y1 - y0); y0 -= pad; y1 += 4.5 * pad
    ax.set_xlim(-1, n + 3.5); ax.set_ylim(y0, y1)
    ax.axhspan(lo_, hi_, color="#6a1b9a", alpha=.18, lw=0)
    for v in (lo_, hi_): ax.axhline(v, color="#6a1b9a", lw=.9)
    ax.axhline(E, color="black", lw=.9, ls="--")
    labels = [(E, f"{PG.entry_label(sg, E, float(m['損切り']), float(m['利確']))} {E:.3f}", "black"),
              ((lo_ + hi_) / 2, f"役割の帯 {lo_:.3f}〜{hi_:.3f}", "#6a1b9a")]
    if "a" in S["lines"]:
        v = S["lines"]["a"]["px"]; ax.axhline(v, color="#e67e22", lw=2.0); labels.append((v, f"場面の線 {v:.3f}", "#a04000"))
    if S["edge"] > 0:
        edge = hi_ if E > hi_ else lo_
        ax.annotate("", (n + 1.2, E), (n + 1.2, edge), arrowprops=dict(arrowstyle="<->", color="#b71c1c", lw=1.3, shrinkA=0, shrinkB=0))
        labels.append(((E + edge) / 2, f"帯の端まで {100 * S['edge']:.1f}pips\n= 普段の値幅の{S['edge'] / S['A1']:.2f}本分", "#b71c1c"))
    else:
        labels.append((E - .001, "入る値段は帯の中(端まで 0pips)", "#b71c1c"))
    # 役割が変わった所
    brk = S["brk"]
    if brk >= e[0] - np.timedelta64(1, "h"):
        p = min(int(np.searchsorted(e, brk, "left")), n - 1); v = hi_ if sg > 0 else lo_
        ax.axvline(p, color="#1b5e20", lw=.9, ls=":")
        ax.plot([p], [v], "^" if sg > 0 else "v", ms=10, color="#1b5e20", zorder=5)
        x = min(max(p / (n + 4.5), .13), .87)
        ax.annotate(f"役割が変わった所 {jst(brk)}\n{role}", (p, y1), (x, .975), textcoords="axes fraction", ha="center", va="top", fontsize=7.5, color="#1b5e20",
                    bbox=dict(fc="white", ec="#1b5e20", lw=.5, pad=1.5))
    else:
        ax.text(.01, .975, f"役割が変わったのは {jst(brk)}(絵の左より前)。{role}", transform=ax.transAxes, va="top", fontsize=7.5, color="#1b5e20",
                bbox=dict(fc="white", ec="#1b5e20", lw=.5, pad=1.5))
    xticks(ax, e, 15)
    side_labels(ax, labels)
    gate = PG.headline(sg, E, float(m["損切り"]), float(m["利確"]))
    ax.set_title(f"{S['id']}  {m['向き']}  入る {jst(T)}(日本時間)  1時間足   {gate}" + ("   右端の薄い足=作りかけ" if part else ""), fontsize=9, loc="left")


def panel4(Z, ax, S):
    """○→×: 条件1が外れた線と、4時間足の山谷(左右5本=丸)。左右2本だけの山谷で当たっていた物は ×印。"""
    k = next(k for k in ("d", "a") if k in S["lines"] and sum(S["lines"][k]["old"]) == 4 and sum(S["lines"][k]["new"]) < 4)
    q = S["lines"][k]; U = q["up"]; px, W = q["px"], U["W"]; T = S["T"]
    n4 = Z.d.n_at("H4", T); first = min(j for _p, j in U["hit2"])
    count = min(600, max(100, n4 - first + 20))
    o, h, l, c, e, part = Z.bars("H4", T, count + 1)
    end = np.asarray(Z.d.end["H4"], "datetime64[ns]"); a = int(np.searchsorted(end, e[0], "left")); n = len(c)
    candles(ax, o, h, l, c, part)
    p5, j5 = U["near5"]; half = max(1.25 * abs(p5 - px), 1.0)       # 線の近くだけを大きく(遠い足と丸は上下に切れる)
    ax.set_ylim(px - half, px + half); ax.set_xlim(-1, n + 3.5)
    ax.axhspan(px - W, px + W, color="#e67e22", alpha=.22, lw=0); ax.axhline(px, color="#e67e22", lw=1.0)
    for p, j in U["P5"]:
        if j >= a: ax.plot([j - a], [p], "o", ms=7, mfc="none", mec="black", mew=1.1, zorder=5)
    for p, j in U["hit2"]:
        assert j >= a, "当たった山谷が絵の外"
        ax.plot([j - a], [p], "x", ms=10, color="#b71c1c", mew=2.0, zorder=6)
    assert not U["hit5"]
    xticks(ax, e, max(1, n // 7))
    side_labels(ax, [(px, f"{'帯のまん中' if k == 'd' else '場面の線'} {px:.3f}\n許す幅(帯)\n±{100 * W:.1f}pips", "#a04000")])
    seen = "絵の中" if j5 >= a else "絵の左より前"; cut = "線の近くだけを拡大"
    ax.set_title(f"上の足(4時間足)の確かめ: 丸=山谷(左右5本)  赤×=左右2本なら幅の中だった山谷 {len(U['hit2'])}個。"
                 f"丸の一番近い物は {100 * abs(p5 - px):.1f}pips 離れ({seen})。{cut}", fontsize=7.8, loc="left")


def draw(Z, scenes, head, two):
    nr = len(scenes); unit = 7.0 if two else 4.1; H = unit * nr + 1.2
    fig = plt.figure(figsize=(15, H), dpi=88)
    g = fig.add_gridspec(nr, 3, width_ratios=[2.0, .4, 1], left=.045, right=.985, top=1 - 1.0 / H, bottom=.4 / H, hspace=.2 if two else .28, wspace=.02)
    for r, S in enumerate(scenes):
        role, body = words(S)
        if two:
            sub = g[r, 0].subgridspec(2, 1, height_ratios=[1.45, 1], hspace=.32); panel(Z, fig.add_subplot(sub[0]), S, role); panel4(Z, fig.add_subplot(sub[1]), S)
        else: panel(Z, fig.add_subplot(g[r, 0]), S, role)
        text(fig.add_subplot(g[r, 2]), body)
    fig.text(.045, 1 - .22 / H, head, fontsize=12, va="top")
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); data = buf.getvalue(); q = 256
    while len(data) > 300000 and q >= 32:
        t = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(t, "PNG", optimize=True); data = t.getvalue(); q //= 2
    sc = .92
    while len(data) > 300000:
        im = Image.open(io.BytesIO(buf.getvalue())).convert("RGB"); im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS); t = io.BytesIO(); im.quantize(48).save(t, "PNG", optimize=True); data = t.getvalue(); sc -= .05
    return data


def main(dest):
    got, log = pick()
    out = ROOT / "docs/research/v7_scenes/step_tr" if dest == "docs" else Path(dest)
    out.mkdir(parents=True, exist_ok=True)
    log.to_csv(TAB / "step_tr_pic_scenes_K23.csv", index=False)
    Z = Scenes()
    for old, name, title in (("対象外", "K23_taishougai_batsu", "対象外 → ×"), ("○", "K23_maru_batsu", "○ → ×")):
        scenes = [Z.scene(r) for r in got[old]]
        for S in scenes:
            L = S["lines"]
            print(S["id"], old, jst(S["T"]), "E", S["E"], "band", S["lo"], S["hi"], "A1pips", round(100 * S["A1"], 1), "edge", round(100 * S["edge"], 1), round(S["edge"] / S["A1"], 2),
                  "mid", round(100 * S["gap"], 1), round(S["gap"] / S["A1"], 2), "brk", jst(S["brk"]), S["band_ans"],
                  {k: (q["tf"], round(q["px"], 3), sum(q["old"]), sum(q["new"]), q["old"], q["stops"], "W", round(100 * q["up"]["W"], 1), "near5", round(100 * abs(q["up"]["near5"][0] - q["px"]), 1)) for k, q in L.items()}, flush=True)
        head = f"K23  役割が変わった線が近くにあり、良い条件を満たすか。替わり方 {title}。実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。"
        data = draw(Z, scenes, head, old == "○")
        p = out / f"{name}.png"; v = 1
        while dest == "docs" and p.exists(): v += 1; p = out / f"{name}_v{v}.png"
        p.write_bytes(data); print(p, len(data), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
