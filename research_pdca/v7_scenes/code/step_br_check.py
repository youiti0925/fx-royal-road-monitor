"""実験。観測専用 / READY通知不可 / 売買未使用。手順BR: K06・K40・K42・K44 を 1分足と場面の表から別に作り直す(決まりは notes/step_br.md)。
他の作りの判定の関数は呼ばない。勝ち負けは計算しない。python -B step_br_check.py build / compare"""
import gzip
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; DATA = HERE.parents[1] / "data/ohlc"
END = "2024-02-01"          # 期間は 2024-01-31 を含む
ATRN, WING = 14, 2
LOOK = dict(H1=200, H4=200, D=250)
OK, NG, UNK = "○", "×", "分からない"


def read_csv(p):
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


def minutes():
    files = [DATA / f"fxcm_m1_old/USDJPY_m1_{y}.csv.gz" for y in (2019, 2020, 2021)] + [DATA / f"fxcm_m1/USDJPY_m1_{y}.csv.gz" for y in (2022, 2023, 2024)] + [DATA / "fxcm_m1_gapfill/USDJPY_2023_week27.csv.gz"]
    X = pd.concat([pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"]) for f in files if f.exists()])
    X["t"] = pd.to_datetime(X.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    return X[X.t < END].drop_duplicates("t").sort_values("t").rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["t", "o", "h", "l", "c"]]


def bars(m, tf):
    """-> dict(end, o, h, l, c, atr)。end = その足の終わり(その時刻以後なら閉じた足)。"""
    if tf in ("M5", "M15", "H1"):
        w = pd.Timedelta(dict(M5="5min", M15="15min", H1="1h")[tf]); key = m.t.dt.floor(w); end = None
    else:
        ny = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
        key = ny.dt.floor("D") if tf == "D" else ny.dt.floor("4h")
    g = m.groupby(key.values, sort=True); B = pd.DataFrame(dict(o=g.o.first(), h=g.h.max(), l=g.l.min(), c=g.c.last()))
    if tf in ("M5", "M15", "H1"): end = (B.index + w).values
    else:
        span = pd.Timedelta("1D" if tf == "D" else "4h")
        end = ((B.index + span - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)).values
    pc = B.c.shift(); tr = pd.concat([B.h - B.l, (B.h - pc).abs(), (B.l - pc).abs()], axis=1).max(axis=1)
    return dict(end=end.astype("datetime64[ns]"), atr=tr.rolling(ATRN).mean().values, **{k: B[k].values for k in "ohlc"})


def n_at(b, T):
    return int(np.searchsorted(b["end"], T, "right"))


def swings(b):
    """左右 WING 本の山谷 -> [(番号, 値段)]"""
    out = []
    for x, sg in ((b["h"], 1), (b["l"], -1)):
        y = sg * x; s = pd.Series(y)
        left = s.rolling(WING).max().shift(1).values; right = s[::-1].rolling(WING).max().shift(1).values[::-1]
        out += [(int(i), float(x[i])) for i in np.flatnonzero((y > left) & (y >= right))]
    out.sort(); return np.array([i for i, _ in out]), np.array([p for _, p in out])


def reversal(b, i, sg):
    """番号 i の足が入る向き sg の反転の足なら名前、違えば空。"""
    o, h, l, c = (b[k][i] for k in "ohlc"); po, pc = b["o"][i - 1], b["c"][i - 1]; atr = b["atr"][i - 1]
    body = abs(c - o); up_w = h - max(o, c); lo_w = min(o, c) - l; with_w, other = (lo_w, up_w) if sg > 0 else (up_w, lo_w)
    names = []
    if with_w >= 2 * body and with_w > other and with_w > 0: names.append("ピンバー/ひげ")
    same, prev_opp = sg * (c - o) > 0, sg * (pc - po) < 0
    if same and prev_opp and sg * (o - pc) <= 1e-9 and sg * (c - po) >= -1e-9: names.append("包み足")
    if same and prev_opp and abs(pc - po) >= atr and max(o, c) <= max(po, pc) and min(o, c) >= min(po, pc): names.append("はらみ足")
    if same and body >= atr: names.append("大陽線" if sg > 0 else "大陰線")
    return "・".join(names)


def pick(L, r):
    """行の線: 同じ線の番号が複数の場面にある時は、返した時刻(after_back_t)が行の時刻の場面。無ければ最初。"""
    got = [L[(s, r.rep_line_id)] for s in r.scene_ids.split() if (s, r.rep_line_id) in L]
    return next((g for g in got if g.after_back_t == r.time_utc), got[0] if got else None), sum(g.after_back_t == r.time_utc for g in got)


def scene_rows():
    """9,585行と、行の代表の線(場面の表から)。"""
    ids = read_csv(TAB / "step_bm_items.csv.gz")[["id", "period", "time_utc", "side", "tf"]]
    out = []
    for p in ("halfyear", "2y_extra"):
        a = read_csv(TAB / f"items45_{p}.csv.gz")[["id", "rep_line_id", "rep_type", "scene_ids"]]
        L = read_csv(TAB / f"scene_lines_{p}.csv")[["id", "time_utc", "side", "line_id", "type", "line_px", "tf", "after_back_t"]]
        L = {(r.id, r.line_id): r for r in L.itertuples(index=False)}
        q = ids[ids.period == p].merge(a, on="id", how="left")
        for r in q.itertuples(index=False):
            ln = pick(L, r)[0]
            out.append(dict(id=r.id, period=p, time_utc=r.time_utc, side=r.side, tf=r.tf, rep_type=r.rep_type, line_px="" if ln is None else float(ln.line_px), line_tf="" if ln is None else ln.tf, line_matched="" if ln is None else int(ln.after_back_t == r.time_utc)))
    return out


def build():
    m = minutes(); B = {tf: bars(m, tf) for tf in ("M5", "M15", "H1", "H4", "D")}
    S = {tf: swings(B[tf]) for tf in ("H1", "H4", "D")}; rows = []
    for r in scene_rows():
        T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1; o = dict(r)
        n = {tf: n_at(B[tf], T) for tf in B}
        # K06
        h1 = B["H1"]; a = int(np.searchsorted(h1["end"], T - np.timedelta64(24, "h"), "right")); b = n["H1"]
        atr = h1["atr"][a - 1:b - 1]; move = h1["c"][a:b] - h1["o"][a:b]
        fall1 = bool((-move >= 3 * atr).any()); rise1 = bool((move >= 3 * atr).any())
        now = B["M5"]["c"][n["M5"] - 1]; datr = B["D"]["atr"][n["D"] - 1]
        fall2 = bool(b > a and h1["h"][a:b].max() - now >= 3 * datr); rise2 = bool(b > a and now - h1["l"][a:b].min() >= 3 * datr)
        o.update(br_K06=NG if sg > 0 and fall1 else OK, br_K06_day=NG if sg > 0 and fall2 else OK, br_K06_sell_after_rise=NG if sg < 0 and rise1 else OK)
        # K40
        levels = []
        for tf in ("H1", "H4", "D"):
            idx, px = S[tf]; keep = (idx >= n[tf] - LOOK[tf]) & (idx <= n[tf] - 1 - WING); levels += list(px[keep])
        levels = np.array(levels); w = .25 * B["M15"]["atr"][n["M15"] - 1]
        hit = hit_line = ""
        for tf in ("M5", "M15"):
            b_ = B[tf]
            for i in range(n[tf] - 1, n[tf] - 4, -1):
                name = reversal(b_, i, sg)
                if not name: continue
                tip = b_["l"][i] if sg > 0 else b_["h"][i]; label = f"{tf} {str(b_['end'][i])[:16]} {name}"
                near = levels[np.abs(levels - tip) <= w + 1e-9]
                if len(near) and not hit: hit = f"{label} 帯{near[np.argmin(np.abs(near - tip))]:.3f}"
                if r["line_px"] != "" and abs(r["line_px"] - tip) <= w + 1e-9 and not hit_line: hit_line = f"{label} 行の線{r['line_px']:.3f}"
        o.update(br_K40=OK if hit else NG, br_K40_candle=hit, br_K40_with_line=OK if hit or hit_line else NG, br_K40_line_only=OK if hit_line else NG)
        # K42
        b5 = B["M5"]

        def k42(i, mult):
            op, h, l, c = (b5[k][i] for k in "ohlc"); body = sg * (c - op); against = h - max(op, c) if sg > 0 else min(op, c) - l
            return bool(body >= mult * b5["atr"][i - 1] - 1e-9 and against < abs(c - op))
        i = n["M5"] - 1; op, h, l, c = (b5[k][i] for k in "ohlc")
        o.update(br_K42=OK if k42(i, 1) else NG, br_K42_last3=OK if any(k42(j, 1) for j in (i, i - 1, i - 2)) else NG, br_K42_2atr=OK if k42(i, 2) else NG,
                 br_K42_body_atr=round(float(sg * (c - op) / b5["atr"][i - 1]), 2), br_K42_candle=str(b5["end"][i])[:16])
        # K44
        o["br_K44"] = UNK if r["line_px"] == "" else OK if sg * (now - r["line_px"]) > 0 else UNK
        o["br_K44_dist_pips"] = "" if r["line_px"] == "" else round(float(100 * sg * (now - r["line_px"])), 1)
        rows.append(o)
    X = pd.DataFrame(rows)
    (TAB / "step_br_check.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BR 別の目の作り直し。決まり ../notes/step_br.md。br_ の列が作業役の答え。\n" + X.to_csv(index=False)).encode(), mtime=0))
    print(len(X))
    for k in [c for c in X.columns if c.startswith("br_K") and X[c].nunique() < 5]: print(k, X[k].value_counts().to_dict())


def current():
    rd = lambda p, cols: read_csv(TAB / p)[cols]
    X = read_csv(TAB / "step_br_check.csv.gz"); X = X[[c for c in X.columns if not c.startswith(("cur_", "class_"))]]
    X = X.merge(rd("step_bf2_table.csv.gz", ["id", "K06_now"]), on="id", how="left")
    X = X.merge(rd("step_bi_table.csv.gz", ["id", "k40_up_b", "k42_from_break_1atr"]), on="id", how="left")
    be = pd.concat([rd(f"step_be_{p}.csv.gz", ["id", "K44"]) for p in ("halfyear", "2y_extra")])
    return X.merge(be, on="id", how="left")


PAIRS = (("K06", "K06_now", ("br_K06", "br_K06_day")), ("K40", "k40_up_b", ("br_K40", "br_K40_with_line", "br_K40_line_only")),
         ("K42", "k42_from_break_1atr", ("br_K42", "br_K42_last3", "br_K42_2atr")), ("K44", "K44", ("br_K44",)))


def compare():
    X = current(); assert len(X) == 9585
    for k, cur, mine in PAIRS:
        print("==", k, "今の表", X[cur].value_counts().to_dict())
        for c in mine:
            print("  ", c, "違い", int((X[c] != X[cur]).sum()), {f"今{a}/別{b}": int(v) for (a, b), v in X[X[c] != X[cur]].groupby([cur, c]).size().items()})




# ---------------- ここから下は、作り手のコードを読んだ後に足した(違いの分類用)。作り手の関数は呼ばず、読んだ決まりを自分の足で作り直す ----------------
def wilder(b):
    pc = pd.Series(b["c"]).shift(); h, l = pd.Series(b["h"]), pd.Series(b["l"])
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / ATRN, adjust=False, min_periods=ATRN).mean().values


def diagnose():
    m = minutes(); B = {tf: bars(m, tf) for tf in ("M5", "H1", "H4")}
    for tf in B: B[tf]["w"] = wilder(B[tf])
    st = {}
    for p in ("halfyear", "2y_extra"):
        L = read_csv(TAB / f"scene_lines_{p}.csv")[["id", "time_utc", "line_id", "after_back_t"]]
        a = read_csv(TAB / f"items45_{p}.csv.gz")[["id", "time_utc", "rep_line_id", "scene_ids"]]
        L = {(r.id, r.line_id): r for r in L.itertuples(index=False)}
        for r in a.itertuples(index=False):
            g = pick(L, r)[0]; st[r.id] = "" if g is None else g.time_utc
    X = read_csv(TAB / "step_br_check.csv.gz"); rows = []
    h1, h4, b5 = B["H1"], B["H4"], B["M5"]
    for r in X.itertuples(index=False):
        T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; o = dict(id=r.id)
        n = n_at(h1, T); last = h1["end"][n - 1]; a = int(np.searchsorted(h1["end"], last - np.timedelta64(24, "h"), "right"))
        A = h4["w"][n_at(h4, last - np.timedelta64(24, "h")) - 1]
        hh, ll = h1["h"][a:n], h1["l"][a:n]
        df = np.maximum.accumulate(hh) - ll; ri = hh - np.minimum.accumulate(ll)
        fall, rise = float(df.max()), float(ri.max()); jf, jr = int(df.argmax()), int(ri.argmax())
        state = "なし" if max(fall, rise) < 3 * A else "急落" if fall >= rise else "急騰"
        i_f, i_r = int(hh[:jf + 1].argmax()), int(ll[:jr + 1].argmin())
        if state != "なし" and jf == i_f == i_r == jr: state = "急落" if h1["c"][a + jf] < h1["o"][a + jf] else "急騰"
        o.update(br_K06_theirrule=NG if sg > 0 and state == "急落" else OK, br_fall_atr=round(fall / A, 2), br_rise_atr=round(rise / A, 2),
                 br_K06_fall_after_rise=int(sg > 0 and state == "急騰" and fall >= 3 * A and jf > jr))
        t0 = st.get(r.id, "")
        if t0:
            i0, i1 = n_at(b5, np.datetime64(t0, "ns")) - 1, n_at(b5, T)
            got = []
            for name, atr in (("w", b5["w"]), ("s", b5["atr"])):
                ok = False
                for i in range(i0, i1):
                    op, h, l, c = (b5[k][i] for k in "ohlc"); body = sg * (c - op); against = h - max(op, c) if sg > 0 else min(op, c) - l
                    if body > 0 and body >= atr[i] - 1e-9 and not against > body + 1e-12: ok = True; break
                got.append(OK if ok else NG)
            o.update(br_K42_theirrule=got[0], br_K42_theirrule_sma=got[1], br_scene_t=t0, br_K42_bars=i1 - i0)
            close0 = b5["c"][i0]; o["br_K44_at_break"] = UNK if r.line_px == "" else OK if sg * (close0 - float(r.line_px)) > 0 else UNK
        rows.append(o)
    Y = pd.DataFrame(rows); X = X.drop(columns=[c for c in Y.columns if c != "id" and c in X.columns]).merge(Y, on="id", how="left").fillna("")
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BR 別の目の作り直し。決まり ../notes/step_br.md。br_ の列が作業役の答え(_theirrule は作り手の決まりを読んだ後の作り直し)。\n"
    (TAB / "step_br_check.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    C = current()
    # 今の答え(cur_)と違いの分類(class_)を表に足す。ア=作業役の決まりの読み違い イ=今の表の間違い ウ=資料に数字や定義が無くどちらも言える
    def cls(k, cur, mine, fn):
        C["cur_" + k] = C[cur]; C["class_" + k] = [("" if a == b else fn(r)) for a, b, r in zip(C[cur], C[mine], C.itertuples(index=False))]
    cls("K06", "K06_now", "br_K06", lambda r: "イ" if str(r.br_K06_fall_after_rise) in ("1", "1.0") else "ウ")
    cls("K40", "k40_up_b", "br_K40", lambda r: "ウ")
    cls("K42", "k42_from_break_1atr", "br_K42", lambda r: "ウ")
    cls("K44", "K44", "br_K44", lambda r: "ア")
    keep = [c for c in C.columns if c not in ("K06_now", "k40_up_b", "k42_from_break_1atr", "K44")]
    (TAB / "step_br_check.csv.gz").write_bytes(gzip.compress((head + C[keep].to_csv(index=False)).encode(), mtime=0))
    summ = [dict(item=k, cls=v, rows=int(n)) for k in ("K06", "K40", "K42", "K44") for v, n in C["class_" + k].replace("", "同じ").value_counts().items()]
    pd.DataFrame(summ).to_csv(TAB / "step_br_classes.csv", index=False); print(pd.DataFrame(summ).to_string(index=False))
    for mine, cur in (("br_K06_theirrule", "K06_now"), ("br_K42_theirrule", "k42_from_break_1atr"), ("br_K42_theirrule_sma", "k42_from_break_1atr")):
        q = C[C[mine] != C[cur]]; print(mine, "と", cur, "違い", len(q), {f"今{a}/別{b}": int(v) for (a, b), v in q.groupby([cur, mine]).size().items()})
    print("K06: 買い・急騰の判定だが、後から来た下げが ATR×3 以上", int(C.br_K06_fall_after_rise.astype(float).sum()))
    print("K44 分からない行のうち、抜けの時刻では線の正しい側", int(((C.br_K44 == UNK) & (C.br_K44_at_break == OK)).sum()), "抜けの時刻でも逆/線なし", int(((C.br_K44 == UNK) & (C.br_K44_at_break != OK)).sum()))
    print("scene_t なし", int((C.br_scene_t == "").sum()), "K42 見る本数 中央値", pd.to_numeric(C.br_K42_bars, errors="coerce").median())


if __name__ == "__main__":
    {"build": build, "compare": compare, "diagnose": diagnose}[sys.argv[1]]()
