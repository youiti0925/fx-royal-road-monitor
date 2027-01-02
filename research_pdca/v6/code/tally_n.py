"""実験。観測専用 / READY通知不可 / 売買未使用。v6n の表(勝ち負け・出方は計算しない)。 python -B tally_n.py DIR(DIR/n_BIG.pkl, n_SMALL.pkl)"""
import sys, pickle, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import tally_l                                               # noqa: E402
from tally_l import np, pd, tally, T, WK, read, retarget      # noqa: E402


def main(folder):
    S = {s: pickle.loads((Path(folder) / f"n_{s}.pkl").read_bytes()) for s in ("BIG", "SMALL")}
    new = pd.DataFrame(S["BIG"]["rows"] + S["SMALL"]["rows"]).drop_duplicates(["cid", "k"])
    lost = pd.DataFrame(S["BIG"]["lost"] + S["SMALL"]["lost"])
    M = read("all_moments_m")
    A = read("all_moments_k").drop(columns=["result_line", "result_swing", "stopped_by", "result"])
    bcols = [a for a in ("tp1 tp1_kind tp1_name tp1_src_tf tp1_src_end_utc tp1_pips tp1_same near_m15 leg_tf leg_dir leg_pips leg_ext leg_from_end_pct opp1").split()]
    re_ = A[A.source == "retouch"]
    rb = M[M.source == "retouch"][["cid", "k"] + bcols]
    A2 = pd.concat([re_, new[[a for a in A.columns if a in new]]], ignore_index=True)
    B = pd.concat([rb, new[["cid", "k"] + bcols]], ignore_index=True)
    N = retarget(A2, B, "tp1")
    N = N.merge(new[["cid", "k", "k0", "break_bar", "break_utc", "break_over_atr"]], on=["cid", "k"], how="left")
    E = N[N.result == "入る"].sort_values(["time_utc", "size", "source"]).copy()
    E["entry_to_line"] = E.chase; E["entry_strategy"] = E.source
    E["name"] = [f"N{i + 101}" for i in range(len(E))]
    mE = read("entries_m_new")
    key = ["size", "sg", "cid", "k0"]
    E["m_name"] = ""
    ch = []
    for q in mE[mE.source == "tri"].to_dict("records"):
        want = (q["size"], q["sg"], q["cid"], q["k"])
        hit = N[(N.source == "tri") & (N["size"] == want[0]) & (N.sg == want[1]) & (N.cid == want[2]) & (N.k0 == want[3])]
        if len(hit):
            r = hit.iloc[0]; why = "" if r.result == "入る" else (r.stopped_by or r.result)
            if r.result == "入る": E.loc[r.name, "m_name"] = q["name"]
        else:
            z = lost[(lost["size"] == want[0]) & (lost.sg == want[1]) & (lost.cid == want[2]) & (lost.k0 == want[3])]
            why = z.why.iloc[0] if len(z) else "見つからない"
        later = lost[(lost["size"] == want[0]) & (lost.sg == want[1]) & (lost.cid == want[2]) & (lost.k0 == want[3])]
        ch.append(dict(m_name=q["name"], size=q["size"], sg=q["sg"], time_jst=q["time_jst"], n_variant="残る" if not why else "落ちる", why=why,
                       later_pair=int(later.later.iloc[0]) if len(later) else 0))
    for q in mE[mE.source == "retouch"].to_dict("records"):
        keep = ((E.source == "retouch") & (E.cid == q["cid"]) & (E.k == q["k"])).any()
        ch.append(dict(m_name=q["name"], size=q["size"], sg=q["sg"], time_jst=q["time_jst"], n_variant="残る" if keep else "落ちる", why="" if keep else "retouch が変わった", later_pair=0))
    drawn = dict(zip(mE.name, mE.drawn_before.fillna("")))
    pics = {p.stem for p in (HERE.parents[1] / "docs/research/v6").glob("M*.png")}
    E["drawn_before"] = [drawn.get(n, "") + ("+" + n if n in pics else "") if n else "" for n in E.m_name]
    tally.save(T / "entries_n_new.csv", E.to_dict("records"))
    tally.save(T / "all_moments_n.csv", N.to_dict("records"))
    tally.save(T / "changes_n.csv", ch)
    old = read("entries_i"); old = old[old.source.isin(["turn", "breakout", "retest"])]
    freq = []
    for how, X in (("m", mE), ("n", E)):
        Z = pd.concat([old[["source", "size", "sg"]], X[["source", "size", "sg"]]])
        for size in ("BIG", "SMALL", "両方"):
            z = Z if size == "両方" else Z[Z["size"] == size]; t = z[z.source.isin(["tri", "retouch"])]
            freq.append(dict(version=how, size=size, entries=len(z), per_week=round(len(z) / WK, 2), buy=int((z.sg > 0).sum()), sell=int((z.sg < 0).sum()),
                             tri=int((z.source == "tri").sum()), retouch=int((z.source == "retouch").sum())))
    tally.save(T / "frequency_n.csv", freq)
    print(pd.DataFrame(freq).to_string(index=False))
    C = pd.DataFrame(ch); print(C.n_variant.value_counts().to_dict()); print(C[C.n_variant == "落ちる"].why.value_counts().to_dict(), "later_pair", int(C.later_pair.sum()))
    t = E[E.source == "tri"]
    print("tri", len(t), "新しく", int((t.m_name == "").sum()), "med 線→入る", t.chase.median(), "損切り", t.stop_pips.median(), "tp1", t.t_pips.median(), "rr", t.rr.median(),
          "rr20+", int((t.rr >= 20).sum()), "抜けATR倍", t.break_over_atr.median())


if __name__ == "__main__":
    main(sys.argv[1])
