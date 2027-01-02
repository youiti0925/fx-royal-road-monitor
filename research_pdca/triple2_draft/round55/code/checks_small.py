"""54回目 点検役: 小さい波の全部の入りを、自分のコードで1件ずつ調べる。判断の足より後の足は読まない。成績は計算しない。
    python checks_small.py <collect.py の pickle のフォルダ>
足は1分足から自分で作る(作った本人の data.py は使わない)。形の点の番号だけを行からもらう。"""
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
DATA = HERE.parents[3] / "data/ohlc/fxcm_m1"
START, END = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-07-01")
MIN = dict(M1=1, M5=5, M15=15)
BRK = 0.3


def m1():
    parts = []
    for y in range(2022, 2026):
        d = pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= START) & (d.t < END)])
    d = pd.concat(parts).rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c")).sort_values("t")
    return d.set_index("t")[list("ohlc")]


def bars_of(base, tf):
    g = base.groupby(base.index.floor(f"{MIN[tf]}min"))
    d = pd.DataFrame(dict(o=g.o.first(), h=g.h.max(), l=g.l.min(), c=g.c.last()))
    pc = d.c.shift(1).fillna(d.c)
    tr = np.maximum(d.h - d.l, np.maximum((d.h - pc).abs(), (d.l - pc).abs())).values
    a = np.full(len(d), np.nan)
    a[13] = tr[:14].mean()
    for i in range(14, len(d)):
        a[i] = (a[i - 1] * 13 + tr[i]) / 14
    d["a"] = a
    return d


def cont(o, c, j, k=1):
    return k * c[j + 1] > k * c[j] and k * c[j + 1] > k * o[j + 1]


def runs(idx):
    return 0 if len(idx) == 0 else 1 + int((np.diff(idx) > 1).sum())


def check(r, B):
    s, t = int(r["s"]), int(r["i"])
    d = B[r["bar_tf"]]
    lo = max(0, int(min(x for x in (r["end_i"], r["start_i"]) if x >= 0)))
    d = d.iloc[:t + 1]                                             # 判断の足より後は持たない
    assert str(d.index[-1] + pd.Timedelta(minutes=MIN[r["bar_tf"]])) == r["time"], r["time"]
    o, c, a = s * d.o.values, s * d.c.values, d.a.values
    h, l = (d.h.values, d.l.values) if s > 0 else (-d.l.values, -d.h.values)
    tb = t - 1 if r["etype"] == "抜け" else int(r["break_i"])
    f, L, ref = r["form"], int(r["low_i"]), int(r["ref_i"])
    x = dict(form=f, tb=tb)
    if f in ("C2", "C3"):
        p, q = int(r["a1"]), None
        line = lambda i: h[p] + 0.0 * np.asarray(i, float)
        made = L if f == "C2" else int(r["low3_i"])
        neck0 = p + 1
    elif f == "HS":
        p, q = int(r["hs_n1"]), int(r["hs_n2"])
        line = lambda i: h[p] + (h[q] - h[p]) / (q - p) * (np.asarray(i, float) - p)
        made, neck0 = int(r["hs_p2"]), q + 1
    else:
        p, q = int(r["s_i"]), int(r["b_i"])
        line = lambda i: h[p] + (h[q] - h[p]) / (q - p) * (np.asarray(i, float) - p)
        made, neck0 = max(q, int(r["c2_i"])), q + 1
    stop = s * r["stop"]
    # 1 損切りの値段(今の値と、その時々のATRの値)
    k = np.arange(ref + 1, t + 1)
    x["stop_hit"] = bool((l[k] <= stop + 1e-9).any() or (l[k] <= l[ref] - 0.5 * a[k]).any())
    # 2 形がこわれたか
    k2 = np.arange(L + 1, t + 1)
    x["new_low"] = bool((l[k2] < l[L] - 1e-9).any())               # 底・頭より下
    if f == "HS":
        p1, p2 = int(r["hs_p1"]), int(r["hs_p2"])
        k3 = np.arange(p2 + 1, t + 1)
        x["shoulder_low"] = bool((l[k3] < l[p2] - 1e-9).any())     # 右肩の安値を下回った(ひげ)
        x["shoulder_close"] = bool((c[k3] < l[p2] - 1e-9).any())   # 終値で
        x["head_not_lowest"] = bool(l[L] > min(l[p1], l[p2]))
    if f in ("C2", "C3"):
        last = made
        first = L if f == "C3" else None
        if f == "C3":
            top = h[L + 1:last].max()
            x["breaks_that_top"] = bool(c[tb] > top + BRK * a[tb])
            x["higher_top_between"] = round(float((top - h[p]) / a[t]), 2)      # 2つの底の間に、首より高い山があるか(ATR)
    if f == "SH":
        c1, c2 = int(r["c1_i"]), int(r["c2_i"])
        dn = lambda i: l[c1] + (l[c2] - l[c1]) / (c2 - c1) * (np.asarray(i, float) - c1)
        k4 = np.arange(c1, t + 1)
        out = k4[c[k4] < dn(k4) - BRK * a[k4]]
        x["left_other_side"] = len(out)                             # 終値が反対の線の外(ATR0.3)に出た足の数
        x["left_other_side_any"] = int((c[k4] < dn(k4)).sum())
        x["left_worst"] = round(float(((dn(k4) - c[k4]) / a[k4]).max()), 2)
    # 3 首の線の前の抜け(首ができてから、数えた抜けの足の前まで)
    k5 = np.arange(neck0, tb)
    ab = k5[c[k5] > line(k5) + BRK * a[k5]]
    good = [int(j) for j in ab if cont(o, c, j)]                    # 次の足も続いた(=もう抜けていた)
    x["used"] = len(good)
    x["used_after_made"] = sum(j > made for j in good)
    x["failed_bars"], x["failed_runs"] = len(ab), runs(ab)
    # 上にいた・下に戻ったのまとまり(抜け→首の内側へ終値で戻る、の回数)
    st, crosses = 0, 0
    for j in k5:
        if c[j] > line(j) + BRK * a[j] and st == 0:
            st, crosses = 1, crosses + 1
        elif c[j] < line(j):
            st = 0
    x["failed_times"] = crosses
    x["still_outside"] = bool(len(ab) and (c[ab[-1]:tb + 1] > line(np.arange(ab[-1], tb + 1))).all())   # 続かなかった抜けの後、内側へ戻らずに数えた
    x["prev_close_atr"] = round(float((c[tb - 1] - line(tb - 1)) / a[tb - 1]), 2)      # 数えた抜けの足の1本前の終値が、首からどれだけ外か
    x["break_back"] = bool(c[tb] < o[tb] or c[tb] < c[tb - 1])                 # 「抜けた足」が逆の色か、前の終値より首の側へ戻った足
    x["not_a_break"] = bool(x["break_back"] and x["prev_close_atr"] > BRK)      # しかも前の足でもう外にいた = 抜けていない足を「抜け」と数えた
    out_ = np.nonzero(c[made:tb] <= line(np.arange(made, tb)))[0]        # 最後に首の内側で閉じた足から、数えた抜けの足まで
    x["bars_outside_before"] = int(tb - 1 - (made + out_[-1])) if len(out_) else int(tb - made)
    if len(ab):
        peak = h[ab[0]:tb].max()
        x["below_failed_peak"] = bool(c[t] < peak)                  # 入る値段が、だましの抜けの一番先より手前
    x["broke_ok"] = bool(c[tb] > line(tb) + BRK * a[tb] - 1e-9 and cont(o, c, tb))
    # 4 戻り: 抜けた後、判断の足の前まで
    x["wait_break"] = tb - made
    if r["etype"] == "戻り":
        k6 = np.arange(tb + 1, t)
        under = (line(k6) - c[k6]) / a[k6]
        x["wait_return"] = t - tb
        x["back_in_closes"] = int((under > 0).sum())
        x["back_in_03"] = int((under > BRK).sum())                  # 首の内側へ終値で ATR0.3 以上戻った足の数
        x["back_in_worst"] = round(float(under.max()), 2) if len(k6) else None
        z = (under > BRK)
        x["back_in_run"] = int(max((len(g) for g in "".join("1" if v else "0" for v in z).split("0")), default=0))
        x["depth"] = r["depth_atr"]
    x["neck_price"] = round(float(s * line(tb)), 3)
    x["neck_t"] = str(d.index[p])
    x["low_t"], x["ref_t"] = str(d.index[L]), str(d.index[ref])
    x["break_t"] = str(d.index[tb])
    x["ref_price"], x["low_price"] = round(float(s * l[ref]), 3), round(float(s * l[L]), 3)
    return x


def main():
    res = Path(sys.argv[1])
    base = m1()
    B = {tf: bars_of(base, tf) for tf in MIN}
    allp, old = (pickle.loads((res / f"s_{n}.pkl").read_bytes())["pool"] for n in ("all", "base"))
    noextra = pickle.loads((res / "s_noextra.pkl").read_bytes())["pool"]
    bc = pickle.loads((res / "s_bcclose.pkl").read_bytes())["pool"]
    KEY = ["ladder", "time", "side", "etype", "form"]
    key = lambda d: set(map(tuple, d[KEY].values))
    out = []
    for target in ("far", "near"):
        d, k0, k1, k2 = allp[target], key(old[target]), key(noextra[target]), key(bc[target])
        for r in d.to_dict("records"):
            kk = tuple(r[z] for z in KEY)
            out.append(dict(target=target, **{z: r[z] for z in KEY}, tf=r["bar_tf"], new=kk not in k0, only_extra=kk not in k1, only_bc=kk not in k2,
                            entry=r["entry"], stop=r["stop"], level=r["level"], wave_start=r["wave_start"], wave_end=r["wave_end"], **{k: v for k, v in check(r, B).items() if k != "form"}))
        print(target, "今", len(d), "前", len(old[target]), "消えた", len(k0 - key(d)), "新しい", len(key(d) - k0))
    x = pd.DataFrame(out)
    x.to_csv(OUT / "checks_small.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
