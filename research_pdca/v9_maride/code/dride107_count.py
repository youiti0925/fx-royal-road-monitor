"""別ルート dride107 の数え(実験。売買に使わない。AI の仮の決め方。王道の検証ではない。PREREG_dride107)。
15 分足の帯、K・L の場面から 24 時間より離れた 144 場面(M001〜M144)。入る所までの絵 144 枚に先に答えを書き、結果つきの絵 144 枚を全部開いてから、1 回だけ数える。
形 A・B・C は dride106_count.py と同じ計算(買いは Ask で入り Bid で出る。売りは逆。同じ 1 分に両方届いたら損切りを先)。形 T30 は形 A で 30 本目の終値が入った値段より良くなければそこで降りる。
係の表(dride107_result.csv)は使わず 1 分足から計算し直し、係の pips と比べる(M615)。pips は Ask/Bid の差だけ引いた値。往復 0.5 pips を引いた合計も横に出す。"""
import sys, csv, glob
from collections import Counter
import pandas as pd
R = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride107_blind"); pic_first.require("dride107_reveal")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m["t"] = pd.to_datetime(m["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m["t"] < "2024-02-01"].set_index("t").sort_index()
LK = list(csv.DictReader(open(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", encoding="utf-8", newline="")))
ai = {x["picture"][-8:-4]: x["enter"] for x in LK if x["count"] == "dride107_blind"}
assert len([x for x in LK if x["count"] == "dride107_reveal"]) == 144
rows = [r for r in csv.DictReader(l for l in open(R + "research_pdca/v9_maride/tables/dride107_pick.csv", encoding="utf-8") if not l.startswith("#"))]
wk = {(r["name"], r["form"]): r for r in csv.DictReader(open(R + "research_pdca/v9_maride/tables/dride107_result.csv", encoding="utf-8"))}
assert len(rows) == 144 and len(ai) == 144 and len(wk) == 576
M1 = pd.Timedelta(minutes=1)
def win(t0, t1): return m[(m.index >= t0) & (m.index < t1)]
def run(buy, t0, tend, e, s, t2):
    w = win(t0, tend)
    for t, x in w.iterrows():
        hi, lo = (x["BidHigh"], x["BidLow"]) if buy else (x["AskHigh"], x["AskLow"])
        if (lo <= s) if buy else (hi >= s): return ("損切り", round((s - e if buy else e - s) * 100, 1), int((t - t0).total_seconds() // 60))
        if (hi >= t2) if buy else (lo <= t2): return ("利確", round(abs(t2 - e) * 100, 1), int((t - t0).total_seconds() // 60))
    c = w["BidClose"].iloc[-1] if buy else w["AskClose"].iloc[-1]
    return ("時間切れ", round((c - e if buy else e - c) * 100, 1), int((w.index[-1] - t0).total_seconds() // 60))
def t30(buy, t0, e, resA):
    res, p, mi = resA; w = win(t0, t0 + 30 * M1)
    if mi < 30 and not (res == "時間切れ" and mi >= int((w.index[-1] - t0).total_seconds() // 60) + 1): return resA
    c = float(w["BidClose"].iloc[-1] if buy else w["AskClose"].iloc[-1])
    if (c > e + 1e-9) if buy else (c < e - 1e-9): return resA
    return ("T30", round((c - e if buy else e - c) * 100, 1), int((w.index[-1] - t0).total_seconds() // 60))
def loss_kind(buy, t0, tend, e, s, t2, rp):
    w = win(t0, tend); hs = (w["BidLow"] <= s) if buy else (w["AskHigh"] >= s); ts = hs.idxmax(); pre = w[w.index <= ts]; post = w[w.index > ts]
    fav = ((pre["BidHigh"].max() - e) if buy else (e - pre["AskLow"].min())) * 100
    later = bool(len(post) and ((post["BidHigh"].max() >= t2) if buy else (post["AskLow"].min() <= t2)))
    mins = int((ts - t0).total_seconds() // 60)
    return "切られた後に 2 倍の所へ届いた" if later else ("損切りの幅以上進んでから戻された" if fav >= rp else ("30 分以内にそのまま切られた" if mins <= 30 else "横ばいの後で切られた"))
out = []; dif = 0
for r in rows:
    buy = r["side"] == "買い"; tt = pd.Timestamp(r["touch_utc"])
    o = dict(name=r["name"], side=r["side"], touch_utc=r["touch_utc"], A_result=r["A_result"], A_judge=r["A_judge"], B_judge=r["B_judge"], C_judge=r["C_judge"], A_stop_pips=r["A_R_pips"], B_stop_pips=r["B_R_pips"], C_stop_pips=r["C_R_pips"],
             swing_with=r["swing_with"], entry_from_edge=r["entry_from_edge_pips"], approach30=r["approach30"], range24=r["range24"], trend72=r["trend72"], event_min=r["event_min"], ai=ai[r["name"]])
    for k in ("A", "B", "C", "T30"): o[k], o[k + "_pips"], o[k + "_min"], o[k + "_loss_kind"] = "", "", "", ""
    for k in ("A", "B", "C"):
        tk = "A_entry_utc" if k in "AB" else "C_entry_utc"; ek = "A_entry" if k in "AB" else "C_entry"
        if not r.get(tk): continue
        t0 = pd.Timestamp(r[tk]); e = float(r[ek]); s = float(r[k + "_stop"]); t2 = float(r[k + "_two_r"])
        tend = t0 + pd.Timedelta(minutes=240) if k in "AB" else tt + pd.Timedelta(minutes=300)
        rs = run(buy, t0, tend, e, s, t2); o[k], o[k + "_pips"], o[k + "_min"] = rs
        if rs[0] == "損切り": o[k + "_loss_kind"] = loss_kind(buy, t0, tend, e, s, t2, float(r[k + "_R_pips"]))
        if k == "A": o["T30"], o["T30_pips"], o["T30_min"] = t30(buy, t0, e, rs)
    for k in ("A", "B", "C", "T30"):
        w = wk[(r["name"], k)]
        if (w["reason"] == "入らない") != (o[k] == "") or (o[k] and (w["reason"] != o[k] or abs(float(w["pips"]) - o[k + "_pips"]) > 0.11)):
            dif += 1; print("  係との差", r["name"], k, o[k], o[k + "_pips"], "係", w["reason"], w["pips"])
    out.append(o)
print("== 係の表との差(形 A B C T30 の結果と pips):", dif, "件")
with open(R + "research_pdca/v9_maride/tables/dride107_results.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
def summ(lab, L, ks=("A", "B", "T30")):
    for k in ks:
        L2 = [o for o in L if o[k]]; tot = round(sum(o[k + "_pips"] for o in L2), 1)
        print(" ", lab, k, "回", len(L2), "利確", sum(o[k] == "利確" for o in L2), "損切り", sum(o[k] == "損切り" for o in L2), "時間切れ", sum(o[k] == "時間切れ" for o in L2), "T30", sum(o[k] == "T30" for o in L2),
              "得", sum(o[k + "_pips"] > 0 for o in L2), "損", sum(o[k + "_pips"] <= 0 for o in L2), "勝率%", round(100 * sum(o[k + "_pips"] > 0 for o in L2) / len(L2)) if L2 else "", "pips", tot, "1回あたり", round(tot / len(L2), 1) if L2 else "", "| コスト 0.5 を引くと", round(tot - 0.5 * len(L2), 1))
T = [o for o in out if o["A"]]; N = [o for o in T if float(o["entry_from_edge"]) <= 15]
fe = lambda o: float(o["entry_from_edge"]); ap = lambda o: float(o["approach30"])
G = (("全部", lambda o: True), ("A が 2 倍に足りる", lambda o: o["A_judge"] == "2倍以上"), ("A も B も見送りでない", lambda o: o["A_judge"] != "見送り" and o["B_judge"] != "見送り"),
     ("予想1 流れ ○△", lambda o: o["swing_with"] != "×"), ("予想1 流れ ×", lambda o: o["swing_with"] == "×"),
     ("予想2 端から 5 超", lambda o: fe(o) > 5), ("予想2 端から 5 以内", lambda o: fe(o) <= 5),
     ("予想3 ゆっくり(approach30 < 10.15)", lambda o: ap(o) < 10.15), ("予想3 速い(10.15 以上)", lambda o: ap(o) >= 10.15),
     ("予想4 端 5 以内 かつ 速い", lambda o: fe(o) <= 5 and ap(o) >= 10.15), ("予想4 端 5 以内 かつ ゆっくり", lambda o: fe(o) <= 5 and ap(o) < 10.15),
     ("予想4 端 5 超 かつ 速い", lambda o: fe(o) > 5 and ap(o) >= 10.15), ("予想4 端 5 超 かつ ゆっくり", lambda o: fe(o) > 5 and ap(o) < 10.15),
     ("予想5 trend72 プラス", lambda o: o["trend72"] != "" and float(o["trend72"]) > 0), ("予想5 trend72 マイナス", lambda o: o["trend72"] != "" and float(o["trend72"]) <= 0),
     ("予想6 発表の直前(60 分以内)", lambda o: o["event_min"] != "" and float(o["event_min"]) <= 60), ("予想6 ほか", lambda o: not (o["event_min"] != "" and float(o["event_min"]) <= 60)),
     ("AI が先に「入る」(記録だけ)", lambda o: o["ai"] == "yes"), ("AI が先に「入らない」(記録だけ)", lambda o: o["ai"] == "no"), ("2022 年", lambda o: o["touch_utc"] < "2023"), ("2023 年〜", lambda o: o["touch_utc"] >= "2023"))
for tag, base in (("入った全部", T), ("帯の端から 15 pips 超を除く(後から決めた分け)", N)):
    print("#####", tag, len(base))
    for lab, f in G: print("==", lab); summ(lab, [o for o in base if f(o)])
print("== 形 C(全部)"); summ("C", out, ("C",)); print("== 形 C(見送りでない)"); summ("C", [o for o in out if o["C_judge"] != "見送り"], ("C",))
big = sorted(T, key=lambda o: -abs(o["A_pips"]))[:6]; print("== 形 A の大きい 6 回:", [(o["name"], o["A"], o["A_pips"], o["entry_from_edge"]) for o in big])
for k in ("A", "B", "C"): print("== 形", k, "の損切りの分け:", Counter(o[k + "_loss_kind"] for o in out if o[k] == "損切り"))
print("== 入らなかった場面:", Counter(o["A_result"] for o in out if not o["A"]), "| AI の先書き 入る", sum(o["ai"] == "yes" for o in out), "入らない", sum(o["ai"] == "no" for o in out))
