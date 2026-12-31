"""実験。観測専用 / READY通知不可 / 売買未使用。手順V の列の絵(手順U の絵と同じ形。上に新しい列、抜ける前24時間の青い地に above_share24、抜け直しの足と数え直した守り 新N)。場面の記録で、入る所ではない。
python -B step_v_pics.py DIR key / draw V01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


UP = _load("v7stepup", HERE / "code/step_u_pics.py")
VT = _load("v7stepvt", HERE / "code/step_v_table.py")
SP, L, S, read, pd, np, END, B = UP.SP, UP.L, UP.S, UP.read, UP.pd, UP.np, UP.END, UP.B
SP.OUT = HERE.parents[1] / "docs/research/v7_scenes/step_v"
KEY = HERE / "tables/step_v_key.csv"
VC = VT.NEW
NEWCOL = "#00838f"


def table(suf):
    A = UP.table(suf); R = pd.read_csv(HERE / f"tables/step_v_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return A.merge(R[["id"] + VC], on="id")


def make_key():
    A = pd.concat([table("halfyear").assign(source="halfyear"), table("2y_extra").assign(source="2y_extra")]).sort_values(["time_utc", "side"]).reset_index(drop=True)
    day = lambda t: str((pd.Timestamp(t) + pd.Timedelta("9h")).date())
    days = A.time_utc.map(day)
    used = set(pd.concat([pd.read_csv(HERE / f"tables/step_{f}_key.csv", dtype=str) for f in "rstu"]).time_utc.map(day)); picked = []; new = []

    def row(group, r):
        return dict(group=group, source=r.source, id=r.id, time_utc=r.time_utc, side=r.side, p_tf=r.p_tf, p_px=r.p_px, k36_t12=r.k36_t12, k36_u=r.k36_u, **{c: getattr(r, c) for c in VC})
    old = [dict(name="V" + x.name[1:], **row("手順U の " + x.name, next(A[A.id == x.id].itertuples()))) for x in pd.read_csv(HERE / "tables/step_u_key.csv", dtype=str).head(12).itertuples()]

    def take(word, n):
        strict = word != "抜け直し後 ○"                                # 抜け直し後 ○ は少ないので日の重なりを許す
        pool = list(A.index[(A.k36_v == word) & (~days.isin(used) if strict else True)]); print(word, "の行数", int((A.k36_v == word).sum()), "候補", len(pool))
        for k in range(min(n, len(pool))):
            mid = int((k + .5) * len(pool) / min(n, len(pool)))

            def free(i):
                r = A.iloc[i]
                return all(r.id != p.id and (not strict or day(r.time_utc) != day(p.time_utc)) for p in picked)
            hit = next((pool[j] for j in sorted(range(len(pool)), key=lambda j: (abs(j - mid), j)) if free(pool[j])), None)
            if hit is None: break
            r = next(A.iloc[[hit]].itertuples()); picked.append(r); new.append(row(word, r))
    take("もみ合い", 3); take("大きい足で抜けた", 3); take("抜け直し後 ○", 3); take("○", 12 - len(new))
    out = old + [dict(name=f"V{13 + i:02d}", **x) for i, x in enumerate(new)]
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out)[["name", "source", "id", "k36_t12", "k36_v", "above_share24", "range24_atr", "break_bar_range_atr", "rebreak", "rebreak_holds"]].to_string(index=False))


def draw(d, r, suf, work, name):
    Pp = pd.read_csv(HERE / f"tables/step_p_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    Tt = pd.read_csv(HERE / f"tables/step_t_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    x = VT.detail(d, r, next(Pp[Pp.id == r.id].itertuples()), next(Tt[Tt.id == r.id].itertuples()))
    m, tf, pre, rb = x["m"], x["tf"], x["pre"], x["rb"]; _o, h, l, c = d.arr[tf]; sg = 1 if r.side == "買い" else -1
    banner, level = L.banner, L.level

    def with_v(lines, w):
        head = (f"{name}  手順V: k36_v={r.k36_v}   (k36_u={r.k36_u} / k36_t12={r.k36_t12})   holds_n={r.holds_n}   bars_break_to_hold_last={r.bars_break_to_hold_last or '—'}本({SP.I.TFJ[tf]}足)", SP.RED, 17)
        more = (f"above_share24={r.above_share24}   range24_atr={r.range24_atr}   chop24={r.chop24}   break_bar_range_atr={r.break_bar_range_atr or '—'}   big_break={r.big_break or '—'}   rebreak={r.rebreak}" + (f"(rebreak_utc={r.rebreak_utc} / 数え直した守り {r.rebreak_holds})" if r.rebreak == "1" else ""), NEWCOL, 15)
        extra = (f"手順U: cross_before24={r.cross_before24}   cross_old={r.cross_old}   cross_after={r.cross_after}   retest_held_t={r.retest_held_t}(数えた守: {r.t_counted or 'なし'})   side_stops={r.p_side_stops}   線まで {r.line_dist_pips}pips", SP.GRN, 14)
        legend = ("印: 青い地=抜ける前24時間(above_share24 の範囲) / 黄色の地=この場面の直前24時間 / 新N=抜け直しから数え直した守り / 後N=元の側へ戻った足 / 止N=片側の止め / ×N=直前24時間のまたぎ / 守N 緑=数えた・灰色=数えなかった", SP.BLK, 12)
        return banner([head, more, extra] + lines[3:-1] + [legend], w)

    def with_box(ax, n, y, text, col, ls="-", lw=1.4, va="bottom"):
        level(ax, n, y, text, col, ls, lw, va)
        if not text.startswith("調べた線 "): return
        start = m["n"] - n; a, b = max(pre.start - start, 0), pre.stop - start
        if b > 0:
            ax.axvspan(a - .5, b - .5, color="#90caf9", alpha=.35, zorder=0)
            ax.text((a + b) / 2, .03, f"抜ける前24時間\nabove_share24={r.above_share24}", transform=ax.get_xaxis_transform(), ha="center", va="bottom", color="#0d47a1", fontsize=12, zorder=8, bbox=dict(fc="white", ec="none", alpha=.85, pad=1))
        if rb is not None and rb >= start:
            ax.axvline(rb - start, color=NEWCOL, lw=1.6, ls="--"); ax.text(rb - start, .93, "抜け直し", transform=ax.get_xaxis_transform(), color=NEWCOL, fontsize=12, ha="left", va="top", zorder=8)
            for k, j in enumerate(x["new_bars"], 1):
                yy = float(l[j] if sg > 0 else h[j])
                ax.plot(j - start, yy, "*", ms=14, color=NEWCOL, zorder=8)
                ax.annotate(f"新{k}", (j - start, yy), textcoords="offset points", xytext=(10, -(20 + 12 * (k % 3)) * sg), color=NEWCOL, fontsize=12, fontweight="bold", zorder=8, arrowprops=dict(arrowstyle="-", lw=.8, color=NEWCOL))
    L.banner, L.level = with_v, with_box
    try: UP.draw(d, r, suf, work, name)
    finally: L.banner, L.level = banner, level


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(VT.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); SP.OUT.mkdir(parents=True, exist_ok=True); T = {}
        for name, suf, i in zip(K["name"], K.source, K.id):
            if name not in sys.argv[3:]: continue
            if suf not in T: T[suf] = table(suf)
            draw(d, next(T[suf][T[suf].id == i].itertuples()), suf, work, name)
