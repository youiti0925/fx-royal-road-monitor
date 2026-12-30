"""実験。観測専用 / READY通知不可 / 売買未使用。v6f の表(勝ち負け・出方は計算しない)。 python -B tally_f.py DIR(DIR/F に v6f.py scan の結果)"""
import sys, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6f                                                   # noqa: E402
from v6f import v6, v6b, v6e, v6d, np, pd                    # noqa: E402
import tally_c                                               # noqa: E402

tally, T = tally_c.tally, tally_c.T
assert v6b.STOPS == ["CHASE", "K03", "K05", "K06", "K08", "K56"], v6b.STOPS


def main(folder):
    m1, c = v6.load_all()
    A = tally_c.load(Path(folder) / "F")
    keep, sizes, why = tally_c.new_keep(c, A)
    E = A.loc[keep].copy(); E["sizes"] = pd.Series(sizes)
    E["result"] = "入る"
    E = E.sort_values(["time_utc", "size"])
    E["name_"] = [f"F{i + 1:03d}" for i in range(len(E))]
    O = tally_c.table(E)
    X = []
    for q in O.to_dict("records"):
        X.append(v6e.row_extras(c, q)[0])
    O = pd.concat([O.reset_index(drop=True), pd.DataFrame(X)], axis=1)
    old = pd.read_csv(T / "entries_e.csv", comment="#", dtype={"cid": str})
    ren = dict(zip(zip(old.time_utc, old.side), old["name"]))
    O["e_name"] = [ren.get((a, b), "") for a, b in zip(O.time_utc, O.side)]
    tally.save(T / "entries_f.csv", O.to_dict("records"))
    freq, st = [], []
    for size in ("BIG", "SMALL", "両方"):
        e = E if size == "両方" else E[E.sizes.str.contains(size)]
        for y, a, b in (("全体", "2022-02-11", "2024-02-01"), ("2022", "2022-02-11", "2023-01-01"), ("2023", "2023-01-01", "2024-01-01"), ("2024年1月", "2024-01-01", "2024-02-01")):
            ee = e[(e.time_utc >= a) & (e.time_utc < b)]; wk = (pd.Timestamp(b) - pd.Timestamp(a)).days / 7
            freq.append(dict(size=size, year=y, entries=len(ee), per_week=round(len(ee) / wk, 2), per_day=round(len(ee) / wk / 5, 2),
                             target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size], buy=int((ee.sg > 0).sum()), sell=int((ee.sg < 0).sum())))
        st.append(tally_c.tally_b.stats(e, "入る", size))
    tally.save(T / "frequency_f.csv", freq); tally.save(T / "stop_stats_f.csv", st)
    mo = E.assign(month=E.time_utc.str[:7]).groupby(["month", "sg"]).size().unstack(fill_value=0)
    mo = mo.reindex([x.strftime("%Y-%m") for x in v6.MONTHS], fill_value=0).rename(columns={1: "buy", -1: "sell"})
    tally.save(T / "months_f.csv", mo.reset_index(names="month").to_dict("records"))
    print(pd.DataFrame(freq).to_string(index=False)); print(pd.DataFrame(st).T.to_string()); print(mo.to_string())
    print(len(O), "buy", int((E.sg > 0).sum()), "sell", int((E.sg < 0).sum()), "both sizes", int((E.sizes == "BIG+SMALL").sum()))
    print(O.groupby(["entry_strategy", "at"]).size().to_string())
    for k in ("trig_dow", "K23", "straight_fall", "stop_inside_base"): print(k, O[k].value_counts().to_dict())
    for k in ("m5_far_closes", "m5_crosses", "m5_far_after_break", "yen_pips", "to_2y_high_pips", "to_2y_low_pips", "fall_pips", "fall_bars"):
        print(k, O[k].min(), O[k].median(), O[k].max())

    now = set(zip(O.time_utc, O.side))
    lost = old[[(a, b) not in now for a, b in zip(old.time_utc, old.side)]]; new = O[O.e_name == ""]
    print("同じ", int((O.e_name != "").sum()), "増えた", len(new), "減った", len(lost))
    for n_, X_ in (("増", new), ("減", lost)):
        print(n_, X_.side.value_counts().to_dict(), X_.time_utc.str[:7].value_counts().sort_index().to_dict(), list(X_["name"]))
    print(O[O.straight_fall == "○"][["name", "e_name"]].to_string(index=False))
    want = ["E050", "E015", "E047", "E004", "E008", "E025", "E029", "E064"]
    print(O[O.e_name.isin(want)][["e_name", "name", "straight_fall", "sf_fall_pips", "sf_max_bounce", "sf_L_to_trigger", "fall_pips", "stop_pips"]].to_string(index=False))
    rows = []
    for tf in ("D", "H4"):
        x, end = v6d.tf_bars(c, tf); st = v6f.state(c, tf)
        name = dict(D="日足", H4="4時間足")[tf]
        for i in range(1, len(x)):
            day = str(x.t.iat[i])[:16]
            if st[i] != st[i - 1] and "2022-02-11" <= day < "2024-02-01":
                rows.append(dict(tf=name, bar_jst=day, to={1: "上", -1: "下", 0: "不明"}[int(st[i])], close=round(float(x.c.iat[i]), 2)))
        at = int(np.searchsorted(end, np.datetime64("2022-11-24T06:00"), "right"))
        rows.append(dict(tf=name, bar_jst="2022-11-24 15:00 の時点", to={1: "上", -1: "下", 0: "不明"}[int(st[at - 1])], close=round(float(x.c.iat[at - 1]), 2)))
    tally.save(T / "direction_flips_f.csv", rows)
    print(" / ".join(f"{a['tf']} {a['bar_jst'][:10]} {a['to']}" for a in rows))


if __name__ == "__main__":
    main(sys.argv[1])
