"""実験。観測専用 / READY通知不可 / 売買未使用。入りの一覧・残り方・回数。結果(勝ち負け)は数えない。
python -B tally.py DIR     DIR = v6.py scan の出力(DIR/n60, DIR/n120 = legvar.py の出力)
python -B tally.py docs    tables/rules_45.csv, CONDITIONS_USED.csv, assumptions.csv"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import pandas as pd                                        # noqa: E402

T = HERE / "tables"
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。勝ち負け・出方は計算していない(入りの本数と判定だけ)。\n"
YEARS = {"2022(2/11〜)": ("2022-02-11", "2023-01-01"), "2023": ("2023-01-01", "2024-01-01"), "2024(1月)": ("2024-01-01", "2024-02-01"),
         "全体": ("2022-02-11", "2024-02-01")}
KEY = ["size", "cid", "brk"]


def save(path, D, cols=None):
    with open(path, "w", encoding="utf-8") as f:
        f.write(HEAD); pd.DataFrame(D, columns=cols).to_csv(f, index=False)


def read(folder, stem):
    fs = sorted(Path(folder).glob(f"{stem}_*.csv"))
    out = []
    for f in fs:
        try: out.append(pd.read_csv(f, dtype={"cid": str}))
        except pd.errors.EmptyDataError: pass
    return pd.concat(out, ignore_index=True)


def span(X, y, col="time_utc"):
    a, z = YEARS[y]
    return X[(X[col] >= a) & (X[col] < z)]


def entries_of(A, flags, walk=True, subst=None, drop=()):
    cols = [(subst or {}).get(g, g) for g in flags if g not in drop]
    X = A[A.WALK == 1] if walk else A
    E = X[X[cols].all(axis=1)].sort_values(["time_utc", "brk"])
    return E.drop_duplicates(KEY).drop_duplicates(["size", "sg", "time_utc"])


def public(X):
    """entries.csv / near.csv の列。"""
    ans = [c for c in X.columns if c.startswith("ans_")]
    O = X[["name", "size", "time_utc", "time_jst"]].copy()
    O["side"] = ["買い" if s > 0 else "売り" for s in X.sg]
    O["entry_strategy"] = X.strategy
    O["at"] = X["at"]
    for c in ["kind", "ptf", "line", "leg_S", "leg_F", "depth", "band_lo", "band_hi", "flip_line", "flip_tf", "flip_ok", "flip_role", "flip_strong",
              "flip_cross", "A", "B", "C"]: O[c] = X[c]
    O["triple_count"] = X.naxes
    for c in ["entry", "stop", "stop_name", "stop_pips", "height", "stop_x_h", "target", "tname", "t_pips", "rr", "mm", "rr_mm",
              "m431_stop_pips", "rr_m431", "dist"]: O[c] = X[c]
    O = O.rename(columns=dict(line="neck", height="pattern_height_pips", dist="neck_to_entry_pips", leg_S="leg_start", leg_F="leg_end"))
    O["five_count"] = X.n5; O["neck_cross_24h"] = X.cross
    O["k10_atr_pips"] = X.k10_atr_pips; O["k10_yen_pips"] = X.k10_rn_pips; O["k10_wall_pips"] = X.k10_lvl_pips
    for c in ans: O[c[4:]] = X[c]
    for c in ["sg", "cid", "brk", "k", "visit"]: O[c] = X[c]
    return O


def tables(folder):
    import v6
    A = read(folder, "mom"); P = read(folder, "pat"); S = read(folder, "scn")
    A = span(A, "全体").reset_index(drop=True); P = span(P, "全体").reset_index(drop=True)
    S = span(S, "全体", "first_utc").sort_values("first_utc").drop_duplicates(["size", "sg", "s", "S"])
    scene = A[A[["WAVE", "REACH", "INPULL"]].all(axis=1)]
    assert len(scene) == len(A)
    E = entries_of(A, v6.FLAGS).copy()
    E["name"] = [f"E{i:03d}" for i in range(1, len(E) + 1)]
    pub_cols = list(public(A.head(0).assign(name=[])).columns)
    save(T / "entries.csv", public(E) if len(E) else None, pub_cols)

    # 全部の入る瞬間(開いた場面の中の首抜けと戻りの合図。関門を通らない物も全部)
    M = A[(A.WALK == 1) & (A.ORIGIN == 1)].sort_values(["time_utc", "size", "cid", "k"]).copy()
    M["name"] = [f"A{i:04d}" for i in range(1, len(M) + 1)]
    OM = public(M)
    OM.insert(6, "stopped_by", [";".join(g for g in v6.FLAGS if not q[g]) for q in M[v6.FLAGS].to_dict("records")])
    save(T / "all_moments.csv", OM)
    ONLY6 = ["K03", "K05", "K06", "K08", "K30", "K56"]
    ms = []
    for size in ("BIG", "SMALL"):
        for y in YEARS:
            m_ = span(M[M["size"] == size], y); a0, z0 = map(pd.Timestamp, YEARS[y]); weeks = (z0 - a0).days / 7
            for what, X_ in (("全部の入る瞬間", m_), ("K03/K05/K06/K08/K30/K56 だけで止めた後", m_[m_[ONLY6].all(axis=1)])):
                one = X_.drop_duplicates(KEY).drop_duplicates(["sg", "time_utc"])
                ms.append(dict(size=size, year=y, what=what, moments=len(X_), breakout=int((X_.strategy == "breakout").sum()),
                               retest=int((X_.strategy == "retest").sum()), turn=int((X_.strategy == "turn").sum()), moments_per_week=round(len(X_) / weeks, 2),
                               patterns=len(one), patterns_per_week=round(len(one) / weeks, 2)))
            x_ = m_
            for g in ONLY6:
                x_ = x_[x_[g] == 1]
                ms.append(dict(size=size, year=y, what=f"順に足す: {g} まで", moments=len(x_), moments_per_week=round(len(x_) / weeks, 2),
                               patterns=len(x_.drop_duplicates(KEY))))
    save(T / "moments_summary.csv", ms)
    # 損切りの幅と、入る値段から線/首まで(戦略ごと)
    st_ = []
    for size in ("BIG", "SMALL", "両方"):
        for strat in ("breakout", "retest", "turn", "turn(線)", "turn(首)"):
            m_ = M if size == "両方" else M[M["size"] == size]
            x_ = m_[m_.strategy == strat.split("(")[0]]
            if "(" in strat: x_ = x_[x_["at"] == ("flip" if "線" in strat else "neck")]
            row = dict(size=size, strategy=strat, moments=len(x_), rr2_or_more=int((x_.K56 == 1).sum()))
            for col, nm in (("stop_pips", "stop"), ("dist", "entry_to_line")):
                v_ = x_[col].abs() if col == "dist" else x_[col]
                for q_, f_ in (("min", v_.min), ("median", v_.median), ("max", v_.max)): row[f"{nm}_{q_}"] = round(float(f_()), 1) if len(x_) else None
            st_.append(row)
    save(T / "stop_stats.csv", st_)
    print(pd.DataFrame(st_).to_string(index=False))
    sk = span(read(folder, "skip"), "全体")
    print("線turn: 5pips超で入らなかった", sk.groupby("size").size().to_dict(), " 首turn:", P[(P.WAVE == 1) & (P.INPULL == 1) & (P.REACH == 1)].groupby("size").turn_skipped.sum().to_dict())
    print(pd.DataFrame(ms).query("year=='全体'").to_string(index=False))
    for size in ("BIG", "SMALL"):
        m_ = M[M["size"] == size]
        print(size, "moments stopped by each", {g: int((m_[g] == 0).sum()) for g in ONLY6})

    # 惜しい見送り: 止めた関門が3つ以下(型の段階で落ちた時の K30 は同じ理由なので数えない)
    X = A[A.WALK == 1].copy()
    pfail = (X[["ZONE", "K34", "PQA", "PQB", "PQC", "PQD"]] == 0).any(axis=1)
    failed = [[g for g in v6.FLAGS if not q[g] and not (g == "K30" and p)] for q, p in zip(X[v6.FLAGS].to_dict("records"), pfail)]
    X["failed"] = [";".join(x) for x in failed]; X["nfail"] = [len(x) for x in failed]
    B = X[(X.nfail > 0) & (X.nfail <= 3)].sort_values(["nfail", "time_utc", "size", "cid", "k"]).drop_duplicates(KEY).drop_duplicates(["sg", "time_utc"])
    pool = X.sort_values(["nfail", "time_utc", "size", "cid", "k"]).drop_duplicates(KEY).drop_duplicates(["sg", "time_utc"])
    # 絵は大小 x (turn / それ以外) の4組から3枚ずつ、止めた関門が少ない順・時刻順(見た目で選ばない)
    one = X[X.nfail > 0].sort_values(["nfail", "time_utc", "size", "cid", "k"])
    picks = []; seen = set()
    for s_ in ("BIG", "SMALL"):
        for is_turn in (True, False):
            G = one[(one["size"] == s_) & ((one.strategy == "turn") == is_turn)]
            got = 0
            # turn は首の折り返しも必ず1枚(型のある方も目で見るため)
            if is_turn: G = pd.concat([G[G["at"] == "neck"].head(12), G.drop(G[G["at"] == "neck"].head(12).index)]) if len(G) else G
            used_neck = False
            for i_, q_ in G.iterrows():
                if is_turn and q_["at"] == "neck" and used_neck: continue
                key = (q_["sg"], q_["time_utc"]); key2 = (s_, q_["cid"], q_["brk"])
                if key in seen or key2 in seen: continue
                seen |= {key, key2}; picks.append(i_); got += 1
                used_neck = used_neck or q_["at"] == "neck"
                if got == 3: break
    N = one.loc[picks]; extra = int((N.nfail > 3).sum())
    N = N.sort_values(["nfail", "time_utc"]).copy(); N["name"] = [f"N{i:03d}" for i in range(1, len(N) + 1)]
    ON = public(N); ON["nfail"] = N.nfail; ON["failed"] = N.failed; ON["within3"] = (N.nfail <= 3).astype(int)
    save(T / "near.csv", ON)
    allnear = public(B.assign(name="")); allnear["nfail"] = B.nfail; allnear["failed"] = B.failed
    save(T / "near_all_le3.csv", allnear)

    fun, freq, only, var, mins = [], [], [], [], []
    for size in ("BIG", "SMALL"):
        for y in YEARS:
            p = span(P[P["size"] == size], y); a = span(A[(A["size"] == size) & (A.WALK == 1)], y); e = span(E[E["size"] == size], y)
            n = lambda X_: len(X_.drop_duplicates(["cid", "brk"]))
            prev = n(p); order = 0
            fun.append(dict(size=size, year=y, order=0, gate="型", name="下の足の型で首を実体0.3ATR抜け+次の足(大=15分足 / 小=5分足)", remain=prev, removed=0))
            ok = pd.Series(True, index=p.index)
            for g in v6.PSTAGE:
                ok &= p[g] == 1; now = n(p[ok]); order += 1
                fun.append(dict(size=size, year=y, order=order, gate=g, name=v6.NAME[g], remain=now, removed=prev - now)); prev = now
            flipa = a[a["at"] == "flip"]; a = a[(a["at"] != "flip") & a[v6.PSTAGE].all(axis=1)]
            ok = pd.Series(True, index=a.index)
            for g in v6.MGATES:
                ok &= a[g] == 1; now = n(a[ok]); order += 1
                fun.append(dict(size=size, year=y, order=order, gate=g, name=v6.NAME[g], remain=now, removed=prev - now)); prev = now
            e_neck = e[e["at"] != "flip"]
            fun.append(dict(size=size, year=y, order=order + 1, gate="同じ分は1回", name="同じ向き同じ分の重なりを除く(AI)", remain=len(e_neck), removed=prev - len(e_neck)))
            ok = pd.Series(True, index=flipa.index); prev = len(flipa); order = 100
            fun.append(dict(size=size, year=y, order=order, gate="線turn", name="型なし: 役割が変わった線の折り返し(5pips以内)の瞬間の数", remain=prev, removed=0))
            for g in v6.MGATES:
                ok &= flipa[g] == 1; now = int(ok.sum()); order += 1
                fun.append(dict(size=size, year=y, order=order, gate="線turn " + g, name=v6.NAME[g], remain=now, removed=prev - now)); prev = now
            a0, z0 = map(pd.Timestamp, YEARS[y]); weeks, days = (z0 - a0).days / 7, len(pd.bdate_range(a0, z0 - pd.Timedelta("1D")))
            sc = span(S[S["size"] == size], y, "first_utc"); ps = p[(p.WAVE == 1) & (p.INPULL == 1) & (p.REACH == 1)]
            freq.append(dict(size=size, year=y, entries=len(e), per_week=round(len(e) / weeks, 3), per_day=round(len(e) / days, 3),
                             target="週1回ほど" if size == "BIG" else "1日数回", waves_that_reached_band=len(sc), patterns_in_a_scene=n(ps),
                             patterns_in_a_scene_per_week=round(n(ps) / weeks, 2)))
            # 1つの関門だけの止める割合(場面の型・瞬間に対して)
            base_p = p[(p.WAVE == 1) & (p.INPULL == 1) & (p.REACH == 1)]
            base = span(A[(A["size"] == size) & (A.WALK == 1)], y)
            for g in v6.FLAGS:
                Bg = base_p if g in ("MINH", "ZONE", "K34", "PQA", "PQB", "PQC", "PQD", "ORIGIN") else base
                if g in ("WAVE", "REACH", "INPULL"): Bg = p
                if g == "K27": Bg = Bg[Bg.strategy == "breakout"]
                if g in ("K43", "K24"): Bg = Bg[Bg.strategy == "retest"]
                without = span(entries_of(A[A["size"] == size], v6.FLAGS, drop=(g,) + (("K30",) if g in ("ZONE", "K34", "PQA", "PQB", "PQC", "PQD") else ())), y)
                only.append(dict(size=size, year=y, gate=g, name=v6.NAME[g], checked=len(Bg), stops_alone_pct=round(100 * float((Bg[g] == 0).mean()), 1) if len(Bg) else None,
                                 entries_now=len(e), entries_without_this_gate=len(without)))
        m = X[X["size"] == size].groupby(["cid", "brk"]).nfail.min().value_counts().sort_index()
        for k_, v_ in m.items(): mins.append(dict(size=size, gates_failed_at_best_moment=int(k_), patterns=int(v_)))

    # 参考の別案(数えるだけ)
    A2 = A.merge(P[["size", "cid", "brk", "C_design"]], on=["size", "cid", "brk"], how="left")
    A2["ZONE_design"] = ((A2.A == 1) | (A2.C_design == 1)).astype(int)
    A2["K56_either"] = ((A2.K56 == 1) | (A2.K56_mm == 1)).astype(int)
    alts = [("K10_50sen", "K10 のキリ番に50銭も入れる(v5)", dict(subst=dict(K10="K10_half"))),
            ("zone_deepest", "型の底は一番深い点だけ帯の中ならよい", dict(subst=dict(ZONE="ZONE_deep"), drop=("K30",))),
            ("flip_design", "線の資格(2回止まる・強い抜け・K23・行き来)を問わない(設計の文だけ)", dict(subst=dict(ZONE="ZONE_design"), drop=("K30",))),
            ("target_measured", "利確を型の値幅にする", dict(subst=dict(K56="K56_mm"))),
            ("target_either", "利確は型の値幅か山谷の遠い方", dict(subst=dict(K56="K56_either"))),
            ("stop_m431", "戻りの入りの損切りを5分足の戻りの先+帯の外(M431)にする", dict(subst=dict(K56="K56_m431"))),
            ("walk_no_height", "「型の高さをもう取ったら終わり」を外す", dict(walk=False)),
            ("K40_v5", "K40 を v5 のまま(上の足の帯・線)", dict(subst=dict(K40="K40_v5"))),
            ("neck_rline", "首の線にも24時間の行き来の関門を当てる", dict(extra="RLINE_neck"))]
    for size in ("BIG", "SMALL"):
        base_n = len(entries_of(A2[A2["size"] == size], v6.FLAGS))
        for key, text, kw in alts:
            ex = kw.pop("extra", None) if "extra" in kw else None
            flags = v6.FLAGS + ([ex] if ex else [])
            var.append(dict(size=size, change=key, what=text, entries_now=base_n, entries_with_change=len(entries_of(A2[A2["size"] == size], flags, **kw))))
            if ex: kw["extra"] = ex
        for Nb in (60, 120):
            d = Path(folder) / f"n{Nb}"
            if not d.is_dir(): continue
            An = span(read(d, "mom"), "全体"); Pn = span(read(d, "pat"), "全体")
            p = Pn[Pn["size"] == size]; ok = p[v6.PSTAGE].all(axis=1)
            var.append(dict(size=size, change=f"leg_bars_{Nb}", what=f"波を探す本数を500でなく{Nb}(型の段階を全部通る型 {int(ok.sum())})", entries_now=base_n,
                            entries_with_change=len(entries_of(An[An["size"] == size], v6.FLAGS))))
    save(T / "funnel.csv", fun); save(T / "frequency.csv", freq); save(T / "only_removed.csv", only); save(T / "variants.csv", var); save(T / "min_fail.csv", mins)

    F = pd.DataFrame(fun)
    print(F[F.year == "全体"].pivot(index=["order", "gate"], columns="size", values="remain").to_string())
    print(pd.DataFrame(freq).to_string(index=False))
    print(pd.DataFrame(var)[["size", "change", "entries_with_change", "what"]].to_string(index=False))
    print("entries", len(E), "near<=3", len(B), "near shown", len(N), "extra over 3:", extra, "moments", len(A), "patterns", len(P))
    print(ON[["name", "size", "time_jst", "side", "entry_strategy", "stop_pips", "pattern_height_pips", "rr", "nfail", "failed"]].to_string(index=False))
    # 場面の大きさ
    sc = P[(P.WAVE == 1) & (P.INPULL == 1) & (P.REACH == 1)]
    print(sc.groupby("size")[["A", "C", "C_design", "A_deep", "C_deep", "reachA", "reachC"]].sum().to_string())


if __name__ == "__main__":
    if sys.argv[1] == "docs":
        import docs
        docs.write()
    else: tables(sys.argv[1])
