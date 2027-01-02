"""53回目: 5通貨の回数だけ。所有者に確認中(ほかの通貨を見てよいか)。成績は計算しない。 python pairs.py <pickleのフォルダ>
同じドルの向き(ドル買い / ドル売り)で、小さい波は1時間以内、大きい波は4時間以内の入りは1つに数える。
ユーロ円はドルが無いので、ほかと混ぜずに自分の中だけで同じ向きをまとめる。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd
import tables as T

LABEL = "所有者に確認中(ほかの通貨を見てよいか)"
PAIRS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")


def dollar(pair, side):
    s = 1 if side == "long" else -1
    if pair == "EURJPY":
        return f"EURJPY{s}"
    return f"USD{s if pair == 'USDJPY' else -s}"


def merge(d, hours):
    d = d.assign(t=pd.to_datetime(d.time), key=[dollar(p, s) for p, s in zip(d.pair, d.side)]).sort_values(["t", "pair"], kind="stable")
    last, keep = {}, []
    for t, k in zip(d.t, d.key):
        ok = k not in last or t - last[k] > pd.Timedelta(hours=hours)
        keep.append(ok)
        if ok:
            last[k] = t
    return d[keep]


def line(wave, cond, tg, name, d):
    days = set(pd.to_datetime(d.time).dt.normalize()) & T.DAYS
    t = pd.to_datetime(d.time).dt.normalize()
    weeks = set((t - pd.to_timedelta(t.dt.weekday, unit="D")).dt.strftime("%Y-%m-%d")) & T.WEEKS
    return dict(注=LABEL, 波=wave, キリ番=cond, 利確=tg, 通貨=name, **T.per(len(d)),
                空の日の割合=round(1 - len(days) / T.ND, 3), 空の週の割合=round(1 - len(weeks) / T.NW, 3))


def main():
    rows = []
    for cond, suffix in (("円でない通貨はキリ番を見ない", ""), ("円でない通貨は0.1ごとをキリ番(仮の値)", "_r")):
        def path(kind, p):
            if p == "USDJPY":
                return kind, "all"
            return kind, f"pair_{p}{suffix if not p.endswith('JPY') else ''}"
        for wave, kind, hours, targets in (("小さい波", "s", 1, (("near", "近い線"), ("far", "波の端"))),
                                          ("大きい波", "b", 4, (("ver1", "波の端 版1"), ("ver2", "波の端 版2"), ("ver1_near", "近い線 版1")))):
            data = {p: T.load(*path(kind, p)) for p in PAIRS}
            for key, tg in targets:
                parts = []
                for p in PAIRS:
                    d = data[p]["pool"][key] if kind == "s" else data[p][key]
                    d = d[["time", "side"]].assign(pair=p)
                    parts.append(d)
                    rows.append(line(wave, cond, tg, p, d))
                allp = pd.concat(parts, ignore_index=True)
                rows.append(line(wave, cond, tg, "5通貨 そのまま足した", allp))
                rows.append(line(wave, cond, tg, "5通貨 同じドルの向きを1つに", merge(allp, hours)))
    out = pd.DataFrame(rows)
    out.to_csv(T.OUT / "pairs.csv", index=False, encoding="utf-8-sig")
    print(out.drop(columns="注").to_string(index=False))
    x = T.load("s", "pair_EURUSD")["pool"]["far"]
    print(x[["time", "entry", "stop", "goal"]].head(3).to_string(index=False))


if __name__ == "__main__":
    main()
