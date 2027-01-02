"""実験。観測専用 / READY通知不可 / 売買未使用。設計者が別に書いた照らし。step_dd9_after(入った後の 1 分ごとの記録)を、60 場面、生の 1 分足から作り直して違いの数だけを出す。
勝ち負け・割合・合計は出さない。見る列: 行数・もうけの位置 pl_R・一番伸びた所 best_R・新しい 5 分足の実体・直近の押し安値・更新できなかった山の数。
python3 -B check_step_dd9_by_designer.py [数]"""
import sys
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
T = "research_pdca/v7_scenes/tables/"; n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
rd = lambda f: pd.read_csv(T + f, comment="#", dtype=str, keep_default_na=False)
ent = pd.concat([rd(f"step_dd9_entries_{k}.csv.gz") for k in range(3)]); now = rd("step_dw7_main.csv.gz").set_index("id")
cols = ["向き", "入る時刻_utc", "入る値段", "損切り", "利確"]; e = ent.set_index("id")
print("記録の場面", len(e), "同じ id が 2 つ", int(e.index.duplicated().sum()), "今の表と入り方が違う行", int((e[cols] != now.loc[e.index, cols]).any(axis=1).sum()), "落ちた行", int((now.loc[e.index, "組_合わせ"] == "落ちた(数えない)").sum()))
pick = pd.concat([e[e["元"] != e["元"].mode()[0]].sample(n // 2, random_state=71), e[e["元"] == e["元"].mode()[0]].sample(n - n // 2, random_state=72)])
aft = pd.concat([x[x["id"].isin(pick.index)] for x in (rd(f"step_dd9_after_{k}.csv.gz") for k in range(3))])
m = []
for y in (2022, 2023, 2024):
    d = pd.read_csv(f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz"); d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m.append(d[(d.t >= "2022-02-11") & (d.t < "2024-02-01")])
m = pd.concat(m).drop_duplicates("t").sort_values("t").reset_index(drop=True); tt = m.t.values
bad = dict.fromkeys(("行数", "pl_R", "best_R", "last_body_pips", "dip_px", "miss_total"), 0); cells = 0
for i, r in pick.iterrows():
    s = 1 if r["向き"] == "買い" else -1; p = "Bid" if s > 0 else "Ask"; t0 = pd.Timestamp(r["入る時刻_utc"]); E, S, G = (float(r[c]) for c in cols[2:])
    a = np.searchsorted(tt, np.datetime64(t0)); q = m.iloc[max(0, a - 3000):a + 1440 + 10]; q = q.assign(b=q.t.dt.floor("5min"))
    g = q.groupby("b").agg(o=(p + "Open", "first"), h=(p + "High", "max"), l=(p + "Low", "min"), c=(p + "Close", "last")); ends = (g.index + pd.Timedelta("5min")).values
    far, near = (g.h.values, g.l.values) if s > 0 else (-g.l.values, -g.h.values)      # 入る向きが上
    w = m.iloc[a:a + 1440]; lo, hi = (w[p + "Low"].values, w[p + "High"].values) if s > 0 else (-w[p + "High"].values, -w[p + "Low"].values); c = s * w[p + "Close"].values
    hit = np.flatnonzero((lo <= s * S) | (hi >= s * G)); N = hit[0] if len(hit) else len(w); rec = aft[aft["id"] == i]
    if len(rec) != N: bad["行数"] += 1; continue
    risk = abs(E - S); pl = (c[:N] - s * E) / risk; best = np.maximum.accumulate(np.r_[0, (hi[:N] - s * E) / risk])[1:]
    first = int(np.searchsorted(ends, np.datetime64(t0), "right")); body = s * (g.c.values - g.o.values); cells += N
    peak = [k for k in range(2, len(g) - 2) if far[k] > max(far[k - 1], far[k - 2]) and far[k] >= max(far[k + 1], far[k + 2])]; low = [k for k in range(2, len(g) - 2) if near[k] < min(near[k - 1], near[k - 2]) and near[k] <= min(near[k + 1], near[k + 2])]
    for z, (x, t) in enumerate(zip(rec.to_dict("records"), w.t.values[:N])):
        j = int(np.searchsorted(ends, t + np.timedelta64(1, "m"), "right")) - 1      # いま閉じている最後の 5 分足
        bad["pl_R"] += abs(float(x["pl_R"]) - pl[z]) > 6e-3; bad["best_R"] += abs(float(x["best_R"]) - best[z]) > 6e-3
        if j >= first: bad["last_body_pips"] += x["last_body_pips"] == "" or abs(float(x["last_body_pips"]) - 100 * body[j]) > .051
        d = [k for k in low if k + 2 <= j]; bad["dip_px"] += bool(d) and (x["dip_px"] == "" or abs(float(x["dip_px"]) - s * near[d[-1]]) > 6e-4)
        top, miss = -9e9, -1
        for k in peak:
            if first <= k and k + 2 <= j: miss, top = (max(miss, 0) + (0 if far[k] > top else 1)), max(top, far[k])
        bad["miss_total"] += int(x["miss_total"]) != max(miss, 0)
print("場面", len(pick), "分の数", cells, "違い", {k: int(v) for k, v in bad.items()})
