"""実験。観測専用 / READY通知不可 / 売買未使用。手順BV: K24・K28・K43・K53・K54 を 1分足と場面の表の入力の列から別に作り直す(決まりは notes/step_bv.md)。
他の作りの判定の関数は呼ばない。勝ち負けは計算しない。python -B step_bv_check.py build / cut i n"""
import gzip
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; DATA = HERE.parents[1] / "data/ohlc"
END, ATRN, Z = "2024-02-01", 14, 0.25
OK, NG, NA = "○", "×", "対象外"
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BV: 別の目の答え。決め方 ../notes/step_bv.md。勝ち負けは計算していない\n"
mk = lambda v: OK if v else NG


def read_csv(p, **k):
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False, **k)


def minutes():
    files = [DATA / f"fxcm_m1_old/USDJPY_m1_{y}.csv.gz" for y in (2020, 2021)] + [DATA / f"fxcm_m1/USDJPY_m1_{y}.csv.gz" for y in (2022, 2023, 2024)] + [DATA / "fxcm_m1_gapfill/USDJPY_2023_week27.csv.gz"]
    X = pd.concat([pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"]) for f in files if f.exists()])
    X["t"] = pd.to_datetime(X.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    return X[X.t < END].drop_duplicates("t").sort_values("t").rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["t", "o", "h", "l", "c"]]


def bars(m, tf):
    if tf in ("M5", "M15", "H1"):
        w = pd.Timedelta(dict(M5="5min", M15="15min", H1="1h")[tf]); key = m.t.dt.floor(w)
    else:
        ny = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
        key = ny.dt.floor("4h")
    B = m.groupby(key.values, sort=True).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    if tf != "H4": end = (B.index + w).values
    else: end = ((B.index + pd.Timedelta("4h") - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)).values
    pc = B.c.shift(); tr = pd.concat([B.h - B.l, (B.h - pc).abs(), (B.l - pc).abs()], axis=1).max(axis=1)
    b = dict(end=end.astype("datetime64[ns]"), atr=tr.rolling(ATRN).mean().values, **{k: B[k].values for k in "ohlc"})
    for k, s in (("hi", b["h"]), ("lo", -b["l"])):            # 左右2本の山(lo は谷)
        p = np.zeros(len(s), bool)
        p[2:-2] = (s[2:-2] > s[1:-3]) & (s[2:-2] > s[:-4]) & (s[2:-2] >= s[3:-1]) & (s[2:-2] >= s[4:])
        b["p" + k] = np.flatnonzero(p)
    return b


def all_bars(m):
    return {tf: bars(m, tf) for tf in ("M5", "M15", "H1", "H4")}


def now_i(b, T):
    """T の時の線の足の番号(1本前の5分足が閉じた時の本数 = 今できている足)。"""
    return int(np.searchsorted(b["end"], T, "left"))


def n_at(b, T):
    return int(np.searchsorted(b["end"], T, "right"))


class Line:
    def __init__(self, b, a_t, a_px, b_t, b_px):
        self.b = b; self.ia, self.ib = (int(np.searchsorted(b["end"], np.datetime64(t, "ns"), "left")) for t in (a_t, b_t))
        self.a, self.z = float(a_px), float(b_px)

    def at(self, j):
        return self.a if self.ib == self.ia else self.a + (self.z - self.a) * (np.asarray(j) - self.ia) / (self.ib - self.ia)


def reversal(b, i, sg):
    o, h, l, c = (b[k][i] for k in "ohlc"); po, pc = b["o"][i - 1], b["c"][i - 1]; atr = b["atr"][i - 1]
    body = abs(c - o); uw, lw = h - max(o, c), min(o, c) - l; w, x = (lw, uw) if sg > 0 else (uw, lw)
    same, opp = sg * (c - o) > 0, sg * (pc - po) < 0
    names = []
    if w > 0 and w >= 2 * body and w > x: names.append("ひげ")
    if same and opp and sg * (o - pc) <= 1e-9 and sg * (c - po) >= -1e-9: names.append("包み足")
    if same and opp and abs(pc - po) >= atr and max(o, c) <= max(po, pc) and min(o, c) >= min(po, pc): names.append("はらみ足")
    if same and body >= atr: names.append("大きい足")
    return "・".join(names)


def k24(B, ln, tf, T, sg):
    b5, b15 = B["M5"], B["M15"]; n5, n15 = n_at(b5, T), n_at(b15, T); z = Z * b15["atr"][n15 - 1]
    idx = np.arange(n5 - 12, n5); lv = ln.at(np.searchsorted(ln.b["end"], b5["end"][idx], "left")) * np.ones(len(idx))
    hit = np.flatnonzero((b5["l"][idx] <= lv + z) & (b5["h"][idx] >= lv - z))
    now = float(ln.at(now_i(ln.b, T))); o = dict(k24_zone_lo=round(now - z, 3), k24_zone_hi=round(now + z, 3))
    o.update(k24_reach_t="", k24_sign="", k24_sign_t="")
    if len(hit):
        i = int(idx[hit[0]]); o["k24_reach_t"] = str(b5["end"][i])[:16]
        found = [(b5["end"][j], "5分 " + reversal(b5, j, sg)) for j in range(i, n5) if reversal(b5, j, sg)]
        found += [(b15["end"][j], "15分 " + reversal(b15, j, sg)) for j in range(n_at(b15, b5["end"][i] - np.timedelta64(1, "ns")), n15) if reversal(b15, j, sg)]
        if found:
            t, name = min(found); o.update(k24_sign=name, k24_sign_t=str(t)[:16])
    o["K24_bv"] = mk(o["k24_sign"] != "")
    return o


def episode(ln, T, sg, atr):
    """今の抜け -> (調べる最初の番号, 本数, 線の先への距離)。atr は線の足の番号ごとの ATR。"""
    b = ln.b; n = n_at(b, T); a = max(ln.ib + 1, n - 500, 1); j = np.arange(a, n)
    d = sg * (b["c"][a:n] - ln.at(j)); back = np.flatnonzero(d <= -0.3 * atr[a:n] + 1e-9)
    return (a if not len(back) else a + int(back[-1]) + 1), n, (lambda k: sg * (b["c"][k] - float(ln.at(k))))


def k28(B, ln, T, sg):
    b = ln.b; out = {}
    atr5 = B["M5"]["atr"][np.clip(np.searchsorted(B["M5"]["end"], b["end"], "right") - 1, 0, None)]
    for key, atr, cont in (("K28_bv", b["atr"], "color"), ("k28_alt_close", b["atr"], "beyond"), ("k28_alt_further", b["atr"], "further"), ("k28_alt_atr5", atr5, "color")):
        a, n, d = episode(ln, T, sg, atr); got = None
        for k in range(a, n - 1):
            if d(k) < 0.3 * atr[k] - 1e-9: continue
            x = d(k + 1) > 0
            if cont == "color": x = x and sg * (b["c"][k + 1] - b["o"][k + 1]) > 0
            if cont == "further": x = sg * (b["c"][k + 1] - b["c"][k]) > 0
            if x: got = k; break
        out[key] = mk(got is not None)
        if key == "K28_bv": out["k28_bar_t"] = "" if got is None else str(b["end"][got])[:16]
    return out


def break_bar(ln, T, sg):
    b = ln.b; a, n, d = episode(ln, T, sg, b["atr"])
    return next((k for k in range(a, n) if d(k) >= 0.3 * b["atr"][k] - 1e-9), None)


def k43(B, ln, T, sg):
    b, b5 = ln.b, B["M5"]; kb = break_bar(ln, T, sg)
    o = dict(k43_break_t="", k43_returns="", k43_depth_atr="", k43_bounce="", K43_bv=NG, entry_strategy_bv="breakout")
    if kb is None: return o
    atr = b["atr"][kb]; o["k43_break_t"] = str(b["end"][kb])[:16]
    a, n5 = n_at(b5, b["end"][kb]), n_at(b5, T); o["k43_returns"] = 0
    if a >= n5: return o
    lv = ln.at(np.searchsorted(b["end"], b5["end"][a:n5], "left")) * np.ones(n5 - a)
    far = (b5["l"] if sg > 0 else b5["h"])[a:n5]; touch = sg * (far - lv) <= Z * atr + 1e-9
    starts = np.flatnonzero(touch & ~np.r_[False, touch[:-1]]); o["k43_returns"] = len(starts)
    if not len(starts): return o
    first = a + int(starts[0])
    ext = max(sg * (b["h"] if sg > 0 else b["l"])[kb], float((sg * (b5["h"] if sg > 0 else b5["l"])[a:first + 1]).max()))
    depth = (ext - float((sg * far[touch]).min())) / atr
    i = a + int(starts[-1]); c, op = b5["c"][i:n5], b5["o"][i:n5]
    bounce = bool(((sg * (c - op) > 0) & (sg * (c - lv[i - a:]) > 0)).any())
    o.update(k43_depth_atr=round(float(depth), 2), k43_bounce=mk(bounce), K43_bv=mk(1 <= len(starts) <= 2 and 0.3 <= depth <= 1.0 and bounce),
             entry_strategy_bv="retest" if bounce else "breakout")
    return o


def scene_inputs():
    """9,585行の入力の列だけ(答えの列は読まない)。"""
    ids = read_csv(TAB / "step_bm_items.csv.gz", usecols=["id", "period", "time_utc", "side", "tf"])
    out = []
    for p in ("halfyear", "2y_extra"):
        a = read_csv(TAB / f"items45_{p}.csv.gz", usecols=["id", "rep_line_id", "rep_type", "scene_ids"])
        L = read_csv(TAB / f"scene_lines_{p}.csv", usecols=["id", "time_utc", "line_id", "type", "tf", "a_t", "a_px", "b_t", "b_px", "line_px", "after_back_t"])
        L = {(r.id, r.line_id): r for r in L.itertuples(index=False)}
        for r in ids[ids.period == p].merge(a, on="id", how="left").itertuples(index=False):
            got = [L[(s, r.rep_line_id)] for s in r.scene_ids.split() if (s, r.rep_line_id) in L]
            got = [g for g in got if g.type == r.rep_type] or got
            g = next((g for g in got if g.after_back_t == r.time_utc), got[0])
            out.append(dict(id=r.id, time=r.time_utc, sg=1 if r.side == "買い" else -1, type=g.type, tf=g.tf, a_t=g.a_t, a_px=g.a_px, b_t=g.b_t, b_px=g.b_px, line_px=g.line_px))
    return out


def line_of(B, r):
    """首(種類2・3)は a・b が型の山谷なので、線は場面の表の line_px の水平。ほかは a〜b。"""
    flat = r["type"] in ("2", "3")
    return Line(B[r["tf"]], r["a_t"], r["line_px"] if flat else r["a_px"], r["b_t"], r["line_px"] if flat else r["b_px"])


def scene_one(B, r):
    T = np.datetime64(r["time"], "ns"); sg = r["sg"]; ln = line_of(B, r)
    o = dict(id=r["id"], line_type=r["type"], line_tf=r["tf"], line_diff_pips=round(100 * (float(ln.at(now_i(ln.b, T))) - float(r["line_px"])), 1))
    o.update(k24(B, ln, r["tf"], T, sg))
    if r["type"] == "5":
        o.update(K28_bv=NA, K43_bv=NA, entry_strategy_bv=NA)
    else:
        o.update(k28(B, ln, T, sg)); o.update(k43(B, ln, T, sg))
    return o


def main_inputs():
    M = read_csv(TAB / "step_bp_main.csv"); R = {r["id"]: r for r in scene_inputs()}
    tri = read_csv(TAB / "step_bl_tri.csv.gz", usecols=["id", "tf", "c_side"] + [f"{s}_{k}" for s in ("upper", "lower") for k in ("a_t", "a_px", "b_t", "b_px")]).set_index("id")
    out = []
    for x in M.to_dict("records"):
        o = dict(id=x["id"], form=x["形"], kind=x["線"], sg=1 if x["side"] == "買い" else -1, time=x["入る時刻_utc"], entry=float(x["入る値段"]), stop=float(x["損切り"]))
        if x["id"] in R:
            o.update({k: R[x["id"]][k] for k in ("tf", "a_t", "a_px", "b_t", "b_px", "type", "line_px")})
        else:
            y = tri.loc[x["id"]]; s = "upper" if y.c_side == "上" else "lower"
            o.update(tf=y.tf, type="三角", line_px="", **{k: y[f"{s}_{k}"] for k in ("a_t", "a_px", "b_t", "b_px")})
        out.append(o)
    return out


def main_one(B, r):
    T = np.datetime64(r["time"], "ns"); sg = r["sg"]; stop, E = r["stop"], r["entry"]; ln = line_of(B, r)
    b, b5 = ln.b, B["M5"]; n, n5 = n_at(b, T), n_at(b5, T); lv = float(ln.at(now_i(b, T))); atr = b["atr"][n - 1]
    P = b5["plo" if sg > 0 else "phi"]; P = P[(P <= n5 - 3) & (P >= n5 - 2000)]
    px = (b5["l"] if sg > 0 else b5["h"])[P]; below = px[sg * (E - px) > 1e-9]
    dow = float(below[-1]) if len(below) else None
    beyond = lambda v: v is not None and sg * (v - stop) > 1e-9
    o = dict(id=r["id"], kind=r["kind"], line_tf=r["tf"], line_px_at_entry=round(lv, 3), dow_px="" if dow is None else round(dow, 3), out_of_line_pips=round(100 * sg * (lv - stop), 1),
             out_of_line_atr=round(float(sg * (lv - stop) / atr), 2), k53_dow=mk(beyond(dow)), k53_line=mk(beyond(lv)), k53_line05=mk(sg * (lv - stop) >= 0.5 * atr - 1e-9), shoulder_px="")
    kind = r["kind"]
    if "三尊" in kind:
        sh = float(r["b_px"])                               # b = 型の後の方の点 = 右肩
        o.update(shoulder_px=round(sh, 3), k53_need="右肩の外", K53_bv=mk(beyond(sh)))
    elif "二つの" in kind: o.update(k53_need="ダウの外", K53_bv=o["k53_dow"])
    elif kind.startswith("水平"): o.update(k53_need="線の外", K53_bv=o["k53_line"])
    else: o.update(k53_need="線から0.5ATR以上外", K53_bv=o["k53_line05"])
    hit = np.flatnonzero(np.abs(px - sg * 0.01 - stop) <= 0.0015)
    o.update(K54_bv=mk(len(hit) > 0), k54_swing_t="" if not len(hit) else str(b5["end"][P[hit[-1]]])[:16], stop_atr5=round(float(sg * (E - stop) / b5["atr"][n5 - 1]), 2))
    return o


def save(name, T):
    (TAB / name).write_bytes(gzip.compress((HEAD + T.to_csv(index=False)).encode(), mtime=0))


if __name__ == "__main__":
    m = minutes()
    if sys.argv[1] == "build":
        B = all_bars(m)
        S = pd.DataFrame([scene_one(B, r) for r in scene_inputs()]); M = pd.DataFrame([main_one(B, r) for r in main_inputs()])
        assert len(S) == 9585 and len(M) == 2483
        save("step_bv_rows.csv.gz", S); save("step_bv_main.csv.gz", M)
        for c in ("K24_bv", "K28_bv", "K43_bv", "entry_strategy_bv", "k28_alt_close", "k28_alt_further", "k28_alt_atr5"): print(c, S[c].value_counts().to_dict())
        print("線の値段のずれ>0.3pips", S[S.line_diff_pips.abs() > 0.3].line_type.value_counts().to_dict(), S.line_diff_pips.abs().quantile([.5, .99, 1]).tolist())
        for c in ("K53_bv", "K54_bv", "k53_dow", "k53_line", "k53_line05"): print(c, M[c].value_counts().to_dict())
        print(M.groupby(["k53_need", "K53_bv"]).size())
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); B = all_bars(m); S, M = scene_inputs(), main_inputs(); rs = np.random.RandomState(20270116); bad = []; k = 0
        for fn, rows, size in ((scene_one, S, 20), (main_one, M, 10)):
            for j in np.sort(rs.choice(len(rows), size, replace=False))[i::n]:
                r = rows[j]; T = pd.Timestamp(r["time"]); k += 1
                if fn(B, r) != fn(all_bars(m[(m.t < T) & (m.t > T - pd.Timedelta(days=500))]), r): bad.append(r["id"])
        print("分け", i, "確かめた", k, "違う行", len(bad), bad)
