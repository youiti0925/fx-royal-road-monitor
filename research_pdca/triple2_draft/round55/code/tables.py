"""55回目: collect.py の pickle から回数の表・別々の押し・前の回との一致・通貨5つ。成績は計算しない。 python tables.py <pickleのフォルダ>"""
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
RES = Path(sys.argv[1])
DATA = HERE.parents[3] / "data/ohlc/fxcm_m1"
LABEL = "所有者に確認中(ほかの通貨を見てよいか)"
PAIRS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
NAMES = dict(base="直しなし(53回目の作り)", cross="抜けは線を越えた足だけ", retest="戻り・旗の反対側は終値で終わり(A133 off)", bc="Bcは終値だけ(A129 close)",
             neck="首は2つの底の間の一番端", since="前の抜けは首ができた所から", shoulder="右肩を終値で割ったら終わり", other="戻り待ちで旗の反対側も見る",
             all="全部", strict="全部+厳しい読み(線の内側に戻ってから)")


def days_weeks():
    parts = []
    for y in range(2022, 2026):
        t = pd.to_datetime(pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz", usecols=["DateTime"]).DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(t[(t >= "2022-01-01") & (t < "2025-07-01")])
    c = pd.concat(parts).dt.normalize().value_counts()
    d = pd.DatetimeIndex(sorted(c[c >= 600].index))
    return len(d), len(set((d - pd.to_timedelta(d.weekday, unit="D")).strftime("%Y-%m-%d")))


ND, NW = days_weeks()


def load(n):
    f = RES / f"{n}.pkl"
    return pickle.loads(f.read_bytes()) if f.exists() else None


def pushes(d):
    return len(set(zip(d.side, d.bottom))) if len(d) else 0


def row(wave, name, target, d, back):
    n, p = len(d), pushes(d)
    return dict(波=wave, 切り替え=name, 利確=target, 抜け=int((~back).sum()), 戻り=int(back.sum()), 入り=n, 別々の押し=p,
                入り_一日=round(n / ND, 3), 入り_週=round(n / NW, 2), 押し_一日=round(p / ND, 3), 押し_週=round(p / NW, 2))


def main():
    print(ND, "日", NW, "週")
    rows = []
    for n, name in NAMES.items():
        x = load(f"s_{n}")
        if x:
            for k, tg in (("near", "近い線"), ("far", "波の端")):
                d = x["pool"][k]
                rows.append(row("小さい波", name, tg, d, d.etype == "戻り"))
    for n, name in NAMES.items():
        x = load(f"b_{n}")
        if x:
            for k, tg in (("ver1", "波の端 版1"), ("ver2", "波の端 版2"), ("ver1_near", "近い線 版1"), ("ver2_near", "近い線 版2")):
                d = x[k]
                rows.append(row("大きい波", name, tg, d, d.kind.isin(("B", "T"))))
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "counts.csv", index=False, encoding="utf-8-sig")
    print(t.to_string(index=False))

    rows = []
    for wave, k, hours, keys in (("小さい波", "s", 1, (("near", "近い線"), ("far", "波の端"))), ("大きい波", "b", 4, (("ver1", "波の端 版1"), ("ver2", "波の端 版2")))):
        got = {p: load(f"{k}_all" if p == "USDJPY" else f"{k}_pair_{p}") for p in PAIRS}
        if any(v is None for v in got.values()):
            continue
        for key, tg in keys:
            parts = [(got[p]["pool"][key] if k == "s" else got[p][key])[["time", "side", "bottom"]].assign(pair=p) for p in PAIRS]
            a = pd.concat(parts, ignore_index=True)
            for p, d in zip(PAIRS, parts):
                rows.append(dict(注=LABEL, 波=wave, 利確=tg, 通貨=p, 入り=len(d), 別々の押し=pushes(d), 入り_一日=round(len(d) / ND, 3), 入り_週=round(len(d) / NW, 2)))
            p_all = len(set(zip(a.pair, a.side, a.bottom)))
            rows.append(dict(注=LABEL, 波=wave, 利確=tg, 通貨="5通貨 そのまま足した", 入り=len(a), 別々の押し=p_all, 入り_一日=round(len(a) / ND, 3), 入り_週=round(len(a) / NW, 2)))
            # 同じドルの向き(ユーロ円は別)で hours 時間以内は1つ
            sg = [1 if s == "long" else -1 for s in a.side]
            key_ = [f"EURJPY{s}" if p == "EURJPY" else f"USD{s if p == 'USDJPY' else -s}" for p, s in zip(a.pair, sg)]
            m = a.assign(t=pd.to_datetime(a.time), key=key_).sort_values(["t", "pair"], kind="stable")
            last, keep = {}, []
            for t_, kk in zip(m.t, m.key):
                ok = kk not in last or t_ - last[kk] > pd.Timedelta(hours=hours)
                keep.append(ok)
                if ok:
                    last[kk] = t_
            m = m[keep]
            rows.append(dict(注=LABEL, 波=wave, 利確=tg, 通貨="5通貨 同じドルの向きを1つに", 入り=len(m), 別々の押し=len(set(zip(m.pair, m.side, m.bottom))),
                             入り_一日=round(len(m) / ND, 3), 入り_週=round(len(m) / NW, 2)))
    if rows:
        out = pd.DataFrame(rows)
        out.to_csv(OUT / "pairs.csv", index=False, encoding="utf-8-sig")
        print(out.drop(columns="注").to_string(index=False))

    # 前の回(53回目=54回目の点検の一覧)との一致
    old = pd.read_csv(HERE.parents[1] / "round54/checks_small.csv", encoding="utf-8-sig")
    KEY = ["ladder", "time", "side", "etype", "form"]
    base = load("s_base")["pool"]
    for k in ("near", "far"):
        a = sorted(map(repr, old[old.target == k][KEY + ["entry", "stop"]].values.tolist()))
        b = sorted(map(repr, base[k][KEY + ["entry", "stop"]].values.tolist()))
        print("小", k, "前の回", len(a), "今の切り替えを戻した物", len(b), "同じ", a == b)
    ob = pd.read_csv(HERE.parents[1] / "round54/checks_big.csv", encoding="utf-8-sig")
    base = load("b_base")
    for v in ("ver1", "ver2"):
        a = sorted(map(repr, ob[ob.ver == v][["time", "side", "entry", "stop"]].values.tolist()))
        b = sorted(map(repr, base[v][["time", "side", "entry", "stop"]].values.tolist()))
        print("大", v, "前の回", len(a), "戻した物", len(b), "同じ", a == b)


if __name__ == "__main__":
    main()
