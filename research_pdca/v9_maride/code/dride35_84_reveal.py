"""別ルート dride35 のうち、絵がある 84 回だけを数える(実験。絵を全部開いて LOOKED_ALT.csv に書いた後。所有者 M676)。
絵が無い回は数えない。メモは結果が見える絵で書いた「後から見た感想」。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first; pic_first.require("dride35_84")
k = pd.read_csv(B + "research_pdca/v9_maride/tables/dride35_key.csv")
e = pd.read_csv(B + "research_pdca/v9_maride/tables/dride35_entries.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride35_84"]
L["name"] = L.picture.str.extract(r"(M\d+)\.png")
m = k.merge(e, on=["row", "N", "attempt", "side", "entry_utc"], how="left", suffixes=("", "_e")).merge(L[["name", "note"]], on="name")
assert len(m) == 84, len(m)
m["pips"] = (m.out_price - m.entry_price) * m.side.map({"BUY": 1, "SELL": -1}) * 100; pc, sc = "pips", "stop_pips"
m = m[m.rr >= 2] if "rr" in m else m
def line(t, d):
    w = (d[pc] > 0).sum(); print(f"{t}: {len(d)} 回 {w} 勝 {len(d)-w} 敗 勝率 {100*w/max(len(d),1):.0f}% {d[pc].sum():+.0f} pips({(d[pc]/d[sc]).sum():+.1f} 倍)")
line("絵がある回(見送りを除く)", m)
line("  うち「降りていれば勝ち」と書いた回", m[m.note.str.contains("降りていれば")])
line("  うち 細い横ばい・動かない横ばい から始まった回", m[m.note.str.contains("細い横ばい|動かない")])
line("  うち 抜けた足が山・谷 と書いた回", m[m.note.str.contains("足が山|足が谷|所が谷|所が山|山で入った|底で売った")])
lo = m[m.pips <= 0]
print("負けた回が、切られる前に一番進んだ幅(pips):", "まん中 %.1f" % lo.mfe_pips.median(), "/ 20 以上", (lo.mfe_pips >= 20).sum(), "回 / 30 以上", (lo.mfe_pips >= 30).sum(), "回 / 5 未満", (lo.mfe_pips < 5).sum(), "回(負け", len(lo), "回のうち)")
