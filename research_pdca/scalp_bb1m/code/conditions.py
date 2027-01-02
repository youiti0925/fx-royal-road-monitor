"""実験。観測専用 / READY通知不可 / 売買未使用。
記録だけの列(止めない。A24-A27)を全部の合図に足して、分布を出す。出方・結果は読まない。  python -B conditions.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from signals import TABLES, PIP, load, indicators, write, pd, np   # noqa: E402

COLS = ["m5_dir", "m5_with", "pull_depth", "bars_since_extreme", "stop_vs_noise", "sma200_slope", "band_w_vs_spread"]
NUM = COLS[2:]


class Context:
    """d(1分足)だけから作る。どの値も判断の足 k の終わりまでの足だけを使う。"""

    def __init__(self, d):
        self.d = d
        self.sma200 = indicators(d)["sma200"]
        m5 = d.set_index("t")[["o", "h", "l", "c"]].resample("5min").agg(dict(o="first", h="max", l="min", c="last")).dropna()
        m5["sma20"] = m5.c.rolling(20).mean()
        self.m5 = m5
        self.end = (m5.index + pd.Timedelta(minutes=5)).values
        h, l = m5.h.values, m5.l.values
        j = range(2, len(m5) - 2)
        self.tops = np.array([i for i in j if h[i] > h[i - 2:i].max() and h[i] >= h[i + 1:i + 3].max()], dtype=int)
        self.bottoms = np.array([i for i in j if l[i] < l[i - 2:i].min() and l[i] <= l[i + 1:i + 3].min()], dtype=int)

    def m5_at(self, k):
        """(閉じた5分足の本数, 確定した直近2つの山, 直近2つの谷, 向き)"""
        n = int(np.searchsorted(self.end, (self.d.t.iat[k] + pd.Timedelta(minutes=1)).to_datetime64(), "right"))
        top = self.tops[:np.searchsorted(self.tops, n - 3, "right")][-2:]      # 右2本が閉じた物だけ
        bot = self.bottoms[:np.searchsorted(self.bottoms, n - 3, "right")][-2:]
        way = "none"
        if len(top) == 2 and len(bot) == 2:
            dh = self.m5.h.values[top[1]] - self.m5.h.values[top[0]]
            dl = self.m5.l.values[bot[1]] - self.m5.l.values[bot[0]]
            way = "up" if dh > 0 and dl > 0 else ("down" if dh < 0 and dl < 0 else "none")
        return n, top, bot, way

    def columns(self, k, side, stop_pips, u2, l2, spread_pips):
        sg = 1 if side == "buy" else -1
        way = self.m5_at(k)[3]
        hi, lo = (self.d.h.values, self.d.l.values) if sg > 0 else (-self.d.l.values, -self.d.h.values)
        a = k - 60
        iH = k - 1 - int(np.argmax(hi[a:k][::-1]))
        H = hi[iH]
        L0 = lo[iH - 60:iH].min()
        depth = (H - lo[iH + 1:k + 1].min()) / (H - L0) if H > L0 else np.nan
        noise = float(np.median(self.d.h.values[a:k] - self.d.l.values[a:k]))
        noise = noise if noise > 1e-9 else np.nan
        return dict(m5_dir=way,
                    m5_with="？" if way == "none" else ("○" if (way == "up") == (sg > 0) else "×"),
                    pull_depth=depth, bars_since_extreme=k - iH,
                    stop_vs_noise=stop_pips / (noise / PIP),
                    sma200_slope=sg * (self.sma200[k] - self.sma200[k - 30]) / noise,
                    band_w_vs_spread=(u2 - l2) / PIP / spread_pips if spread_pips > 1e-9 else np.nan)


def main():
    d = load()
    ctx = Context(d)
    s = pd.read_csv(TABLES / "signals.csv", comment="#")
    s["news_types"] = s.news_types.fillna("")
    index = pd.Series(np.arange(len(d)), index=d.t)
    ks = index[pd.to_datetime(s.trigger_utc)].values
    new = pd.DataFrame([ctx.columns(int(k), r.side, r.stop_pips, r.u2, r.l2, r.spread_pips) for k, r in zip(ks, s.itertuples())])
    out = pd.concat([s, new], axis=1)
    write(out, "signals_3.csv")

    # 先読みの点検:判断の足で切ったデータで同じ値になるか(30件)
    same = 0
    for j in sorted(np.random.RandomState(1).choice(len(s), 30, replace=False)):
        k, r = int(ks[j]), s.iloc[j]
        cut = Context(d.iloc[:k + 1].reset_index(drop=True)).columns(k, r.side, r.stop_pips, r.u2, r.l2, r.spread_pips)
        full = new.iloc[j]
        same += all(cut[c] == full[c] or (c in NUM and np.isclose(cut[c], full[c], equal_nan=True)) for c in COLS)
    print("cut same", same, "/ 30")

    rows = []
    for v in ("close", "wick", "close+wick"):
        sv = out if v == "close+wick" else out[out.break_by == v]
        for c in NUM:
            q = sv[c].quantile([.1, .5, .9])
            rows.append(dict(break_by=v, column=c, value="", n=int(sv[c].notna().sum()), p10=q[.1], median=q[.5], p90=q[.9]))
        for c in ("m5_dir", "m5_with"):
            for val, n in sv[c].value_counts().items():
                rows.append(dict(break_by=v, column=c, value=val, n=int(n)))
    dist = pd.DataFrame(rows)
    write(dist, "distribution_3.csv")
    print(dist.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
