"""実験。観測専用 / READY通知不可 / 売買未使用。手順CJ: step_ch_find.py の後の版。似た場面を度合いの順に探して 1 枚の絵にする。勝ち負けは計算しない。
線: step_cj_points の 3 本の波(式と重みは BK4 のまま)。三角: step_cj_tri の (a)傾き (b)縮み (c)先までの残り (d)中の山谷 (e)抜けた足 を等分(AI の仮)。混ぜない。
0% の基準は 2023-01-31 までの行だけから取る。似た場面の結果は、その売買が今の場面の時刻までに終わっている物だけ出す
(tables/step_cj_results.csv の列 id, pips, win_loss, exit_t。exit_t は UTC)。
  python3 -B step_cj_find.py <id> [--out 場所] [--results 表]
  python3 -B step_cj_find.py --sample      # 見本のくじ(先に tables/step_cj_sample.csv に書く)
  python3 -B step_cj_find.py --count       # 三角で 70%・60% 以上の相手が何日分あるか"""
import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path
T0 = time.time()
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"; OUT = ROOT / "docs/research/v7_scenes/step_cj"
_sp = importlib.util.spec_from_file_location("v7cjch", HERE / "code/step_ch_find.py")
CH = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(CH)
np, pd, Image, ImageDraw, F, read, jst = CH.np, CH.pd, CH.Image, CH.ImageDraw, CH.F, CH.read, CH.jst
BLACK, GREY, LIGHT, GOLD, RED, UP, DOWN = CH.BLACK, CH.GREY, CH.LIGHT, CH.GOLD, CH.RED, CH.UP, CH.DOWN
PURPLE = (110, 60, 160)
SEED = 20270107                      # 見本のくじ。引く前に決めた
NEAR = 6
CUT = np.datetime64("2023-02-01")    # 0% の基準はこれより前の行だけ
PARTS = ("傾き", "縮み", "残り", "山谷", "抜け足")


class Lines:
    """step_bk4_similarity_by_designer.py の P・F(点の数と変換)を使い、基準の組だけ 2023-01-31 までにする。"""
    def __init__(self):
        src = (HERE / "code/step_bk4_similarity_by_designer.py").read_text()
        old = "'research_pdca/v7_scenes/tables/step_bk4_points.csv.gz'"; assert old in src
        ns = dict(__name__="v7cjsim"); exec(compile(src.replace(old, repr(str(TAB / "step_cj_points.csv.gz"))), "bk4sim", "exec"), ns)
        d = ns["d"]; self.pts = d.set_index("id", drop=False)
        d = d[d.src == "行"].reset_index(drop=True); self.ids = d.id.values; self.t = pd.to_datetime(d["T"]).values
        P, Fn = ns["P"], ns["F"]
        self.X = {n: np.stack([Fn[n](d[c].values.astype(float)) for c in C[:3]], 1) for n, C in P.items()}
        base = np.flatnonzero(self.t < CUT); g = np.random.default_rng(1); a, b = base[g.integers(0, len(base), (2, 20000))]
        self.W = np.array([.3, .35, .35]); self.PW = dict(位置=.3, 大きさ=.25, 角度=.3, 長さ=.15)
        self.base = {n: np.sqrt(((x[a] - x[b]) ** 2 * self.W).sum(1)).mean() for n, x in self.X.items()}
        self.wbase = {n: np.abs(x[a] - x[b]).mean(0) for n, x in self.X.items()}; self.n_base = len(base)

    def score(self, i):
        """-> (合わせた %, 波ごとの % [行 × 3])"""
        j = int(np.flatnonzero(self.ids == i)[0])
        v = sum(self.PW[n] * 100 * (1 - np.sqrt(((x - x[j]) ** 2 * self.W).sum(1)) / self.base[n]) for n, x in self.X.items())
        w = sum(self.PW[n] * 100 * (1 - np.abs(x - x[j]) / self.wbase[n]) for n, x in self.X.items())
        return v, w


class Tris:
    def __init__(self):
        d = read("step_cj_tri.csv.gz"); self.tab = d.set_index("id", drop=False); self.ids = d.id.values; self.t = pd.to_datetime(d["T"]).values
        num = lambda *c: d[list(c)].values.astype(float)
        piv = [json.loads(s) for s in d.pivots]; assert all(len(p) == 5 for p in piv)            # 全部 5 本ある(足りなくなったら数え方を決め直す)
        self.X = {"傾き": num("a_u", "a_o"), "縮み": num("b"), "残り": num("c"), "山谷": np.array([[[v["p"], v["q"]] for v in p] for p in piv]), "抜け足": num("e_body", "e_rng")}
        base = np.flatnonzero(self.t < CUT); g = np.random.default_rng(1); a, b = base[g.integers(0, len(base), (2, 20000))]
        self.base = {n: self.dist(n, x[a], x[b]).mean() for n, x in self.X.items()}; self.n_base = len(base)

    @staticmethod
    def dist(n, A, B):
        if n == "山谷": return np.sqrt(((A - B) ** 2).mean(-1)).mean(-1)                           # 新しい方から 5 本を順に
        return np.sqrt(((A - B) ** 2).sum(-1))

    def score(self, i):
        j = int(np.flatnonzero(self.ids == i)[0])
        w = np.stack([100 * (1 - self.dist(n, self.X[n], self.X[n][j]) / self.base[n]) for n in PARTS], 1)
        return w.mean(1), w


class Book:
    def __init__(self, results):
        self.tr = read("step_cd_trades.csv.gz").set_index("id", drop=False)
        items = pd.read_csv(HERE / "items45.csv", comment="#", dtype=str).id.tolist(); assert len(items) == 45
        self.maru = (self.tr[items] == "○").sum(axis=1)
        self.lines, self.tris = Lines(), Tris()
        self.res = read_results(results)
        self.last20 = set(CH.re.findall(r"\b(?:X|R|BL)\d{4}\b", next(x for x in (HERE / "FINAL32.md").read_text().splitlines() if x.startswith("- 最後の 20"))))
        assert len(self.last20) == 20

    def is_tri(self, i):
        return self.tr["形"][i] == "c"

    def near(self, i, n=NEAR):
        """-> [(id, 合わせた %, [組ごとの %])]。相手は数える表の行・24 時間以上前・同じ日は 1 つ。"""
        S = self.tris if self.is_tri(i) else self.lines
        v, w = S.score(i); k = int(np.flatnonzero(S.ids == i)[0])
        ok = np.isin(S.ids, self.tr.index.values) & (S.t < S.t[k] - np.timedelta64(24, "h"))
        got, days = [], set()
        for q in np.lexsort((S.ids.astype(str), -v)):
            if not ok[q]: continue
            day = S.t[q].astype("datetime64[D]")
            if day in days: continue
            days.add(day); got.append((S.ids[q], float(v[q]), [float(x) for x in w[q]]))
            if len(got) == n: break
        return got

    def result(self, j, now):
        """j の結果。今の場面の時刻 now(UTC)までに終わった物だけ。"""
        if j not in self.res: return "まだ数えていない", False
        text, exit_t = self.res[j]
        if pd.Timestamp(exit_t) > pd.Timestamp(now): return "今の場面の時刻にはまだ終わっていない", False
        return text, True


def read_results(path):
    if not path.is_file(): return {}
    R = pd.read_csv(path, comment="#", dtype=str, keep_default_na=False)
    assert {"id", "pips", "win_loss", "exit_t"} <= set(R.columns) and R.id.is_unique and (R.exit_t != "").all()
    return {r.id: (f"{r.win_loss} {r.pips} pips", r.exit_t) for r in R.itertuples(index=False)}


def tri_chart(g, K, q, box):
    """三角: 2 本の線・中の山谷 5 本(5 が一番新しい)・抜けた足。場面の時刻までの 5 分足だけ。売りは上下と色を裏返す。"""
    x0, y0, x1, y1 = box; sg = 1 if q.side == "買い" else -1; tfm = CH_TFMIN[q.tf]; end = K["end"]
    at = lambda t: int(np.searchsorted(end, np.datetime64(t, "m")))
    e = int(np.searchsorted(end, np.datetime64(q["T"], "m"), "right")) - 1
    js, jb = at(q.start_t), at(q.break_t); assert jb <= e and end[e] <= np.datetime64(q["T"], "m")
    a = max(0, js - max(6, (e - js) // 8)); n = e - a + 1
    O, H, L, C = (K[v][a:e + 1] for v in "ohlc")
    piv = []
    for v in json.loads(q.pivots):
        lo_ = int(np.searchsorted(end, np.datetime64(v["t"], "m") - np.timedelta64(tfm, "m"), "right")); hi_ = at(v["t"])
        seg = K["h" if v["kind"] == "山" else "l"][lo_:hi_ + 1]
        j = lo_ + int(np.argmax(seg) if v["kind"] == "山" else np.argmin(seg))
        assert abs(float(seg[j - lo_]) - v["px"]) < 6e-4, (q.id, v)
        piv.append((j, v["px"]))
    val = {tag: (float(q[f"{tag}_start"]), float(q[f"{tag}_end"])) for tag in ("upper", "lower")}
    line = lambda tag, j: val[tag][0] + (val[tag][1] - val[tag][0]) * (j - js) / max(jb - js, 1)
    lo = min(L.min(), line("lower", js), line("lower", e)); hi = max(H.max(), line("upper", js), line("upper", e)); pad = .09 * (hi - lo); lo, hi = lo - pad, hi + pad
    slot = (x1 - x0) / (n + 1); X = lambda j: x0 + (j - a + .5) * slot
    Y = lambda v: (y1 - (v - lo) / (hi - lo) * (y1 - y0)) if sg > 0 else (y0 + (v - lo) / (hi - lo) * (y1 - y0))
    bw = max(1, int(slot * .6))
    for k in range(n):
        col = UP if (C[k] >= O[k]) == (sg > 0) else DOWN
        if a + k < js: col = LIGHT
        x = int(round(X(a + k))); g.line([(x, Y(H[k])), (x, Y(L[k]))], fill=col, width=1)
        ya, yb = sorted((Y(O[k]), Y(C[k]))); g.rectangle([x - bw // 2, ya, x - bw // 2 + bw - 1, max(yb, ya + 1)], fill=col)
    for tag, col in (("upper" if sg > 0 else "lower", GOLD), ("lower" if sg > 0 else "upper", PURPLE)):
        g.line([(X(js), Y(line(tag, js))), (X(e), Y(line(tag, e)))], fill=col, width=2)
    pts = [(X(j), Y(p)) for j, p in piv]
    g.line(pts + [(X(jb), Y(float(K["c"][jb])))], fill=BLACK, width=2)
    for k, ((u, v), (j, p)) in enumerate(zip(pts, piv), 1):
        g.ellipse([u - 4, v - 4, u + 4, v + 4], fill=BLACK)
        top = (sg > 0) == (abs(p - K["h"][j]) < 6e-4)
        g.text((min(max(u, x0 + 6), x1 - 6), min(max(v - 12 if top else v + 12, y0 + 7), y1 - 7)), str(k), font=F[15], fill=RED, anchor="mm")
    u, v = X(jb), Y(float(K["c"][jb])); g.rectangle([u - 5, v - 5, u + 5, v + 5], outline=RED, width=2)
    g.text((x0 + 2, y1 + 2), f"5分足{n}本  縦幅{100 * (hi - lo):.0f}pips  右端 {jst(end[e], '%m-%d %H:%M')}  赤い四角=抜けた足", font=F[13], fill=GREY)


CH_TFMIN = dict(M5=5, M15=15)


def card(bk, K, i, size, head, result=None, length=None):
    W, H = size; im = Image.new("RGB", size, (255, 255, 255)); g = ImageDraw.Draw(im)
    g.rectangle([0, 0, W - 1, H - 1], outline=BLACK)
    if i in bk.last20:
        g.text((W // 2, H // 2 - 12), i, font=F[20], fill=BLACK, anchor="mm"); g.text((W // 2, H // 2 + 14), "最後の 20 なので絵は描かない", font=F[15], fill=GREY, anchor="mm")
        return im
    r = bk.tr.loc[i]; tri = bk.is_tri(i)
    q = bk.tris.tab.loc[i] if tri else bk.lines.pts.loc[i]
    side = "▲買い" if q.side == "買い" else "▼売り(上下を裏返し)"
    name = r["線の種類"] if tri else q.line_name
    name = (bk.lines.pts.loc[i].line_name if tri else name) + (f" / {r.pattern_name}" if r.pattern_name and r.pattern_name not in name else "")
    rows = head + [(f"{i}  {side}  {jst(q['T'])}(日本)", F[15], BLACK), (f"型: {name}  45項目の○ {bk.maru[i]}/45  {r['数える組']}", F[15], BLACK)]
    if tri:
        n, now = int(q.bars), length if length else int(q.bars); ratio = n / now
        text = f"三角の長さ {n}本({q.tf})" + (f"  今の {ratio:.1f} 倍" if length else "") + ("  ←長さが大きく違う" if ratio >= 2 or ratio <= .5 else "")
        rows.append((text, F[15], RED if ratio >= 2 or ratio <= .5 else BLACK))
    for k, (text, font, col) in enumerate(rows): g.text((6, 3 + k * 20), text, font=font, fill=col)
    top = 8 + 20 * len(rows); bottom = H - (42 if result is not None else 22)
    (tri_chart if tri else CH.chart)(g, K, q, (6, top, W - 7, bottom))
    if result is not None: g.text((6, H - 21), f"結果: {result[0]}", font=F[15], fill=BLACK if result[1] else GREY)
    return im


def draw(bk, K, i, out):
    got = bk.near(i); tri = bk.is_tri(i)
    now = (bk.tris.tab if tri else bk.lines.pts).loc[i]
    W, TH, CW, CH_, BAR = 1500, 400, 500, 370, 56
    sheet = Image.new("RGB", (W, BAR + TH + CH_ * 2), (255, 255, 255)); g = ImageDraw.Draw(sheet)
    how = "三角。5つの組を等分" if tri else "線。A→B→C→D の 3 本で比較"
    g.text((8, 5), f"実験・観測専用・入ってよいではない  事例集: {i} に似た場面({how})  売りは上下と色を裏返し、上が入る向き", font=F[20], fill=BLACK)
    note = "金=抜けた側の線 紫=反対の線 黒い丸1〜5=中の山谷(5が一番新しい) 灰色=三角の始めより前" if tri else "黒い線=4点の骨組み  金の線=抜けた線  灰色の足=A より前"
    g.text((8, 32), note + "  入る時刻より後の足は描いていない  相手は24時間以上前・同じ日は1つ  %の決め方は AI の仮", font=F[15], fill=GREY)
    length = int(now.bars) if tri else None
    sheet.paste(card(bk, K, i, (W, TH), [("今の場面", F[17], RED)]), (0, BAR))
    for k in range(NEAR):
        pos = ((k % 3) * CW, BAR + TH + (k // 3) * CH_)
        if k >= len(got):
            g.text((pos[0] + CW // 2, pos[1] + CH_ // 2), "似た場面はもう無い", font=F[17], fill=GREY, anchor="mm"); continue
        j, v, w = got[k]
        if tri: parts = " ".join(f"{a}{x:.0f}" for a, x in zip(PARTS, w)) + " %"
        else: parts = "波ごと: " + " ".join(f"{a[0]}→{a[1]} {x:.0f}%" for a, x in zip(CH.WAVES, w))
        head = [(f"{k + 1}番  似ている {v:.0f}%", F[20], RED), (parts, F[15], BLACK)]
        sheet.paste(card(bk, K, j, (CW, CH_), head, bk.result(j, now["T"]), length), pos)
    out.mkdir(parents=True, exist_ok=True); p = out / f"CJ_{i}.png"
    sheet.quantize(colors=64, dither=Image.Dither.NONE).save(p, "PNG", compress_level=9)
    assert p.stat().st_size <= 300_000, p.stat().st_size
    return p, got


def sample(bk):
    """2023-02-01 以後の数える表の行から、最後の 20 と CH の見本 6 を外して、三角 4・斜めの線 3・水平か首 2。"""
    used = bk.last20 | set(read("step_ch_sample.csv").id); rs = np.random.RandomState(SEED); got = []
    q = bk.tr[(bk.tr["入る時刻_utc"] >= "2023-02-01") & ~bk.tr.id.isin(used)].sort_index()
    kind = bk.lines.pts.kind.reindex(q.index)
    for label, z, n in (("三角", q[q["形"] == "c"], 4), ("斜め", q[(q["形"] == "e2") & (kind == "斜め")], 3), ("水平か首", q[(q["形"] == "e2") & kind.isin(["水平", "首"])], 2)):
        ids = z.index.values; got += [dict(id=ids[k], kind=label) for k in rs.choice(len(ids), n, replace=False)]
    head = f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順CJ の見本のくじ。種 {SEED}。2023-02-01 以後・最後の 20 と CH の 6 を外す。三角 4・斜め 3・水平か首 2。絵を描く前に書いた。\n"
    path = TAB / "step_cj_sample.csv"; path.write_text(head); pd.DataFrame(got).to_csv(path, mode="a", index=False)
    return [g["id"] for g in got]


def count(bk):
    ids = bk.tr.index[bk.tr["形"] == "c"]; S = bk.tris
    print("基準の行(2023-01-31 まで) 三角", S.n_base, "線", bk.lines.n_base, "探せる三角", len(ids))
    for label, q in (("今の場面が 2023-02 以後", [i for i in ids if bk.tr["入る時刻_utc"][i] >= "2023-02-01"]), ("全部の三角", list(ids))):
        R = []
        for i in q:
            v, _w = S.score(i); k = int(np.flatnonzero(S.ids == i)[0])
            ok = np.isin(S.ids, ids.values) & (S.t < S.t[k] - np.timedelta64(24, "h"))
            R.append([len(np.unique(S.t[ok & (v >= th)].astype("datetime64[D]"))) for th in (70, 60)])
        R = np.array(R)
        print(label, len(q), "相手が何日分 まん中 70%以上", float(np.median(R[:, 0])), "60%以上", float(np.median(R[:, 1])), " 70%以上が0日の場面", int((R[:, 0] == 0).sum()), " 30日以上", int((R[:, 0] >= 30).sum()))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("id", nargs="*"); ap.add_argument("--sample", action="store_true"); ap.add_argument("--count", action="store_true")
    ap.add_argument("--out", default=str(OUT)); ap.add_argument("--results", default=str(TAB / "step_cj_results.csv"))
    a = ap.parse_args(); bk = Book(Path(a.results))
    if a.sample: print("くじ", sample(bk)); return
    if a.count: count(bk); return
    K = CH.bars()
    for i in a.id:
        if i in bk.last20: print(f"{i} は最後の 20。番号だけで、絵は描かない。"); continue
        assert i in bk.tr.index, "数える表に無い id"
        p, got = draw(bk, K, i, Path(a.out))
        print(p.name, p.stat().st_size, "bytes", f"{time.time() - T0:.1f}秒", "  ".join(f"{k}番 {j} {v:.0f}%({'/'.join(f'{x:.0f}' for x in w)})" for k, (j, v, w) in enumerate(got, 1)))


if __name__ == "__main__":
    main()
