"""別ルート dride75(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
dride72/74 と同じ 77 場面。入り方だけ変える:元の入る足の後、箱へ戻る前に「抜けた 60 分足〜元の入る足」の高値(売りは安値)を
5 分足の終値で越えたら入る。損切り = 直近 6 本の 5 分足の端の 1 pip 外、利確 2 倍。
入った 47 回のうち絵を開いたのは 24 回(S01〜S24。結果を開く前に「入るか」を書いて送ってある)。数えるのはこの 24 回だけ。
入らなかった 30 回(先に箱へ戻った)は、元の入り方(dride74 の a。絵は見てある)の結果だけ並べる。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride75_blind")
T = B + "research_pdca/v9_maride/tables/"
k = pd.read_csv(T + "dride75_key.csv", comment="#"); k.columns = k.columns.str.strip()
s = pd.read_csv(T + "dride75_scenes.csv", comment="#"); r = pd.read_csv(T + "dride75_result.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride75_blind"].copy()
L["name"] = L.picture.str.extract(r"(S\d\d)\.png"); assert len(L) == 24
print("scenes 列:", list(s.columns)); print("result 列:", list(r.columns))
assert len(r) == 77
ent = r[r.state == "入った"].copy(); non = r[r.state != "入った"].copy()
d = ent.merge(k.merge(L[["name", "enter", "note"]], on="name"), on=["side", "in_utc"], how="left")
sc = [c for c in ["side", "in_utc", "line_to_entry_pips", "wait_min", "push_pips", "stop_vs_line_pips", "R_pips", "R_b_pips"] if c in s.columns]
d = d.merge(s[sc].dropna(subset=["in_utc"]), on=["side", "in_utc"], how="left")
seen = d[d.name.notna()].copy(); un = d[d.name.isna()]
print(f"77 場面:入った {len(ent)}・先に箱へ戻った {len(non)}。入った回のうち絵を見た {len(seen)} 回だけ数える(見ていない {len(un)} 回は数えない)")
def line(tt, x, c):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[c] > 0).sum(); print(f"{tt}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x[c].sum():+.0f} pips")
print("=== 絵を見た 24 回 ===")
line(" 新しい入り方 a(直近 6 本の端で損切り・2 倍)", seen, "a_pips")
line(" 新しい入り方 b(線の 1 pip 後ろで損切り・2 倍)", seen, "b_pips")
line(" 同じ 24 場面を元の入り方で(dride74 の a)", seen, "orig_a_pips")
for sd in ["BUY", "SELL"]: line(f"  {sd} a", seen[seen.side == sd], "a_pips")
print("--- 先に書いた答え ---")
for en in ["yes", "no"]:
    line(f" 入る={en} a", seen[seen.enter == en], "a_pips"); line(f" 入る={en} 元", seen[seen.enter == en], "orig_a_pips")
if "line_to_entry_pips" in seen:
    print("--- 線からの離れ ---")
    for lo, hi in [(0, 20), (20, 35), (35, 1e9)]: line(f" {lo}〜{hi} pips", seen[(seen.line_to_entry_pips >= lo) & (seen.line_to_entry_pips < hi)], "a_pips")
    print("--- 待った時間 ---")
    for lo, hi in [(0, 11), (11, 46), (46, 1e9)]: line(f" {lo}〜{hi} 分", seen[(seen.wait_min >= lo) & (seen.wait_min < hi)], "a_pips")
    print("--- 損切りの幅 ---")
    for lo, hi in [(0, 10), (10, 20), (20, 1e9)]: line(f" {lo}〜{hi} pips", seen[(seen.R_pips >= lo) & (seen.R_pips < hi)], "a_pips")
    print("--- 損切りが箱の外(+)か中(−)か ---")
    line(" 外", seen[seen.stop_vs_line_pips > 0], "a_pips"); line(" 中", seen[seen.stop_vs_line_pips <= 0], "a_pips")
print("=== 入らなかった 30 回(先に箱へ戻った)を、元の入り方で持っていたら(dride74 の a)===")
line(" 元の入り方", non, "orig_a_pips")
print("=== 入った 47 回を、元の入り方で(dride74 の a。新しい入り方の数字ではない)===")
line(" 元の入り方", ent, "orig_a_pips")
print("--- 1 回ずつ(絵を見た 24 回)---")
cols = [c for c in ["name", "side", "in_utc", "line_to_entry_pips", "wait_min", "R_pips", "stop_vs_line_pips", "a_reason", "a_pips", "a_minutes", "a_mfe_over_R", "mae_over_R", "b_reason", "b_pips", "orig_a_pips", "enter"] if c in seen]
print(seen.sort_values("in_utc")[cols].to_string(index=False))
with open(T + "dride75_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride75 の数えた 24 回の 1 回ずつ(先に書いた答えと見えた事つき)。\n")
    seen.sort_values("in_utc").to_csv(f, index=False)
