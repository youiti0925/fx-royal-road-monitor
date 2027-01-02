"""実験。観測専用 / READY通知不可 / 売買未使用。手順BW の絵6枚(BK5 で変わった行3・勢いの列の違い3)。5分足と1分足。入る時刻(場面の時刻)より後は描かない。
python3 -B step_bw_pics.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("v7bwc", HERE / "code/step_bw_compare.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
W, np, pd, NS, MIN, m1, m5 = C.W, C.np, C.pd, C.NS, C.MIN, C.m1, C.m5
OUT = ROOT / "docs/research/v7_scenes/step_bw"
F = {n: ImageFont.truetype("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", n) for n in (12, 14, 17)}
UP, DOWN, GOLD, BLACK, GREY, RED, BLUE = (10, 138, 60), (204, 34, 34), (184, 134, 11), (0, 0, 0), (120, 120, 120), (220, 0, 0), (30, 80, 220)


def panel(g, b, i0, i1, box, title, marks=(), lines=()):
    """marks: (番号, 値段, 字, 色, 上に書くか)。lines: (色, 値段 or 関数(i))"""
    x0, y0, x1, y1 = box; n = i1 - i0; slot = (x1 - x0 - 70) / (n + 1)
    X = lambda i: x0 + (i - i0 + .8) * slot
    vals = [float(b["h"][i0:i1].max()), float(b["l"][i0:i1].min())] + [m[1] for m in marks]
    for _c, fn in lines: vals.append(fn(i1 - 1) if callable(fn) else fn)
    lo, hi = min(vals), max(vals); pad = .1 * (hi - lo); lo, hi = lo - pad, hi + pad
    Y = lambda v: y1 - (v - lo) / (hi - lo) * (y1 - y0 - 22)
    g.text((x0 + 6, y0 + 2), title, font=F[14], fill=BLACK)
    w = max(1, int(slot * .6))
    for i in range(i0, i1):
        o, h, l, c = (float(b[k][i]) for k in "ohlc"); col = UP if c >= o else DOWN; x = int(round(X(i)))
        g.line([(x, Y(h)), (x, Y(l))], fill=col)
        g.rectangle([x - w // 2, Y(max(o, c)), x - w // 2 + w - 1, max(Y(min(o, c)), Y(max(o, c)) + 1)], fill=col)
    for col, fn in lines:
        pts = [(X(i), Y(fn(i) if callable(fn) else fn)) for i in range(i0, i1)]
        g.line([p for p in pts if y0 + 18 <= p[1] <= y1], fill=col, width=2)
        g.text((x1 - 66, pts[-1][1]), f"{(fn(i1 - 1) if callable(fn) else fn):.3f}", font=F[12], fill=col, anchor="lm")
    for i, px, text, col, up in marks:
        if not i0 <= i < i1: continue
        x, y = X(i), Y(px); g.ellipse([x - 4, y - 4, x + 4, y + 4], outline=col, width=2)
        ty = min(max(y - 18 if up else y + 18, y0 + 30), y1 - 8); g.line([(x, y), (x, ty)], fill=col)
        g.text((x, ty), text, font=F[14], fill=col, anchor="md" if up else "ma")
    for i in range(i0 + n // 12, i1, max(1, n // 6)):
        g.text((X(i), y1 - 1), str(pd.Timestamp(b["s"][i]) + pd.Timedelta(hours=9))[5:16], font=F[12], fill=GREY, anchor="md")
    g.rectangle([x0, y0, x1, y1], outline=GREY)


def card(name, heads, p5, p1):
    im = Image.new("RGB", (1200, 820), (255, 255, 255)); g = ImageDraw.Draw(im)
    for k, t in enumerate(heads): g.text((8, 4 + 21 * k), t, font=F[17] if k == 0 else F[14], fill=BLACK)
    panel(g, m5, box=(4, 92, 1196, 456), **p5); panel(g, m1, box=(4, 462, 1196, 816), **p1)
    p = OUT / name; im.quantize(64, dither=Image.Dither.NONE).save(p, "PNG", compress_level=9)
    assert p.stat().st_size <= 300_000; print(name, p.stat().st_size)


def main():
    OUT.mkdir(parents=True, exist_ok=True); rs = np.random.RandomState(20270104)
    rd = W.read
    old = rd("step_bk4_points.csv.gz").set_index("id"); new = rd("step_bk5_points.csv.gz").set_index("id")
    ch = [i for i in old.index if any(old.loc[i, k] != new.loc[i, k] for k in ("B_t", "C_t", "B_px", "C_px"))]
    ids = ["R0091"] + list(rs.choice([i for i in ch if i != "R0091"], 2, replace=False))
    e5 = m5["e"]
    for no, i in enumerate(ids, 1):
        o, q = old.loc[i], new.loc[i]
        at5 = lambda t: int(np.searchsorted(e5, NS(t)))
        e = at5(q.D_t); a = max(0, at5(q.A_t) - 6); L = float(q.D_line_px); sg = 1 if q.side == "買い" else -1
        lf = (lambda j, q=q: float(q.D_line_px)) if q.kind != "斜め" else (lambda j, q=q, u=float(q.slope_per_h) * float(q.unit_pips) / 100: float(q.D_line_px) - (1 if q.side == "買い" else -1) * u / 12 * (at5(q.D_t) - j))
        mk = [(at5(q[f"{k}_t"]), float(q[f"{k}_px"]), k, BLUE, (k == "B") == (sg > 0)) for k in "ABCD"]
        mk += [(at5(o[f"{k}_t"]), float(o[f"{k}_px"]), f"前の{k}", GREY, (k == "B") != (sg > 0)) for k in "BC" if (o[f"{k}_t"], o[f"{k}_px"]) != (q[f"{k}_t"], q[f"{k}_px"])]
        T = NS(q["T"]); n1 = int(np.searchsorted(m1["s"], T)); b1 = int(np.searchsorted(m1["s"], NS(q.B_t) - 30 * MIN))
        b1 = max(b1, n1 - 240)
        m1mk = []
        for k, col in (("B", BLUE), ("C", BLUE)):
            i0, i1 = np.searchsorted(m1["s"], [NS(q[f"{k}_t"]) - 5 * MIN, NS(q[f"{k}_t"])])
            if i1 > i0:
                v = m1["h" if (k == "B") == (sg > 0) else "l"][i0:i1]; j = int(i0 + (np.argmax(v) if (k == "B") == (sg > 0) else np.argmin(v)))
                m1mk.append((j, float(q[f"{k}_px"]), k, col, (k == "B") == (sg > 0)))
        card(f"BW_bk5_{no}.png", [f"BK5 {no}  {i}  {q.side}  {q.line_name}  青=直した後 / 灰=直す前(BK4)  場面の時刻より後は描かない(時刻は日本時間)",
                                  f"直した後 B {float(q.B_pos):+.2f} C {float(q.C_pos):+.2f}   直す前 B {float(o.B_pos):+.2f} C {float(o.C_pos):+.2f}  (線から物差し何本分)",
                                  "B は抜けた足から C の足より前までの一番遠い所。C は戻りの足から今までで一番線に近い所。"],
             dict(i0=a, i1=e + 1, title="5分足", marks=mk, lines=[(GOLD, lf)]),
             dict(i0=b1, i1=n1, title="1分足(B の30分前から。最長4時間)", marks=m1mk, lines=[(GOLD, L)]))
    # 勢いの列の違い
    R = rd("step_bw_rebuild.csv.gz").set_index("id"); fx = rd("step_bw_fix.csv.gz").set_index("id"); E = rd("step_bj_e2.csv.gz").set_index("id")
    main_ = rd("step_bp_main.csv").set_index("id"); ev = rd("step_bn_events.csv.gz").set_index("id")
    z = R[R.src == "主"]; zf = fx.loc[z.index]
    sets = [("j5_イ", z.index[(zf.j5_fix_mark == "○") & (E.loc[z.index].e2_j5 == "×")]),
            ("j5b_イ", z.index[(zf.j5b_fix_mark == "○") & (E.loc[z.index].e2_j5b == "×")]),
            ("j2_ウ", z.index[(E.loc[z.index].e2_j2 == "○") & (z.j2_alt_cross == "")])]
    for no, (tag, pool) in enumerate(sets, 1):
        i = rs.choice(pool); x = E.loc[i]; sg = 1 if main_.side[i] == "買い" else -1; T = NS(x.e2_t); L = float(x.e2_line_px)
        n5 = int(np.searchsorted(e5, T, "right")); n1 = int(np.searchsorted(m1["s"], T))
        brk = NS(ev.brk_t[i]); ib = int(np.searchsorted(m5["s"], brk, "right")) - 1
        P = C.piv(W.flip(m5, sg, 0, n5)[2], True); lo = int(P[P < ib - 1][-1])
        heads2 = f"{main_.side[i]}  入る時刻 {str(pd.Timestamp(T) + pd.Timedelta(hours=9))[:16]}(日本時間)  入る時刻より後は描かない"
        if tag.startswith("j5"):
            col = tag.split("_")[0]
            t1 = max(ib, lo + 1) if col == "j5b" else int(np.searchsorted(m5["s"], NS(x.e2_bottom_t), "right"))
            _o, h, l, _c = W.flip(m5, sg, 0, n5); top = lo + int(np.argmax(h[lo:t1]))
            back = top + int(np.argmin(l[top:n5]))
            i0, i1 = np.searchsorted(m1["s"], [m5["s"][top], m5["s"][top] + 5 * MIN]); _o, mh, ml, mc = W.flip(m1, sg, int(i0), int(i1)); k = int(np.argmax(mh))
            aft = [(mc[k], int(i0 + k))] + [(ml[j], int(i0 + j)) for j in range(k + 1, len(ml))]
            v_in = min(aft); rest = [(l[j], j) for j in range(top + 1, n5)]
            fv, fj = min([(v_in[0], top)] + rest)
            mk = [(lo, float(sg * l[lo]), ("上げ" if sg > 0 else "下げ") + "の始まり", BLUE, sg < 0), (top, float(sg * h[top]), ("上げ" if sg > 0 else "下げ") + "の終わり", BLUE, sg > 0),
                  (back, float(sg * l[back]), "今の列の戻し", RED, sg < 0), (fj, float(sg * fv), "直した戻し", BLACK, sg > 0 and False or sg < 0)]
            if fj == back: mk[-1] = (fj, float(sg * fv), "直した戻し", BLACK, sg > 0)
            m1mk = [(int(i0 + k), float(sg * mh[k]), "この1分が高値" if sg > 0 else "この1分が安値", BLUE, sg > 0), (int(i0 + int(np.argmin(ml))), float(sg * ml.min()), "足の反対の端", RED, sg < 0)]
            heads = [f"勢い {no}  {i}  {col}(戻しが半分より浅いか)  分け(イ)=今の列の間違い", heads2,
                     f"今の列 {E.loc[i]['e2_' + col]}(比 {E.loc[i]['e2_' + col + '_ratio']})  直した列 ○。今の列は、上げの終わりの足の中で高値(売りは安値)より前に付いた値段も戻しに数えている。"]
            a = max(0, lo - 10); b1 = max(int(i0) - 20, n1 - 240)
        else:
            hit = None; s = m1["s"]; _o, h, _l, c = W.flip(m1, sg, 0, n1); P1 = C.piv(h)
            for j in range(int(np.searchsorted(s, T - 10 * MIN)), n1):
                p = np.searchsorted(P1, j - 2) - 1
                if c[j] > h[P1[p]] + 1e-9 and c[j - 1] <= h[P1[p]] + 1e-9: hit = (j, int(P1[p]))
            j, p = hit; tie = [p + d for d in (1, 2) if abs(h[p + d] - h[p]) < 1e-9]
            m1mk = [(p, float(sg * h[p]), "今の列の" + ("山" if sg > 0 else "谷"), BLUE, sg > 0), (j, float(sg * c[j]), "終値でまたいだ", BLACK, sg > 0)] + [(t, float(sg * h[t]), "同じ高さ", RED, sg < 0) for t in tie]
            mk = []
            heads = [f"勢い {no}  {i}  j2(直近の山(売りは谷)を終値で越えた)  分け(ウ)=同じ高さの扱いが文に無い", heads2,
                     f"今の列 ○({x.e2_j2_min_ago}分前)。右に同じ高さの足があっても山に数えている。「左右2本より高い」と厳しく読むと ×。"]
            a = n5 - 40; b1 = min(p - 15, n1 - 60)
        card(f"BW_ikioi_{no}.png", heads, dict(i0=a, i1=n5, title="5分足", marks=mk, lines=[(GOLD, L)]),
             dict(i0=b1, i1=n1, title="1分足", marks=m1mk, lines=[(GOLD, L)]))
    print(ids, [len(p) for _t, p in sets])


if __name__ == "__main__":
    main()
