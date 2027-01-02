"""別ルート dride99 の数え(実験。売買に使わない。AI の仮の決め方。確かめる組 48 場面。結果を見る前の答えを書いてから 1 回だけ数える。PREREG_dride99)。
形 A(今まで)・形 B(A が切られた後の入り直し 2 回目・3 回目)・形 C(A と同じ所で入り、損切りは帯の向こう側)を、
同じ 48 場面で並べる。入ってから 240 分。買いは Ask で入り Bid で出る。売りは Bid で入り Ask で出る。
同じ 1 分に両方届いた時は損切りを先にする。"""
import sys, csv, glob
import pandas as pd
R = "/home/user/fx-royal-road-monitor/"
sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride99_blind")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m["t"] = pd.to_datetime(m["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m["t"] < "2024-02-01"].set_index("t").sort_index()
ai = {x["picture"][-8:-4]: x["enter"] for x in csv.DictReader(open(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", encoding="utf-8", newline="")) if x["count"] == "dride99_blind"}
rows = [r for r in csv.DictReader(l for l in open(R + "research_pdca/v9_maride/tables/dride99_entries.csv", encoding="utf-8") if not l.startswith("#"))]
def one(r, k):
    if not r.get(k + "_entry_utc"): return None
    buy = r["side"] == "買い"; e, s, t2, rp = float(r[k + "_entry"]), float(r[k + "_stop"]), float(r[k + "_two_r"]), float(r[k + "_R_pips"])
    t0 = pd.Timestamp(r[k + "_entry_utc"]); w = m[(m.index >= t0) & (m.index < t0 + pd.Timedelta(minutes=240))]
    hi, lo = (w["BidHigh"], w["BidLow"]) if buy else (w["AskHigh"], w["AskLow"])
    hs = (lo <= s) if buy else (hi >= s); ht = (hi >= t2) if buy else (lo <= t2)
    ts = hs.idxmax() if hs.any() else None; tt = ht.idxmax() if ht.any() else None
    if ts is not None and (tt is None or ts <= tt): return ("損切り", -rp, r[k + "_judge"])
    if tt is not None: return ("2倍", 2 * rp, r[k + "_judge"])
    c = w["BidClose"].iloc[-1] if buy else w["AskClose"].iloc[-1]
    return ("240分", round((c - e if buy else e - c) * 100, 1), r[k + "_judge"])
out = []
for r in rows:
    o = dict(name=r["name"], side=r["side"], width=r["width_pips"], depth=r["depth_pips"], slope_with=r["slope_with"], ai=ai[r["name"]])
    for k in ("A", "B2", "B3", "C"):
        x = one(r, k); o[k], o[k + "_pips"], o[k + "_judge"] = (x[0], round(x[1], 1), x[2]) if x else ("", "", "")
    out.append(o)
with open(R + "research_pdca/v9_maride/tables/dride99_results.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
for o in out: print(o["name"], o["side"], "幅", o["width"], "深さ", o["depth"], "| A", o["A"], o["A_pips"], "| B2", o["B2"], o["B2_pips"], "| B3", o["B3"], o["B3_pips"], "| C", o["C"], o["C_pips"])
def summ(lab, ks, L, ok=False):
    T = [(o[k], o[k + "_pips"]) for o in L for k in ks if o[k] and (not ok or o[k + "_judge"] == "2倍以上")]
    print(lab, "回", len(T), "2倍", sum(a == "2倍" for a, _ in T), "損切り", sum(a == "損切り" for a, _ in T), "240分", sum(a == "240分" for a, _ in T), "pips", round(sum(b for _, b in T), 1))
for lab, L in (("全部", out), ("帯の幅 10 未満", [o for o in out if float(o["width"]) < 10]), ("帯の幅 10〜20", [o for o in out if 10 <= float(o["width"]) < 20]), ("帯の幅 20 以上", [o for o in out if float(o["width"]) >= 20])):
    print("==", lab, len(L), "場面"); summ(" 形A", ["A"], L); summ(" 形A+入り直し", ["A", "B2", "B3"], L); summ(" 入り直しだけ", ["B2", "B3"], L); summ(" 形C", ["C"], L)
    summ(" 形A(2倍に足りる絵だけ)", ["A"], L, True); summ(" 形A+入り直し(同)", ["A", "B2", "B3"], L, True); summ(" 形C(同)", ["C"], L, True)

for lab, L in (("AI が先に「入る」", [o for o in out if o["ai"] == "yes"]), ("AI が先に「入らない」", [o for o in out if o["ai"] == "no"]), ("1時間足の平均線の傾きが同じ向き", [o for o in out if o["slope_with"] == "○"]), ("傾きが逆向き", [o for o in out if o["slope_with"] == "×"])):
    print("==", lab, len(L), "場面"); summ(" 形A", ["A"], L); summ(" 形A+入り直し", ["A", "B2", "B3"], L); summ(" 形C", ["C"], L)
