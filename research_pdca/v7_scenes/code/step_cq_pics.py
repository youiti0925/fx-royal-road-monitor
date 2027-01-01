"""実験。観測専用 / READY通知不可 / 売買未使用。手順CQ の絵: 今の場面 1 つ、左=骨組みで似ている 3 つ、右=勢い(5分)で似ている 3 つ。
入る時刻より後の足は描かない。相手は今の場面の入る時刻より 24 時間以上前・同じ日は 1 つ・FINAL32.md の最後の 20 個と「比べられない」を出さない。勝ち負けは出さない。
python3 -B step_cq_pics.py 1 2 ..(くじの何番目を描くか)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parents[1]
def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
CO = _load("v7cqpco", HERE / "code/step_co_find.py"); Q = _load("v7cqpq", HERE / "code/step_cq_build.py")
np, pd, TAB, NS = Q.np, Q.pd, Q.TAB, Q.NS
CH = CO.CJF["CH"]; F, UP, DOWN, LIGHT, GOLD, RED, BLACK, GREY = CH.F, CH.UP, CH.DOWN, CH.LIGHT, CH.GOLD, CH.RED, CH.BLACK, CH.GREY
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_cq"
SEED, CW, CHH, HEAD = 20270111, 800, 400, 78
BARS, SCALE = 40, 5.0


def card(g, K, S, i, box, title):
    x0, y0, x1, y1 = box; q = S.R.loc[i]; sg = 1 if q.向き == "買い" else -1; T = np.datetime64(q.入る時刻_utc, "m")
    g.rectangle(box, outline=BLACK)
    side = "買い" if sg > 0 else "売り(上下を裏返し)"
    for k, (t, font, col) in enumerate([(title[0], F[20], RED), (title[1], F[15], BLACK), (f"{i}  {side}  入る {CH.jst(T)}(日本)" + ("  三角" if q.形 == "三角" else ""), F[15], BLACK)]):
        g.text((x0 + 8, y0 + 4 + 22 * k), t, font=font, fill=col)
    e = int(np.searchsorted(K["end"], T, "right")); a = e - BARS; assert K["end"][e - 1] <= T
    px0, px1 = x0 + 78, x1 - 10; slot = (px1 - px0) / BARS; X = lambda j: px0 + (j - a + .5) * slot
    O, H, L, C = (K[v][a:e] for v in "ohlc")
    # 値動き
    top, bot = y0 + 74, y0 + 228; lo, hi = L.min(), H.max(); pad = .06 * (hi - lo); lo, hi = lo - pad, hi + pad
    Y = lambda v: (bot - (v - lo) / (hi - lo) * (bot - top)) if sg > 0 else (top + (v - lo) / (hi - lo) * (bot - top))
    bw = max(2, int(slot * .6))
    for n in range(BARS):
        col = UP if (C[n] >= O[n]) == (sg > 0) else DOWN; x = int(round(X(a + n))); g.line([(x, Y(H[n])), (x, Y(L[n]))], fill=col)
        ya, yb = sorted((Y(O[n]), Y(C[n]))); g.rectangle([x - bw // 2, ya, x - bw // 2 + bw - 1, max(yb, ya + 1)], fill=col)
    if q.skel_ok == "○":
        p = S.pts.loc[i]; pts = []
        for k in "ABCD":
            j = int(np.searchsorted(K["end"], np.datetime64(p[f"{k}_t"], "m")))
            if j >= a: pts.append((X(j), Y(float(p[f"{k}_px"])), k))
        if len(pts) > 1: g.line([(u, v) for u, v, _k in pts], fill=BLACK, width=2)
        for u, v, k in pts:
            g.ellipse([u - 3, v - 3, u + 3, v + 3], fill=BLACK)
            g.text((u, min(max(v + (-11 if k in "BD" else 11), top + 7), bot - 7)), k, font=F[15], fill=RED, anchor="mm")
    g.text((x0 + 6, top + 4), "値動き", font=F[15], fill=BLACK); g.text((x0 + 6, top + 24), f"縦{100 * (hi - lo):.0f}pips", font=F[13], fill=GREY)
    # 勢い
    mid = y0 + 270; half = 34
    v = q[Q.M5C].values.astype(float)
    for n, w in enumerate(v):
        x = int(round(X(e - Q.N5 + n))); h = min(abs(w), SCALE) / SCALE * half
        g.rectangle([x - bw // 2, mid - h if w >= 0 else mid, x - bw // 2 + bw - 1, mid if w >= 0 else mid + h], fill=UP if w >= 0 else DOWN)
    g.line([(X(e - Q.N5) - slot / 2, mid), (px1, mid)], fill=BLACK)
    g.text((x0 + 6, mid - 20), "勢い", font=F[15], fill=BLACK); g.text((x0 + 6, mid), "直前24本", font=F[13], fill=GREY)
    # 足ごとの向き
    ty = y0 + 312
    g.text((x0 + 6, ty + 4), "向き", font=F[15], fill=BLACK); g.text((x0 + 6, ty + 26), "20本平均線", font=F[13], fill=GREY)
    for k, (name, pos, slope) in enumerate(zip(("週", "日", "4時間", "1時間", "15分", "5分"), q.pos_str, q.slope_str)):
        cx = px0 + k * 118
        for row, (label, mark) in enumerate((("位置", pos), ("傾き", slope))):
            yy = ty + row * 23
            g.rectangle([cx, yy, cx + 114, yy + 21], fill={"○": (150, 212, 165), "×": (238, 160, 160)}.get(mark, (220, 220, 220)))
            g.text((cx + 57, yy + 11), f"{name} {label}{mark}", font=F[15], fill=BLACK, anchor="mm")
    g.text((x0 + 8, y0 + 366), "言葉: " + (q.words or "(なし)") + (f"  [{q.word_flag}]" if q.word_flag else "") + (f"  [勢いの足に{q.m5_flag}]" if q.m5_flag else ""), font=F[15], fill=BLACK)


def main(nos):
    bk = CO.NoFinal(TAB / "step_co_results.csv"); S = Q.Sim(); S.pts = bk.lines.pts; K = CH.bars(); R = S.R
    final = CO.FINAL; ok_skel = (R.skel_ok == "○").values & ~np.isin(S.ids, list(final))
    z = sorted(S.ids[ok_skel & (S.t >= np.datetime64("2023-02-01"))]); picks = list(np.array(z)[np.random.RandomState(SEED).choice(len(z), 8, replace=False)])
    path = TAB / "step_cq_sample.csv"
    path.write_text(f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順CQ の絵のくじ。種 {SEED}。線の行・比べられる・2023-02-01 以後・FINAL32.md の最後の 20 個を外す({len(z)} 行)から 8。\nid\n" + "\n".join(picks) + "\n")
    comparable = R.skel_ok != "比べられない(AとBが同じ足)"
    for no in nos:
        i = picks[no - 1]; j = int(np.flatnonzero(S.ids == i)[0]); T = S.t[j]
        sk_all = dict(zip(bk.lines.ids, bk.lines.score(i)[0])); sk = np.array([sk_all.get(v, np.nan) if s == "○" else np.nan for v, s in zip(S.ids, R.skel_ok.values)])
        mo = {n: S.score(i, n) for n in ("m5", "m5w", "m1")}
        pool = (S.t < T - np.timedelta64(24, "h")) & ~np.isin(S.ids, list(final)) & comparable.values
        def top(v):
            got, days = [], set()
            for q in np.lexsort((S.ids.astype(str), -np.nan_to_num(v, nan=-1e9))):
                if not pool[q] or np.isnan(v[q]): continue
                day = S.t[q].astype("datetime64[D]")
                if day in days: continue
                days.add(day); got.append(q)
                if len(got) == 3: break
            return got
        same = lambda q: sum(a == b for a, b in zip(R.pos_str.iat[q] + R.slope_str.iat[q], R.pos_str.iat[j] + R.slope_str.iat[j]))
        def nums(q):
            s = "—(三角)" if np.isnan(sk[q]) else f"{sk[q]:.0f}%"
            return f"骨組み {s}  勢い {mo['m5'][q]:.0f}%(新しい足重視 {mo['m5w'][q]:.0f}%)  1分の勢い {mo['m1'][q]:.0f}%  向き {same(q)}/12  言葉{'同じ' if R.words.iat[q] == R.words.iat[j] else '違う'}"
        left, right = top(sk), top(mo["m5"])
        im = Image.new("RGB", (CW * 2, HEAD + CHH * 4), (255, 255, 255)); g = ImageDraw.Draw(im)
        g.text((8, 6), f"実験・観測専用・入ってよいではない  {i} に似た場面(表し方 2 つ)  入る時刻までの足だけ。売りは上下を裏返し、上が入る向き。%の決め方は AI の仮", font=F[20], fill=BLACK)
        g.text((400, 44), "左: 骨組み(A→B→C→D)で似ている 3 つ", font=F[20], fill=RED, anchor="ma"); g.text((1200, 44), "右: 勢い(5分足24本)で似ている 3 つ", font=F[20], fill=RED, anchor="ma")
        card(g, K, S, i, (400, HEAD, 1200 - 1, HEAD + CHH - 4), ("今の場面", "%は 100=同じ並び、0=でたらめに選んだ2つの平均、マイナス=それより違う"))
        for col, (lst, name) in enumerate(((left, "骨組み"), (right, "勢い"))):
            for n, q in enumerate(lst):
                y = HEAD + CHH * (n + 1)
                card(g, K, S, S.ids[q], (col * CW, y, col * CW + CW - 1, y + CHH - 4), (f"{name} {n + 1}番", nums(q)))
        OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"CQ_{i}.png"
        im.quantize(64, dither=Image.Dither.NONE).save(p, "PNG", compress_level=9); assert p.stat().st_size <= 300_000, p.stat().st_size
        print(p.name, p.stat().st_size, "左", " ".join(f"{S.ids[q]}:{sk[q]:.0f}/{mo['m5'][q]:.0f}" for q in left), "右", " ".join(f"{S.ids[q]}:{mo['m5'][q]:.0f}/{sk[q]:.0f}" for q in right))


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]])
