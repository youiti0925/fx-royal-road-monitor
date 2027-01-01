"""実験。観測専用 / READY通知不可 / 売買未使用。手順DE の絵: くじの 1 場面 = 1 枚。左に今、右に似た上位 3 つ × 4 段。入る時刻まで。勝ち負けは読まない。
足は 5 分足(Bid)。最後の薄い 1 本は、入る時刻までに終わった 1 分足で作った途中の 5 分足。赤=上げ、青=下げ。
縦はどの絵も「損切り幅の H 倍」(今の枠は背を高くしただけで倍の数は同じ)。横は絵ごとに、足を枠の横幅いっぱいに置く。
相手が今と逆向き(売りと買い)の時だけ上下を返す。線は骨組みの 4 点の所の値をつないで入る足まで伸ばす(三角は 2 本の線と中の山谷)。
python3 -B step_de_pics.py 1 2 ..(絵の番号)/ all"""
import importlib.util
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as gate  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


A = _load("v7depa", HERE / "code/step_de_after.py"); CH = _load("v7depch", HERE / "code/step_ch_find.py")
np, pd, TAB, Q = A.np, A.pd, A.TAB, A.Q
F, UP, DOWN, LIGHT, GOLD, RED, BLACK, GREY = CH.F, CH.UP, CH.DOWN, CH.LIGHT, CH.GOLD, CH.RED, CH.BLACK, CH.GREY
OUT = ROOT / "docs/research/v7_scenes/step_de"
KEY = TAB / "step_de_pic_key_after.csv"
SEED_ORDER, SLOTS, SW, SH = 20270134, 96, 388, 232          # SLOTS = 左に取る足の一番多い数
BW_, BH = 2 * SW, 780
UPC, DNC, SLC, TPC = (224, 82, 74), (59, 111, 209), (198, 40, 40), (46, 125, 50)
PALE = {UPC: (242, 172, 167), DNC: (163, 185, 233)}
ROWS = (("骨組み", "骨組み"), ("勢い", "勢い"), ("向き", "足ごとの向き"), ("言葉", "言葉"))


class Book:
    def __init__(self):
        self.W = A.B.read_table(); self.L = A.levels(); self.K = CH.bars()
        m = A.M.load_m1(); assert m.t.max() < pd.Timestamp("2024-02-01")
        self.mt = m.t.values; self.m1 = m[["BidOpen", "BidHigh", "BidLow", "BidClose"]].values
        X = pd.read_csv(TAB / "step_de_near_after.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "表し方", "順位", "度合い", "相手id"])      # 結果の列は読まない
        self.X = X[X.順位.isin(["1", "2", "3"])]
        ids = pd.read_csv(A.DRAW, comment="#", dtype=str).id.values
        self.order = list(np.random.RandomState(SEED_ORDER).permutation(ids))

    def panels(self, i):
        """-> [(場所, id, 見出し)]。場所 = (段, 列)。今 は (-1, -1)。"""
        g = self.X[self.X.id == i]; tri = self.W.入り方[i] != "線"; out = [((-1, -1), i, "今")]
        for r, (m, name) in enumerate(ROWS):
            name = "三角の形" if tri and m == "骨組み" else name
            for q in g[g.表し方 == m].itertuples():
                v = float(q.度合い); d = f"{v:.0f}%" if m in ("骨組み", "勢い") else f"{v:.0f}/{12 if m == '向き' else 5} 同じ"
                out.append(((r, int(q.順位) - 1), q.相手id, f"{name} {q.順位} 位 {d}"))
        return out

    def scene(self, i):
        """入る時刻までの足の番号と、線・点(足の番号, 値段)。"""
        w = self.W.loc[i]; K = self.K; end = K["end"]; T = np.datetime64(w.入る時刻_utc, "m")
        e = int(np.searchsorted(end, T, "right")) - 1; assert end[e] <= T
        at = lambda t: int(np.searchsorted(end, np.datetime64(t, "m")))
        lines, pts = [], []
        if w.入り方 == "線":
            ia = at(w.sk_A_t)
            lv = sorted({at(w[f"sk_{k}_t"]): float(w[f"sk_{k}_line_px"]) for k in "ABCD"}.items())
            if len(lv) > 1 and abs(float(w.sk_slope_per_h)) > 1e-9:
                (j0, v0), (j1, v1) = lv[0], lv[-1]; lines.append([(j0, v0), (e, v0 + (v1 - v0) * (e - j0) / (j1 - j0))])
            else:
                lines.append([(0, lv[-1][1]), (e, lv[-1][1])])
            pts = [(at(w[f"sk_{k}_t"]), float(w[f"sk_{k}_px"]), k) for k in "ABCD"]
        else:
            ia, ib = at(w.tri_start_t), at(w.tri_break_t)
            for tag in ("upper", "lower"):
                v0, v1 = float(w[f"tri_{tag}_start"]), float(w[f"tri_{tag}_end"])
                lines.append([(ia, v0), (e, v0 + (v1 - v0) * (e - ia) / max(ib - ia, 1))])
            tfm = {"M5": 5, "M15": 15, "H1": 60, "H4": 240}[w.tri_tf]
            for v in json.loads(w.tri_pivots):
                lo = int(np.searchsorted(end, np.datetime64(v["t"], "m") - np.timedelta64(tfm, "m"), "right")); hi = at(v["t"])
                seg = K["h" if v["kind"] == "山" else "l"][lo:hi + 1]
                pts.append((lo + int(np.argmax(seg) if v["kind"] == "山" else np.argmin(seg)), float(v["px"]), ""))
        assert all(j <= e for j, _v, _k in pts)
        a = max(ia - 12, e - SLOTS + 1)
        return a, e, lines, pts

    def forming(self, i):
        """入る時刻の 5 分足の、入る時刻までに終わった 1 分足だけで作る (始, 高, 安, 終)。無ければ None。"""
        T = pd.Timestamp(self.W.入る時刻_utc[i]); t0 = T.floor("5min")
        a, b = np.searchsorted(self.mt, np.datetime64(t0)), np.searchsorted(self.mt, np.datetime64(T - pd.Timedelta("1min")), "right")
        if b <= a: return None
        assert self.mt[b - 1] + np.timedelta64(1, "m") <= np.datetime64(T)
        v = self.m1[a:b]; return (v[0, 0], v[:, 1].max(), v[:, 2].min(), v[-1, 3])

    def need(self, i):
        a, e, _l, _p = self.scene(i); px, sl, _tp = (float(v) for v in self.L[i])
        f = self.forming(i); extra = [] if f is None else [f[1], f[2]]
        return (max(self.K["h"][a:e + 1].max(), px, sl, *extra) - min(self.K["l"][a:e + 1].min(), px, sl, *extra)) / abs(px - sl)


def panel(im, B, i, xy, size, scale, H, flip, title):
    """scale=1 が相手の大きさ。上下の帯(15×scale)は「枠の外」の字の場所、右の余白は線の名前の場所。"""
    w, h = size; band, right = 15 * scale, 46 * scale
    box = Image.new("RGB", (w, h), (255, 255, 255)); g = ImageDraw.Draw(box); K = B.K
    a, e, lines, pts = B.scene(i); px, sl, tp = (float(v) for v in B.L[i]); sg = 1 if B.W.向き[i] == "買い" else -1
    risk = abs(px - sl); s = -1 if flip else 1
    O, Hi, Lo, C = (list(K[v][a:e + 1]) for v in "ohlc")
    f = B.forming(i); nc = len(C)
    if f is not None:
        for arr, v in zip((O, Hi, Lo, C), f): arr.append(v)
    n_all = len(C)
    vals = [s * v for v in Hi + Lo] + [s * px, s * sl]; top_v, bot_v = max(vals), min(vals)
    span = max(H * risk, (top_v - bot_v) * 1.04); mid = (top_v + bot_v) / 2
    ph = h - 2 * band; Y = lambda v: h / 2 - (s * v - mid) / span * ph
    slot = min((w - 4 - right) / n_all, 20 * scale); X = lambda j: 4 + (j - a + .5) * slot
    bw = max(1, int(slot * .65))
    for n in range(n_all):
        col = UPC if (C[n] >= O[n]) != flip else DNC
        if n >= nc: col = PALE[col]
        x = int(round(X(a + n)))
        g.line([(x, Y(Hi[n])), (x, Y(Lo[n]))], fill=col)
        ya, yb = sorted((Y(O[n]), Y(C[n]))); g.rectangle([x - bw // 2, ya, x - bw // 2 + bw - 1, max(yb, ya + 1)], fill=col)
    last = a + n_all - 1
    for ln in lines:
        (j0, v0), (j1, v1) = ln; val = lambda j: v0 + (v1 - v0) * (j - j0) / max(j1 - j0, 1)
        g.line([(X(max(j0, a)), Y(val(max(j0, a)))), (X(last), Y(val(last)))], fill=GOLD, width=scale + 1)
    seen = [(X(j), Y(v), k) for j, v, k in pts if j >= a]
    if len(seen) > 1: g.line([(u, v) for u, v, _k in seen], fill=(150, 150, 150), width=scale)
    for u, v, k in seen:
        g.ellipse([u - 2 * scale, v - 2 * scale, u + 2 * scale, v + 2 * scale], fill=(90, 90, 90))
        if k:
            high = (k in "BD") == ((sg * s) > 0)
            g.text((min(max(u, 7), w - 7), min(max(v - 11 if high else v + 11, 8), h - 8)), k, font=F[15], fill=BLACK, anchor="mm")
    used = []
    for v, name, col in ((px, gate.entry_label(sg, px, sl, tp).split("(")[0], BLACK), (sl, "損切り", SLC), (tp, "利確", TPC)):
        y = Y(v)
        if not 0 <= y < h:
            g.text((w - 4, 1 if y < 0 else h - 15), f"{name}は{'上' if y < 0 else '下'}の外", font=F[13], fill=col, anchor="ra"); continue
        for x in range(0, w, 10): g.line([(x, y), (x + 5, y)], fill=col)
        ty = y - 15 if y > 16 else y + 1
        while any(abs(ty - u) < 14 for u in used): ty += 14
        used.append(ty); g.text((w - 3, ty), name, font=F[13], fill=col, anchor="ra")
    if span > H * risk + 1e-9: g.text((4, h - 15), "縦を縮めた", font=F[13], fill=GREY)
    g.rectangle([0, 0, w - 1, h - 1], outline=BLACK)
    x0, y0 = xy
    im.paste(box, (x0, y0 + 22 * scale))
    ImageDraw.Draw(im).text((x0 + 2, y0 + (0 if scale > 1 else 2)), title, font=F[20] if scale > 1 else F[15], fill=BLACK)


def draw(B, n, H):
    i = B.order[n - 1]; side = B.W.向き[i]
    W_, HH = 2 * SW + 12 + 3 * (SW + 8) + 6, 4 * (SH + 28) + 8
    im = Image.new("RGB", (W_, HH), (255, 255, 255)); g = ImageDraw.Draw(im)
    px, sl, tp = (float(v) for v in B.L[i]); sg = 1 if side == "買い" else -1
    head = gate.headline(sg, px, sl, tp)
    g.text((8, 8), f"DE_{n:02d}  実験・観測専用・入ってよいではない", font=F[20], fill=BLACK)
    g.text((8, 40), head, font=F[15], fill=SLC if head.startswith("見送り") else BLACK)
    g.text((8, 64), f"今は{side}。縦はどの絵も損切り幅の {H} 倍。5分足、入る時刻まで(薄い最後の1本は途中の足)。", font=F[15], fill=BLACK)
    g.text((8, 86), "足は Bid。赤=上げ、青=下げ。", font=F[15], fill=BLACK)
    for (r, c), pid, title in B.panels(i):
        if r < 0: panel(im, B, pid, (6, HH - BH - 44 - 6), (BW_, BH), 2, H, False, title)
        else:
            flip = B.W.向き[pid] != side
            panel(im, B, pid, (2 * SW + 18 + c * (SW + 8), 6 + r * (SH + 28)), (SW, SH), 1, H, flip, title + ("  上下を返した" if flip else ""))
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"DE_{n:02d}.png"
    im.save(p, "PNG", optimize=True, compress_level=9)
    return p.stat().st_size


def main(nos):
    B = Book()
    shown = [pid for i in B.order for _p, pid, _t in B.panels(i)]
    need = np.array([B.need(i) for i in shown]); H = int(np.ceil(np.quantile(need, .95)))
    print("絵に出る場面", len(shown), "縦 H", H, "縮める絵", int((need * 1.04 > H).sum()))
    rows = [(n, "今" if r < 0 else f"{ROWS[r][0]}{c + 1}", pid) for n, i in enumerate(B.order, 1) for (r, c), pid, _t in B.panels(i)]
    KEY.write_text("# 実験。観測専用 / READY通知不可 / 売買未使用。手順DE の絵の番号と場面。code/step_de_pics.py\n" + pd.DataFrame(rows, columns=["番号", "場所", "id"]).to_csv(index=False))
    size = [draw(B, n, H) for n in nos]
    part = sum(B.forming(p) is not None for p in shown)
    print("描いた", len(size), "枚  一番大きい", max(size) // 1000, "KB  途中の足がある場面", part, "/", len(shown))


if __name__ == "__main__":
    main(list(range(1, 25)) if sys.argv[1:] == ["all"] else [int(v) for v in sys.argv[1:]])
