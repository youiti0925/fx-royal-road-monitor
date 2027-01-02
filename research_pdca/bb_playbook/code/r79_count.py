"""ボリンジャー第 79 回(実験。1 回だけの確かめ)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
PREREG_r79_confirm.md の決まりのまま、ドル円 2024-02-01〜2026-12-18 で r73 の形(30 分で勝っていなければ降りる → 高値・安値を
1 分足の終値で越えたら入り直す。3 回まで。2 倍に足りない入り直しは入らない)を数える。1 回入るごとに 0.5 pips 引く。
絵:245 枚のうち 245 枚を開いて LOOK_R79_BY_DESIGNER.csv に 1 枚ずつ書いた(降りた足まで描いた絵。後から見た感想)。
数える前に、係の表(r79_reentry.csv)の降りた所を、この中で 1 分足から別にたどり直して突き合わせる(所有者 M615)。"""
import os, glob, numpy as np, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"; k = ["row", "N", "attempt", "side", "entry_utc"]
R = pd.read_csv(T + "r79_reentry.csv", comment="#"); R = R[R["T"] == 30].sort_values(k + ["leg"]).reset_index(drop=True)
bad = R[(R.leg > 1) & (R.rr_ok != "yes")].groupby(k).leg.min().rename("cut"); R = R.merge(bad, on=k, how="left"); U = R[R.cut.isna() | (R.leg < R.cut)].copy()
K = pd.read_csv(T + "r79_key.csv", comment="#"); L = pd.read_csv(T + "LOOK_R79_BY_DESIGNER.csv", comment="#")
U = U.merge(K[k + ["leg", "name"]], on=k + ["leg"], how="left", validate="one_to_one")
assert len(U) == len(K) == len(L) == 245 and U.name.notna().all() and set(L.name) == set(K.name) and L.note.nunique() == 245
assert all(os.path.exists(B + p) for p in L.picture) and (L.drawn_ok == "yes").all()
# ---- 1 分足から別にたどり直す
D = pd.concat([pd.read_csv(f, parse_dates=["DateTime"]) for f in sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[456]*.csv.gz"))]).drop_duplicates("DateTime").sort_values("DateTime").reset_index(drop=True)
D = D[(D.DateTime >= "2024-01-01") & (D.DateTime < "2026-12-19")].reset_index(drop=True); tt = D.DateTime.values
gaps = [(tt[i], tt[i + 1]) for i in np.where(np.diff(tt) > np.timedelta64(72, "h"))[0]]
def walk(r):
    s = 1 if r.side == "buy" else -1; p = "Bid" if s > 0 else "Ask"; H, Lo, C = D[p + "High"].values, D[p + "Low"].values, D[p + "Close"].values
    t0 = np.datetime64(pd.Timestamp(r.leg_entry_utc)); end = np.datetime64(pd.Timestamp(r.signal_utc) + pd.Timedelta(days=10)); chk = t0 + np.timedelta64(30, "m")
    i0, i1 = np.searchsorted(tt, t0), np.searchsorted(tt, end); ic = np.searchsorted(tt, chk)
    hs = np.where((Lo[i0:i1] <= r.leg_stop_price) if s > 0 else (H[i0:i1] >= r.leg_stop_price))[0]
    ht = np.where((H[i0:i1] >= r.target) if s > 0 else (Lo[i0:i1] <= r.target))[0]
    a = i0 + hs[0] if len(hs) else 10**9; b = i0 + ht[0] if len(ht) else 10**9; first = min(a, b)
    if first >= ic and ic < i1 and s * (C[ic - 1] - r.leg_entry_price) <= 1e-9: return tt[ic - 1], C[ic - 1], "flat_exit", i0
    if first < 10**9: return (tt[a], r.leg_stop_price, "stop", i0) if a <= b else (tt[b], r.target, "target", i0)
    return tt[i1 - 1], C[i1 - 1], "life_end", i0
mis = []; mfe = []; gp = []
for r in U.itertuples():
    ot, op, why, i0 = walk(r); s = 1 if r.side == "buy" else -1; p = "Bid" if s > 0 else "Ask"
    if why != r.leg_reason or abs(op - r.leg_out_price) > 1e-6 or pd.Timestamp(ot) != pd.Timestamp(r.leg_out_utc): mis.append((r.name, why, r.leg_reason, op, r.leg_out_price))
    i2 = np.searchsorted(tt, np.datetime64(pd.Timestamp(r.leg_out_utc)))
    best = (D[p + "High"].values[i0:i2 + 1].max() - r.leg_entry_price) if s > 0 else (r.leg_entry_price - D[p + "Low"].values[i0:i2 + 1].min())
    if r.leg_reason == "stop" and i2 > i0: best = (D[p + "High"].values[i0:i2].max() - r.leg_entry_price) if s > 0 else (r.leg_entry_price - D[p + "Low"].values[i0:i2].min())
    mfe.append(max(best, 0) * 100)
    a, b = np.datetime64(pd.Timestamp(r.signal_utc)), np.datetime64(pd.Timestamp(r.leg_out_utc)); gp.append(any(g0 < b and g1 > a for g0, g1 in gaps))
    if r.leg > 1:   # 入り直しの値段 = 合図の足の終値、最初の入りからの高値(安値)を越えている
        j = np.searchsorted(tt, np.datetime64(pd.Timestamp(r.leg_entry_utc))) - 1; c = D[p + "Close"].values[j]
        if abs(c - r.leg_entry_price) > 1e-6: mis.append((r.name, "re-entry price", c, r.leg_entry_price, ""))
print(f"突き合わせ: 245 回のうち、降りた所が私のたどり直しと違う回 {len(mis)}"); [print("  ", m) for m in mis[:20]]
assert not mis, "係の表と合わない。数えない"
U["mfe_pips"] = mfe; U["gap_mine"] = gp; U["pips"] = (U.leg_out_price - U.leg_entry_price) * np.where(U.side == "buy", 1, -1) * 100 - 0.5
gs = U.groupby(k).gap_mine.any().rename("gap_scene_mine"); U = U.merge(gs, on=k); print(f"データの穴をまたぐ場面(数から外す): {int(gs.sum())} / {len(gs)} 場面(係の表の gap_scene=○ は {int((R.gap_scene=='○').sum())} 行)")
U = U[~U.gap_scene_mine]
# ---- 数える
c = U.groupby(k).agg(tot=("pips", "sum"), legs=("leg", "max"), mfe_pips=("mfe_pips", "max"), last_reason=("leg_reason", "last"), names=("name", lambda x: " ".join(x))).reset_index()
S = pd.read_csv(T + "r79_state.csv", comment="#"); d = c.merge(S[k + ["stop_pips", "target", "entry_price", "pre120_move_pips", "pre30_move_pips", "h1_sma20_slope_pips", "h4_sma20_slope_pips", "d3_pos", "stop_over_atr", "hour_utc"]], on=k, validate="one_to_one"); assert len(d) == len(c)
d["mfe_r"] = d.mfe_pips / d.stop_pips; d["half"] = np.where(d.entry_utc < "2025-07-01", "前半(2024-02〜2025-06)", "後半(2025-07〜2026-12)")
def line(n, x): print(f"  {n}: {len(x)} 場面 {(x>0).sum()} 勝 {(x<=0).sum()} 敗 {100*(x>0).mean() if len(x) else 0:.0f}% {x.sum():+.0f} pips(1 場面 {x.mean() if len(x) else 0:+.1f})")
print(f"入った回数 {len(U)}(1 回目 {(U.leg==1).sum()}・2 回目 {(U.leg==2).sum()}・3 回目 {(U.leg==3).sum()}) / 出口 {U.leg_reason.value_counts().to_dict()}")
for lg in (1, 2, 3): x = U[U.leg == lg]; print(f"  {lg} 回目だけ: {len(x)} 回 {(x.pips>0).sum()} 勝 {x.pips.sum():+.0f} pips")
print("合格の線"); line("全部", d.tot); [line(h, x.tot) for h, x in d.groupby("half")]
ok = d.tot.sum() > 0 and all(x.tot.sum() > 0 for _, x in d.groupby("half")); print("  →", "残った(全部・前半・後半とも黒字)" if ok else "2 年に合わせただけ(合格の線に届かない)")
print("予想 2:入る前 2 時間に逆へ 20 pips より大きく"); line("逆へ 20 超", d[d.pre120_move_pips < -20].tot); line("ほか", d[d.pre120_move_pips >= -20].tot)
print("予想 3:損切り"); line("40 超", d[d.stop_pips > 40].tot); line("15〜25", d[(d.stop_pips > 15) & (d.stop_pips <= 25)].tot); line("15 以下", d[d.stop_pips <= 15].tot); line("25〜40", d[(d.stop_pips > 25) & (d.stop_pips <= 40)].tot)
print("予想 4:入った時刻(UTC)"); line("5〜11 時", d[(d.hour_utc >= 5) & (d.hour_utc <= 11)].tot); line("ほか", d[(d.hour_utc < 5) | (d.hour_utc > 11)].tot)
print("年"); [line(str(y), x.tot) for y, x in d.groupby(d.entry_utc.str[:4])]; print("向き"); [line(y, x.tot) for y, x in d.groupby("side")]
print("勝った場面の pips(大きい順):", sorted(d[d.tot > 0].tot.round(0).astype(int).tolist(), reverse=True))
# ---- 1 場面ずつの記録(所有者 M681)。負けの分けは AI の仮の決め方(機械)。
def cat(r):
    if r.tot > 0: return "勝ち"
    if r.mfe_r >= 2: return "損切りの 2 倍以上伸びたのに戻された(逃げる所だった)"
    if r.mfe_r >= 1: return "損切りの 1 倍は伸びて戻された"
    if r.last_reason == "flat_exit": return "勢いが出ず小さく降りた"
    return "伸びる前に損切り(入るタイミングか、入る価値がなかった)"
d["分け"] = d.apply(cat, axis=1); print("負けの分け(場面)"); [print(f"  {a}: {len(x)} 場面 {x.tot.sum():+.0f} pips") for a, x in d[d.tot <= 0].groupby("分け")]
n = dict(zip(L.name, L.note)); d["見えた事"] = d.names.map(lambda s: " / ".join(f"{a}:{n[a]}" for a in s.split()))
d.round(2).to_csv(T + "r79_trades.csv", index=False); print("1 場面ずつの表:", "research_pdca/bb_playbook/tables/r79_trades.csv", len(d), "行")
