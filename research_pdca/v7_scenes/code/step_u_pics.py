"""実験。観測専用 / READY通知不可 / 売買未使用。手順U の列の絵(手順T の絵と同じ形。上に k36_u、抜けた後に終値が元の側へ戻った足へ 後N の印)。場面の記録で、入る所ではない。
python -B step_u_pics.py DIR key / draw U01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


TP = _load("v7steptp", HERE / "code/step_t_pics.py")
UT = _load("v7steput", HERE / "code/step_u_table.py")
SP, L, S, read, pd, np, END = TP.SP, TP.L, TP.S, TP.read, TP.pd, UT.np, TP.END
PP, P_, B, I = SP.PP, SP.P_, SP.B, SP.I
SP.OUT = HERE.parents[1] / "docs/research/v7_scenes/step_u"
KEY = HERE / "tables/step_u_key.csv"
UC = ["cross_before24", "cross_old", "cross_after", "bars_break_to_hold", "k36_u"]
AFTER = "#e65100"


def table(suf):
    A = PP.table(suf)
    for step, cols in (("s", SP.SC), ("t", TP.TC), ("u", UC)):
        R = pd.read_csv(HERE / f"tables/step_{step}_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
        A = A.merge(R[["id"] + cols], on="id")
    return A


def make_key():
    A = pd.concat([table("halfyear").assign(source="halfyear"), table("2y_extra").assign(source="2y_extra")]).sort_values(["time_utc", "side"]).reset_index(drop=True)
    day = lambda t: str((pd.Timestamp(t) + pd.Timedelta("9h")).date())
    days = A.time_utc.map(day)
    old = pd.concat([pd.read_csv(HERE / f"tables/step_{f}_key.csv", dtype=str) for f in "rst"])
    used = set(old.time_utc.map(day)); picked = []; out = []

    def row(name, group, r):
        return dict(name=name, group=group, source=r.source, id=r.id, time_utc=r.time_utc, side=r.side, p_tf=r.p_tf, p_px=r.p_px, cross_win_s=r.cross_win_s, k36_t12=r.k36_t12, **{c: getattr(r, c) for c in UC})
    for x in pd.read_csv(HERE / "tables/step_t_key.csv", dtype=str).itertuples():
        r = next(A[A.id == x.id].itertuples()); out.append(row("U" + x.name[1:], "手順T の " + x.name, r))

    def free(i, strict):
        r = A.iloc[i]
        return (not strict or days[i] not in used) and all(r.id != p.id and (not strict or day(r.time_utc) != day(p.time_utc)) for p in picked)
    for word, n in (("○", 6), ("戻された", 3), ("早い", 3)):
        strict = word != "戻された"                                    # 戻された は全部で3行しか無いので全部描く(日の重なりを許す)
        pool = list(A.index[(A.k36_u == word) & (~days.isin(used) if strict else True)]); print(word, "の行数", int((A.k36_u == word).sum()), "候補", len(pool))
        for k in range(n):
            mid = int((k + .5) * len(pool) / n)
            hit = next((pool[j] for j in sorted(range(len(pool)), key=lambda j: (abs(j - mid), j)) if free(pool[j], strict)), None)
            if hit is None: break
            r = next(A.iloc[[hit]].itertuples()); picked.append(r); out.append(row(f"U{len(out) + 1:02d}", word, r))
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out).drop(columns=["time_utc", "side"]).to_string(index=False))


def draw(d, r, suf, work, name):
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    _src, tf, i, px = P_.pick(d, T, sg, r, near); m, _b, _o, after = UT.crosses(d, T, sg, r, (tf, i, px)); c = d.arr[tf][3]
    banner, level, read_csv = L.banner, L.level, B.read_csv

    def with_u(lines, w):
        head = (f"{name}  手順U: k36_u={r.k36_u}  (k36_t12={r.k36_t12})    cross_before24={r.cross_before24}   cross_old={r.cross_old}   cross_after={r.cross_after}   bars_break_to_hold={r.bars_break_to_hold or '—'}本({I.TFJ[tf]}足)", SP.RED, 17)
        more = (f"retest_held_t={r.retest_held_t}(数えた守: {r.t_counted or 'なし'})   cross_win_s={r.cross_win_s}(抜けの前後4本を除く)   side_stops={r.p_side_stops}   線まで {r.line_dist_pips}pips", SP.GRN, 15)
        wick = (f"ひげ: 抜けた足 {r.wick_break_pips or '—'}pips / 守った足 {r.wick_hold_pips or '—'}pips   gap_before={r.gap_before}(最大 {r.gap_before_max}倍)", "#6a1b9a", 14)
        legend = ("印: 後N 橙の□=抜けた後に終値が元の側へ戻った足(cross_after) / 止N=片側だけの止め / ×N=直前24時間のまたぎ / 守N 緑=数えた・灰色=数えなかった / 戻N=戻された / 黄色の地=直前24時間 / 点線の縦=抜けの足", SP.BLK, 12)
        return banner([head, more, wick] + lines[1:-1] + [legend], w)

    def with_after(ax, n, y, text, col, ls="-", lw=1.4, va="bottom"):
        level(ax, n, y, text, col, ls, lw, va)
        if not text.startswith("調べた線 "): return
        start = m["n"] - n
        for k, j in enumerate(after, 1):
            if j >= start:
                ax.plot(j - start, float(c[j]), "s", ms=13, mfc="none", mec=AFTER, mew=2.2, zorder=8)
                ax.annotate(f"後{k}", (j - start, float(c[j])), textcoords="offset points", xytext=(0, -(34 + 13 * (k % 3)) * sg), ha="center", va="top" if sg > 0 else "bottom", color=AFTER, fontsize=13, fontweight="bold", zorder=8,
                            arrowprops=dict(arrowstyle="-", lw=.9, color=AFTER))
    L.banner, L.level = with_u, with_after
    B.read_csv = lambda p, *a, **k: read_csv(Path(str(p).replace("scene_lines_halfyear", f"scene_lines_{suf}")), *a, **k)
    try: SP.draw(d, r._replace(s_counted=r.t_counted), work, name)
    finally: L.banner, L.level, B.read_csv = banner, level, read_csv


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(UT.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); SP.OUT.mkdir(parents=True, exist_ok=True); T = {}
        for name, suf, i in zip(K["name"], K.source, K.id):
            if name not in sys.argv[3:]: continue
            if suf not in T: T[suf] = table(suf)
            draw(d, next(T[suf][T[suf].id == i].itertuples()), suf, work, name)
