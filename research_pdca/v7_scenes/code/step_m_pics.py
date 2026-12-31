"""実験。観測専用 / READY通知不可 / 売買未使用。手順M の列を目で確かめる絵(場面の記録。入る所・出る所は描かない)。
python -B step_m_pics.py DIR key / draw M01 ...   形は step_l_pics.py と同じ(上に題、まん中が5分足の元の絵)。"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


T_ = _load("v7stepmt", HERE / "code/step_m_table.py")
L, M = T_.L, T_.L.M
B, S, read, np, pd, plt, dr, I, END = L.B, L.S, L.read, L.np, L.pd, L.plt, L.dr, L.I, L.END
from PIL import Image                                       # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_m"
KEY = HERE / "tables/step_m_key.csv"
BLUE, PUR, ORG, BLK, RED = L.BLUE, L.PUR, L.ORG, L.BLK, "#c62828"


def table(suf):
    A = L.table(suf); N = B.read_csv(HERE / f"tables/step_m_items_{suf}.csv.gz")
    return A.merge(N[["id"] + T_.NEW], on="id")


def make_key():
    a, b = table("halfyear"), table("2y_extra"); both = pd.concat([a, b]).sort_values(["time_utc", "side"])
    num = lambda k: pd.to_numeric(both[k], errors="coerce")
    fixed = {"M05": "X3649", "M06": "X3675", "M07": "R1168", "M08": "R1610", "M10": "X0285"}
    used = set(both[both.id.isin(fixed.values())].time_jst.str[:10]); picks = {}

    def take(pool, names):
        pool = pool[~pool.time_jst.str[:10].isin(used)].drop_duplicates(subset="id")
        for k, name in enumerate(names):
            pool = pool[~pool.time_jst.str[:10].isin(used)]; left = len(names) - k
            if not len(pool): raise SystemExit(f"{name}: 場面が足りない")
            r = pool.iloc[int(.5 * len(pool) / left)]; picks[name] = r; used.add(r.time_jst[:10])
    now29 = both[both.k29_now == "○"]; near = both[(both.k31_now == "○") & ((both.K33 == "○") | (both.K36 == "○"))]
    print("k29_now○", len(now29), "k31_now○で K33 か K36 ○", len(near), "(両方○", int(((near.K33 == "○") & (near.K36 == "○")).sum()), ")")
    take(now29 if len(now29) >= 4 else near, ["M01", "M02", "M03", "M04"])
    take(both[(both.K23 == "×") & (num("k23_c4_after") < 3) & (num("k23_c2_cluster") >= 3)], ["M09"])
    take(both[(both.K23 == "○") & (num("k23_c2_cluster") < 3)], ["M11", "M12"])
    for n, i in fixed.items(): picks[n] = both[both.id == i].iloc[0]
    out = []
    for n in sorted(picks):
        r = picks[n]; k = int(n[1:]); item = "K29" if k <= 6 else "K23"
        out.append(dict(name=n, source="items45_halfyear" if r.id[0] == "R" else "items45_2y_extra", id=r.id, time_utc=r.time_utc, side=r.side, item=item, answer=r[item],
                        **{c: r[c] for c in ("K31", "K33", "K36", "k31_now", "k29_now", "k31_dist_pips", "k29_spread_pips", "k23_n_ok", "k23_c4_after", "k23_c2_cluster")}))
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out).drop(columns=["source", "time_utc"]).to_string(index=False))


def num(x):
    return None if x == "" else float(x)


def levels29(ax, r, n):
    """帯(色の帯)・首の線・役割の線・今の値段と、今の値段からの距離。字は横にずらす。"""
    now = float(r.now_px); vals = [now]
    lo, hi = num(r.band_lo), num(r.band_hi)
    if lo is not None:
        ax.axhspan(lo, hi, color=ORG, alpha=.22); vals += [lo, hi]
        ax.text(n * .01, (lo + hi) / 2, f"帯(K31) {lo:.3f}〜{hi:.3f}  今の値段から {float(r.k31_dist_pips):.1f}pips", color=ORG, fontsize=12.5, va="center", bbox=dict(fc="white", ec="none", alpha=.8, pad=.5), zorder=7)
    for key, dist, word, col, ls, x, va in (("neck_px", "neck_dist_pips", "首の線(K33)", BLUE, "-", .27, "bottom"), ("role_px", "role_dist_pips", "役割の線(K36)", PUR, "--", .54, "top")):
        v = num(getattr(r, key))
        if v is None: continue
        vals.append(v); ax.plot([0, n], [v, v], color=col, ls=ls, lw=1.8, zorder=4)
        ax.text(n * x, v, f"{word} {v:.3f}  今から {float(getattr(r, dist)):.1f}pips", color=col, fontsize=12, va=va, bbox=dict(fc="white", ec="none", alpha=.8, pad=.4), zorder=7)
    ax.plot([0, n], [now, now], color=BLK, ls=":", lw=1.6, zorder=4)
    ax.text(n * .80, now, f"今の値段 {now:.3f}", color=BLK, fontsize=12, va="bottom", bbox=dict(fc="white", ec="none", alpha=.8, pad=.4), zorder=7)
    return min(vals), max(vals)


def draw_k29(d, r, suf, work, name):
    Ls = B.read_csv(HERE / f"tables/scene_lines_{suf}.csv"); Ls = Ls[Ls.time_utc < END]
    T = np.datetime64(r.time_utc, "ns"); no = lambda v, s: "無し" if v == "" else s
    lines = [(f"{name}  手順M K31・K29 を今の値段の所で見る   {r.id} {r.side} {r.time_jst[:16]}(日本時間)  今の値段 {float(r.now_px):.3f}", BLK, 17),
             (f"元の K31={r.K31} → k31_now={r.k31_now}    元の K29={r.K29} → k29_now={r.k29_now}    K33={r.K33}  K36={r.K36}", RED, 15),
             (f"帯まで {no(r.k31_dist_pips, r.k31_dist_pips + 'pips')} / 首の線まで {no(r.neck_dist_pips, r.neck_dist_pips + 'pips')} / 役割の線まで {no(r.role_dist_pips, r.role_dist_pips + 'pips')} / "
              f"3つの幅(k29_spread) {no(r.k29_spread_pips, r.k29_spread_pips + 'pips')} / k29_now の近さの限り {.25 * float(r.h4_atr_pips):.1f}pips(4時間足ATR {r.h4_atr_pips}の0.25倍。AI の仮の数字)", BLK, 13)]

    def overlay(fig, p):
        n = p.n - p.a; lo, hi = levels29(p.ax, r, n); lo, hi = min(p.lo, lo - .03), max(p.hi, hi + .03); p.lo, p.hi = lo, hi; p.ax.set_ylim(lo, hi)
    top = L.base_picture(d, r, Ls, work, overlay)
    m = re.search(r"4時間足の波 ([\d.]+)\(([^)]+)\)(?:\([^)]*\))?→([\d.]+)\(([^)]+)\)", r.K31_why.split(" / 参考")[0])
    fig = plt.figure(figsize=(22, 9)); ax = fig.add_axes([.04, .08, .95, .86]); z = d.n_at("H4", T)
    a = min(L.ix(d, "H4", m[2]) - 20, z - 120) if m else z - 200
    lo, hi = L.candles(ax, d, "H4", a, z); l2, h2 = levels29(ax, r, z - a); lo, hi = min(lo, l2), max(hi, h2); pad = .08 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
    if m:
        for px, t, word in ((float(m[1]), m[2], "波の始まり"), (float(m[3]), m[4], "波の端")):
            L.tag(ax, L.ix(d, "H4", t) - a, px, f"{word} {px:.3f}", ORG, px == max(float(m[1]), float(m[3])), 0, ms=11)
    ax.set_title("4時間足(右端=この場面の時刻)。帯・首の線・役割の線・今の値段", fontsize=13, loc="left")
    fig.savefig(work / "more.png", dpi=75); plt.close(fig)
    L.stack([L.banner(lines, work), top, Image.open(work / "more.png").convert("RGB")], OUT / f"{name}.png")


def draw_k23(d, r, suf, work, name):
    Ls, T, sg, x, k23 = L.scene(d, r, suf); tf, px = k23; assert (tf, round(px, 3)) == (r.k23_tf, round(float(r.k23_px), 3))
    D = L.k23_detail(d, T, tf, px); q = D["q"]; f = q["f"]; TF = I.TFJ; now = float(r.now_px)
    g = Ls[(Ls.after_outcome == "戻って返した") & (Ls.after_back_t == r.time_utc) & (Ls.side == r.side)]
    order = M.ranked(d, T, g, sg, M.RANK); row = ([q_ for q_ in order if q_.type == "4"] or [q_ for q_ in order if q_.type in "23"])[0]
    born = S.pivot_i(d, row.tf, row.a_t if row.type == "4" else row.b_t) + read.WING[row.tf]
    a0 = d.n_at(tf, d.end[row.tf][born]); z0 = d.n_at(tf, np.datetime64(row.time_utc, "ns") - np.timedelta64(5, "m"))
    after = T_.flips(d, tf, px, a0, z0); assert len(after) == int(r.k23_c4_after), (len(after), r.k23_c4_after)
    touch = [i for i, _ in D["touches"]]; group = []
    for k, i in enumerate(touch): group.append(1 if k == 0 else group[-1] + (i - touch[k - 1] > 16))
    assert (group[-1] if group else 0) == int(r.k23_c2_cluster)
    rnd = float(np.round(px)); far = 100 * abs(px - rnd)
    lines = [(f"{name}  手順M K23 の数え方の案   {r.id} {r.side} {r.time_jst[:16]}(日本時間)   数えた線 {px:.3f}({TF[tf]}足)   今の値段 {now:.3f}(線まで {100 * abs(now - px):.1f}pips)", BLK, 17),
             (f"元の K23={r.K23}(4条件のうち○は {r.k23_n_ok}個: 上の足={I.yn(f[0])} 止め={I.yn(f[1])} キリ番 {far:.1f}pips={I.yn(f[2])} 抜け={I.yn(f[3])})", BLK, 14),
             (f"止め {q['stops']}回 → まとめると {r.k23_c2_cluster}かたまり(間が16本以内は1回)      抜け {q['breaks']}回 → 線が出来てから抜けた足の前まで {r.k23_c4_after}回(赤の「後n」。数える区間 {max(z0 - a0, 0)}本)", RED, 15),
             ("番号: 1=上の足の山谷(紫) / 2-n【k】=n回目の止めで、まとめると k かたまり目(青) / 3=キリ番(橙) / 後n=線が出来た後の抜け(赤×) / 灰色の小さい×=ほかの抜け(元の数には入る)", BLK, 12)]
    red = {i: n for n, (i, _) in enumerate(after, 1)}

    def marks(ax, to_x, fs=11):
        _, h, l, c = d.arr[tf]
        for n, ((i, s), grp) in enumerate(zip(D["touches"], group), 1):
            xx = to_x(i)
            if xx is not None: L.tag(ax, xx, float(l[i] if s > 0 else h[i]), f"2-{n}【{grp}】", BLUE, s < 0, n, fs=fs)
        for i, s in D["breaks"]:
            xx = to_x(i)
            if xx is not None and i not in red: ax.plot(xx, float(c[i]), "x", ms=5, color="#808080", mew=1.2, zorder=5)
        for i, s in after:
            xx = to_x(i)
            if xx is None: continue
            ax.plot(xx, float(c[i]), "x", ms=9, color=RED, mew=2.2, zorder=6)
            ax.annotate(f"後{red[i]}", (xx, float(c[i])), textcoords="offset points", xytext=(0, (10 + 11 * (red[i] % 3)) * (1 if s > 0 else -1)), ha="center", va="bottom" if s > 0 else "top", color=RED, fontsize=fs, zorder=7)

    def overlay(fig, p):
        lo, hi = min(p.lo, px - .03), max(p.hi, px + .03); p.lo, p.hi = lo, hi; p.ax.set_ylim(lo, hi); n = p.n - p.a
        L.level(p.ax, n, px, f"K23が数えた線 {px:.3f}", BLK, "--", 1.6)
        p.ax.plot([n * .5, n], [now, now], color=ORG, ls=":", lw=1.4)
        p.ax.text(n * .72, now, f"今の値段 {now:.3f}(線まで {100 * abs(now - px):.1f}pips)", color=ORG, fontsize=11.5, va="bottom" if now >= px else "top", bbox=dict(fc="white", ec="none", alpha=.8, pad=.4), zorder=7)
        if lo <= rnd <= hi: L.level(p.ax, n, rnd, f"3 キリ番 {rnd:.3f}(線から{far:.1f}pips)", ORG, ":", 1.8, "top")

        def to_x(i):
            j = p.x(str(d.end[tf][i])[:19])
            return j if 0 <= j < n else None
        marks(p.ax, to_x)
    top = L.base_picture(d, r, Ls, work, overlay)
    fig = plt.figure(figsize=(22, 18.5))
    for rect, start, title in (([.04, .675, .95, .30], D["a"], f"数える足の全部: {TF[tf]}足 {D['z'] - D['a']}本(右端=この場面の時刻)"),
                               ([.04, .355, .95, .28], max(D["a"], D["z"] - 160), f"右端の拡大: 直近の{TF[tf]}足 160本まで(この中の番号だけ)")):
        ax = fig.add_axes(rect); lo, hi = L.candles(ax, d, tf, start, D["z"]); m = D["z"] - start
        lo, hi = min(lo, px - .03), max(hi, px + .03); pad = .16 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
        ax.axhspan(px - read.Z, px + read.Z, color="#808080", alpha=.2); L.level(ax, m, px, f"数えた線 {px:.3f}", BLK, "--", 1.5)
        if lo - pad <= rnd <= hi + pad: L.level(ax, m, rnd, f"3 キリ番 {rnd:.3f}(線から{far:.1f}pips)", ORG, ":", 2, "top")
        if a0 >= start and a0 < D["z"]:
            ax.axvline(a0 - start, color=RED, lw=1, ls=":"); ax.text(a0 - start, .99, "線が出来た", transform=ax.get_xaxis_transform(), color=RED, fontsize=11, va="top")
        marks(ax, lambda i: i - start if start <= i < D["z"] else None, 11 if start == D["a"] else 12); ax.set_title(title, fontsize=13, loc="left")
    utf = D["utf"]; first = min([i for i, _, _ in D["hit"]], default=D["nu"] - 200); a = max(D["u0"], min(first - 10, D["nu"] - 120))
    bx = fig.add_axes([.04, .035, .95, .275]); lo, hi = L.candles(bx, d, utf, a, D["nu"]); pad = .1 * (hi - lo); bx.set_ylim(min(lo, px) - pad, max(hi, px) + pad)
    bx.axhspan(px - D["W"], px + D["W"], color=PUR, alpha=.12); L.level(bx, D["nu"] - a, px, f"数えた線 {px:.3f}(薄紫=±{100 * D['W']:.1f}pips)", BLK, "--", 1.2)
    for k, (i, p_, high) in enumerate(D["hit"]): L.tag(bx, i - a, p_, f"1\n{p_:.3f}" if len(D["hit"]) <= 6 else "1", PUR, high, k, ms=10)
    bx.set_title(f"条件1: {TF[utf]}足の山谷のうち線の近くの物に 1" + ("" if D["hit"] else " → 1個も無い"), fontsize=13, loc="left")
    fig.savefig(work / "more.png", dpi=75); plt.close(fig)
    L.stack([L.banner(lines, work), top, Image.open(work / "more.png").convert("RGB")], OUT / f"{name}.png")


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(folder); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work_m"; work.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
        tables = {s: table(s.replace("items45_", "")) for s in K.source.unique()}
        for k in K[K.name.isin(sys.argv[3:])].itertuples(index=False):
            T2 = tables[k.source]; r = next(T2[T2.id == k.id].itertuples())
            (draw_k29 if k.item == "K29" else draw_k23)(d, r, k.source.replace("items45_", ""), work, k.name if isinstance(k.name, str) else k[0])
