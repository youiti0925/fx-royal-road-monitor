"""実験。観測専用 / READY通知不可 / 売買未使用。段階 4「数える回を全部、絵で見る」の紙。1 枚 = 6 場面(3 列 2 段)。
1 場面 = 上に 1 時間足 60 本・下に 5 分足 72 本。**入る時刻までに閉じた足だけ**。線(三角は 2 本)・入る値段・損切り・利確・抜けた足・戻った足。45 項目の ○× は描かない。
順番(plan): 入る時刻の順に 6 つの区切りに分け、k 枚目は各区切りの k 番目(同じ紙の場面は時期が離れる)。前に見た紙に後の値動きが写る行は印を付ける。
順番は線の行だけ(三角は差し替え待ち)、主を全部先・重ねは後。最後の確かめ用と隠し読みの場面は描かない。1 回に 24 枚。
python -B step_dg_sheet.py --plan        順番の表 step_dg_plan.csv を作る
python -B step_dg_sheet.py --part 番号   24 枚描いて step_dg_index.csv を作り直す(描いた枚だけ)
python -B step_dg_sheet.py sample       見本 1 枚"""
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
        for lab, ha in zip(ax.get_xticklabels(), ("left", "center", "right")): lab.set_horizontalalignment(ha)      # 端の日付は内側へ
        ax.tick_params(axis="y", labelsize=9); ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.2f"))
        ax.text(.005, .99, "1時間足" if tf == "H1" else "5分足", transform=ax.transAxes, va="top", ha="left", fontsize=10, bbox=dict(fc="white", ec="none", alpha=.7, pad=1))
        return shown

    def sheet(self, ids, path, no):
        fig = plt.figure(figsize=(18, 12), dpi=100)
        outer = fig.add_gridspec(2, 3, left=.035, right=.975, top=.915, bottom=.028, wspace=.13, hspace=.2)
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
        Image.open(buf).convert("RGB").quantize(palette=palette(), dither=Image.Dither.NONE).save(path, optimize=True)
        return drawn, hit


def palette():
    """使う色と、その白との中間だけの色表(茶や紫が灰色にならない)。"""
    base = ("#000000", "#e60000", "#2ca02c", "#ff7f0e", "#d62728", "#1f77b4", "#7b2cbf", "#8c564b", "#c00000")
    cols = [(g, g, g) for g in range(0, 256, 17)]
    for c in base:
        rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        cols += [tuple(round(255 + (v - 255) * a) for v in rgb) for a in (1, .8, .6, .4, .2)]
    flat = [v for c in cols for v in c]; p = Image.new("P", (1, 1)); p.putpalette(flat + flat[-3:] * (256 - len(cols)))
    return p


def overlaps(fig):
    """字どうしの重なりの数(見えている字の四角を総当たり)と、紙からはみ出た字の数。"""
    rend = fig.canvas.get_renderer(); texts = [t for t in fig.findobj(matplotlib.text.Text) if t.get_visible() and t.get_text().strip()]
    for ax in fig.axes:                                      # 範囲の外の目盛りは描かれない
        for axis, lim in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
            for tk in axis.get_major_ticks():
                if not min(lim) <= tk.get_loc() <= max(lim): texts = [t for t in texts if t is not tk.label1 and t is not tk.label2]
    box = [(t.get_text(), t.get_window_extent(rend)) for t in texts]
    pairs = [(a[:20], b[:20]) for n, (a, p) in enumerate(box) for b, q in box[n + 1:] if min(p.x1, q.x1) - max(p.x0, q.x0) > 1 and min(p.y1, q.y1) - max(p.y0, q.y0) > 1]
    gone = [t[:20] for t, p in box if p.x0 < -1 or p.y0 < -1 or p.x1 > fig.bbox.width + 1 or p.y1 > fig.bbox.height + 1]; out = (len(gone), gone)
    return pairs, out, len(box)


def windows(book, ids):
    """-> (入る時刻, 絵の左端の時刻)"""
    d = book.c.d; when = np.array([NS(book.c.T.set_index("id").at[i, "入る時刻_utc"]) for i in ids])
    start = np.array([min(d.end[tf][max(0, d.n_at(tf, t) - nb)] - np.timedelta64(5 if tf == "M5" else 60, "m") for tf, nb in BARS) for t in when])
    return when, start


def shows(when, start, i, j):
    """場面 j の絵に、場面 i の入った後 24 時間の足が写る(j は複数可)。"""
    return (when[j] >= when[i] + np.timedelta64(5, "m")) & (start[j] < when[i] + np.timedelta64(24, "h"))


def plan(book):
    """-> 表(id, 紙, 場所, 組, 後の値動きが先に写る)。組ごとに入る時刻を 6 つに区切り、k 枚目は各区切りの k 番目。"""
    ban = banned(); T = book.T.reset_index(drop=True); T = T[(T["形"] == "e2") & ~T.id.isin(ban)]
    rows, first = [], 0
    for group in ("主", "重ね"):
        ids = T[T["数える組"] == group].sort_values(["入る時刻_utc", "id"]).id.tolist(); size = -(-len(ids) // N)
        rows += [dict(id=i, 紙=first + k % size + 1, 場所=k // size + 1, 組=group) for k, i in enumerate(ids)]
        first += size
    P = pd.DataFrame(rows).sort_values(["紙", "場所"]).reset_index(drop=True)
    when, start = windows(book, P.id); sheet = P["紙"].values; every = np.arange(len(P))
    def exposed(sh):
        return np.array([bool(((sh <= sh[i]) & shows(when, start, i, every)).any()) for i in every])

    now = exposed(sheet); moved = 0
    for i in every[now & (P["組"].values == "主")]:          # 前の枚の場面と入れ替えて、写る行が減る時だけ動かす
        to = sheet[shows(when, start, i, every) & (sheet <= sheet[i])].min() - 1
        mine = (when[i] >= when + np.timedelta64(5, "m")) & (start[i] < when + np.timedelta64(24, "h"))     # i の絵に後が写る場面
        if to < 1 or (mine & (sheet >= to)).any(): continue
        for k in every[(sheet <= to) & (P["組"].values == "主")][::-1]:
            sh = sheet.copy(); sh[i], sh[k] = sheet[k], sheet[i]; new = exposed(sh)
            if new.sum() < now.sum():
                for col in ("紙", "場所"): P.loc[[i, k], col] = P.loc[[k, i], col].values
                sheet, now, moved = sh, new, moved + 1
                break
    P["後の値動きが先に写る"] = np.where(now, "○", "×")
    return P.sort_values(["紙", "場所"]).reset_index(drop=True), moved


PLAN = HERE / "tables/step_dg_plan.csv"
INDEX = HERE / "tables/step_dg_index.csv"
PER = 24


def name(no):
    return f"DG_{no:04d}.png"


def index(book, P):
    rows = []
    for r in P.itertuples():
        if (OUT / name(r.紙)).exists():
            t = book.T.loc[r.id]
            rows.append({"枚": r.紙, "場所": r.場所, "id": r.id, "売買": t["向き"], "入る時刻_utc": t["入る時刻_utc"], "損切り": t["損切り"], "利確": t["利確"], "絵の番号": name(r.紙)[:-4]})
    pd.DataFrame(rows).to_csv(INDEX, index=False)
    return len(rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); book = Book()
    if sys.argv[1] == "--plan":
        P, moved = plan(book); P.to_csv(PLAN, index=False)
        ban = banned(); live = book.T[(book.T["形"] == "e2")]
        print("線の行", len(P), "枚", P["紙"].max(), {g: (len(q), q["紙"].min(), q["紙"].max()) for g, q in P.groupby("組")}, "除いた線の行", int(live.id.isin(ban).sum()))
        print("後の値動きが先に写る", P[P["後の値動きが先に写る"] == "○"]["組"].value_counts().to_dict(), "前へ動かした行", moved, "6 場面未満の枚", int((P.groupby("紙").size() < 6).sum()))
        # part 0 の絵に後の値動きが写る、除いた場面
        ids = list(P.id[P["紙"] <= PER]); ex = [i for i in live.id if i in ban]; when, start = windows(book, ids + ex); j = np.arange(len(ids))
        print("part 0 に後の値動きが写る、除いた場面", sum(bool(shows(when, start, len(ids) + k, j).any()) for k in range(len(ex))), "/", len(ex))
    elif sys.argv[1] == "--part":
        part = int(sys.argv[2]); P = pd.read_csv(PLAN); _ = book.c.S; t0 = time.time(); sizes, bad = [], []
        ban = banned()
        for no in range(part * PER + 1, part * PER + PER + 1):
            ids = P[P["紙"] == no].sort_values("場所").id.tolist()
            if not ids: break
            assert not set(ids) & ban
            _d, (pairs, out, _n) = book.sheet(ids, OUT / name(no), f"{no:04d}")
            sizes.append((OUT / name(no)).stat().st_size)
            if pairs or out[0]: bad.append((no, pairs[:3], out))
        print("描いた枚", len(sizes), "最大", max(sizes), "bytes 合計", sum(sizes), round(time.time() - t0), "秒  字の重なり・はみ出しのある枚", len(bad), bad[:4])
        print("index の行", index(book, P))
    else:
        assert sys.argv[1:] == ["sample"]
        pool = sorted(set(book.T.index) - banned()); pick = [pool[j] for j in np.random.RandomState(SEED).permutation(len(pool))[:N]]
        pick.sort(key=lambda i: (book.T.loc[i, "入る時刻_utc"], i))
        _d, (pairs, out, ntext) = book.sheet(pick, OUT / "DG_sample.png", "見本")
        print("見本", (OUT / "DG_sample.png").stat().st_size, "bytes 重なり", len(pairs), "はみ出し", out[0])
