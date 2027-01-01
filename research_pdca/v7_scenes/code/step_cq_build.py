"""実験。観測専用 / READY通知不可 / 売買未使用。手順CQ: 骨組み以外の表し方(勢い・足ごとの向き・言葉)。数える 2,483 行。勝ち負けは読まない。
入る時刻 T までに終わった足だけ。売りは上下を返して、上が入る向き。骨組みの % には混ぜない。決めた数字は全部 AI の仮。
 勢い: 5分足 (終値 − 6本前の終値) ÷ その足の ATR を、直前 24 本。1分足は 5本前との差を 15 本。
 向き: 週・日・4時間・1時間・15分・5分。最後に終わった足の終値が 20本平均線より入る向き側=○。平均線が 1本前より入る向きへ=○。21本無ければ「-」(分からない)。
 言葉: A→(AとBの真ん中の足)→B→C→D の終値の動き ÷ C の足の5分ATR。1.5未満=横ばい、1.5〜4未満=ゆるい、4以上=急。三角は 始め→真ん中→抜け(ATR は抜けの足)。
 欠け: 使う足の間が空いている=欠け。24時間より長く空く=週末。
python3 -B step_cq_build.py build / cut i n / check / rel"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("v7cqk", HERE / "code/step_bk4_keypoints.py"); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
np, pd, TAB, NS, A = K.np, K.pd, K.TAB, K.NS, K.A
TABLE = TAB / "step_cq_ways.csv.gz"
TFS = ("W", "D", "H4", "H1", "M15", "M5")
N5, K5, N1, K1, SMA = 24, 6, 15, 5, 20
M5C = [f"m5_{i:02d}" for i in range(N5)]
M1C = [f"m1_{i:02d}" for i in range(N1)]
MIN = np.timedelta64(1, "m")
CUT = "2023-02-01"


def read(f):
    return K.read(f)


def prep_m1(m1):
    h, l, c = (m1[k].values.astype(float) for k in ("BidHigh", "BidLow", "BidClose")); pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return dict(end=m1.t.values.astype("datetime64[ns]") + MIN, c=c, atr=pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values)


def word(v):
    return "横ばい" if abs(v) < 1.5 else ("急な" if abs(v) >= 4 else "ゆるい") + ("上げ" if v > 0 else "下げ")


def flag(end, i0, i1, step):
    d = np.diff(end[i0:i1 + 1])
    return "週末" if (d > np.timedelta64(24, "h")).any() else "欠け" if (d > step * MIN).any() else ""


def momentum(end, c, atr, T, sg, n, k, step):
    e = int(np.searchsorted(end, T, "right")); j = np.arange(e - n, e)
    if j[0] - k < 0: return [""] * n, "足りない"
    return [f"{v:.4f}" for v in sg * (c[j] - c[j - k]) / atr[j]], flag(end, j[0] - k, e - 1, step)


def inputs():
    main = read("step_bp_main.csv")
    return dict(main=main.set_index("id", drop=False), pts=read("step_co_points.csv.gz").set_index("id"), tri=read("step_cj_tri.csv.gz").set_index("id"))


def row(d, m, I, i):
    q = I["main"].loc[i]; sg = 1 if q["side"] == "買い" else -1; T = NS(q["入る時刻_utc"]); tri = q["形"] == "c"
    end5 = d.end["M5"]; c5 = d.arr["M5"][3]; atr5 = d.X["atr"]["M5"]
    o = dict(id=i, 形="三角" if tri else "線", 向き=q["side"], 入る時刻_utc=q["入る時刻_utc"])
    v, f = momentum(end5, c5, atr5, T, sg, N5, K5, 5); o.update(zip(M5C, v)); o["m5_flag"] = f
    v, f = momentum(m["end"], m["c"], m["atr"], T, sg, N1, K1, 1); o.update(zip(M1C, v)); o["m1_flag"] = f
    pos, slope = "", ""
    for tf in TFS:
        end = d.end[tf]; c = d.arr[tf][3]; e = int(np.searchsorted(end, T, "right"))
        if e < SMA + 1: pos += "-"; slope += "-"; continue
        a = c[e - SMA:e].mean()
        pos += "○" if sg * (c[e - 1] - a) > 1e-9 else "×"; slope += "○" if sg * (c[e - 1] - c[e - 1 - SMA]) > 1e-9 else "×"      # 平均線の傾き = 今の終値と20本前の差(同じ値は×)
    o["pos_str"], o["slope_str"] = pos, slope
    at = lambda t: int(np.searchsorted(end5, NS(t), "left"))
    o["skel_ok"] = ""; o["words"] = ""; o["word_flag"] = ""; js = None
    if tri:
        t = I["tri"].loc[i]; a, b = at(t.start_t), at(t.break_t); js = [(a, (a + b) // 2), ((a + b) // 2, b)]; ref, first, last = b, a, b
        o["skel_ok"] = "三角(画像だけ)"
    else:
        p = I["pts"].loc[i]
        if p.ok != "○": o["skel_ok"] = "比べられない(4点が無い)"
        else:
            a, b, cc, dd = (at(p[f"{k}_t"]) for k in "ABCD"); h = (a + b) // 2
            js = [(a, h), (h, b), (b, cc), (cc, dd)]; ref, first, last = cc, a, dd
            o["skel_ok"] = "比べられない(AとBが同じ足)" if a == b else "○"
    if js:
        assert end5[last] <= T
        o["words"] = " → ".join(word(sg * (c5[y] - c5[x]) / atr5[ref]) for x, y in js); o["word_flag"] = flag(end5, first, last, 5)
    return o


HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CQ: 骨組み以外の表し方。入る時刻までに終わった足だけ。上が入る向き。区切りの数字は全部 AI の仮。勝ち負けは読んでいない。code/step_cq_build.py\n"


def build():
    m1, _c, d = A.load(); m = prep_m1(m1); I = inputs()
    R = pd.DataFrame([row(d, m, I, i) for i in I["main"].index])
    TABLE.write_bytes(gzip.compress((HEAD + R.to_csv(index=False)).encode(), mtime=0))
    print("行", len(R), R.形.value_counts().to_dict(), "骨組み", R.skel_ok.value_counts().to_dict())
    for c in ("m5_flag", "m1_flag", "word_flag"): print(c, R[c].replace("", "なし").value_counts().to_dict())
    for c in ("pos_str", "slope_str"):
        v = R[c].value_counts(); print(c, "並びの種類", len(v), "分からない行", int(R[c].str.contains("-").sum()), "1回だけの行", int((v == 1).sum()), "多い順", v.head(5).to_dict())
    for f in ("線", "三角"):
        v = R[(R.形 == f) & (R.words != "")].words.value_counts(); print(f, "言葉の種類", len(v), "行", int(v.sum()), "1回しか出ない行", int((v == 1).sum()), "多い順", v.head(4).to_dict())


def cut(i, n):
    m1, _c, _d = A.load(); I = inputs(); R = pd.read_csv(TABLE, comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
    pick = R.id.values[np.random.RandomState(20270109).choice(len(R), 100, replace=False)]; bad, done = [], 0
    for ident in pick[i::n]:
        T = pd.Timestamp(R.入る時刻_utc[ident]); mc = m1[m1.t < T].reset_index(drop=True)
        d2 = A.read.prep(A.read.v5.C(mc, T)); a = row(d2, prep_m1(mc), I, ident); done += 1
        diff = [k for k in a if str(a[k]) != R.at[ident, k]]
        if diff: bad.append((ident, diff[:5]))
    print("後の足を切って", done, "違う行", len(bad), bad[:4])


def check():
    """別の書き方で 200 行。5分・15分・1時間・4時間・日は 1分足から作り直す。作り直せない古い分(日・週の前の年)は元の足の終値を使う。"""
    m1, _c, d = A.load(); R = pd.read_csv(TABLE, comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
    main = read("step_bp_main.csv").set_index("id"); P = read("step_co_points.csv.gz").set_index("id"); Tr = read("step_cj_tri.csv.gz").set_index("id")
    x = m1.set_index("t")
    def bars(rule, off="0min"):
        g = x.resample(rule, closed="left", label="left", offset=off).agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
        g.index = g.index + pd.Timedelta(rule if rule != "1D" else "24h"); return g
    def ny(rule):
        """日足・4時間足の区切りはニューヨーク17時(夏時間で UTC がずれる)。ニューヨーク時刻+7時間の暦で切る。"""
        loc = x.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
        g = x.groupby(loc.floor(rule)).agg({"BidClose": "last"})
        g.index = (g.index + pd.Timedelta("24h" if rule == "1D" else rule) - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
        return g[g.index.notna()]
    def utc_day():
        """日足の区切りは UTC の 22 時で固定(元の足を見た)。"""
        day = (x.index + pd.Timedelta("2h")).floor("1D"); day = day + pd.to_timedelta((day.dayofweek == 6).astype(int), unit="D")      # 日曜の開きは月曜の足
        g = x.groupby(day).agg({"BidClose": "last"}); g.index = g.index + pd.Timedelta("22h"); return g
    def atr(g):
        pc = g.BidClose.shift().fillna(g.BidClose.iloc[0])
        return pd.concat([g.BidHigh - g.BidLow, (g.BidHigh - pc).abs(), (g.BidLow - pc).abs()], axis=1).max(axis=1).ewm(alpha=1 / 14, adjust=False).mean()
    B = {"M5": bars("5min"), "M15": bars("15min"), "H1": bars("1h"), "H4": ny("4h"), "D": utc_day()}
    one = m1.set_index(m1.t + pd.Timedelta("1min"))
    series = {}
    for tf in TFS:
        src = pd.Series(d.arr[tf][3], index=pd.DatetimeIndex(d.end[tf]))
        if tf in B:
            new = B[tf].BidClose; common = new.index.intersection(src.index)
            print(tf, "作り直した終値と元の足", len(common), "違う", int((abs(new[common] - src[common]) > 5e-4).sum()), "元にあって作り直しに無い", int((~src.index[src.index >= new.index[1]].isin(new.index)).sum()))
            src = pd.concat([src[src.index < new.index[1]], new.iloc[1:]])
        series[tf] = src
    a5, a1 = atr(B["M5"]), atr(one)
    pick = R.id.values[np.random.RandomState(20270110).choice(len(R), 200, replace=False)]; bad = {}
    for i in pick:
        q = main.loc[i]; sg = 1 if q["side"] == "買い" else -1; T = pd.Timestamp(q["入る時刻_utc"]); r = R.loc[i]; diff = []
        for cols, g, at_, k in ((M5C, B["M5"], a5, K5), (M1C, one, a1, K1)):
            s = g[g.index <= T].BidClose; v = (sg * s.diff(k) / at_[s.index]).tail(len(cols)).values
            if np.abs(v - r[cols].values.astype(float)).max() > 2e-3: diff.append(cols[0][:2])
        pos = slope = ""
        for tf in TFS:
            s = series[tf][series[tf].index <= T]
            if len(s) < SMA + 1: pos += "-"; slope += "-"; continue
            ma = s.tail(SMA + 1).rolling(SMA).mean()
            pos += "○" if sg * (s.iloc[-1] - ma.iloc[-1]) > 0 else "×"; slope += "○" if sg * ma.diff().iloc[-1] > 1e-9 else "×"
        if pos != r.pos_str: diff.append("pos" + "".join(t for t, u, v in zip(TFS, pos, r.pos_str) if u != v))
        if slope != r.slope_str: diff.append("slope" + "".join(t for t, u, v in zip(TFS, slope, r.slope_str) if u != v))
        if r.words:
            g = B["M5"]
            if q["形"] == "c":
                s = g.loc[pd.Timestamp(Tr.start_t[i]):pd.Timestamp(Tr.break_t[i])]; n = len(s) - 1; pts = [0, n // 2, n]; ref = s.index[-1]
            else:
                s = g.loc[pd.Timestamp(P.A_t[i]):pd.Timestamp(P.D_t[i])]
                ib, ic = (s.index.get_loc(pd.Timestamp(P[f"{k}_t"][i])) for k in "BC"); pts = [0, ib // 2, ib, ic, len(s) - 1]; ref = s.index[ic]
            mv = sg * s.BidClose.iloc[pts].diff().dropna() / a5[ref]
            w = " → ".join("横ばい" if abs(v) < 1.5 else ("急な" if abs(v) >= 4 else "ゆるい") + ("上げ" if v > 0 else "下げ") for v in mv)
            if w != r.words: diff.append("words")
        if diff: bad[i] = diff
    n = {}
    for v in bad.values():
        for k in v: n[k[:5]] = n.get(k[:5], 0) + 1
    print("別の書き方 200 行: 違う行", len(bad), n, list(bad.items())[:6])


# ---------------- 似ている度合い ----------------
class Sim:
    def __init__(self):
        R = pd.read_csv(TABLE, comment="#", dtype=str, keep_default_na=False)
        self.R = R.set_index("id", drop=False); self.ids = R.id.values; self.t = R.入る時刻_utc.values.astype("datetime64[ns]")
        self.X = {"m5": R[M5C].replace("", "nan").values.astype(float), "m1": R[M1C].replace("", "nan").values.astype(float)}
        self.X["m5w"] = self.X["m5"]
        self.W = dict(m5=np.ones(N5), m1=np.ones(N1), m5w=np.r_[np.ones(N5 - 6), 2 * np.ones(6)])
        base = np.flatnonzero((self.t < np.datetime64(CUT)) & ~np.isnan(self.X["m5"]).any(1) & ~np.isnan(self.X["m1"]).any(1))
        g = np.random.default_rng(1); a, b = base[g.integers(0, len(base), (2, 20000))]
        self.base = {n: self.dist(n, x[a], x[b]).mean() for n, x in self.X.items()}; self.n_base = len(base)

    def dist(self, n, a, b):
        return (np.abs(a - b) * self.W[n]).sum(-1) / self.W[n].sum()

    def score(self, i, n="m5"):
        j = int(np.flatnonzero(self.ids == i)[0])
        return 100 * (1 - self.dist(n, self.X[n], self.X[n][j]) / self.base[n])


def rel():
    """5: 線の行どうし(相手は24時間以上前・比べられる行)の組で、骨組み70%以上の組が、他の表し方でも似ているか。"""
    sp2 = importlib.util.spec_from_file_location("v7cqco", HERE / "code/step_co_find.py"); CO = importlib.util.module_from_spec(sp2); sp2.loader.exec_module(CO)
    L = CO.CJF["Lines"](); S = Sim(); R = S.R
    ids = R.id[R.skel_ok == "○"].values; pos = {v: k for k, v in enumerate(L.ids)}; col = np.array([pos[i] for i in ids]); k = np.array([int(np.flatnonzero(S.ids == i)[0]) for i in ids])
    t = S.t[k]; X = {n: S.X[n][k] for n in S.X}
    words = R.words[ids].values; ps = R.pos_str[ids].values; sl = R.slope_str[ids].values
    chars = np.array([list(a + b) for a, b in zip(ps, sl)])
    sk, mo = [], {n: [] for n in X}; same = dict(言葉=[], 向き6=[], 向きと傾き12=[]); match = []
    for a, i in enumerate(ids):
        ok = t < t[a] - np.timedelta64(24, "h")
        if not ok.any(): continue
        sk.append(L.score(i)[0][col][ok].astype(np.float32))
        for n in X: mo[n].append((100 * (1 - S.dist(n, X[n][ok], X[n][a]) / S.base[n])).astype(np.float32))
        same["言葉"].append(words[ok] == words[a]); same["向き6"].append(ps[ok] == ps[a]); same["向きと傾き12"].append((ps[ok] == ps[a]) & (sl[ok] == sl[a]))
        match.append((chars[ok] == chars[a]).sum(1).astype(np.int8))
    sk = np.concatenate(sk); hi = sk >= 70; share = hi.mean()
    print("線の行", len(ids), "組", len(sk), "骨組み70%以上", int(hi.sum()), f"({100 * share:.2f}%)")
    for n, name in (("m5", "勢い5分"), ("m5w", "勢い5分(新しい6本2倍)"), ("m1", "勢い1分")):
        v = np.concatenate(mo[n]); ok = ~np.isnan(v); top = np.nanquantile(v, 1 - share)
        print(f"{name}: 70%以上 全部の組 {100 * (v[ok] >= 70).mean():.2f}% / 骨組み70%以上の組 {100 * (v[hi & ok] >= 70).mean():.2f}%"
              f"  同じ数だけ上から取る(境 {top:.1f}%): 重なり {100 * (v[hi & ok] >= top).mean():.2f}% (でたらめなら {100 * share:.2f}%)  度合いの相関 {np.corrcoef(sk[ok], v[ok])[0, 1]:.3f}")
    for name, v in same.items():
        v = np.concatenate(v); print(f"{name}が同じ: 全部の組 {100 * v.mean():.2f}% / 骨組み70%以上の組 {100 * v[hi].mean():.2f}%")
    v = np.concatenate(match); print(f"向き12個のうち同じ数 平均: 全部 {v.mean():.2f} / 骨組み70%以上 {v[hi].mean():.2f}")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "cut": cut(int(sys.argv[2]), int(sys.argv[3]))
    else: dict(build=build, check=check, rel=rel)[mode]()
