"""実験。観測専用 / READY通知不可 / 売買未使用。v6g の表(勝ち負け・出方は計算しない)。 python -B tally_g.py DIR(DIR/G に 2022-09〜2023-02 の scan の結果)"""
import sys, warnings, collections
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6g                                                   # noqa: E402
from v6g import v6, v6b, v6e, np, pd                         # noqa: E402
import tally_c                                               # noqa: E402

tally, T = tally_c.tally, tally_c.T
assert v6b.STOPS == ["CHASE", "K03", "K05", "K06", "K08", "K56"], v6b.STOPS
FROM, TO = "2022-09-01", "2023-03-01"


def look(n):
    return pd.read_csv(HERE / f"LOOK_{n}_BY_DESIGNER.csv", comment="#")


def main(folder):
    m1, c = v6.load_all()
    # A: 目で見た40件(全期間の v6f の入り)
    F = pd.read_csv(T / "entries_f.csv", comment="#", dtype={"cid": str})
    rows = []
    for tag, col in (("E", "e_name"), ("F", "name")):
        for a in look(tag).to_dict("records"):
            q = F[F[col] == a["sheet"]]
            assert len(q) == 1, a["sheet"]
            x = v6e.row_extras(c, q.iloc[0].to_dict())[0]
            rows.append(dict(sheet=a["sheet"], designer=a["enter_by_eye"], f_name=q.name.iat[0], time_jst=q.time_jst.iat[0], side=q.side.iat[0],
                             in_period=int(FROM <= q.time_utc.iat[0] < TO), m5_holds=x["m5_holds"], lower_highs=x["lower_highs"], fall_eff=x["fall_eff"],
                             fall_pips=x["m5_fall_pips"]))
    R = pd.DataFrame(rows); tally.save(T / "regression_g.csv", rows)
    print(R.to_string(index=False))
    print(pd.crosstab(R.designer, R.m5_holds))
    print(R.groupby("designer")[["lower_highs", "fall_eff", "fall_pips"]].agg(["median", "min", "max"]).T.to_string())
    # C: 2022-09〜2023-02
    A = tally_c.load(Path(folder) / "G")
    assert A.time_utc.min() >= FROM and A.time_utc.max() < TO
    keep, sizes, why = tally_c.new_keep(c, A)
    A["result"] = np.where(A.stopped_by != "", "見送り", "同じ分の重なり"); A.loc[keep, "result"] = "入る"
    for i, w in why.items(): A.loc[i, "result"] = w
    A["sizes"] = A["size"]; A.loc[list(sizes), "sizes"] = pd.Series(sizes)
    E = A[A.result == "入る"].sort_values(["time_utc", "size"])
    A["name_"] = ""; A.loc[E.index, "name_"] = [f"G{i + 1:03d}" for i in range(len(E))]
    E = A.loc[E.index]
    O_ = tally_c.table(E).reset_index(drop=True)
    O_ = pd.concat([O_, pd.DataFrame([v6e.row_extras(c, q)[0] for q in O_.to_dict("records")])], axis=1)
    tally.save(T / "entries_g.csv", O_.to_dict("records"))
    tally.save(T / "all_moments_g.csv", tally_c.table(A).to_dict("records"))
    freq = []
    wk = (pd.Timestamp(TO) - pd.Timestamp(FROM)).days / 7
    for size in ("BIG", "SMALL", "両方"):
        e = E if size == "両方" else E[E.sizes.str.contains(size)]
        freq.append(dict(size=size, entries=len(e), per_week=round(len(e) / wk, 2), per_day=round(len(e) / wk / 5, 2), target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size],
                         buy=int((e.sg > 0).sum()), sell=int((e.sg < 0).sum()), m5_holds_o=int((O_[O_.name.isin(e.name_)].m5_holds == "○").sum())))
    tally.save(T / "frequency_g.csv", freq)
    mo = E.assign(month=E.time_utc.str[:7]).groupby(["month", "sg"]).size().unstack(fill_value=0).rename(columns={1: "buy", -1: "sell"})
    mo = mo.reindex(["2022-09", "2022-10", "2022-11", "2022-12", "2023-01", "2023-02"], fill_value=0)
    tally.save(T / "months_g.csv", mo.reset_index(names="month").to_dict("records"))
    print(pd.DataFrame(freq).to_string(index=False)); print(mo.to_string())
    print("m5_holds", O_.m5_holds.value_counts().to_dict())
    same = F[(F.time_utc >= FROM) & (F.time_utc < TO)]
    print("v6f の同じ期間", len(same), "一致", len(set(zip(same.time_utc, same.side)) & set(zip(O_.time_utc, O_.side))))
    keys = ["K15", "K25", "K47", "K48", "K49", "K50"]
    M = tally_c.table(A)
    for k in keys: print(k, "入り", O_[k].value_counts().to_dict(), "瞬間", M[k].value_counts().to_dict())
    miss = collections.Counter()
    for q in O_.to_dict("records"):
        r, s, ql, st, km, f, v = v6b.redo(c, q); v6b.answers(f, v, r, q["size"], s)
        for grp, d in (("K47/48", v["k47"]), ("K49", v["k49"]["axes"]), ("K50", v["k50"])):
            for a, x in d.items():
                if x == "？": miss[f"{grp} {a}"] += 1
    print("？の内訳(入り)", dict(miss))


if __name__ == "__main__":
    main(sys.argv[1])
