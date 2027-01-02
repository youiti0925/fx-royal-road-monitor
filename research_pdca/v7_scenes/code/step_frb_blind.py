#!/usr/bin/env python3
# 実験。観測専用 / 売買未使用。手順FRB: 抜けの始まり・K28・戻り・K43・K24・K42・K27・K41 を文だけから作り直す。勝ち負けは読まない。
# 読んだ文: TWO_RULES 7・8・9・33・36・39、CORE K20 K24 K27 K28 K41 K42 K43、PREREG_clean の線の場面の節、FIX_HISTORY 309〜311・330〜345。
# step_fr5*/fr6*/fx* と check_*_by_designer は開いていない。文に無い所は下の「仮」(R1〜R8)。
# python -B step_frb_blind.py [--cut 20]   出力 scratchpad/frb/answers.csv(文だけの答え)
# --from-table: 表と照らした後の切り分け用。抜けの始まりと帯の幅だけ表 step_fr5_brk の値を使う(answers_tab.csv)。
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; T_ = HERE / "tables"
OUT = Path("/tmp/claude-0/s/297670254253/scratchpad/frb")
import numpy as np, pandas as pd

sp = importlib.util.spec_from_file_location("indi", HERE / "code/step_it_indi_blind.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)   # 文から作った足・場面の行の読み


def add_open(cut=None):
    """始値の列を足す(B.BARS は高値・安値・終値だけ)。cut = この時刻より後の足を消す。"""
    parts = []
    for y in (2022, 2023, 2024):
        d = pd.read_csv(f"{B.ROOT}/data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen"])
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); parts.append(d[(d.index >= "2022-02-11") & (d.index < "2024-02-01")])
    m = pd.concat(parts).sort_index()
    for tf, mins in (("M5", 5), ("M15", 15)):
        s = m.groupby(m.index.floor(f"{mins}min")).BidOpen.first(); s.index = s.index + pd.Timedelta(minutes=mins)
        assert (s.index.values == B.BARS[tf]["t"]).all(); B.BARS[tf]["o"] = s.values


def scene_line(g, buy):
    """PREREG 19: 斜め → 首 → 水平。同じ種類は 触れた足と線の差 → 4時間・1時間・15分・5分 → 値段 → a・b の時刻。"""
    rows = []
    for _k, x in g.groupby(["type", "tf", "a_t", "b_t"], sort=False):
        r = x.sort_values("time_utc").iloc[-1].copy(); r["after_touch_t"] = x.after_touch_t.min(); rows.append(r)
    def key(r):
        d = B.touch_diff(r, buy)
        return ({"斜め": 0, "首": 1, "水平": 2}[B.KIND[r.type]], d is None, d or 0, B.TFR[r.tf], r.line_px, r.a_t, r.b_t)
    return sorted(rows, key=key)[0]


def index_of(tf, t):
    return int(np.searchsorted(B.BARS[tf]["t"], np.datetime64(pd.Timestamp(t))))


def make_line(kind, tf, a_t, a_px, b_t, b_px, px):
    """-> (5分足の番号 j の線の値の配列を返す関数, 読み始めの 5 分足の番号, ATR の足)"""
    t5 = B.BARS["M5"]["t"]
    if kind == "斜め":
        a, b = index_of(tf, a_t), index_of(tf, b_t); k = (b_px - a_px) / (b - a); tt = B.BARS[tf]["t"]
        val = lambda j: a_px + k * (np.searchsorted(tt, t5[j - 1], "right") - a)
        atr_tf = tf
    else:
        val = lambda j: np.full(len(j), px)
        atr_tf = tf if kind == "首" and tf in B.BARS else "M5"
    start = int(np.searchsorted(t5, np.datetime64(pd.Timestamp(b_t)), "right"))
    return val, start, atr_tf


def atr_at(atr_tf, j):
    t5 = B.BARS["M5"]["t"]
    if atr_tf == "M5": return B.BARS["M5"]["atr"][j]
    return B.BARS[atr_tf]["atr"][np.searchsorted(B.BARS[atr_tf]["t"], t5[j], "right") - 1]


def candle(o, h, l, c, i, sg, atr):
    """決め 36 の一覧。仮 R1: ピンバー=片側のひげ>実体(入る向きの逆側=支える側)。R2: 大陽線/大陰線=体 ≥ ATR×2。"""
    body = abs(c[i] - o[i]); col = sg * (c[i] - o[i]) > 0
    wick = (min(o[i], c[i]) - l[i]) if sg > 0 else (h[i] - max(o[i], c[i]))
    names = []
    if wick > body + 1e-9: names.append("ひげ")
    if col and sg * (c[i] - o[i - 1]) >= -1e-9 and sg * (o[i] - c[i - 1]) <= 1e-9 and body > abs(c[i - 1] - o[i - 1]): names.append("包み")
    if col and max(o[i], c[i]) <= max(o[i - 1], c[i - 1]) + 1e-9 and min(o[i], c[i]) >= min(o[i - 1], c[i - 1]) - 1e-9: names.append("はらみ")
    if col and body >= 2 * atr: names.append("大")
    return names


def one(r, line_info, flow_k08, given=None):
    sid, form, sg = r.id, r.形, 1 if r.向き == "買い" else -1
    T = pd.Timestamp(r.入る時刻_utc)
    kind, tf, val, lo, atr_tf = line_info
    m5 = B.BARS["M5"]; o, h, l, c = m5["o"], m5["h"], m5["l"], m5["c"]
    n = B.nclosed("M5", T); lo = max(lo, n - 600, 2); j = np.arange(lo, n)
    if given is not None:
        j = np.arange(B.nclosed("M5", pd.Timestamp(given[0])) - 1, n)
    out = dict(id=sid, 形=form, 線=kind, 足=tf, 始まり="", 確かめ="", 戻り回数=0, 深さATR="")
    if len(j) == 0:
        out.update(K28="まだ", K42="まだ", K27="まだ", K24="まだ", K43="対象外" if form == "c" else "まだ", K41="×"); return out
    v = val(j); d = sg * (c[j] - v)
    atr5 = m5["atr"][j]; atr_line = np.array([atr_at(atr_tf, x) for x in j])
    w = np.maximum(0.25 * atr_line, 0.01)                      # 決め 8
    deep = np.flatnonzero(d < -w - 1e-9)
    after = deep[-1] + 1 if len(deep) else 0
    outs = np.flatnonzero(d[after:] > 1e-9)
    start = after + outs[0] if len(outs) else None              # 決め 7
    if given is not None:
        start = 0; w = np.full(len(j), given[1])
    conf = None
    if start is not None:
        out["始まり"] = str(m5["t"][j[start]])[:16]
        i = start
        while i + 1 < len(j):                                   # PREREG 15・決め 39: 0.3ATR 以上外 → 次の足がさらに外
            if d[i] >= 0.3 * atr5[i] - 1e-9 and d[i + 1] > d[i] + 1e-9: conf = i + 1; break
            i += 1
    rets, ret_idx = 0, []
    if conf is not None:
        out["確かめ"] = str(m5["t"][j[conf]])[:16]
        prev = False
        for i in range(conf + 1, len(j)):
            ext = l[j[i]] if sg > 0 else h[j[i]]
            near = sg * (ext - v[i]) <= w[i] + 1e-9            # 決め 9: K24 と同じ帯
            if near and not prev: rets += 1; ret_idx.append(i)
            prev = near
    out["戻り回数"] = rets
    out["K28"] = "○" if conf is not None else "まだ"
    # K42: 始まりから入る前までに、入る向きの体 ≥ ATR×1.0 で逆側のひげが体以下の足(仮 R3)
    if start is None: out["K42"] = "まだ"
    else:
        good = False
        for i in range(start, len(j)):
            q = j[i]; body = sg * (c[q] - o[q]); against = (h[q] - max(o[q], c[q])) if sg > 0 else (min(o[q], c[q]) - l[q])
            if body >= atr_line[i] - 1e-9 and against <= body + 1e-9: good = True; break
        out["K42"] = "○" if good else "×"
    # K24: 確かめの後に帯へ戻り、その足以後に帯に触れて外で閉じた反転の足(仮 R4)
    if conf is None or rets == 0: out["K24"] = "まだ"
    else:
        ok = False
        for i in range(ret_idx[0], len(j)):
            q = j[i]; ext = l[q] if sg > 0 else h[q]
            touch = sg * (ext - v[i]) <= w[i] + 1e-9 or (i - 1 >= ret_idx[0] and sg * ((l[j[i - 1]] if sg > 0 else h[j[i - 1]]) - v[i - 1]) <= w[i - 1] + 1e-9)
            if touch and d[i] > 0 and candle(o, h, l, c, q, sg, atr5[i]): ok = True; break
        out["K24"] = "○" if ok else "×"
    # K43: 戻り 1〜2 回、深さ(確かめ後の一番先 − 戻りの底)0.3〜1.0ATR(仮 R5)
    if form == "c": out["K43"] = "対象外"
    elif conf is None or rets == 0: out["K43"] = "まだ"
    else:
        i = ret_idx[0]
        top = (h[j[start:i + 1]].max() if sg > 0 else l[j[start:i + 1]].min())
        bot = (l[j[i:]].min() if sg > 0 else h[j[i:]].max())
        dep = sg * (top - bot) / atr5[i]; out["深さATR"] = round(float(dep), 2)
        out["K43"] = "○" if rets <= 2 and 0.3 - 1e-9 <= dep <= 1.0 + 1e-9 else "×"
    # K27: ためる(安値切り上げ+値幅が縮む。始まりの前 10 本ずつ。仮 R6)・上の足と同じ向き(K08。仮 R7)・線の向こうに注文(向こう 1ATR 内の山/谷。仮 R8)
    if start is None: out["K27"] = "まだ"
    else:
        F = B.BARS["M5" if kind == "水平" else tf if tf in B.BARS else "M15"]
        s_end = int(np.searchsorted(F["t"], m5["t"][j[start]], "left"))
        a1, a0 = slice(s_end - 10, s_end), slice(s_end - 20, s_end - 10)
        hl = (F["l"][a1].min() > F["l"][a0].min()) if sg > 0 else (F["h"][a1].max() < F["h"][a0].max())
        narrow = np.ptp(np.r_[F["h"][a1], F["l"][a1]]) < np.ptp(np.r_[F["h"][a0], F["l"][a0]])
        P = F["up" if sg > 0 else "dn"]; P = P[(P >= s_end - 240) & (P <= s_end - 3)]
        px = (F["h"] if sg > 0 else F["l"])[P]; dist = sg * (px - v[start])
        stops = bool(((dist > 0) & (dist <= F["atr"][s_end - 1])).any())
        k08 = flow_k08.get(sid, "")
        out["K27"] = "○" if hl and narrow and stops and k08 == "○" else "×"
        out["K27_3"] = f"ためる={int(bool(hl and narrow))} 上の足={k08} 注文={int(stops)}"
    # K41: 入る直前の 5 分足が一覧のどれか(仮)
    out["K41"] = "○" if candle(o, h, l, c, n - 1, sg, m5["atr"][n - 1]) else "×"
    return out


def main():
    cut = int(sys.argv[sys.argv.index("--cut") + 1]) if "--cut" in sys.argv else 0
    OUT.mkdir(parents=True, exist_ok=True)
    add_open()
    sc = B.load_scenes()                                        # 最後の 20 は除いてある
    lines = B.load_lines()
    tri = pd.read_csv(T_ / "step_bl_tri.csv.gz", comment="#").set_index("id")
    fl = pd.read_csv(T_ / "step_it2_flow_blind.csv.gz"); k08 = dict(zip(fl[fl.項目 == "K08"].id, fl[fl.項目 == "K08"].答え))
    rows = list(sc.itertuples(index=False))
    tab = pd.read_csv(T_ / "step_fr5_brk.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id") if "--from-table" in sys.argv else None
    if cut: rows = [rows[k] for k in np.sort(np.random.RandomState(9).choice(len(rows), cut, replace=False))]
    full = {tf: dict(v) for tf, v in B.BARS.items()}
    out = []
    for r in rows:
        buy = r.向き == "買い"; T = pd.Timestamp(r.入る時刻_utc)
        if cut:                                                 # 入る時刻より後の足を消す
            for tf in B.BARS:
                n = int(np.searchsorted(full[tf]["t"], np.datetime64(T), "right"))
                B.BARS[tf] = {k: (v[v < n] if k in ("up", "dn") else v[:n]) for k, v in full[tf].items()}
                for k in ("up", "dn"): B.BARS[tf][k] = B.BARS[tf][k][B.BARS[tf][k] <= n - 3]
        if r.形 == "e2":
            x = scene_line(lines[r.id], buy)
            kind = B.KIND[x.type]
            val, lo, atr_tf = make_line(kind, x.tf, x.a_t, float(x.a_px), x.b_t, float(x.b_px), float(x.line_px))
            info = (kind, x.tf, val, lo, atr_tf)
        else:
            y = tri.loc[r.id.replace("_cf", "")]; tag = "upper" if buy else "lower"
            val, lo, atr_tf = make_line("斜め", y.tf, y[f"{tag}_a_t"], float(y[f"{tag}_a_px"]), y[f"{tag}_b_t"], float(y[f"{tag}_b_px"]), None)
            info = ("斜め", y.tf, val, lo, atr_tf)
        g = None if tab is None else (tab.at[r.id, "抜けの始まり"][:16], float(tab.at[r.id, "帯の幅_pips"]) / 100)
        out.append(one(r, info, k08, g))
    o = pd.DataFrame(out)
    o.to_csv(OUT / ("answers_tab.csv" if tab is not None else "answers_cut.csv" if cut else "answers.csv"), index=False)
    if cut:
        a = pd.read_csv(OUT / "answers.csv", dtype=str, keep_default_na=False).set_index("id")
        b = pd.read_csv(OUT / "answers_cut.csv", dtype=str, keep_default_na=False).set_index("id")
        print("後の足を消した", len(b), "行 違う行", int((a.loc[b.index, b.columns] != b).any(axis=1).sum()))
    else:
        print(len(o), {k: o[k].value_counts().to_dict() for k in ("K28", "K42", "K27", "K24", "K43", "K41")})


if __name__ == "__main__":
    main()
