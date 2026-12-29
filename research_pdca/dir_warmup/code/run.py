"""実験・点検用。python -B run.py join|count|cut|start : つなぎ目の確かめ / 向きが変わった場面の数 / 後の足を消す確かめ。結果は数えない。"""
import sys, gzip
from collections import deque
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import warm                                               # noqa: E402
from warm import np, pd, gen, upper                       # noqa: E402

TAB = HERE / "tables"
SCV2 = ROOT / "research_pdca/scenes_v2/tables"


def join():
    for f, head in (("fxcm_m1_old/USDJPY_m1_2021", False), ("fxcm_m1/USDJPY_m1_2022", True)):
        with gzip.open(ROOT / f"data/ohlc/{f}.csv.gz", "rt", encoding="utf-8-sig") as fh:
            h = next(fh).strip()
            rows = [next(fh) for _ in range(3)] if head else list(deque(fh, 3))
        print(f, "|", h); print("".join(rows), end="")
    old = warm.old_h1(); cur = warm.h1_bars(warm.current_m1())
    print("old H1", len(old), old.end.iloc[0], "->", old.end.iloc[-1], "| current H1", len(cur), cur.end.iloc[0], "->", cur.end.iloc[-1])
    print("overlap H1:", int((cur.t <= old.t.iloc[-1]).sum()), "| gap at join:", cur.t.iloc[0] - old.t.iloc[-1])
    D, W = warm.build()
    s = lambda x: x.to_string(index=False)
    print("daily at join"); print(s(D[(D.t >= "2021-12-28") & (D.t <= "2022-01-07")]))
    print("weekly at join"); print(s(W[(W.t >= "2021-12-13") & (W.t <= "2022-01-17")]))
    # same as the existing upper_fix bars inside the development period?
    m1 = gen.load_m1()
    F = upper.frames(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    for name, mine, ex in (("D", D, F["D"]), ("W", W, F["W"])):
        a = mine.set_index("t")[list("ohlc")]; b = ex.set_index("t")[list("ohlc")]
        k = b.index.intersection(a.index); diff = (a.loc[k] - b.loc[k]).abs().max(axis=1)
        print(name, "existing bars", len(b), "found", len(k), "different:", [(str(i.date()), round(float(v), 3)) for i, v in diff[diff > 1e-9].items()])
    # holes and day boundary
    for name, x in (("old", old), ("current", cur)):
        g = x.t.diff(); big = x[g > pd.Timedelta("54h")]
        print(name, "holes > 54h (start JST of first bar after, length):", [(str(t.date()), str(g[i])) for i, t in big.t.items()])
    for y in (2015, 2021, 2023):
        m = warm.read_old(y) if y < 2022 else warm.current_m1()
        for month in (1, 7):
            q = m[(m.t.dt.year == y) & (m.t.dt.month == month) & (m.t.dt.dayofweek == 6)]
            print("first Sunday minute UTC", y, month, q.t.iloc[0] if len(q) else None)
    r = D.h - D.l
    print("largest daily ranges"); print(s(D.assign(range=r).nlargest(6, "range")[["t", "o", "h", "l", "c", "range"]]))
    D, W = D[D.end <= "2024-02-01"], W[W.end <= "2024-02-01"]      # drop the unfinished last day / week
    D[["t", "end", *"ohlc"]].to_csv(TAB / "daily_bars.csv", index=False, float_format="%.3f")
    W[["t", "end", *"ohlc"]].to_csv(TAB / "weekly_bars.csv", index=False, float_format="%.3f")
    print("D", len(D), D.t.iloc[0].date(), D.t.iloc[-1].date(), "| W", len(W), W.t.iloc[0].date(), W.t.iloc[-1].date())


def count():
    m1 = gen.load_m1()
    F = upper.frames(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    old = dict(W=F["W"], D=F["D"])
    D, W = warm.build(); new = dict(W=W, D=D)
    D17, W17 = D[D.t >= "2017-01-01"].reset_index(drop=True), W[W.t >= "2017-01-01"].reset_index(drop=True)
    memo = {}

    def state(tag, x, T):
        n = int(np.searchsorted(x.end.values, np.datetime64(T), side="right"))
        if (tag, n) not in memo: memo[tag, n] = upper.dir_owner(x.iloc[:n])["state"]
        return memo[tag, n]
    rows = []
    for size in ("BIG", "SMALL"):
        S = pd.read_csv(SCV2 / f"scenes_{size}.csv", dtype=str, keep_default_na=False)
        for k, r in S.iterrows():
            T = pd.Timestamp(r.time_utc); q = dict(size=size, row=k, time_utc=r.time_utc, side=r.side)
            for tf in ("W", "D"):
                q[tf + "_old"] = state("o" + tf, old[tf], T); q[tf + "_new"] = state("n" + tf, new[tf], T)
                q[tf + "_from2017"] = state("s" + tf, dict(W=W17, D=D17)[tf], T)
            rows.append(q)
    d = pd.DataFrame(rows); d.to_csv(TAB / "scene_dirs.csv", index=False)
    word = {1: "up", -1: "down", 0: "unknown"}
    out = []
    for size, g in list(d.groupby("size")) + [("ALL", d)]:
        for tf in ("W", "D"):
            o, n = g[tf + "_old"], g[tf + "_new"]
            q = dict(size=size, tf=tf, scenes=len(g), changed=int((o != n).sum()))
            for a in (0, 1, -1):
                for b in (1, -1, 0):
                    if a != b: q[f"{word[a]}_to_{word[b]}"] = int(((o == a) & (n == b)).sum())
            q.update(old_unknown=int((o == 0).sum()), new_unknown=int((n == 0).sum()), differs_if_start_2017=int((g[tf + "_from2017"] != n).sum()))
            out.append(q)
    t = pd.DataFrame(out); t.to_csv(TAB / "change_counts.csv", index=False)
    print(t.to_string(index=False))


def cut():
    rng = np.random.default_rng(20270102 + 1)
    rows = []
    for size in ("BIG", "SMALL"):
        S = pd.read_csv(SCV2 / f"scenes_{size}.csv", dtype=str, keep_default_na=False)
        for k in np.sort(rng.choice(len(S), 10, replace=False)):
            T = pd.Timestamp(S.time_utc.iloc[k])
            W, D = warm.frames(T)                      # all data, cut by time
            d2, w2 = warm.build(T)                     # later minutes / bars deleted before building
            same_bars = W.equals(w2) and D.equals(d2)
            a = warm.direction_at(T); b = dict(W=warm.describe(w2), D=warm.describe(d2))
            rows.append(dict(size=size, row=int(k), time_utc=str(T), W=a["W"]["word"], D=a["D"]["word"], same_bars=same_bars, same_direction=repr(a) == repr(b),
                             last_bar_end_le_T=bool(W.end.max() <= T and D.end.max() <= T)))
    r = pd.DataFrame(rows); r.to_csv(TAB / "cutcheck.csv", index=False)
    print(r.to_string(index=False))
    print("identical:", int((r.same_bars & r.same_direction).sum()), "/", len(r))


def start():
    """does the answer depend on where the warm-up starts? + scenes whose direction has no line (base) to flip it."""
    D, W = warm.build(); full = dict(W=W, D=D)
    T = pd.concat([pd.read_csv(SCV2 / f"scenes_{s}.csv", usecols=["time_utc"]) for s in ("BIG", "SMALL")]).time_utc
    res, rows = {}, []
    for year in (2015, 2016, 2017, 2018, 2019, 2020, 2021):
        for tf in ("W", "D"):
            x = full[tf]; x = x[x.t >= f"{year}-01-01"].reset_index(drop=True); memo = {}
            got = []
            for t in T:
                n = int(np.searchsorted(x.end.values, np.datetime64(pd.Timestamp(t)), side="right"))
                if n not in memo: r = upper.dir_owner(x.iloc[:n]); memo[n] = (r["state"], r["base"])
                got.append(memo[n])
            res[tf, year] = got; ref = res[tf, 2015]
            rows.append(dict(tf=tf, start=year, scenes=len(got), state_differs_from_2015=sum(a[0] != b[0] for a, b in zip(got, ref)),
                             unknown=sum(a[0] == 0 for a in got), up=sum(a[0] == 1 for a in got), down=sum(a[0] == -1 for a in got),
                             has_direction_but_no_line=sum(a[0] != 0 and a[1] is None for a in got)))
    t = pd.DataFrame(rows); t.to_csv(TAB / "start_year.csv", index=False); print(t.to_string(index=False))


if __name__ == "__main__":
    dict(join=join, count=count, cut=cut, start=start)[sys.argv[1]]()
