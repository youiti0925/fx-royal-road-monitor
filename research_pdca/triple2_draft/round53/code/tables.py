"""53回目: collect.py の pickle から回数の表を作る。成績は計算しない。 python tables.py <pickleのフォルダ>"""
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
RES = Path(sys.argv[1])
DATA = HERE.parents[3] / "data/ohlc/fxcm_m1"
NAMES = dict(base="直しなし(52回目まで)", fix1="直し1 大きい波の線", fix2="直し2 続かない抜け", fix2_noextra="直し2(戻りの失敗・旗の反対の線は除く)",
             fix2_bcclose="直し2(Bcは終値だけ)", fix3="直し3 小さい波の線", fix4="直し4 記録だけ(K43)", fix4k47="直し4 記録だけ(K47)",
             all="全部", all_bcclose="全部(Bcは終値だけ)", all_noextra="全部(戻りの失敗・旗の反対の線は除く)", all_retestfirst="全部(戻りは次の足を求めない)")


def days_weeks():
    """取引日 = ドル円の1分足が600本以上ある日(世界標準時)。週 = 取引日がある週。2025-07-01 の前で切る。"""
    parts = []
    for y in range(2022, 2026):
        t = pd.to_datetime(pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz", usecols=["DateTime"]).DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(t[(t >= "2022-01-01") & (t < "2025-07-01")])
    c = pd.concat(parts).dt.normalize().value_counts()
    d = pd.DatetimeIndex(sorted(c[c >= 600].index))
    w = sorted(set((d - pd.to_timedelta(d.weekday, unit="D")).strftime("%Y-%m-%d")))
    return len(d), len(w), set(d), set(w)


ND, NW, DAYS, WEEKS = days_weeks()


def per(n):
    return dict(回数=n, 一日あたり=round(n / ND, 3), 週あたり=round(n / NW, 2))


def load(kind, name):
    return pickle.loads((RES / f"{kind}_{name}.pkl").read_bytes())


def main():
    rows = []
    for name in ("base", "fix2", "fix2_noextra", "fix2_bcclose", "fix3", "fix4k47", "all", "all_bcclose", "all_noextra", "all_retestfirst"):
        x = load("s", name)["pool"]
        for k, tg in (("near", "近い線"), ("far", "波の端")):
            d = x[k]
            rows.append(dict(波="小さい波", 切り替え=NAMES[name], 利確=tg, 抜け=int((d.etype == "抜け").sum()), 戻り=int((d.etype == "戻り").sum()), **per(len(d))))
    for name in ("base", "fix1", "fix2", "fix2_noextra", "fix4", "all", "all_noextra", "all_retestfirst"):
        x = load("b", name)
        for k, tg in (("ver1", "波の端 版1"), ("ver2", "波の端 版2"), ("ver1_near", "近い線 版1"), ("ver2_near", "近い線 版2")):
            d = x[k]
            back = d.kind.isin(("B", "T"))
            rows.append(dict(波="大きい波", 切り替え=NAMES[name], 利確=tg, 抜け=int((~back).sum()), 戻り=int(back.sum()), 機会=int(d.opp.nunique()), **per(len(d))))
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "counts.csv", index=False, encoding="utf-8-sig")
    print(ND, "日", NW, "週")
    print(t.to_string(index=False))

    # 形ができてから入るまでの本数(入る足の本数)
    rows = []
    def dist(label, v):
        v = np.asarray(v)
        if len(v):
            rows.append(dict(組=label, 件=len(v), 中央=int(np.median(v)), p75=int(np.percentile(v, 75)), p90=int(np.percentile(v, 90)),
                             p99=int(np.percentile(v, 99)), 最大=int(v.max()), over24=int((v > 24).sum()), over100=int((v > 100).sum())))
    for name in ("base", "all"):
        x = load("s", name)["pool"]
        for k, tg in (("near", "近い線"), ("far", "波の端")):
            d = x[k]
            for e in ("抜け", "戻り"):
                y = d[d.etype == e]
                dist(f"小 {NAMES[name]} {tg} {e} 全部", y.i - y.completion)
                for f in ("C2", "C3", "HS", "SH"):
                    z = y[y.form == f]
                    dist(f"小 {NAMES[name]} {tg} {e} {f}", z.i - z.completion)
        x = load("b", name)
        for k in ("ver1", "ver2"):
            d = x[k]
            for e, y in (("抜け", d[~d.kind.isin(("B", "T"))]), ("戻り", d[d.kind.isin(("B", "T"))])):
                dist(f"大 {NAMES[name]} {k} {e}", y.i - np.maximum(y.low2_i, y.neck_i.where(y.kind.isin(("S", "T")), y.low2_i)))
    w = pd.DataFrame(rows)
    w.to_csv(OUT / "waiting.csv", index=False, encoding="utf-8-sig")
    print(w.to_string(index=False))

    # 大きい波の戻りの深さ(直し4)
    for name in ("base", "all"):
        d = load("b", name)["ver1"]
        b = d[d.kind.isin(("B", "T"))]
        print("大", name, "版1 戻り", len(b), "深さが記録された", int(b.depth.astype(float).notna().sum()) if len(b) else 0)
    for name in ("base", "all"):
        for k, d in load("s", name)["pool"].items():
            keys = set(zip(d.ladder, d.time, d.side, d.etype))
            print("小", name, k, "行", len(d), "別々", len(keys))


if __name__ == "__main__":
    main()
