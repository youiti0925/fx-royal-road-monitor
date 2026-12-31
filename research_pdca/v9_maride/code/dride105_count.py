"""別ルート dride105 の数え(実験。売買に使わない。AI の仮の決め方。王道の検証ではない。PREREG_dride105 とその「直し 1・2」)。
15 分足の帯、2 年から同じ間隔で取った 72 場面(K001〜K072)。結果を隠した絵 72 枚に先に答えを書いてから、1 回だけ数える。
買いは Ask で入り Bid で出る。売りは Bid で入り Ask で出る。同じ 1 分に両方届いた時は損切りを先。
 形 A:損切り = 触れてからの端の 1 pip 先。利確 2 倍。入ってから 240 分。
 形 B:入る時刻と値段は A と同じ。損切り = 帯の向こうの端の 1 pip 先と A の損切りの遠い方。利確はその幅の 2 倍。入ってから 240 分。
 形 C:「抜けた」と決まった後 60 分の中で、入る向きの色の 5 分足がまた帯の近い端の外で閉じたら次の足で入る。損切り = 触れてからの端の 1 pip 先。利確 2 倍。触れてから 300 分まで。
AI の先書き(入る・入らない)は記録だけ。場面の値動きは前の回の絵に写っていたので、答え合わせには使わない(直し 1)。
負けた回は 1 回ずつ、切られる前に一番進んだ pips・切られた後に 2 倍へ届いたか、も出す(M681)。"""
import sys, csv, glob, statistics
from collections import Counter
import pandas as pd
R = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride105_blind")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m["t"] = pd.to_datetime(m["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m["t"] < "2024-02-01"].set_index("t").sort_index()
ai = {x["picture"][-8:-4]: x["enter"] for x in csv.DictReader(open(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", encoding="utf-8", newline="")) if x["count"] == "dride105_blind"}
rows = [r for r in csv.DictReader(l for l in open(R + "research_pdca/v9_maride/tables/dride105_pick72.csv", encoding="utf-8") if not l.startswith("#"))]
assert len(rows) == 72 and len(ai) == 72

def win(t0, t1): return m[(m.index >= t0) & (m.index < t1)]

def run(buy, t0, tend, e, s, t2):
    w = win(t0, tend)
    for t, x in w.iterrows():
        hi, lo = (x["BidHigh"], x["BidLow"]) if buy else (x["AskHigh"], x["AskLow"])
        if (lo <= s) if buy else (hi >= s): return ("損切り", round((s - e if buy else e - s) * 100, 1), int((t - t0).total_seconds() // 60))
        if (hi >= t2) if buy else (lo <= t2): return ("2倍", round(abs(t2 - e) * 100, 1), int((t - t0).total_seconds() // 60))
    if not len(w): return ("時間切れ", 0.0, 0)
    c = w["BidClose"].iloc[-1] if buy else w["AskClose"].iloc[-1]
    return ("時間切れ", round((c - e if buy else e - c) * 100, 1), int((w.index[-1] - t0).total_seconds() // 60))

def loss_kind(buy, t0, tend, e, s, t2, rp):
    w = win(t0, tend); hs = (w["BidLow"] <= s) if buy else (w["AskHigh"] >= s); ts = hs.idxmax(); pre = w[w.index <= ts]; post = w[w.index > ts]
    fav = ((pre["BidHigh"].max() - e) if buy else (e - pre["AskLow"].min())) * 100
    later = bool(len(post) and ((post["BidHigh"].max() >= t2) if buy else (post["AskLow"].min() <= t2)))
    mins = int((ts - t0).total_seconds() // 60)
    kind = "切られた後に 2 倍の所へ届いた" if later else ("損切りの幅以上進んでから戻された" if fav >= rp else ("30 分以内にそのまま切られた" if mins <= 30 else "横ばいの後で切られた"))
    return round(fav, 1), kind

out = []
for r in rows:
    buy = r["side"] == "買い"
    o = dict(name=r["name"], side=r["side"], touch_utc=r["touch_utc"], A_result=r["A_result"], A_judge=r["A_judge"], B_judge=r["B_judge"], C_judge=r["C_judge"], A_stop_pips=r["A_R_pips"], B_stop_pips=r["B_R_pips"], C_stop_pips=r["C_R_pips"],
             swing_with=r["swing_with"], entry_from_edge=r["entry_from_edge_pips"], width_pips=r["width_pips"], sees_prev=r["sees_prev"], ai=ai[r["name"]])
    for k in ("A", "B", "C"): o[k], o[k + "_pips"], o[k + "_min"], o[k + "_best_before"], o[k + "_loss_kind"] = "", "", "", "", ""
    for k in ("A", "B", "C"):
        tk = "A_entry_utc" if k in "AB" else "C_entry_utc"; ek = "A_entry" if k in "AB" else "C_entry"
        if not r.get(tk): continue
        t0 = pd.Timestamp(r[tk]); e = float(r[ek]); s = float(r[k + "_stop"]); t2 = float(r[k + "_two_r"])
        tend = t0 + pd.Timedelta(minutes=240) if k in "AB" else pd.Timestamp(r["touch_utc"]) + pd.Timedelta(minutes=300)
        a, p, mi = run(buy, t0, tend, e, s, t2); o[k], o[k + "_pips"], o[k + "_min"] = a, p, mi
        if a == "損切り": o[k + "_best_before"], o[k + "_loss_kind"] = loss_kind(buy, t0, tend, e, s, t2, float(r[k + "_R_pips"]))
    out.append(o)
with open(R + "research_pdca/v9_maride/tables/dride105_results.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
for o in out: print(o["name"], o["side"], o["A_result"], "AI", o["ai"], "流れ", o["swing_with"], "| A", o["A_judge"], o["A_stop_pips"], o["A"], o["A_pips"], o["A_min"], o["A_loss_kind"], o["A_best_before"], "| B", o["B_judge"], o["B_stop_pips"], o["B"], o["B_pips"], o["B_min"], o["B_loss_kind"], "| C", o["C_judge"], o["C_stop_pips"], o["C"], o["C_pips"], o["C_loss_kind"])

def summ(lab, L, ks=("A", "B")):
    for k in ks:
        L2 = [o for o in L if o[k]]
        print(" ", lab, k, "回", len(L2), "2倍", sum(o[k] == "2倍" for o in L2), "損切り", sum(o[k] == "損切り" for o in L2), "時間切れ", sum(o[k] == "時間切れ" for o in L2),
              "得", sum(o[k + "_pips"] > 0 for o in L2), "損", sum(o[k + "_pips"] <= 0 for o in L2), "pips", round(sum(o[k + "_pips"] for o in L2), 1), "1回あたり", round(sum(o[k + "_pips"] for o in L2) / len(L2), 1) if L2 else "")
T = [o for o in out if o["A"]]
print("== 入った全部", len(T)); summ("全部", T)
print("== 形 C(抜けた後の入り直し)"); summ("C", out, ("C",)); summ("C で損切り 15 以下", [o for o in out if o["C"] and float(o["C_stop_pips"]) <= 15], ("C",))
print("== A が 2 倍に足りる絵"); summ("A足りる", [o for o in T if o["A_judge"] == "2倍以上"])
print("== B が 2 倍に足りる絵"); summ("B足りる", [o for o in T if o["B_judge"] == "2倍以上"])
print("== A も B も見送りでない"); summ("見送り除く", [o for o in T if o["A_judge"] != "見送り" and o["B_judge"] != "見送り"])
for lab, f in (("流れ ○△", lambda o: o["swing_with"] != "×"), ("流れ ×", lambda o: o["swing_with"] == "×"), ("流れ ○", lambda o: o["swing_with"] == "○"),
               ("B の損切り 15 pips 以下", lambda o: float(o["B_stop_pips"]) <= 15), ("B の損切り 15 pips 超", lambda o: float(o["B_stop_pips"]) > 15),
               ("流れ ○△ で B の損切り 15 以下", lambda o: o["swing_with"] != "×" and float(o["B_stop_pips"]) <= 15),
               ("端から 5 pips 以内", lambda o: float(o["entry_from_edge"]) <= 5), ("端から 5 pips 超", lambda o: float(o["entry_from_edge"]) > 5),
               ("帯の幅 15 pips 以下", lambda o: float(o["width_pips"]) <= 15), ("帯の幅 15 pips 超", lambda o: float(o["width_pips"]) > 15),
               ("A の損切り 3 pips 未満", lambda o: float(o["A_stop_pips"]) < 3),
               ("AI が先に「入る」(記録だけ。答え合わせではない)", lambda o: o["ai"] == "yes"), ("AI が先に「入らない」(記録だけ)", lambda o: o["ai"] == "no")):
    print("==", lab); summ(lab, [o for o in T if f(o)])
print("== 損切りの幅のまん中 A", statistics.median(float(o["A_stop_pips"]) for o in T), "B", statistics.median(float(o["B_stop_pips"]) for o in T))
for k in ("A", "B", "C"): print("== 形", k, "の損切りの分け:", Counter(o[k + "_loss_kind"] for o in out if o[k] == "損切り"))
print("== 入らなかった場面:", Counter(o["A_result"] for o in out if not o["A"]))
# dride104(37 回)と合わせた形 B と形 A(同じ決まり。場面は別)
d4 = [x for x in csv.DictReader(open(R + "research_pdca/v9_maride/tables/dride104_results.csv", encoding="utf-8")) if x["A"]]
for k in ("A", "B"):
    for lab, f4, f5 in (("全部", lambda x: True, lambda o: True), ("流れ ○△", lambda x: x["swing_with"] != "×", lambda o: o["swing_with"] != "×"), ("流れ ×", lambda x: x["swing_with"] == "×", lambda o: o["swing_with"] == "×"),
                        ("B 損切り 15 以下", lambda x: float(x["B_stop_pips"]) <= 15, lambda o: float(o["B_stop_pips"]) <= 15), ("B 損切り 15 超", lambda x: float(x["B_stop_pips"]) > 15, lambda o: float(o["B_stop_pips"]) > 15)):
        v = [float(x[k + "_pips"]) for x in d4 if f4(x)] + [o[k + "_pips"] for o in T if f5(o)]
        print("== dride104 と合わせて 形", k, lab, "回", len(v), "得", sum(x > 0 for x in v), "損", sum(x <= 0 for x in v), "pips", round(sum(v), 1), "1回あたり", round(sum(v) / len(v), 1) if v else "")
