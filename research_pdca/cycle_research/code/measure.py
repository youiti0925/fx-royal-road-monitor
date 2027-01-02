"""周期があるかの測定。売買の成績(入る・勝ち負け・利益)は一切計算しない。
データ: data/ohlc/fxcm_m1/ の USDJPY 2022-01-01 から 2025-07-01 の手前まで。
下の数字(くびれの幅、ATR 倍率、向きの決め方、判定の線)は全部 AI の仮定。
再実行: python3 measure.py  (結果は ../measure.csv と ../measure_detail.json)
"""
import gzip, json, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np, pandas as pd
from scipy.ndimage import minimum_filter1d
from scipy.signal import lfilter

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]
N_SUR = 200
TFS = ["M5", "M15", "H1", "H4", "D1"]
CLAIMS = {"M5": [(50, 100)], "M15": [], "H1": [(80, 120)], "H4": [(60, 80)], "D1": [(35, 45), (18, 22)]}
ZZ = [2, 3, 6, 10]
# 判定の線(結果を見る前に決めた。AI の仮定)
CUT_SPEC, CUT_CONC = 99.0, 97.5


def load():
    frames = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz")
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        frames.append(pd.DataFrame({k: (d["Bid" + k] + d["Ask" + k]) / 2 for k in ("Open", "High", "Low", "Close")}))
    m = pd.concat(frames).sort_index()
    m = m[~m.index.duplicated()]
    return m[(m.index >= "2022-01-01") & (m.index < "2025-07-01")]


def bars(m, tf):
    # 時刻は UTC とみなし、ニューヨーク 17 時を 1 日の区切りにする
    t = m.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    rule = {"M5": "5min", "M15": "15min", "H1": "1h", "H4": "4h", "D1": "1D"}[tf]
    x = m.set_axis(t).resample(rule).agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    return x[x.index.dayofweek < 5]


def to_parts(x):
    o, h, l, c = (np.log(x[k].to_numpy()) for k in ("Open", "High", "Low", "Close"))
    gap = o - np.r_[o[0], c[:-1]]
    return np.array([gap, h - o, l - o, c - o]), o[0]


def from_parts(p, o0):
    gap, h, l, cl = p
    c = o0 + np.cumsum(gap + cl)
    o = c - cl
    return o + h, o + l, c


def surrogate(p, kind, rng):
    if kind == "sign":   # 各足の大きさと時刻はそのまま、上下の向きだけコイン投げ
        f = rng.random(p.shape[1]) < 0.5
        q = p.copy()
        q[0, f], q[1, f], q[2, f], q[3, f] = -p[0, f], -p[2, f], -p[1, f], -p[3, f]
        return q
    return p[:, rng.permutation(p.shape[1])]   # 足の順番を混ぜる


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return lfilter([1 / n], [1, -(1 - 1 / n)], tr, zi=[tr[0] * (1 - 1 / n)])[0]


def pivots(v, n):
    """v の谷(左右 n 本で一番低い)。同じ値が続く時は最初の 1 本。"""
    mn = minimum_filter1d(v, 2 * n + 1, mode="nearest")
    idx = np.flatnonzero(v == mn)
    idx = idx[(idx >= n) & (idx < len(v) - n)]
    if len(idx) > 1:
        keep = np.r_[True, (np.diff(idx) > n) | (v[idx[1:]] != v[idx[:-1]])]
        idx = idx[keep]
    return idx


def zigzag(h, l, a, k):
    lows, highs = [], []
    hl, ll, al = h.tolist(), l.tolist(), (a * k).tolist()
    up, ei, ev = True, 0, hl[0]
    for i in range(1, len(hl)):
        if up:
            if hl[i] > ev:
                ei, ev = i, hl[i]
            elif ev - ll[i] > al[i]:
                highs.append(ei); up, ei, ev = False, i, ll[i]
        else:
            if ll[i] < ev:
                ei, ev = i, ll[i]
            elif hl[i] - ev > al[i]:
                lows.append(ei); up, ei, ev = True, i, hl[i]
    return np.array(lows[1:]), np.array(highs[1:])


def direction(c, n=100, k=20):
    """+1 = n 本平均が k 本前より上、-1 = 下、0 = 判定前"""
    s = pd.Series(c).rolling(n).mean().to_numpy()
    d = np.zeros(len(c))
    d[k:] = np.nan_to_num(np.sign(s[k:] - s[:-k]))
    return d


def swing_stats(h, l, c, tf):
    a, d = atr(h, l, c), direction(c)
    det = {"pivot5": (pivots(l, 5), pivots(-h, 5))}
    for k in ZZ:
        det[f"zz{k}"] = zigzag(h, l, a, k)
    for lo, hi in CLAIMS[tf]:
        n = lo // 3
        det[f"win{n}"] = (pivots(l, n), pivots(-h, n))
    out = {}
    for name, (lows, highs) in det.items():
        for side, ix in (("low", lows), ("high", highs)):
            if len(ix) < 3:
                continue
            dist, end = np.diff(ix), d[ix[1:]]
            start = d[ix[:-1]]
            for reg, mask in (("all", np.ones(len(dist), bool)), ("up", (end > 0) & (start > 0)), ("down", (end < 0) & (start < 0))):
                v = dist[mask]
                if len(v) < 10:
                    continue
                med = float(np.median(v))
                key = f"{name}|{side}|{reg}"
                out[key + "|n"] = len(v)
                out[key + "|median"] = med
                out[key + "|p25"] = float(np.percentile(v, 25))
                out[key + "|p75"] = float(np.percentile(v, 75))
                out[key + "|within25"] = float(np.mean(abs(v - med) <= 0.25 * med))
                for lo, hi in CLAIMS[tf]:
                    out[key + f"|claim{lo}-{hi}"] = float(np.mean((v >= lo) & (v <= hi)))
    return out


def spec_setup(tf):
    return (100, 100, 512) if tf == "D1" else (200, 200, 1600)   # 平均の本数, 一番長い周期, 区切りの長さ


def spectra(c, tf):
    w, pmax, seg = spec_setup(tf)
    seg = min(seg, len(c) // 2)
    y = np.log(c)
    y = y - pd.Series(y).rolling(w + 1, center=True).mean().to_numpy()
    y = y[~np.isnan(y)]
    # 周波数の形(Welch)
    han = np.hanning(seg)
    P = 0
    for s in range(0, len(y) - seg + 1, seg // 2):
        z = y[s:s + seg]
        P = P + abs(np.fft.rfft((z - z.mean()) * han, 4 * seg)) ** 2
    per = 4 * seg / np.arange(1, len(P))
    sel = (per >= 10) & (per <= pmax)
    P = P[1:][sel] / P[1:].sum()
    # 自己相関
    y = y - y.mean()
    F = np.fft.rfft(y, 2 * len(y))
    r = np.fft.irfft(abs(F) ** 2)[:pmax + 1]
    return per[sel], P, (r / r[0])[10:]


def ehlers(c):
    """自己相関ピリオドグラム(Ehlers の方法を AI が記憶から実装。原典の本とは照合していない)。周期は 10-48 本の中から選ぶ。"""
    x = np.log(c) * 100
    al = (np.cos(.707 * 2 * np.pi / 48) + np.sin(.707 * 2 * np.pi / 48) - 1) / np.cos(.707 * 2 * np.pi / 48)
    hp = lfilter((1 - al / 2) ** 2 * np.array([1, -2, 1]), [1, -2 * (1 - al), (1 - al) ** 2], x - x[0])
    a1 = np.exp(-1.414 * np.pi / 10); b1 = 2 * a1 * np.cos(1.414 * np.pi / 10)
    c2, c3 = b1, -a1 * a1
    f = lfilter([(1 - c2 - c3) / 2] * 2, [1, -c2, -c3], hp)
    s = pd.Series(f)
    R = np.zeros((len(c), 49))
    for lag in range(3, 49):
        R[:, lag] = np.nan_to_num(s.rolling(48).corr(s.shift(lag)).to_numpy())
    per = np.arange(10, 49)
    lags = np.arange(3, 49)
    ang = 2 * np.pi * np.outer(lags, 1 / per)
    sq = (R[:, 3:] @ np.cos(ang)) ** 2 + (R[:, 3:] @ np.sin(ang)) ** 2
    sm = lfilter([0.2], [1, -0.8], sq ** 2, axis=0)
    mx = lfilter([1], [1], sm, axis=0).max(axis=1)
    g, m = np.zeros(len(c)), 0.0
    for i, v in enumerate(mx.tolist()):
        m = max(v, 0.991 * m); g[i] = m
    pw = sm / np.where(g > 0, g, 1)[:, None]
    pw = np.where(pw >= 0.5, pw, 0)
    den = pw.sum(axis=1)
    dc = np.where(den > 0, (pw @ per) / np.where(den > 0, den, 1), np.nan)
    return pd.Series(dc).ffill().to_numpy()[200:]


def dc_stats(dc):
    dc = dc[~np.isnan(dc)]
    med = float(np.median(dc))
    runs, s = [], 0
    v = dc.tolist()
    for i in range(1, len(v)):
        if abs(v[i] - v[s]) > 0.2 * v[s]:
            runs.append(i - s); s = i
    return {"dc|median": med, "dc|p25": float(np.percentile(dc, 25)), "dc|p75": float(np.percentile(dc, 75)),
            "dc|within25": float(np.mean(abs(dc - med) <= 0.25 * med)),
            "dc|stay_bars": float(np.median(runs)), "dc|stay_in_cycles": float(np.median(runs)) / med}


def one(job):
    p, o0, tf, kind, seed = job
    if kind != "real":
        p = surrogate(p, kind, np.random.default_rng(seed))
    h, l, c = from_parts(p, o0)
    h, l, c = np.exp(h), np.exp(l), np.exp(c)
    st = swing_stats(h, l, c, tf)
    st.update(dc_stats(ehlers(c)))
    per, P, r = spectra(c, tf)
    return st, P, r, per


def pct(real, sur):
    sur = np.asarray(sur)
    return 100 * (np.mean(sur < real) + 0.5 * np.mean(sur == real))


def maxz(real, sur):
    mu, sd = sur.mean(0), sur.std(0) + 1e-12
    zr = (real - mu) / sd
    zs = ((sur - mu) / sd).max(1)
    return int(np.argmax(zr)), float(zr.max()), pct(zr.max(), zs)


def main():
    m = load()
    print("M1", len(m), m.index.min(), m.index.max(), flush=True)
    rows, detail = [], {}
    with Pool(4) as pool:
        for tf in TFS:
            x = bars(m, tf)
            p, o0 = to_parts(x)
            st, P, r, per = one((p, o0, tf, "real", 0))
            d = {"bars": len(x)}
            for kind in ("sign", "shuffle"):
                res = pool.map(one, [(p, o0, tf, kind, 1000 * TFS.index(tf) + i + (kind == "shuffle") * 500) for i in range(N_SUR)], chunksize=2)
                for key, v in st.items():
                    sv = [s[0][key] for s in res if key in s[0]]
                    if key.endswith("|n") or len(sv) < 100:
                        continue
                    rows.append(dict(tf=tf, null=kind, key=key, real=v, n=st.get(key.rsplit("|", 1)[0] + "|n", ""),
                                     sur_median=np.median(sv), sur_p2_5=np.percentile(sv, 2.5), sur_p97_5=np.percentile(sv, 97.5), percentile=pct(v, sv)))
                i, z, q = maxz(P, np.array([s[1] for s in res]))
                d[f"spec_{kind}"] = dict(period=float(per[i]), z=z, percentile=q)
                i, z, q = maxz(r, np.array([s[2] for s in res]))
                d[f"acf_{kind}"] = dict(lag=i + 10, z=z, percentile=q, acf=float(r[i]))
                print(tf, kind, d[f"spec_{kind}"], d[f"acf_{kind}"], flush=True)
            # 検出できるかの確認: でたらめの値段に、決まった周期の波を足して同じ検査にかける
            rng = np.random.default_rng(7)
            res = [spectra(np.exp(from_parts(surrogate(p, "sign", rng), o0)[2]), tf) for _ in range(N_SUR)]
            SP = np.array([s[1] for s in res])
            h, l, c = from_parts(p, o0)
            a = np.median(atr(np.exp(h), np.exp(l), np.exp(c)) / np.exp(c))
            period = {"M5": 75, "M15": 60, "H1": 100, "H4": 70, "D1": 40}[tf]
            det = {}
            for amp in (0.5, 1, 2, 4, 8):
                hit = []
                for j in range(20):
                    base = from_parts(surrogate(p, "sign", np.random.default_rng(90000 + j)), o0)[2]
                    # 周期の長さは毎回少しずつ変える(標準偏差 10%)
                    lens = np.maximum(10, np.random.default_rng(j).normal(period, period * 0.1, len(base) // 10))
                    ph = np.interp(np.arange(len(base)), np.r_[0, np.cumsum(lens)], 2 * np.pi * np.arange(len(lens) + 1))
                    hit.append(maxz(spectra(np.exp(base + amp * a * np.sin(ph)), tf)[1], SP)[2] >= CUT_SPEC)
                det[str(amp)] = float(np.mean(hit))
            d["detect"] = dict(period=period, atr_pips_approx=float(a * x.Close.median() * 100), rate_by_amp_in_atr=det)
            # 参考: 値動きの「大きさ」の周期
            rg = np.log(x.High / x.Low).to_numpy()
            def pg(v):
                F = abs(np.fft.rfft(v - v.mean())) ** 2
                per_ = len(v) / np.arange(1, len(F)); s = (per_ >= 5) & (per_ <= 600)
                return per_[s], F[1:][s] / F[1:].sum()
            pr, F = pg(rg)
            sm = [pg(np.random.default_rng(i).permutation(rg))[1].max() for i in range(N_SUR)]
            d["range_cycle"] = dict(period=float(pr[F.argmax()]), times_over_chance_max=float(F.max() / max(sm)))
            d["ehlers"] = {k: v for k, v in st.items() if k.startswith("dc|")}
            detail[tf] = d
            print(tf, d["detect"], d["range_cycle"], flush=True)
    pd.DataFrame(rows).to_csv(OUT / "measure.csv", index=False, float_format="%.4g")
    (OUT / "measure_detail.json").write_text(json.dumps(detail, indent=1))


if __name__ == "__main__":
    main()
