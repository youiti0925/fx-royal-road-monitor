"""実験。観測専用 / READY通知不可 / 売買未使用。v6l の表(勝ち負け・出方は計算しない)。 python -B tally_l.py DIR(DIR/tp.csv = v6l.py calc)"""
import sys, warnings
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import tally_i                                               # noqa: E402
from tally_i import np, pd                                   # noqa: E402

tally, T, WK, MONTHS, read = tally_i.tally, tally_i.T, tally_i.WK, tally_i.MONTHS, tally_i.read
KEY = ["source", "size", "sg", "k"]


def retarget(A, B, col):
    """利確を col にして K56・K57・K22 を判定し直す(損切りは bar のまま)。"""
    M = A.merge(B, on=["cid", "k"], validate="one_to_one")
    assert len(M) == len(A) == len(B)
    M["target_far"], M["target_k_name"], M["rr_far"] = M.target, M.tname, M.rr
    gain = 100 * M.sg * (M[col] - M.entry); ok = M.stop_pips > 0
    M["target"], M["tname"], M["t_pips"] = M[col], M[col + "_name"], gain.round(1)
    M["rr"] = np.where(ok, (gain / M.stop_pips).round(2), 0.0)
    M["K56"] = (ok & (gain / M.stop_pips >= 2.0 - 1e-9)).astype(int)
    M["ans_K56"] = np.where(M.K56 == 1, "○", "×"); M["ans_K57"] = "○"
    M["tp2"] = M.mm; M["tp2_pips"] = (100 * M.sg * (M.mm - M.entry)).round(1)
    M["far_pips"] = (100 * M.sg * (M.target_far - M.entry)).round(1)
    M["rr_mm"] = (M.tp2_pips / M.stop_pips).round(2)
    if col == "tp1": M["ans_K22"] = np.where(M.opp1 == 1, "×", "○")
    return tally_i.new_entries(M)


def main(folder):
    A = read("all_moments_k").drop(columns=["result_line", "result_swing", "stopped_by", "result"])
    B = pd.read_csv(Path(folder) / "tp.csv", dtype={"cid": str})
    N = retarget(A, B, "tp1")
    E = N[N.result == "入る"].sort_values(["time_utc", "size", "source"]).copy()
    E["entry_to_line"] = E.chase; E["entry_strategy"] = E.source
    E["name"] = [f"L{i + 1:03d}" for i in range(len(E))]
    kk = read("entries_k_bar_new")
    kname = {tuple(r): n for *r, n in kk[KEY + ["name"]].values.tolist()}
    E["k_name"] = [kname.get(tuple(r), "") for r in E[KEY].values.tolist()]
    tally.save(T / "entries_l_new.csv", E.to_dict("records"))
    tally.save(T / "all_moments_l.csv", N.to_dict("records"))
    old = read("entries_i"); old = old[old.source.isin(["turn", "breakout", "retest"])].copy()
    keys = ["source", "size", "sg", "time_utc"]
    freq, mo = [], []
    for how, X in (("k", kk), ("l", E)):
        Z = pd.concat([old[keys], X[keys]], ignore_index=True)
        for src in ("turn", "breakout", "retest", "tri", "retouch", "全部"):
            e = Z if src == "全部" else Z[Z.source == src]
            for size in ("BIG", "SMALL", "両方"):
                x = e if size == "両方" else e[e["size"] == size]
                freq.append(dict(version=how, source=src, size=size, entries=len(x), buy=int((x.sg > 0).sum()), sell=int((x.sg < 0).sum()), per_week=round(len(x) / WK, 2),
                                 per_day=round(len(x) / WK / 5, 2), target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size]))
                m = x.time_utc.str[:7].value_counts()
                mo.append(dict(version=how, source=src, size=size, **{k: int(m.get(k, 0)) for k in MONTHS}))
    # 利確までの pips と倍率の分布(型の入りと、止める前の全候補)
    dist = []
    pats = N.sg * 0 == 0
    for group, X, p, r in (("k の入り(target_far)", kk.assign(p=100 * kk.sg * (kk.target - kk.entry)), "p", "rr"),
                           ("k の入りに利確1を当てた", N.merge(kk[["cid", "k"]], on=["cid", "k"]), "t_pips", "rr"),
                           ("l の入り(利確1)", E, "t_pips", "rr"), ("全候補(利確1)", N[pats], "t_pips", "rr")):
        for size in ("BIG", "SMALL", "両方"):
            y = X if size == "両方" else X[X["size"] == size]
            if not len(y): continue
            dist.append(dict(group=group, size=size, n=len(y), tp_median=round(y[p].median(), 1), tp_min=round(y[p].min(), 1), tp_max=round(y[p].max(), 1),
                             rr_median=round(y[r].median(), 2), rr_min=y[r].min(), rr_max=y[r].max(), rr_20plus=int((y[r] >= 20).sum()), rr_2plus=int((y[r] >= 2).sum())))
    # 利確1がどの線だったか
    names = []
    kN = N.merge(kk[["cid", "k"]], on=["cid", "k"])
    for group, X in (("全候補", N), ("k の入り59", kN), ("l の入り", E)):
        for nm, n in X.tname.value_counts().items(): names.append(dict(group=group, target=nm, n=int(n)))
    for n_, v in (("frequency_l", freq), ("months_l", mo), ("dist_l", dist), ("target_names_l", names)):
        tally.save(T / f"{n_}.csv", v)
    pos = {tuple(r): i for i, r in zip(N.index, N[KEY].values.tolist())}
    ch = [dict(k_name="", source=q.source, size=q["size"], time_jst=q.time_jst, l_variant="そのまま", why="今までの入り(利確は変えない)") for _, q in old.iterrows()]

    def one(q):
        r = N.loc[pos[tuple(q[a] for a in KEY)]]
        return r, dict(l_variant="残る" if r.result == "入る" else "落ちる", why="" if r.result == "入る" else (r.stopped_by or r.result),
                       tp1_pips=r.t_pips, tp1_name=r.tname, stop_bar_pips=r.stop_pips, rr_tp1=r.rr, tp2_pips=r.tp2_pips, rr_tp2=r.rr_mm,
                       far_pips=r.far_pips, rr_far=r.rr_far)
    for _, q in kk.sort_values("name").iterrows():
        ch.append(dict(k_name=q["name"], source=q.source, size=q["size"], time_jst=q.time_jst, **one(q)[1]))
    tally.save(T / "changes_l.csv", ch)
    had = set(kname)
    new = E[[tuple(r) not in had for r in E[KEY].values.tolist()]]
    rows = []
    jn = read("entries_j_line_new")
    for look, tab in (("J", jn), ("K", kk)):
        L = pd.read_csv(HERE / f"LOOK_{look}_BY_DESIGNER.csv", comment="#")
        for q in L.to_dict("records"):
            j = tab[tab["name"] == q["picture"]].iloc[0]
            r, o = one(j)
            rows.append(dict(q, source=r.source, size=r["size"], time_jst=r.time_jst, l_name=dict(zip(map(tuple, E[KEY].values.tolist()), E.name)).get(tuple(j[a] for a in KEY), ""), **o))
    tally.save(T / "regression_l.csv", rows)
    pd.set_option("display.width", 250)
    F = pd.DataFrame(freq); print(F[F.source.isin(["tri", "retouch", "全部"])].drop(columns="target").to_string(index=False))
    M_ = pd.DataFrame(mo); print(M_[M_.source == "全部"].to_string(index=False))
    print(pd.DataFrame(dist).to_string(index=False)); print(pd.DataFrame(names).to_string(index=False))
    C = pd.DataFrame(ch); print(C.l_variant.value_counts().to_dict()); print(C[C.l_variant == "落ちる"].groupby(["size", "why"]).size().to_dict())
    print("l の型の入り", len(E), E.groupby(["source", "size", "sg"]).size().to_dict(), "新しい", len(new))
    print(pd.DataFrame(rows).drop(columns="reason").to_string(index=False))
    # 記録だけ(採用していない): 15分足の山谷を候補から抜いた場合の K56
    N2 = retarget(A, B.assign(tp1_name=B.tp1_name), "alt_h1wall")
    print("参考(不採用) 15分足の山谷なし: 型の入り", int((N2.result == "入る").sum()), N2[N2.result == "入る"].groupby("size").size().to_dict(),
          "K59のうち残る", len(N2[N2.result == "入る"].merge(kk[["cid", "k"]], on=["cid", "k"])), "rr20+", int((N2[N2.result == "入る"].rr >= 20).sum()))


if __name__ == "__main__":
    main(sys.argv[1])
