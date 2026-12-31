"""別ルート dride87(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
前の回で分かった事(dride85・dride86):p5・p10 の数字は見た 152 場面の絵から決めた。見ていない場面は長い箱では 2 つしか無く、確かめられなかった。
今回それを直すために変える所:箱を短く(60 分足 2 本・3 本)して、見ていない場面を 50 個作った。数字(損切り・利確 2 倍・p5・p10・40 pips の見送り)は dride85 のまま。
似ている回:dride85(同じ形、長い箱、見た 152 場面)。違い:箱が短い・場面は全部まだ見ていなかった物。
絵 78 枚(a 50・入り直し 28)を、結果を開く前に AI 本人が全部見て「入る・入らない」を先に書いた(LOOKED_ALT.csv の dride87_blind、コミット d26cf0d が先)。
絵の欠け:a の絵 21 枚は、前の番号の場面が入った後の 60 分足が見えていた。B002 と R014 は次の絵と同じ回に開いたので後の動きが先に見えていた。別に分けて出す。"""
import sys, glob, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride87_blind")
T = B + "research_pdca/v9_maride/tables/"
A = pd.read_csv(T + "dride87_a.csv", comment="#"); sc = pd.read_csv(T + "dride87_scenes.csv", comment="#")
rs = pd.read_csv(T + "dride87_result.csv", comment="#"); key = pd.read_csv(T + "dride87_key.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride87_blind"].copy()
L["no"] = L.picture.str.extract(r"([BR]\d\d\d)\.png"); key = key.merge(L[["no", "enter", "note"]], on="no", how="left")
assert key.enter.notna().all() and len(key) == 78 and len(L) == 78
FLAW = {"B%03d" % i for i in [3, 7, 8, 14, 15, 17, 21, 22, 24, 28, 29, 33, 34, 37, 38, 39, 40, 42, 44, 45, 49]}; SLIP = {"B002", "R014"}
fs = sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))
m = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True); m["DateTime"] = pd.to_datetime(m["DateTime"]); m = m[m.DateTime < "2024-02-01"].sort_values("DateTime").reset_index(drop=True)
t = m.DateTime.values
def sim(side, t_in, px, stop, t2):
    i0 = np.searchsorted(t, np.datetime64(pd.Timestamp(t_in))); end = np.datetime64(pd.Timestamp(t_in) + pd.Timedelta(days=10))
    hi = m.BidHigh.values if side == "BUY" else m.AskHigh.values; lo = m.BidLow.values if side == "BUY" else m.AskLow.values
    cl = m.BidClose.values if side == "BUY" else m.AskClose.values; sg = 1 if side == "BUY" else -1; mfe = 0.0
    for i in range(i0, len(t)):
        if t[i] >= end: return "time", round(sg * (cl[i - 1] - px) * 100, 1), mfe
        if (lo[i] <= stop) if sg == 1 else (hi[i] >= stop): return "stop", round(sg * (stop - px) * 100, 1), mfe
        if (hi[i] >= t2) if sg == 1 else (lo[i] <= t2): return "target", round(sg * (t2 - px) * 100, 1), mfe
        mfe = max(mfe, sg * ((hi[i] if sg == 1 else lo[i]) - px) * 100)
    return "data_end", round(sg * (cl[-1] - px) * 100, 1), mfe
def line(tt, x, col="my_pips"):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[col] > 0).sum(); l = (x[col] < 0).sum()
    print(f"{tt}: {n} 回 {w} 勝 {l} 敗 勝率 {w / n * 100:.0f}% {x[col].sum():+.0f} pips(1 回 {x[col].mean():+.1f})")
def cat(x):
    ls = x[x.my_pips < 0]; r_ = ls.my_mfe / ls.R
    print(f"    負け {len(ls)} 回:0.5 倍も進まなかった {int((r_ < .5).sum())}、0.5〜1 倍 {int(((r_ >= .5) & (r_ < 1)).sum())}、1 倍以上進んで戻された {int((r_ >= 1).sum())}")
# ---- a(最初の入り)----
a = A.merge(key[key.form == "a"][["no", "name", "enter", "note"]], on="name", how="left"); assert a.no.notna().all() and len(a) == 50
my = [sim(x.side, x.in_utc, x.in_price, x.stop, x.t2) for x in a.itertuples()]
a["my_reason"] = [r for r, _, _ in my]; a["my_pips"] = [p for _, p, _ in my]; a["my_mfe"] = [round(f, 1) for _, _, f in my]; a["R"] = a.R_pips
ra = rs[rs.form == "a"]; chk = a[a.state == "置ける"].merge(ra, on="name", how="left")
bad = chk[(chk.my_reason != chk.r_reason) | ((chk.my_pips - chk.r_pips).abs() > 0.25)]
print(f"a:絵 50 枚(置ける {int((a.state == '置ける').sum())}・見送り {int((a.state != '置ける').sum())})。自分の別の計算と係の表が合わない: {len(bad)} / {len(chk)}  係の表に無い: {int(chk.r_pips.isna().sum())}")
if len(bad): print(bad[["name", "r_reason", "r_pips", "my_reason", "my_pips"]].to_string())
P = a[a.state == "置ける"].copy()
print("=== a(短い箱。見ていなかった場面)===")
line(" a 全部(置ける回)", P); print("    終わり方:", P.my_reason.value_counts().to_dict(), " 損切り幅のまん中", round(P.R.median(), 1), "最大", round(P.R.max(), 1)); cat(P)
for en in ["yes", "no"]: line(f"  絵で {en}", P[P.enter == en])
ok = P[~P.no.isin(FLAW | SLIP)]
for en in ["yes", "no"]: line(f"  絵で {en}(後の動きが見えていた 22 枚を除く)", ok[ok.enter == en])
for sd in ["BUY", "SELL"]: line(f"  {sd}", P[P.side == sd])
for lo, hi in [(0, 10), (10, 20), (20, 30), (30, 40), (40, 999)]: line(f"  幅 {lo}〜{hi}", P[(P.R >= lo) & (P.R < hi)])
for b, x in P.groupby("box"): line(f"  箱 {b} 本", x)
P = P.assign(half=P.in_utc.str[:4] + np.where(P.in_utc.str[5:7].astype(int) <= 6, "前半", "後半"))
for h, x in P.groupby("half"): line(f"  {h}", x)
line(" 見送りの a(もし入っていたら。記録だけ)", a[a.state != "置ける"])
# ---- 入り直し ----
s = sc[sc.state.isin(["入り直し", "見送り40"])].merge(key[key.form != "a"], on=["name", "k", "form", "state"], how="left")
print(f"入り直し:表の行 {len(s)}、絵の番号が付いた行 {int(s.no.notna().sum())}")
rows = []
for _, x in s.iterrows():
    for f in (["p5", "p10"] if x.form == "both" else [x.form]):
        y = x.to_dict(); y["f"] = f; y["stop"] = x["stop_" + f]; y["R"] = x["R_" + f]; y["t2"] = x["t2_" + f]; rows.append(y)
e = pd.DataFrame(rows).merge(rs[rs.form != "a"].rename(columns={"form": "f"})[["f", "name", "k", "r_reason", "r_pips"]], on=["f", "name", "k"], how="left")
m5 = m.set_index("DateTime").resample("5min").agg({"BidLow": "min", "AskHigh": "max", "BidClose": "last", "AskClose": "last"}).dropna()
my = []; bad = []; bs = 0
for _, x in e.iterrows():
    rr, pp, mf = sim(x.side, x.r_in_utc, x.r_in_price, x.stop, x.t2); my.append((rr, pp, round(mf, 1)))
    if x.state == "入り直し" and (rr != x.r_reason or abs(pp - x.r_pips) > 0.25): bad.append((x["name"], x.k, x.f, x.r_reason, x.r_pips, rr, pp))
    w = m5.loc[:pd.Timestamp(x.r_in_utc) - pd.Timedelta(minutes=5)].iloc[-12:]
    ext = w.BidLow.min() if x.side == "BUY" else w.AskHigh.max(); sp = w.AskClose.iloc[-1] - w.BidClose.iloc[-1]; bf = 0.05 if x.f == "p5" else 0.10
    mine = ext - sp - bf if x.side == "BUY" else ext + sp + bf
    if abs(mine - x.stop) > 0.0031 or abs(abs(x.t2 - x.r_in_price) - 2 * abs(x.r_in_price - x.stop)) > 0.0021: bs += 1
e["my_reason"] = [r for r, _, _ in my]; e["my_pips"] = [p for _, p, _ in my]; e["my_mfe"] = [f for _, _, f in my]
E = e[e.state == "入り直し"].copy(); S = e[e.state == "見送り40"].copy()
print(f"自分の別の計算で入り直し {len(E)} 行を数え直した。係の表と合わない: {len(bad)} {bad[:6]}  結果が空: {int(E.r_pips.isna().sum())}")
print(f"損切り(5 分足 12 本の端 ± 開き ± 5/10 pips)と利確(2 倍)を自分で作り直した。違う: {bs} / {len(e)}")
print("=== 入り直しだけ ===")
for f in ["p5", "p10"]:
    x = E[E.f == f]; line(f" {f} 全部", x); print("    終わり方:", x.my_reason.value_counts().to_dict(), " 損切り幅のまん中", round(x.R.median(), 1), "最大", round(x.R.max(), 1)); cat(x)
    for k in [1, 2, 3]: line(f"    {k} 回目", x[x.k == k])
    for en in ["yes", "no"]: line(f"    絵で {en}", x[x.enter == en])
    line(f"    絵で no(R014 を除く)", x[(x.enter == "no") & ~x.no.isin(SLIP)])
for f in ["p5", "p10"]: line(f" 見送った行 {f}(もし入っていたら。記録だけ)", S[S.f == f])
# ---- 1 場面ずつの合計 ----
d = P[["name", "side", "in_utc", "my_pips", "enter", "no"]].rename(columns={"my_pips": "a_pips"})
for f in ["p5", "p10"]: d = d.merge(E[E.f == f].groupby("name").my_pips.sum().rename(f + "_re"), on="name", how="left")
for f in ["p5", "p10"]: d[f + "_pips"] = d.a_pips + d[f + "_re"].fillna(0)
print(f"=== 同じ {len(d)} 場面で並べる(短い箱。見ていなかった場面)===")
print(f" a だけ: {d.a_pips.sum():+.0f} pips / a + p5: {d.p5_pips.sum():+.0f} pips / a + p10: {d.p10_pips.sum():+.0f} pips")
print(" 比べる元(dride85、長い箱、見た 152 場面):a +914 → p5 +1,753 → p10 +2,079 pips")
d["half"] = d.in_utc.str[:4] + np.where(d.in_utc.str[5:7].astype(int) <= 6, "前半", "後半")
for h, x in d.groupby("half"): print(f"  {h}: {len(x)} 場面 a {x.a_pips.sum():+.0f} → p5 {x.p5_pips.sum():+.0f} → p10 {x.p10_pips.sum():+.0f} pips")
print("=== 絵で「入る」と先に書いた回だけ(a と入り直し、1 回ずつの足し算)===")
for f in ["p5", "p10"]:
    ya = P[P.enter == "yes"].my_pips.sum(); yr = E[(E.f == f) & (E.enter == "yes")].my_pips.sum()
    print(f" {f}: a の入る {int((P.enter == 'yes').sum())} 回 {ya:+.0f} + 入り直しの入る {int(((E.f == f) & (E.enter == 'yes')).sum())} 回 {yr:+.0f} = {ya + yr:+.0f} pips")
a.to_csv(T + "dride87_trades_a.csv", index=False); e.to_csv(T + "dride87_trades_re.csv", index=False)
