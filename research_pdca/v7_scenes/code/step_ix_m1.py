"""実験。観測専用 / 売買未使用。手順IX: 案の列 M1〜M8・M11〜M15(主の場面、入る時刻まで)。勝ち負けは読まない・出さない。
決め IDEA_SPEC_BY_DESIGNER.csv。文に無くて読み方を決めた所(AI の読み):
 ・平均は指数と書いてある所(M7 の 5 本)だけ指数、ほかは単純平均。足は閉じた物だけ(始まり+長さ <= 入る時刻)。
 ・1分・5分・60分足は UTC の区切り。4時間足は warm の部品と同じ NY 17 時の区切り。日足は 22:00 UTC(土日のかけらは金・月へ)。
 ・M1 の 60 分足 = 1 時間足。M8 の平均足は 5 分足をデータの最初から作る。同じ値は「味方でない」(×・0)。
 ・M11: 直近の閉じた日足の ATR14 が、その前の 60 本の中で何 % か(小さい本数+同じ/2)。
 ・M12: 比べる幅 = 前の 20 営業日(1分足600本以上の日)の同じ時計の時刻で終わる 1,440 本の幅のまん中。
 ・M14 は直前 360 分(時計)の 5 分足、M15 は直前 120 分(時計)の 1 分足。M15 は後の足だけ(同じ足の中は数えない)。
 ・データの穴(step_ix_base.HOLES の 1 つだけ。IDEA_PLAN 直し 1 の 1。年末年始・クリスマスは市場の休みで分からないにしない)が計算の窓に入る行、
   直前の1分足が3分より古い行は「分からない」(ATR のならしの初めは窓に数えない)。時計で測る窓(M14 の 6 時間・M15 の 120 分)は時計の窓そのもので見る。
 ・前の版の値は M番号_前 の列に残す。
python3 -B step_ix_m1.py test [秒] / build / cut a b / mirror [秒] / stats   (2001年の作り物の試しは test の中)"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ix2/ix1721")
OUT = TAB / "step_ix_m1.csv.gz"
END = pd.Timestamp("2024-02-01")
UNK = "分からない"
_sp = importlib.util.spec_from_file_location("ix_base", CODE / "step_ix_base.py"); B = importlib.util.module_from_spec(_sp); sys.modules["ix_base"] = B; _sp.loader.exec_module(B)
MARU = ["M3", "M6", "M7", "M8"]
NUM = ["M1", "M2", "M4", "M5", "M11", "M12", "M13", "M14", "M15"]
ORDER = ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M11", "M12", "M13", "M14", "M15"]
MAT = {"M1": ["値段の側", "平均の向き", "平均", "5本前の平均", "足の時刻"], "M2": ["平均", "5本前の平均", "ATR_pips", "足の時刻"],
       "M3": ["平均", "直近の日足の終値", "足の日"], "M4": ["平均", "ATR_pips"], "M5": ["平均", "5本前の平均", "ATR_pips"],
       "M6": ["平均"], "M7": ["指数5本", "平均20本"], "M8": ["平均足始値", "平均足終値", "足の時刻"],
       "M11": ["ATR_pips", "穴をまたいでも出した値"], "M12": ["今の幅pips", "まん中の幅pips"], "M13": ["数え終わりの日", "穴をまたいでも出した値"],
       "M14": ["実体pips", "SL幅pips", "足の時刻", "本数"], "M15": ["動きpips", "SL幅pips", "初めの時刻", "後の時刻", "本数"]}
COLS = ["id", "形", "向き", "入る時刻_utc"] + [c for m in ORDER for c in [m] + [f"{m}_{x}" for x in MAT[m]] + [f"{m}_理由"]]
PREV = [f"{m}_前" for m in ORDER]


def read_m1():
    f = WORK / "m1_bid.pkl"
    if f.exists(): return pd.read_pickle(f)
    parts = []
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"], chunksize=20000):
            t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < END).values
            x = ch.loc[keep, ["BidOpen", "BidHigh", "BidLow", "BidClose"]].copy(); x["t"] = t[keep].values; parts.append(x)
            if not keep.all(): break
    x = pd.concat(parts).sort_values("t").drop_duplicates("t").reset_index(drop=True)
    assert x.t.max() < END
    WORK.mkdir(parents=True, exist_ok=True); x.to_pickle(f)
    return x


def agg(m, key, dur):
    g = m.groupby(key, sort=True).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"), first=("t", "first"))
    g["end"] = dur(g.index)
    return g.reset_index(drop=True)


def atr(x):
    pc = x.c.shift()
    tr = pd.concat([x.h - x.l, (x.h - pc).abs(), (x.l - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / 14, adjust=False).mean()


class Book:
    def __init__(self, m):
        self.m = m; self.t = m.t.values
        self.h, self.l, self.c = m.BidHigh.values, m.BidLow.values, m.BidClose.values
        f = {}
        for name, mins in (("m5", 5), ("h1", 60)):
            f[name] = agg(m, m.t.dt.floor(f"{mins}min"), lambda i, k=mins: i + pd.Timedelta(minutes=k))
        ny = m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")
        key = ny.dt.floor("4h")

        def h4end(i):
            i = pd.DatetimeIndex(i) + pd.Timedelta("4h") - pd.Timedelta("7h")
            return i.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
        sat = (key.dt.dayofweek == 5).values
        f["h4"] = agg(m[~sat], key[~sat], h4end)
        day = (m.t + pd.Timedelta("2h")).dt.normalize()
        wd = day.dt.dayofweek
        day = day + pd.to_timedelta(np.where(wd == 6, 1, np.where(wd == 5, -1, 0)), unit="D")
        f["d"] = agg(m, day, lambda i: pd.DatetimeIndex(i) + pd.Timedelta("22h"))
        f["d"]["date"] = f["d"].end - pd.Timedelta("22h")
        for name in ("h1", "h4", "d"): f[name]["atr"] = atr(f[name])
        x = f["m5"]
        x["e5"] = x.c.ewm(span=5, adjust=False).mean()
        hc = ((x.o + x.h + x.l + x.c) / 4).values; ho = np.empty(len(hc)); ho[0] = (x.o.iat[0] + x.c.iat[0]) / 2
        for i in range(1, len(hc)): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
        x["hc"], x["ho"] = hc, ho
        for name, ns in (("h1", (20, 75)), ("h4", (20,)), ("d", (20,)), ("m5", (20,))):
            for n in ns: f[name][f"ma{n}"] = f[name].c.rolling(n).mean()
        self.f = f
        self.end = {k: v.end.values for k, v in f.items()}
        mday = day.values
        u, n = np.unique(mday, return_counts=True); self.bdays = pd.DatetimeIndex(u[n >= 600])

    def n(self, name, T):
        return int(np.searchsorted(self.end[name], np.datetime64(T), "right"))


def hole(s, T):
    """s = 使う一番古い足の始まり、T = 入る時刻。決めは step_ix_base.穴にかかる。"""
    return B.穴にかかる(s, T)


def stamp(x):
    return pd.Timestamp(x).strftime("%Y-%m-%dT%H:%M")


def pips(v): return round(100 * float(v), 2)


def columns(bk, T, sg, E, SL):
    T = pd.Timestamp(T)
    o = {c: "" for c in COLS[4:]}
    for m in MARU: o[m] = UNK
    nm = int(np.searchsorted(bk.t, np.datetime64(T), "left"))        # 入る時刻より前に始まった1分足の数
    stale = nm == 0 or (T - pd.Timestamp(bk.t[nm - 1])) > pd.Timedelta("4min")

    def fail(m, why): o[m] = UNK if m in MARU else ""; o[f"{m}_理由"] = why

    if stale:
        for m in ORDER: fail(m, "直前の1分足が無い")
        return o
    f = bk.f

    def win(m, name, need, ignore_hole=False):
        x = f[name]; n = bk.n(name, T)
        if n < need: fail(m, "足が足りない"); return None
        w = x.iloc[n - need:n]
        if not ignore_hole and hole(w["first"].iat[0], T): fail(m, "データの穴をまたぐ"); return None
        return w

    w = win("M1", "h1", 25)
    if w is not None:
        now, old = w.ma20.iat[-1], w.ma20.iat[-6]; a, b = int(sg * (E - now) > 1e-9), int(sg * (now - old) > 1e-9)
        o.update({"M1": a + b, "M1_値段の側": a, "M1_平均の向き": b, "M1_平均": round(now, 5), "M1_5本前の平均": round(old, 5), "M1_足の時刻": stamp(w.end.iat[-1])})
    w = win("M2", "h4", 25)
    if w is not None:
        now, old, A = w.ma20.iat[-1], w.ma20.iat[-6], w.atr.iat[-1]
        o.update({"M2": round(sg * (now - old) / A, 4), "M2_平均": round(now, 5), "M2_5本前の平均": round(old, 5), "M2_ATR_pips": pips(A), "M2_足の時刻": stamp(w.end.iat[-1])})
    w = win("M3", "d", 20)
    if w is not None:
        now = w.ma20.iat[-1]
        o.update({"M3": "○" if sg * (E - now) > 1e-9 else "×", "M3_平均": round(now, 5), "M3_直近の日足の終値": round(w.c.iat[-1], 5), "M3_足の日": str(w.date.iat[-1].date())})
    w = win("M4", "h1", 20)
    if w is not None:
        now, A = w.ma20.iat[-1], w.atr.iat[-1]
        o.update({"M4": round(sg * (E - now) / A, 4), "M4_平均": round(now, 5), "M4_ATR_pips": pips(A)})
    w = win("M5", "h1", 80)
    if w is not None:
        now, old, A = w.ma75.iat[-1], w.ma75.iat[-6], w.atr.iat[-1]
        o.update({"M5": round(sg * (now - old) / A, 4), "M5_平均": round(now, 5), "M5_5本前の平均": round(old, 5), "M5_ATR_pips": pips(A)})
    # M6(1分足)
    if nm < 200: fail("M6", "足が足りない")
    elif hole(bk.t[nm - 200], T): fail("M6", "データの穴をまたぐ")
    else:
        now = float(bk.c[nm - 200:nm].mean()); o.update({"M6": "○" if sg * (E - now) > 1e-9 else "×", "M6_平均": round(now, 5)})
    w = win("M7", "m5", 20)
    if w is not None:
        e5, ma = w.e5.iat[-1], w.ma20.iat[-1]
        o.update({"M7": "○" if sg * (e5 - ma) > 1e-9 else "×", "M7_指数5本": round(e5, 5), "M7_平均20本": round(ma, 5)})
    w = win("M8", "m5", 1)
    if w is not None:
        ho, hc = w.ho.iat[-1], w.hc.iat[-1]
        o.update({"M8": "○" if sg * (hc - ho) > 1e-9 else "×", "M8_平均足始値": round(ho, 5), "M8_平均足終値": round(hc, 5), "M8_足の時刻": stamp(w.end.iat[-1])})
    # M11
    n = bk.n("d", T)
    if n - 61 < 13: fail("M11", "日足が足りない")
    else:
        w = f["d"].iloc[n - 61:n]; a = w.atr.values
        v = round(100 * float((a[:-1] < a[-1] - 1e-12).sum() + (np.abs(a[:-1] - a[-1]) <= 1e-12).sum() / 2) / 60, 2)
        o["M11_ATR_pips"] = pips(a[-1]); o["M11_穴をまたいでも出した値"] = v
        if hole(w["first"].iat[0], T): fail("M11", "データの穴をまたぐ")
        else: o["M11"] = v
    # M12
    today = (T + pd.Timedelta("2h")).normalize()
    if today.dayofweek == 6: today += pd.Timedelta("1D")
    if today.dayofweek == 5: today -= pd.Timedelta("1D")
    days = bk.bdays[bk.bdays < today][-20:]
    ws, first = [], None
    if len(days) == 20 and nm >= 1440:
        for d in days:
            i = int(np.searchsorted(bk.t, np.datetime64(T - (today - d)), "left"))
            if i < 1440: break
            ws.append(bk.h[i - 1440:i].max() - bk.l[i - 1440:i].min())
            first = bk.t[i - 1440] if first is None else min(first, bk.t[i - 1440])
    if len(ws) < 20: fail("M12", "前の20営業日が足りない")
    elif hole(first, T): fail("M12", "データの穴をまたぐ")
    else:
        now = bk.h[nm - 1440:nm].max() - bk.l[nm - 1440:nm].min(); med = float(np.median(ws))
        o.update({"M12": round(float(now / med), 4), "M12_今の幅pips": pips(now), "M12_まん中の幅pips": pips(med)})
    # M13
    x = f["d"].iloc[:n]
    d = sg * (x.c.values - x.ma20.values) if n else np.array([])
    i = n - 1; k = 0
    while i >= 19 and d[i] > 1e-9: i -= 1; k += 1
    if i < 19: fail("M13", "日足が足りない(続きの初めが見えない)")
    else:
        o["M13_数え終わりの日"] = str(x.date.iat[i].date()); o["M13_穴をまたいでも出した値"] = k
        if hole(x["first"].iat[i - 19], T): fail("M13", "データの穴をまたぐ")
        else: o["M13"] = k
    # M14 / M15
    risk = sg * (E - SL)
    x = f["m5"]; n5 = bk.n("m5", T)
    a = int(np.searchsorted(x["first"].values, np.datetime64(T - pd.Timedelta("6h")), "left"))
    if not risk > 1e-9: fail("M14", "SL幅が0以下"); fail("M15", "SL幅が0以下"); return o
    if n5 - a < 1: fail("M14", "足が無い")
    elif hole(T - pd.Timedelta("6h"), T): fail("M14", "データの穴をまたぐ")
    else:
        w = x.iloc[a:n5]; body = (w.c - w.o).abs().values; j = int(np.argmax(np.round(body, 6)))        # 同じ大きさなら古い方(丸めの差で変わらないように)
        o.update({"M14": round(float(body[j] / risk), 4), "M14_実体pips": pips(body[j]), "M14_SL幅pips": pips(risk), "M14_足の時刻": stamp(w.end.iat[j]), "M14_本数": len(w)})
    a = int(np.searchsorted(bk.t, np.datetime64(T - pd.Timedelta("120min")), "left"))
    if nm - a < 2: fail("M15", "足が無い")
    elif hole(T - pd.Timedelta("120min"), T): fail("M15", "データの穴をまたぐ")
    else:
        hi, lo = bk.h[a:nm], bk.l[a:nm]
        if sg > 0:    # 買い: 高値から、後の足の安値まで
            peak = np.maximum.accumulate(hi); mv = peak[:-1] - lo[1:]
        else:
            peak = np.minimum.accumulate(lo); mv = hi[1:] - peak[:-1]
        j = int(np.argmax(np.round(mv, 6))); v = max(float(mv[j]), 0.0)
        s = hi[:j + 1] if sg > 0 else lo[:j + 1]; i0 = int(np.flatnonzero(s == peak[j])[-1])
        o.update({"M15": round(v / risk, 4), "M15_動きpips": pips(v), "M15_SL幅pips": pips(risk), "M15_初めの時刻": stamp(bk.t[a + i0]), "M15_後の時刻": stamp(bk.t[a + j + 1]), "M15_本数": nm - a})
    return o


def scenes():
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return M[M["組_合わせ"] == "主"].reset_index(drop=True)


def one(bk, r):
    o = {k: r[k] for k in COLS[:4]}
    o.update(columns(bk, r["入る時刻_utc"], {"買い": 1, "売り": -1}[r["向き"]], float(r["入る値段"]), float(r["損切り"])))
    return {k: str(o[k]) for k in COLS}


def read_out():
    return pd.read_csv(OUT, comment="#", dtype=str, keep_default_na=False)


def previous():
    """前の版の値(M番号_前)。表に _前 があればそれを引き継ぐ。無ければ表の値そのもの。"""
    old = read_out().set_index("id")
    return {m: old[f"{m}_前"] if f"{m}_前" in old.columns else old[m] for m in ORDER}


def build():
    prev = previous()
    bk = Book(read_m1()); M = scenes()
    X = pd.DataFrame([one(bk, r) for r in M.to_dict("records")], columns=COLS)
    for m in ORDER: X[f"{m}_前"] = X.id.map(prev[m]).values
    head = ("# 実験。観測専用 / 売買未使用。手順IX 列M1〜M8・M11〜M15。場面と入る時刻・入る値段・SL・向き = step_dw7_main.csv.gz[組_合わせ=主, id,形,向き,入る時刻_utc,入る値段,損切り]。"
            "値段の材料 = data/ohlc/fxcm_m1/USDJPY_m1_{2022,2023,2024}.csv.gz の Bid(2024-02-01 より前)。ほかの表は使わない。作り方 code/step_ix_m1.py。"
            "穴の決め = code/step_ix_base.py(直し 1 の 1)。M番号_前 = 直す前の値。勝ち負けは無い。\n")
    import gzip
    OUT.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print(X.shape, X["形"].value_counts().to_dict())
    for m in ORDER:
        ch = X[X[m] != X[f"{m}_前"]]
        if len(ch):
            kind = [("分からない→値" if a in ("", UNK) and b not in ("", UNK) else "値→分からない" if b in ("", UNK) else "値→別の値") for a, b in zip(ch[f"{m}_前"], ch[m])]
            why = ["休みの近く" if any(B.穴にかかる(pd.Timestamp(t) - pd.Timedelta("120D"), t, (h,)) for h in (B.CLOSED[0], B.CLOSED[2], B.CLOSED[1])) else "その他" for t in ch["入る時刻_utc"]]
            print(m, "前と違う", len(ch), pd.Series(kind).value_counts().to_dict(), "入る日", ch["入る時刻_utc"].min()[:10], "〜", ch["入る時刻_utc"].max()[:10], pd.Series(why).value_counts().to_dict())


# ---------------- 鏡の試し(本物の場面。値段だけ。勝ち負けは無い)----------------
AXIS = 140.0
FLIP_PRICE = {"平均", "5本前の平均", "直近の日足の終値", "指数5本", "平均20本", "平均足始値", "平均足終値"}


def mirror_m1(m):
    d = m.copy()
    d["BidOpen"], d["BidClose"] = 2 * AXIS - m.BidOpen, 2 * AXIS - m.BidClose
    d["BidHigh"], d["BidLow"] = 2 * AXIS - m.BidLow, 2 * AXIS - m.BidHigh
    return d


def same_cell(col, a, b):
    """a = 元の値、b = 逆の世界の値(文字)。値段の列は 2A−値 に戻して比べる。"""
    if a == b and col.split("_", 1)[-1] not in FLIP_PRICE: return True
    try: x, y = float(a), float(b)
    except ValueError: return a == b
    if col.split("_", 1)[-1] in FLIP_PRICE: y = 2 * AXIS - y
    return abs(x - y) <= 2e-4 if "_" not in col else abs(x - y) <= 2e-2


def mirror_rows(bk2, X, M, ids):
    bad = []
    for i in ids:
        r = M[i]; s = {"買い": 1, "売り": -1}[r["向き"]]
        v = columns(bk2, r["入る時刻_utc"], -s, 2 * AXIS - float(r["入る値段"]), 2 * AXIS - float(r["損切り"]))
        bad += [(i, k, X[i][k], str(v[k])) for k in COLS[4:] if not same_cell(k, X[i][k], str(v[k]))]
    return bad


def mirror(budget=45.0):
    t0 = time.time(); p = WORK / "mirror_m1.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    X = read_out().set_index("id", drop=False).to_dict("index"); M = scenes().set_index("id", drop=False).to_dict("index")
    bk2 = Book(mirror_m1(read_m1()))
    for i in X:
        if i in got: continue
        if time.time() - t0 > budget: break
        got[i] = mirror_rows(bk2, X, M, [i])
    p.write_bytes(pickle.dumps(got))
    bad = [v for g in got.values() for v in g]
    print("M1〜M15 鏡の試し", len(got), "/", len(X), "行 違い", len(bad), bad[:5])
    return len(got) == len(X), len(bad)


def cut(a, b):
    """入る時刻以後に始まった1分足を全部消して、足も平均も作り直す。場面60行(種 20270102)の a..b-1。"""
    m = read_m1(); M = scenes().set_index("id", drop=False); X = read_out().set_index("id", drop=False)
    ids = np.random.RandomState(20270102).choice(len(X), 60, replace=False)[a:b]
    bad = []; cells = 0
    for i in ids:
        r = M.loc[X.id.iat[i]]
        bk = Book(m[m.t < pd.Timestamp(r["入る時刻_utc"])].reset_index(drop=True))
        v = one(bk, r)
        for k in COLS:
            cells += 1
            if v[k] != X.at[r.id, k]: bad.append((r.id, k, X.at[r.id, k], v[k]))
    print("後の足を消して作り直し", a, b, "行", len(ids), "値", cells, "違い", len(bad), bad[:5])
    return len(ids), bad


def synthetic():
    """作り物(2001年ではなく 2023 年の日付の足を手で作る)で、穴と休みの決めの端を試す。-> 違いの数"""
    bad = []
    def run(start, end, drop, T, want):
        t = pd.date_range(start, end, freq="1min")
        t = t[(t < pd.Timestamp(drop[0]) + pd.Timedelta("1min")) | (t >= pd.Timestamp(drop[1]))]
        base = 140 + np.arange(len(t)) * 1e-4
        m = pd.DataFrame(dict(t=t, BidOpen=base, BidHigh=base + .01, BidLow=base - .01, BidClose=base))
        o = columns(Book(m), T, 1, float(base[-1]), float(base[-1]) - .1)
        got = o["M15_理由"]
        if got != want: bad.append((T, want, got))
    # 市場の休み(クリスマス)をまたぐ 120 分の窓は、分からないにしない
    run("2023-12-20", "2023-12-26 07:00", B.CLOSED[1], "2023-12-26 06:00", "")
    # データの穴をまたぐ 120 分の窓は、分からない
    run("2023-07-07", "2023-07-10 07:00", B.HOLES[0], "2023-07-09 22:00", "データの穴をまたぐ")
    run("2023-07-07", "2023-07-10 07:00", B.HOLES[0], "2023-07-09 23:16", "")
    return len(bad), bad


def test(budget=45.0):
    t0 = time.time()
    n, bad = synthetic(); print("穴と休みの端(作り物) 違い", n, bad)
    p = WORK / "cut_m1.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    for a in range(0, 60, 5):
        if a in got: continue
        if time.time() - t0 > budget * .5: break
        got[a] = cut(a, a + 5)[1]; p.write_bytes(pickle.dumps(got))
    print("後の足を消す", len(got) * 5, "/ 60 行 違い", sum(map(len, got.values())))
    left = budget - (time.time() - t0)
    done, nbad = mirror(left) if left > 8 else (False, None)
    print("test 終わり" if done and len(got) == 12 else "test 途中(同じ命令で続き)", "違いの合計", n + sum(map(len, got.values())) + (nbad or 0))


def stats():
    X = read_out()
    for m in ORDER:
        s = X[m]; why = X[f"{m}_理由"]
        if m in MARU: print(m, s.value_counts().to_dict(), why[why != ""].value_counts().to_dict())
        else:
            v = pd.to_numeric(s, errors="coerce"); q = v.quantile([0, .25, .5, .75, 1]).round(3).tolist()
            print(m, "数", int(v.notna().sum()), "空", int(v.isna().sum()), q, why[why != ""].value_counts().to_dict())
            if m in ("M1", "M13"): print("   分かれ", v.value_counts().sort_index().head(8).to_dict())
    num = lambda s: pd.to_numeric(s.replace({"○": "1", "×": "0", "有": "1", "無": "0"}), errors="coerce")
    T = pd.DataFrame({m: num(X[m]).values for m in ORDER}, index=X.id)
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False).drop_duplicates("id").set_index("id")
    O = {}
    for f, cols in (("step_hn_ways.csv.gz", [f"H{k}" for k in range(1, 10)]), ("step_hj_ways2.csv.gz", [f"J{k}" for k in range(1, 10)]),
                    ("step_hb_ways3.csv.gz", [f"B{k}" for k in range(1, 7)]), ("step_cd_trades.csv.gz", None)):
        d = rd(f)
        if cols is None: cols = [c for c in d.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit()]
        print(f, "id が合う行", int(T.index.isin(d.index).sum()))
        d = d.reindex(T.index)
        assert (d["入る時刻_utc"].isna() | (d["入る時刻_utc"] == X.set_index("id")["入る時刻_utc"])).all(), f
        for c in cols:
            s = d[c].fillna("")
            if c == "H1": s = s.replace({"両方": "1", "ドルだけ": "0", "円だけ": "0", "どちらも逆": "0"})
            O[c] = num(s)
    O = pd.DataFrame(O, index=T.index)
    O = O.loc[:, (O.nunique() > 1) & (O.notna().sum() >= 200)]
    A = pd.concat([T, O], axis=1).rank()
    C = A.corr()          # 順位の相関(両方ある行ごと)
    for m in ORDER:
        s = C[m].drop(m).dropna(); s = s.reindex(s.abs().sort_values(ascending=False).index)
        print(m, "相手の上位", [(k, round(v, 2)) for k, v in s.head(3).items()], "| 0.8超", [(k, round(v, 2)) for k, v in s.items() if abs(v) > 0.8])
    print("照らした相手の列数", O.shape[1])


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "load": print(len(read_m1()))
    elif a == "build": build()
    elif a == "test": test(*map(float, sys.argv[2:3]))
    elif a == "mirror": mirror(*map(float, sys.argv[2:3]))
    elif a == "cut": cut(int(sys.argv[2]), int(sys.argv[3]))
    else: stats()
