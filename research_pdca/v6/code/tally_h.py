"""実験。観測専用 / READY通知不可 / 売買未使用。v6h の表(勝ち負け・出方は計算しない)。
python -B tally_h.py DIR  (DIR/G = v6h.py scan 7 13 の結果、DIR/new.csv = v6h.py new の結果)"""
import sys, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6h                                                   # noqa: E402
from v6h import v6, v6b, v6e, np, pd, FROM, TO               # noqa: E402
import tally_c                                               # noqa: E402

tally, T = tally_c.tally, tally_c.T
WK = (pd.Timestamp(TO) - pd.Timestamp(FROM)).days / 7


def stops(q):
    g = [x for x in v6b.STOPS if not (x == "K08" and q["source"] == "tri")]
    return ";".join(x for x in g if not q[x])


def new_entries(N):
    """止める条件 -> 1つの型につき同じ向きは1回(線の端を1つでも共有する物は同じ型)-> 同じ5分足・同じ向きは1行。"""
    N = N.sort_values(["k", "source", "sg"]).reset_index(drop=True)
    N["stopped_by"] = [stops(q) for q in N.to_dict("records")]
    N["result"] = np.where(N.stopped_by != "", "見送り", "入る")
    used = {}
    for i, q in N[N.result == "入る"].iterrows():
        a = {q.line_a, q.other_a}
        u = used.setdefault((q.source, q.sg), [])
        if any(a & b for b in u): N.loc[i, "result"] = "同じ型の2回目"
        u.append(a)
    return N


def shape(x):
    x = pd.Series(x, dtype=float).dropna()
    if not len(x): return dict(n=0)
    return dict(n=len(x), min=round(x.min(), 1), q25=round(x.quantile(.25), 1), median=round(x.median(), 1), q75=round(x.quantile(.75), 1), max=round(x.max(), 1))


def main(folder):
    m1, c = v6.load_all()
    # 今までの入り(v6g と同じ作り)
    A = tally_c.load(Path(folder) / "G")
    keep, sizes, why = tally_c.new_keep(c, A)
    A["result"] = np.where(A.stopped_by != "", "見送り", "同じ分の重なり"); A.loc[keep, "result"] = "入る"
    for i, w in why.items(): A.loc[i, "result"] = w
    A["sizes"] = A["size"]; A.loc[list(sizes), "sizes"] = pd.Series(sizes)
    E = A[A.result == "入る"].sort_values(["time_utc", "size"])
    A["name_"] = ""; A.loc[E.index, "name_"] = [f"G{i + 1:03d}" for i in range(len(E))]
    E = A.loc[E.index]
    old = tally_c.table(E).reset_index(drop=True)
    G = pd.read_csv(T / "entries_g.csv", comment="#", dtype={"cid": str})
    tmp = Path(folder) / "old.csv"; old.to_csv(tmp, index=False); old = pd.read_csv(tmp, dtype={"cid": str})
    k38 = ("K38", "k38_name", "k38_break")
    cols = [x for x in old.columns if x in G.columns and x not in k38]
    diff = [x for x in cols if len(old) != len(G) or not old[x].fillna("").astype(str).equals(G[x].fillna("").astype(str))]
    reg = [dict(check="今までの入りの本数(v6g→v6h)", value=f"{len(G)}→{len(old)}"), dict(check="比べた列", value=len(cols)),
           dict(check="違う列(K38 以外)", value=";".join(diff) or "なし"),
           dict(check="K38 の呼び名 v6g", value=str(G.k38_name.value_counts().to_dict())), dict(check="K38 の呼び名 v6h", value=str(old.k38_name.value_counts().to_dict())),
           dict(check="K38 の呼び名 v6h 全部の瞬間", value=str(A.k38_name.value_counts().to_dict()))]
    tally.save(T / "regression_h.csv", reg)
    for q in reg: print(q)
    # 新しい入り元
    N = new_entries(pd.read_csv(Path(folder) / "new.csv", dtype={"cid": str}))
    N["name"] = ""
    NE = N[N.result == "入る"]
    N.loc[NE.index, "name"] = [f"H{i + 1:03d}" for i in range(len(NE))]
    NE = N.loc[NE.index]
    old["source"] = old.entry_strategy; old["entry_to_line"] = old.entry_to_line_pips
    NE = NE.assign(entry_to_line=NE.chase, side=np.where(NE.sg > 0, "買い", "売り"), entry_strategy=NE.source)
    tally.save(T / "entries_h_new.csv", NE.to_dict("records"))
    tally.save(T / "all_moments_h_new.csv", N.to_dict("records"))
    keys = ["name", "source", "size", "sg", "time_utc", "time_jst", "entry", "stop", "stop_pips", "entry_to_line", "target", "rr"]
    Z_ = pd.concat([old[keys], NE[keys]], ignore_index=True).sort_values(["time_utc", "source"]).reset_index(drop=True)
    tally.save(T / "entries_h.csv", Z_.to_dict("records"))
    freq, dist, over, mo, funnel = [], [], [], [], []
    for src in ("turn", "breakout", "retest", "tri", "retouch", "全部"):
        e = Z_ if src == "全部" else Z_[Z_.source == src]
        uniq = len(e.drop_duplicates(["time_utc", "sg"]))
        for size in ("BIG", "SMALL", "両方"):
            if size == "両方": x = e
            else: x = e[e["size"] == size]
            freq.append(dict(source=src, size=size, entries=len(x), unique=len(x.drop_duplicates(["time_utc", "sg"])), buy=int((x.sg > 0).sum()), sell=int((x.sg < 0).sum()),
                             per_week=round(len(x) / WK, 2), per_day=round(len(x) / WK / 5, 2), target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size]))
        dist.append(dict(source=src, value="損切りpips", **shape(e.stop_pips)))
        dist.append(dict(source=src, value="入る値段と線のずれpips(±)", **shape(e.entry_to_line.abs())))
        m = e.time_utc.str[:7].value_counts()
        mo.append(dict(source=src, **{k: int(m.get(k, 0)) for k in ("2022-09", "2022-10", "2022-11", "2022-12", "2023-01", "2023-02")}))
    t = pd.to_datetime(Z_.time_utc)
    srcs = ["turn", "breakout", "retest", "tri", "retouch"]
    for a in srcs:
        row = dict(source=a, entries=int((Z_.source == a).sum()))
        for b in srcs:
            if a == b: continue
            tb = t[Z_.source == b]; sb = Z_.sg[Z_.source == b]
            row[f"{b}と30分以内・同じ向き"] = sum(bool(((abs(tb - t[i]) <= pd.Timedelta("30min")) & (sb == Z_.sg[i])).any()) for i in Z_.index[Z_.source == a])
            row[f"{b}と30分以内・逆向き"] = sum(bool(((abs(tb - t[i]) <= pd.Timedelta("30min")) & (sb != Z_.sg[i])).any()) for i in Z_.index[Z_.source == a])
        over.append(row)
    for src in ("tri", "retouch"):
        x = N[N.source == src]
        row = dict(source=src, candidates=len(x))
        for g in v6b.STOPS:
            row[f"{g}×"] = int((x[g] == 0).sum())
        row.update(stopped=int((x.result == "見送り").sum()), second_in_pattern=int((x.result == "同じ型の2回目").sum()), entries=int((x.result == "入る").sum()))
        funnel.append(row)
    for n_, v in (("frequency_h", freq), ("dist_h", dist), ("overlap_h", over), ("months_h", mo), ("funnel_h", funnel)):
        tally.save(T / f"{n_}.csv", v); print("==", n_); print(pd.DataFrame(v).to_string(index=False))
    print("型", NE.groupby(["source", "pattern"]).size().to_dict()); print("候補の型", N.groupby(["source", "pattern"]).size().to_dict())
    print("向き", NE.groupby(["source", "side"]).size().to_dict())
    tri = NE[NE.source == "tri"]
    print("tri K08", tri.ans_K08.value_counts().to_dict(), "波なし", int(tri.no_wave.sum()), "利確なし", int(NE.target.isna().sum()),
          "K56×(残っていれば異常)", int((NE.K56 == 0).sum()), "m5_holds", NE.groupby(["source", "m5_holds"]).size().to_dict())
    print("型の幅の利確まで pips", shape(tri.mm_pips), "利確まで", shape(100 * tri.sg * (tri.target - tri.entry)))


if __name__ == "__main__":
    main(sys.argv[1])
