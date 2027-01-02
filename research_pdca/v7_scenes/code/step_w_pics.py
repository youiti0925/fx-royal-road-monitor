"""実験。観測専用 / READY通知不可 / 売買未使用。手順W の列の絵(手順V の絵と同じ形。1行目に k36_w、2行目に新しい列、直前の大きい足(big_bar24=1)は紫の地)。場面の記録で、入る所ではない。
python -B step_w_pics.py DIR key / draw W01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


VP = _load("v7stepwvp", HERE / "code/step_v_pics.py")
WT = _load("v7stepwwt", HERE / "code/step_w_table.py")
SP, L, S, read, pd, np, END = VP.SP, VP.L, VP.S, VP.read, VP.pd, VP.np, VP.END
SP.OUT = HERE.parents[1] / "docs/research/v7_scenes/step_w"
KEY = HERE / "tables/step_w_key.csv"
WC = WT.NEW
COL = "#6a1b9a"


def table(suf):
    A = VP.table(suf); R = pd.read_csv(HERE / f"tables/step_w_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return A.merge(R[["id"] + WC], on="id")


def make_key():
    A = pd.concat([table("halfyear").assign(source="halfyear"), table("2y_extra").assign(source="2y_extra")]).sort_values(["time_utc", "side"]).reset_index(drop=True)
    day = lambda t: str((pd.Timestamp(t) + pd.Timedelta("9h")).date())
    days = A.time_utc.map(day)
    old_days = set(pd.concat([pd.read_csv(HERE / f"tables/step_{f}_key.csv", dtype=str) for f in "rstuv"]).time_utc.map(day))
    V = pd.read_csv(HERE / "tables/step_v_key.csv", dtype=str)

    def row(group, r):
        return dict(group=group, source=r.source, id=r.id, time_utc=r.time_utc, side=r.side, p_tf=r.p_tf, p_px=r.p_px, k36_t12=r.k36_t12, k36_v=r.k36_v, cross_before24=r.cross_before24, above_share24=r.above_share24, **{c: getattr(r, c) for c in WC})
    old = []
    for n, x in enumerate(V[V.name.isin([f"V{i:02d}" for i in range(1, 13)] + ["V19"])].itertuples(), 1):
        old.append(dict(name=f"W{n:02d}", **row("手順V の " + x.name, next(A[A.id == x.id].itertuples()))))
    picked = [A[A.id == o["id"]].iloc[0] for o in old]; new = []
    types = [("もみ合いに変わった○", (A.k36_v == "○") & (A.k36_w == "もみ合い"), 3),
             ("大きい足でなくなった", (A.k36_v == "大きい足で抜けた") & (A.k36_w != "大きい足"), 3),
             ("big_bar24 が付いた", (A.big_bar24.astype(str) == "1") & (A.k36_w == "大きい足") & (A.k36_v != "大きい足で抜けた"), 3),
             (WT.ONCE, A.k36_w == WT.ONCE, 2)]
    for word, mask, n in types:
        rows = list(A.index[mask]); pool = [i for i in rows if days[i] not in old_days]; print(word, "の行数", len(rows), "候補(前の絵と別の日)", len(pool))
        for k in range(min(n, len(pool))):
            mid = int((k + .5) * len(pool) / min(n, len(pool)))

            def free(i):
                r = A.iloc[i]
                return all(day(r.time_utc) != day(p.time_utc) and (r.p_tf, r.p_px) != (p.p_tf, p.p_px) for p in picked)
            hit = next((pool[j] for j in sorted(range(len(pool)), key=lambda j: (abs(j - mid), j)) if free(pool[j])), None)
            if hit is None: break
            picked.append(A.iloc[hit]); new.append(row(word, next(A.iloc[[hit]].itertuples())))
    out = old + [dict(name=f"W{14 + i:02d}", **x) for i, x in enumerate(new)]
    assert len(out) == 24, len(out)
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out)[["name", "id", "group", "k36_v", "k36_w"]].to_string(index=False))


def draw(d, r, suf, work, name):
    Pp = pd.read_csv(HERE / f"tables/step_p_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    x = WT.pre_bars(d, r, next(Pp[Pp.id == r.id].itertuples()))
    m, tf = x["m"], x["tf"]
    banner, level = L.banner, L.level

    def with_w(lines, w):
        head = (f"{name}  手順W: k36_w={r.k36_w}   (k36_v={r.k36_v} / k36_t12={r.k36_t12})   holds_n={r.holds_n}   bars_break_to_hold_last={r.bars_break_to_hold_last or '—'}本({SP.I.TFJ[tf]}足)", SP.RED, 17)
        more = (f"chop_w={r.chop_w}(chop_share={r.chop_share} / chop_cross={r.chop_cross}: またぎ {r.cross_before24}回)   big_break_w={r.big_break_w}(break_bar_share24={r.break_bar_share24})   big_bar24={r.big_bar24}({r.bb24_bar_atr}倍・割合{r.bb24_bar_share})   cross_after={r.cross_after}", COL, 15)
        return banner([head, more] + lines[1:], w)

    def with_big(ax, n, y, text, col, ls="-", lw=1.4, va="bottom"):
        level(ax, n, y, text, col, ls, lw, va)
        if r.big_bar24 != 1 or not text.startswith("調べた線 "): return
        j = x["best"][2] - (m["n"] - n)
        if j >= 0:
            ax.axvspan(j - .5, j + .5, color=COL, alpha=.3, zorder=1)
            ax.text(j, .14, "大きい足\n(big_bar24)", transform=ax.get_xaxis_transform(), ha="center", va="bottom", color=COL, fontsize=12, zorder=9, bbox=dict(fc="white", ec="none", alpha=.85, pad=1))
    L.banner, L.level = with_w, with_big
    try: VP.draw(d, r, suf, work, name)
    finally: L.banner, L.level = banner, level


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(VP.VT.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); SP.OUT.mkdir(parents=True, exist_ok=True); T = {}
        for name, suf, i in zip(K["name"], K.source, K.id):
            if name not in sys.argv[3:]: continue
            if suf not in T:
                t = table(suf)
                for c in ("big_bar24",): t[c] = t[c].map(lambda v: 1 if str(v) == "1" else 0)
                T[suf] = t
            draw(d, next(T[suf][T[suf].id == i].itertuples()), suf, work, name)
