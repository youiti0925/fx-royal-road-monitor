"""1時間あけの一覧の入れ替わりが、同じ時刻の行の選ばれ方(並べ替えの順)によるものかを分ける。 python tie46.py"""
from lib46 import *

P, bars = L.Z.load()
raw = {n: raw_marked(bars, n) for n in LAD}
a = {n: S.run(raw[n]) for n in LAD}
b = {n: S.run(apply_fix(raw[n], B="drop", col="b_close")) for n in LAD}
cat = lambda per: pd.concat([per[n] for n in LAD], ignore_index=True)
A, B = TAB["spaced_rows"](cat(a), 1), TAB["spaced_rows"](cat(b), 1)
k = lambda d: set(zip(d.side, d.time))
kl = lambda d: set(zip(d.ladder, d.side, d.time))
print("(向き,時刻)で: 前", len(k(A)), "後", len(k(B)), "消えた", len(k(A) - k(B)), "増えた", len(k(B) - k(A)))
ties = lambda d: int(d.duplicated(["side", "time"], keep=False).sum())
print("同じ時刻・向きの場面(組が違う)", ties(cat(a)))
gone = {n: len(set(zip(a[n].time, a[n].side)) - set(zip(b[n].time, b[n].side))) for n in LAD}
new = {n: len(set(zip(b[n].time, b[n].side)) - set(zip(a[n].time, a[n].side))) for n in LAD}
print("組ごとの場面: 消えた", gone, "増えた", new)
for no, t in ((4, "2024-11-04 08:45:00"), (8, "2022-04-14 08:15:00")):
    for lab, d in (("前", cat(a)), ("後", cat(b))):
        x = d[d.time == t]
        print(no, lab, x[["ladder", "side", "form", "etype"]].values.tolist())
