"""実験。観測専用 / READY通知不可 / 売買未使用。v6e の表(勝ち負け・出方は計算しない)。 python -B tally_e.py DIR(DIR/E に v6e.py scan の結果)"""
import sys, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6e                                                   # noqa: E402
from v6e import v6, v6b, np, pd                              # noqa: E402
import tally_c                                               # noqa: E402

tally, T = tally_c.tally, tally_c.T
assert v6b.STOPS == ["CHASE", "K03", "K05", "K06", "K08", "K56"], v6b.STOPS


def main(folder):
    m1, c = v6.load_all()
    A = tally_c.load(Path(folder) / "E")
    keep, sizes, why = tally_c.new_keep(c, A)
    E = A.loc[keep].copy(); E["sizes"] = pd.Series(sizes)
    E["result"] = "入る"
    E = E.sort_values(["time_utc", "size"])
    E["name_"] = [f"E{i + 1:03d}" for i in range(len(E))]
    O = tally_c.table(E)
    X = []
    for q in O.to_dict("records"):
        X.append(v6e.row_extras(c, q)[0])
    O = pd.concat([O.reset_index(drop=True), pd.DataFrame(X)], axis=1)
    tally.save(T / "entries_e.csv", O.to_dict("records"))
    freq, st = [], []
    for size in ("BIG", "SMALL", "両方"):
        e = E if size == "両方" else E[E.sizes.str.contains(size)]
        for y, a, b in (("全体", "2022-02-11", "2024-02-01"), ("2022", "2022-02-11", "2023-01-01"), ("2023", "2023-01-01", "2024-01-01"), ("2024年1月", "2024-01-01", "2024-02-01")):
            ee = e[(e.time_utc >= a) & (e.time_utc < b)]; wk = (pd.Timestamp(b) - pd.Timestamp(a)).days / 7
            freq.append(dict(size=size, year=y, entries=len(ee), per_week=round(len(ee) / wk, 2), per_day=round(len(ee) / wk / 5, 2),
                             target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size], buy=int((ee.sg > 0).sum()), sell=int((ee.sg < 0).sum())))
        st.append(tally_c.tally_b.stats(e, "入る", size))
    tally.save(T / "frequency_e.csv", freq); tally.save(T / "stop_stats_e.csv", st)
    mo = E.assign(month=E.time_utc.str[:7]).groupby(["month", "sg"]).size().unstack(fill_value=0)
    mo = mo.reindex([x.strftime("%Y-%m") for x in v6.MONTHS], fill_value=0).rename(columns={1: "buy", -1: "sell"})
    tally.save(T / "months_e.csv", mo.reset_index(names="month").to_dict("records"))
    print(pd.DataFrame(freq).to_string(index=False)); print(pd.DataFrame(st).T.to_string()); print(mo.to_string())
    print(len(O), "buy", int((E.sg > 0).sum()), "sell", int((E.sg < 0).sum()), "both sizes", int((E.sizes == "BIG+SMALL").sum()))
    print(O.groupby(["entry_strategy", "at"]).size().to_string())
    for k in ("trig_dow", "K23", "straight_fall", "stop_inside_base"): print(k, O[k].value_counts().to_dict())
    for k in ("m5_far_closes", "m5_crosses", "m5_far_after_break", "yen_pips", "to_2y_high_pips", "to_2y_low_pips", "fall_pips", "fall_bars"):
        print(k, O[k].min(), O[k].median(), O[k].max())


if __name__ == "__main__":
    main(sys.argv[1])
