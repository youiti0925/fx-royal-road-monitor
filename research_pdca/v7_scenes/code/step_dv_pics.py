"""実験。観測専用 / READY通知不可 / 売買未使用。手順DV: 1枚=1場面=1項目の確かめの絵。足は入る時刻までに閉じた物だけ。勝ち負けは読まない。
場面は種 71 で選ぶ(FINAL32 の最後の20と、これまで絵にした場面は使わない)。絵の判定は作り直して主の列・控えの文と同じ行だけを使う。
同じ名前の絵は書き換えない(ある時は _v2、_v3)。
python -B step_dv_pics.py 項目[:答え] ..."""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
OUT = ROOT / "docs/research/v7_scenes/step_dv"
SEED = 71


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG                                                      # 見出しと入る所の文字は必ずここから
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False
A3 = _load("dv_ba3", "step_ba3_table.py"); R45 = _load("dv_i45", "items45.py")
A, read, np, pd = A3.A, A3.read, A3.np, A3.pd
I = R45.I
NS = lambda v: np.datetime64(v, "ns")
JST = np.timedelta64(9, "h")
jst = lambda t: str(NS(t) + JST)[5:16].replace("T", " ")
jy = lambda t: str(NS(t) + JST)[:16].replace("T", " ")
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
TFJ = dict(W="週足", D="日足", H4="4時間足", H1="1時間足", M15="15分足", M5="5分足")
UPDN = {1: "上", -1: "下", 0: "レンジ・様子見"}


def used_ids():
    got = set()
    pat = r"(?<![A-Z])(?:BL|R|X)\d{4}(?!\d)"
    for p in (ROOT / "docs/research/v7_scenes").rglob("*.png"):
        got.update(re.findall(pat, p.name))
    for f in list(TAB.glob("LOOK*.csv")) + list(TAB.glob("*pick*.csv")):
        got.update(re.findall(pat, f.read_text(encoding="utf-8")))
    ban = next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l)
    ban = set(re.findall(pat, ban)); assert len(ban) == 20
    return got | ban


class Ctx:
    def __init__(self):
        m1, _c, self.d = A.load(); assert str(m1.t.max()) < "2024-02-01"
        X = rd("step_ck_items.csv.gz"); self.X = X[(X["数える組"] == "主") & (X.CY != "落ちた")].set_index("id", drop=False)
        self.side = rd("step_cy_trades.csv.gz").set_index("id")["向き"]
        w = rd("step_ck_reasons.csv.gz"); self.why = {(i, k): v for i, k, v in zip(w.id, w["item"], w.numbers)}
        self.used = used_ids(); self._rows = None; self.force = ""; CTX.append(self)

    def sg(self, i): return 1 if self.side[i] == "買い" else -1

    def pool(self, mask, seed_add=0):
        if self.force: return [self.force]
        ids = sorted(i for i in self.X.index[mask] if i not in self.used)
        return [ids[k] for k in np.random.RandomState(SEED + seed_add).permutation(len(ids))]

    def line_rows(self):
        if self._rows is None:
            self._rows = {}
            for name in A.NAMES:
                Xr, G = A.source(name)
                for x in Xr.itertuples(index=False): self._rows[x.id] = (x, G)
        return self._rows

    def scene_line(self, i, T):
        """行の線を T の足で作る。-> (x, e, 線の呼び名, 足)"""
        x, G = self.line_rows()[i]; sg = 1 if x.side == "買い" else -1
        r = next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
        e, word, stf = R45.row_line(self.d, T, r, sg)
        tf = "M5" if r.type == "4" else r.tf
        y = dict(d=self.d, tf=tf, sg=sg, given=(e, word), R=dict(T=str(T)[:19]))
        if r.type == "4": y["flat"] = "水平"
        if r.type in "23": y["flat"] = "首"
        return y, e, word, tf


def bars(d, tf, T, count):
    n = d.n_at(tf, T); a = max(n - count, 0)
    return a, n


def candles(ax, d, tf, a, n, every=7, extra=0):
    o, h, l, c = (v[a:n] for v in d.arr[tf])
    for k in range(n - a):
        col = "#e0524a" if c[k] >= o[k] else "#3b6fd1"
        ax.plot([k, k], [l[k], h[k]], color=col, lw=.8, zorder=2)
        ax.add_patch(plt.Rectangle((k - .33, min(o[k], c[k])), .66, max(abs(c[k] - o[k]), .001), color=col, zorder=2))
    tk = list(range(0, n - a, max(1, (n - a) // every)))
    ax.set_xticks(tk); ax.set_xticklabels([jst(d.end[tf][a + k]) if tf not in ("W", "D") else str(d.end[tf][a + k])[2:10] for k in tk], fontsize=8)
    ax.set_xlim(-1, n - a + extra); lo, hi = float(l.min()), float(h.max()); p = (hi - lo) * .08; ax.set_ylim(lo - p, hi + p)
    ax.ticklabel_format(axis="y", useOffset=False); ax.grid(alpha=.2); ax.tick_params(axis="y", labelsize=8)


def head(fig, ctx, i, item, ans, T, reason, sub=""):
    x = ctx.X.loc[i]; sg = ctx.sg(i)
    E, stop, tp = (float(x[k]) for k in ("入る値段", "損切り", "利確"))
    fig.text(.01, .975, f"DV {item} = {ans}   {i}  {ctx.side[i]}  入る {jy(x['入る時刻_utc'])}(日本時間) {E:.3f}   {PG.headline(sg, E, stop, tp)}", fontsize=13)
    fig.text(.01, .945, "根拠:" + reason, fontsize=12.5, color="#1b5e20" if ans == "○" else "#c62828" if ans == "×" else "#6d4c41")
    fig.text(.01, .918, "実験・観測専用・入ってよいではない。足は時刻 " + jy(T) + " までに閉じた物だけ。" + sub, fontsize=9.5, color="#555555")


CTX = []


def save(fig, item, i):
    from PIL import Image
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"DV_{item}_{i}.png"; v = 1
    while p.exists():
        v += 1; p = OUT / f"DV_{item}_{i}_v{v}.png"
    fig.savefig(p, dpi=85); plt.close(fig)
    if p.stat().st_size > 300_000: Image.open(p).convert("RGB").quantize(128).save(p, optimize=True)
    print(p.name, p.stat().st_size, flush=True)
    CTX[0].used.add(i)


def note(ax, k, y, text, up=True, col="#222222", dy=22):
    ax.annotate(text, (k, y), (0, dy if up else -dy), textcoords="offset points", ha="center", va="bottom" if up else "top", fontsize=9, color=col,
                arrowprops=dict(arrowstyle="->", color=col, lw=.9), zorder=6, bbox=dict(fc="white", ec=col, lw=.7, alpha=.9, pad=2))


def zigzag(ax, d, tf, a, n):
    """確定した山谷を時刻の順につないだ折れ線(同じ向きが続く時は先の方を残す)。-> (山の番号, 谷の番号)"""
    H, L = read.pivots(d, tf); w = read.WING[tf]; _o, h, l, _c = d.arr[tf]
    H = [j for j in sorted(H) if a <= j <= n - 1 - w]; L = [j for j in sorted(L) if a <= j <= n - 1 - w]
    seq = []
    for j, kind in sorted([(j, 1) for j in H] + [(j, -1) for j in L]):
        v = float(h[j] if kind > 0 else l[j])
        if seq and seq[-1][2] == kind:
            if kind * (v - seq[-1][1]) > 0: seq[-1] = (j, v, kind)
        else: seq.append((j, v, kind))
    ax.plot([j - a for j, _v, _k in seq], [v for _j, v, _k in seq], color="#444444", lw=1, zorder=3)
    for j, v, k in seq: ax.plot(j - a, v, "v" if k > 0 else "^", color="#444444", ms=4, zorder=3.1)
    ax._on = {j for j, _v, _k in seq}
    return H, L


def last_two(ax, d, tf, a, H, L):
    _o, h, l, _c = d.arr[tf]
    for P, arr, word, up in ((H[-2:], h, "山", True), (L[-2:], l, "谷", False)):
        for no, j in enumerate(P, 1):
            off = j not in ax._on
            if off: ax.plot(j - a, float(arr[j]), "o", mfc="white", mec="#e65100", ms=8, mew=1.8, zorder=5)
            note(ax, j - a, float(arr[j]), f"{word}{no} {float(arr[j]):.3f}" + ("\n○=折れ線に乗らない点" if off else ""), up, "#e65100" if off else "#1b5e20" if up else "#6a1b9a", 10 if no == 1 else 32)


# ---------------- K03 ----------------
def k03(ctx):
    ev = pd.read_csv(ROOT / "research_pdca/funda_data/data/k02_k03_events.csv", dtype=str)
    ev["t"] = pd.to_datetime(ev.event_utc)
    cols = rd("step_cx2b_cols.csv.gz").set_index("id")
    for i in ctx.pool(ctx.X.K03 == "×"):
        T = pd.Timestamp(ctx.X.loc[i]["入る時刻_utc"]); near = ev[(ev.t >= T - pd.Timedelta("60min")) & (ev.t <= T + pd.Timedelta("60min"))]
        if len(near) and not cols.K03_conf.get(i, ""): break
    d = ctx.d; Tn = NS(T); a, n = bars(d, "M5", Tn, 60)
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .08, .92, .79]); candles(ax, d, "M5", a, n, 8, extra=14)
    idx = lambda t: (NS(t) - d.end["M5"][n - 1]) / np.timedelta64(5, "m") + (n - 1 - a) + .5
    ax.axvspan(idx(T - pd.Timedelta("60min")), idx(T + pd.Timedelta("60min")), color="#ffcc80", alpha=.35, zorder=0)
    ax.axvline(idx(T), color="#000000", lw=1.2, ls="--"); ax.text(idx(T), ax.get_ylim()[0], " 入る時刻", fontsize=10, va="bottom")
    words = []
    for k, e in enumerate(near.itertuples()):
        m = int((e.t - T) / pd.Timedelta("1min")); w = f"{e.type} {jst(e.t)}(入る時刻の{abs(m)}分{'後' if m > 0 else '前'})"; words.append(w)
        ax.axvline(idx(e.t), color="#c62828", lw=2, zorder=1.5); ax.text(idx(e.t), ax.get_ylim()[1], w + " ", color="#c62828", fontsize=11, ha="right", va="top", rotation=90)
    head(fig, ctx, i, "K03", "×", Tn, "橙の帯(入る時刻の前後60分)の中に指標がある:" + "、".join(words), " 指標の時刻は前から分かる予定(予定表 k02_k03_events.csv)。")
    save(fig, "K03", i)


# ---------------- K08・K15 ----------------
def k08(ctx):
    BH = _load("dv_bh", "step_bh_table.py"); d = ctx.d
    for i in ctx.pool(ctx.X.K08 == "×", 1):
        if i.startswith("BL"): continue
        T = NS(ctx.X.loc[i]["入る時刻_utc"]); sg = ctx.sg(i); b = BH.bar_cols(d, T, sg)
        if b["K08_strict_fs"] == "×": break
    held = read.h4_held(d); view = {tf: int(read.view_series(d, tf, held if tf == "H4" else read.flow_series(d, tf))[0][d.n_at(tf, T) - 1]) for tf in ("W", "D", "H4", "H1")}
    if read.conflict_h4(d, T, dict(shape={tf: read.shape(d, T, tf) for tf in ("W", "D", "H4", "H1")}, flow_h4_held=int(held[0][d.n_at("H4", T) - 1]))): view["H4"] = 0
    shape = {tf: read.shape(d, T, tf) for tf in ("W", "D", "H4", "H1")}
    fig = plt.figure(figsize=(16, 10))
    for k, (tf, count) in enumerate((("W", 80), ("D", 110), ("H4", 120), ("H1", 140))):
        r, c = divmod(k, 2); ax = fig.add_axes([.05 + c * .485, .48 - r * .41, .44, .36]); a, n = bars(d, tf, T, count)
        candles(ax, d, tf, a, n, 5); H, L = zigzag(ax, d, tf, a, n); last_two(ax, d, tf, a, H, L)
        y0, y1 = ax.get_ylim(); ax.set_ylim(y0 - (y1 - y0) * .1, y1 + (y1 - y0) * .1)
        used = "判定に使う" if tf in ("D", "H4") else "判定に使わない(記録だけ)"
        ax.set_title(f"{TFJ[tf]}  流れ={UPDN[view[tf]]}  形={UPDN[shape[tf]]}  [{used}]", fontsize=11, color="#000000" if tf in ("D", "H4") else "#777777")
    rng = view["D"] == 0 or shape["D"] == 0
    bad = [f"{TFJ[tf]}の{w}が{UPDN[v[tf]]}" for tf in (("H4",) if rng else ("D", "H4")) for w, v in (("流れ", view), ("形", shape)) if v[tf] == -sg]
    if not bad: bad = [("4時間足の流れが" + UPDN[view["H4"]]) if rng else f"日足の流れ={UPDN[view['D']]}・4時間足の流れ={UPDN[view['H4']]}で、どちらも{ctx.side[i]}の向きでない"]
    head(fig, ctx, i, "K08", "×", T, f"{ctx.side[i]}に対して {'・'.join(bad)}" + ("(日足はレンジなので4時間足で見る)" if rng else "") + " → 上の足に逆らう")
    save(fig, "K08", i)


def k15(ctx):
    d = ctx.d; ba = pd.concat([rd(f"step_ba_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    for i in ctx.pool(ctx.X.K15 == "○", 2):
        if i.startswith("BL") or i not in ba.index: continue
        T = NS(ctx.X.loc[i]["入る時刻_utc"]); sg = ctx.sg(i); tf = ba.tf[i]; j = d.n_at(tf, T) - 1
        view = int(read.view_series(d, tf, read.h4_held(d) if tf == "H4" else read.flow_series(d, tf))[0][j]); shp = read.shape(d, T, tf)
        why = ctx.why.get((i, "K15"), "")
        label = {"W": "週", "D": "日", "H4": "4時間", "H1": "1時間", "M15": "15分", "M5": "5分"}[tf]
        if view == sg and shp == sg and f"{label}={UPDN[sg]}" in why: break
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .08, .92, .77]); a, n = bars(d, tf, T, 140)
    candles(ax, d, tf, a, n, 10); H, L = zigzag(ax, d, tf, a, n); last_two(ax, d, tf, a, H, L)
    y0, y1 = ax.get_ylim(); ax.set_ylim(y0 - (y1 - y0) * .12, y1 + (y1 - y0) * .12)
    _o, h, l, _c = d.arr[tf]; cmpw = lambda v, j: "切り上げ" if v[j[-1]] > v[j[-2]] else "切り下げ"
    head(fig, ctx, i, "K15", "○", T, f"場面の足({TFJ[tf]})の流れ={UPDN[view]}、形={UPDN[shp]}(山は{cmpw(h, H)}・谷は{cmpw(l, L)}) → {ctx.side[i]}と同じ向き", " 折れ線=確定した山谷。")
    ax.set_title(f"{TFJ[tf]}(判定に使う足)", fontsize=11)
    save(fig, "K15", i)


# ---------------- K17・K18 ----------------
def slant_pick(ctx, item, ans, add):
    d = ctx.d
    for i in ctx.pool(ctx.X[item] == ans, add):
        if i.startswith("BL") or i not in ctx.line_rows(): continue
        T = NS(ctx.X.loc[i]["入る時刻_utc"])
        try:
            y, e, word, tf = ctx.scene_line(i, T)
            if y.get("flat") or "N" not in e or not e["N"]: continue
            s, lines = I.owner_lines(d, tf, y["sg"] > 0, e["born"], e["N"])
        except (StopIteration, AssertionError, KeyError): continue
        a, _pa, b, sl, touches = e["ln"]
        if item == "K17":
            c1, c2, c3 = a == s, b - a >= 20, len(touches) >= 2
            if (c1 or b == s) and c2 and c3 and c1: return i, T, y, e, tf, s, lines
        elif lines:
            steep, outer = abs(sl) >= max(abs(q["slope"]) for q in lines) - 1e-12, a == s
            text = I.k18(y)
            if (steep or outer) == (ans == "○") and text[1] in ctx.why.get((i, "K18"), ""): return i, T, y, e, tf, s, lines
    raise AssertionError(item)


def slant_fig(ctx, item, ans, add):
    d = ctx.d; i, T, y, e, tf, s, lines = slant_pick(ctx, item, ans, add)
    a, pa, b, sl, touches = e["ln"]; up = y["sg"] > 0; _o, h, l, _c = d.arr[tf]; px = h if up else l; born = e["born"]; N = e["N"]
    n = d.n_at(tf, T); start = max(min(born - N, a) - 8, 0)
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .08, .92, .77]); candles(ax, d, tf, start, n, 10, extra=2)
    val = lambda j: pa + sl * (j - a)
    ax.axvspan(born - N - start - .5, born - start - .5, color="#eeeeee", zorder=0)
    ax.plot([a - start, n - 1 - start], [val(a), val(n - 1)], color="#000000", lw=2.2, zorder=4)
    mine = (min(a, b), max(a, b))
    if item == "K18":
        for q in lines:
            if (q["a"], q["b"]) == mine: continue
            y0 = float(px[q["a"]]); ax.plot([q["a"] - start, q["b"] - start], [y0, y0 + (1 if up else -1) * q["slope"] * (q["b"] - q["a"])], color="#999999", lw=.9, alpha=.7, zorder=3)
    lo, hi = ax.get_ylim(); ax.set_ylim(lo - (hi - lo) * .08, hi + (hi - lo) * .14)
    note(ax, a - start, float(px[a]), "始まり", up, "#000000"); note(ax, b - start, float(px[b]), "2つ目の端", up, "#000000")
    for no, j in enumerate([j for j in touches if j not in (a, b)], 1): note(ax, j - start, float(px[j]), f"触れ{no}", up, "#1565c0", 40)
    if s != a and s != b: note(ax, s - start, float(px[s]), "窓の一番外", up, "#c62828", 40)
    return fig, ax, i, T, e, tf, s, lines


def k17(ctx):
    fig, ax, i, T, e, tf, s, _lines = slant_fig(ctx, "K17", "○", 3)
    a, _p, b, _sl, touches = e["ln"]; mid = len([j for j in touches if j not in (a, b)])
    ax.set_title(f"{TFJ[tf]}  灰色の地=線を引く窓({e['N']}本)。黒=場面の線(線は{'山' if ctx.sg(i) > 0 else '谷'}を結ぶ)", fontsize=11)
    kind = "山" if ctx.sg(i) > 0 else "谷"; v = float(ctx.d.arr[tf][1 if ctx.sg(i) > 0 else 2][a])
    head(fig, ctx, i, "K17", "○", T, f"始まり {v:.3f}=窓の一番外の{kind}、両端の間 {b - a}本(20本以上)、間の触れ {len(touches)}回(2回以上)")
    save(fig, "K17", i)


def k18(ctx, ans="×"):
    fig, ax, i, T, e, tf, s, lines = slant_fig(ctx, "K18", ans, 4)
    a, _p, b, sl, _t = e["ln"]; top = max(abs(q["slope"]) for q in lines)
    others = [q for q in lines if (q["a"], q["b"]) != (min(a, b), max(a, b))]
    if ans == "○":
        kind = "山" if ctx.sg(i) > 0 else "谷"; steep = abs(sl) >= top - 1e-12; outer = a == I.owner_lines(ctx.d, tf, ctx.sg(i) > 0, e["born"], e["N"])[0]
        why = [f"一番急({abs(sl) * 100:.2f}pips/本。別の候補 {len(others)}本はこれ以下)"] if steep else []
        if outer: why.append(f"窓の一番外の{kind}から始まる")
        ax.set_title(f"{TFJ[tf]}  灰色の地=窓({e['N']}本)。黒=場面の線({kind}を結ぶ)。薄い灰色=同じ窓で決まりに合う別の線 {len(others)}本(重なる線あり)", fontsize=11)
        head(fig, ctx, i, "K18", "○", T, "場面の線は" + "、".join(why))
        save(fig, "K18", i); return
    q = max(others, key=lambda q: abs(q["slope"])); assert abs(abs(q["slope"]) - top) < 1e-12
    up = ctx.sg(i) > 0; kind = "山" if up else "谷"; px = ctx.d.arr[tf][1 if up else 2]; n = ctx.d.n_at(tf, T); start = max(min(e["born"] - e["N"], a) - 8, 0)
    y0 = float(px[q["a"]]); sl_px = (1 if up else -1) * q["slope"]
    ax.plot([q["a"] - start, q["b"] - start], [y0, y0 + sl_px * (q["b"] - q["a"])], color="#c62828", lw=1.6, ls="--", zorder=4.5)
    note(ax, q["a"] - start, y0, f"一番急な候補 {top * 100:.2f}pips/本", up, "#c62828", 40)
    _s = I.owner_lines(ctx.d, tf, up, e["born"], e["N"])[0]
    ax.set_title(f"{TFJ[tf]}  灰色の地=窓({e['N']}本)。黒=場面の線({kind}を結ぶ)。赤点線と薄い灰色=同じ窓で決まりに合う別の線(落とした候補 {len(others)}本。重なる線あり)", fontsize=11)
    tail = f"一番外の{kind}は{'2つ目の端で、始まりではない' if _s == b else '始まりではない'}"
    head(fig, ctx, i, "K18", "×", T, f"場面の線は一番急でなく({abs(sl) * 100:.2f}pips/本、一番急な候補 {top * 100:.2f})、{tail}")
    save(fig, "K18", i)


# ---------------- K28(三角・まだ) ----------------
def k28(ctx):
    DB = _load("dv_db", "step_db_tri.py"); Y = rd("step_bl_tri.csv.gz").set_index("id", drop=False)
    b2 = rd("step_bn_items2.csv.gz").set_index("id"); d = ctx.d
    for i in ctx.pool((ctx.X.K28 == "まだ") & (ctx.X["形"] == "c"), 5):
        m = re.search(r"外へ出た足([\d\-T:]+)\).*?足\)([\d\-T:]+)の抜け幅([\d.]+)pips=5分ATRの([\d.]+)倍.*次の足はまだ", b2.K28_why[i])
        if m: break
    y = Y.loc[i]; U, Dn = DB.line(d, y, "upper"), DB.line(d, y, "lower")
    T = NS(ctx.X.loc[i]["入る時刻_utc"]); out, dec = NS(m[1]), NS(m[2]); sg = ctx.sg(i); ln = U if sg > 0 else Dn
    a5n = d.n_at("M5", T); a5 = max(a5n - 70, 0); fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .08, .92, .77])
    candles(ax, d, "M5", a5, a5n, 10, extra=12)
    e5 = d.end["M5"]
    for L, col in ((U, "#000000"), (Dn, "#000000")):
        xs = [k for k in range(a5, a5n) if int(np.searchsorted(d.end[y.tf], e5[k], "left")) >= L[0]]
        ax.plot([k - a5 for k in xs], [float(DB.at(L, int(np.searchsorted(d.end[y.tf], e5[k], "left")))) if hasattr(DB, "at") else float(read.v6h.at(L, int(np.searchsorted(d.end[y.tf], e5[k], "left")))) for k in xs], color=col, lw=1.3)
    j = int(np.searchsorted(e5, dec, "left")); lv = float(read.v6h.at(ln, int(np.searchsorted(d.end[y.tf], e5[j], "left")))); c = float(d.arr["M5"][3][j])
    ax.annotate("", (j - a5 + .6, c), (j - a5 + .6, lv), arrowprops=dict(arrowstyle="<->", color="#c62828", lw=1.4))
    note(ax, j - a5, c, f"抜けた足 {jst(dec)}\n幅 {m[3]}pips=5分ATRの{m[4]}倍(基準0.3)", sg > 0, "#c62828", 45)
    nx = j - a5 + 1
    ax.add_patch(plt.Rectangle((nx - .4, ax.get_ylim()[0]), .8, ax.get_ylim()[1] - ax.get_ylim()[0], fill=False, ls="--", ec="#6d4c41", lw=1.2))
    ax.text(nx + .8, c, "次の足はまだ閉じていない", fontsize=11, color="#6d4c41", va="center", ha="left", bbox=dict(fc="white", ec="#6d4c41", pad=2))
    ax.set_xlim(-1, a5n - a5 + 24); ax.set_title(f"5分足。黒=三角の上下の線({TFJ[y.tf]}で引いた物)", fontsize=11)
    head(fig, ctx, i, "K28", "まだ", T, f"抜けた足は線の外へ {m[3]}pips(0.3ATR以上)。「次の足も同じ向き」を見る足がまだ無い")
    save(fig, "K28", i)


# ---------------- K31 ----------------
def k31(ctx):
    B2 = _load("dv_bi2", "step_bi2_table.py"); d = ctx.d
    for i in ctx.pool(ctx.X.K31 == "×", 6):
        T = NS(ctx.X.loc[i]["入る時刻_utc"]); sg = ctx.sg(i); why = ctx.why.get((i, "K31"), "")
        m = re.search(r"'k31C_depth_fix': '([\d.]+)'", why)
        if not m or i.startswith("BL"): continue
        w = read.wave_big(d, "H4", T)
        if not (w["dir"] != 0 and w["ok"]): continue
        start = B2.k31(d, T, sg, f"{w['depth']:.3f}")["k31C_start_px"]
        dep = float(m[1])
        if start != "" and w["dir"] == sg and dep > 0 and (dep < .5 or dep > .618): break
    start = float(start); end = float(w["end_px"]); st = w["dir"]
    n = d.n_at("H4", T); _o, h, l, _c = d.arr["H4"]; far, near = (h, l) if st > 0 else (l, h)
    lo_i = max(n - 320, 0)
    hit = lambda arr, v: [k for k in range(lo_i, n) if abs(float(arr[k]) - v) < 6e-4]
    ke = (hit(far, end) or [n - 1])[-1]; cand = [k for k in hit(near, start) if k <= ke]
    ks = cand[-1] if cand else int(lo_i + np.argmin(np.abs(near[lo_i:ke + 1] - start)))
    a = max(min(ks - 15, n - 90), 0)
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .08, .92, .77]); candles(ax, d, "H4", a, n, 10, extra=12)
    p50, p618 = end - .5 * (end - start), end - .618 * (end - start)
    ax.axhspan(min(p50, p618), max(p50, p618), color="#fdd835", alpha=.45, zorder=0)
    y0, y1 = ax.get_ylim(); ax.set_ylim(min(y0, min(p50, p618, start) - .1), max(y1, max(p50, p618, start) + .1))
    ax.plot([ks - a, ke - a], [start, end], color="#000000", lw=2, zorder=4)
    note(ax, ks - a, start, f"脚の始まり {start:.3f}", st < 0, "#000000"); note(ax, ke - a, end, f"脚の先 {end:.3f}", st > 0, "#000000")
    for v, word in ((p50, "50%"), (p618, "61.8%")): ax.text(n - a + .5, v, f"{word} {v:.3f}", fontsize=10, va="center", color="#8d6e00")
    pb = end - dep * (end - start)
    ax.axhline(pb, color="#c62828", ls="--", lw=1.2); ax.text(n - a + 29.5, pb, f"戻りの一番深い所 {pb:.3f}({dep * 100:.1f}%)", ha="right", fontsize=10, va="bottom", color="#c62828")
    ax.set_xlim(-1, n - a + 30); ax.set_title("4時間足。黒=直近の脚、黄=50〜61.8%の戻りの帯、赤点線=脚の先からの戻りの一番深い値段", fontsize=11)
    head(fig, ctx, i, "K31", "×", T, f"戻りは {dep * 100:.1f}% で、{'50% の帯に届いていない' if dep < .5 else '61.8% を超えて帯より深い'}")
    save(fig, "K31", i)


# ---------------- K36 ----------------
def k36_stops(rp):
    v = rp["v6"]
    if v["bi"] is None or v["stops"] != len(rp["stops_i"]) or any(k >= v["bi"] for k in rp["stops_i"]) or len(rp["stops_i"]) < 2: return None
    return [int(k) for k in rp["stops_i"]]


def k36(ctx, ans="まだ"):
    K = _load("dv_k36", "step_cx2_k36.py"); d = ctx.d; tab = rd("step_cx2_k36.csv.gz").set_index("id")
    for i in ctx.pool(ctx.X.K36 == ans, 7):
        T = NS(ctx.X.loc[i]["入る時刻_utc"]); sg = ctx.sg(i)
        if i.startswith("BL") or tab.K36_kept[i] != ans or tab.reason[i]: continue
        o = K.kept(d, T, sg); rp = o["rp"]
        if not rp: continue
        stops = k36_stops(rp); v = rp["v6"]; kr = v["kr"]; n = d.n_at("H1", T)
        if stops and (kr is not None) == (ans == "○") and v["bi"] < n and n - stops[-min(len(stops), 3)] <= 200 and (kr is None or v["bi"] < kr < n): break
    shown = stops[-3:]; bi = v["bi"]; lo, hi = rp["lo"], rp["hi"]; res = sg > 0
    a = max(min(shown[0] - 20, n - 120), 0)
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .08, .92, .76]); candles(ax, d, "H1", a, n, 10, extra=14)
    ax.axhspan(lo, hi, color="#90caf9", alpha=.4, zorder=0); ax.text(n - a + .3, (lo + hi) / 2, f"帯 {lo:.3f}〜{hi:.3f}", fontsize=10, va="center", color="#1565c0")
    y0, y1 = ax.get_ylim(); ax.set_ylim(y0 - (y1 - y0) * .22, y1 + (y1 - y0) * .25)
    _o, h, l, _c = d.arr["H1"]; P = h if res else l
    ev = [(k, f"{'①②③'[no]}抑えられた {float(P[k]):.3f}\n{jst(d.end['H1'][k])}", "#1565c0") for no, k in enumerate(shown)] + [(bi, f"強く抜けた\n{jst(v['brk_t'])}", "#c62828")]
    for no, (k, t, col) in enumerate(sorted(ev)):
        ax.annotate(t, (k - a, float(P[k])), (.16 + .21 * no, .93 if res else .07), textcoords="axes fraction", ha="center", va="center", fontsize=9, color=col, zorder=6,
                    arrowprops=dict(arrowstyle="->", color=col, lw=.8), bbox=dict(fc="white", ec=col, lw=.7, pad=2))
    if kr is None:
        ax.text(n - a + .3, ax.get_ylim()[0] + (ax.get_ylim()[1] - ax.get_ylim()[0]) * (.2 if res else .8), "反対の役割で\n働いた所はまだ無い\n(戻って止まっていない)", fontsize=11, color="#6d4c41", bbox=dict(fc="white", ec="#6d4c41", pad=3))
    else: note(ax, kr - a, float((l if res else h)[kr]), f"戻って{'支え' if res else '抑え'}になった\n{jst(d.end['H1'][kr])}", not res, "#2e7d32", 40)
    ax.set_xlim(-1, n - a + 28); ax.set_title(f"1時間足。青の帯=前に{'上値' if res else '下値'}を抑えていた所(帯を作った足は{TFJ[rp['tf']]})", fontsize=11)
    reason = (f"2度以上抑えられて強く抜けた後、帯に戻って{'支え' if res else '抑え'}になった" if ans == "○"
              else f"2度以上抑えられて強く抜けたが、抜けた後に帯へ戻って{'支え' if res else '抑え'}になった形はまだ無い")
    head(fig, ctx, i, "K36", ans, T, reason)
    p1, p2 = float(P[stops[-2]]), float(P[stops[-1]])
    fig.text(.01, .892, f"帯の幅 {100 * (hi - lo):.1f}pips=1時間足の普段の値幅(ATR)の {(hi - lo) / v['atr1']:.2f}本分。抑えられた直近2点 {p1:.3f} と {p2:.3f} の差 {100 * abs(p2 - p1):.1f}pips(抑えた回数 {len(stops)})", fontsize=11)
    save(fig, "K36", i)


# ---------------- K41 ----------------
def k41(ctx, ans="○"):
    d = ctx.d
    cand = read.v5.items.candle
    o_, h_, l_, c_ = d.arr["M5"]; atr = d.X["atr"]["M5"]; off = len(o_) - len(atr)
    names = dict(ctx.X.K41_name)
    for i in ctx.pool(ctx.X.K41 == ans, 8):
        T = NS(ctx.X.loc[i]["入る時刻_utc"]); sg = ctx.sg(i); want = [w for w in re.split(r"[・,、/ ]+", names.get(i, "")) if w]
        if not want or i.startswith("BL"): continue
        n = d.n_at("M5", T); a = n - 40
        F = pd.DataFrame(dict(o=o_[a:n], h=h_[a:n], l=l_[a:n], c=c_[a:n], t=d.end["M5"][a:n]))
        got = [(a + k, cand(F, k, np.asarray(atr[a - off:n - off], float))) for k in range(40 - 5, 40)]
        if not all(any(w in q["names"] for _j, q in got) for w in want): continue
        side = lambda q, x: q["pin"] if "ピンバー" in x else q["engulf"] if "包み" in x else 1 if x.startswith(("陽", "大陽")) else -1 if x.startswith(("陰", "大陰")) else 0
        same = [(j, q) for j, q in got if any(side(q, x) == sg for x in q["names"])]
        anti = [(j, q) for j, q in got if any(side(q, x) == -sg for x in q["names"])]
        if (ans == "○" and same) or (ans == "×" and anti and not same): break
    j, q = (same if ans == "○" else anti)[-1]; a = max(n - 45, 0)
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .08, .6, .77]); candles(ax, d, "M5", a, n, 6, extra=1)
    k = j - a; ax.axvspan(k - .6, k + .6, color="#fdd835", alpha=.4, zorder=0)
    ax.axvspan(n - a - 5.5, n - a - .5, fill=False, ls=":", ec="#555555")
    y0, y1 = ax.get_ylim(); ax.set_ylim(y0 - (y1 - y0) * .1, y1 + (y1 - y0) * .3)
    nm = "・".join(q["names"]); note(ax, k, float(h_[j]), nm, True, "#000000", 85)
    ax.set_title("5分足(黄=名前の付いた足。点線の枠=入る前の5本)", fontsize=11)
    z = fig.add_axes([.72, .25, .1, .55]); candles(z, d, "M5", j - 1, j + 1, 2); z.set_title("前の足・名前の足(拡大)", fontsize=10); z.set_xticks([0, 1]); z.set_xticklabels(["前", "この足"])
    A1 = float(atr[j - off]); body = abs(c_[j] - o_[j]); uw = h_[j] - max(o_[j], c_[j]); lw = min(o_[j], c_[j]) - l_[j]; pb = abs(c_[j - 1] - o_[j - 1])
    rule = []
    for w in q["names"]:
        if "ピンバー" in w: rule.append(f"{w}:ヒゲがATRの0.5倍以上・実体の2倍以上・逆のヒゲの2倍以上、足の長さがATRの0.5倍以上")
        elif "包み足" in w: rule.append(f"{w}:前の足と反対の色で、実体が前の実体を包み、前より大きく、ATRの0.5倍以上")
        elif w == "はらみ足": rule.append(f"{w}:高値・安値が前の足の実体の中")
        elif w in ("大陽線", "大陰線"): rule.append(f"{w}:実体がATRの2倍以上")
        elif "確認サイズ" in w: rule.append(f"{w}:実体がATRの1倍以上")
        else: rule.append(f"{w}:ヒゲが実体より長く、ATRの0.5倍以上")
    text = (f"この足({jst(d.end['M5'][j])})の数\n  ATR(5分) {A1 * 100:.1f} pips\n  実体 {body * 100:.1f} pips = {body / A1:.2f}倍\n  上ヒゲ {uw * 100:.1f} pips = {uw / A1:.2f}倍\n"
            f"  下ヒゲ {lw * 100:.1f} pips = {lw / A1:.2f}倍\n  前の足の実体 {pb * 100:.1f} pips")
    fig.text(.84, .78, text, fontsize=10.5, va="top")
    import textwrap
    every = "、".join(f"{jst(d.end['M5'][m_])[6:]}={'・'.join(r['names'])}" for m_, r in got if r["names"])
    fig.text(.68, .2, "\n".join(textwrap.fill(t, 36) for t in rule + ["5本の中の名前:" + every]), fontsize=10, va="top")
    if ans == "○": reason = f"入る前の5本に「{nm}」の足がある({ctx.side[i]}と同じ向き)"
    else: reason = f"入る前の5本の名前に {ctx.side[i]}と同じ向きの物が無い(逆向きの「{nm}」などだけ)"
    head(fig, ctx, i, "K41", ans, T, reason)
    save(fig, "K41", i)


# ---------------- K54 ----------------
def k54(ctx):
    d = ctx.d; S = rd("step_cv_stops.csv.gz").set_index("id")
    for i in ctx.pool(ctx.X.K54 == "○", 9):
        if i.startswith("BL") or i not in S.index or not S.stop_s6[i]: continue
        x = ctx.X.loc[i]
        if abs(float(S.stop_s6[i]) - float(x["損切り"])) < 1e-6: break
    x = ctx.X.loc[i]; T = NS(x["入る時刻_utc"]); sg = ctx.sg(i); E, stop, tp = (float(x[k]) for k in ("入る値段", "損切り", "利確"))
    sw = float(S.swing_px[i]); st = NS(S.swing_t[i]); n = d.n_at("M5", T); j = int(np.searchsorted(d.end["M5"], st, "left"))
    a = max(min(j - 12, n - 50), 0); atr = d.X["atr"]["M5"]; A1 = float(atr[n - 1 - (len(d.arr["M5"][0]) - len(atr))])
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([.05, .08, .92, .77]); candles(ax, d, "M5", a, n, 10, extra=16)
    y0, y1 = ax.get_ylim(); ax.set_ylim(min(y0, stop - .05) - (y1 - y0) * .22, max(y1, E + .05))
    for v, word, col, ls in ((E, PG.entry_label(sg, E, stop, tp), "#1b5e20", "--"), (stop, "損切り", "#c62828", "-.")):
        ax.axhline(v, color=col, ls=ls, lw=1.2); ax.text(n - a + .5, v, f"{word} {v:.3f}", color=col, fontsize=11, va="bottom")
    note(ax, j - a, sw, f"根拠の{'谷' if sg > 0 else '山'} {sw:.3f}\n{jst(st)}(ここを割ると形が崩れる)", sg < 0, "#6a1b9a", 40)
    dist = sg * (E - stop)
    ax.annotate("", (n - a + 10, E), (n - a + 10, stop), arrowprops=dict(arrowstyle="<->", color="#000000", lw=1.3))
    ax.text(n - a + 10.6, (E + stop) / 2, f"{dist * 100:.1f}pips\n= ATRの{dist / A1:.2f}倍", fontsize=11, va="center")
    ax.set_xlim(-1, n - a + 20); ax.set_title(f"5分足。損切りは {'谷の1pip下' if sg > 0 else '山の1pip上'}(倍率や固定幅で置いていない)", fontsize=11)
    head(fig, ctx, i, "K54", "○", T, f"損切り {stop:.3f} = 直近の{'谷' if sg > 0 else '山'} {sw:.3f} の 1pip {'下' if sg > 0 else '上'}。幅はその結果 ATR の {dist / A1:.2f}倍")
    save(fig, "K54", i)


FUN = dict(K03=k03, K08=k08, K15=k15, K17=k17, K18=k18, K28=k28, K31=k31, K36=k36, K41=k41, K54=k54)

if __name__ == "__main__":
    ctx = Ctx()
    for a in sys.argv[1:]:
        a, _, ctx.force = a.partition("@")                       # 項目:答え@場面 = 同じ場面の描き直し(新しい名前になる)
        item, _, ans = a.partition(":")
        FUN[item](ctx, ans) if ans else FUN[item](ctx)
