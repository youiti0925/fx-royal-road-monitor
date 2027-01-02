"""実験。観測専用 / READY通知不可 / 売買未使用。v6b の表(入りの本数と判定だけ。勝ち負け・出方は計算しない)。
python -B tally_b.py DIR"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v6b                                                   # noqa: E402
from v6b import v6, v5, pd, np, JST, MONTHS                 # noqa: E402
import importlib.util                                        # noqa: E402

# v5 も tally.py を持つので、v6 の物を場所で指定して読む
_s = importlib.util.spec_from_file_location("v6tally", Path(__file__).resolve().parent / "tally.py")
tally = importlib.util.module_from_spec(_s); _s.loader.exec_module(tally)
T = tally.T
assert T.parent.name == "v6"
STOPS = v6b.STOPS
ORDER = dict(turn=0, retest=1, breakout=2)


def read(folder, pre):
    return pd.concat([pd.read_csv(f, dtype={"cid": str}) for f in sorted(Path(folder).glob(f"{pre}_*.csv")) if f.stat().st_size > 2], ignore_index=True)


def weeks(size=None):
    return (pd.Timestamp("2024-02-01") - pd.Timestamp("2022-02-11")).days / 7


def table(X):
    O = pd.DataFrame(index=X.index)
    O["name"] = X.name_ if "name_" in X else ""
    for a, b in (("size", "size"), ("time_utc", "time_utc"), ("time_jst", "time_jst")): O[a] = X[b]
    O["side"] = np.where(X.sg > 0, "買い", "売り"); O["entry_strategy"] = X.strategy; O["at"] = X["at"]
    O["result"] = X.result; O["stopped_by"] = X.stopped_by
    for a in ("kind", "ptf", "line", "leg_S", "leg_F", "depth", "band_lo", "band_hi", "flip_line", "flip_tf", "flip_ok", "A", "B", "C", "naxes",
              "entry", "stop", "stop_name", "stop_pips", "edge_stop_pips", "height", "target", "tname", "t_pips", "rr", "mm", "rr_mm", "chase",
              "spread", "A_time", "cross"):
        O[{"line": "neck_or_line", "height": "pattern_height_pips", "naxes": "axis_count", "chase": "entry_to_line_pips"}.get(a, a)] = X[a]
    for i in range(1, 70):
        c = f"ans_K{i:02d}"
        if c in X: O[f"K{i:02d}"] = X[c]
    for a in ("sg", "cid", "brk", "k", "visit"): O[a] = X[a]
    return O


def stats(X, what, size):
    r = dict(what=what, size=size, n=len(X))
    for col, nm in (("stop_pips", "stop"), ("chase", "entry_to_line"), ("edge_stop_pips", "edge_stop"), ("t_pips", "target")):
        v = X[col].dropna()
        if col == "chase": v = v.abs()
        for q, f in (("min", v.min), ("median", v.median), ("max", v.max)): r[f"{nm}_{q}"] = round(float(f()), 1) if len(v) else None
    return r


def main(folder):
    M = read(folder, "mom").sort_values(["time_utc", "size", "cid", "k"]).reset_index(drop=True)
    M["stopped_by"] = M[STOPS].apply(lambda r: ";".join(g for g in STOPS if not r[g]), axis=1)
    ok = M[M.stopped_by == ""].copy()
    ok["o"] = ok.strategy.map(ORDER); ok["ab"] = ok.chase.abs()
    keep = ok.sort_values(["time_utc", "o", "ab", "cid"]).drop_duplicates(["size", "sg", "time_utc"]).index
    M["result"] = np.where(M.stopped_by != "", "見送り", "同じ分の重なり"); M.loc[keep, "result"] = "入る"
    E = M[M.result == "入る"].sort_values(["time_utc", "size"]).copy()
    E["name_"] = [f"B{i + 1:03d}" for i in range(len(E))]
    M["name_"] = ""; M.loc[E.index, "name_"] = E.name_ if len(E) else ""
    E = M.loc[E.index]
    tally.save(T / "entries_b.csv", table(E).to_dict("records"))
    tally.save(T / "all_moments_b.csv", table(M).to_dict("records"))
    nl = read(folder, "noleg").groupby("size").noleg.sum().to_dict()
    sk = read(folder, "skip").groupby("size").size().to_dict()
    W = weeks()
    freq, st, by, rec = [], [], [], []
    for size in ("BIG", "SMALL", "両方"):
        m = M if size == "両方" else M[M["size"] == size]; e = m[m.result == "入る"]
        for y, a, b in (("全体", "2022-02-11", "2024-02-01"), ("2022", "2022-02-11", "2023-01-01"), ("2023", "2023-01-01", "2024-01-01"), ("2024年1月", "2024-01-01", "2024-02-01")):
            sel = lambda x: x[(x.time_utc >= a) & (x.time_utc < b)]
            wk = (pd.Timestamp(b) - pd.Timestamp(a)).days / 7
            ee = sel(e)
            freq.append(dict(size=size, year=y, entries=len(ee), per_week=round(len(ee) / wk, 2), per_day=round(len(ee) / wk / 5, 2),
                             target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size], moments=len(sel(m)), moments_per_week=round(len(sel(m)) / wk, 2),
                             breakout=int((ee.strategy == "breakout").sum()), retest=int((ee.strategy == "retest").sum()), turn=int((ee.strategy == "turn").sum()),
                             turn_flip=int(((ee.strategy == "turn") & (ee["at"] == "flip")).sum()), buy=int((ee.sg > 0).sum()), sell=int((ee.sg < 0).sum())))
        st.append(stats(e, "入る", size)); st.append(stats(m, "全部の瞬間", size))
        for s_ in ("breakout", "retest", "turn"):
            st.append(stats(e[e.strategy == s_], f"入る {s_}", size)); st.append(stats(m[m.strategy == s_], f"全部の瞬間 {s_}", size))
        alive = m; row = dict(size=size, moments=len(m))
        for g in STOPS:
            row[f"{g}_alone"] = int((m[g] == 0).sum()); alive = alive[alive[g] == 1]; row[f"after_{g}"] = len(alive)
        row.update(same_minute_removed=len(alive) - len(e), entries=len(e))
        by.append(row)
    for i in range(1, 70):
        c = f"ans_K{i:02d}"
        if c not in M: continue
        row = dict(id=f"K{i:02d}", stops="止める" if f"K{i:02d}" in STOPS else "記録")
        for nm, x in (("entries", E), ("moments", M)):
            for a, mk in (("yes", "○"), ("no", "×"), ("unknown", "？"), ("na", "-")): row[f"{nm}_{a}"] = int((x[c] == mk).sum())
        rec.append(row)
    tally.save(T / "frequency_b.csv", freq); tally.save(T / "stop_stats_b.csv", st); tally.save(T / "stopped_by_b.csv", by); tally.save(T / "answers_b.csv", rec)
    print(pd.DataFrame(freq).to_string(index=False)); print(pd.DataFrame(st)[lambda x: x["size"] == "両方"].to_string(index=False)); print(pd.DataFrame(by).T.to_string())
    print(pd.DataFrame(rec).to_string(index=False))
    print("向きの波がなく判定しなかった型", nl, " 線turn 5pips超で入らなかった", sk)
    print("entries A_time×", int((E.A_time == 0).sum()), "stop<=3", int((E.stop_pips <= 3).sum()), "stop<=5", int((E.stop_pips <= 5).sum()), "stop<spread*3", int((E.stop_pips <= 3 * E.spread).sum()))
    # 近い時間の重なり(30分以内・同じ向き・同じ大きさ)
    for size, x in E.groupby("size"):
        x = x.sort_values(["sg", "time_utc"]); t = pd.to_datetime(x.time_utc)
        print(size, "前の入りから30分以内", int(((x.sg == x.sg.shift()) & (t.diff() <= pd.Timedelta("30min"))).sum()))


if __name__ == "__main__":
    main(sys.argv[1])
