"""38回目: 回数だけを数える。成績(損切り・利確に届いたか)は計算しない。判断の足より後の足は読まない。
使い方: python counts.py          表を csv に書く"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "big_wave/code"))
import numpy as np
import pandas as pd

import common
import rules as Q
import targets as G

VER = (("版1 買いと同じ", False), ("版2 4時間足に合わせる", True))
MONTHS = pd.period_range("2022-01", "2025-06", freq="M")


def independent(d):
    """同じ押し(向きと波の端)か、同じ向きで4時間以内は1つ。"""
    parent = list(range(len(d)))
    def find(i):
        while parent[i] != i:
            i = parent[i]
        return i
    rows = d.assign(when=pd.to_datetime(d.time)).reset_index(drop=True)
    for side, g in rows.groupby("side"):
        g = g.sort_values("when")
        for a, b in zip(g.index[:-1], g.index[1:]):
            if g.when[b] - g.when[a] <= pd.Timedelta("4h"):
                parent[find(b)] = find(a)
        for _, same in g.groupby("end_i"):
            for b in same.index[1:]:
                parent[find(b)] = find(same.index[0])
    return len({find(i) for i in range(len(d))})


def spread_at(P, times):
    """判断の時の直前の1分足の 売値−買値(銭)。期間で切って読む。"""
    out = []
    for year in range(int(str(P.start)[:4]), int(str(P.end)[:4]) + 1):
        df = pd.read_csv(common.DATA / f"USDJPY_m1_{year}.csv.gz", usecols=["DateTime", "BidClose", "AskClose"])
        df["t"] = pd.to_datetime(df.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        out.append(df[(df.t >= P.start) & (df.t < P.end)])
    df = pd.concat(out).sort_values("t")
    t = df.t.values
    return np.array([(df.AskClose.iat[i] - df.BidClose.iat[i]) * 100 for i in
                     (int(np.searchsorted(t, np.datetime64(pd.Timestamp(x)))) - 1 for x in times)])


def stats(P, d):
    if not len(d):
        return dict(場面=0, 回数=0)
    month = pd.to_datetime(d.time).dt.to_period("M")
    sp = spread_at(P, d.time)
    return dict(場面=len(Q.scenes(d)), 回数=len(d), 別の機会=independent(d), 月に=round(independent(d) / len(MONTHS), 2),
                回数の月平均=round(len(d) / len(MONTHS), 2), ゼロの月=int(sum(m not in set(month) for m in MONTHS)),
                買い=int((d.side == "long").sum()), 売り=int((d.side == "short").sum()),
                抜け=int(d.kind.isin(["A", "S"]).sum()), 戻り=int(d.kind.isin(["B", "T"]).sum()),
                損切りの中央値_銭=round(float(d.stop_pips.median()), 1), 利確の中央値_銭=round(float(d.target_pips.median()), 1),
                利確割る損切りの中央値=round(float(d.rr.median()), 2),
                費用が損切りに占める割合_中央値=f"{100 * float(np.median(sp / d.stop_pips.values)):.1f}%",
                売値と買値の差の中央値_銭=round(float(np.median(sp)), 2),
                一番深い押しが帯38から79の外=int(((d.retrace < .382) | (d.retrace > .786)).sum()),
                入る値段が帯38から79の外=int(((d.entry_retrace < .382) | (d.entry_retrace > .786)).sum()),
                入る値段が帯50から62の外=int(((d.entry_retrace < .5) | (d.entry_retrace > .618)).sum()),
                形の端が帯50から62の外=int(((d.pattern_retrace < .5) | (d.pattern_retrace > .618)).sum()))


def save(P, name, rows):
    out = [dict(何=label, 版=v, **stats(P, j.choose(s, **kw))) for label, j, kw in rows for v, s in VER]
    pd.DataFrame(out).to_csv(HERE / name, index=False, encoding="utf-8-sig")
    print(name)
    print(pd.DataFrame(out)[["何", "版", "場面", "回数"]].to_string(index=False), flush=True)


def main():
    old, new = Q.load(entry="M15"), Q.load()
    P = new.book.P
    k53 = dict(target="wave", both=False)
    save(P, "steps.csv", [
        ("0 直す前(15分足・波の端)", old, Q.OLD),
        ("1 入る足を5分足に", new, Q.OLD),
        ("2 旗などの損切りを資料どおりに", new, k53),
        ("3 同じ足の抜けと戻りを両方残す", new, dict(target="wave", shape_ret=False)),
        ("4 旗などの戻りも記録", new, dict(target="wave")),
        ])
    save(P, "switches.csv", [("新しい基本", new, {}), ("切替: 15分足で入る", old, {}), ("切替: 利確は近い4時間足の山(谷)", new, dict(target="h4near")),
                             ("切替: 15分足+近い4時間足の山(谷)", old, dict(target="h4near"))]
         + [(f"切替: {k}", new, dict(switches=(k,))) for k in Q.SWITCHES if k != "K53_線の外"])
    save(P, "target_readings.csv", [(G.NAMES[k], new, dict(target=k)) for k in G.NAMES])


if __name__ == "__main__":
    main()
