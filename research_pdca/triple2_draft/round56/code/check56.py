"""56回目 点検役の自分のコード。1分足から足を作り直し、一覧の入りを1件ずつ確かめる。成績は計算しない。
足は判断の足で切る(d[:t+1])。一覧からもらうのは、形の点の番号・時刻・値段だけ。
    python check56.py <effects.py の base の pickle のフォルダ>"""
import pickle, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[3] / "data/ohlc/fxcm_m1"
A, Z = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-07-01")
W = 0.3                                                              # ATR×0.3(K28)


def raw():
    out = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(RAW / f"USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        out.append(d[(d.index >= A) & (d.index < Z)])
    d = pd.concat(out).sort_index()
    d = d[["BidOpen", "BidHigh", "BidLow", "BidClose"]]
    d.columns = list("ohlc")
    return d


def frame(m, minutes):
    d = m.resample(f"{minutes}min", label="left", closed="left").agg(dict(o="first", h="max", l="min", c="last")).dropna()
    prev = np.r_[d.c.values[0], d.c.values[:-1]]
    tr = np.maximum.reduce([d.h - d.l, abs(d.h - prev), abs(d.l - prev)])
    a = np.full(len(d), np.nan)
    a[13] = tr[:14].mean()
    for i in range(14, len(d)):
        a[i] = a[i - 1] * 13 / 14 + tr[i] / 14
    return d.assign(a=a)


def look(d, minutes, x):
    """x: s, t, tb(抜けの足), ret, form(double/later/hs/flag), p,q(線の2点。水平は q=None), low(押しの底), ref(損切りの基準), made(形ができた足), c1,c2, first(手前の底), stop, end(波の端の足)"""
    s, t, tb = x["s"], x["t"], x["tb"]
    d = d.iloc[:t + 1]
    f = dict(time_ok=str(d.index[-1] + pd.Timedelta(minutes=minutes)) == x["time"])
    o, c, a = s * d.o.values, s * d.c.values, d.a.values
    h, l = (d.h.values, d.l.values) if s > 0 else (-d.l.values, -d.h.values)
    p, q = x["p"], x["q"]
    line = (lambda i: h[p] + np.zeros(np.shape(i))) if q is None else (lambda i: h[p] + (h[q] - h[p]) / (q - p) * (np.asarray(i) - p))
    cont = lambda j: c[j + 1] > c[j] and c[j + 1] > o[j + 1]
    f["entry_price_ok"] = abs(c[t] - s * x["entry"]) < 6e-4
    f["body_close"] = bool(c[tb] > line(tb) + W * a[tb] - 1e-9)
    f["cross_margin"] = bool(c[tb - 1] <= line(tb - 1) + W * a[tb - 1] + 1e-9)     # 作った本人の読み
    f["cross_prev_close_inside"] = bool(c[tb - 1] <= line(tb - 1) + 1e-9)          # 前の終値が線の内側
    f["cross_open_inside"] = bool(o[tb] <= line(tb) + 1e-9)                        # 実体が線をまたいだ
    f["cross_range"] = bool(l[tb] <= line(tb) + 1e-9)                              # 足(ひげも)が線に触れている
    f["prev_close_beyond_atr"] = round(float((c[tb - 1] - line(tb - 1)) / a[tb - 1]), 2)
    f["next_continues"] = bool(tb + 1 <= t and cont(tb))
    # 抜けの足を自分で探す: 首の点の次の足から、最初に数えられる抜け(実体で0.3、越えた足、次も続く)
    k = np.arange((p if q is None else q) + 1, t)
    beyond = k[c[k] > line(k) + W * a[k]]
    val = [int(j) for j in beyond if cont(j)]
    crossv = [j for j in val if c[j - 1] <= line(j - 1) + W * a[j - 1] + 1e-9]
    f["first_break_found"] = str(d.index[crossv[0]]) if crossv else ""
    f["first_break_same"] = bool(crossv and crossv[0] == tb)
    f["earlier_valid_break"] = sum(j < tb for j in val)
    f["earlier_close_beyond"] = int((beyond < tb).sum())
    f["neck_time"], f["break_time"] = str(d.index[p]), str(d.index[tb])
    # 首 = 2つの底の間の一番端
    f["neck_extreme"] = True
    if x.get("between"):
        i, j = x["between"]
        f["neck_extreme"] = bool(h[i + 1:j].max() <= h[p] + 1e-9)
    # 損切り
    stop, ref = s * x["stop"], x["ref"]
    f["stop_touched"] = bool((l[ref + 1:t + 1] <= stop + 1e-9).any())
    f["stop_touched_then_atr"] = bool((l[ref + 1:t + 1] <= l[ref] - 0.5 * a[ref + 1:t + 1]).any())
    f["stop_beyond_ref"] = bool(stop < l[ref])
    # 形が生きているか
    low = x["low"]
    f["new_low"] = bool((l[low + 1:t + 1] < l[low] - 1e-9).any())
    f["past_wave_end"] = bool((h[x["end"] + 1:t + 1] > h[x["end"]] + 1e-9).any())
    if x["form"] == "hs":
        r = x["ref"]
        f["shoulder_close"] = bool((c[r + 1:t + 1] < l[r] - 1e-9).any())
        f["shoulder_wick"] = bool((l[r + 1:t + 1] < l[r] - 1e-9).any())
        f["neck_slope_atr_per_bar"] = round(float((h[q] - h[p]) / (q - p) / a[t]), 3)
        f["neck_tilt_vs_height"] = round(float(abs(h[q] - h[p]) / (min(h[p], h[q]) - l[low])), 2) if min(h[p], h[q]) > l[low] else np.inf
    if x["form"] == "flag":
        c1, c2 = x["c1"], x["c2"]
        dn = lambda i: l[c1] + (l[c2] - l[c1]) / (c2 - c1) * (np.asarray(i) - c1)
        k = np.arange(c1, t + 1)
        f["other_side_03"] = int((c[k] < dn(k) - W * a[k]).sum())
        f["other_side_any"] = int((c[k] < dn(k)).sum())
        f["lines_crossed"] = bool(line(t) <= dn(t))
    if x["ret"]:
        k = np.arange(tb + 1, t + 1)
        f["back_through_03"] = int((c[k] < line(k) - W * a[k]).sum())
        f["back_through_any"] = int((c[k] < line(k)).sum())
        f["touched_neck"] = bool((l[k] <= line(k) + W * a[k]).any())
        f["entry_beyond_neck"] = bool(c[t] > line(t))
        f["wait"] = t - tb
    f["line_id"] = (s, str(d.index[p]), round(float(h[p]), 3), "" if q is None else str(d.index[q]))
    return f


FAIL = dict(time_ok=0, entry_price_ok=0, body_close=0, cross_margin=0, next_continues=0, first_break_same=0, earlier_valid_break=1, neck_extreme=0, stop_touched=1,
            stop_touched_then_atr=1, stop_beyond_ref=0, new_low=1, past_wave_end=1, shoulder_close=1, other_side_03=1, lines_crossed=1, back_through_03=1, touched_neck=0, entry_beyond_neck=0)


def small_x(r, D):
    g = lambda k: int(r[k])
    s, t = g("s"), g("i")
    ret = r["etype"] == "戻り"
    x = dict(s=s, t=t, tb=g("break_i") if ret else t - 1, ret=ret, time=r["time"], entry=r["entry"], stop=r["stop"], low=g("low_i"), ref=g("ref_i"), end=g("end_i"))
    if r["form"] == "HS":
        x.update(form="hs", p=g("hs_n1"), q=g("hs_n2"))
    elif r["form"] == "SH":
        x.update(form="flag", p=g("s_i"), q=g("b_i"), c1=g("c1_i"), c2=g("c2_i"))
    else:
        x.update(form="double", p=g("a1"), q=None)
        if r["form"] == "C3":
            x["between"] = (g("low_i"), g("low3_i"))
        else:                                                         # 手前の同じ高さの底(ATR0.5)。首の点より前で一番新しい谷
            l = (D.l.values if s > 0 else -D.h.values)
            k = [i for i in range(g("end_i") + 1, g("a1")) if l[i] == l[max(0, i - 3):i + 4].min() and abs(l[i] - l[g("low_i")]) <= 0.5 * D.a.values[t]]
            if k:
                x["between"] = (k[-1], g("low_i"))
    return x


def big_x(r):
    s = 1 if r["side"] == "long" else -1
    g = lambda k: int(r[k])
    ret = r["kind"] in ("B", "T")
    x = dict(s=s, t=g("i"), tb=g("brk_i"), ret=ret, time=r["time"], entry=r["entry"], stop=r["stop"], low=g("low_i"), end=g("end_i"))
    if r["kind"] in ("S", "T"):
        x.update(form="flag", p=g("s"), q=g("b"), c1=g("c1"), c2=g("c2"), ref=g("low_i"))
    elif r["form"] == "hs":
        x.update(form="hs", p=g("neck1_i"), q=g("neck_i"), ref=g("right_i"))
    else:
        x.update(form="double", p=g("neck_i"), q=None, ref=g("anchor_i"), between=(g("test1_i"), g("right_i")))
    return x


def main():
    res = Path(sys.argv[1])
    m = raw()
    B = {f"M{k}": frame(m, k) for k in (1, 5, 15)}
    rows, rec = [], []
    for wave in ("small", "big"):
        for lst, d in pickle.loads((res / f"{wave}_base.pkl").read_bytes())[0].items():
            for n, r in enumerate(d.to_dict("records"), 1):
                tf = r["bar_tf"] if wave == "small" else "M5"
                x = small_x(r, B[tf]) if wave == "small" else big_x(r)
                f = look(B[tf], int(tf[1:]), x)
                rows.append(dict(wave=wave, list=lst, no=n, ladder=r.get("ladder", ""), tf=tf, side=r["side"], type="retest" if x["ret"] else "breakout", form=x["form"], src=r["form"] or r.get("kind"), time=r["time"], entry=r["entry"], stop=r["stop"], **f))
    t = pd.DataFrame(rows)
    t["line_used_before"] = t.duplicated(["wave", "list", "type", "line_id"])
    t["same_line_same_tf"] = t.duplicated(["wave", "list", "type", "tf", "line_id"])
    fails = []
    for k, bad in {**FAIL, "line_used_before": 1}.items():
        v = t[k]
        hit = v.notna() & (v.astype(float).fillna(0) > 0 if bad else ~(v.fillna(True).astype(bool)))
        for (w, li), g in t.groupby(["wave", "list"], sort=False):
            rec.append(dict(check=k, wave=w, list=li, tested=int(v[g.index].notna().sum()), failed=int(hit[g.index].sum())))
        fails.append(t[hit].assign(check=k)[["check", "wave", "list", "no", "ladder", "side", "type", "form", "time", "neck_time", "break_time", "first_break_found", "entry", "stop"]])
    t.drop(columns="line_id").to_csv(HERE.parent / "checks.csv", index=False, encoding="utf-8-sig")
    pd.concat(fails).to_csv(HERE.parent / "failures.csv", index=False, encoding="utf-8-sig")
    c = pd.DataFrame(rec).pivot(index="check", columns=["wave", "list"], values="failed").reindex([*FAIL, "line_used_before"])
    print(c.to_string())
    for k in ("cross_prev_close_inside", "cross_open_inside", "cross_range", "shoulder_wick", "back_through_any", "other_side_any", "earlier_close_beyond"):
        print(k, {li: int((g[k].astype(float).fillna(0) > 0).sum()) for li, g in t.groupby("list", sort=False)})
    # 前の回の一覧と同じ入りか(件数と鍵だけ比べる)
    o = pd.read_csv(HERE.parents[1] / "round55/checks_small.csv", encoding="utf-8-sig")
    for li in ("far", "near"):
        z = t[(t.wave == "small") & (t.list == li)]
        k1 = sorted(zip(z.ladder, z.time, z.side, z.entry, z.stop)); y = o[o.target == li]
        print("round55 と同じ一覧", li, k1 == sorted(zip(y.ladder, y.time, y.side, y.entry, y.stop)), "抜けの足も同じ", sorted(zip(z.time, z.break_time)) == sorted(zip(y.time, y.break_t)))


if __name__ == "__main__":
    main()
