"""ボリンジャー第 80 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
PREREG_r80.md:全部の時刻の表(alldata_5m の time_utc)に付けるバンドの状態の列を作る。勝ち負けの列は読まない・書かない。
足は Bid の 1 分足から作る 5 分足・1 時間足。時刻 T では T までに閉じた足だけ(足の開始 + 長さ <= T)。向きはそろえていない(生の符号)。
バンド:20 本平均 ± 2 × 標準偏差(母集団)。幅の比 = 今の幅 ÷ 今を含む直近 100 本の幅の中央値。
bars_since = 自分の足のバンド(2σ)の外で閉じた一番近い足が何本前か(今の足 = 0、無い・999 超 = 999)。walk = 今の足まで続けて ±1σ の外で閉じた本数。
最後に 20 行を、別の書き方(ループ)で 1 分足から計算し直して突き合わせる。
  python3 -B research_pdca/bb_playbook/code/r80_bbcols.py"""
import random
import statistics as st
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "research_pdca/v9_maride/tables/alldata_5m.csv.gz"
OUT = ROOT / "research_pdca/bb_playbook/tables/r80_bbcols.csv.gz"
START, CUT = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
COLS = ["m5_z", "m5_width_pips", "m5_width_ratio", "m5_bars_since_up", "m5_bars_since_dn", "m5_walk_up", "m5_walk_dn",
        "h1_z", "h1_width_ratio"]


def times():
    out = []
    for ch in pd.read_csv(SRC, usecols=["time_utc"], chunksize=50000, comment="#"):
        t = pd.to_datetime(ch.time_utc)
        out.append(t[(t >= START) & (t < CUT)])
    return pd.DatetimeIndex(pd.concat(out).drop_duplicates().sort_values())


def closes_1m():
    out = []
    for y in (2022, 2023, 2024):
        for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidClose"], chunksize=20000):
            ch["DateTime"] = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
            out.append(ch[ch.DateTime < CUT])
            if (ch.DateTime >= CUT).any():
                break
    d = pd.concat(out).drop_duplicates("DateTime").sort_values("DateTime").set_index("DateTime").BidClose
    assert d.index[-1] < CUT
    return d


def since(flag):
    i = np.arange(len(flag))
    last = np.maximum.accumulate(np.where(flag, i, -1))
    return np.where(last < 0, 999, np.minimum(i - last, 999))


def run(flag):
    s = pd.Series(flag.astype(int))
    return s.groupby((s == 0).cumsum()).cumsum().values


def bands(m1, minutes):
    c = m1.resample(f"{minutes}min").last().dropna()
    mean, sd = c.rolling(20).mean(), c.rolling(20).std(ddof=0)
    f = pd.DataFrame(index=c.index + pd.Timedelta(minutes=minutes))          # index = 足が閉じた時刻
    f["z"] = ((c - mean) / sd.where(sd > 1e-9)).values
    w = 4 * sd * 100
    f["width_pips"] = w.values
    f["width_ratio"] = (w / w.rolling(100).median()).values
    f["bars_since_up"] = since((c > mean + 2 * sd + 1e-9).values)
    f["bars_since_dn"] = since((c < mean - 2 * sd - 1e-9).values)
    f["walk_up"] = run((c > mean + sd + 1e-9).values)
    f["walk_dn"] = run((c < mean - sd - 1e-9).values)
    return f


def slow(m1, T, minutes):
    """突き合わせ用。T より前の 1 分足だけから足を作り直す。"""
    w = m1.iloc[:m1.index.searchsorted(T)].iloc[-minutes * 2500:]
    bars = {}
    for t, v in zip(w.index, w.values):
        bars[t.floor(f"{minutes}min")] = v
    c = [v for s, v in bars.items() if s + pd.Timedelta(minutes=minutes) <= T]
    def band(k):                                   # k 本前の足
        x = c[len(c) - k - 20:len(c) - k]
        return x[-1], st.fmean(x), st.pstdev(x)
    v, m, s = band(0)
    widths = [4 * band(k)[2] * 100 for k in range(100)]
    r = dict(z=(v - m) / s, width_pips=widths[0], width_ratio=widths[0] / st.median(widths))
    for nm, sg in (("up", 1), ("dn", -1)):
        k = 0
        while k < 999:
            v, m, s = band(k)
            if sg * (v - m) > 2 * s + 1e-9:
                break
            k += 1
        r[f"bars_since_{nm}"] = k
        k = 0
        while True:
            v, m, s = band(k)
            if not sg * (v - m) > s + 1e-9:
                break
            k += 1
        r[f"walk_{nm}"] = k
    return r


def main():
    T = times()
    m1 = closes_1m()
    out = pd.DataFrame({"time_utc": T})
    for minutes, pre, use in ((5, "m5", COLS[:7]), (60, "h1", COLS[7:])):
        f = bands(m1, minutes)
        j = f.index.searchsorted(T, side="right") - 1
        assert (j >= 0).all() and (f.index[j] <= T).all()
        for col in use:
            out[col] = f[col.split("_", 1)[1]].values[j]
    for c in ("m5_z", "m5_width_ratio", "h1_z", "h1_width_ratio"):
        out[c] = out[c].round(4)
    out["m5_width_pips"] = out.m5_width_pips.round(2)
    out.to_csv(OUT, index=False)
    print("rows", len(out), "first", T[0], "last", T[-1])
    print("columns", ",".join(out.columns))
    print("empty", {k: int(v) for k, v in out.isna().sum().items() if v})

    got = pd.read_csv(OUT)
    picks = sorted(random.Random(80).sample(range(len(got)), 20))
    bad = []
    for i in picks:
        a = slow(m1, T[i], 5)
        w = m1.iloc[:m1.index.searchsorted(T[i])].iloc[-60 * 300:]
        hc = w.groupby(w.index.floor("60min")).last()
        hc = list(hc[hc.index + pd.Timedelta(minutes=60) <= T[i]].values)
        wd = [4 * st.pstdev(hc[len(hc) - k - 20:len(hc) - k]) for k in range(100)]
        ref = {f"m5_{k}": v for k, v in a.items()}
        ref["h1_z"] = (hc[-1] - st.fmean(hc[-20:])) / st.pstdev(hc[-20:])
        ref["h1_width_ratio"] = wd[0] / st.median(wd)
        tol = {"m5_width_pips": 0.006}
        bad += [(str(T[i]), c, got[c][i], ref[c]) for c in COLS if not abs(got[c][i] - ref[c]) <= tol.get(c, 0.0002)]
    print("checked rows", len(picks), "mismatched rows", len({b[0] for b in bad}))
    for b in bad[:10]:
        print(" ", b)


if __name__ == "__main__":
    main()
