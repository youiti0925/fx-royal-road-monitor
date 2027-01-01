"""実験。観測専用 / READY通知不可 / 売買未使用。手順CH: 似た場面を度合いの順に探して、1 枚の絵にする(事例集。M707・M709)。
度合いの式は step_bk4_similarity_by_designer.py の group() をそのまま読み込み、表だけ step_bk5_points に替える(重み 位置.3 大きさ.25 角度.3 長さ.15 は AI の仮)。
線の場面は A→B→C→D の 3 本、三角は A→B だけで比べ、混ぜない。相手は数える表(step_cd_trades)の行で、24 時間以上前の物だけ、同じ日は 1 つ。
入る時刻より後の足は描かない。勝ち負けは計算しない。結果は tables/step_ch_results.csv(id, pips, win_loss)があれば書き、無ければ「まだ数えていない」。
  python3 -B step_ch_find.py <id> [--out 場所] [--results 表]      # 1 場面
  python3 -B step_ch_find.py --sample                              # 見本のくじ(先に tables/step_ch_sample.csv に書く)"""
import argparse
import importlib.util
import re
import sys
import time
from pathlib import Path
T0 = time.time()
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"; OUT = ROOT / "docs/research/v7_scenes/step_ch"
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
FONT = next(p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf") if Path(p).is_file())
F = {n: ImageFont.truetype(FONT, n) for n in (13, 15, 17, 20)}
CACHE = TAB / "step_ch_m5.npz"
SEED = 20270105                      # 見本のくじ。引く前に決めた
NEAR = 6
BLACK, GREY, LIGHT, GOLD, RED, UP, DOWN = (0, 0, 0), (110, 110, 110), (205, 205, 205), (184, 134, 11), (200, 0, 0), (20, 140, 60), (205, 40, 40)
WAVES = ("AB", "BC", "CD")


def read(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def similarity():
    """設計者の BK4 の式を読み込む(読む表の名前だけ BK5 に替える。__main__ の所は動かない)。"""
    src = (HERE / "code/step_bk4_similarity_by_designer.py").read_text()
    old = "'research_pdca/v7_scenes/tables/step_bk4_points.csv.gz'"; assert old in src
    ns = dict(__name__="v7chsim"); exec(compile(src.replace(old, repr(str(TAB / "step_bk5_points.csv.gz"))), "bk4sim", "exec"), ns)
    return ns


def wave_parts(S, rows, legs, seed=1):
    """波 1 本ずつの %: 終わりの点の位置・大きさ・角度・長さ。重みと 0% の決め方は全体と同じ(AI の仮)。-> f(i) = [行 × 本数]"""
    d, P, Fn = S["d"], S["P"], S["F"]; PW = dict(位置=.3, 大きさ=.25, 角度=.3, 長さ=.15)
    X = {n: np.stack([Fn[n](d[c].values[rows].astype(float)) for c in C[:legs]], 1) for n, C in P.items()}
    a, b = np.random.default_rng(seed).integers(0, len(rows), (2, 20000))
    base = {n: np.abs(x[a] - x[b]).mean(0) for n, x in X.items()}
    return lambda i: sum(PW[n] * 100 * (1 - np.abs(X[n] - X[n][i]) / base[n]) for n in X)


class Book:
    def __init__(self, results):
        S = similarity(); d = S["d"]; self.B = d.set_index("id", drop=False); self.ids = d.id.values
        tr = read("step_cd_trades.csv.gz").set_index("id", drop=False); self.tr = tr
        items = pd.read_csv(HERE / "items45.csv", comment="#", dtype=str).id.tolist(); assert len(items) == 45
        self.maru = (tr[items] == "○").sum(axis=1)
        self.t = pd.to_datetime(d["T"]).values; self.in_trades = d.id.isin(set(tr.id)).values
        assert self.in_trades.sum() == len(tr)
        self.G = {}
        for name, (rows, legs, w) in S["G"].items():
            self.G[name] = (rows, legs, S["group"](rows, legs, w), wave_parts(S, rows, legs))
        self.res = read_results(results)
        line = next(x for x in (HERE / "FINAL32.md").read_text().splitlines() if x.startswith("- 最後の 20"))
        self.last20 = set(re.findall(r"\b(?:X|R|BL)\d{4}\b", line)); assert len(self.last20) == 20

    def near(self, i, n=NEAR):
        """-> (今の行の番号, [(id, 合わせた %, [波ごとの %])])"""
        k = int(np.flatnonzero(self.ids == i)[0])
        rows, legs, total, parts = self.G["三角" if self.B.kind[i] == "三角" else "線"]
        j = int(np.flatnonzero(rows == k)[0]); v = total(j); w = parts(j)
        ok = self.in_trades[rows] & (self.t[rows] < self.t[k] - np.timedelta64(24, "h"))
        got, days = [], set()
        for q in np.lexsort((self.ids[rows].astype(str), -v)):
            if not ok[q]: continue
            day = self.t[rows[q]].astype("datetime64[D]")
            if day in days: continue
            days.add(day); got.append((self.ids[rows[q]], float(v[q]), [float(x) for x in w[q]]))
            if len(got) == n: break
        return got


def read_results(path):
    if not path.is_file(): return {}
    R = pd.read_csv(path, comment="#", dtype=str, keep_default_na=False)
    assert {"id", "pips", "win_loss"} <= set(R.columns) and R.id.is_unique
    return {r.id: f"{r.win_loss} {r.pips} pips" for r in R.itertuples(index=False)}


def bars():
    """5分足(終わりの時刻と始高安終)。無ければ 1 回だけ共通の読み込みから作る(約 15 秒)。"""
    if not CACHE.is_file():
        sp = importlib.util.spec_from_file_location("v7chbj", HERE / "code/step_bj_e2.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        d = m.A.load()[2]; O, H, L, C = d.arr["M5"]
        np.savez_compressed(CACHE, end=d.end["M5"].astype("datetime64[m]").astype(np.int64), o=O, h=H, l=L, c=C)
    z = np.load(CACHE)
    return {k: z[k] for k in ("o", "h", "l", "c")} | dict(end=z["end"].astype("datetime64[m]"))


def jst(t, f="%Y-%m-%d %H:%M"):
    return (pd.Timestamp(t) + pd.Timedelta("9h")).strftime(f)


def chart(g, K, q, box):
    """本物の 5 分足の上に 4 点の骨組み。売りは上下を裏返す。D(場面の時刻までに終わった足)より後は描かない。"""
    x0, y0, x1, y1 = box; sg = 1 if q.side == "買い" else -1; tri = q.kind == "三角"
    keys = "AB" if tri else "ABCD"
    idx = {k: int(np.searchsorted(K["end"], np.datetime64(q[f"{k}_t"], "m"))) for k in "ABCD"}
    for k in "ABCD":                                                       # 表の 4 点が足と合っていること
        j = idx[k]; assert K["end"][j] == np.datetime64(q[f"{k}_t"], "m"), (q.id, k)
        assert min(abs(float(q[f"{k}_px"]) - float(K[v][j])) for v in "hlc") < 6e-4, (q.id, k)
    e = idx["D"]; assert K["end"][e] <= np.datetime64(q["T"], "m")
    a = max(0, idx["A"] - max(6, (e - idx["A"]) // 8)); n = e - a + 1
    O, H, L, C = (K[v][a:e + 1] for v in "ohlc")
    px = {k: float(q[f"{k}_px"]) for k in "ABCD"}; ln = [(idx[k], float(q[f"{k}_line_px"])) for k in "ABCD"]
    ln = sorted(dict(ln).items()); lv = np.interp(np.arange(a, e + 1), [j for j, _ in ln], [v for _, v in ln])      # 線は 4 点の所の値をつなぐ
    lo = min(L.min(), lv.min()); hi = max(H.max(), lv.max()); pad = .09 * (hi - lo); lo, hi = lo - pad, hi + pad
    slot = (x1 - x0) / (n + 1); X = lambda j: x0 + (j - a + .5) * slot
    Y = lambda v: (y1 - (v - lo) / (hi - lo) * (y1 - y0)) if sg > 0 else (y0 + (v - lo) / (hi - lo) * (y1 - y0))
    bw = max(1, int(slot * .6))
    for j in range(n):
        col = UP if (C[j] >= O[j]) == (sg > 0) else DOWN                     # 売りは色も裏返す(画面で上がる足が緑)
        if a + j < idx["A"]: col = LIGHT                                   # A より前は比べていない
        x = int(round(X(a + j))); g.line([(x, Y(H[j])), (x, Y(L[j]))], fill=col, width=1)
        ya, yb = sorted((Y(O[j]), Y(C[j]))); g.rectangle([x - bw // 2, ya, x - bw // 2 + bw - 1, max(yb, ya + 1)], fill=col)
    first = 0 if abs(float(q.slope_per_h)) < 1e-9 else idx["A"] - a          # 斜めの線は A より前へは伸ばさない(表に値が無い)
    g.line([(X(a + j), Y(v)) for j, v in enumerate(lv) if j >= first], fill=GOLD, width=2)
    pts = [(X(idx[k]), Y(px[k])) for k in keys]
    g.line(pts, fill=BLACK, width=3)
    for k, (u, v) in zip(keys, pts):
        g.ellipse([u - 3, v - 3, u + 3, v + 3], fill=BLACK)
        up = (k in "BD")
        cy = v - 13 if up else v + 13; cy = min(max(cy, y0 + 8), y1 - 8); cx = min(max(u, x0 + 7), x1 - 7)
        g.rectangle([cx - 7, cy - 8, cx + 7, cy + 8], fill=(255, 255, 255), outline=RED); g.text((cx, cy), k, font=F[15], fill=RED, anchor="mm")
    u_ = float(q.unit_pips)
    g.text((x0 + 2, y1 + 2), f"5分足{n}本  縦幅{100 * (hi - lo):.0f}pips(物差し{100 * (hi - lo) / u_:.0f}本分)  右端 {jst(K['end'][e], '%m-%d %H:%M')}", font=F[13], fill=GREY)


def card(bk, K, i, size, head, result=None):
    W, H = size; im = Image.new("RGB", size, (255, 255, 255)); g = ImageDraw.Draw(im)
    g.rectangle([0, 0, W - 1, H - 1], outline=BLACK)
    if i in bk.last20:                                                     # 最後の 20 は番号だけ
        g.text((W // 2, H // 2 - 12), i, font=F[20], fill=BLACK, anchor="mm"); g.text((W // 2, H // 2 + 14), "最後の 20 なので絵は描かない", font=F[15], fill=GREY, anchor="mm")
        return im
    q = bk.B.loc[i]; r = bk.tr.loc[i]; side = "▲買い" if q.side == "買い" else "▼売り(上下を裏返し)"
    name = q.line_name + (f" / {r.pattern_name}" if r.pattern_name and r.pattern_name not in q.line_name else "")
    for k, (text, font, col) in enumerate(head + [(f"{i}  {side}  {jst(q['T'])}(日本)", F[15], BLACK), (f"型: {name}  45項目の○ {bk.maru[i]}/45  {r['数える組']}", F[15], BLACK)]):
        g.text((6, 3 + k * 20), text, font=font, fill=col)
    top = 6 + 20 * (len(head) + 2)
    bottom = H - (42 if result is not None else 22)
    chart(g, K, q, (6, top, W - 7, bottom))
    if result is not None: g.text((6, H - 21), f"結果: {result}", font=F[15], fill=BLACK if i in bk.res else GREY)
    return im


def draw(bk, K, i, out):
    got = bk.near(i); q = bk.B.loc[i]; tri = q.kind == "三角"
    W, TH, CW, CH, BAR = 1500, 400, 500, 360, 56
    sheet = Image.new("RGB", (W, BAR + TH + CH * 2), (255, 255, 255)); g = ImageDraw.Draw(sheet)
    g.text((8, 5), f"実験・観測専用・入ってよいではない  事例集: {i} に似た場面({'三角。A→B だけで比較' if tri else '線。A→B→C→D の 3 本で比較'})  売りは上下と色を裏返して、どれも上が入る向き", font=F[20], fill=BLACK)
    g.text((8, 32), "黒い線=4点の骨組み  金の線=抜けた線  灰色の足=A より前(比べていない)  入る時刻より後の足は描いていない  相手は24時間以上前・同じ日は1つ  %の重みは AI の仮", font=F[15], fill=GREY)
    sheet.paste(card(bk, K, i, (W, TH), [("今の場面", F[17], RED)]), (0, BAR))
    for k in range(NEAR):
        pos = ((k % 3) * CW, BAR + TH + (k // 3) * CH)
        if k >= len(got):
            g.text((pos[0] + CW // 2, pos[1] + CH // 2), "似た場面はもう無い", font=F[17], fill=GREY, anchor="mm"); continue
        j, v, w = got[k]
        waves = " ".join(f"{a[0]}→{a[1]} {x:.0f}%" for a, x in zip(WAVES, w))
        head = [(f"{k + 1}番  似ている {v:.0f}%", F[20], RED), (f"波ごと: {waves}", F[15], BLACK)]
        sheet.paste(card(bk, K, j, (CW, CH), head, bk.res.get(j, "まだ数えていない")), pos)
    out.mkdir(parents=True, exist_ok=True); p = out / f"CH_{i}.png"
    sheet.quantize(colors=64, dither=Image.Dither.NONE).save(p, "PNG", compress_level=9)
    assert p.stat().st_size <= 300_000, p.stat().st_size
    return p, got


def sample(bk):
    """2023-02-01 以後の数える表の行から、最後の 20 を外して、線 4・三角 2。"""
    path = TAB / "step_ch_sample.csv"
    rs = np.random.RandomState(SEED); got = []
    q = bk.tr[(bk.tr["入る時刻_utc"] >= "2023-02-01") & ~bk.tr.id.isin(bk.last20)].sort_index()
    for kind, form, n in (("線", "e2", 4), ("三角", "c", 2)):
        z = q[q["形"] == form].id.values; got += [dict(id=z[k], kind=kind) for k in rs.choice(len(z), n, replace=False)]
    head = f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順CH の見本のくじ。種 {SEED}。2023-02-01 以後・FINAL32 の最後の 20 を外す・線 4・三角 2。絵を描く前に書いた。\n"
    path.write_text(head); pd.DataFrame(got).to_csv(path, mode="a", index=False)
    return [g["id"] for g in got]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("id", nargs="?"); ap.add_argument("--sample", action="store_true")
    ap.add_argument("--out", default=str(OUT)); ap.add_argument("--results", default=str(TAB / "step_ch_results.csv"))
    a = ap.parse_args(); bk = Book(Path(a.results))
    if a.sample:
        print("くじ", sample(bk)); return
    K = bars()
    if a.id in bk.last20: sys.exit(f"{a.id} は最後の 20。番号だけで、絵は描かない。")
    assert a.id in bk.tr.index, "数える表に無い id"
    p, got = draw(bk, K, a.id, Path(a.out))
    print(p, p.stat().st_size, "bytes", f"{time.time() - T0:.1f}秒")
    print("  ".join(f"{k}番 {j} {v:.0f}%({'/'.join(f'{x:.0f}' for x in w)})" for k, (j, v, w) in enumerate(got, 1)))


if __name__ == "__main__":
    main()
