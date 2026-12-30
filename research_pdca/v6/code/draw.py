"""実験。観測専用 / READY通知不可 / 売買未使用。v6 の絵。すべて判断の足まで(後の足は描かない)。
python -B draw.py sheets A B      tables/entries.csv(最大60)+ near.csv の A..B-1 行目
python -B draw.py contact"""
import sys
import importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6                                                  # noqa: E402
from v6 import v5, np, pd, JST, Z, DTF                     # noqa: E402

_s = importlib.util.spec_from_file_location("v5draw", ROOT / "research_pdca/v5/code/draw.py")
v5d = importlib.util.module_from_spec(_s); _s.loader.exec_module(v5d)
plt, P, TFJ = v5d.plt, v5d.P, v5d.TFJ
OUT = ROOT / "docs/research/v6"
BLUE, RED, GOLD, PUR, GRN, GRAY, ORG = v5d.BLUE, v5d.RED, v5d.GOLD, v5d.PUR, v5d.GRN, v5d.GRAY, v5d.ORG
FOOT = "【実験】実験。観測専用 / READY通知不可 / 売買未使用 ・ 絵は判断の足で終わり(後の値動きは描いていません)・ 所有者は未確認"
LAB = dict(L1="底1", L2="底2", L3="底3", neck="首", N1="首", N2="首", LS="左肩", head="頭", RS="右肩")
LABS = dict(L1="天井1", L2="天井2", L3="天井3", neck="首", N1="首", N2="首", LS="左肩", head="頭", RS="右肩")


def outside(p, value, text, col, lo, hi):
    """縦の幅を広げすぎない: 遠い値は線を引かず、端に字で出す。"""
    up = value > hi
    n = getattr(p, "nout", {True: 0, False: 0}); i = n[up]; n[up] += 1; p.nout = n
    p.ax.annotate(f"{'↑' if up else '↓'} {text}(絵の{'上' if up else '下'}の外)", (.02, .945 - .045 * i if up else .045 + .045 * i), xycoords="axes fraction", fontsize=16,
                  color=col, bbox=dict(fc="white", ec=col, alpha=.9, pad=2), zorder=10)


def left_panel(ax, c, m):
    r, s, f, v, k = m["r"], m["s"], m["f"], m["v"], m["k"]
    sg = r["sg"]; turn_ = v["strategy"] == "turn"; flip = r["type"] == "flip"
    tf = "M5" if turn_ else r["ptf"]; T = c.d.end["M5"][k]
    z = int(np.searchsorted(c.ends[tf], T, "right"))
    if flip: tpts, tbrk = [], None
    elif tf == r["ptf"]: tpts, tbrk = r["tpts"], r["tbrk"]
    else: tpts, tbrk = r["pts"], r["brk"]                  # turn の絵は5分足
    first = min(b for _, b, _ in tpts) if tpts else v["iL"]
    n = min(320 if turn_ else 260, max(80 if not flip else 100, z - first + max(40, (tbrk - first) if tpts else 70)))
    p = P(ax, c, tf, T, n=n, pad=max(8, n // 12), title=f"{TFJ[tf]}({'折り返しの足' if turn_ else '型の足'}。日本時間。右端が判断の足)")
    base_lo, base_hi = min(p.ys), max(p.ys); span = base_hi - base_lo
    lo, hi = base_lo - .9 * span, base_hi + 1.1 * span
    bl, bh = s["band"]
    if bh >= lo and bl <= hi:
        ax.axhspan(bl, bh, color=GRN, alpha=.14); p.y(max(bl, base_lo - .3 * span), min(bh, base_hi + .3 * span))
        p.labels.append(((max(bl, min(p.ys)) + min(bh, max(p.ys))) / 2, f"緑の帯=波の50〜61.8%\n{bl:.2f}〜{bh:.2f}", GRN))
    else:
        outside(p, (bl + bh) / 2, f"波の50〜61.8%の帯 {bl:.2f}〜{bh:.2f}", GRN, lo, hi)
    fl = s["flip"]
    if fl:
        col = BLUE if fl["ok"] else GRAY
        txt = f"役割が変わった線 {fl['line']:.3f}" + ("" if fl["ok"] else "\n(資格なし=数えない)")
        if lo <= fl["line"] <= hi:
            ax.axhspan(fl["line"] - Z, fl["line"] + Z, color=col, alpha=.22); p.hline(fl["line"], col, txt, lw=1.4, ls="-" if fl["ok"] else ":")
        else: outside(p, fl["line"], txt.replace("\n", ""), col, lo, hi)
    x1 = first - p.a
    if not flip: p.hline(r["line"], PUR, f"首 {r['line']:.3f}", lw=2.2, x0=max(-1.5, x1 - 1))
    lab = LAB if sg > 0 else LABS
    pts = [(nm, b - p.a, val) for nm, b, val in tpts]
    ax.plot([x for _, x, _ in pts if x >= 0], [val for _, x, val in pts if x >= 0], color=BLUE, lw=1.6, alpha=.6)
    for nm, x, val in pts:
        if x < 0: continue
        low = (nm in v6.BOTTOMS) == (sg > 0)
        ax.plot(x, val, "s", ms=11, mfc="none", mec=BLUE, mew=2)
        ax.annotate(lab[nm], (x, val), xytext=(0, -20 if low else 8), textcoords="offset points", ha="center", fontsize=16, color=BLUE,
                    bbox=dict(fc="white", ec="none", alpha=.75, pad=.5), zorder=12)
    def at5(j):                                            # 5分足の番号 -> この絵の横の位置
        return int(np.searchsorted(c.ends[tf], c.d.end["M5"][j], "left")) - p.a
    if v.get("iL") is not None:
        x = at5(v["iL"])
        if 0 <= x < p.n:
            y = float(c.d.l[v["iL"]] if sg > 0 else c.d.h[v["iL"]])
            ax.plot(x, y, "^" if sg > 0 else "v", ms=14, color="black", zorder=8)
            if turn_: ax.axvspan(x + .5, x + 2.5, color=GRAY, alpha=.25)
            ax.annotate("折り返しL\n(次の2本は下回らず)" if turn_ else "戻りの先", (x, y), xytext=(-130 if turn_ else 0, (-34 if turn_ else -24) if sg > 0 else 14), textcoords="offset points", ha="center", fontsize=14,
                        bbox=dict(fc="white", ec="none", alpha=.8, pad=.5), zorder=8)
    jb = v["k42"]["bar"]
    if jb is not None:
        x = at5(jb)
        if 0 <= x < p.n:
            y = float(c.d.h[jb] if sg > 0 else c.d.l[jb])
            ax.annotate("確認足", (x, y), xytext=(-30, 22 if sg > 0 else -30), textcoords="offset points", ha="center", fontsize=13, color=ORG,
                        arrowprops=dict(arrowstyle="->", color=ORG), zorder=8)
    if not flip:
        b = tbrk - p.a
        if 0 <= b < p.n:
            ax.axvspan(b - .5, b + .5, color=PUR, alpha=.22)
            ax.annotate("首を抜けた足", (b, .015), xycoords=("data", "axes fraction"), fontsize=14, color=PUR, ha="center", va="bottom")
    ax.axvspan(p.n - 1.5, p.n - .5, color="#ffb000", alpha=.35)
    for h in v["k40"]["hits"][-1:]:
        tfn, nm, zn, j = h[:4]
        t = c.d.end["M5"][j] if tfn == "5分足" else c.ends["M15"][j]
        x = int(np.searchsorted(c.ends[tf], t, "left")) - p.a
        if 0 <= x < p.n:
            y = float(c.arr[tf][2 if sg > 0 else 1][p.a + x])
            ax.annotate(f"反転の足\n({tfn} {nm})", (x, y), xytext=(-135 if turn_ else 0, (30 if turn_ else -52) if sg > 0 else (-52 if turn_ else 30)), textcoords="offset points", ha="center", fontsize=13,
                        color=GRN, arrowprops=dict(arrowstyle="->", color=GRN), bbox=dict(fc="white", ec="none", alpha=.8, pad=.5), zorder=7)
    e = v["entry"]
    ax.plot(p.n + 1, e, "*", ms=24, color="black", zorder=9); p.y(e)
    p.labels.append((e, f"★入る {e:.3f}\n({'線' if r['type'] == 'flip' else '首'}から{v['dist']}pips)", "black"))
    x0 = max(-1.5, p.n - 30)
    p.hline(v["stop"], RED, f"損切り {v['stop']:.3f}\n({v['stop_pips']}pips)\n{v['stop_name']}", ls="--", lw=2.4, x0=x0)
    if v["target"] is None:
        outside(p, hi + 1 if sg > 0 else lo - 1, "利確: 先に山谷がない", GOLD, lo, hi)
    elif lo <= v["target"] <= hi:
        p.hline(v["target"], GOLD, f"利確 {v['target']:.3f}\n({v['t_pips']}pips)", ls="-.", lw=2.4, x0=x0)
    else:
        outside(p, v["target"], f"利確 {v['target']:.3f}({v['t_pips']}pips)", GOLD, lo, hi)
    yen = float(np.floor(e) + 1 if sg > 0 else np.ceil(e) - 1)
    if lo <= yen <= hi and abs(yen - e) <= 3 * v["k10"]["atr"] / 100:
        p.hline(yen, ORG, f"キリ番 {yen:.2f}", ls=":", lw=1.6, x0=x0)
    lvl = v["k10"]["level"]
    if lvl and lo <= lvl[0] <= hi and abs(lvl[0] - e) <= 3 * v["k10"]["atr"] / 100:
        p.hline(lvl[0], ORG, f"壁 {lvl[0]:.2f}\n({lvl[1]})", ls=":", lw=1.6, x0=x0)
    p.done()


def right_panel(ax, c, m):
    r, s, v, k, size = m["r"], m["s"], m["v"], m["k"], m["size"]
    sg = r["sg"]; tf = DTF[size]; T = c.d.end["M5"][k]
    z = int(np.searchsorted(c.ends[tf], T, "right"))
    n = min(600, max(90, z - s["legS"] + 30))
    p = P(ax, c, tf, T, n=n, pad=max(5, n // 25), title=f"{TFJ[tf]}(波の足)  黒線=波 {s['S']:.2f}→{s['F']:.2f}({100 * sg * (s['F'] - s['S']):.0f}pips)")
    xs, xe = s["legS"] - p.a, s["legE"] - p.a
    if xs >= 0:
        ax.plot([xs, xe], [s["S"], s["F"]], color="black", lw=2.4, alpha=.6); ax.plot(xs, s["S"], "o", ms=11, color="black")
        ax.annotate("波の始まり", (xs, s["S"]), xytext=(8, -4), textcoords="offset points", fontsize=14)
    ax.plot(xe, s["F"], "o", ms=11, color="black"); ax.annotate("波の端", (xe, s["F"]), xytext=(-52, 4 if sg > 0 else -16), textcoords="offset points", fontsize=14)
    p.y(s["S"], s["F"])
    bl, bh = s["band"]
    ax.axhspan(bl, bh, color=GRN, alpha=.18); p.labels.append(((bl + bh) / 2, f"帯50〜61.8%\n{bl:.2f}〜{bh:.2f}", GRN)); p.y(bl, bh)
    fl = s["flip"]
    if fl:
        col = BLUE if fl["ok"] else GRAY
        x = int(np.searchsorted(c.ends[fl["tf"]], c.d.end["M5"][fl["brk"]], "left"))
        p.hline(fl["line"], col, f"線 {fl['line']:.3f}({TFJ[fl['tf']]}の{'山' if sg > 0 else '谷'})", ls="-" if fl["ok"] else ":")
        t = c.X[fl["tf"]].t.iat[fl["q"]]
        xq = p.pos_time(t)
        if 0 <= xq < p.n: ax.plot(xq, fl["line"], "o", ms=13, mfc="none", mec=col, mew=2.5)
        xb = p.pos_time(pd.Timestamp(c.d.end["M5"][fl["brk"]]) + JST - pd.Timedelta("5min"))
        if 0 <= xb < p.n:
            ax.annotate("抜いた所", (xb, fl["line"]), xytext=(0, -26 if sg > 0 else 18), textcoords="offset points", ha="center", fontsize=13, color=col,
                        arrowprops=dict(arrowstyle="->", color=col))
    p.labels.append((v["entry"], f"★入る {v['entry']:.3f}", "black")); ax.plot(p.n + 1, v["entry"], "*", ms=18, color="black"); p.y(v["entry"])
    if v["target"] is not None:
        p.hline(v["target"], GOLD, f"利確={v['tname']}\n{v['target']:.3f}", ls="-.", lw=2.2)
        if v["tj"] >= 0 and v["tj"] >= p.a: ax.plot(v["tj"] - p.a, v["target"], "D", ms=11, mfc="none", mec=GOLD, mew=2.5)
    p.done()


def text_lines(m):
    r, s, f, v, q, st = m["r"], m["s"], m["f"], m["v"], m["q"], m["st"]
    mk = lambda b: "○" if b else "×"
    pf = any(not st[x] for x in ("ZONE", "K34", "PQA", "PQB", "PQC", "PQD"))
    stop = v["stop_pips"]; far = "近い" if stop <= 10 else "やや遠い" if stop <= 18 else "遠い"
    failed = [g for g in v6.FLAGS if not f[g] and not (g == "K30" and pf)]
    six = v["k50"]; d = v["dirs"]
    word = lambda w: "レンジ" if w.startswith("レンジ") else w
    k30 = v["k30"]
    way = {1: "上", -1: "下", 0: "決めない"}
    none = lambda x: "なし" if x is None else f"{x}pips"
    head = "型なし(役割が変わった線の折り返し)" if r["type"] == "flip" else f"型: {v6.KINDJ[r['kind']]}(高さ{q['height']}pips / 1時間足ATR {q['atr_h1']})"
    out = [(f"【{'入る' if not failed else '見送り'}】{head}", GRN if not failed else RED),
           (f"損切りは{far}: {stop}pips  /  線・首から入る値段まで {v['dist']}pips", GRN if stop <= 10 else RED),
           (f"3つの根拠 {k30['n']}つ: A帯{mk(k30['A'])}  B型{mk(k30['B'])}  C役割が変わった線{mk(k30['C'])}   戻りの深さ {100 * s['depth']:.0f}%", "black"),
           (f"損切り {v['stop_pips']}pips({v['stop_name']})  利確 {none(v['t_pips'])} = {v['rr']}倍" + ("" if r["type"] == "flip" else f"  (型の値幅なら{v['rr_mm']}倍)"), "black"),
           (f"{'線' if r['type'] == 'flip' else '首'}の24時間の行き来 {v['cross']}回", "black"),
           ("向き(波・形): " + " / ".join(f"{n} 波{way[d[t]['leg']]}・形{word(d[t]['st'])}" for t, n in (("D", "日足"), ("H4", "4時間"), ("H1", "1時間"))), "black"),
           (f"K10: ATR×3={3 * v['k10']['atr']:.0f}pips  キリ番まで{none(v['k10']['rn_pips'])}  壁まで{none(v['k10']['lvl_pips'])}   24時間の急な動き: {v['k06']['state']}", "black"),
           (f"6問 ①{six['q1']} ②{six['q2']} ③{six['q3']} ④{six['q4']}(記録) ⑤{six['q5']} ⑥{six['q6']}   5軸 {v['k49']['n']}/5   逆サイン{v['k48']['against']}個", "black"),
           (("" if r["type"] == "flip" else f"型らしさ: 首またぎ{q['crosses']}回 前の逆の動き{q['prior']}pips   ") + f"指標の足の状態: {v['k45']['state']}", "black")]
    k = v["k01"]
    lab = dict(hold="据え置き", hike="利上げ", cut="利下げ", no_change="変更なし", easing_kept="緩和を維持", tightening_step="引き締め方向")
    if k["stance"]: out.append(("ファンダ(記録): " + " / ".join(f"{dict(boj='日銀', fed='FRB')[b]} {lab.get(x[1], x[1])}" for b, x in sorted(k["stance"].items())) + f"  金利差{k['gap']}(20日 {k['ch']})", "black"))
    if failed:
        out.append((f"止めた項目 {len(failed)}個:", RED))
        names = [v6.NAME[g] for g in failed]
        for i in range(0, len(names), 2):
            out.append(("  " + " / ".join(names[i:i + 2]), RED))
    return out


def sheet(c, q):
    r, s, ql, st, km, f, v = v6.redo(c, q)
    assert abs(v["entry"] - float(q["entry"])) < 1e-6
    m = dict(r=r, s=s, q=ql, st=st, f=f, v=v, k=int(q["k"]), size=q["size"])
    fig = plt.figure(figsize=(30, 18))
    fig.text(.008, .966, f"{q['name']}  {'大きい波' if q['size'] == 'BIG' else '小さい波'}・{'買い' if r['sg'] > 0 else '売り'}・"
                         f"{dict(retest='戻り', breakout='ブレイク', turn='折り返し(turn)')[v['strategy']]}{'(線)' if r['type'] == 'flip' else ''}  {q['time_jst']}(日本時間)  実験。観測専用 / READY通知不可 / 売買未使用", fontsize=27, fontweight="bold")
    left_panel(fig.add_axes([.035, .075, .45, .84]), c, m)
    right_panel(fig.add_axes([.605, .53, .30, .385]), c, m)
    lines = text_lines(m)
    y = .47; step = min(.0285, (y - .035) / max(1, len(lines)))
    for text, col in lines:
        fig.text(.578, y, text, fontsize=19 if step > .026 else 17, color=col); y -= step
    fig.text(.008, .012, FOOT, fontsize=16)
    fig.savefig(OUT / f"{q['name']}.png", dpi=60); plt.close(fig)


def shown():
    read = lambda n: pd.read_csv(HERE / f"tables/{n}.csv", comment="#", dtype={"cid": str})
    E = read("entries").head(60); N = read("near").head(12)
    return pd.concat([x for x in (E, N) if len(x)], ignore_index=True)


def contact(names):
    from PIL import Image
    for n in range(0, len(names), 6):
        page = Image.new("RGB", (2 * 900, 3 * 540), "white")
        for j, nm in enumerate(names[n:n + 6]):
            page.paste(Image.open(OUT / f"{nm}.png").convert("RGB").resize((900, 540), Image.LANCZOS), ((j % 2) * 900, (j // 2) * 540))
        page.save(OUT / f"contact_{n // 6 + 1:02d}.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "contact":
        contact(list(shown().name))
    else:
        m1, c = v6.load_all()
        for q in shown().iloc[int(sys.argv[2]):int(sys.argv[3])].to_dict("records"):
            sheet(c, q); print(q["name"], flush=True)
