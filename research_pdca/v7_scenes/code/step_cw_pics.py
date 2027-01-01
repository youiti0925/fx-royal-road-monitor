"""実験。観測専用 / READY通知不可 / 売買未使用。手順CW の絵: 事例集の 1 ページ。上に今の場面、下に似ている場面(表し方 4 つの上から 3 つ + ただ新しい 1 つ)。
入る時刻より後の足は描かない。勝ち負けの欄は「まだ数えていない」。相手の選び方は step_cs_near(追記8・11)。終わりの時刻は作り物(入って 6 時間後)。
絵には FINAL32.md の最後の 20 個を出さない。4 場面は CS と同じ(前と後を比べる)。
python3 -B step_cw_pics.py 1 2 ..(何番目を描くか)
AI の仮: 左端は「Aの24本前」と「入る40本前」の早い方(150 本まで)。横の目盛りは 1 枚の中で全カード同じ(いちばん長いカードに合わせる)。
縦は「入る直前の 5分足 ATR の H 本分」を 1 枚の中でそろえる(H = 14 カードに要る幅の 80% 目)。超えるカードだけ縮めて、そう書く。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


E = _load("v7cwpe", HERE / "code/step_cw_eval.py"); P = _load("v7cwpp", HERE / "code/step_cq_pics.py"); CB = _load("v7cwpcb", HERE / "code/step_co_build.py")
N, PATHS, Q, np, pd, NS = E.N, E.PATHS, E.Q, E.np, E.pd, E.Q.NS
K = CB.K
CH, F, UP, DOWN, GOLD, RED, BLACK, GREY = P.CH, P.F, P.UP, P.DOWN, P.GOLD, P.RED, P.BLACK, P.GREY
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_cw"
CW, CHH, HEAD, MAXBARS, SCALE = 800, 448, 44, 150, 5.0
TE, NOT_YET = (214, 232, 250), "まだ数えていない"


class Book:
    def __init__(self):
        _m1, _c, self.d = K.A.load()
        self.end = self.d.end["M5"]; self.o, self.h, self.l, self.c = self.d.arr["M5"]; self.atr = self.d.X["atr"]["M5"]
        self.rows = CB.CJ.lines_of()
        self.R = Q.read(PATHS.WAYS).set_index("id"); W = Q.read(PATHS.WORDS).set_index("id")
        self.R["words"] = W.words5.reindex(self.R.index).where(lambda v: v != "", self.R.words)
        self.near = N.Near(ways=Q.read(PATHS.WAYS), pre=Q.read(PATHS.WORDS), points=P.CO.CJF["Lines"]())
        self.pts = self.near.L.pts
        self.gap = []                                                    # 描いた線と点の表の線の値段の差

    def window(self, i):
        """-> (左端, 入る直前の次の番号, A の番号, 左を切ったか)"""
        e = int(np.searchsorted(self.end, NS(self.R.入る時刻_utc[i]), "right"))
        ia = int(np.searchsorted(self.end, NS(self.pts.A_t[i]), "left")) if self.pts.ok[i] == "○" else e - 16
        a = min(ia - N.PRE, e - 40)
        return max(a, e - MAXBARS, 0), e, ia, a < e - MAXBARS

    def need(self, i):
        a, e, _ia, _cut = self.window(i)
        return float((self.h[a:e].max() - self.l[a:e].min()) / self.atr[e - 1])

    def line(self, i):
        """-> 5分足の番号 -> 線の値段(引けない所は None)"""
        _x, r = self.rows[i]; T = NS(self.pts["T"][i]); sg = 1 if self.R.向き[i] == "買い" else -1
        _k, f, _s = K.row_line(self.d, T, r, sg); start = NS(r.a_t) if r.type in "123" else None
        return lambda j: f(j) if start is None or self.end[j] >= start else None


def card(g, B, i, box, title, nmax, H):
    x0, y0, x1, y1 = box; q = B.R.loc[i]; sg = 1 if q.向き == "買い" else -1; T = np.datetime64(q.入る時刻_utc, "m")
    g.rectangle(box, outline=BLACK)
    side = "買い" if sg > 0 else "売り(上下を裏返し)"
    for k, (t, font, col) in enumerate([(title[0], F[20], RED), (title[1], F[15], BLACK), (f"{i}  {side}  入る {CH.jst(T)}(日本)", F[15], BLACK)]):
        g.text((x0 + 8, y0 + 4 + 22 * k), t, font=font, fill=col)
    a, e, ia, cut = B.window(i); assert B.end[e - 1] <= NS(q.入る時刻_utc)
    px0, px1 = x0 + 78, x1 - 10; slot = (px1 - px0) / nmax; X = lambda j: px1 - (e - j - .5) * slot
    O, Hi, L, C = B.o, B.h, B.l, B.c
    top, bot = y0 + 74, y0 + 228; lo, hi = L[a:e].min(), Hi[a:e].max(); atr = B.atr[e - 1]; span = H * atr; shrunk = (hi - lo) > span
    if shrunk: span = (hi - lo) * 1.04
    lo = (lo + hi - span) / 2; hi = lo + span
    Y = lambda v: (bot - (v - lo) / (hi - lo) * (bot - top)) if sg > 0 else (top + (v - lo) / (hi - lo) * (bot - top))
    # 手前(A の 24 本前〜A)
    if B.pts.ok[i] == "○" and ia > a:
        g.rectangle([max(X(ia - N.PRE), X(a) - slot / 2), top, X(ia), bot], fill=TE)
        g.text(((max(X(ia - N.PRE), X(a)) + X(ia)) / 2, top + 7), "手前", font=F[13], fill=GREY, anchor="mm")
    bw = max(1, int(slot * .65))
    for j in range(a, e):
        col = UP if (C[j] >= O[j]) == (sg > 0) else DOWN; x = int(round(X(j))); g.line([(x, Y(Hi[j])), (x, Y(L[j]))], fill=col)
        ya, yb = sorted((Y(O[j]), Y(C[j]))); g.rectangle([x - bw // 2, ya, x - bw // 2 + bw - 1, max(yb, ya + 1)], fill=col)
    # 線
    f = B.line(i); seg, drawn = [], 0
    for j in range(a, e):
        v = f(j)
        if v is not None and lo <= v <= hi: seg.append((X(j), Y(v))); drawn += 1
        else:
            if len(seg) > 1: g.line(seg, fill=GOLD, width=3)
            seg = []
    if len(seg) > 1: g.line(seg, fill=GOLD, width=3)
    if B.pts.ok[i] == "○":
        B.gap.append(abs(B.line(i)(ia) - float(B.pts.A_line_px[i])) if f(ia) is not None else 0.0)
    if q.skel_ok == "○":
        p = B.pts.loc[i]; pts = []
        for k in "ABCD":
            j = int(np.searchsorted(B.end, NS(p[f"{k}_t"]), "left"))
            if j >= a: pts.append((X(j), Y(float(p[f"{k}_px"])), k))
        if len(pts) > 1: g.line([(u, v) for u, v, _k in pts], fill=BLACK, width=2)
        for u, v, k in pts:
            g.ellipse([u - 3, v - 3, u + 3, v + 3], fill=BLACK)
            g.text((u, min(max(v + (-11 if k in "BD" else 11), top + 7), bot - 7)), k, font=F[15], fill=RED, anchor="mm")
    if cut: g.text((X(a) - 12, (top + bot) / 2), "…", font=F[20], fill=RED, anchor="mm")
    g.text((x0 + 6, top + 4), "値動き", font=F[15], fill=BLACK); g.text((x0 + 6, top + 24), f"縦 ATR{(hi - lo) / atr:.0f}本", font=F[13], fill=RED if shrunk else GREY)
    g.text((x0 + 6, top + 42), f"={100 * (hi - lo):.0f}pips", font=F[13], fill=GREY)
    notes = (["縮めた"] if shrunk else []) + (["左を切った" + ("(Aは外)" if ia < a else "")] if cut else []) + ([] if drawn else ["線は枠の外"])
    for k, t in enumerate(notes): g.text((x0 + 6, top + 64 + 18 * k), t, font=F[13], fill=RED)
    # 勢い
    mid = y0 + 270; half = 34; v = q[Q.M5C].values.astype(float)
    for n, w in enumerate(v):
        x = int(round(X(e - Q.N5 + n))); h = min(abs(w), SCALE) / SCALE * half
        g.rectangle([x - bw // 2, mid - h if w >= 0 else mid, x - bw // 2 + bw - 1, mid if w >= 0 else mid + h], fill=UP if w >= 0 else DOWN)
    g.line([(X(e - Q.N5) - slot / 2, mid), (px1, mid)], fill=BLACK)
    g.text((x0 + 6, mid - 20), "勢い", font=F[15], fill=BLACK); g.text((x0 + 6, mid), "直前24本", font=F[13], fill=GREY)
    ty = y0 + 312
    g.text((x0 + 6, ty + 4), "向き", font=F[15], fill=BLACK); g.text((x0 + 6, ty + 26), "20本平均線", font=F[13], fill=GREY)
    for k, (name, pos, slope) in enumerate(zip(("週", "日", "4時間", "1時間", "15分", "5分"), q.pos_str, q.slope_str)):
        cx = px0 + k * 118
        for row, (label, mark) in enumerate((("位置", pos), ("傾き", slope))):
            yy = ty + row * 23
            g.rectangle([cx, yy, cx + 114, yy + 21], fill={"○": (150, 212, 165), "×": (238, 160, 160)}.get(mark, (220, 220, 220)))
            g.text((cx + 57, yy + 11), f"{name} {label}{mark}", font=F[15], fill=BLACK, anchor="mm")
    g.text((x0 + 8, y0 + 364), "言葉: " + (q.words or "(なし)"), font=F[15], fill=BLACK)
    g.rectangle([x0 + 6, y0 + 388, x1 - 6, y1 - 4], outline=GREY)
    g.text((x0 + 12, y0 + 392), f"勝ち・負け: {NOT_YET}    損切り幅の何倍: {NOT_YET}", font=F[15], fill=GREY)
    g.text((x0 + 12, y0 + 414), f"出た形: {NOT_YET}", font=F[15], fill=GREY)


def main(nos):
    final = P.CO.FINAL; assert len(final) == 20
    B = Book(); near = B.near; ends = N.fake_ends(); ends = ends[~ends.index.isin(final)]
    picks = [v for v in (HERE / "tables/step_cs_sample.csv").read_text().split() if v.startswith(("X", "R", "BL"))][-4:]
    if nos[0] == 1:
        long = [i for i in near.ids if B.pts.ok[i] == "○" and B.window(i)[3]]
        print(f"全場面({len(near.ids)})で {MAXBARS} 本を超えて左を切る", len(long), "うち A が外", sum(B.window(i)[2] < B.window(i)[0] for i in long))
    for no in nos:
        i = picks[no - 1]; assert i not in final
        got = {m: near.near(i, m, ends)[:3] for m in N.METHODS}; new = near.near(i, "新しい", ends)[0][0]
        shown = [i, new] + [j for v in got.values() for j, _ in v]; assert not set(shown) & final
        sc = {m: dict(zip(near.ids, near.scores(i, m))) for m in N.METHODS}
        nums = lambda j: f"骨組み {sc['骨組み'][j]:.0f}%  勢い {sc['勢い'][j]:.0f}%  向き {sc['向き'][j]:.0f}/12  言葉 {sc['言葉'][j]:.0f}/5"
        nmax = max(B.window(j)[1] - B.window(j)[0] for j in shown); H = int(np.ceil(np.quantile([B.need(j) for j in shown], .8)))
        top2 = HEAD + CHH + 30
        im = Image.new("RGB", (CW * 4, top2 + CHH * 3), (255, 255, 255)); g = ImageDraw.Draw(im); B.gap = []
        g.text((8, 6), f"実験・観測専用・入ってよいではない  事例 {i}  上=今の場面、下=似ている場面。入る時刻までの足だけ。売りは上下を裏返し、上が入る向き。金色=線、水色=手前(Aの前24本)。横と縦の目盛りはこの絵の中で同じ(赤字のカードは別)", font=F[20], fill=BLACK)
        g.text((10, HEAD + 10), "似ている 20 個の結果の平均(損切り幅の何倍)", font=F[20], fill=BLACK)
        for k, m in enumerate(N.METHODS + ("ただ新しい",)):
            g.text((10, HEAD + 48 + 30 * k), f"{m}: {NOT_YET}", font=F[20], fill=GREY)
        g.text((10, HEAD + 220), "今の場面の結果", font=F[20], fill=BLACK); g.text((10, HEAD + 252), f"{NOT_YET}", font=F[20], fill=GREY)
        card(g, B, i, (1200, HEAD, 2000 - 1, HEAD + CHH - 4), ("今の場面", "言葉: 手前 → A→B → B→C → C→D の順"), nmax, H)
        card(g, B, new, (2400, HEAD, 3200 - 1, HEAD + CHH - 4), ("くらべる用:ただ新しい 1 番(似ているかは見ていない)", nums(new)), nmax, H)
        for col, m in enumerate(N.METHODS):
            g.text((col * CW + 400, HEAD + CHH + 2), f"{m}で似ている順", font=F[20], fill=RED, anchor="ma")
            for n, (j, _v) in enumerate(got[m]):
                y = top2 + CHH * n
                card(g, B, j, (col * CW, y, col * CW + CW - 1, y + CHH - 4), (f"{m} {n + 1}番", nums(j)), nmax, H)
        OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"CW_{i}.png"
        im.quantize(32, dither=Image.Dither.NONE).save(p, "PNG", compress_level=9)
        cuts = [j for j in shown if B.window(j)[3]]; small = sum(B.need(j) > H for j in shown)
        print(p.name, p.stat().st_size, f"横{nmax}本 縦ATR{H}本 縮めた{small} 左を切った{len(cuts)} 線と点の表の差の最大 {max(B.gap):.4f}円")


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]])
