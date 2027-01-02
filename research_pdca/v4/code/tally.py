"""python -B tally.py : funnel / only-one-gate-removed / variants / frequency from tables/chunks. NO outcomes (entry counts only)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v4                                                  # noqa: E402
from v4 import pd, FLAGS, ORDER, ALT, NAME, entries_of     # noqa: E402

A = v4.read_moments(["size", "cid", "type", "sg", "time_utc", "line_tf", "brk", "naxes", "retest"] + FLAGS + list(ALT))
T = HERE / "tables"
YEARS = {"2022": ("2022-02-11", "2023-01-01"), "2023": ("2023-01-01", "2024-01-01"), "2024(1月)": ("2024-01-01", "2024-02-01"),
         "全体": ("2022-02-11", "2024-02-01")}
HEAD = f"# {v4.BANNER}\n# 実験。勝ち負けは計算していない(入りの本数だけ)。観測専用 / READY通知不可 / 売買未使用。\n"


def save(name, rows):
    with open(T / name, "w", encoding="utf-8") as f:
        f.write(HEAD); pd.DataFrame(rows).to_csv(f, index=False)


def span(X, y):
    a, z = YEARS[y]
    return X[(X.time_utc >= a) & (X.time_utc < z)]


def weeks(y):
    a, z = map(pd.Timestamp, YEARS[y])
    return (z - a).days / 7, len(pd.bdate_range(a, z - pd.Timedelta("1D")))


fun, only, var, freq, axes = [], [], [], [], []
for size in ("BIG", "SMALL"):
    for y in YEARS:
        S = span(A[A["size"] == size], y)
        final = entries_of(S)
        ok = pd.Series(True, index=S.index)
        fun.append(dict(size=size, year=y, order=0, gate="候補(線・型)", name="抜けた線と首を抜けた型の全部", remain=S.cid.nunique(), removed=0))
        prev = S.cid.nunique()
        for n, g in enumerate(FLAGS, 1):
            ok &= S[g].astype(bool); now = S[ok].cid.nunique()
            fun.append(dict(size=size, year=y, order=n, gate=g, name=NAME[g], remain=now, removed=prev - now)); prev = now
        fun.append(dict(size=size, year=y, order=len(FLAGS) + 1, gate="同じ分は1回", name="同じ向き同じ分の重なりを除く(AI)", remain=len(final), removed=prev - len(final)))
        w, days = weeks(y)
        freq.append(dict(size=size, year=y, entries=len(final), per_week=round(len(final) / w, 3), per_day=round(len(final) / days, 3),
                         target="週1回" if size == "BIG" else "1日数回"))
        # each gate: how many candidates it lets through alone, and how many more entries without it
        base = S[S.A_time.astype(bool) & S.A_geo.astype(bool)]
        for g in FLAGS:
            B = base[base.retest == 1] if g == "K43" else base          # K43 only exists for return entries
            alone = B[B[g].astype(bool)].cid.nunique()
            only.append(dict(size=size, year=y, gate=g, name=NAME[g], entries_now=len(final), entries_without_this_gate=len(entries_of(S, drop=g)),
                             more=len(entries_of(S, drop=g)) - len(final),
                             stops_alone_pct=round(100 * (1 - alone / max(1, B.cid.nunique())), 1)))
        for flag, text in ALT.items():
            g = flag.split("_")[0]
            var.append(dict(size=size, year=y, change=flag, what=text, entries_now=len(final), entries_with_change=len(entries_of(S, subst={g: flag}))))
        P = S[S[[g for g in FLAGS if g != "K30"]].all(axis=1)].sort_values(["cid", "naxes", "time_utc"], ascending=[True, False, True]).drop_duplicates("cid")
        for k in range(4):
            axes.append(dict(size=size, year=y, axes=k, lines_passing_every_other_gate=int((P.naxes == k).sum()),
                             K30="見送り" if k < 2 else "候補" if k == 2 else "本命"))
# how far the best moment of each line is from passing everything, and what happens when gates are removed one after another
mins, ladder = [], []
for size in ("BIG", "SMALL"):
    S = A[(A["size"] == size)]
    fail = len(FLAGS) - S[FLAGS].astype(int).sum(axis=1)
    mf = S.assign(fail=fail).groupby("cid").fail.min()
    for k, n in mf.value_counts().sort_index().items():
        mins.append(dict(size=size, gates_failed_at_the_best_moment=int(k), lines=int(n)))
    removed, w = [], weeks("全体")[0]
    R = S[S.A_time.astype(bool) & S.A_geo.astype(bool)]
    target = dict(BIG=1.0, SMALL=10.0)[size]                        # "several a day" read as 2 a day = 10 a week (AI)
    while True:
        n = len(entries_of(R, subst=None)) if not removed else len(R[R[[g for g in FLAGS if g not in removed]].all(axis=1)].sort_values("time_utc").drop_duplicates("cid").drop_duplicates(["sg", "time_utc"]))
        ladder.append(dict(size=size, gates_removed=len(removed), last_removed=removed[-1] if removed else "", name=NAME[removed[-1]] if removed else "",
                           entries=n, per_week=round(n / w, 2)))
        left = [g for g in ORDER if g not in removed]
        if n / w >= target or not left: break
        fails = (~R[left].astype(bool))
        nf = fails.sum(axis=1)
        keep = nf == nf.min() if nf.min() > 0 else nf <= 1
        removed.append(str(fails[keep].sum().idxmax()))              # the gate most often missing among the closest moments
save("min_fail.csv", mins); save("ladder.csv", ladder)
print(pd.DataFrame(mins).to_string(index=False)); print(pd.DataFrame(ladder).to_string(index=False))
save("funnel.csv", fun); save("only_removed.csv", only); save("variants.csv", var); save("frequency.csv", freq); save("axes.csv", axes)
F = pd.DataFrame(fun)
print(F[F.year == "全体"].pivot(index=["order", "gate"], columns="size", values="remain").to_string())
print(pd.DataFrame(freq).to_string(index=False))
O = pd.DataFrame(only); print(O[O.year == "全体"][["size", "gate", "more", "stops_alone_pct"]].to_string(index=False))
V = pd.DataFrame(var); print(V[V.year == "全体"][["size", "change", "entries_now", "entries_with_change"]].to_string(index=False))
X = pd.DataFrame(axes); print(X[X.year == "全体"].to_string(index=False))
print("entries all", len(entries_of(A)), "moments", len(A), "lines", A.groupby("size").cid.nunique().to_dict())
