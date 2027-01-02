"""実験。観測専用。決め 83(一度だけ越えた上の足の線へ戻って触れた)で K09・K40 が ○ の行の、線を越えた時と戻った時を出す。
code/ で python3 -B - < step_wd15_once.py。越えた = その線の足(4時間足・日足)の終値が 1pip 以上向こうへ出た最初の足。
戻った = その後の 5 分足が線に届いた最初の足(入る時刻まで)。時刻は足の終わり(UTC)。勝ち負けは読まない。"""
import sys
sys.dont_write_bytecode = True; sys.path.insert(0, ".")
import numpy as np, pandas as pd
import step_fs12 as G
import step_ck_swap as SW

c, old, Y, d, d2, X, T3, base = G.context(); read = G.read
rd = lambda n: pd.read_csv(f"../tables/{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)
g = rd(SW.GB).set_index("id", drop=False); main = rd("step_dw7_main").set_index("id"); out = []


def found(T, sg, tf, v):
    """-> 値段 v の線で一度だけ越えた物の (越えた足の終わり, 初めて戻って届いた 5 分足の終わり)"""
    n = d.n_at(tf, T); w = read.WING["H4"] if tf == "H4" else 5; pv = read.pivots(d, "H4") if tf == "H4" else None; h, l, cl = (d.arr[tf][k] for k in (1, 2, 3)); res = []
    for s, arr, P in ((1, h, None), (-1, l, None)):
        if s != sg: continue
        if tf == "H4": qs = [q for q in sorted(pv[0 if s > 0 else 1]) if n - 600 <= q and q + w <= n - 1]
        else:
            a = max(0, n - 800); qs = [i for i in range(a + 5, n - 5) if (arr[i] >= arr[i - 5:i + 6].max() if s > 0 else arr[i] <= arr[i - 5:i + 6].min())]
        for q in qs:
            if abs(round(float(arr[q]), 3) - v) > 5e-4: continue
            x = sg * (cl[q + 1:n] - float(arr[q])); up = np.flatnonzero(x >= .01 - 1e-6)
            if not len(up) or (x[up[0]:] <= -.01 + 1e-6).any(): continue
            brk = d.end[tf][q + 1 + up[0]]; n5 = d.n_at("M5", T); a5 = int(np.searchsorted(d.end["M5"], brk, "right"))
            far = d.arr["M5"][2 if sg > 0 else 1][a5:n5]; hit = np.flatnonzero(sg * (far - float(arr[q])) <= 1e-9)
            res.append((str(brk)[:16], str(d.end["M5"][a5 + hit[0]])[:16] if len(hit) else ""))
    return res


miss = []
for i, r in g.iterrows():
    want = []
    if "決め83" in r.K09_理由: want += [("K09", "H4", v) for v in r.K09_一度だけの線.split()] + [("K09", "D", v) for v in r.K09_一度だけの線_日足.split()]
    if r.K40_新 == "○" and "83" in r.K40_決め.split("・"): want.append(("K40", "D" if r.K40_帯の名前.startswith("日足") else "H4", r.K40_帯_下))
    if not want: continue
    T = np.datetime64(main.at[i, "入る時刻_utc"], "ns"); sg = 1 if main.at[i, "向き"] == "買い" else -1
    back = str(g.at[i, "K09_届いた物_時刻"]).split("、")[0]
    for item, tf, v in want:
        if item == "K09" and v not in r.K09_届いた物_新: continue
        f = found(T, sg, tf, float(v))
        if not f: miss.append((i, item, v)); continue
        brk, first = max(f)
        w = 100 * .25 * float(d.X["atr"]["H4"][d.n_at("H4", T) - 1 - d.off.get("H4", 0)])          # 近いと数える幅 = 4時間足の値幅 × 0.25
        out.append(dict(id=i, 項目=item, 足=tf, 値段=v, 越えた_utc=brk, 初めて戻った_utc=first, 幅pips=f"{w:.1f}"))
o = pd.DataFrame(out, columns=["id", "項目", "足", "値段", "越えた_utc", "初めて戻った_utc", "幅pips"]); o.to_csv("../tables/step_wd15_once.csv", index=False)
print("行", len(o), o.項目.value_counts().to_dict(), "線が見つからない", len(miss), miss[:5])
