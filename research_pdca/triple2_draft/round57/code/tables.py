"""57回目: collect.py の pickle から回数の表。成績は計算しない。   python tables.py <直す前のフォルダ> <直した後のフォルダ>
日と週の数え方、別々の押し(bottom)、同じドルの向きを1つにする数え方は 53・55回目と同じ。"""
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
DATA = HERE.parents[3] / "data/ohlc/fxcm_m1"
BEFORE, AFTER = Path(sys.argv[1]), Path(sys.argv[2])
LABEL = "所有者に確認中(ほかの通貨を見てよいか)"
PAIRS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
CONDS = (("base", "今のまま"), ("deep786", "問1が「入る」"), ("per_low", "問2が「入る」"), ("both", "両方「入る」"))
LISTS = (("小さい波", "small", 1, (("near", "近い線"), ("far", "波の端"))), ("大きい波", "big", 4, (("ver1", "版1"), ("ver2", "版2"))))


def days_weeks():
    parts = []
    for y in range(2022, 2026):
        t = pd.to_datetime(pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz", usecols=["DateTime"]).DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(t[(t >= "2022-01-01") & (t < "2025-07-01")])
    c = pd.concat(parts).dt.normalize().value_counts()
    d = pd.DatetimeIndex(sorted(c[c >= 600].index))
    return len(d), len(set((d - pd.to_timedelta(d.weekday, unit="D")).strftime("%Y-%m-%d")))


ND, NW = days_weeks()


def load(folder, wave, cond, pair, key):
    if wave == "big" and cond == "deep786":            # 大きい波の帯はもう 78.6%
        cond = "base"
    d = pickle.loads((folder / f"{wave}_{cond}_{pair}.pkl").read_bytes())[key]
    return d.assign(pair=pair)


def merge(d, hours):
    """同じドルの向き(ユーロ円は別)で hours 時間以内は1つ。"""
    sg = [1 if s == "long" else -1 for s in d.side]
    key = [f"EURJPY{s}" if p == "EURJPY" else f"USD{s if p == 'USDJPY' else -s}" for p, s in zip(d.pair, sg)]
    d = d.assign(t=pd.to_datetime(d.time), key=key).sort_values(["t", "pair"], kind="stable")
    last, keep = {}, []
    for t, k in zip(d.t, d.key):
        ok = k not in last or t - last[k] > pd.Timedelta(hours=hours)
        keep.append(ok)
        if ok:
            last[k] = t
    return d[keep]


def row(d, **head):
    n, p = len(d), len(set(zip(d.pair, d.side, d.bottom)))
    return dict(head, 入り=n, 別々の押し=p, 入り_一日=round(n / ND, 3), 入り_週=round(n / NW, 2), 押し_一日=round(p / ND, 3), 押し_週=round(p / NW, 2))


def main():
    print(ND, "日", NW, "週")
    fix, one, five, waves = [], [], [], []
    for wave, w, hours, keys in LISTS:
        for key, name in keys:
            for when, folder in (("直す前", BEFORE), ("直した後", AFTER)):
                fix.append(row(load(folder, w, "base", "USDJPY", key), 波=wave, 一覧=name, 時=when))
            for cond, cname in CONDS:
                got = [load(AFTER, w, cond, p, key) for p in PAIRS]
                one.append(row(got[0], 波=wave, 一覧=name, 条件=cname))
                allp = pd.concat(got, ignore_index=True)
                for p, d in zip(PAIRS, got):
                    five.append(row(d, 注=LABEL, 波=wave, 一覧=name, 条件=cname, 通貨=p))
                five.append(row(allp, 注=LABEL, 波=wave, 一覧=name, 条件=cname, 通貨="5通貨 そのまま足した"))
                five.append(row(merge(allp, hours), 注=LABEL, 波=wave, 一覧=name, 条件=cname, 通貨="5通貨 同じドルの向きを1つに"))
    for key in ("ver1", "ver2"):                        # 大きい波: 1つの波に何回入るか
        base = load(AFTER, "big", "base", "USDJPY", key)
        got = load(AFTER, "big", "per_low", "USDJPY", key)
        old = set(zip(base.time, base.side, base.kind))
        got = got.assign(added=[(a, b, c) not in old for a, b, c in zip(got.time, got.side, got.kind)])
        for (side, start, end), g in got.groupby(["side", "wave_start_h4", "end_i"], sort=False):
            g = g.sort_values("i")
            waves.append(dict(一覧=key, 向き=side, 最初の入り=g.time.iloc[0], 最後の入り=g.time.iloc[-1], 今のままの入り=int((~g.added).sum()),
                              増えた入り=int(g.added.sum()), 入りの合計=len(g), 別々の押し=g.bottom.nunique(), 波の始まり=g.wave_start.iloc[0], 波の端=g.wave_end.iloc[0]))
        print(key, "入り", len(got), "増えた", int(got.added.sum()), "波の数", got.groupby(["side", "wave_start_h4", "end_i"]).ngroups,
              "(始まりが同じ波をまとめると", got.groupby(["side", "wave_start_h4"]).ngroups, ")")
    for name, rows in (("counts_fix.csv", fix), ("counts.csv", one), ("pairs.csv", five), ("waves.csv", waves)):
        t = pd.DataFrame(rows)
        t.to_csv(OUT / name, index=False, encoding="utf-8-sig")
        print(f"--- {name}")
        t = t.drop(columns=["注"], errors="ignore")
        if name == "pairs.csv":
            t = t[t.通貨.str.startswith("5通貨")]
        if name == "waves.csv":
            t = t[t.入りの合計 > 1]
        print(t.to_string(index=False))


if __name__ == "__main__":
    main()
