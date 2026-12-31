"""別ルート dride97 の答え合わせ(実験。売買に使わない。AI の仮の決め方)。
結果を隠した絵 24 枚に AI が先に書いた答え(LOOKED_ALT.csv の dride97_blind)と、入った後 240 分の値動きを突き合わせる。
買いは Ask で入り Bid で出る。売りは Bid で入り Ask で出る。同じ 1 分に両方届いた時は損切りを先にする。"""
import sys, csv, gzip, glob
import pandas as pd
R = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride97_blind")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m["t"] = pd.to_datetime(m["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m["t"] < "2024-02-01"].set_index("t").sort_index()
ans = {r["picture"].split("/")[-1][:4]: r["enter"] for r in csv.DictReader(open(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", encoding="utf-8")) if r["count"] == "dride97_blind"}
rows = [r for r in csv.DictReader(l for l in open(R + "research_pdca/v9_maride/tables/dride97_entries.csv", encoding="utf-8") if not l.startswith("#"))]
out = []
for r in rows:
    o = dict(name=r["name"], side=r["side"], ai=ans[r["name"]], result=r["result"], judge=r["judge"], slope_with=r["slope_with"], R_pips=r["R_pips"], minutes=r["minutes"], depth=r["depth_pips"], outcome="入っていない", pips="", min_to_end="", mfe="", mae="", after_stop_2r="")
    if r["result"] == "入る":
        buy = r["side"] == "買い"; e, s, t2 = float(r["entry"]), float(r["stop"]), float(r["two_r"]); t0 = pd.Timestamp(r["entry_utc"])
        w = m[(m.index >= t0) & (m.index < t0 + pd.Timedelta(minutes=240))]
        hi, lo = (w["BidHigh"], w["BidLow"]) if buy else (w["AskHigh"], w["AskLow"])
        hs = (lo <= s) if buy else (hi >= s); ht = (hi >= t2) if buy else (lo <= t2)
        ts = hs.idxmax() if hs.any() else None; tt = ht.idxmax() if ht.any() else None
        if ts is not None and (tt is None or ts <= tt): o["outcome"], end, o["pips"] = "損切り", ts, -float(r["R_pips"])
        elif tt is not None: o["outcome"], end, o["pips"] = "2倍", tt, 2 * float(r["R_pips"])
        else:
            end = w.index[-1]; c = w["BidClose"].iloc[-1] if buy else w["AskClose"].iloc[-1]
            o["outcome"], o["pips"] = "240分で降りる", round((c - e if buy else e - c) * 100, 1)
        u = w[w.index <= end]; uh, ul = (u["BidHigh"], u["BidLow"]) if buy else (u["AskHigh"], u["AskLow"])
        o["mfe"] = round(((uh.max() - e) if buy else (e - ul.min())) * 100, 1); o["mae"] = round(((e - ul.min()) if buy else (uh.max() - e)) * 100, 1)
        o["min_to_end"] = int((end - t0).total_seconds() // 60)
        if o["outcome"] == "損切り": o["after_stop_2r"] = "○" if (tt is not None) else "×"
        o["pips"] = round(o["pips"], 1)
    out.append(o)
with open(R + "research_pdca/v9_maride/tables/dride97_results.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
for o in out: print(o["name"], o["side"], "AI:" + o["ai"], o["judge"], "流れ" + o["slope_with"], "R", o["R_pips"], o["outcome"], o["pips"], "分", o["min_to_end"], "伸び", o["mfe"], "逆", o["mae"], "切られた後2倍", o["after_stop_2r"])
def summ(lab, L):
    L = [o for o in L if o["result"] == "入る"]; wn = sum(o["outcome"] == "2倍" for o in L); ls = sum(o["outcome"] == "損切り" for o in L)
    print(lab, "入った", len(L), "2倍", wn, "損切り", ls, "240分", len(L) - wn - ls, "pips", round(sum(o["pips"] for o in L), 1))
summ("全部", out); summ("AI 入る", [o for o in out if o["ai"] == "yes"]); summ("AI 入らない", [o for o in out if o["ai"] == "no"])
summ("2倍以上の絵だけ", [o for o in out if o["judge"] == "2倍以上"]); summ("流れに合う", [o for o in out if o["slope_with"] == "○"]); summ("流れに合わない", [o for o in out if o["slope_with"] == "×"])
