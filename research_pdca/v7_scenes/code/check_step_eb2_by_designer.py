"""実験。観測専用 / READY通知不可 / 売買未使用。手順 EB2(似た場面の一覧)を、係のコードを使わずに確かめる(AI 本人)。
終わる時刻は 1 分足から自分で探す(勝ち負けは出さない)。勢いの 24 個は 5 分足を自分で作って計算し、20 個の相手を選び直す。"""
import glob, sys
import numpy as np, pandas as pd
T = "research_pdca/v7_scenes/tables/"; C = pd.Timestamp("2024-02-01")
rd = lambda n: pd.read_csv(T + n, comment="#", low_memory=False, keep_default_na=False)
b = []
for f in sorted(glob.glob("data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz")):
    d = pd.read_csv(f); d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); b.append(d[d.t < C])
m = pd.concat(b).drop_duplicates("t").sort_values("t").reset_index(drop=True); t = m.t.values
M = rd("step_dw6_main.csv.gz"); M = M[(M["組_合わせ"] == "主") & (M["形"] == "e2")].reset_index(drop=True)
M["et"] = pd.to_datetime(M["入る時刻_utc"]); M["s"] = np.where(M["向き"] == "買い", 1, -1); M["day"] = M.et.dt.date
# 1 終わる時刻
def end(r):
    k = np.searchsorted(t, np.datetime64(r.et)); sl, tp = float(r["損切り"]), float(r["利確"])
    for a in range(k, len(t), 5000):
        z = slice(a, a + 5000)
        hit = (m.BidLow.values[z] <= sl) | (m.BidHigh.values[z] >= tp) if r.s == 1 else (m.AskHigh.values[z] >= sl) | (m.AskLow.values[z] <= tp)
        if hit.any(): return pd.Timestamp(t[a + int(np.argmax(hit))]) + pd.Timedelta("1min")
    return pd.NaT
M["end"] = pd.to_datetime([end(r) for _, r in M.iterrows()])
e = pd.to_datetime(rd("step_eb2_ends.csv.gz").set_index("id")["終わった時刻"].replace("", None))
dif = (M.set_index("id").end - e.reindex(M.id)).dt.total_seconds() / 60
print("終わる時刻: 行", len(M), "違う", int((dif.abs() > 0).sum() + dif.isna().sum()), dif[dif.abs() > 0].head(8).to_dict())
# 2 決まり(全部の行)
S = rd("step_eb2_similar.csv.gz"); P = S[S["相手のid"] != ""].copy(); E = M.set_index("id")
a, q = E.loc[P["今のid"]], E.loc[P["相手のid"]]
print("相手の行", len(P), "24時間より近い", int((q.et.values > a.et.values - np.timedelta64(24, "h")).sum()), "まだ終わっていない", int((~(e.reindex(P["相手のid"]).values <= a.et.values)).sum()),
      "同じ日2つ", int(P.assign(d=q.day.values).duplicated(["今のid", "表し方", "d"]).sum()), "20個より多い", int((P.groupby(["今のid", "表し方"]).size() > 20).sum()))
# 3 ただ新しい・勢い を選び直す
x = m.set_index("t").resample("5min").agg({"BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna(); pc = x.BidClose.shift()
atr = pd.concat([x.BidHigh - x.BidLow, (x.BidHigh - pc).abs(), (x.BidLow - pc).abs()], axis=1).max(axis=1).ewm(alpha=1 / 14, adjust=False).mean()
mom = ((x.BidClose - x.BidClose.shift(6)) / atr).values; ct = (x.index + pd.Timedelta("5min")).values
k = np.searchsorted(ct, M.et.values, "right") - 1; V = np.array([mom[i - 23:i + 1] for i in k]) * M.s.values[:, None]
ee = e.reindex(M.id).values; et = M.et.values; ids = M.id.values; day = M.day.values
G = {g: d.sort_values("順番") for g, d in P.groupby(["今のid", "表し方"])}
bad = {"ただ新しい": [], "勢い": []}; cor = []
for i in range(len(M)):
    ok = np.flatnonzero((et <= et[i] - np.timedelta64(24, "h")) & (ee <= et[i]))
    for way, key in (("ただ新しい", -et[ok].astype("int64").astype(float)), ("勢い", np.abs(V[ok] - V[i]).mean(1))):
        seen, out = set(), []
        for j in ok[np.argsort(key, kind="stable")]:
            if day[j] in seen: continue
            seen.add(day[j]); out.append(ids[j])
            if len(out) == 20: break
        g = G.get((ids[i], way)); got = set(g["相手のid"]) if g is not None else set()
        if got != set(out): bad[way].append((ids[i], len(got ^ set(out))))
    g = G.get((ids[i], "勢い"))
    if g is not None:
        pos = {p: n for n, p in enumerate(ids)}; cor += [(np.abs(V[pos[p]] - V[i]).mean(), float(v)) for p, v in zip(g["相手のid"], g["似ている度合い"])]
c = np.array(cor); print("選び直し: 違う場面", {w: (len(v), v[:6]) for w, v in bad.items()}); f = np.polyfit(c[:, 0], c[:, 1], 1)
print("勢いの % = 100 − 距離×", round(-f[0], 3), "切片", round(f[1], 3), "ずれ最大", round(float(np.abs(np.polyval(f, c[:, 0]) - c[:, 1]).max()), 3))
