"""別ルート dride61(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
dride60 と同じ場面・同じ入り方。2 倍以上の 91 回のうち、先に見た 24 枚(B)の残り 67 枚(C)も、
入る前までの絵に先に答えてから結果を開く。新しい形ではなく、「絵で選べるか」の答え合わせ。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride61_blind")
T = B + "research_pdca/v9_maride/tables/"
s = pd.read_csv(T + "dride60_scenes.csv", comment="#"); r = pd.read_csv(T + "dride60_result.csv", comment="#")
a = s.merge(r, on=["side", "in_utc"]); assert len(a) == 98
k = pd.concat([pd.read_csv(T + "dride60_key.csv", comment="#"), pd.read_csv(T + "dride61_key.csv", comment="#")])
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"].isin(["dride60_blind", "dride61_blind"])].copy()
L["name"] = L.picture.str[-7:-4]; k = k.merge(L[["name", "enter", "note"]], on="name"); assert len(k) == 91
b = k.merge(a, on=["side", "in_utc"]); assert len(b) == 91 and (b.rr >= 2).all()
def line(t, d):
    d = d[d.pips.notna()]; n = len(d)
    if n == 0: print(t, "0 回"); return
    w = (d.pips > 0).sum(); ls = d[d.pips <= 0]
    print(f"{t}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {d.pips.sum():+.0f} pips(倍で {(d.pips/d.R_pips).sum():+.1f}、大きい 3 回を抜くと {d.pips.sum()-d.pips.nlargest(3).sum():+.0f})"
          f" 1 倍以上進んだ {(d.mfe_over_R>=1).sum()}・2 倍以上 {(d.mfe_over_R>=2).sum()}/負けのうち 1 倍以上行って戻された {(ls.mfe_over_R>=1).sum()}")
c = b[b.name.str[0] == "C"]; assert len(c) == 67
print("--- 今回の 67 枚(C)---"); line("全部", c); line("入ると答えた", c[c.enter == "yes"]); line("入らないと答えた", c[c.enter == "no"])
print("--- 91 枚(B 24 + C 67)---"); line("全部", b); line("入ると答えた", b[b.enter == "yes"]); line("入らないと答えた", b[b.enter == "no"])
for sd in ["BUY", "SELL"]: line(" 入る・" + sd, b[(b.enter == "yes") & (b.side == sd)])
def kind(x):
    if pd.isna(x.pips): return "なし"
    if x.pips > 0: return "勝ち"
    if x.mfe_over_R >= 2: return "負け:2 倍以上行って戻された"
    if x.mfe_over_R >= 1: return "負け:1 倍以上行って戻された"
    if x.minutes <= 60: return "負け:1 時間以内にそのまま切られた"
    return "負け:進まずに切られた"
b["kind"] = b.apply(kind, axis=1)
print(b.groupby(["enter", "kind"]).size().to_string())
o = b[["name", "side", "in_utc", "enter", "note", "R_pips", "rr", "reason", "pips", "minutes", "mfe_over_R", "kind"]]
with open(T + "dride61_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride60 の 2 倍以上 91 回。enter・note は結果を見る前の答え(LOOKED_ALT.csv)。kind = 勝ち負けの分け方。\n"); o.to_csv(f, index=False)
for _, x in c.iterrows(): print(x["name"], x.side, x.enter, x.reason, f"{x.pips:+.1f}", f"R{x.R_pips:.0f}", f"mfe{x.mfe_over_R:.1f}", int(x.minutes))
