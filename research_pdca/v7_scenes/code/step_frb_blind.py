#!/usr/bin/env python3
# 実験。観測専用 / 売買未使用。手順FRB(2 回目): 抜けの始まり・確かめた足・K24・K28・K41・K43・K27・K42 を
# draft_count/items_text_break.csv の文だけから作り直す。勝ち負けは読まない。step_fr*/fx*/check_* は開かない。
# python -B step_frb_blind.py FROM TO | --cut     出力 scratchpad/frb2/ans_FROM.csv / ans_cut.csv
# 入力(答えではない): 場面の表・線の表・三角の表、K41 の見る足に step_gb2_cols の K40_新・K40_足の時刻・K40_足の分足。
# 文に無い・2 通りに読める所の読み:
#  Y1 場面の抜けた足 = 場面の線の行(同じ線は抜けが一番新しい行)の time_utc。三角は c_break_t。
#  Y2 斜めの線の番号 = その 5 分足を含む線の足の番号。三角は 1 本前の 5 分足が閉じた時の閉じた本数。
#  Y3 「一度帯の外で終値を付けた足」は抜けの始まり以後のどれでも。戻りはその足と確かめた足の両方より後。
#  Y4 1 時間・4 時間足は 2021 年からのつなぎ(step_it_flow_blind の足)。
#  Y5 注文の山谷から除くのは、線の 2 点の時刻を含む足。場面の足は items_text_levels の「場面の足」。
# --post: 表と比べた後に足した読み(文だけの数と混ぜない)。K27 の足 = 場面の線の足(1・4 時間は 15 分)、確かめ後の三角の抜けた足 = 入る時の足。
#  Y6 抜けの始まりが無い行は 確かめ無し・K28/K24/K43/K27 まだ・K42 ×。
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; T_ = HERE / "tables"
OUT = Path("/tmp/claude-0/s/297670254253/scratchpad/frb2")
import numpy as np, pandas as pd


def _mod(name):
    sp = importlib.util.spec_from_file_location(name, HERE / f"code/{name}.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _mod("step_it_indi_blind")      # 文から作った 5 分・15 分の足、今ある斜めの線、場面の足の代表
FL = _mod("step_it_flow_blind")     # 文から作った日足・4 時間足の向きと形(K27 の上の足)
MIN = {"M5": 5, "M15": 15, "H1": 60, "H4": 240}
R = np.round


def add_bars():
    parts = []
    for y in (2022, 2023, 2024):
        d = pd.read_csv(f"{B.ROOT}/data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen"])
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); parts.append(d[(d.index >= "2022-02-11") & (d.index < "2024-02-01")])
    m = pd.concat(parts).sort_index()
    for tf in ("M5", "M15"):
        s = m.groupby(m.index.floor(f"{MIN[tf]}min")).BidOpen.first(); s.index = s.index + pd.Timedelta(minutes=MIN[tf])
        assert (s.index.values == B.BARS[tf]["t"]).all(); B.BARS[tf]["o"] = s.values
    for tf in ("H1", "H4"):
        f = FL.frames[tf]
        o, h, l, c = (np.asarray(x, float) / 1000 for x in (f.o, f.h, f.l, f.c))
        tr = h - l; tr[1:] = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])
        atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
        B.BARS[tf] = dict(t=f.close, o=o, h=h, l=l, c=c, atr=atr,
                          up=np.array([i for i in range(2, len(h) - 2) if h[i] >= h[i - 2:i + 3].max() - 1e-9]),
                          dn=np.array([i for i in range(2, len(l) - 2) if l[i] <= l[i - 2:i + 3].min() + 1e-9]))


def scene_line(g, buy):
    rows = []
    for _k, x in g.groupby(["type", "tf", "a_t", "b_t"], sort=False):
        r = x.sort_values("time_utc").iloc[-1].copy(); r["after_touch_t"] = x.after_touch_t.min(); rows.append(r)
    def key(r):
        d = B.touch_diff(r, buy)
        return ({"斜め": 0, "首": 1, "水平": 2}[B.KIND[r.type]], d is None, d or 0, B.TFR[r.tf], r.line_px, r.a_t, r.b_t)
    return sorted(rows, key=key)[0]


def n_at(tf, T):
    return int(np.searchsorted(B.BARS[tf]["t"], np.datetime64(pd.Timestamp(T)), "right"))


def n_before(tf, T):
    return int(np.searchsorted(B.BARS[tf]["t"], np.datetime64(pd.Timestamp(T)), "left"))


def top_ok(at, s):
    """上の足と同じ向き(at の時点)"""
    idx = {k: FL.frames[k].at(at) for k in ("D", "H4")}
    vd = int(FL.frames["D"].read[idx["D"]]); v4, _ = FL.read4(idx["H4"])
    fd = FL.frames["D"].shape(idx["D"])[0]; f4 = FL.frames["H4"].shape(idx["H4"])[0]
    if vd == 0 or fd == 0:
        return v4 == s and f4 != -s
    return vd != -s and fd != -s and v4 != -s and f4 != -s and (vd == s or v4 == s)


def pat(b, q, sg, v=None, w=None):
    """足 q の型の名前。v・w を渡すと K24(帯の条件つき)、無ければ K41"""
    o, h, l, c, atr = b["o"], b["h"], b["l"], b["c"], b["atr"][q]
    body = R(abs(c[q] - o[q]), 3); col = R(sg * (c[q] - o[q]), 3) > 0
    low = R(min(o[q], c[q]) - l[q], 3); up = R(h[q] - max(o[q], c[q]), 3)
    wick, other = (low, up) if sg > 0 else (up, low)
    po, pc = o[q - 1], c[q - 1]; pbody = R(abs(pc - po), 3)
    names = []
    touch = band = True
    if v is not None:
        d = sg * (c[q] - v); touch = l[q] <= v + w + 1e-9 and h[q] >= v - w - 1e-9; band = d > w + 1e-9
        tip = l[q] if sg > 0 else h[q]
        if sg * (tip - v) <= w + 1e-9 and band and wick > 0 and wick >= 0.5 * body - 1e-9: names.append("ひげの足")
    if touch and wick > body and wick > other: names.append("ピンバー")
    if v is None and wick > body: names.append("長いひげ")
    if col and sg * (pc - po) < -1e-9 and max(o[q], c[q]) >= max(po, pc) - 1e-9 and min(o[q], c[q]) <= min(po, pc) + 1e-9 and body > pbody and body >= 0.5 * atr - 1e-9: names.append("包み")
    if col and h[q] <= max(po, pc) + 1e-9 and l[q] >= min(po, pc) - 1e-9 and (v is None or (touch and band)): names.append("はらみ")
    if col and body >= 2 * atr - 1e-9: names.append("大")
    return names


def one(r, info, k40):
    sid, form, sg = r.id, r.形, 1 if r.向き == "買い" else -1
    T = pd.Timestamp(r.入る時刻_utc)
    m5 = B.BARS["M5"]; o, h, l, c, t5 = m5["o"], m5["h"], m5["l"], m5["c"], m5["t"]
    n = n_at("M5", T)
    kind, tf, foot = info["kind"], info["tf"], info["foot"]
    atr_tf = "M5" if kind == "水平" else tf
    A = float(B.BARS[atr_tf]["atr"][n_at(atr_tf, T) - 1]); w = max(0.25 * A, 0.01)
    j0 = n_before("M5", info["brk"])
    if kind == "水平":
        L0 = n_at("M5", info["a_t"])
    else:
        L0 = n_at("M5", pd.Timestamp(info["b_t"]) - pd.Timedelta(minutes=MIN[tf]))
    L0 = min(L0, j0)
    j = np.arange(L0, n)
    if kind == "斜め":
        tt = B.BARS[tf]["t"]; a = n_before(tf, info["a_t"]); b = n_before(tf, info["b_t"])
        k = (info["b_px"] - info["a_px"]) / (b - a)
        m = np.searchsorted(tt, t5[j - 1], "right") if info["tri"] else np.searchsorted(tt, t5[j], "left")
        v = info["a_px"] + k * (m - a)
    else:
        v = np.full(len(j), info["px"])
    d = sg * (c[j] - v)
    out = dict(id=sid, 形=form, 線=kind, 足=tf, 場面の足=foot, 帯pips=round(100 * w, 2), 始まり="", 確かめ="", 戻り回数=0, 深さ="", 上の足="", K27_4="")
    deep = np.flatnonzero(d[:j0 - L0 + 1] < -w - 1e-9)
    after = deep[-1] + 1 if len(deep) else 0
    outs = np.flatnonzero(d[after:] > 1e-9)
    start = int(after + outs[0]) if len(outs) else None
    conf = None
    if start is not None:
        out["始まり"] = str(t5[j[start]])[:16]
        for i in range(start, len(j) - 1):
            if d[i] >= 0.3 * m5["atr"][j[i]] - 1e-9 and sg * (c[j[i + 1]] - c[j[i]]) > 1e-9: conf = i + 1; break
    clusters = []
    if conf is not None:
        out["確かめ"] = str(t5[j[conf]])[:16]
        out_ = np.flatnonzero(d[start:] > w + 1e-9)
        if len(out_):
            prev = False
            for i in range(max(conf, start + int(out_[0])) + 1, len(j)):
                near = l[j[i]] <= v[i] + w + 1e-9 and h[j[i]] >= v[i] - w - 1e-9
                if near and not prev: clusters.append(i)
                prev = near
    rets = len(clusters); out["戻り回数"] = rets
    out["K28"] = "○" if conf is not None else "まだ"
    out["K42"] = "×"
    if start is not None:
        for i in range(start, len(j)):
            q = j[i]; body = sg * (c[q] - o[q]); ag = (h[q] - max(o[q], c[q])) if sg > 0 else (min(o[q], c[q]) - l[q])
            if body > 0 and body >= m5["atr"][q] - 1e-9 and ag <= abs(body) + 1e-9: out["K42"] = "○"; break
    if not rets:
        out["K24"] = out["K43"] = "まだ"
    else:
        out["K24"] = "○" if any(pat(m5, j[i], sg, v[i], w) for i in range(clusters[-1], len(j))) else "×"
        first = clusters[0]
        seg = j[start:first] if first > start else j[start:start + 1]
        top = h[seg].max() if sg > 0 else l[seg].min()
        end = len(j) - 1
        for i in range(first + 1, len(j)):
            if sg * (c[j[i]] - (h if sg > 0 else l)[j[i] - 1]) > 1e-9: end = i; break
        rng = j[first:end + 1]
        bot = l[rng].min() if sg > 0 else h[rng].max()
        fa = B.BARS[foot]["atr"][n_at(foot, t5[j[end]]) - 1]
        dep = round(float(sg * (top - bot) / fa), 2); out["深さ"] = dep
        out["K43"] = "○" if rets <= 2 and 0.3 <= dep <= 1.0 else "×"
    if start is None:
        out["K27"] = "まだ"
    else:
        foot27 = B.m15(tf) if "--post" in sys.argv and form == "e2" else foot
        F_ = B.BARS[foot27]; ref = n_before(foot27, t5[j[start]])
        a1, a0 = slice(ref - 10, ref), slice(ref - 20, ref - 10)
        ratio = round(float((F_["h"][a1].max() - F_["l"][a1].min()) / (F_["h"][a0].max() - F_["l"][a0].min())), 3)
        step = F_["l"][a1].min() > F_["l"][a0].min() + 1e-9 if sg > 0 else F_["h"][a1].max() < F_["h"][a0].max() - 1e-9
        P = F_["up" if sg > 0 else "dn"]; P = P[(P >= ref - 100) & (P <= ref - 3)]
        own = {n_before(foot27, info[x]) for x in ("a_t", "b_t")}
        P = np.array([p for p in P if p not in own], int)
        px = (F_["h"] if sg > 0 else F_["l"])[P]
        orders = bool((np.abs(px - v[start]) <= 0.5 * A + 1e-9).any())
        top_ = top_ok(pd.Timestamp(t5[j[start]]), sg)
        out["上の足"] = "○" if top_ else "×"
        out["K27_4"] = f"比={ratio} 切上={int(step)} 注文={int(orders)} 上={int(top_)}"
        out["K27"] = "○" if ratio < 1 and step and orders and top_ else "×"
    # K41
    k40_ans, k40_t, k40_tf = k40
    if k40_ans == "○":
        b_ = B.BARS["M15" if "15" in k40_tf else "M5"]; qs = [(b_, n_at("M15" if "15" in k40_tf else "M5", k40_t) - 1)]; how = "K40"
    elif out["K24"] == "○":
        qs = [(m5, j[i]) for i in range(clusters[-1], len(j))]; how = "K24"
    else:
        qs = [(m5, n - 1)]; how = "直前"
    out["K41"] = "○" if any(pat(b_, q, sg) for b_, q in qs) else "×"
    out["K41_見た"] = how
    return out


def main():
    cut = "--cut" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    add_bars()
    sc = B.load_scenes()
    lines = B.load_lines()
    tri = pd.read_csv(T_ / "step_bl_tri.csv.gz", comment="#").set_index("id")
    gb = pd.read_csv(T_ / "step_gb2_cols.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "K40_新", "K40_足の時刻", "K40_足の分足"]).set_index("id")
    rows = list(sc.itertuples(index=False))
    if cut: rows = [rows[k] for k in np.sort(np.random.RandomState(9).choice(len(rows), 20, replace=False))]
    else: rows = rows[int(sys.argv[1]):int(sys.argv[2])]
    full = {tf: dict(v) for tf, v in B.BARS.items()}
    out = []
    for r in rows:
        buy = r.向き == "買い"; T = pd.Timestamp(r.入る時刻_utc)
        if cut:                                                 # 入る時刻より後の足を消す(上の足の向きは切らない)
            for tf in list(B.BARS):
                n = int(np.searchsorted(full[tf]["t"], np.datetime64(T), "right"))
                B.BARS[tf] = {k: (v if k in ("up", "dn") else v[:n]) for k, v in full[tf].items()}
                for k in ("up", "dn"): B.BARS[tf][k] = full[tf][k][full[tf][k] <= n - 3]
            B._cache.clear()
        if r.形 == "e2":
            g = lines[r.id]
            x = scene_line(g, buy); kind = B.KIND[x.type]
            rep, _ = B.representative(g, pd.Timestamp(g.after_back_t.iloc[0]), buy)
            info = dict(kind=kind, tf=x.tf, a_t=x.a_t, b_t=x.b_t, a_px=float(x.a_px), b_px=float(x.b_px), px=float(x.line_px), brk=x.time_utc, tri=False, foot=B.m15(rep.tf))
        else:
            y = tri.loc[r.id.replace("_cf", "")]; tag = "upper" if buy else "lower"
            info = dict(kind="斜め", tf=y.tf, a_t=y[f"{tag}_a_t"], b_t=y[f"{tag}_b_t"], a_px=float(y[f"{tag}_a_px"]), b_px=float(y[f"{tag}_b_px"]), px=None, brk=(r.入る時刻_utc if "--post" in sys.argv and r.形 == "c_cf" else y.c_break_t), tri=True, foot=y.tf)
        k = gb.loc[r.id]
        out.append(one(r, info, (k["K40_新"], k["K40_足の時刻"], k["K40_足の分足"])))
    o = pd.DataFrame(out)
    o.to_csv(OUT / (("post_" if "--post" in sys.argv else "") + ("ans_cut.csv" if cut else f"ans_{int(sys.argv[1]):05d}.csv")), index=False)
    print(len(o), {k: o[k].value_counts().to_dict() for k in ("K28", "K42", "K27", "K24", "K43", "K41")})


if __name__ == "__main__":
    main()
