"""実験。観測専用 / READY通知不可 / 売買未使用。v6d の表(勝ち負け・出方は計算しない)。
python -B tally_d.py DIR  (DIR/N, DIR/NW, DIR/NWM に v6d.py scan の結果)"""
import sys, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6d                                                   # noqa: E402
from v6d import v6, v6b, np, pd                              # noqa: E402
import tally_c                                               # noqa: E402

tally, T, STOPS = tally_c.tally, tally_c.T, v6b.STOPS
MORE = ["trigger_kind", "to_L_pips", "k23_3plus"]


def table(X):
    O = tally_c.table(X)
    for a in MORE: O[a] = X[a]
    return O


def main(folder):
    m1, c = v6.load_all()
    cnt = lambda E: dict(entries=len(E), buy=int((E.sg > 0).sum()), sell=int((E.sg < 0).sum()), big=int((E["size"] == "BIG").sum()), small=int((E["size"] == "SMALL").sum()))
    base = pd.read_csv(T / "entries_c.csv", comment="#")
    funnel = [dict(step="v6c(元)", entries=len(base), buy=int((base.side == "買い").sum()), sell=int((base.side == "売り").sum()),
                   big=int((base["size"] == "BIG").sum()), small=int((base["size"] == "SMALL").sum()))]
    for name, d_, stops in (("1 首にも K23", "N", ["K23"]), ("2 L2 の合図", "NW", ["K23", "DOW"]), ("3 向き M450", "NWM", ["K23", "DOW"])):
        STOPS[:] = ["CHASE", "K03", "K05", "K06", "K08", "K56"] + stops
        A = tally_c.load(Path(folder) / d_)
        keep, sizes, why = tally_c.new_keep(c, A)
        funnel.append(dict(step=name, **cnt(A.loc[keep])))
    A["result"] = np.where(A.stopped_by != "", "見送り", "同じ分の重なり"); A.loc[keep, "result"] = "入る"
    for i, w in why.items(): A.loc[i, "result"] = w
    A["sizes"] = A["size"]; A.loc[list(sizes), "sizes"] = pd.Series(sizes)
    E = A[A.result == "入る"].sort_values(["time_utc", "size"])
    A["name_"] = ""; A.loc[E.index, "name_"] = [f"D{i + 1:03d}" for i in range(len(E))]
    E = A.loc[E.index]
    tally.save(T / "entries_d.csv", table(E).to_dict("records"))
    tally.save(T / "all_moments_d.csv", table(A).to_dict("records"))
    tally.save(T / "funnel_d.csv", funnel)
    freq, st, by = [], [], []
    for size in ("BIG", "SMALL", "両方"):
        m = A if size == "両方" else A[A.sizes.str.contains(size)]
        e = m[m.result == "入る"]
        for y, a, b in (("全体", "2022-02-11", "2024-02-01"), ("2022", "2022-02-11", "2023-01-01"), ("2023", "2023-01-01", "2024-01-01"), ("2024年1月", "2024-01-01", "2024-02-01")):
            ee = e[(e.time_utc >= a) & (e.time_utc < b)]; wk = (pd.Timestamp(b) - pd.Timestamp(a)).days / 7
            freq.append(dict(size=size, year=y, entries=len(ee), per_week=round(len(ee) / wk, 2), per_day=round(len(ee) / wk / 5, 2),
                             target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size], buy=int((ee.sg > 0).sum()), sell=int((ee.sg < 0).sum())))
        st.append(tally_c.tally_b.stats(e, "入る", size))
        row = dict(size=size, moments=len(m)); alive = m
        for g in STOPS:
            row[f"{g}_alone"] = int((m[g] == 0).sum()); alive = alive[alive[g] == 1]; row[f"after_{g}"] = len(alive)
        row.update(dup_removed=len(alive) - len(e), entries=len(e)); by.append(row)
    tally.save(T / "frequency_d.csv", freq); tally.save(T / "stop_stats_d.csv", st); tally.save(T / "stopped_by_d.csv", by)
    mo = E.assign(month=E.time_utc.str[:7]).groupby(["month", "sg"]).size().unstack(fill_value=0)
    mo = mo.reindex([x.strftime("%Y-%m") for x in v6.MONTHS], fill_value=0).rename(columns={1: "buy", -1: "sell"})
    tally.save(T / "months_d.csv", mo.reset_index(names="month").to_dict("records"))
    print(pd.DataFrame(funnel).to_string(index=False)); print(pd.DataFrame(freq).to_string(index=False)); print(pd.DataFrame(st).T.to_string())
    print(pd.DataFrame(by).T.to_string()); print(mo[mo.sum(axis=1) > 0].to_string())
    print(E.groupby(["strategy", "trigger_kind", "at"]).size().to_string())
    print("3回以上止まった線", int(E.k23_3plus.sum()), "to_L median/max", E.to_L_pips.median(), E.to_L_pips.max(), "大小両方", int((E.sizes == "BIG+SMALL").sum()), "stop<=10", int((E.stop_pips <= 10).sum()))
    pd.set_option("display.width", 250)
    print(E[["name_", "sizes", "sg", "time_jst", "strategy", "at", "stop_pips", "chase", "A_time"]].to_string(index=False))

    # 向きの切り替わりの日
    rows = []
    for tf in ("D", "H4"):
        x, end = v6d.tf_bars(c, tf)
        for label, state in (("M166だけ", v6d.dow.direction(x)["state"]), ("v6d(61.8%)", v6d.held(x))):
            prev = None
            for i in range(len(x)):
                s = int(state[i]); day = str(x.t.iat[i])[:16]
                if prev is not None and s != prev and "2022-10-01" <= day < "2023-04-01":
                    rows.append(dict(tf=dict(D="日足", H4="4時間足")[tf], rule=label, bar_jst=day, to={1: "上", -1: "下", 0: "不明"}[s], close=round(float(x.c.iat[i]), 2)))
                prev = s
            at = int(np.searchsorted(end, np.datetime64("2022-11-24T06:00"), "right"))
            rows.append(dict(tf=dict(D="日足", H4="4時間足")[tf], rule=label, bar_jst="2022-11-24 15:00 の時点", to={1: "上", -1: "下", 0: "不明"}[int(state[at - 1])], close=round(float(x.c.iat[at - 1]), 2)))
    tally.save(T / "direction_flips_d.csv", rows)
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
