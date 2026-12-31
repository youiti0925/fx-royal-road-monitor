"""別ルート dride104 の数え(実験。売買に使わない。AI の仮の決め方。王道の検証ではない。PREREG_dride104 とその「直し」)。
15 分足の帯、48 場面(G001〜G048)。結果を隠した絵 48 枚に時刻の順に先に答えを書いてから、1 回だけ数える。
入ってから 240 分。買いは Ask で入り Bid で出る。売りは Bid で入り Ask で出る。同じ 1 分に両方届いた時は損切りを先。
 形 A:損切り = 触れてからの端の 1 pip 先。利確 2 倍。
 形 B:入る時刻と値段は A と同じ。損切り = 帯の向こうの端の 1 pip 先と A の損切りの遠い方。利確はその幅の 2 倍。
 形 R:A で切られた後、最初の入りから 240 分の中で、入る向きの色の 5 分足がまた帯の近い端の外で閉じたら、次の足で 1 回だけ入り直す。損切りは A と同じ値段。利確 2 倍。A の負けと合わせて数える。
負けた回は 1 回ずつ、切られるまでの分・切られる前に一番進んだ pips・切られた後に 2 倍へ届いたか、も出す(M681)。"""
import sys, csv, glob, statistics
from collections import Counter
import pandas as pd
R = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride104_blind")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m["t"] = pd.to_datetime(m["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m["t"] < "2024-02-01"].set_index("t").sort_index()
ai = {x["picture"][-8:-4]: x["enter"] for x in csv.DictReader(open(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", encoding="utf-8", newline="")) if x["count"] == "dride104_blind"}
rows = [r for r in csv.DictReader(l for l in open(R + "research_pdca/v9_maride/tables/dride104_entries.csv", encoding="utf-8") if not l.startswith("#"))]
assert len(rows) == 48 and len(ai) == 48
LEAK = {"G048"}  # 作りの確かめ H001 の絵に後の動きが写っていた場面(係の報告)。分けて出す

def win(t0, t1=None): return m[(m.index >= t0) & (m.index < (t1 if t1 is not None else t0 + pd.Timedelta(minutes=240)))]

def run(buy, t0, tend, e, s, t2):
    """t0 から tend まで。返す:(結果, pips, 分, 切られた時刻 or None)"""
    w = win(t0, tend)
    for t, x in w.iterrows():
        hi, lo = (x["BidHigh"], x["BidLow"]) if buy else (x["AskHigh"], x["AskLow"])
        if (lo <= s) if buy else (hi >= s): return ("損切り", round((s - e if buy else e - s) * 100, 1), int((t - t0).total_seconds() // 60), t)
        if (hi >= t2) if buy else (lo <= t2): return ("2倍", round(abs(t2 - e) * 100, 1), int((t - t0).total_seconds() // 60), None)
    if not len(w): return ("240分", 0.0, 0, None)
    c = w["BidClose"].iloc[-1] if buy else w["AskClose"].iloc[-1]
    return ("240分", round((c - e if buy else e - c) * 100, 1), int((w.index[-1] - t0).total_seconds() // 60), None)

def loss_kind(buy, t0, e, s, t2, rp):
    w = win(t0); hs = (w["BidLow"] <= s) if buy else (w["AskHigh"] >= s); ts = hs.idxmax(); pre = w[w.index <= ts]; post = w[w.index > ts]
    fav = ((pre["BidHigh"].max() - e) if buy else (e - pre["AskLow"].min())) * 100
    later = bool(len(post) and ((post["BidHigh"].max() >= t2) if buy else (post["AskLow"].min() <= t2)))
    mins = int((ts - t0).total_seconds() // 60)
    kind = "切られた後に 2 倍の所へ届いた" if later else ("損切りの幅以上進んでから戻された" if fav >= rp else ("30 分以内にそのまま切られた" if mins <= 30 else "横ばいの後で切られた"))
    return round(fav, 1), kind

def reentry(r, ts):
    """A で切られた時刻 ts の後。入り直しがあれば (結果, pips, 入り直した時刻, 幅) を返す。"""
    buy = r["side"] == "買い"; t0 = pd.Timestamp(r["A_entry_utc"]); tend = t0 + pd.Timedelta(minutes=240); s = float(r["A_stop"])
    edge = float(r["band_hi"]) if buy else float(r["band_lo"])
    w = m[(m.index > ts) & (m.index < tend)]
    if not len(w): return None
    b = w.resample("5min").agg({"BidOpen": "first", "BidClose": "last"}).dropna()
    b = b[b.index >= ts.ceil("5min")]
    for t, x in b.iterrows():
        ok = (x["BidClose"] > x["BidOpen"] and x["BidClose"] > edge) if buy else (x["BidClose"] < x["BidOpen"] and x["BidClose"] < edge)
        if not ok: continue
        n = m[(m.index >= t + pd.Timedelta(minutes=5)) & (m.index < tend)]
        if not len(n): return None
        te = n.index[0]; e = float(n["AskOpen"].iloc[0] if buy else n["BidOpen"].iloc[0])
        if (e <= s) if buy else (e >= s): continue
        rp = abs(e - s) * 100; t2 = e + 2 * rp / 100 if buy else e - 2 * rp / 100
        a, p, mi, _ = run(buy, te, tend, e, s, t2)
        return a, p, te, round(rp, 1)
    return None

out = []
for r in rows:
    o = dict(name=r["name"], side=r["side"], A_result=r["A_result"], A_judge=r["A_judge"], B_judge=r.get("B_judge", ""), A_stop_pips=r["A_R_pips"], B_stop_pips=r.get("B_R_pips", ""),
             swing_with=r["swing_with"], entry_from_edge=r["entry_from_edge_pips"], sees_prev=r["sees_prev"], leak="○" if r["name"] in LEAK else "×", ai=ai[r["name"]])
    for k in ("A", "B", "R"): o[k], o[k + "_pips"], o[k + "_min"] = "", "", ""
    o["A_best_before"], o["A_loss_kind"], o["B_best_before"], o["B_loss_kind"], o["R_note"] = "", "", "", "", ""
    if r.get("A_entry_utc"):
        buy = r["side"] == "買い"; t0 = pd.Timestamp(r["A_entry_utc"]); tend = t0 + pd.Timedelta(minutes=240); e = float(r["A_entry"])
        a, p, mi, ts = run(buy, t0, tend, e, float(r["A_stop"]), float(r["A_two_r"])); o["A"], o["A_pips"], o["A_min"] = a, p, mi
        if a == "損切り": o["A_best_before"], o["A_loss_kind"] = loss_kind(buy, t0, e, float(r["A_stop"]), float(r["A_two_r"]), float(r["A_R_pips"]))
        b, bp, bmi, _ = run(buy, t0, tend, e, float(r["B_stop"]), float(r["B_two_r"])); o["B"], o["B_pips"], o["B_min"] = b, bp, bmi
        if b == "損切り": o["B_best_before"], o["B_loss_kind"] = loss_kind(buy, t0, e, float(r["B_stop"]), float(r["B_two_r"]), float(r["B_R_pips"]))
        o["R"], o["R_pips"], o["R_min"] = a, p, mi
        if a == "損切り":
            x = reentry(r, ts)
            if x: o["R"], o["R_pips"], o["R_note"] = "損切り→入り直し " + x[0], round(p + x[1], 1), f"入り直し {x[2]} 幅 {x[3]} 結果 {x[0]} {x[1]}"
            else: o["R_note"] = "入り直しの合図なし"
    out.append(o)
with open(R + "research_pdca/v9_maride/tables/dride104_results.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
for o in out: print(o["name"], o["side"], o["A_result"], "AI", o["ai"], "写り", o["sees_prev"], "| A", o["A_judge"], o["A_stop_pips"], o["A"], o["A_pips"], o["A_min"], o["A_loss_kind"], o["A_best_before"], "| B", o["B_judge"], o["B_stop_pips"], o["B"], o["B_pips"], o["B_min"], o["B_loss_kind"], "| R", o["R"], o["R_pips"], o["R_note"])

T = [o for o in out if o["A"]]
def summ(lab, L):
    for k in ("A", "B", "R"):
        print(" ", lab, k, "回", len(L), "2倍", sum(o[k] == "2倍" for o in L), "損切り", sum(o[k] == "損切り" for o in L), "240分", sum(o[k] == "240分" for o in L), "入り直し", sum("入り直し" in o[k] for o in L),
              "得", sum(o[k + "_pips"] > 0 for o in L), "損", sum(o[k + "_pips"] <= 0 for o in L), "pips", round(sum(o[k + "_pips"] for o in L), 1), "1回あたり", round(sum(o[k + "_pips"] for o in L) / len(L), 1) if L else "")
print("== 入った全部", len(T)); summ("全部", T)
print("== A が 2 倍に足りる絵", sum(o["A_judge"] == "2倍以上" for o in T)); summ("A足りる", [o for o in T if o["A_judge"] == "2倍以上"])
print("== B が 2 倍に足りる絵", sum(o["B_judge"] == "2倍以上" for o in T)); summ("B足りる", [o for o in T if o["B_judge"] == "2倍以上"])
print("== A も B も見送りでない"); summ("見送り除く", [o for o in T if o["A_judge"] != "見送り" and o["B_judge"] != "見送り"])
for lab, f in (("AI が先に「入る」", lambda o: o["ai"] == "yes"), ("AI が先に「入らない」", lambda o: o["ai"] == "no"), ("前の場面が写っていない絵", lambda o: o["sees_prev"] == "×"), ("前の場面が写っている絵", lambda o: o["sees_prev"] == "○"),
               ("H001 に写っていた G048 を除く", lambda o: o["leak"] == "×"), ("AI「入る」で G048 を除く", lambda o: o["ai"] == "yes" and o["leak"] == "×"), ("AI「入る」で前の場面が写っていない", lambda o: o["ai"] == "yes" and o["sees_prev"] == "×"),
               ("A の損切り 3 pips 未満", lambda o: float(o["A_stop_pips"]) < 3), ("B の損切り 15 pips 以下", lambda o: float(o["B_stop_pips"]) <= 15), ("B の損切り 15 pips 超", lambda o: float(o["B_stop_pips"]) > 15),
               ("端から 5 pips 以内", lambda o: float(o["entry_from_edge"]) <= 5), ("端から 5 pips 超", lambda o: float(o["entry_from_edge"]) > 5), ("流れ ×", lambda o: o["swing_with"] == "×"), ("流れ ○△", lambda o: o["swing_with"] != "×")):
    print("==", lab, "(入った全部)"); summ(lab, [o for o in T if f(o)])
print("== 損切りの幅のまん中 A", statistics.median(float(o["A_stop_pips"]) for o in T), "B", statistics.median(float(o["B_stop_pips"]) for o in T))
print("== 形 A の損切りの分け:", Counter(o["A_loss_kind"] for o in T if o["A"] == "損切り"))
print("== 形 B の損切りの分け:", Counter(o["B_loss_kind"] for o in T if o["B"] == "損切り"))
print("== 入らなかった場面:", Counter(o["A_result"] for o in out if not o["A"]))
