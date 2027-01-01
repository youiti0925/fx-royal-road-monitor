"""実験。観測専用 / READY通知不可 / 売買未使用。手順BN の絵 8 枚(入る時刻までに終わった足だけ)。見出しは scripts/picture_gate.py。
python -B step_bn_pics.py [番号 ...]"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


E = _load("v7bnpe", HERE / "code/step_bn_events.py")
T, A, A3, M, np, pd, TAB = E.T, E.A, E.A3, E.M, E.np, E.pd, E.TAB
picture_gate = _load("picture_gate_bn", HERE.parents[1] / "scripts/picture_gate.py")
PB = _load("v7bnbl_pics", HERE / "code/step_bl_pics.py")
plt, candles, jst = PB.plt, PB.candles, PB.jst
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bn"
USED = TAB / "step_bn_used_for_pics.csv"
SEED = 20270113
TITLE = "実験・観測専用・入ってよいではない"


def pick():
    rs = np.random.RandomState(SEED); N = E.read_tab("step_bn_names.csv.gz"); R = E.read_tab("step_bl_tri.csv.gz"); U = E.read_tab("step_bn_events.csv.gz")
    ok = R[(R.c_break_key_first == R.id) & (R.c_status == "抜けた") & (R.c_stop_ok == "置ける") & (R.c_t10_px != "")]
    N = N[N.id.isin(ok.id)]; got = []
    for name, name_b in (("上昇三角", "上昇くさび"), ("下降三角", "下降くさび"), ("上昇三角", "対称三角")):
        q = N[(N["name"] == name) & (N.name_b == name_b)]; got.append(("name", q.id.iloc[rs.randint(len(q))]))
    U["n"] = U.event_n.astype(int); G = U[U.n > 1].groupby("event_id")
    mixed = [k for k, g in G if set(g.src) == {"行", "三角"} and g.t.nunique() > 1]
    rows = [k for k, g in G if set(g.src) == {"行"} and g.line_key.nunique() > 1 and len(g) == 2]
    big = G.size().idxmax()
    got += [("event", mixed[rs.randint(len(mixed))]), ("event", rows[rs.randint(len(rows))]), ("event", big)]
    q = N[N.name_b == "対称三角"]; got.append(("items", q.id.iloc[rs.randint(len(q))]))
    q = N[N.name_b.str.contains("くさび")]; got.append(("items", q.id.iloc[rs.randint(len(q))]))
    P = pd.DataFrame([dict(no=f"BN_{i:02d}", kind=k, key=v) for i, (k, v) in enumerate(got, 1)])
    USED.write_text(f"# 手順BN の絵。乱数の種 {SEED}(6枚目だけは一番行の多い組)。選ぶのに入った後の事は使っていない。\n"); P.to_csv(USED, mode="a", index=False); print(P.to_string(index=False))


class Ctx:
    def __init__(self):
        self.m1, c, self.d = A.load()
        self.R = E.read_tab("step_bl_tri.csv.gz").set_index("id", drop=False); self.N = E.read_tab("step_bn_names.csv.gz").set_index("id")
        self.U = E.read_tab("step_bn_events.csv.gz").set_index("id", drop=False)
        self.U.index.name = None
        tris = T.merged(); self.order = sorted(tris.items(), key=lambda kv: (self.d.end[kv[0][0]][kv[1]["n_found"] - 1], kv[0]))
        self.pre = E.read_tab("step_bj_pre.csv.gz").set_index("id"); self.t10 = E.read_tab("step_ba5_t10.csv.gz").set_index("id")
        self.src = {n: A3.A.source(n) for n in A.NAMES}; self.B3 = {n: A3._tables("step_ba3", n) for n in A.NAMES}

    def member(self, i):
        """1行または三角の抜け -> 線(足の番号から値段を出す関数)・入る値段・損切り・利確(全部、入る前に分かる物)"""
        d = self.d; u = self.U.loc[i]
        o = dict(id=i, u=u, sg=1 if u.side == "買い" else -1, t=np.datetime64(u.t, "ns"), brk=np.datetime64(u.brk_t, "ns"), a_t=np.datetime64(u.a_t, "ns"))
        if u.src == "三角":
            y = self.R.loc[i]; g = self.order[int(i[2:]) - 1][1]; ln = g["U"] if o["sg"] > 0 else g["Dn"]; tf = g["tf"]
            o.update(tf=tf, ln=ln, fn=lambda t, tf=tf, ln=ln: ln[1] + ln[3] * (self.idx(tf, t) - ln[0]), E=float(y.c_entry_px),
                     stop=float(y.c_stop_px) if y.c_stop_ok == "置ける" else None, tp=float(y.c_t10_px) if y.c_t10_px else None, label=f"{i} 三角の抜け {tf}")
        else:
            name = next(n for n in A.NAMES if i in set(self.src[n][0].id)); X, G = self.src[name]
            x = next(X[X.id == i].itertuples(index=False))
            r = next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
            f5 = A3.line_fn(d, o["t"], r, o["sg"]); e5 = d.end["M5"]
            b = self.B3[name][i]; t10 = self.t10.t10_px[i]; e0 = self.pre.e0_px[i]
            o.update(tf=r.tf, fn=lambda t, f5=f5: float(f5(min(int(np.searchsorted(e5, t, "left")), len(e5) - 1))), E=float(e0) if e0 else None,
                     stop=float(b["s6_px"]) if b["s6_ok"] == "置ける" else None, tp=float(t10) if t10 else None,
                     label=f"{i} {r.tf} {'斜め' if r.type == '1' else '首' if r.type in '23' else '水平'}の線")
        return o

    def idx(self, tf, t):
        e = self.d.end[tf]
        if t <= e[-1]: return int(np.searchsorted(e, t, "left"))
        return len(e) - 1 + float((t - e[-1]) / np.timedelta64(T.TFMIN.get(tf, 60), "m"))


def verdict(o):
    if o["E"] is None or o["stop"] is None: return "損切りが置けない(入らない)", "#555", "入らない"
    if o["tp"] is None: return "利確の目標が無い(入らない)", "#555", "入らない"
    s = 1 if o["sg"] > 0 else -1
    if s * (o["E"] - o["stop"]) <= 0: return "損切りが置けない(入らない)", "#555", "入らない"
    h = picture_gate.headline(s, o["E"], o["stop"], o["tp"])
    return h, "#c00" if h.startswith("見送り") else "#0a6", picture_gate.entry_label(s, o["E"], o["stop"], o["tp"])


def axes_bars(ax, d, tf, t_end, t_left, most=230):
    e = d.end[tf]; O, H, L, C = d.arr[tf]
    b = int(np.searchsorted(e, t_end, "right")); a = max(0, int(np.searchsorted(e, t_left, "left")) - 12); a = max(a, b - most)
    candles(ax, O[a:b], H[a:b], L[a:b], C[a:b]); n = b - a
    ax.set_xlim(-1, n + max(10, n // 8)); step = max(1, n // 10)
    mins = dict(M5=5, M15=15, H1=60, H4=240)[tf]
    ax.set_xticks(range(0, n, step)); ax.set_xticklabels([jst(e[a + i] - np.timedelta64(mins, "m")) for i in range(0, n, step)], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    return a, b, float(L[a:b].min()), float(H[a:b].max())


def hline(ax, v, name, col, ls, ylo, yhi, x=-.5):
    if ylo <= v <= yhi: ax.axhline(v, color=col, lw=1.1, ls=ls); ax.text(x, v, f"{name} {v:.3f}", color=col, fontsize=10, va="bottom")
    else: ax.text(.005, .97 if v > yhi else .03, f"{name} {v:.3f}(枠の{'上' if v > yhi else '下'}の外)", transform=ax.transAxes, color=col, fontsize=10)


def limits(lo, hi, stop, tp, extra=()):
    lo, hi = min([lo] + list(extra)), max([hi] + list(extra)); span = hi - lo
    ylo, yhi = lo - .1 * span, hi + .1 * span
    for v in (stop, tp):
        if v is not None and v - yhi < .4 * span and ylo - v < .4 * span: ylo, yhi = min(ylo, v - .05 * span), max(yhi, v + .05 * span)
    return ylo, yhi


def triangle_panel(x, ax, i, band):
    d = x.d; o = x.member(i); y = x.R.loc[i]; g = x.order[int(i[2:]) - 1][1]; tf = g["tf"]; e = d.end[tf]
    Te = o["t"]; left = min(np.datetime64(y.upper_a_t, "ns"), np.datetime64(y.lower_a_t, "ns"))
    a, b, lo, hi = axes_bars(ax, d, tf, Te, left)
    xs = np.arange(a, b + max(4, (b - a) // 20))
    for ln, k, col, name in ((g["U"], "upper", "#b8860b", "上の線"), (g["Dn"], "lower", "#6a3d9a", "下の線")):
        s = xs[xs >= ln[0]]; ax.plot(s - a, ln[1] + ln[3] * (s - ln[0]), color=col, lw=1.6); ax.text(s[-1] - a + .5, ln[1] + ln[3] * (s[-1] - ln[0]), name, color=col, fontsize=10)
        pts = []
        for key in ("a", "b"):
            t = np.datetime64(y[f"{k}_{key}_t"], "ns"); px = float(y[f"{k}_{key}_px"]); pos = int(np.searchsorted(e[a:b], t, "left")); pts.append((pos, px))
            ax.plot(pos, px, "o", mfc="none", mec=col, ms=10, mew=1.6)
        if band:
            lim = float(band) / 100; (p0, v0), (p1, v1) = pts
            ax.fill_between([p0, p1], v0 - lim, v0 + lim, color=col, alpha=.18, lw=0)
    ylo, yhi = limits(lo, hi, o["stop"], o["tp"], [o["E"]]); ax.set_ylim(ylo, yhi)
    if o["stop"] is not None: hline(ax, o["stop"], "損切り s6", "#d00", "--", ylo, yhi)
    if o["tp"] is not None: hline(ax, o["tp"], "利確 t10", "#086", ":", ylo, yhi)
    mark(ax, b - a, o, verdict(o)[2])
    return o, tf


def mark(ax, pos, o, label, y=None, col="#1a4fd0"):
    ax.plot(pos, o["E"], "^" if o["sg"] > 0 else "v", color=col, ms=9, mfc="none", mew=1.7)
    ax.annotate(f"{o['id']} {'買い' if o['sg'] > 0 else '売り'} {label} {o['E']:.3f}", (pos, o["E"]), xytext=(.3 if o["id"] == "BL0010" else .6, y if y is not None else (.07 if o["sg"] > 0 else .93)), textcoords="axes fraction",
                fontsize=10.5, color=col, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=col), arrowprops=dict(arrowstyle="->", color=col, lw=.8))


def save(fig, no):
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{no}.png"; fig.savefig(p, dpi=75); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(128).save(p, optimize=True)
    assert p.stat().st_size <= 300_000; print(p.name, p.stat().st_size)


def draw_name(x, no, i):
    n = x.N.loc[i]; y = x.R.loc[i]; fig = plt.figure(figsize=(16, 9))
    fig.text(.006, .99, f"{TITLE}   {no}  {i}  {n.tf}  今の名前 {n['name']} → name_b {n.name_b}   見つけた {jst(y.found_t, '%Y-%m-%d %H:%M')}(日本時間)", fontsize=13, va="top")
    fig.text(.006, .955, f"上の線の2点の差 {n.upper_diff_pips}pips({n.upper_dir}) / 下の線の2点の差 {n.lower_diff_pips}pips({n.lower_dir}) / 平らは差が {n.flat_limit_pips}pips 以内(ATR×0.25。AIの仮)。色の帯=1点目の値段±その幅", fontsize=11.5, va="top")
    ax = fig.add_axes([.06, .07, .87, .81]); o, tf = triangle_panel(x, ax, i, n.flat_limit_pips)
    h, col, _ = verdict(o); fig.text(.006, .922, f"終値で抜けた次の足・損切り s6・利確 t10: {h}", fontsize=12, color=col, va="top")
    ax.text(0, 1.006, f"{'15分足' if tf == 'M15' else '5分足'}(入る時刻までに終わった足)。○=線を作った2点", transform=ax.transAxes, fontsize=10); save(fig, no)


def draw_event(x, no, ev):
    U = x.U[x.U.event_id == ev].sort_values(["t", "id"]); ms = [x.member(i) for i in U.id]; d = x.d
    main = next(o for o in ms if o["u"].event_main == "○"); last = max(o["t"] for o in ms)
    fig = plt.figure(figsize=(18, 11))
    fig.text(.006, .993, f"{TITLE}   {no}  まとめた同じ抜け {ev}({len(ms)}行・同じ向き・30分以内・線の値段の差が帯の中。AIの仮)  主の行={main['id']}   {jst(last, '%Y-%m-%d %H:%M')}(日本時間)まで", fontsize=13, va="top")
    cols = ["#b8860b", "#6a3d9a", "#0077aa", "#c000c0", "#8b4513", "#444"]
    for k, o in enumerate(ms):
        u = o["u"]; h = verdict(o)[0]
        fig.text(.006, .965 - .021 * k, f"{'★主 ' if o is main else '　　 '}{o['label']}: 抜けた {jst(o['brk'])} / 入る時刻 {jst(o['t'])} / 線の値段 {float(u.line_px):.3f} / 持っている間 {u.held_same_side} / {h}", fontsize=11, color=cols[k % 6], va="top")
    top = .965 - .021 * len(ms) - .03
    ax = fig.add_axes([.05, .06, .87, top - .06])
    a, b, lo, hi = axes_bars(ax, d, "M5", last, min(min(o["brk"] for o in ms) - np.timedelta64(4, "h"), last - np.timedelta64(8, "h")), most=150)
    e5 = d.end["M5"]
    for k, o in enumerate(ms):
        start = max(a, int(np.searchsorted(e5, o["a_t"], "left"))); s = np.arange(start, b)
        ax.plot(s - a, [o["fn"](e5[j]) for j in s], color=cols[k % 6], lw=2.0 if o is main else 1.2, ls="-" if o is main else (0, (6, 3)))
        ax.text(b - a + 1 + 6 * (k % 3), o["fn"](e5[b - 1]), o["id"], color=cols[k % 6], fontsize=10, va="center")
        pos = int(np.searchsorted(e5[a:b], o["brk"], "left"))
        if 0 <= pos < b - a: ax.plot(pos, float(d.arr["M5"][3][a + pos]), "x", color=cols[k % 6], ms=10, mew=2)
    ylo, yhi = limits(lo, hi, main["stop"], main["tp"], [o["E"] for o in ms if o["E"] is not None]); ax.set_ylim(ylo, yhi)
    if main["stop"] is not None: hline(ax, main["stop"], "主の損切り s6", "#d00", "--", ylo, yhi)
    if main["tp"] is not None: hline(ax, main["tp"], "主の利確 t10", "#086", ":", ylo, yhi)
    for k, o in enumerate(ms):
        if o["E"] is None: continue
        ys = (.04 + .052 * k) if o["sg"] > 0 else (.96 - .052 * k)
        mark(ax, int(np.searchsorted(e5[a:b], o["t"], "right")), o, verdict(o)[2], y=ys, col=cols[k % 6])
    ax.text(0, 1.006, "5分足(一番後の行の入る時刻までに終わった足)。×=その行の線を抜けた足の終値。実線=主の行の線、破線=ほかの行の線。値段の印は各行の「戻って返した」の次の足(三角は抜けた次の足)", transform=ax.transAxes, fontsize=10)
    save(fig, no)


def draw_items(x, no, i):
    X = E.read_tab("step_bn_items.csv.gz").set_index("id").loc[i]; n = x.N.loc[i]; y = x.R.loc[i]; names = M.NAMES
    fig = plt.figure(figsize=(21, 11.5))
    fig.text(.006, .993, f"{TITLE}   {no}  {i}  {n.tf} の{n.name_b}(今の名前 {n['name']})  抜けた足の終わり {jst(y.c_break_t, '%Y-%m-%d %H:%M')}(日本時間)の45項目(記録だけ)", fontsize=13, va="top")
    ax = fig.add_axes([.04, .07, .47, .83]); o, tf = triangle_panel(x, ax, i, None)
    h, col, _ = verdict(o); fig.text(.006, .958, f"終値で抜けた次の足・損切り s6・利確 t10: {h}", fontsize=12, color=col, va="top")
    ax.text(0, 1.006, f"{'15分足' if tf == 'M15' else '5分足'}(入る時刻までに終わった足)", transform=ax.transAxes, fontsize=10)
    count = {}
    for k, key in enumerate(M.ORDER):
        v = X[key]; count[v] = count.get(v, 0) + 1
        col = {"○": "#0a6", "×": "#c00"}.get(v, "#666"); cx = .535 + .235 * (k // 23); cy = .925 - .0378 * (k % 23)
        fig.text(cx, cy, f"{key} {v}  {names[key]}", fontsize=10.5, color=col, va="top")
    fig.text(.535, .958, "  ".join(f"{k} {v}個" for k, v in count.items()) + f"   合わせて {sum(count.values())}", fontsize=12, va="top")
    fig.text(.535, .045, f"後の列: BL の K53 {X.BL_K53} / t10 の倍率 {X.BL_rr_t10 or '-'} / K31(4時間の波) {X.K31_h4} / K34_body05 {X.K34_body05}\nまだ=items45 の関数が入る値段を持たない項目。対象外・付けられないの理由は表の _why の列", fontsize=10.5, va="top")
    save(fig, no)


if __name__ == "__main__":
    if sys.argv[1:] == ["pick"]: pick(); sys.exit()
    x = Ctx(); P = pd.read_csv(USED, comment="#", dtype=str)
    for u in P.itertuples(index=False):
        if len(sys.argv) > 1 and u.no not in sys.argv[1:]: continue
        dict(name=draw_name, event=draw_event, items=draw_items)[u.kind](x, u.no, u.key)
