"""実験。観測専用 / READY通知不可 / 売買未使用。v6i の表(勝ち負け・出方は計算しない)。
python -B tally_i.py DIR  (DIR/G = v6i.py scan 7 13、DIR/new.csv = v6i.py new)"""
import sys, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6i                                                   # noqa: E402
from v6i import v6, v6b, np, pd, FROM, TO                    # noqa: E402
import tally_c, tally_h                                      # noqa: E402

tally, T = tally_c.tally, tally_c.T
WK = (pd.Timestamp(TO) - pd.Timestamp(FROM)).days / 7
MONTHS = ("2022-09", "2022-10", "2022-11", "2022-12", "2023-01", "2023-02")


def read(n):
    return pd.read_csv(T / f"{n}.csv", comment="#", dtype={"cid": str})


def stops(q):
    g = [x for x in v6b.STOPS if not (x == "K08" and q["source"] == "tri")]
    small_re = q["source"] == "retouch" and q["size"] == "SMALL"             # 設計役の指示: 小さい retouch の向きは4時間足だけ
    return ";".join(x for x in g if not (q["k08_h4"] == "○" if small_re and x == "K08" else q[x]))


def new_entries(N):
    N = N.sort_values(["k", "size", "source", "sg"]).reset_index(drop=True)
    N["stopped_by"] = [stops(q) for q in N.to_dict("records")]
    N["result"] = np.where(N.stopped_by != "", "見送り", "入る")
    used = {}
    for i, q in N[N.result == "入る"].iterrows():
        a = {q.line_a, q.other_a}; u = used.setdefault((q.source, q["size"], q.sg), [])
        if any(a & b for b in u): N.loc[i, "result"] = "同じ型の2回目"
        u.append(a)
    return N


def main(folder):
    N = new_entries(pd.read_csv(Path(folder) / "new.csv", dtype={"cid": str}))
    N["name"] = ""
    for size, p in (("BIG", "H"), ("SMALL", "I")):
        x = N[(N.result == "入る") & (N["size"] == size)]
        N.loc[x.index, "name"] = [f"{p}{i + 1:03d}" for i in range(len(x))]
    NE = N[N.result == "入る"].copy()
    NE["entry_to_line"] = NE.chase; NE["side"] = np.where(NE.sg > 0, "買い", "売り"); NE["entry_strategy"] = NE.source
    tally.save(T / "entries_i_new.csv", NE.to_dict("records"))
    tally.save(T / "all_moments_i_new.csv", N.to_dict("records"))
    # 今までの入り(scan し直し)と v6h の大きい型の入りが同じか
    A = tally_c.load(Path(folder) / "G")
    keep, sizes, why = tally_c.new_keep(c_[0], A)
    A["result"] = "見送り"; A.loc[keep, "result"] = "入る"
    E = A.loc[keep].sort_values(["time_utc", "size"])
    E["sizes"] = E["size"]; E.loc[list(sizes), "sizes"] = pd.Series(sizes); E["name_"] = [f"G{i + 1:03d}" for i in range(len(E))]
    old = tally_c.table(E).reset_index(drop=True)
    old["source"] = old.entry_strategy; old["entry_to_line"] = old.entry_to_line_pips; old["name"] = old["name"]
    keys = ["name", "source", "size", "sg", "time_utc", "time_jst", "entry", "stop", "stop_pips", "entry_to_line", "target", "rr"]
    nb = NE[NE["size"] == "BIG"]
    now = pd.concat([old[keys], nb[keys]], ignore_index=True).sort_values(["time_utc", "source"]).reset_index(drop=True)
    tmp = Path(folder) / "now.csv"; now.to_csv(tmp, index=False); now = pd.read_csv(tmp)
    was = read("entries_h")[keys]
    diff = [k for k in keys if len(now) != len(was) or not now[k].astype(str).equals(was[k].astype(str))]
    bh = read("entries_h_new")
    cols = [k for k in bh.columns if k in nb.columns]
    nb.to_csv(tmp, index=False); nb2 = pd.read_csv(tmp, dtype={"cid": str})
    diff2 = [k for k in cols if len(nb2) != len(bh) or not nb2[k].fillna("").astype(str).equals(bh[k].fillna("").astype(str))]
    reg = [dict(check="v6h の入りの本数→今", value=f"{len(was)}→{len(now)}"), dict(check="違う列(入り全部・12列)", value=";".join(diff) or "なし"),
           dict(check=f"大きい型の入り{len(bh)}回の全{len(cols)}列で違う列", value=";".join(diff2) or "なし")]
    # 目で見た9枚
    L = pd.read_csv(HERE / "LOOK_H_BY_DESIGNER.csv", comment="#")
    J = L.merge(nb[["name", "line_touches", "line_steep", "one_leg_line", "k17_literal", "k17_literal_broken"]], left_on="sheet", right_on="name", how="left").drop(columns="name")
    tally.save(T / "regression_i.csv", J.to_dict("records")); print(J.drop(columns="reason").to_string(index=False))
    print(pd.crosstab(J.enter_by_eye, J.one_leg_line).to_string())
    for q in reg: print(q)
    tally.save(T / "check_i.csv", reg)
    Z_ = pd.concat([now, NE[NE["size"] == "SMALL"][keys]], ignore_index=True).sort_values(["time_utc", "source"]).reset_index(drop=True)
    tally.save(T / "entries_i.csv", Z_.to_dict("records"))
    freq, dist, mo, funnel = [], [], [], []
    for src in ("turn", "breakout", "retest", "tri", "retouch", "全部"):
        e = Z_ if src == "全部" else Z_[Z_.source == src]
        for size in ("BIG", "SMALL", "両方"):
            x = e if size == "両方" else e[e["size"] == size]
            freq.append(dict(source=src, size=size, entries=len(x), unique=len(x.drop_duplicates(["time_utc", "sg"])), buy=int((x.sg > 0).sum()), sell=int((x.sg < 0).sum()),
                             per_week=round(len(x) / WK, 2), per_day=round(len(x) / WK / 5, 2), target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size]))
            m = x.time_utc.str[:7].value_counts()
            mo.append(dict(source=src, size=size, **{k: int(m.get(k, 0)) for k in MONTHS}))
    for src in ("tri", "retouch"):
        e = Z_[(Z_.source == src) & (Z_["size"] == "SMALL")]
        dist.append(dict(source=src, size="SMALL", value="損切りpips", **tally_h.shape(e.stop_pips)))
        dist.append(dict(source=src, size="SMALL", value="入る値段と線のずれpips(±)", **tally_h.shape(e.entry_to_line.abs())))
        for size in ("BIG", "SMALL"):
            x = N[(N.source == src) & (N["size"] == size)]
            row = dict(source=src, size=size, candidates=len(x))
            for g in v6b.STOPS: row[f"{g}×"] = int(x.stopped_by.str.split(";").apply(lambda s: g in s).sum())
            row.update(stopped=int((x.result == "見送り").sum()), second_in_pattern=int((x.result == "同じ型の2回目").sum()), entries=int((x.result == "入る").sum()))
            funnel.append(row)
    for n_, v in (("frequency_i", freq), ("dist_i", dist), ("months_i", mo), ("funnel_i", funnel)):
        tally.save(T / f"{n_}.csv", v); print("==", n_); print(pd.DataFrame(v).to_string(index=False))
    s = NE[NE["size"] == "SMALL"]
    print("小さい型", s.groupby(["source", "pattern"]).size().to_dict())
    print("one_leg", NE.groupby(["size", "one_leg_line"]).size().to_dict(), "k17_literal", NE.groupby(["size", "k17_literal"]).size().to_dict(), "broken", NE.groupby(["size", "k17_literal_broken"]).size().to_dict())
    re_ = s[s.source == "retouch"]; print("小さい retouch の入りで日足+4時間なら×", int((re_.K08 == 0).sum()), "/", len(re_))
    tr = s[s.source == "tri"]; print("小さい tri K08", tr.ans_K08.value_counts().to_dict(), "利確pips median", (100 * s.sg * (s.target - s.entry)).median(), "波なし", int(s.no_wave.sum()))
    sm = Z_[Z_["size"] == "SMALL"].sort_values("time_utc"); t = pd.to_datetime(sm.time_utc)
    print("小さい波 全部", len(sm), "重なりなし", len(sm.drop_duplicates(["time_utc", "sg"])), "前の小さい入りから30分以内・同じ向き", int(((t.diff() <= pd.Timedelta("30min")) & (sm.sg == sm.sg.shift())).sum()))


c_ = []
if __name__ == "__main__":
    c_.append(v6.load_all()[1]); main(sys.argv[1])
