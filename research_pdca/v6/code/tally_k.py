"""実験。観測専用 / READY通知不可 / 売買未使用。v6k の表(勝ち負け・出方は計算しない)。 python -B tally_k.py DIR(DIR/bar.csv = v6k.py calc)"""
import sys, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import tally_i                                               # noqa: E402
from tally_i import np, pd                                   # noqa: E402

tally, T, WK, MONTHS, read, v6b = tally_i.tally, tally_i.T, tally_i.WK, tally_i.MONTHS, tally_i.read, tally_i.v6b
KEY = ["source", "size", "sg", "k"]


def variant(N, how):
    M = N.copy()
    if how != "swing":
        col, pips = dict(line=("stop_line", "stop_line_pips"), bar=("stop_bar_price", "stop_bar_pips"))[how]
        risk = M[pips]; tp = 100 * M.sg * (M.target - M.entry)
        ok = M.target.notna() & (risk > 0)
        M["rr"] = np.where(ok, (tp / risk).round(2), 0.0)
        M["K56"] = (ok & (tp / risk >= 2.0 - 1e-9)).astype(int)
        M["ans_K56"] = np.where(M.K56 == 1, "○", "×")
        M["stop"], M["stop_pips"] = M[col], M[pips]
    M = tally_i.new_entries(M)
    return M


def main(folder):
    A = read("all_moments_j").drop(columns=["name", "stopped_by", "result", "result_swing", "stopped_by_swing"])
    # all_moments_j の stop / K56 は line の値。元(swing)へ戻してから3通りを作る
    I = read("all_moments_i_new")[["cid", "k", "stop", "stop_pips", "rr", "K56", "ans_K56"]]
    A = A.drop(columns=["stop", "stop_pips", "rr", "K56", "ans_K56"]).merge(I, on=["cid", "k"], validate="one_to_one")
    B = pd.read_csv(Path(folder) / "bar.csv", dtype={"cid": str})
    N = A.merge(B, on=["cid", "k"], validate="one_to_one")
    assert len(N) == len(A) == len(B)
    V = {h: variant(N, h) for h in ("swing", "line", "bar")}
    E = {}
    for h, M in V.items():
        x = M[M.result == "入る"].sort_values(["time_utc", "size", "source"]).copy()
        x["entry_to_line"] = x.chase; x["entry_strategy"] = x.source
        E[h] = x
    # 前の2つが同じか
    for h, f in (("swing", "entries_i_new"), ("line", "entries_j_line_new")):
        was = read(f)
        a = sorted(map(tuple, was[KEY + ["stop", "rr"]].astype(str).values.tolist())); b = sorted(map(tuple, E[h][KEY + ["stop", "rr"]].astype(str).values.tolist()))
        assert a == b, (h, len(a), len(b))
    old = read("entries_i"); old = old[old.source.isin(["turn", "breakout", "retest"])].copy()
    print("swing = v6i の型", len(E["swing"]), "line = v6j の型", len(E["line"]), "bar", len(E["bar"]), "今まで", len(old))
    E["bar"]["name"] = [f"K{i + 1:03d}" for i in range(len(E["bar"]))]
    jn = read("entries_j_line_new")
    had = {tuple(r): n for *r, n in jn[KEY + ["name"]].values.tolist()}
    E["bar"]["j_name"] = [had.get(tuple(r), "") for r in E["bar"][KEY].values.tolist()]
    tally.save(T / "entries_k_bar_new.csv", E["bar"].to_dict("records"))
    tally.save(T / "all_moments_k.csv", V["bar"].assign(result_line=V["line"].sort_index().result, result_swing=V["swing"].sort_index().result).to_dict("records"))
    keys = ["source", "size", "sg", "time_utc", "stop_pips"]
    freq, mo, dist, funnel = [], [], [], []
    for h in ("swing", "line", "bar"):
        Z = pd.concat([old[keys], E[h][keys]], ignore_index=True)
        for src in ("turn", "breakout", "retest", "tri", "retouch", "全部"):
            e = Z if src == "全部" else Z[Z.source == src]
            for size in ("BIG", "SMALL", "両方"):
                x = e if size == "両方" else e[e["size"] == size]
                freq.append(dict(variant=h, source=src, size=size, entries=len(x), buy=int((x.sg > 0).sum()), sell=int((x.sg < 0).sum()), per_week=round(len(x) / WK, 2),
                                 per_day=round(len(x) / WK / 5, 2), target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size]))
                m = x.time_utc.str[:7].value_counts()
                mo.append(dict(variant=h, source=src, size=size, **{k: int(m.get(k, 0)) for k in MONTHS}))
        x = E[h]; k = x.k.astype(int).values
        for src in ("tri", "retouch", "型の入り全部"):
            for size in ("BIG", "SMALL", "両方"):
                y = x if src == "型の入り全部" else x[x.source == src]
                if size != "両方": y = y[y["size"] == size]
                if not len(y): continue
                reached = np.where(y.sg > 0, y.signal_extreme <= y.stop, y.signal_extreme >= y.stop)
                dist.append(dict(variant=h, source=src, size=size, n=len(y), stop_median=round(y.stop_pips.median(), 1), stop_min=y.stop_pips.min(), stop_max=y.stop_pips.max(),
                                 signal_bar_reached_stop=int(reached.sum()), stop_per_atr_median=round((y.stop_pips / y.atr_pips).median(), 2),
                                 under_5pips=int((y.stop_pips < 5).sum())))
        M = V[h]
        for src in ("tri", "retouch"):
            for size in ("BIG", "SMALL"):
                y = M[(M.source == src) & (M["size"] == size)]
                row = dict(variant=h, source=src, size=size, candidates=len(y))
                for g in v6b.STOPS: row[f"{g}×"] = int(y.stopped_by.str.split(";").apply(lambda s: g in s).sum())
                row.update(stopped=int((y.result == "見送り").sum()), second_in_pattern=int((y.result == "同じ型の2回目").sum()), entries=int((y.result == "入る").sum()))
                funnel.append(row)
    for n_, v in (("frequency_k", freq), ("months_k", mo), ("dist_k", dist), ("funnel_k", funnel)):
        tally.save(T / f"{n_}.csv", v)
    F = pd.DataFrame(freq); print(F[(F.source.isin(["tri", "retouch", "全部"]))].drop(columns="target").to_string(index=False))
    M_ = pd.DataFrame(mo); print(M_[M_.source == "全部"].to_string(index=False))
    print(pd.DataFrame(dist).to_string(index=False)); print(pd.DataFrame(funnel).to_string(index=False))
    # v6j の line の82回
    ln_bar = V["bar"]; pos = {tuple(r): i for i, r in zip(ln_bar.index, ln_bar[KEY].values.tolist())}
    ch = [dict(j_name="", source=q.source, size=q["size"], time_jst=q.time_jst, bar_variant="そのまま", why="今までの入り(損切りは変えない)", stop_line_pips=None, stop_bar_pips=q.stop_pips)
          for _, q in old.iterrows()]
    for _, q in jn.sort_values("name").iterrows():
        r = ln_bar.loc[pos[tuple(q[a] for a in KEY)]]
        why = "" if r.result == "入る" else (r.stopped_by or r.result)
        ch.append(dict(j_name=q["name"], source=q.source, size=q["size"], time_jst=q.time_jst, bar_variant="残る" if r.result == "入る" else "落ちる", why=why,
                       stop_line_pips=r.stop_line_pips, stop_bar_pips=r.stop_bar_pips))
    tally.save(T / "changes_k.csv", ch)
    C = pd.DataFrame(ch); print(len(C), C.bar_variant.value_counts().to_dict()); print(C[C.bar_variant == "落ちる"].groupby(["size", "why"]).size().to_dict())
    print("bar の型の入り", len(E["bar"]), "J(v6j)にもある", int((E["bar"].j_name != "").sum()), "新しい", int((E["bar"].j_name == "").sum()))
    L = pd.read_csv(HERE / "LOOK_J_BY_DESIGNER.csv", comment="#")
    rows = []
    for q in L.to_dict("records"):
        j = jn[jn["name"] == q["picture"]].iloc[0]
        r = ln_bar.loc[pos[tuple(j[a] for a in KEY)]]
        rows.append(dict(q, source=r.source, size=r["size"], bar_variant="残る" if r.result == "入る" else "落ちる", why="" if r.result == "入る" else (r.stopped_by or r.result),
                         stop_swing_pips=r.stop_swing_pips, stop_line_pips=r.stop_line_pips, stop_bar_pips=r.stop_bar_pips, bar_from=r.bar_from, bar_vs_swing=r.bar_vs_swing,
                         rr_bar=r.rr, stop_per_atr=round(r.stop_bar_pips / r.atr_pips, 2)))
    tally.save(T / "regression_k.csv", rows); print(pd.DataFrame(rows).drop(columns="reason").to_string(index=False))
    print("bar_vs_swing(bar の型の入り)", E["bar"].bar_vs_swing.value_counts().to_dict(), "全候補", N.bar_vs_swing.value_counts().to_dict())
    print("bar の損切りが線/足のどちら", E["bar"].bar_from.value_counts().to_dict())


if __name__ == "__main__":
    main(sys.argv[1])
