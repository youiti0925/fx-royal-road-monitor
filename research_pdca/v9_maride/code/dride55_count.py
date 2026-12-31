"""別ルート dride55(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
dride53 の良い組(4 時間足の平均の傾きが 4.5 以下)57 回の「入った後」を、絵 57 枚を全部開いてから数える。後から見た分け方。
足した物:(1) 出るまでに何 pips 有利に行ったか(1 分足から私が計算)(2) 入る前の 1 分足の列(321 回)と勝ち負け。"""
import sys, csv, re, glob, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride55_look")
T = B + "research_pdca/v9_maride/tables/"; k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
a = pd.read_csv(T + "dride55_after.csv", comment="#").merge(pd.read_csv(T + "dride55_key.csv", comment="#"), on=k); assert len(a) == 57
L = {x["picture"].split("/")[-1][:-4]: re.match("【(.*?)】", x["note"]).group(1) for x in csv.DictReader(open(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv")) if x["count"] == "dride55_look"}
a["kind"] = a["name"].map(L); assert a.kind.notna().all(); a["p"] = a.real_pips
m = pd.concat(pd.read_csv(f, parse_dates=["DateTime"]) for f in sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz")))
m = m[m.DateTime < "2024-02-01"].set_index("DateTime").sort_index()
def fav(r):  # 入ってから出るまでに、入る向きへ一番行った pips(チャートの側の値段。買い=Bid、売り=Ask)
    t0 = pd.Timestamp(r.entry_utc); w = m.loc[t0 + pd.Timedelta(minutes=1): t0 + pd.Timedelta(minutes=r.minutes_to_exit)]
    if not len(w): return 0.0
    e = m.loc[:t0].iloc[-1]
    return (w.BidHigh.max() - e.BidClose) * 100 if r.side == "BUY" else (e.AskClose - w.AskLow.min()) * 100
a["fav"] = a.apply(fav, axis=1); a["fav_x"] = a.fav / a.stop_pips
def line(n, x): print(f"  {n}: {len(x)} 回 {(x.p>0).sum()} 勝 {(x.p<=0).sum()} 敗 {x.p.sum():+.0f} pips / 損切りまん中 {x.stop_pips.median():.1f} / 出るまでまん中 {x.minutes_to_exit.median():.0f} 分 / 有利に行った幅まん中 {x.fav.median():.1f}(損切り幅の {x.fav_x.median():.1f} 倍)")
line("全部", a); [line(v, x) for v, x in a.groupby("kind")]
s = a[a.reason == "stop"]; print("損切り", len(s), "回のうち")
print("  その後入った値段へ戻った:", (s.returned_to_entry_after_max == "yes").sum(), " 損切りが無ければ利確に届いた:", (s.would_reach_target_if_no_stop == "yes").sum())
for x in (1, 1.5, 2): print(f"  損切りの前に、損切り幅の {x} 倍以上 有利に行っていた: {(s.fav_x >= x).sum()} 回(その損 {s[s.fav_x >= x].p.sum():+.0f})")
print("案(後から。まだ形にしない):損切り幅の X 倍 有利に行ったら、損切りを入った値段に上げる。負けはほぼ 0 になるが、勝ちのうち一度戻ってから伸びた回は 0 で終わる(その数は 1 分足で順に追わないと出ないので、次の回で数える)")
p = pd.read_csv(T + "dride55_pre321.csv", comment="#"); assert len(p) == 321; p["w"] = p.real_pips > 0
print("入る前の 1 分足(321 回。入る足は使わない)")
def cut(col, bins):
    for lo, hi in zip(bins[:-1], bins[1:]):
        x = p[(p[col] >= lo) & (p[col] < hi)]
        if len(x): print(f"  {col} {lo}〜{hi}: {len(x)} 回 {x.w.sum()} 勝 {x.w.mean()*100:.0f}% {x.real_pips.sum():+.0f}")
cut("m5_against_bars", [0, 1, 2, 3, 99]); cut("pre15_against_pips", [-999, -3, 0, 3, 6, 999]); cut("pre_last_extreme_min", [0, 3, 6, 11, 21, 61]); cut("pre_bounce_pips", [0, 1, 2, 4, 8, 999]); cut("pre15_range_pips", [0, 4, 7, 11, 999])
