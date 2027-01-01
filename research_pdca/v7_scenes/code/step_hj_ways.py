"""実験。観測専用 / READY通知不可 / 売買未使用。手順HJ: 表し方 2 組目 J1〜J8(HINT_PLAN_2.md)。勝ち負け・入った後の値動きは読まない。
入る時刻 T までに閉じた1分足(始まり+1分 <= T)だけ。データは 2022-02-11〜2024-01-31 だけ(ほかの組も)。区切りは AI の仮。
先に step_hn_load.py(1分足を scratchpad の npz にする)。
python3 -B step_hj_ways.py build [秒] / build2 [秒](J9 を足して step_hj_ways2) / test / cut 30"""
import hashlib
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/hn")
OUT = TAB / "step_hj_ways.csv.gz"
HN = TAB / "step_hn_ways.csv.gz"
HN_SHA = "c013acd1a25eb053957f2d00ead544ee9a184b5b45e6545fa3df8d45d429109e"
UNK = "分からない"
PAIRS = ("USDJPY", "EURJPY", "EURUSD")
MINS = lambda s: int(np.datetime64(str(s)[:16], "m").astype(np.int64))
STAMP = lambda m: str(np.datetime64(int(m), "m"))
START, STOP = MINS("2022-02-11T00:00"), MINS("2024-02-01T00:00")
HOLE = 4 * 1440          # これより長い足の切れ目をまたぐ長い窓は「分からない」(週末は約2日、年末の休みは約3日)
TFMIN = dict(M5=5, M15=15)
MAIN = [f"J{k}" for k in range(1, 9)]


def check_hn():
    assert hashlib.sha256(HN.read_bytes()).hexdigest() == HN_SHA, "step_hn_ways が固定した物と違う"


def window_data(x):
    a, b = np.searchsorted(x["t"], [START, STOP])
    return {k: v[a:b] for k, v in x.items()}


def load():
    return {p: window_data(dict(np.load(WORK / f"{p}.npz"))) for p in PAIRS}


def cut_raw(raw, T, days=75):
    out = {}
    for p, x in raw.items():
        a, b = np.searchsorted(x["t"], [T - days * 1440, T])
        out[p] = {k: v[a:b].copy() for k, v in x.items()}
    return out


class Book:
    def __init__(self, raw):
        self.S = raw
        d, n = np.unique(raw["USDJPY"]["t"] // 1440, return_counts=True)
        self.days = d[n >= 600]
        self.cache = {}

    def last(self, p, T):
        t = self.S[p]["t"]; k = int(np.searchsorted(t, T - 1, "right")) - 1
        return k if k >= 0 and T - 1 - t[k] <= 3 else None

    def recent(self, T, n):
        """直前の1分足 n 本の番号 (a, k]。時計で n+10 分を超えてまたぐ時は None。"""
        x = self.S["USDJPY"]; k = self.last("USDJPY", T)
        if k is None or k - n + 1 < 0: return None
        a = k - n + 1
        return (a, k) if x["t"][k] - x["t"][a] <= n - 1 + 10 else None

    def bars(self, T, m, count):
        """T までに閉じた m 分足の後ろ count 本 -> (始まりの分, high, low, close)。足りない・穴をまたぐ時は None と理由。"""
        x = self.S["USDJPY"]; end = (T // m) * m
        b = int(np.searchsorted(x["t"], end)); a = max(0, b - count * m - 3 * 1440 - 200)
        while True:
            t = x["t"][a:b]
            if not len(t): return None, "足が無い"
            g = t // m; st = np.r_[0, np.flatnonzero(np.diff(g)) + 1]
            if len(st) > count or a == 0: break
            a = max(0, a - 7 * 1440)
        if len(st) > count: cut = st[-count]
        elif a == 0 and b and x["t"][0] == t[0] and len(st) == count: cut = 0
        else: return None, f"{m}分足が{count}本に足りない"
        t2 = t[cut:]; st = st[-count:] - cut
        if np.diff(x["t"][a + cut - (1 if a + cut else 0):b]).max(initial=0) > HOLE: return None, "データの穴をまたぐ"
        H = np.maximum.reduceat(x["h"][a + cut:b], st); L = np.minimum.reduceat(x["l"][a + cut:b], st)
        C = x["c"][a + cut:b][np.r_[st[1:], len(t2)] - 1]
        return ((t2[st] // m) * m, H, L, C), ""


def j1(bk, T, sg, o, why):
    for c in ("J1", "J1_進む差pips", "J1_戻す差pips", "J1_進む本数", "J1_戻す本数", "J1_買値で分けた形"): o[c] = UNK
    r = bk.recent(T, 61)
    if r is None: why.append("J1:直前60分の足が足りない"); return
    a, k = r; x = bk.S["USDJPY"]
    sp = 100 * (x["a"][a + 1:k + 1] - x["c"][a + 1:k + 1])
    for col, price in (("J1", (x["c"][a:k + 1] + x["a"][a:k + 1]) / 2), ("J1_買値で分けた形", x["c"][a:k + 1])):
        d = np.round(sg * np.diff(price), 6); up, dn = sp[d > 0], sp[d < 0]
        if col == "J1":
            o["J1_進む本数"], o["J1_戻す本数"] = len(up), len(dn)
            if len(up): o["J1_進む差pips"] = round(float(up.mean()), 4)
            if len(dn): o["J1_戻す差pips"] = round(float(dn.mean()), 4)
        if len(up) < 5 or len(dn) < 5 or not dn.mean() > 1e-9:
            if col == "J1": why.append("J1:進む分か戻す分が5本に足りない")
            continue
        o[col] = round(float(up.mean() / dn.mean()), 3)


def swings(v_low):
    """左右2本の谷(v_low が両隣2本以下)の番号。足 i は i+2 が閉じて確定(v6h.local と同じ)。同じ値が2本以内に並ぶ時は後の1つ。"""
    n = len(v_low)
    if n < 5: return np.array([], int)
    w = np.lib.stride_tricks.sliding_window_view(v_low, 5)
    ix = np.flatnonzero(w[:, 2] <= w.min(axis=1)) + 2
    if not len(ix): return ix
    return ix[np.r_[np.diff(ix) > 2, True]]


def j2(bk, T, sg, tf, o, why):
    for c in ("J2", "J2_間隔のまん中本", "J2_最後の山谷の時刻", "J2_たった本数", "J2_間隔の並び"): o[c] = UNK
    got, e = bk.bars(T, TFMIN[tf], 400)
    if got is None: why.append("J2:" + e); return
    t, H, L, C = got
    ix = swings(L if sg > 0 else -H)
    if len(ix) < 7: why.append("J2:確定した谷(山)が7つに足りない"); return
    g = np.diff(ix[-7:]); med = float(np.median(g)); since = len(t) - 1 - int(ix[-1])
    o.update({"J2": round(since / med, 3), "J2_間隔のまん中本": med, "J2_最後の山谷の時刻": STAMP(t[ix[-1]]), "J2_たった本数": since, "J2_間隔の並び": " ".join(map(str, g))})


def perm_entropy(c, drop_ties=False):
    w = np.lib.stride_tricks.sliding_window_view(c, 3)
    if drop_ties:
        w = w[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]
        if len(w) < 20: return None
    order = np.argsort(w, axis=1, kind="stable"); key = order[:, 0] * 9 + order[:, 1] * 3 + order[:, 2]
    n = np.unique(key, return_counts=True)[1]; p = n / n.sum()
    return max(0.0, float(-(p * np.log(p)).sum() / np.log(6)))


def j3(bk, T, o, why):
    o["J3"] = o["J3_同じ値を除く"] = o["J3_同じ値が混じる割合"] = UNK
    r = bk.recent(T, 60)
    if r is None: why.append("J3:直前60本の足が足りない"); return
    c = bk.S["USDJPY"]["c"][r[0]:r[1] + 1]
    o["J3"] = round(perm_entropy(c), 4)
    v = perm_entropy(c, True)
    if v is not None: o["J3_同じ値を除く"] = round(v, 4)
    w = np.lib.stride_tricks.sliding_window_view(c, 3)
    o["J3_同じ値が混じる割合"] = round(float(((w[:, 0] == w[:, 1]) | (w[:, 1] == w[:, 2]) | (w[:, 0] == w[:, 2])).mean()), 3)


def visible(tip, price):
    """tip = 進む側の足の先(上が進む向きになるように符号をそろえた物)。今の点 (N, price) から直線が、間の足の先に触れずに届く足。"""
    N = len(tip); dist = np.arange(N, 0, -1)             # 足 j は今から N-j 本前
    slope = (tip - price) / dist                          # 今の点から見上げる角度
    # 足 j が見える = 間の足 i(j より今に近い)のどれよりも角度が大きい(触れたら見えない)
    rev = slope[::-1]
    best = np.maximum.accumulate(np.r_[-np.inf, rev[:-1]])
    return (rev > best + 1e-12)[::-1]


def j4(bk, T, sg, o, why):
    for c in ("J4", "J4_見える本数", "J4_全部の本数", "J4_今より先の足だけ", "J4_今より先の足の本数"): o[c] = UNK
    got, e = bk.bars(T, 5, 288); k = bk.last("USDJPY", T)
    if got is None or k is None: why.append("J4:" + (e or "今の足が無い")); return
    t, H, L, C = got
    if t[-1] - t[0] > 5 * 1440: why.append("J4:288本が5日を超えてまたぐ"); return
    tip = H if sg > 0 else -L; price = sg * bk.S["USDJPY"]["c"][k]
    v = visible(tip, price); ahead = tip > price + 1e-9
    o.update({"J4": round(float(v.mean()), 4), "J4_見える本数": int(v.sum()), "J4_全部の本数": len(tip), "J4_今より先の足の本数": int(ahead.sum())})
    if ahead.sum(): o["J4_今より先の足だけ"] = round(float(v[ahead].mean()), 4)


def corr(a, b):
    a = a - a.mean(); b = b - b.mean(); d = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return None if d < 1e-12 else float((a * b).sum() / d)


def j5(bk, T, o, why):
    o["J5"] = o["J5_動きの相関"] = UNK
    a, e1 = bk.bars(T, 5, 48); b, e2 = bk.bars(T, 60, 48)
    if a is None or b is None: why.append("J5:" + (e1 or e2)); return
    r = corr(a[3], b[3])
    if r is None: why.append("J5:終値が動いていない"); return
    o["J5"] = round(r, 4)
    r2 = corr(np.diff(a[3]), np.diff(b[3]))
    if r2 is not None: o["J5_動きの相関"] = round(r2, 4)


def j6(bk, T, sg, o, why):
    for c in ("J6", "J6_計算上の値段", "J6_実際の値段", "J6_差pips", "J6_売値と買値の差pips"): o[c] = UNK
    rows = {}
    for p in PAIRS:
        x = bk.S[p]; a, b = np.searchsorted(x["t"], [T - 3, T])
        rows[p] = {int(x["t"][i]): ((x["c"][i] + x["a"][i]) / 2, x["a"][i] - x["c"][i]) for i in range(a, b)}
    m = sorted(set(rows["USDJPY"]) & set(rows["EURJPY"]) & set(rows["EURUSD"]))
    if len(m) < 3: why.append("J6:直前3分に3組の足がそろわない"); return
    syn = float(np.mean([rows["EURJPY"][i][0] / rows["EURUSD"][i][0] for i in m]))
    act = float(np.mean([rows["USDJPY"][i][0] for i in m])); sp = float(np.mean([rows["USDJPY"][i][1] for i in m]))
    o.update({"J6_計算上の値段": round(syn, 4), "J6_実際の値段": round(act, 4), "J6_差pips": round(100 * (syn - act), 3), "J6_売値と買値の差pips": round(100 * sp, 3)})
    if not sp > 1e-9: why.append("J6:売値と買値の差が0"); return
    o["J6"] = round(sg * (syn - act) / sp, 3)


def width(x, end, n=30):
    a, b = np.searchsorted(x["t"], [end - n, end])
    return float(x["h"][a:b].max() - x["l"][a:b].min()) if b - a >= 24 else None


def j7(bk, T, o, why):
    o["J7"] = o["J7_今の値幅pips"] = o["J7_ふだんの値幅pips"] = UNK
    x = bk.S["USDJPY"]; now = width(x, T) if bk.last("USDJPY", T) is not None else None
    if now is None: why.append("J7:直前30分の足が足りない"); return
    o["J7_今の値幅pips"] = round(100 * now, 2)
    d = bk.days[bk.days < T // 1440][-20:]
    if len(d) < 20 or T // 1440 - d[0] > 45: why.append("J7:直前20日が足りない"); return
    v = [width(x, q * 1440 + T % 1440) for q in d]; v = [q for q in v if q is not None]
    if len(v) < 15: why.append("J7:同じ30分の足が20日のうち15日に足りない"); return
    med = float(np.median(v)); o["J7_ふだんの値幅pips"] = round(100 * med, 2)
    if not med > 1e-9: why.append("J7:ふだんの値幅が0"); return
    o["J7"] = round(now / med, 3)


def j8(bk, T, o, why):
    o["J8"] = o["J8_一番大きい動きpips"] = o["J8_動きの合計pips"] = UNK
    r = bk.recent(T, 61)
    if r is None: why.append("J8:直前60分の足が足りない"); return
    d = np.abs(np.diff(bk.S["USDJPY"]["c"][r[0]:r[1] + 1]))
    o["J8_一番大きい動きpips"] = round(100 * float(d.max()), 2); o["J8_動きの合計pips"] = round(100 * float(d.sum()), 2)
    if d.sum() > 1e-9: o["J8"] = round(float(d.max() / d.sum()), 4)
    else: why.append("J8:動きが0")


def one(bk, r):
    T = MINS(r["入る時刻_utc"]); sg = 1 if r["向き"] == "買い" else -1
    o = {k: r[k] for k in ("id", "形", "向き", "組_合わせ", "入る時刻_utc", "tf")}
    why = []
    j1(bk, T, sg, o, why); j2(bk, T, sg, r["tf"], o, why); j3(bk, T, o, why); j4(bk, T, sg, o, why)
    j5(bk, T, o, why); j6(bk, T, sg, o, why); j7(bk, T, o, why); j8(bk, T, o, why)
    o["分からない理由"] = " / ".join(why)
    return o


def rows():
    check_hn()
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    M = pd.read_csv(HN, dtype=str, keep_default_na=False, usecols=["id", "形", "向き", "組_合わせ", "入る時刻_utc"])
    tf = pd.concat([rd(f"step_ba_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").tf
    tri = rd("step_bl_tri.csv.gz").set_index("id").tf
    M["tf"] = [tri[i.replace("_cf", "")] if f in ("c", "c_cf") else tf[i] for i, f in zip(M.id, M["形"])]
    assert M.tf.isin(TFMIN).all()
    return M


def build(budget):
    t0 = time.time(); M = rows(); p = WORK / "hj.pkl"
    done = pickle.loads(p.read_bytes()) if p.exists() else {}
    bk = Book(load())
    for r in M.to_dict("records"):
        if r["id"] in done: continue
        if time.time() - t0 > budget: break
        done[r["id"]] = one(bk, r)
    p.write_bytes(pickle.dumps(done)); print("作った", len(done), "/", len(M), f"{time.time() - t0:.0f}秒")
    if len(done) == len(M):
        X = pd.DataFrame([done[i] for i in M.id])
        head = ["id", "形", "向き", "組_合わせ", "入る時刻_utc", "tf"] + MAIN
        X[head + [c for c in X.columns if c not in head]].to_csv(OUT, index=False, compression="gzip"); print("書いた", OUT.name, X.shape)


# ---------------- J9 反転の後の行き過ぎ(HINT_PLAN_2.md)----------------
THETA = (3, 6, 12)
OUT2 = TAB / "step_hj_ways2.csv.gz"


def dc_walk(c, th):
    """終値だけ。θ 逆へ戻ったら向きが変わる。-> (向き +1/-1, 変わった足の番号, 変わった値段, その後の一番端)。1回も無ければ None。"""
    v = c.tolist(); hi = lo = v[0]; mode = 0; at = conf = ext = None; e = th - 1e-9
    for i in range(1, len(v)):
        x = v[i]
        if mode == 1:
            if x > ext: ext = x
            elif ext - x >= e: mode, at, conf, ext = -1, i, x, x
        elif mode == -1:
            if x < ext: ext = x
            elif x - ext >= e: mode, at, conf, ext = 1, i, x, x
        else:
            if hi - x >= e: mode, at, conf, ext = -1, i, x, x
            elif x - lo >= e: mode, at, conf, ext = 1, i, x, x
            else: hi, lo = max(hi, x), min(lo, x)
    return None if not mode else (mode, at, conf, ext)


def bar_width(bk, T):
    """直前20日の1分足の幅(高値−安値)のまん中。"""
    d = bk.days[bk.days < T // 1440][-20:]
    if len(d) < 20 or T // 1440 - d[0] > 45: return None
    key = ("w", T // 1440)
    if key not in bk.cache:
        x = bk.S["USDJPY"]; a, b = np.searchsorted(x["t"], [d[0] * 1440, (d[-1] + 1) * 1440])
        use = np.isin(x["t"][a:b] // 1440, d)
        bk.cache[key] = float(np.median((x["h"][a:b] - x["l"][a:b])[use]))
    return bk.cache[key]


def j9(bk, T, sg, o, why):
    o["J9"] = o["J9_3日前から"] = o["J9_今の値段で測った形"] = UNK
    for m in THETA:
        for c in ("pips", "向き", "変わった時刻", "行き過ぎ倍"): o[f"J9_θ{m}_{c}"] = UNK
    x = bk.S["USDJPY"]; k = bk.last("USDJPY", T)
    if k is None: why.append("J9:今の足が無い"); return
    w = bar_width(bk, T)
    if w is None: why.append("J9:直前20日が足りない"); return
    if not w > 1e-9: why.append("J9:1分足の幅のまん中が0"); return
    for days, col in ((2, "J9"), (3, "J9_3日前から")):
        a = k - days * 1440 + 1
        if a < 0: why.append(f"J9:{days}日分の足が無い") if days == 2 else None; continue
        if np.diff(x["t"][max(a - 1, 0):k + 1]).max() > HOLE:
            if days == 2: why.append("J9:データの穴をまたぐ")
            continue
        c = x["c"][a:k + 1]; v, v_now = [], []
        for m in THETA:
            th = m * w; got = dc_walk(c, th)
            if got is None:
                if days == 2: why.append(f"J9:θ{m} で向きの変わりが1回も無い")
                break
            mode, at, conf, ext = got
            v.append(sg * mode * (mode * (ext - conf)) / th); v_now.append(sg * (c[-1] - conf) / th)
            if days == 2:
                o.update({f"J9_θ{m}_pips": round(100 * th, 2), f"J9_θ{m}_向き": "上" if mode > 0 else "下",
                          f"J9_θ{m}_変わった時刻": STAMP(x["t"][a + at] + 1), f"J9_θ{m}_行き過ぎ倍": round(float(mode * (ext - conf) / th), 3)})
        if len(v) == 3:
            o[col] = round(float(np.mean(v)), 3)
            if days == 2: o["J9_今の値段で測った形"] = round(float(np.mean(v_now)), 3)


def build2(budget):
    t0 = time.time(); M = rows(); p = WORK / "hj9.pkl"
    done = pickle.loads(p.read_bytes()) if p.exists() else {}
    bk = Book(load())
    for r in M.to_dict("records"):
        if r["id"] in done: continue
        if time.time() - t0 > budget: break
        o = {}; why = []
        j9(bk, MINS(r["入る時刻_utc"]), 1 if r["向き"] == "買い" else -1, o, why)
        done[r["id"]] = (o, " / ".join(why))
    p.write_bytes(pickle.dumps(done)); print("作った", len(done), "/", len(M), f"{time.time() - t0:.0f}秒")
    if len(done) == len(M):
        X = pd.read_csv(OUT, dtype=str, keep_default_na=False); assert list(X.id) == list(M.id)
        N = pd.DataFrame([done[i][0] for i in X.id])
        X["分からない理由"] = [" / ".join(q for q in (a, done[i][1]) if q) for i, a in zip(X.id, X["分からない理由"])]
        Y = pd.concat([X, N], axis=1)
        head = ["id", "形", "向き", "組_合わせ", "入る時刻_utc", "tf"] + MAIN + ["J9"]
        Y[head + [c for c in Y.columns if c not in head]].to_csv(OUT2, index=False, compression="gzip"); print("書いた", OUT2.name, Y.shape)


# ---------------- 作り物の足で手の答えを確かめる ----------------
def fake(close, t0, spread=0.01, wig=0.0):
    n = len(close); c = np.asarray(close, float)
    return dict(t=np.arange(t0, t0 + n, dtype=np.int64), o=np.r_[c[0], c[:-1]], h=c + wig, l=c - wig, c=c, a=c + spread)


def test():
    t0 = MINS("2022-03-07T00:00"); n = 25 * 1440; T = t0 + n; ok = {}
    def run(c, fn, sg=1, spread=0.01, eu=1.1, extra=None, **kw):
        u = fake(c, t0, spread); ej = fake(np.asarray(c) * eu, t0, spread * eu); eur = fake(np.full(n, eu), t0, 0.0)
        bk = Book(dict(USDJPY=u, EURJPY=ej, EURUSD=eur)); o = {}; why = []
        fn(bk, T, o, why) if extra is None else fn(bk, T, sg, o, why, **kw) if extra == "kw" else fn(bk, T, sg, o, why)
        return o
    up = 100 + 0.001 * np.arange(n); down = up[::-1].copy()
    ok["J1 進む分の差が2倍"] = None
    saw = 100 + 0.01 * (np.arange(n) % 2); u = fake(saw, t0, 0.01); u["a"] = saw + np.where(np.arange(n) % 2 == 1, 0.02, 0.01)
    o = {}; j1(Book(dict(USDJPY=u, EURJPY=u, EURUSD=u)), T, 1, o, [])
    ok["J1 進む分の差が2倍"] = (o["J1_買値で分けた形"] == 2.0, o["J1"], o["J1_買値で分けた形"])
    # J2: 周期20本(5分足)の谷が続き、最後の谷から10本 → 0.5
    m = np.arange(n); phase = ((m - (n - 11 * 5)) // 5) % 20
    wave = 100 + 0.01 * np.minimum(phase, 20 - phase)
    o = {}; j2(Book(dict(USDJPY=fake(wave, t0), EURJPY=fake(wave, t0), EURUSD=fake(wave, t0))), T, 1, "M5", o, [])
    ok["J2 周期20本・最後の谷から10本"] = (o["J2"] == 0.5, o["J2"], o["J2_間隔の並び"], o["J2_たった本数"])
    o = run(up, j3); ok["J3 ずっと上がる=0"] = (o["J3"] == 0.0, o["J3"])
    o = run(100 + np.random.RandomState(1).rand(n), j3); ok["J3 でたらめ=1に近い"] = (o["J3"] > 0.9, o["J3"])
    line = down.copy(); line[-1] = down[-1] - 0.001          # 今の値段も、5分足の高値と同じ一直線の上
    o = run(line, j4, 1, extra="sg"); ok["J4 一直線に下げた後の買い=小さい"] = (o["J4"] < 0.01, o["J4"], o["J4_見える本数"])
    bowl = 100 + ((np.arange(n) - n) / n) ** 2 * 50          # 今に向けて下がり方がゆるむ(上に開けた形)
    o = run(bowl, j4, 1, extra="sg"); ok["J4 開けた形=大きい"] = (o["J4"] > 0.9, o["J4"])
    o = run(100 + np.cumsum(np.random.RandomState(2).randn(n)) * 0.01, j5); ok["J5 でたらめの相関は-1〜1"] = (-1 <= o["J5"] <= 1, o["J5"])
    o = run(up, j5); ok["J5 一直線どうし=1"] = (abs(o["J5"] - 1) < 1e-6, o["J5"])
    o = run(up, j6, 1, extra="sg"); ok["J6 ずれが無い=0"] = (abs(o["J6"]) < 1e-6, o["J6"])
    u = fake(up, t0); ej = fake((up + 0.02) * 1.1, t0, 0.011); eur = fake(np.full(n, 1.1), t0, 0.0)
    o = {}; j6(Book(dict(USDJPY=u, EURJPY=ej, EURUSD=eur)), T, 1, o, [])
    ok["J6 ほかが2pips先=差2pips÷差1pip=2"] = (abs(o["J6"] - 2) < 0.01, o["J6"], o["J6_差pips"])
    o = run(saw, j7); ok["J7 毎日同じ=1"] = (o["J7"] == 1.0, o["J7"])
    one_move = np.full(n, 100.0); one_move[-5:] = 100.5
    o = run(one_move, j8); ok["J8 1分だけ動く=1"] = (o["J8"] == 1.0, o["J8"])
    o = run(up, j8); ok["J8 少しずつ=1/60"] = (abs(o["J8"] - 1 / 60) < 1e-3, o["J8"])
    got = dc_walk(np.array([0., 10, 8, 7, 5, 3]), 2.0); mode, at, conf, ext = got
    over = mode * (ext - conf) / 2.0
    ok["J9 0→10→8→3 θ2:下向き・変わった所8・2.5倍・売り+2.5・買い−2.5"] = (mode == -1 and conf == 8 and over == 2.5 and -1 * mode * over == 2.5 and 1 * mode * over == -2.5, mode, conf, over)
    for k, v in ok.items(): print("OK" if v[0] else "NG", k, v[1:])
    assert all(v[0] for v in ok.values())


def same(a, b):
    try: return float(a) == float(b)
    except ValueError: return a == b


def cut(n):
    M = rows().set_index("id", drop=False); X = pd.read_csv(OUT, dtype=str, keep_default_na=False).set_index("id", drop=False)
    X9 = pd.read_csv(OUT2, dtype=str, keep_default_na=False).set_index("id", drop=False)
    rs = np.random.RandomState(3103); pick = list(rs.choice(X.index.values, n, replace=False)); raw = load(); bad = {}
    import io
    for i in pick:
        T = MINS(M.at[i, "入る時刻_utc"]); few = cut_raw(raw, T); assert all(v["t"].max() < T for v in few.values())
        b = pd.read_csv(io.StringIO(pd.DataFrame([one(Book(few), M.loc[i].to_dict())]).to_csv(index=False)), dtype=str, keep_default_na=False).iloc[0]
        d = [c for c in X.columns if not same(b[c], X.at[i, c])]
        o9 = {}; j9(Book(few), T, 1 if M.at[i, "向き"] == "買い" else -1, o9, [])
        g = pd.read_csv(io.StringIO(pd.DataFrame([o9]).to_csv(index=False)), dtype=str, keep_default_na=False).iloc[0]
        d += [c for c in o9 if not same(g[c], X9.at[i, c])]
        if d: bad[i] = d
    print("後の足を消して作り直し", len(pick), "行、違う行", len(bad), bad)


if __name__ == "__main__":
    if sys.argv[1] == "build2": build2(float(sys.argv[2]) if len(sys.argv) > 2 else 45)
    elif sys.argv[1] == "build": build(float(sys.argv[2]) if len(sys.argv) > 2 else 40)
    elif sys.argv[1] == "test": test()
    else: cut(int(sys.argv[2]))
