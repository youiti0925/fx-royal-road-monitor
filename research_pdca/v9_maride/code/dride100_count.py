"""別ルート dride100 の数え(実験。売買に使わない。AI の仮の決め方。王道の検証ではない。PREREG_dride100)。
確かめる組の、見ていなかった残り 42 場面。結果を隠した絵 42 枚に先に答えを書いてから、1 回だけ数える。
形 A の入りは同じで、降り方を 3 列で並べる。入ってから 240 分。買いは Ask で入り Bid で出る。売りは Bid で入り Ask で出る。
同じ 1 分に両方届いた時は損切りを先にする。
 X0:今までどおり(損切りは動かさない。利確 2 倍)。
 X1:損切りの幅だけ有利に進んだら、次の 1 分から損切りを入った値段へ動かす。
 X2:損切りの幅だけ有利に進んだ後は、閉じた 5 分足の直近の谷(売りは山。前後 1 本より深い足。次の足が閉じてから使う)の
     1 pip 先へ損切りを動かす。有利な向きにだけ動かす。利確は 2 倍のまま。
C033 と C034 は同じ分・同じ入りなので、まとめでは C034 を除く。
負けた回は 1 回ずつ、切られるまでの分・切られる前に一番進んだ pips・切られた後に 2 倍へ届いたか、も出す(M681)。"""
import sys, csv, glob
import pandas as pd
R = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride100_blind")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m["t"] = pd.to_datetime(m["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m["t"] < "2024-02-01"].set_index("t").sort_index()
ai = {x["picture"][-8:-4]: x["enter"] for x in csv.DictReader(open(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", encoding="utf-8", newline="")) if x["count"] == "dride100_blind"}
rows = [r for r in csv.DictReader(l for l in open(R + "research_pdca/v9_maride/tables/dride100_entries.csv", encoding="utf-8") if not l.startswith("#"))]

def swings(t0, buy):
    """入った後の 5 分足だけ。返すのは (使える時刻, 谷か山の値段) の並び。
    (直し:最初に走らせた時は入る前 4 時間の谷・山も使っていて、今の値段より有利な側に損切りが置かれ、
     2 倍より大きい得が出る間違いがあった。X2 の列だけ直して数え直した。X0・X1 は変わらない。)"""
    w = m[(m.index >= t0) & (m.index < t0 + pd.Timedelta(minutes=240))]
    c = "BidLow" if buy else "AskHigh"
    b = (w[c].resample("5min").min() if buy else w[c].resample("5min").max()).dropna()
    out = []
    for i in range(1, len(b) - 1):
        if (buy and b.iloc[i] < b.iloc[i - 1] and b.iloc[i] < b.iloc[i + 1]) or ((not buy) and b.iloc[i] > b.iloc[i - 1] and b.iloc[i] > b.iloc[i + 1]):
            out.append((b.index[i + 1] + pd.Timedelta(minutes=5), float(b.iloc[i])))
    return out

def one(r, mode):
    buy = r["side"] == "買い"; e, s0, t2, rp = float(r["A_entry"]), float(r["A_stop"]), float(r["A_two_r"]), float(r["A_R_pips"])
    t0 = pd.Timestamp(r["A_entry_utc"]); w = m[(m.index >= t0) & (m.index < t0 + pd.Timedelta(minutes=240))]
    one_r = e + rp / 100 if buy else e - rp / 100
    sw = swings(t0, buy) if mode == "X2" else []
    s, moved = s0, False
    for t, x in w.iterrows():
        hi, lo = (x["BidHigh"], x["BidLow"]) if buy else (x["AskHigh"], x["AskLow"])
        if moved and mode == "X2":
            for ready, p in sw:
                if ready <= t:
                    ns = p - 0.01 if buy else p + 0.01
                    if (buy and ns > s) or ((not buy) and ns < s): s = ns
        if (lo <= s) if buy else (hi >= s):
            return ("損切り" if s == s0 else "動かした損切り", round((s - e if buy else e - s) * 100, 1), int((t - t0).total_seconds() // 60))
        if (hi >= t2) if buy else (lo <= t2):
            return ("2倍", round(2 * rp, 1), int((t - t0).total_seconds() // 60))
        if not moved and ((hi >= one_r) if buy else (lo <= one_r)):
            moved = True
            if mode == "X1": s = e
    c = w["BidClose"].iloc[-1] if buy else w["AskClose"].iloc[-1]
    return ("240分", round((c - e if buy else e - c) * 100, 1), 240)

def loss_kind(r):
    buy = r["side"] == "買い"; e, s, t2, rp = float(r["A_entry"]), float(r["A_stop"]), float(r["A_two_r"]), float(r["A_R_pips"])
    t0 = pd.Timestamp(r["A_entry_utc"]); w = m[(m.index >= t0) & (m.index < t0 + pd.Timedelta(minutes=240))]
    hs = (w["BidLow"] <= s) if buy else (w["AskHigh"] >= s); ts = hs.idxmax(); pre = w[w.index <= ts]; post = w[w.index > ts]
    fav = ((pre["BidHigh"].max() - e) if buy else (e - pre["AskLow"].min())) * 100
    later = bool(len(post) and ((post["BidHigh"].max() >= t2) if buy else (post["AskLow"].min() <= t2)))
    mins = int((ts - t0).total_seconds() // 60)
    kind = "切られた後に 2 倍の所へ届いた" if later else ("損切りの幅以上進んでから戻された" if fav >= rp else ("30 分以内にそのまま切られた" if mins <= 30 else "横ばいの後で切られた"))
    return round(fav, 1), later, kind

out = []
for r in rows:
    o = dict(name=r["name"], side=r["side"], width=r["width_pips"], A_result=r["A_result"], judge=r["A_judge"], stop_pips=r["A_R_pips"], slope_with=r["slope_with"],
             away_pips=r["away_pips"], hours_away=r["hours_away"], approach60=r["approach60"], ai=ai[r["name"]], dup="同じ入り(C033)" if r["name"] == "C034" else "")
    for k in ("X0", "X1", "X2"):
        if r.get("A_entry_utc"):
            a, p, mi = one(r, k); o[k], o[k + "_pips"], o[k + "_min"] = a, p, mi
        else: o[k], o[k + "_pips"], o[k + "_min"] = "", "", ""
    o["best_before"], o["reached_2x_later"], o["loss_kind"] = loss_kind(r) if o["X0"] == "損切り" else ("", "", "")
    out.append(o)
with open(R + "research_pdca/v9_maride/tables/dride100_results.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
for o in out: print(o["name"], o["side"], o["A_result"], o["judge"], "AI", o["ai"], "損切り幅", o["stop_pips"], "| X0", o["X0"], o["X0_pips"], o["X0_min"], "| X1", o["X1"], o["X1_pips"], "| X2", o["X2"], o["X2_pips"], "|", o["loss_kind"], o["best_before"], o["dup"])

T = [o for o in out if o["X0"] and not o["dup"]]
def summ(lab, L):
    for k in ("X0", "X1", "X2"):
        print(" ", lab, k, "回", len(L), "2倍", sum(o[k] == "2倍" for o in L), "損切り", sum(o[k] == "損切り" for o in L), "動かした損切り", sum(o[k] == "動かした損切り" for o in L),
              "240分", sum(o[k] == "240分" for o in L), "pips", round(sum(o[k + "_pips"] for o in L), 1), "1回あたり", round(sum(o[k + "_pips"] for o in L) / len(L), 1) if L else "")
ok = [o for o in T if o["judge"] == "2倍以上"]
print("== 入った全部(C034 を除く)", len(T)); summ("全部", T)
print("== 2 倍に足りる絵だけ", len(ok)); summ("足りる", ok)
print("== 見送り・目標なし", len(T) - len(ok)); summ("見送り等", [o for o in T if o["judge"] != "2倍以上"])
for lab, f in (("AI が先に「入る」", lambda o: o["ai"] == "yes"), ("AI が先に「入らない」", lambda o: o["ai"] == "no"), ("傾きが同じ向き", lambda o: o["slope_with"] == "○"), ("傾きが逆向き", lambda o: o["slope_with"] == "×")):
    print("==", lab, "(2 倍に足りる絵だけ)"); summ(lab, [o for o in ok if f(o)])
    print("==", lab, "(入った全部)"); summ(lab, [o for o in T if f(o)])
for col in ("away_pips", "hours_away", "approach60"):
    L = sorted(ok, key=lambda o: float(o[col])); h = len(L) // 2
    print("==", col, "小さい方の半分(〜", L[h - 1][col], ")"); summ("小", L[:h])
    print("==", col, "大きい方の半分(", L[h][col], "〜)"); summ("大", L[h:])
from collections import Counter
print("== 形 A(X0)の損切りの分け:", Counter(o["loss_kind"] for o in T if o["X0"] == "損切り"))
print("== 入らなかった場面:", Counter(o["A_result"] for o in out if not o["X0"]))
