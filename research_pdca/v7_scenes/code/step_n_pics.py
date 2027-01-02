"""実験。観測専用 / READY通知不可 / 売買未使用。手順N: K36 が ○ にならない理由を目で確かめる絵(場面の記録。入る所・出る所は描かない)。
python -B step_n_pics.py DIR key / draw N01 ..."""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


MT = _load("v7stepmt", HERE / "code/step_m_table.py")
L = MT.L
B, S, read, np, pd, plt, dr, I, END = L.B, L.S, L.read, L.np, L.pd, L.plt, L.dr, L.I, L.END
from PIL import Image                                       # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_n"
KEY = HERE / "tables/step_n_key.csv"
BLUE, PUR, ORG, BLK, BRN = L.BLUE, L.PUR, L.ORG, L.BLK, "#c62828"
KINDS = [("遠い", "役割の線はあるが遠い"), ("遠い", "役割の線はあるが遠い"), ("止め不足", "抜ける前の止めが2回未満"), ("抜け3回", "抜け3回以上"), ("戻した", "10pips超戻した"), ("まだ", "まだ:")]


def table():
    return B.read_csv(HERE / "tables/step_n_k36why.csv")


def make_key():
    R = table().sort_values(["time_utc", "side"]); used = set(); out = []
    order = [2, 3, 4, 5, 0, 1]                                                  # 日の少ない理由から先に選ぶ
    picks = {}
    for k in order:
        word = KINDS[k][1]; pool = R[R.reason.str.contains(word, regex=False) & ~R.time_jst.str[:10].isin(used)]
        if k == 1 and len(pool[pool.wave_bars.astype(int) <= 1]): pool = pool[pool.wave_bars.astype(int) <= 1]        # 波が4時間足1本以下の例を1枚
        elif len(pool[pool.K33 == "○"]): pool = pool[pool.K33 == "○"]
        if not len(pool): raise SystemExit(f"{word}: 別の日の場面が無い")
        r = pool.iloc[len(pool) // 2]; used.add(r.time_jst[:10]); picks[k] = r
    for i, k in enumerate(range(6), 1):
        r = picks[k]; out.append(dict(name=f"N{i:02d}", kind=KINDS[k][0], id=r.id, time_utc=r.time_utc, side=r.side, K33=r.K33, K36=r.K36, reason=r.reason, broke_fails=r.broke_fails, wave_bars=r.wave_bars))
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out).drop(columns="time_utc").to_string(index=False))


def lines_on(ax, r, w, n):
    """帯・K36 が見た候補の線・一番近い前に抜けた線・今の値段と距離。字は横にずらす。"""
    now = float(w.now_px); lo, hi = float(w.band_lo), float(w.band_hi); vals = [now, lo, hi]
    box = dict(fc="white", ec="none", alpha=.82, pad=.4)
    ax.axhspan(lo, hi, color=ORG, alpha=.2)
    ax.text(n * .01, (lo + hi) / 2, f"帯(K31) {lo:.3f}〜{hi:.3f}  今から {float(r.k31_dist_pips):.1f}pips", color=ORG, fontsize=12, va="center", bbox=box, zorder=7)
    if w.cand_px != "":
        v = float(w.cand_px); vals.append(v); ax.plot([0, n], [v, v], color=PUR, ls="--", lw=2.2, zorder=4)
        ax.text(n * .25, v, f"K36が見た役割の線 {v:.3f}  今から {float(w.cand_dist_pips):.1f}pips(4hATRの{w.cand_dist_atr}倍)", color=PUR, fontsize=12, va="top", bbox=box, zorder=7)
    if w.broke_px != "":
        v = float(w.broke_px); vals.append(v); ax.plot([0, n], [v, v], color=BLUE, ls="-", lw=1.5, zorder=4)
        ax.text(n * .52, v, f"一番近い前に抜けた線 {v:.3f}  今から {float(w.broke_dist_pips):.1f}pips  {'帯の中' if w.broke_in_band == 'yes' else '帯の外'}", color=BLUE, fontsize=12, va="bottom", bbox=box, zorder=7)
    ax.plot([0, n], [now, now], color=BLK, ls=":", lw=1.6, zorder=4)
    ax.text(n * .84, now, f"今の値段 {now:.3f}", color=BLK, fontsize=12, va="top", bbox=box, zorder=7)
    return min(vals), max(vals)


def draw(d, r, w, work, name):
    Ls = B.read_csv(HERE / "tables/scene_lines_2y_extra.csv"); Ls = Ls[Ls.time_utc < END]
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; now = float(w.now_px)
    lines = [(f"{name}  手順N K36 が○にならない理由   {r.id} {r.side} {r.time_jst[:16]}(日本時間)  今の値段 {now:.3f}   K36={w.K36}  K33={w.K33}  k31_now=○", BLK, 17),
             (f"理由(コードの分かれ道): {w.reason}", BRN, 15),
             (f"一番近い前に抜けた線 {w.broke_px}({I.TFJ[w.broke_tf]}足の山谷)が役割の線にならない所: {w.broke_fails}(抜け{w.broke_breaks}回・抜ける前の止め{w.broke_stops_before}回)", BLUE, 13),
             (f"帯の中の水平の線 {w.inband_levels_n}本 → 入る向きの強い抜けあり {w.inband_left_after_1} → 後に逆の抜けなし {w.inband_left_after_2} → 抜け3回未満 {w.inband_left_after_3} → 前の止め2回以上 {w.inband_left_after_4} → 残る {w.inband_left_after_6}(役割の線)"
              f"    波の長さ 4時間足 {w.wave_bars}本 / 帯を通り過ぎた側か {w.past_band}({w.past_band_pips}pips)", BLK, 13)]

    def overlay(fig, p):
        n = p.n - p.a; lo, hi = lines_on(p.ax, r, w, n); lo, hi = min(p.lo, lo - .03), max(p.hi, hi + .03); p.lo, p.hi = lo, hi; p.ax.set_ylim(lo, hi)
    top = L.base_picture(d, r, Ls, work, overlay)
    fig = plt.figure(figsize=(22, 14))
    # 一番近い前に抜けた線の足
    tf, px = w.broke_tf, float(w.broke_px); off = d.off.get(tf, 0); z = d.n_at(tf, T); a = off + max(0, z - off - read.LEVEL_LOOK[tf])
    ax = fig.add_axes([.04, .53, .95, .43]); lo, hi = L.candles(ax, d, tf, a, z); pad = .1 * (hi - lo); ax.set_ylim(min(lo, px) - pad, max(hi, px) + pad); n = z - a
    ax.axhspan(px - read.Z, px + read.Z, color="#808080", alpha=.2); L.level(ax, n, px, f"一番近い前に抜けた線 {px:.3f}", BLUE, "-", 1.4)
    _, h, l, c = d.arr[tf]
    for k, i in enumerate(MT.stops_at(d, T, tf, px), 1): L.tag(ax, i - a, float(l[i] if c[i - 1] > px else h[i]), f"止{k}", PUR, c[i - 1] < px, k, ms=8, fs=10)
    fl = MT.flips(d, tf, px, a, z)
    for i, s in fl: ax.plot(i - a, float(c[i]), "x", ms=8, color=BRN, mew=1.8, zorder=6)
    assert len(fl) == int(w.broke_breaks), (len(fl), w.broke_breaks)
    j = d.n_at(tf, np.datetime64(w.broke_t, "ns")) - 1 - a
    j = max(j, 0); ax.axvline(j, color=BLK, lw=1, ls=":"); ax.text(j, .99, "入る向きの強い抜け", transform=ax.get_xaxis_transform(), fontsize=11, va="top")
    ax.set_title(f"その線を数える足: {I.TFJ[tf]}足 {n}本(右端=この場面)。赤×=抜けの回数に数えた足({len(fl)}回。3回以上で×)、止n=止めと数えた触れ", fontsize=13, loc="left")
    # 4時間足
    m = re.search(r"4時間足の波 ([\d.]+)\(([^)]+)\)(?:\([^)]*\))?→([\d.]+)\(([^)]+)\)", r.K31_why.split(" / 参考")[0])
    z = d.n_at("H4", T); a = min(L.ix(d, "H4", m[2]) - 20, z - 120)
    bx = fig.add_axes([.04, .05, .95, .42]); lo, hi = L.candles(bx, d, "H4", a, z); l2, h2 = lines_on(bx, r, w, z - a); lo, hi = min(lo, l2), max(hi, h2); pad = .08 * (hi - lo); bx.set_ylim(lo - pad, hi + pad)
    for px_, t, word in ((float(m[1]), m[2], "波の始まり"), (float(m[3]), m[4], "波の端")):
        L.tag(bx, L.ix(d, "H4", t) - a, px_, f"{word} {px_:.3f}", ORG, px_ == max(float(m[1]), float(m[3])), 0, ms=11)
    bx.set_title(f"4時間足(右端=この場面)。帯・K36が見た線・一番近い前に抜けた線・今の値段。波 {m[2][:16]}→{m[4][:16]}(UTC。4時間足 {w.wave_bars}本)", fontsize=13, loc="left")
    fig.savefig(work / "more.png", dpi=75); plt.close(fig)
    L.stack([L.banner(lines, work), top, Image.open(work / "more.png").convert("RGB")], OUT / f"{name}.png")


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(folder); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); W = table(); work = folder / "work_n"; work.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
        A = L.table("2y_extra"); N = B.read_csv(HERE / "tables/step_m_items_2y_extra.csv.gz"); A = A.merge(N[["id", "k31_dist_pips"]], on="id")
        for name, i in zip(K["name"], K.id):
            if name in sys.argv[3:]: draw(d, next(A[A.id == i].itertuples()), next(W[W.id == i].itertuples()), work, name)
