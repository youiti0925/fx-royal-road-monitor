"""実験。観測専用 / READY通知不可 / 売買未使用。段階 4「数える回を全部、絵で見る」の紙。1 枚 = 6 場面(3 列 2 段)。
1 場面 = 上に 1 時間足 60 本・下に 5 分足 72 本。**入る時刻までに閉じた足だけ**。線(三角は 2 本)・入る値段・損切り・利確・抜けた足・戻った足。45 項目の ○× は描かない。
順番(plan): 入る時刻の順に 6 つの区切りに分け、k 枚目は各区切りの k 番目(同じ紙の場面は時期が離れる)。前に見た紙に後の値動きが写る行は印を付ける。
python -B step_dg_sheet.py sample          (見本 1 枚 + 字の重なりと線の値段の確かめ + 全部の見込み)"""
import importlib.util
import io
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("dgc", HERE / "code/step_d65_cols.py"); picture_gate = _load("dgpg", ROOT / "scripts/picture_gate.py")
np, pd, rd, NS = C.np, C.pd, C.rd, C.NS
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in font_manager.findSystemFonts():
    if "ipag" in f.lower() or "NotoSansCJK" in f: font_manager.fontManager.addfont(f); plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name(); break
from PIL import Image
OUT = ROOT / "docs/research/v7_scenes/step_dg"
SEED, N = 20270111, 6
JST = np.timedelta64(9, "h")
BARS = (("H1", 60), ("M5", 72))


def banned():
    """最後の確かめ用の場面と、隠して読んだ場面。画面には出さない。"""
    pat = r"\b(?:BL|R|X)\d{4}\b"
    got = set(re.findall(pat, (HERE / "FINAL32.md").read_text()))
    for f in (HERE / "notes").glob("*.md"):
        for line in f.read_text().splitlines():
            if "最後の" in line: got |= set(re.findall(pat, line))
    return got | set(rd("step_dd_blind_key_after.csv").id)


class Book:
    def __init__(self):
        self.c = C.Ctx(); self.T = self.c.T[self.c.T["数える組"].isin(["主", "重ね"])].set_index("id", drop=False)
        self.after = {}

    def lines(self, r):
        """-> [(5分足の番号の関数)], 戻った足の時刻(無ければ None)"""
        c = self.c; i = r["id"]
        if r["形"] == "c": return [c.tri_fn(i, True), c.tri_fn(i, False)], None
        x, G, B3 = c.S[i]; s = C.J.scene(c.d, x, G, B3[i])
        return [s["fn"]], NS(s["r"].after_touch_t)

    def draw(self, ax, r, tf, n_bars, fns, marks):
        d = self.c.d; T = NS(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
        n = d.n_at(tf, T); a = max(0, n - n_bars); o, h, l, cl = (v[a:n] for v in d.arr[tf]); end = d.end[tf][a:n]; e5 = d.end["M5"]
        assert end[-1] <= T
        x = np.arange(len(o)); col = np.where(cl >= o, "#d62728", "#1f77b4")
        ax.vlines(x, l, h, color=col, lw=.8, zorder=2)
        ax.bar(x, np.maximum(np.abs(cl - o), 2e-3), bottom=np.minimum(o, cl), color=col, width=.7, zorder=2)
        px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        pad = (max(h.max(), px, stop, tp) - min(l.min(), px, stop, tp)) * .08
        lo, hi = min(l.min(), px, stop, tp) - pad, max(h.max(), px, stop, tp) + pad
        shown = []
        for fn in fns:                                        # 線は 5分足がある所だけ
            y = np.array([float(fn(int(np.searchsorted(e5, t, "right")) - 1)) if t >= e5[0] else np.nan for t in end])
            ax.plot(x, y, color="#ff7f0e", lw=1.6, zorder=3); shown.append(float(y[-1]))
        for v, color in ((px, "#000000"), (stop, "#e60000"), (tp, "#2ca02c")): ax.axhline(v, color=color, lw=1.2, zorder=1.5)
        off = (hi - lo) * .05
        for t, shape, color in marks:
            if t is None or t > T: continue
            k = int(np.searchsorted(end, t, "left"))
            if t <= end[0] - np.timedelta64(5 if tf == "M5" else 60, "m") or k >= len(end): continue      # 窓の外
            y = l[k] - off if sg > 0 else h[k] + off
            if color == "#8c564b": y -= sg * off            # 抜けと同じ足でも重ねない
            ax.plot([k], [y], shape, color=color, ms=8, zorder=4, ls="none")
        ax.set_ylim(lo, hi); ax.set_xlim(-1, n_bars + .5)
        ticks = [0, len(o) // 2, len(o) - 1]
        ax.set_xticks(ticks); ax.set_xticklabels([pd.Timestamp(end[k] + JST).strftime("%m/%d %H:%M") for k in ticks], fontsize=9)
        ax.tick_params(axis="y", labelsize=9); ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.2f"))
        ax.text(.005, .99, "1時間足" if tf == "H1" else "5分足", transform=ax.transAxes, va="top", ha="left", fontsize=10, bbox=dict(fc="white", ec="none", alpha=.7, pad=1))
        return shown

    def sheet(self, ids, path, no):
        fig = plt.figure(figsize=(18, 12), dpi=100)
        outer = fig.add_gridspec(2, 3, left=.035, right=.995, top=.915, bottom=.028, wspace=.13, hspace=.2)
        drawn = {}
        for slot, i in enumerate(ids):
            r = self.T.loc[i].to_dict(); sg = 1 if r["向き"] == "買い" else -1; px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
            fns, back = self.lines(r); brk = NS(r["brk_fix"]) if r["brk_fix"] else None
            inner = outer[slot].subgridspec(2, 1, hspace=.14)
            ax = [fig.add_subplot(inner[k]) for k in (0, 1)]
            marks = [(brk, "^" if sg > 0 else "v", "#7b2cbf"), (back, "o", "#8c564b")]
            for a_, (tf, nb) in zip(ax, BARS): drawn[(i, tf)] = self.draw(a_, r, tf, nb, fns, marks)
            try:
                ok, risk, gain, rr = picture_gate.check(sg, px, stop, tp)
                sizes = f"損切り {risk} pips / 利確 {gain} pips({rr:.2f}倍)"
            except ValueError:
                ok, sizes = False, "損切りが置けない"
            when = pd.Timestamp(NS(r["入る時刻_utc"]) + JST).strftime("%Y/%m/%d %H:%M")
            ax[0].set_title(f"{'' if ok else '【見送り】'}{slot + 1}) {i}  {r['向き']}  日本 {when}\n{sizes}", fontsize=12, loc="left", color="black" if ok else "#c00000")
        fig.suptitle(f"実験・観測専用(入ってよいではない)  DG {no}   橙=線  黒=入る値段  赤=損切り  緑=利確  紫の三角=抜けた足  茶の丸=戻った足  時刻は日本時間・入る時刻まで", fontsize=13, y=.988)
        fig.canvas.draw(); hit = overlaps(fig)
        buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=100); plt.close(fig)
        Image.open(buf).convert("RGB").quantize(64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
        return drawn, hit


def overlaps(fig):
    """字どうしの重なりの数(見えている字の四角を総当たり)と、紙からはみ出た字の数。"""
    rend = fig.canvas.get_renderer(); texts = [t for t in fig.findobj(matplotlib.text.Text) if t.get_visible() and t.get_text().strip()]
    for ax in fig.axes:                                      # 範囲の外の目盛りは描かれない
        for axis, lim in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
            for tk in axis.get_major_ticks():
                if not min(lim) <= tk.get_loc() <= max(lim): texts = [t for t in texts if t is not tk.label1 and t is not tk.label2]
    box = [(t.get_text(), t.get_window_extent(rend)) for t in texts]
    pairs = [(a[:20], b[:20]) for n, (a, p) in enumerate(box) for b, q in box[n + 1:] if min(p.x1, q.x1) - max(p.x0, q.x0) > 1 and min(p.y1, q.y1) - max(p.y0, q.y0) > 1]
    out = sum(p.x0 < -1 or p.y0 < -1 or p.x1 > fig.bbox.width + 1 or p.y1 > fig.bbox.height + 1 for _t, p in box)
    return pairs, int(out), len(box)


def plan(book):
    """-> 表(id, 紙, 場所, 後の値動きが先に写る)。写る = 前か同じ紙の後の場面の窓に、この場面の入った後 24 時間の足がある。"""
    T = book.T.assign(t=book.T["入る時刻_utc"]).sort_values(["t", "id"]); ids = T.id.tolist(); size = -(-len(ids) // N)
    rows = [dict(id=i, 紙=k % size + 1, 場所=k // size + 1) for k, i in enumerate(ids)]
    P = pd.DataFrame(rows); when = np.array([NS(t) for t in T.t]); d = book.c.d
    start = np.array([min(d.end[tf][max(0, d.n_at(tf, t) - nb)] - np.timedelta64(5 if tf == "M5" else 60, "m") for tf, nb in BARS) for t in when])
    sheet = P["紙"].values; seen = []
    for k in range(len(P)):
        t = when[k]
        seen.append("○" if bool(np.any((sheet <= sheet[k]) & (when >= t + np.timedelta64(5, "m")) & (start < t + np.timedelta64(24, "h")))) else "×")
    P["後の値動きが先に写る"] = seen
    return P.sort_values(["紙", "場所"])


if __name__ == "__main__":
    assert sys.argv[1:] == ["sample"]
    OUT.mkdir(parents=True, exist_ok=True); book = Book(); _ = book.c.S
    pool = sorted(set(book.T.index) - banned()); pick = [pool[j] for j in np.random.RandomState(SEED).permutation(len(pool))[:N]]
    pick.sort(key=lambda i: (book.T.loc[i, "入る時刻_utc"], i))
    p = OUT / "DG_sample.png"; t0 = time.time(); drawn, (pairs, out, ntext) = book.sheet(pick, p, "見本"); sec = time.time() - t0
    print("見本", p, p.stat().st_size, "bytes", round(sec, 1), "秒  種", SEED, pick)
    print("字", ntext, "個 重なり", len(pairs), pairs[:6], "はみ出し", out)
    L = rd("step_d65_lines.csv.gz").set_index("id"); E = rd("step_bj_e2.csv.gz").set_index("id"); bl = book.c.bl
    for i in pick:
        r = book.T.loc[i]; tab = float(L["線の値段_入る時"][i])
        if r["形"] == "c":
            k = 0 if r["向き"] == "買い" else 1
            other = f"三角の抜けた線の抜けた足での値 {bl.c_line_px[i]}"; got = [round(drawn[(i, tf)][k], 3) for tf in ("M5", "H1")]
        else:
            other = f"手順BJの表 {E.e2_line_px[i]}"; got = [round(drawn[(i, tf)][0], 3) for tf in ("M5", "H1")]
        print(i, "描いた線(5分の右端, 1時間の右端)", got, "表", tab, other, "差", [round(g - tab, 3) for g in got], "抜け", r["brk_fix"], "入る", r["入る時刻_utc"], "値段", r["入る値段"], r["損切り"], r["利確"])
    t0 = time.time(); P = plan(book); P.to_csv(OUT.parents[3] / "research_pdca/v7_scenes/tables/step_dg_plan.csv", index=False)
    n = len(book.T); sheets = -(-n // N)
    print("全部", n, "場面", sheets, "枚  描く時間", round(sheets * sec / 60, 1), "分  大きさ", round(sheets * p.stat().st_size / 1e6, 1), "MB  後の値動きが先に写る行", int((P["後の値動きが先に写る"] == "○").sum()), "plan", round(time.time() - t0, 1), "秒")
