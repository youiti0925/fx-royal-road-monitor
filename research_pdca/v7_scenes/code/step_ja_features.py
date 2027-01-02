"""実験。観測専用 / READY通知不可 / 売買未使用。手順JA(PREREG_ROYAL1.md 追記 38 の 38A)の材料(ア):入る前の値動きの列。数字は全部 AI の仮。
勝ち負け・入った後の足は読まない。入る時刻 T までに閉じた足(始まり+足の長さ <= T)だけ。値段は全部 Bid。
向きは入る向きを + にそろえ、損切り幅 W(|入る値段 − 損切り|)で割る。基準の値段 c0 = T までに閉じた最後の 1 分足の終値。
読み方・穴の扱いは step_hb_ways3.py と同じ(2022-02-11〜2024-01-31、足が欠けていても 1 本、週末は飛ばして並べる、使う窓が 4 日を超える穴を
またぐ列と、直前の 1 分足が 3 分より古い場面は空)。山谷は左右 2 本(royal_engine_by_designer と同じ形)を高値・安値で取り、直近 200 本の中で右の 2 本が閉じた物。
列:
 道{足}_{n}本前 = sg×(n 本前の終値 − c0)/W。1 分足は 5〜60 本前(5 分おき)、5 分足は 6〜72 本前(30 分おき)、15 分足は 12〜192 本前(3 時間おき=2 日)
 山谷{足}_先 / _後ろ = sg×(直近の山谷の値段 − c0)/W(先 = 買いは山・売りは谷)
 速さ{足}_3本 / _12本 = sg×(今の終値 − n 本前の終値)/n/W、荒さ{足} = 直近 12 本の終値の動きの大きさの平均/W
 実体{足}_3本 / _12本 = |終値 − 始値|/(高値 − 安値) の平均、実体{足}_向き = 最後の足の sg×(終値 − 始値)/(高値 − 安値)
python3 -B step_ja_features.py build / check i n / break"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ja")
OUT = TAB / "step_ja_features.csv.gz"
MINS = lambda s: int(np.datetime64(str(s)[:16], "m").astype(np.int64))
START, STOP = MINS("2022-02-11T00:00"), MINS("2024-02-01T00:00")
HOLE = 4 * 1440
TF = (1, 5, 15)
LAGS = {1: range(5, 61, 5), 5: range(6, 73, 6), 15: range(12, 193, 12)}
PX = ["BidOpen", "BidHigh", "BidLow", "BidClose"]
NAMES = [f"道{m}_{n}本前" for m in TF for n in LAGS[m]] + [f"{a}{m}{b}" for m in TF for a, b in
         (("山谷", "_先"), ("山谷", "_後ろ"), ("速さ", "_3本"), ("速さ", "_12本"), ("荒さ", ""), ("実体", "_3本"), ("実体", "_12本"), ("実体", "_向き"))]


def read_m1():
    f = WORK / "usdjpy_ohlc.npz"
    if not f.exists():
        parts = []
        for y in (2022, 2023, 2024):
            for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime"] + PX, chunksize=20000):
                t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < pd.Timestamp("2024-02-01")).values
                x = ch.loc[keep, PX].copy(); x["t"] = t[keep].values; parts.append(x)
                if not keep.all(): break
        x = pd.concat(parts).sort_values("t").drop_duplicates("t")
        m = x.t.values.astype("datetime64[m]").astype(np.int64); use = (m >= START) & (m < STOP)
        WORK.mkdir(parents=True, exist_ok=True); np.savez(f, t=m[use], **{k: x[k].values[use] for k in PX})
    d = dict(np.load(f)); return d["t"], np.array([d[k] for k in PX])


class Book:
    def __init__(self, t, p):
        self.t, self.bars = t, {}
        for m in TF:
            g = t // m; first = np.flatnonzero(np.r_[True, g[1:] != g[:-1]]); last = np.r_[first[1:] - 1, len(g) - 1]
            o, h, l, c = p[0][first], np.maximum.reduceat(p[1], first), np.minimum.reduceat(p[2], first), p[3][last]
            self.bars[m] = (g[first] * m, o, h, l, c)


def swing(x, k):
    """x = 高値(谷は安値の符号を替えた物)。k 本目が閉じた時に、右の 2 本が閉じている一番新しい山。直近 200 本。-> 番号か None。"""
    a = max(k - 200, 2); i = np.arange(a, k - 1)
    if not len(i): return None
    ok = (x[i] > x[i - 1]) & (x[i] > x[i - 2]) & (x[i] >= x[i + 1]) & (x[i] >= x[i + 2])
    return int(i[ok][-1]) if ok.any() else None


def one(bk, T, sg, W):
    v = dict.fromkeys(NAMES, np.nan)
    j = int(np.searchsorted(bk.t, T - 1, "right")) - 1
    if j < 0 or T - 1 - bk.t[j] > 3: return v
    c0 = bk.bars[1][4][j]
    for m in TF:
        s, o, h, l, c = bk.bars[m]; k = int(np.searchsorted(s, T - m, "right")) - 1
        def ok(first): return first >= 0 and np.diff(np.r_[s[first:k + 1], T]).max() <= HOLE
        for n in LAGS[m]:
            if ok(k - n): v[f"道{m}_{n}本前"] = sg * (c[k - n] - c0) / W
        for x, y, name in ((h, h, "先" if sg > 0 else "後ろ"), (-l, l, "後ろ" if sg > 0 else "先")):
            i = swing(x[:k + 1], k)
            if i is not None and ok(i - 2): v[f"山谷{m}_{name}"] = sg * (y[i] - c0) / W
        for n in (3, 12):
            if ok(k - n): v[f"速さ{m}_{n}本"] = sg * (c[k] - c[k - n]) / n / W
            if ok(k - n + 1):
                a = slice(k - n + 1, k + 1); r = h[a] - l[a]; u = r > 1e-9
                if u.any(): v[f"実体{m}_{n}本"] = float(np.mean(np.abs(c[a] - o[a])[u] / r[u]))
        if ok(k - 12): v[f"荒さ{m}"] = float(np.abs(np.diff(c[k - 12:k + 1])).mean() / W)
        if ok(k) and h[k] - l[k] > 1e-9: v[f"実体{m}_向き"] = sg * (c[k] - o[k]) / (h[k] - l[k])
    return v


def scenes():
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return M[M["組_合わせ"] == "主"].reset_index(drop=True)


def args(r):
    return MINS(r["入る時刻_utc"]), {"買い": 1, "売り": -1}[r["向き"]], abs(float(r["入る値段"]) - float(r["損切り"]))


def build():
    assert not OUT.exists()
    bk = Book(*read_m1()); M = scenes()
    X = pd.DataFrame([one(bk, *args(r)) for r in M.to_dict("records")], columns=NAMES).round(5)
    for i, k in enumerate(["id", "向き", "入る時刻_utc"]): X.insert(i, k, M[k].values)
    X.to_csv(OUT, index=False, compression="gzip")
    e = X[NAMES].isna()
    print(X.shape, "列", len(NAMES), "空の値", int(e.values.sum()), "全部空の場面", int(e.all(axis=1).sum()))


# ---- 別の書き方(pandas。T 以後の 1 分足を消してから作る)----
def other(df, T, sg, W):
    v = {}
    d = df.iloc[df.index.searchsorted(T - 60 * 1440):df.index.searchsorted(T)]
    if not len(d) or T - 1 - d.index[-1] > 3: return v
    c0 = d.c.iloc[-1]
    for m in TF:
        g = d.groupby(d.index // m).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
        g = g[(g.index + 1) * m <= T]
        gap = pd.Series(np.r_[g.index.values[1:] * m, T] - g.index.values * m)
        bad = np.flatnonzero(gap.values > HOLE); lim = int(bad[-1]) + 1 if len(bad) else 0     # この番号より前は穴の向こう
        N = len(g); k = N - 1; ok = lambda first: first >= lim
        for n in LAGS[m]:
            if ok(k - n): v[f"道{m}_{n}本前"] = sg * (g.c.iloc[k - n] - c0) / W
        for col, x, name in (("h", g.h, "先" if sg > 0 else "後ろ"), ("l", -g.l, "後ろ" if sg > 0 else "先")):
            peak = (x > x.shift(1)) & (x > x.shift(2)) & (x >= x.shift(-1)) & (x >= x.shift(-2))
            at = np.flatnonzero(peak.values); at = at[at >= k - 200]
            if len(at) and ok(at[-1] - 2): v[f"山谷{m}_{name}"] = sg * (g[col].iloc[at[-1]] - c0) / W
        for n in (3, 12):
            if ok(k - n): v[f"速さ{m}_{n}本"] = sg * (g.c.iloc[k] - g.c.iloc[k - n]) / n / W
            if ok(k - n + 1):
                q = g.tail(n); r = (q.h - q.l).where(lambda z: z > 1e-9); b = ((q.c - q.o).abs() / r).dropna()
                if len(b): v[f"実体{m}_{n}本"] = b.mean()
        if ok(k - 12): v[f"荒さ{m}"] = g.c.tail(13).diff().abs().mean() / W
        if ok(k) and g.h.iloc[k] - g.l.iloc[k] > 1e-9: v[f"実体{m}_向き"] = sg * (g.c.iloc[k] - g.o.iloc[k]) / (g.h.iloc[k] - g.l.iloc[k])
    return v


def check(part, n):
    t, p = read_m1(); df = pd.DataFrame(dict(o=p[0], h=p[1], l=p[2], c=p[3]), index=t)
    X = pd.read_csv(OUT).set_index("id"); cells = empty = 0; bad = []
    for r in scenes().iloc[part::n].to_dict("records"):
        v = other(df, *args(r))
        for k in NAMES:
            a, b = X.at[r["id"], k], v.get(k, np.nan)
            if np.isnan(a) and np.isnan(b): empty += 1; continue
            cells += 1
            if not abs(a - b) <= 2e-5: bad.append((r["id"], k, a, b))
    print("別の書き方", part, "/", n, "照らした値", cells, "両方空", empty, "違い", len(bad), bad[:5])


def brk():
    t, p = read_m1(); bk = Book(t, p); M = scenes(); rs = np.random.RandomState(3801); bad = 0
    for r in M.iloc[rs.choice(len(M), 60, replace=False)].to_dict("records"):
        T, sg, W = args(r); a = int(np.searchsorted(t, T - 60 * 1440)); b = int(np.searchsorted(t, T))
        q = p[:, a:b + 3000].copy(); q[:, b - a:] = 50 + 100 * rs.rand(4, q.shape[1] - (b - a))
        x, y = one(Book(t[a:b + 3000], q), T, sg, W), one(bk, T, sg, W)
        bad += any(not (x[k] == y[k] or (np.isnan(x[k]) and np.isnan(y[k]))) for k in NAMES)
    print("入る時刻より後の足を壊した 60 場面、違う場面", bad)


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "build": build()
    elif a == "check": check(int(sys.argv[2]), int(sys.argv[3]))
    else: brk()
