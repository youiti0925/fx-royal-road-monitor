"""別ルート dride82(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
前の回で分かった負けの原因(dride81):抜けた後に値段が箱の中へ戻り、箱の中の損切りに当たる。その後で元の向きへ行く回が多い。
今回それを直すために変える所:損切りで降ろされた後、値段が元の入った値段を 5 分足の終値でまた越えたら、1 回だけ入り直す。
場面は dride72 の 77 回 + dride80 の 75 回 = 152 回(同じ 152 回で、元の形 a と、a + 入り直しを並べる)。
入り直す所までの絵 60 枚を、結果を開く前に AI 本人が全部見て「入る・入らない」を先に書いた(LOOKED_ALT.csv の dride82_blind、先にコミット済み)。"""
import sys, glob, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride82_blind")
T = B + "research_pdca/v9_maride/tables/"
sc = pd.read_csv(T + "dride82_scenes.csv", comment="#"); rs = pd.read_csv(T + "dride82_result.csv", comment="#")
key = pd.read_csv(T + "dride82_key.csv", comment="#")
a72 = pd.read_csv(T + "dride79_result.csv", comment="#")[["name", "side", "in_utc", "a_reason", "a_pips"]].assign(src=72)
a80 = pd.read_csv(T + "dride80_result.csv", comment="#")[["name", "side", "in_utc", "a_reason", "a_pips"]].assign(src=80)
A = pd.concat([a72, a80], ignore_index=True)
d = A.merge(sc.drop(columns=["side", "a_pips"]), on=["name", "src"], how="left").merge(rs[["name", "src", "r_reason", "r_pips", "r_minutes", "r_mfe_pips", "gap"]], on=["name", "src"], how="left")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride82_blind"].copy()
L["no"] = L.picture.str.extract(r"(X\d\d)\.png"); L = L.merge(key[["no", "name", "src"]], on="no")
d = d.merge(L[["name", "src", "no", "enter", "note"]], on=["name", "src"], how="left")
d["state"] = d.state.fillna("aは損切りでない"); d["r_pips"] = d.r_pips.where(d.state == "入り直し")
d["tot_pips"] = d.a_pips + d.r_pips.fillna(0)
# ---- 係の数字を、自分の別の計算で確かめる(M615)----
fs = sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))
m = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True); m["DateTime"] = pd.to_datetime(m["DateTime"]); m = m[m.DateTime < "2024-02-01"].sort_values("DateTime").reset_index(drop=True)
t = m.DateTime.values
def sim(side, t_in, px, stop, t2):
    i0 = np.searchsorted(t, np.datetime64(pd.Timestamp(t_in))); end = np.datetime64(pd.Timestamp(t_in) + pd.Timedelta(days=10))
    hi = m.BidHigh.values if side == "BUY" else m.AskHigh.values; lo = m.BidLow.values if side == "BUY" else m.AskLow.values
    cl = m.BidClose.values if side == "BUY" else m.AskClose.values; sg = 1 if side == "BUY" else -1
    for i in range(i0, len(t)):
        if t[i] >= end: return "time", round(sg * (cl[i - 1] - px) * 100, 1)
        if (lo[i] <= stop) if sg == 1 else (hi[i] >= stop): return "stop", round(sg * (stop - px) * 100, 1)
        if (hi[i] >= t2) if sg == 1 else (lo[i] <= t2): return "target", round(sg * (t2 - px) * 100, 1)
    return "data_end", round(sg * (cl[-1] - px) * 100, 1)
bad = []
for _, r in d[d.state == "入り直し"].iterrows():
    rr, pp = sim(r.side, r.r_in_utc, r.r_in_price, r.r_stop, r.r_t2)
    if rr != r.r_reason or abs(pp - r.r_pips) > 0.25: bad.append((r["name"], r.r_reason, r.r_pips, rr, pp))
print(f"自分の別の計算で入り直し {int((d.state == '入り直し').sum())} 回を数え直した。係の表と合わない: {len(bad)} {bad[:6]}")
dup = d[d.duplicated(["side", "in_utc"], keep=False)]
print(f"場面 {len(d)}(dride72 {int((d.src == 72).sum())}・dride80 {int((d.src == 80).sum())})。2 つの形で入った時刻が同じ回: {len(dup) // 2} 組(同じ回を 2 度数えている)")
def line(tt, x, col):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[col] > 0).sum(); l = (x[col] < 0).sum()
    print(f"{tt}: {n} 回 {w} 勝 {l} 敗 勝率 {w / n * 100:.0f}% {x[col].sum():+.0f} pips(1 回 {x[col].mean():+.1f})")
print("=== 同じ 152 回で並べる ===")
line("元の形 a だけ", d, "a_pips"); line("a + 入り直し(1 回ずつの合計)", d, "tot_pips")
for s in [72, 80]:
    x = d[d.src == s]; line(f" dride{s} a だけ", x, "a_pips"); line(f" dride{s} a + 入り直し", x, "tot_pips")
u = d.drop_duplicates(["side", "in_utc"]); line("重なりを 1 回にした a だけ", u, "a_pips"); line("重なりを 1 回にした a + 入り直し", u, "tot_pips")
print("=== 損切りで降ろされた回のその後 ===")
print(" ", d.state.value_counts().to_dict())
r = d[d.state == "入り直し"].copy()
line("入り直しだけ", r, "r_pips"); print("  終わり方:", r.r_reason.value_counts().to_dict(), " 休みをまたいだ:", int(r.gap.sum()))
r["mfe_R"] = r.r_mfe_pips / r.r_R_pips
ls = r[r.r_pips < 0]
print(f"  負け {len(ls)} 回:一度も 0.5 倍進まなかった {int((ls.mfe_R < .5).sum())}、0.5〜1 倍 {int(((ls.mfe_R >= .5) & (ls.mfe_R < 1)).sum())}、1 倍以上 {int((ls.mfe_R >= 1).sum())}")
print("--- 結果を開く前に絵で書いた答え(先に書いた予想)---")
for e in ["yes", "no"]: line(f" {e}", r[r.enter == e], "r_pips")
print("--- 降ろされてから戻るまでの時間 ---")
for lo, hi in [(0, 30), (30, 60), (60, 120), (120, 240), (240, 480), (480, 9999)]: line(f" {lo}〜{hi} 分", r[(r.wait_minutes >= lo) & (r.wait_minutes < hi)], "r_pips")
print("--- 入り直しの損切りの幅 ---")
for lo, hi in [(0, 15), (15, 25), (25, 40), (40, 70), (70, 999)]: line(f" {lo}〜{hi} pips", r[(r.r_R_pips >= lo) & (r.r_R_pips < hi)], "r_pips")
print("--- 入り直しの損切りが、元の損切りの何倍か ---")
r["R_ratio"] = r.r_R_pips / r.a_R_pips
for lo, hi in [(0, 1.5), (1.5, 2.5), (2.5, 5), (5, 999)]: line(f" {lo}〜{hi} 倍", r[(r.R_ratio >= lo) & (r.R_ratio < hi)], "r_pips")
print("--- 向き・半年ごと ---")
for sd in ["BUY", "SELL"]: line(f" {sd}", r[r.side == sd], "r_pips")
r["half"] = r.r_in_utc.str[:4] + np.where(r.r_in_utc.str[5:7].astype(int) <= 6, "前半", "後半")
for h, x in r.groupby("half"): line(f" {h}", x, "r_pips")
d["half"] = d.in_utc.str[:4] + np.where(d.in_utc.str[5:7].astype(int) <= 6, "前半", "後半")
print("--- 半年ごと(152 回、a だけ → a + 入り直し)---")
for h, x in d.groupby("half"): print(f" {h}: {len(x)} 回 a {x.a_pips.sum():+.0f} → {x.tot_pips.sum():+.0f} pips")
nb = d[d.state == "戻らない"]; print(f"戻らない {len(nb)} 回:a の負け {nb.a_pips.sum():+.0f} pips のまま")
d.to_csv(T + "dride82_trades.csv", index=False)
