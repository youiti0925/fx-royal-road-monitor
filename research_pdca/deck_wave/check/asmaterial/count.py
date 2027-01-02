"""重ねた表の見出しを自分の列で数え直し、study の列と1行ずつ比べる。使い方: python count.py studyの出力 作業フォルダ"""
from build import *
G, TMP = Path(sys.argv[1]), Path(sys.argv[2]); d = pd.read_pickle(TMP / "x11.pkl"); q = pd.DatetimeIndex(M.World(str(TMP)).F["M15"].t); q = q[q >= START]
q = pd.Series((q.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")).floor("D")).drop_duplicates(); q = q[q.dt.weekday < 5]; DAYS, WEEKS = len(q), (q - pd.to_timedelta(q.dt.weekday, unit="D")).nunique(); print("日", DAYS, "週", WEEKS)
BIG, S5, S1 = P.LADS[:2], P.LADS[2:4], P.LADS[4:]
def n(x):
    f = lambda l, b: P.cnt(x[x.lad.isin(l)], b, DAYS, WEEKS)[2] if x.lad.isin(l).any() else 0
    return len(x), f(BIG, True), f(S5, False), f(S5 + S1, False)
br = d.etype == "break"; sl = d.pattern == "SLANT"
RULES = {"K53": d.lapsed == 0, "K10": ~(d.wall_line_dist_atrE <= 3), "K17": ~sl | (d.sep >= 2), "K28": ~br | (d.k28 == 1),
         "K42": ~br | ~((d.we > 0) & (d.we >= 2 * d.bb_e)) | ~((d.wb > 0) & (d.wb >= 2 * d.bb_b)), "K43": d.i >= 0, "K27": ~br | ((d.rise == 1) & (d.same == 1) & (d["pool"] == 1)),
         "K30": d["axes"] >= 2, "K49": d.five60 >= 3, "K50": d.six60 == 0}
if __name__ == "__main__":
    k = pd.Series(True, d.index); t = pd.read_csv(P.DW / "tables/asmaterial_cumulative.csv", encoding="utf-8-sig"); t = t[t.side == "ゆるい"]; print("本筋", n(d), t.iloc[0, 4:10].tolist())
    for i, (a, m) in enumerate(RULES.items(), 1): k &= m; print("+" + a, n(d[k]), "表", t.iloc[i][["entries", "big_per_week", "small5_per_day", "small5and1_per_day"]].tolist(), "| 1つだけ", n(d[m]))
    z = pd.concat(pd.read_pickle(G / "m51/core_rows_lists.pkl").values(), ignore_index=True); nm = dict(zip(pd.read_pickle(G / "m51/core_rows_lists.pkl"), P.SRC)); key = lambda a, l: list(zip(a, l.ladder, l.side, l.time.astype(str), l.etype, l.entry.round(5), l.stop.round(5), l.break_i.astype(int)))
    d["k"] = key(d.src, d); z["k"] = key(z.source.map(nm), z); d["m"] = d.groupby("k").cumcount(); z["m"] = z.groupby("k").cumcount(); y = z.set_index(["k", "m"]).reindex(pd.MultiIndex.from_frame(d[["k", "m"]])).reset_index(); print("行の鍵が無い", int(y.source.isna().sum()), len(z))
    pair = dict(lapsed="big_lapsed", wall_line_dist_atrE="wall_line_dist_atrE", wall_line_dist_atrD="wall_line_dist_atrD", wall_r1_dist_atrD="wall_r1_dist_atrD", axis_a="axis_a", axis_a_reached="axis_a_reached", axis_a_last="axis_a_last", axis_b="axis_b", axis_c="axis_c", axes="axes", fib_big_now="fib_big_now", line_ok="q2_line", five60="five", six60="six_block", five_ma="five_ma", five_osc="five_osc", five_action="five_action", q3_agree="q3_agree", q5_action="q5_action", swing_D="swing_D", swing_H4="swing_H4", swing_H1="swing_H1", swing_W="swing_W", swing_ltf="swing_ltf", htf_dow_side="htf_dow_side", ret_from_high_atr="ret_from_high_atr")
    for a, b in pair.items():
        u, v = d[a], y[b]; ne = (u.fillna("").astype(str).values != v.fillna("").astype(str).values) if u.dtype == object or a.startswith("swing") else ~np.isclose(u.astype(float), v.astype(float), atol=2e-3, equal_nan=True); print("  ", a, "違い", int(ne.sum()), [d.k[i][:4] + (u[i], v[i]) for i in np.nonzero(ne)[0][:2]] if ne.any() else "")
    ne = sl.values & (d.sep.values != y.sep_touches.fillna(-1).values); print("   sep 違い", int(ne.sum()), "/", int(sl.sum()))
    f = pd.read_csv(P.DW / "tables/asmaterial_entries_big.csv", encoding="utf-8-sig"); g = d[d.lad.isin(BIG)]; f["src"] = f.source.map(nm); f["lad"] = f.ladder.str.replace(">", "-"); o = ["src", "lad", "side", "time", "etype"]; g = g.assign(time=g.time.astype(str)); 
    for a, c in dict(K53="K53_1", K10="K10_1", K17="K17_1", K28="K28_1", K42="K42_22", K27="K27_2", K30="K30_1", K49="K49_1", K50="K50_1").items():
        best = c if a != "K42" else min((x for x in f if x.startswith("K42_")), key=lambda x: abs(int(f[x].sum()) - int(RULES[a][g.index].sum()))); print("   大の印", a, best, int(f[best].sum()), int(RULES[a][g.index].sum()), "行ごとの違い", int((f.sort_values(o, kind="stable")[best].values != g.assign(v=RULES[a][g.index].astype(int)).sort_values(o, kind="stable").v.values).sum()))
