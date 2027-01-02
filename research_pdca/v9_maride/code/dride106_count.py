"""別ルート dride106 の数え(実験。売買に使わない。AI の仮の決め方。王道の検証ではない。PREREG_dride106 とその直し)。
15 分足の帯、K の場面から 24 時間より離れた 72 場面(L001〜L072)。入る所までの絵 72 枚に先に答えを書き、結果つきの絵 72 枚を全部開いてから、1 回だけ数える。
形 A・B・C の決まりと計算は dride105_count.py と同じ(買いは Ask で入り Bid で出る。売りは逆。同じ 1 分に両方届いたら損切りを先)。
pips はコストを引く前の値(dride105 と同じ土台で並べるため)。往復 0.5 pips を引いた合計も横に出す。
係の表(dride106_cols_after.csv)は使わず 1 分足から計算し直し、係の pips_raw と比べる(M615)。approach30・range24 も計算し直して比べる。
run_after は係の値。別の作り方(触れた後、5 分足の終値が帯の向こうの端を越えた足を「抜けた」とする)で計算した値と並べる。"""
import sys, csv, glob, statistics
from collections import Counter
import pandas as pd
R = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride106_blind"); pic_first.require("dride106_reveal")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m["t"] = pd.to_datetime(m["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m["t"] < "2024-02-01"].set_index("t").sort_index()
LK = list(csv.DictReader(open(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", encoding="utf-8", newline="")))
ai = {x["picture"][-8:-4]: x["enter"] for x in LK if x["count"] == "dride106_blind"}
assert len([x for x in LK if x["count"] == "dride106_reveal"]) == 72
rows = [r for r in csv.DictReader(l for l in open(R + "research_pdca/v9_maride/tables/dride106_pick72.csv", encoding="utf-8") if not l.startswith("#"))]
wk = {r["name"]: r for r in csv.DictReader(open(R + "research_pdca/v9_maride/tables/dride106_cols_after.csv", encoding="utf-8"))}
assert len(rows) == 72 and len(ai) == 72 and len(wk) == 72
M1 = pd.Timedelta(minutes=1)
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
    return round(fav, 1), ("切られた後に 2 倍の所へ届いた" if later else ("損切りの幅以上進んでから戻された" if fav >= rp else ("30 分以内にそのまま切られた" if mins <= 30 else "横ばいの後で切られた")))
def my_run_after(buy, tt, lo, hi):
    w = win(tt, tt + 600 * M1); b5 = w.resample("5min").agg({"BidClose": "last"}).dropna()
    hit = b5[(b5["BidClose"] < lo) if buy else (b5["BidClose"] > hi)]
    if not len(hit): return ""
    E = hit.index[0] + 5 * M1; base = hit["BidClose"].iloc[0]; a = win(E, E + 240 * M1)
    return round(float(base - a["BidLow"].min() if buy else a["BidHigh"].max() - base) * 100, 1)
out = []; dif = 0; dcol = 0
for r in rows:
    buy = r["side"] == "買い"; tt = pd.Timestamp(r["touch_utc"])
    o = dict(name=r["name"], side=r["side"], touch_utc=r["touch_utc"], A_result=r["A_result"], A_judge=r["A_judge"], B_judge=r["B_judge"], C_judge=r["C_judge"], A_stop_pips=r["A_R_pips"], B_stop_pips=r["B_R_pips"], C_stop_pips=r["C_R_pips"],
             swing_with=r["swing_with"], entry_from_edge=r["entry_from_edge_pips"], width_pips=r["width_pips"], approach30=r["approach30"], range24=r["range24"], run_after=wk[r["name"]]["run_after"], ai=ai[r["name"]])
    a = win(tt - 30 * M1, tt); d = win(tt - 1440 * M1, tt)
    ap = round(float((1 if buy else -1) * (a["BidOpen"].iloc[0] - a["BidClose"].iloc[-1])) * 100, 1) if len(a) else None
    rg = round(float(d["BidHigh"].max() - d["BidLow"].min()) * 100, 1) if len(d) >= 720 else None
    if ap is None or abs(ap - float(r["approach30"])) > 0.11: dcol += 1; print("  列の差 approach30", r["name"], ap, r["approach30"])
    if (rg is None) != (r["range24"] == "") or (rg is not None and abs(rg - float(r["range24"])) > 0.11): dcol += 1; print("  列の差 range24", r["name"], rg, r["range24"])
    o["my_run_after"] = my_run_after(buy, tt, float(r["band_lo"]), float(r["band_hi"])) if r["A_result"] == "抜けた" else ""
    for k in ("A", "B", "C"): o[k], o[k + "_pips"], o[k + "_min"], o[k + "_best_before"], o[k + "_loss_kind"] = "", "", "", "", ""
    for k in ("A", "B", "C"):
        tk = "A_entry_utc" if k in "AB" else "C_entry_utc"; ek = "A_entry" if k in "AB" else "C_entry"
        if not r.get(tk): continue
        t0 = pd.Timestamp(r[tk]); e = float(r[ek]); s = float(r[k + "_stop"]); t2 = float(r[k + "_two_r"])
        tend = t0 + pd.Timedelta(minutes=240) if k in "AB" else tt + pd.Timedelta(minutes=300)
        res, p, mi = run(buy, t0, tend, e, s, t2); o[k], o[k + "_pips"], o[k + "_min"] = res, p, mi
        if res == "損切り": o[k + "_best_before"], o[k + "_loss_kind"] = loss_kind(buy, t0, tend, e, s, t2, float(r[k + "_R_pips"]))
        w = wk[r["name"]]
        if w[k + "_end"] != res or abs(float(w[k + "_pips_raw"]) - p) > 0.11: dif += 1; print("  係との差", r["name"], k, res, p, "係", w[k + "_end"], w[k + "_pips_raw"])
    out.append(o)
print("== 係の表との差(形 A B C の結果と pips):", dif, "件 / 列の差:", dcol, "件")
with open(R + "research_pdca/v9_maride/tables/dride106_results.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
for o in out: print(o["name"], o["side"], o["A_result"], "AI", o["ai"], "流れ", o["swing_with"], "ap30", o["approach30"], "rg24", o["range24"], "| A", o["A_judge"], o["A_stop_pips"], o["A"], o["A_pips"], o["A_min"], o["A_loss_kind"], o["A_best_before"], "| B", o["B_judge"], o["B_stop_pips"], o["B"], o["B_pips"], o["B_loss_kind"], "| C", o["C_judge"], o["C_stop_pips"], o["C"], o["C_pips"], "| run_after", o["run_after"], o["my_run_after"])
def summ(lab, L, ks=("A", "B")):
    for k in ks:
        L2 = [o for o in L if o[k]]; tot = round(sum(o[k + "_pips"] for o in L2), 1)
        print(" ", lab, k, "回", len(L2), "2倍", sum(o[k] == "2倍" for o in L2), "損切り", sum(o[k] == "損切り" for o in L2), "時間切れ", sum(o[k] == "時間切れ" for o in L2),
              "得", sum(o[k + "_pips"] > 0 for o in L2), "損", sum(o[k + "_pips"] <= 0 for o in L2), "pips", tot, "1回あたり", round(tot / len(L2), 1) if L2 else "", "| コスト 0.5 を引くと", round(tot - 0.5 * len(L2), 1))
T = [o for o in out if o["A"]]; AP, RG = 10.15, 109.2
print("== 入った全部", len(T)); summ("全部", T)
print("== 形 C"); summ("C", out, ("C",))
print("== A が 2 倍に足りる絵"); summ("A足りる", [o for o in T if o["A_judge"] == "2倍以上"])
print("== B が 2 倍に足りる絵"); summ("B足りる", [o for o in T if o["B_judge"] == "2倍以上"])
print("== A も B も見送りでない"); summ("見送り除く", [o for o in T if o["A_judge"] != "見送り" and o["B_judge"] != "見送り"])
for lab, f in (("予想1 流れ ○△", lambda o: o["swing_with"] != "×"), ("予想1 流れ ×", lambda o: o["swing_with"] == "×"), ("流れ ○", lambda o: o["swing_with"] == "○"),
               ("予想2 端から 5 pips 超", lambda o: float(o["entry_from_edge"]) > 5), ("予想2 端から 5 pips 以内", lambda o: float(o["entry_from_edge"]) <= 5),
               ("予想3 approach30 がまん中より小さい(ゆっくり)", lambda o: float(o["approach30"]) < AP), ("予想3 approach30 がまん中以上(速い)", lambda o: float(o["approach30"]) >= AP),
               ("予想4 range24 がまん中より大きい", lambda o: o["range24"] != "" and float(o["range24"]) > RG), ("予想4 range24 がまん中以下(横ばい)", lambda o: o["range24"] != "" and float(o["range24"]) <= RG),
               ("B の損切り 15 pips 以下", lambda o: float(o["B_stop_pips"]) <= 15), ("B の損切り 15 pips 超", lambda o: float(o["B_stop_pips"]) > 15),
               ("A の損切り 5 pips 未満", lambda o: float(o["A_stop_pips"]) < 5), ("A の損切り 5 pips 以上", lambda o: float(o["A_stop_pips"]) >= 5),
               ("AI が先に「入る」(記録だけ)", lambda o: o["ai"] == "yes"), ("AI が先に「入らない」(記録だけ)", lambda o: o["ai"] == "no")):
    print("==", lab); summ(lab, [o for o in T if f(o)])
print("== AI の先書き(形 C だけ入った場面も含む、全 72):入る", sum(o["ai"] == "yes" for o in out), "入らない", sum(o["ai"] == "no" for o in out))
print("== 損切りの幅のまん中 A", statistics.median(float(o["A_stop_pips"]) for o in T), "B", statistics.median(float(o["B_stop_pips"]) for o in T))
for k in ("A", "B", "C"): print("== 形", k, "の損切りの分け:", Counter(o[k + "_loss_kind"] for o in out if o[k] == "損切り"))
print("== 入らなかった場面:", Counter(o["A_result"] for o in out if not o["A"]))
ra = [float(o["run_after"]) for o in out if o["run_after"] != ""]; mr = [float(o["my_run_after"]) for o in out if o["my_run_after"] != ""]
print("== 予想5 run_after(係)回", len(ra), "まん中", statistics.median(ra), "20 以上", sum(x >= 20 for x in ra), "| 私の別の作り方 回", len(mr), "まん中", statistics.median(mr) if mr else "", "同じ値", sum(o["run_after"] != "" and o["my_run_after"] != "" and abs(float(o["run_after"]) - float(o["my_run_after"])) <= 0.11 for o in out))
d5 = [x for x in csv.DictReader(open(R + "research_pdca/v9_maride/tables/dride105_results.csv", encoding="utf-8")) if x["A"]]
for k in ("A", "B"):
    for lab, f in (("全部", lambda x: True), ("流れ ○△", lambda x: x["swing_with"] != "×"), ("流れ ×", lambda x: x["swing_with"] == "×"), ("端から 5 超", lambda x: float(x["entry_from_edge"]) > 5), ("端から 5 以内", lambda x: float(x["entry_from_edge"]) <= 5)):
        v = [float(x[k + "_pips"]) for x in d5 if f(x)] + [o[k + "_pips"] for o in T if f(o)]
        print("== dride105 と合わせて 形", k, lab, "回", len(v), "得", sum(x > 0 for x in v), "損", sum(x <= 0 for x in v), "pips", round(sum(v), 1), "1回あたり", round(sum(v) / len(v), 1) if v else "")
