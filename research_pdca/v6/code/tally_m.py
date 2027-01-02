"""実験。観測専用 / READY通知不可 / 売買未使用。v6m の表(勝ち負け・出方は計算しない)。 python -B tally_m.py DIR(DIR/tp_BIG.csv, tp_SMALL.csv = v6m.py calc)"""
import sys, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import tally_l                                               # noqa: E402
from tally_l import np, pd, tally, T, WK, MONTHS, read, KEY, retarget   # noqa: E402

YES = "J003 J020 J026 J042 J065 K009 K014 K022 K046".split()


def main(folder):
    A = read("all_moments_k").drop(columns=["result_line", "result_swing", "stopped_by", "result"])
    B = pd.concat([pd.read_csv(Path(folder) / f"tp_{s}.csv", dtype={"cid": str}) for s in ("BIG", "SMALL")], ignore_index=True)
    N = retarget(A, B, "tp1")
    E = N[N.result == "入る"].sort_values(["time_utc", "size", "source"]).copy()
    E["entry_to_line"] = E.chase; E["entry_strategy"] = E.source
    E["name"] = [f"M{i + 1:03d}" for i in range(len(E))]
    kk = read("entries_k_bar_new"); jn = read("entries_j_line_new"); ll = read("entries_l_new")
    tabs = dict(J=jn, K=kk, L=ll)
    drawn = {}
    for look, tab in tabs.items():
        for p in pd.read_csv(HERE / f"LOOK_{look}_BY_DESIGNER.csv", comment="#").picture:
            drawn.setdefault(tuple(tab[tab["name"] == p][KEY].values[0]), []).append(p)
    for p in pd.read_csv(T / "entries_l_new.csv", comment="#").to_dict("records"):          # L は10枚とも描いた
        d = drawn.setdefault(tuple(p[a] for a in KEY), [])
        if p["name"] not in d: d.append(p["name"])
    E["drawn_before"] = ["+".join(drawn.get(tuple(r), [])) for r in E[KEY].values.tolist()]
    tally.save(T / "entries_m_new.csv", E.to_dict("records"))
    tally.save(T / "all_moments_m.csv", N.to_dict("records"))
    old = read("entries_i"); old = old[old.source.isin(["turn", "breakout", "retest"])].copy()
    keys = ["source", "size", "sg", "time_utc"]
    freq, mo = [], []
    for how, X in (("k", kk), ("m", E)):
        Z = pd.concat([old[keys], X[keys]], ignore_index=True)
        for src in ("turn", "breakout", "retest", "tri", "retouch", "全部"):
            e = Z if src == "全部" else Z[Z.source == src]
            for size in ("BIG", "SMALL", "両方"):
                x = e if size == "両方" else e[e["size"] == size]
                freq.append(dict(version=how, source=src, size=size, entries=len(x), buy=int((x.sg > 0).sum()), sell=int((x.sg < 0).sum()), per_week=round(len(x) / WK, 2),
                                 per_day=round(len(x) / WK / 5, 2), target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size]))
                m = x.time_utc.str[:7].value_counts()
                mo.append(dict(version=how, source=src, size=size, **{k: int(m.get(k, 0)) for k in MONTHS}))
    dist, kinds = [], []
    kN = N.merge(kk[["cid", "k"]], on=["cid", "k"])
    for group, X in (("k の入り59に利確1", kN), ("m の入り", E), ("全候補", N)):
        for size in ("BIG", "SMALL", "両方"):
            y = X if size == "両方" else X[X["size"] == size]
            if not len(y): continue
            dist.append(dict(group=group, size=size, n=len(y), tp_median=round(y.t_pips.median(), 1), tp_min=y.t_pips.min(), tp_max=y.t_pips.max(),
                             rr_median=round(y.rr.median(), 2), rr_min=y.rr.min(), rr_max=y.rr.max(), rr_20plus=int((y.rr >= 20).sum()), rr_2plus=int((y.rr >= 2).sum())))
        for (kd, nm), n in X.groupby(["tp1_kind", "tname"]).size().items():
            kinds.append(dict(group=group, kind=kd, target=nm, n=int(n), median_pips=round(X[(X.tp1_kind == kd) & (X.tname == nm)].t_pips.median(), 1)))
    for n_, v in (("frequency_m", freq), ("months_m", mo), ("dist_m", dist), ("target_names_m", kinds)):
        tally.save(T / f"{n_}.csv", v)
    pos = {tuple(r): i for i, r in zip(N.index, N[KEY].values.tolist())}
    mname = {tuple(r): n for *r, n in E[KEY + ["name"]].values.tolist()}

    def one(q):
        t = tuple(q[a] for a in KEY); r = N.loc[pos[t]]
        return r, dict(m_name=mname.get(t, ""), m_variant="残る" if r.result == "入る" else "落ちる", why="" if r.result == "入る" else (r.stopped_by or r.result),
                       tp1_kind=r.tp1_kind, tp1_name=r.tname, tp1_pips=r.t_pips, stop_bar_pips=r.stop_pips, rr_tp1=r.rr, near_m15_pips=r.near_m15,
                       tp2_pips=r.tp2_pips, rr_tp2=r.rr_mm, far_pips=r.far_pips, leg_tf=r.leg_tf, leg_with_entry=None if not r.leg_dir else int(r.leg_dir == r.sg),
                       leg_pips=r.leg_pips, leg_ext=r.leg_ext, leg_from_end_pct=r.leg_from_end_pct)
    ch = [dict(k_name="", source=q.source, size=q["size"], time_jst=q.time_jst, m_variant="そのまま", why="今までの入り(利確は変えない)") for _, q in old.iterrows()]
    for _, q in kk.sort_values("name").iterrows():
        ch.append(dict(k_name=q["name"], source=q.source, size=q["size"], time_jst=q.time_jst, **one(q)[1]))
    tally.save(T / "changes_m.csv", ch)
    rows = []
    for look, tab in tabs.items():
        for q in pd.read_csv(HERE / f"LOOK_{look}_BY_DESIGNER.csv", comment="#").to_dict("records"):
            r, o = one(tab[tab["name"] == q["picture"]].iloc[0])
            rows.append(dict(q, source=r.source, size=r["size"], time_jst=r.time_jst, **o))
    tally.save(T / "regression_m.csv", rows)
    pd.set_option("display.width", 300)
    F = pd.DataFrame(freq); print(F[F.source.isin(["tri", "retouch", "全部"])].drop(columns="target").to_string(index=False))
    M_ = pd.DataFrame(mo); print(M_[M_.source == "全部"].to_string(index=False))
    print(pd.DataFrame(dist).to_string(index=False)); print(pd.DataFrame(kinds).to_string(index=False))
    C = pd.DataFrame(ch); print(C.m_variant.value_counts().to_dict()); print(C[C.m_variant == "落ちる"].groupby(["size", "why"]).size().to_dict())
    print("m の型の入り", len(E), E.groupby(["source", "size", "sg"]).size().to_dict(), "k に無い", int((~E[KEY].apply(tuple, axis=1).isin(kk[KEY].apply(tuple, axis=1))).sum()))
    R = pd.DataFrame(rows)
    print(R[["picture", "grade", "size", "m_name", "m_variant", "why", "tp1_kind", "tp1_name", "tp1_pips", "stop_bar_pips", "rr_tp1", "near_m15_pips", "leg_with_entry", "leg_ext", "leg_from_end_pct"]].to_string(index=False))
    print(R.groupby(["grade", "m_variant"]).size().to_dict())
    print("leg(m の入り)", E[["name", "leg_dir", "sg", "leg_ext", "leg_from_end_pct"]].to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
