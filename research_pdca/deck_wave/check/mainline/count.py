"""見出しの数、向き・深さ・大きさ・K27 の列を作り直して比べる。使い方: python count.py studyの出力 作業フォルダ"""
from part import *
G, TMP = Path(sys.argv[1]), Path(sys.argv[2])
if __name__ == "__main__":
    W = M.World(str(TMP)); r = Rec2(W); X = {k: pd.concat([d, pd.DataFrame([r(x) for x in d.itertuples()], index=d.index)], axis=1) for k, d in lists(G).items()}; pickle.dump(X, open(TMP / "x10.pkl", "wb"))
    got = pd.read_pickle(G / "m51/mainline2_lists.pkl"); nm = dict(zip(SRC, list(got)[:4])); bad = {}
    for (k, l), d in X.items():
        z = got[nm[k]]; z = z[z.ladder == l.replace("-", ">")].reset_index(drop=True); assert len(z) == len(d) and (z.time.values == d.time.values).all() and (z.side.values == d.side.values).all(); t = bad.setdefault(k, {}); add = lambda n, v: t.__setitem__(n, t.get(n, 0) + int(np.sum(v))); add("行", len(d) * np.ones(1)); anti = np.where(d.side == "long", "下", "上"); add("日足", (z.daily_anti.values != (d.D == -1).values)); add("4時間", ((z.dir_H4.values == anti) != (d.H4 == -1).values)); add("日足不明", (z.dir_D == "不明").values != (d.D == 0).values); near = lambda a, b, e: ~np.isclose(a.astype(float), b.astype(float), atol=e, equal_nan=True)
        for a, b in (("wick", "depth_wick"), ("hc", "depth_close_htf"), ("lc", "depth_close_entry")): add(b, near(d[a].values, z[b].values, 1e-6))
        add("大きさ", near(d["size"].values, z.shape_ratio.values, 2e-3))
        if "ground" in d:
            i = (d.etype == "break").values & (d.D != -1).values
            for a, b in (("ground", "sign_build"), ("same", "sign_same"), ("pool", "sign_pool")): add(b, d[a].values[i].astype(float) != z[b].values[i])
    print("行ごとの違い(行 = 比べた数)", *bad.items(), sep="\n  ")
    for f, ls in FR.items():
        d = main(pd.concat([X[k, l] for l in ls for k in SRC])); b = ls[0].endswith("M15"); pat = ~d.method.isin(["line_htf", "slant_ret"]); hc = d.hc <= .786
        print(f, "本筋", cnt(d, b), "| 日足だけ", cnt((q := pd.concat([X[k, l] for l in ls for k in SRC]))[q.D != -1], b), "| 78.6% ひげ/上の足終値/入る足終値", cnt(d[d.wick <= .786], b), cnt(d[hc], b), cnt(d[d.lc <= .786], b), "| 型20% 型だけ", cnt(d[pat & (d["size"] >= .2)], b), "+深さ", cnt(d[hc & pat & (d["size"] >= .2)], b), "| +深さ、大きさを説明どおり(始まりの幅)で", cnt(d[hc & pat & (d.size_text >= .2)], b))
        br = d[d.etype == "break"]; br = br.assign(n=br[["ground", "same", "pool"]].astype(int).sum(axis=1)).sort_values("n", ascending=False, kind="stable").drop_duplicates(["side", "time"]); print("    K27 3つ/2つ/1つ以下", (br.n == 3).sum(), (br.n == 2).sum(), (br.n < 2).sum(), "抜け", len(br), "| 時期ごと不明の日足の抜け", (br.D == 0).sum())
        u = d.sort_values("time", kind="stable").drop_duplicates(["side", "time"]); un = u[(u.D == 0) | (u.H4 == 0)]; late = d[pd.to_datetime(d.time) >= pd.Timestamp("2022-02-10 22:00")]; q_ = pd.DatetimeIndex(W.F["M15"].t); q_ = pd.Series((q_[q_ >= "2022-02-10 22:00"].tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")).floor("D")).drop_duplicates(); q_ = q_[q_.dt.weekday < 5]; days = len(q_); wk = (q_ - pd.to_timedelta(q_.dt.weekday, unit="D")).nunique(); both = u[(u.D == 1) & (u.H4 == 1)]
        print("    不明: 日足", (u.D == 0).sum(), "4時間", (u.H4 == 0).sum(), "場面", linked(un) if len(un) else 0, "| 時期を外す(日", days, "週", wk, ")", cnt(late, b, days, wk), "期間内の不明", int(((late.D == 0) | (late.H4 == 0)).sum()), "| 日足も4時間も同じ・全期間", cnt(both, b))
        if len(un): print("    不明の期間", un.time.min(), un.time.max())
    b = main(pd.concat([X[k, l] for l in LADS[:2] for k in SRC])); t = pd.read_csv(DW / "tables/mainline_entries_big.csv", encoding="utf-8-sig"); print("本筋の表(大)", len(t), "自分", len(b), "過不足", len(set(zip(t.ladder.str.replace(">", "-"), t.side, t.time, t.etype)) ^ set(zip(b.lad, b.side, b.time.astype(str), b.etype))))
