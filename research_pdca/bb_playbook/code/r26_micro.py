"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 26 回:入る直前の 1 分足の動き。入る分より前の足だけ読む。勝ち負け・pips の結果は計算しない。
  名前 M01..M39 は RandomState(26) で並べ替え。対応は tables/r26_key.csv(画面に出さない)。
  python -B r26_micro.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r18_follow2y as r18                                                  # noqa: E402
from signals import TABLES, JST, PIP, np, pd                                # noqa: E402

MIN = pd.Timedelta(minutes=1)
NOTE = ("# experiment only. Bid 1-min bars strictly before the entry minute; + = trade direction; pips. "
        "move_Nm=last close minus close N min earlier; range_Nm=high-low; last5_dir=of last 5 1m closes, number moving with trade; "
        "from_extreme_Nm=adverse extreme (buy: lowest low) of last N min to entry price, minutes_since=entry time minus that bar; "
        "m5_higher_low=last two confirmed 5m swing lows (2 bars each side) in last 3h, later higher (sell: highs, later lower); "
        "spike_15m=range_15m >= 3 x median 15m-bin range of the 24h before those 15 min; spread_pips=Ask-Bid close of minute-1; "
        "hour_jst=hour of entry; dist_to_stop_pips/target=entry to s4/target_b")


def load():
    """-> (2024-02-01 より前の 1 分足, micro 順の回)。"""
    m1 = r18.read_long()                        # 2022-2024 のみ。2024-02-01 以降は読んだ直後に捨てる
    assert m1.t.max() < pd.Timestamp("2024-02-01")
    e = pd.read_csv(TABLES / "r23_path.csv", comment="#",
                    usecols=["picture", "row", "side", "entry_utc", "entry", "s4", "target_b"])
    assert len(e) == 39
    e = e.iloc[np.random.RandomState(26).permutation(len(e))].reset_index(drop=True)
    e.insert(0, "micro", [f"M{i + 1:02d}" for i in range(len(e))])
    e["t"] = pd.to_datetime(e.entry_utc)
    return m1.set_index("t"), e


def bars(f, minutes):
    return f.resample(f"{minutes}min").agg(dict(bo="first", bh="max", bl="min", bc="last")).dropna()


def measure(m1, q):
    sg, T = (1 if q.side == "buy" else -1), q.t
    b = m1.iloc[:m1.index.searchsorted(T)]      # 入る分より前だけ
    b = b[b.index >= T - pd.Timedelta(days=4)]
    last = lambda n: b[b.index >= T - n * MIN]
    rec = dict(micro=q.micro)
    for n in (15, 60, 240):
        then = b.bc[b.index <= T - (n + 1) * MIN].iat[-1]
        rec[f"move_{n}m"] = round(sg * (b.bc.iat[-1] - then) / PIP, 1)
    for n in (15, 60):
        rec[f"range_{n}m"] = round((last(n).bh.max() - last(n).bl.min()) / PIP, 1)
    rec["last5_dir"] = int((sg * np.diff(b.bc.values[-6:]) > 1e-9).sum())
    for n in (60, 240):
        v = last(n).bl if sg > 0 else last(n).bh
        x = v.min() if sg > 0 else v.max()
        rec[f"from_extreme_{n}m"] = round(sg * (q.entry - x) / PIP, 1)
        rec[f"minutes_since_extreme_{n}m"] = int((T - v[v == x].index[-1]) / MIN)
    f = bars(last(180), 5)
    s = (f.bl if sg > 0 else -f.bh).values
    sw = [s[i] for i in range(2, len(s) - 2) if s[i] < min(s[i - 2], s[i - 1], s[i + 1], s[i + 2])]
    rec["m5_higher_low"] = int(len(sw) >= 2 and sw[-1] > sw[-2])
    end = T - 15 * MIN
    prev = bars(b[(b.index >= end - pd.Timedelta(hours=24)) & (b.index < end)], 15)
    med = (prev.bh - prev.bl).median() / PIP
    rec["spike_15m"] = int(rec["range_15m"] >= 3 * med)
    rec["spread_pips"] = round((b.ac.iat[-1] - b.bc.iat[-1]) / PIP, 1)
    rec["hour_jst"] = (T + JST).hour
    rec["dist_to_stop_pips"] = round(sg * (q.entry - q.s4) / PIP, 1)
    rec["dist_to_target_pips"] = round(sg * (q.target_b - q.entry) / PIP, 1)
    rec["picture"] = q.picture
    info = dict(prev_bins=len(prev), gap=int((b.index[-1] - b.index[-241]) / MIN) - 240, last_age=int((T - b.index[-1]) / MIN))
    return rec, info


def main():
    m1, e = load()
    got = [measure(m1, q) for q in e.itertuples()]
    out = pd.DataFrame([r for r, _ in got])
    with open(TABLES / "r26_micro.csv", "w", encoding="utf-8") as f:
        f.write(NOTE + "\n")
        out.to_csv(f, index=False)
    e[["micro", "picture"]].to_csv(TABLES / "r26_key.csv", index=False)
    print(len(out), "median", out[["move_60m", "from_extreme_60m", "range_60m"]].median().round(1).to_dict())
    print("m5_higher_low", out.m5_higher_low.sum(), "spike_15m", out.spike_15m.sum())
    i = pd.DataFrame([i for _, i in got])
    print("prev 15m bins min", i.prev_bins.min(), "n<80:", (i.prev_bins < 80).sum(), "| missing min in last 240 bars max", i.gap.max(),
          "n>30:", (i.gap > 30).sum(), "| last bar age max", i.last_age.max())
    print(out.drop(columns=["micro", "picture"]).describe().loc[["min", "max"]].T.to_string())


if __name__ == "__main__":
    main()
