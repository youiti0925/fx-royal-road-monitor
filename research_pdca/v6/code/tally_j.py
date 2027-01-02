"""実験。観測専用 / READY通知不可 / 売買未使用。v6j の表(勝ち負け・出方は計算しない)。 python -B tally_j.py DIR(DIR/extra.csv = v6j.py calc)"""
import sys, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6j                                                   # noqa: E402
from v6j import v6i, np, pd                                  # noqa: E402
import tally_i, tally_h                                      # noqa: E402

tally, T, WK, MONTHS, read = tally_i.tally, tally_i.T, tally_i.WK, tally_i.MONTHS, tally_i.read
v6b = v6i.v6b


def variant(N, line):
    """line=False: v6i と同じ。line=True: K56 と損切りに stop_line を使う。ほかの止め方と型ごと1回は同じ。"""
    M = N.copy()
    if line:
        risk = M.stop_line_pips; tp = 100 * M.sg * (M.target - M.entry)
        M["rr"] = np.where((risk > 0) & M.target.notna(), (tp / risk).round(2), 0.0)
        M["K56"] = (M.target.notna() & (risk > 0) & (tp / risk >= 2.0 - 1e-9)).astype(int)
        M["ans_K56"] = np.where(M.K56 == 1, "○", "×")
        M["stop"], M["stop_pips"] = M.stop_line, M.stop_line_pips
    M = tally_i.new_entries(M)
    return M


def main(folder):
    A = read("all_moments_i_new").drop(columns=["name", "stopped_by", "result"])
    X = pd.read_csv(Path(folder) / "extra.csv", dtype={"cid": str})
    N = A.merge(X.drop(columns=["source", "size", "sg"]), on=["cid", "k"], how="left", validate="one_to_one")
    assert N.stop_line.notna().all() and len(N) == len(A) == len(X) and (abs(N.entry - N.entry_e) < .0015).all()
    N["stop_swing"], N["stop_swing_pips"] = N.stop, N.stop_pips
    N["side"] = np.where(N.sg > 0, "買い", "売り")
    sw, ln = variant(N, False), variant(N, True)
    ident = ["source", "size", "sg", "time_utc", "entry", "stop", "target", "rr"]
    was = read("entries_i_new").sort_values(["time_utc", "source", "size"]).reset_index(drop=True)
    now = sw[sw.result == "入る"].sort_values(["time_utc", "source", "size"]).reset_index(drop=True)
    assert len(was) == len(now) and all((was[a].astype(str) == now[a].astype(str)).all() for a in ident), "swing の形が v6i と違う"
    old = read("entries_i"); old = old[old.source.isin(["turn", "breakout", "retest"])]
    print("swing の形: v6i の型の入り", len(now), "+ 今まで", len(old), "=", len(now) + len(old))
    key = ["source", "size", "sg", "k"]
    ln["name"] = ""
    E = ln[ln.result == "入る"].sort_values(["time_utc", "size", "source"])
    ln.loc[E.index, "name"] = [f"J{i + 1:03d}" for i in range(len(E))]
    E = ln.loc[E.index].copy()
    had = {tuple(r): n for *r, n in was[key + ["name"]].values.tolist()}
    E["v6i_name"] = [had.get(tuple(r), "") for r in E[key].values.tolist()]
    E["entry_to_line"] = E.chase; E["entry_strategy"] = E.source
    tally.save(T / "entries_j_line_new.csv", E.to_dict("records"))
    tally.save(T / "all_moments_j.csv", ln.assign(result_swing=sw.sort_index().result, stopped_by_swing=sw.sort_index().stopped_by).to_dict("records"))
    # v6i の 43 回: 残る/落ちる
    pos = {tuple(r): i for i, r in zip(ln.index, ln[key].values.tolist())}
    ch = [dict(v6i_name=q["name"], source=q.source, size=q["size"], time_jst=q.time_jst, line_variant="そのまま", why="今までの入り(損切りは変えない)",
               stop_swing_pips=q.stop_pips, stop_line_pips=None) for _, q in old.iterrows()]
    for _, q in was.iterrows():
        r = ln.loc[pos[tuple(q[a] for a in key)]]
        ch.append(dict(v6i_name=q["name"], source=q.source, size=q["size"], time_jst=q.time_jst,
                       line_variant="残る(損切りが変わる)" if r.result == "入る" else "落ちる", why="" if r.result == "入る" else (r.stopped_by or r.result),
                       stop_swing_pips=r.stop_swing_pips, stop_line_pips=r.stop_line_pips))
    tally.save(T / "changes_j.csv", ch)
    print(pd.DataFrame(ch).line_variant.value_counts().to_dict())
    print(pd.DataFrame(ch)[pd.DataFrame(ch).line_variant == "落ちる"].groupby(["size", "why"]).size().to_dict())
    keys = ["source", "size", "sg", "time_utc", "stop_pips"]
    Z = pd.concat([old[keys + ["name"]], E[keys + ["name"]]], ignore_index=True).sort_values("time_utc")
    freq, dist, mo, funnel = [], [], [], []
    for src in ("turn", "breakout", "retest", "tri", "retouch", "全部"):
        e = Z if src == "全部" else Z[Z.source == src]
        for size in ("BIG", "SMALL", "両方"):
            x = e if size == "両方" else e[e["size"] == size]
            freq.append(dict(source=src, size=size, entries=len(x), buy=int((x.sg > 0).sum()), sell=int((x.sg < 0).sum()), per_week=round(len(x) / WK, 2),
                             per_day=round(len(x) / WK / 5, 2), target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size]))
            m = x.time_utc.str[:7].value_counts()
            mo.append(dict(source=src, size=size, **{k: int(m.get(k, 0)) for k in MONTHS}))
    for src in ("turn", "breakout", "tri", "retouch"):
        for size in ("BIG", "SMALL"):
            dist.append(dict(variant="line", source=src, size=size, **tally_h.shape(Z[(Z.source == src) & (Z["size"] == size)].stop_pips)))
            if src in ("tri", "retouch"):
                dist.append(dict(variant="swing(v6i)", source=src, size=size, **tally_h.shape(now[(now.source == src) & (now["size"] == size)].stop_pips)))
    for nm, M in (("swing(v6i)", sw), ("line", ln)):
        for src in ("tri", "retouch"):
            for size in ("BIG", "SMALL"):
                x = M[(M.source == src) & (M["size"] == size)]
                row = dict(variant=nm, source=src, size=size, candidates=len(x))
                for g in v6b.STOPS: row[f"{g}×"] = int(x.stopped_by.str.split(";").apply(lambda s: g in s).sum())
                row.update(stopped=int((x.result == "見送り").sum()), second_in_pattern=int((x.result == "同じ型の2回目").sum()), entries=int((x.result == "入る").sum()))
                funnel.append(row)
    for n_, v in (("frequency_j", freq), ("dist_j", dist), ("months_j", mo), ("funnel_j", funnel)):
        tally.save(T / f"{n_}.csv", v); print("==", n_); print(pd.DataFrame(v).to_string(index=False))
    print("型の入り(line)", len(E), "v6i にもある", int((E.v6i_name != "").sum()), "新しい", int((E.v6i_name == "").sum()), "合計", len(Z))
    print("線の損切り pips(型の入り line)", tally_h.shape(E.stop_pips), "入る値段が線の内側", int(E.entry_inside.sum()), "5pips未満の損切り", int((E.stop_pips < 5).sum()), "buf", tally_h.shape(E.buf_pips))
    print("両方の距離(全候補) swing", tally_h.shape(N.stop_swing_pips), "line", tally_h.shape(N.stop_line_pips), "line<=0", int((N.stop_line_pips <= 0).sum()),
          "line のほうが遠い", int((N.stop_line_pips > N.stop_swing_pips).sum()))
    L = pd.read_csv(HERE / "LOOK_I_BY_DESIGNER.csv", comment="#")
    nm = [c_ for c_ in L.columns if c_ in ("sheet", "name")][0]
    J = L.merge(N.merge(was[key + ["name"]].rename(columns={"name": "i_name"}), on=key)[["i_name", "thin", "thin_ratio", "leg_before", "stop_swing_pips", "stop_line_pips"]],
                left_on=nm, right_on="i_name", how="left")
    J["in_line"] = J.i_name.isin(E.v6i_name).map({True: "残る", False: "落ちる"})
    tally.save(T / "regression_j.csv", J.to_dict("records")); print(J.drop(columns=["reason", "i_name"], errors="ignore").to_string(index=False))
    print("thin", E.thin.value_counts().to_dict(), "leg_before(line)", tally_h.shape(E.leg_before))


if __name__ == "__main__":
    main(sys.argv[1])
