"""実験。観測専用 / READY通知不可 / 売買未使用。v6o の表(勝ち負け・出方は計算しない)。 python -B tally_o.py DIR"""
import sys, pickle, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import tally_l                                               # noqa: E402
from tally_l import np, pd, tally, T, WK, read               # noqa: E402


def main(folder):
    recs = [r for s in ("BIG", "SMALL") for r in pickle.loads((Path(folder) / f"o_{s}.pkl").read_bytes())["recs"]]
    rows = pd.DataFrame([r["row"] for r in recs if "row" in r]).sort_values(["km", "size", "sg"]).drop_duplicates(["cid", "km"])
    rows["stopped_by"] = rows.stopped_by.fillna(""); rows["result"] = np.where(rows.stopped_by != "", "見送り", "入る")
    used = {}
    for i, q in rows[rows.result == "入る"].iterrows():            # 同じ型は1回
        a = {q.line_a, q.other_a}; u = used.setdefault((q["size"], q.sg), [])
        if any(a & b for b in u): rows.loc[i, "result"] = "同じ型の2回目"
        u.append(a)
    E = rows[rows.result == "入る"].copy(); E["name"] = [f"P{i + 1:03d}" for i in range(len(E))]
    old = read("entries_i"); old = old[old.source.isin(["turn", "breakout", "retest"])]
    stage, why = [], []
    for size in ("BIG", "SMALL", "両方"):
        R = [r for r in recs if size == "両方" or r["size"] == size]
        e = E if size == "両方" else E[E["size"] == size]; o = old if size == "両方" else old[old["size"] == size]
        w = rows if size == "両方" else rows[rows["size"] == size]
        stage.append(dict(size=size, breaks=len(R), confirmed=sum("b" in r for r in R), touched=sum(bool(r.get("touched")) for r in R),
                          turned=sum(r["stage"] == "返した" for r in R), passed=int((w.result != "見送り").sum()), line_entries=len(e),
                          all_entries=len(e) + len(o), per_week=round((len(e) + len(o)) / WK, 2), buy=int((e.sg > 0).sum()), sell=int((e.sg < 0).sum()),
                          turned_stop_lt_3spread=int((w.stop_pips < 3 * w.spread_pips).sum()), entry_stop_lt_3spread=int((e.stop_pips < 3 * e.spread_pips).sum())))
    for r in recs:
        if "row" not in r: why.append((r["stage"], r["why"]))
    why = pd.Series(why).value_counts()
    W = [dict(stage=a, why=b, n=int(n)) for (a, b), n in why.items()]
    g = rows[rows.stopped_by != ""].stopped_by.value_counts()
    W += [dict(stage="返した(条件で見送り)", why=a, n=int(n)) for a, n in g.items()]
    W += [dict(stage="返した", why="同じ型の2回目", n=int((rows.result == "同じ型の2回目").sum()))]
    tally.save(T / "entries_o_new.csv", E.to_dict("records"))
    tally.save(T / "all_moments_o.csv", rows.to_dict("records"))
    tally.save(T / "stages_o.csv", stage)
    tally.save(T / "why_o.csv", W)
    print(pd.DataFrame(stage).T.to_string()); print(pd.DataFrame(W).to_string(index=False))
    print("med 線→入る", E.chase.median(), "損切り", E.stop_pips.median(), "tp1", E.t_pips.median(), "rr", E.rr.median(), "spread", E.spread_pips.median(),
          "K08×", int((E.ans_K08 == "×").sum()), "戻る〜入る 分", ((pd.to_datetime(E.time_utc) - pd.to_datetime(E.touch_utc)).dt.total_seconds() / 60).median())
    print(E[["name", "size", "sg", "time_jst", "chase", "stop_pips", "spread_pips", "t_pips", "rr", "trig_kind"]].to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
