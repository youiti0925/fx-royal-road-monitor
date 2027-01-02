"""実験。観測専用 / READY通知不可 / 売買未使用。場面の組(group_px)ごとの絵(5分足)。場面の記録だけで、入る所ではない。
python -B group_pics.py DIR [日 [組の数]]   (DIR は scenes.py と同じ。tables/scenes_halfyear.csv と scene_lines_halfyear.csv を使う)
選び方: その日(日本時間)の 0:00 以降に始まる組を、番号の小さい順に。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("v7build", HERE / "code/build.py")
S = B.S
P = _load("v7pics", HERE.parent / "v7_reading/code/pics.py")
read, np, pd, plt, dr = S.read, S.np, S.pd, P.plt, P.dr
from PIL import Image                                        # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_c"
UP, DOWN = "#1565c0", "#ad1457"
TF = {"H4": "4時間", "H1": "1時間", "M15": "15分", "M5": "5分"}
TYPE = {"1": "斜めの線の抜け", "2": "二つの底/山の首の抜け", "3": "三尊の首の抜け", "4": "水平の線の抜け", "5": "水平の線で返した"}
COL = {"1": "#6a1b9a", "2": "#00838f", "3": "#00838f", "4": "#ef6c00", "5": "#8d6e00"}
VIEW = {"1": "上", "-1": "下", "0": "様子見"}


def key(r):
    return (r.type if r.type in "123" else "水平", r.tf, r.a_t, r.b_t, round(float(r.line_px), 3) if r.type in "45" else 0)


def size(r):
    if r.type == "1": return f"端の間 {r.span_bars}本・触れ {r.inner_touches}回"
    return f"山谷 {r.swing_pips}pips({r.swing_atr}倍) 帯 {r.swing_band_pips}pips"


def draw_lines(fig, p, d, L, x0, top, fs_max=11.5, room=.80):
    """線 L(線ごとの表の行)を5分足の絵に描き、x0・top から一覧を書く。期限切れは薄く。-> 描いた線(値段の高い順)"""
    xs = np.arange(p.n - p.a); times = d.end["M5"][p.a:p.n].astype("int64")
    lines = {}
    for r in L.sort_values("time_utc").itertuples():
        lines.setdefault(key(r), r)                                   # 同じ線は、最初の時の値を使う
    rows = sorted(lines.values(), key=lambda r: -float(r.line_px)); ys = [p.lo, p.hi]
    ys += [float(r.line_px) for r in rows]
    lo, hi = min(ys), max(ys); p.lo, p.hi = lo - .05 * (hi - lo), hi + .05 * (hi - lo); p.ax.set_ylim(p.lo, p.hi)
    step = min(.0235, room / len(rows))
    for k, r in enumerate(rows):
        old = str(getattr(r, "expired", "")) in ("True", "1", "○"); al = .55 if old else .95; col = COL[r.type]; mark = chr(ord("a") + k % 26) * (1 + k // 26)
        if r.type == "1":
            ie = d.end[r.tf].astype("int64"); a = B.S.pivot_i(d, r.tf, r.a_t); b = B.S.pivot_i(d, r.tf, r.b_t)
            y = float(r.a_px) + (float(r.b_px) - float(r.a_px)) * (np.interp(times, ie, np.arange(len(ie))) - a) / (b - a)
            p.ax.plot(xs, y, color=col, lw=1.4, alpha=al); ye = float(y[-1])
        else:
            ye = float(r.line_px)
            p.ax.plot([0, len(xs)], [ye, ye], color=col, lw=1.3, alpha=al, ls="-" if r.type in "45" else "-.")
        if p.lo <= ye <= p.hi:
            p.ax.text(len(xs) + 1 + 1.7 * (k % 4), ye, mark, color=col, fontsize=10, va="center", alpha=1 if not old else .6, clip_on=True)
        fig.text(x0, top - step * k, f"{mark}  {TF[r.tf]} {TYPE[r.type].split('の抜け')[0]} {float(r.line_px):.3f} / {size(r)}" + (" 期限切れ" if old else ""),
                 color=col, fontsize=min(fs_max, step * 13 * 72 * .7), alpha=1 if not old else .65, va="top")
    return rows


def one(d, g, G, L):
    G = G.sort_values("time_utc"); t0 = np.datetime64(G.time_utc.iloc[0], "ns"); H = np.timedelta64(1, "h")
    first = int(np.searchsorted(d.end["M5"], t0 - 3 * H, "left")); T_end = t0 + 2 * H
    fig = plt.figure(figsize=(22, 13)); fig.canvas.draw()
    p = P.Panel(fig, [.035, .045, .665, .80], d, "M5", T_end, first)
    rows = draw_lines(fig, p, d, L[L.id.isin(G.id)], .712, .852)
    _, h, l, c = d.arr["M5"]; span = p.hi - p.lo; head = []
    for no, r in enumerate(G.itertuples(), 1):
        t = np.datetime64(r.time_utc, "ns"); i = d.n_at("M5", t) - 1; j = i - p.a; sg = 1 if r.side == "買い" else -1
        y = float(l[i] - .02 * span if sg > 0 else h[i] + .02 * span); col = UP if sg > 0 else DOWN
        p.ax.plot(j, y, "^" if sg > 0 else "v", ms=11, color=col, zorder=5); p.ax.plot(j, float(c[i]), "o", ms=5, mfc="none", mec="black", zorder=6)
        p.label(r.group_px_no, (j, y), col, 13, [(0, -11 if sg > 0 else 11, "center", "top" if sg > 0 else "bottom")] + P.around(sg < 0, "center"))
        types = "+".join(TYPE[t_] for t_ in r.types.split("+"))
        big = f"最大の山谷 {r.max_swing_pips}pips({r.max_swing_atr}倍・{TF[r.max_tf]})・帯 {r.max_swing_band_pips}pips({r.max_swing_band_atr}倍)" if r.max_tf else "斜めの線だけ(山谷の大きさなし)"
        head.append(f"{r.group_px_no}  {r.time_jst[11:16]} {r.side} / {types} / 何回目 {r.nth} / {big} / 4時間足 {VIEW[r.view_h4]}(同じ向き{r.h4_same})・日足 {VIEW[r.view_d]}({r.d_same})")
    x0 = p.x(G.time_utc.iloc[0]); p.ax.axvline(x0 + .5, color="gray", lw=.9, ls=":")
    p.ax.set_title("5分足(横軸は日本時間・足が閉じた時刻)。点線より右は最初の場面より後の足(記録を読む時の参考。後の足は値に使っていない)", fontsize=12, loc="left")
    P.place(fig, p)
    fig.text(.008, .972, f"場面の記録。入る所ではない。   組 {g}  {G.time_jst.iloc[0][:16]}(日本時間)  場面 {len(G)} 個・線 {len(rows)} 本   実験。観測専用 / READY通知不可 / 売買未使用", fontsize=17)
    for k, s in enumerate(head): fig.text(.008, .945 - .021 * k, s, fontsize=12.5 if len(head) <= 4 else 11, color=UP if G.side.iloc[0] == "買い" else DOWN)
    if len(head) > 4: p.ax.set_position([.035, .045, .665, .945 - .021 * len(head) - .075])
    fig.text(.712, .875, "この組の線(上の値段から)。▲買い ▼売り ○その足の終値。倍=1時間足ATRの何倍。帯=線の±3pips内で一番大きい山谷", fontsize=10)
    out = OUT / f"{G.time_jst.iloc[0][:10]}_{g}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(out.name, "場面", len(G), "線", len(rows), out.stat().st_size, flush=True)


if __name__ == "__main__":
    folder = sys.argv[1]; day = sys.argv[2] if len(sys.argv) > 2 else "2023-02-10"; most = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    _, c = S.load(folder); d = read.prep(c)
    Sc = B.read_csv(HERE / "tables/scenes_halfyear.csv"); L = B.read_csv(HERE / "tables/scene_lines_halfyear.csv")
    begin = Sc.groupby("group_px").time_jst.min()
    pick = sorted(g for g, t in begin.items() if B.jst_day(t) >= day)[:most]
    OUT.mkdir(parents=True, exist_ok=True)
    for g in pick: one(d, g, Sc[Sc.group_px == g], L)
