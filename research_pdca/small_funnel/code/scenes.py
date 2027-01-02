"""neckmax(首は型の中で一番高い。AI の仮定)だけで消えた場面を、くじ(乱数66)で10件描く。
母数 = neckmax を外すと出る反転の型の行のうち、基準の一覧(3方法)に同じ機会が無い物。判断の足より後は描かない。勝ち負けは見ない。
使い方: python scenes.py"""
from base import *
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
OUT = REPO / "docs/research/round66"

base = [pd.read_pickle(CACHE / f"{l[0]}_base.pkl") for l in LADDERS]
off = [pd.read_pickle(CACHE / f"v_{l[0]}_neckmax=0.pkl") for l in LADDERS]
b = total(base, FLAG)
have = set(zip(b.side, b.opp))
pool = T.once_bar(pd.concat([T.once(T.gate(x[x.method == "reversal"], **T.BASE)) for x in off], ignore_index=True))
pool = pool[[(s, o) not in have for s, o in zip(pool.side, pool.opp)]]
pool = pool.sort_values(["time", "ladder"]).drop_duplicates(["side", "opp"]).reset_index(drop=True)
pick = pool.iloc[np.random.default_rng(66).choice(len(pool), 10, replace=False)].reset_index(drop=True)
print("母数(このルールだけで消えた機会)", len(pool), "型", pool.pattern.value_counts().to_dict(), "入り方", pool.etype.value_counts().to_dict())
pick[["ladder", "side", "pattern", "etype", "time", "entry", "stop", "target", "rr_top"]].to_csv(HERE / "tables/scenes_neckmax.csv", index=False, encoding="utf-8-sig")
mk = market()
L = mk.bars("M5")
for n, r in enumerate(pick.itertuples(), 1):
    s = 1 if r.side == "long" else -1
    e, top = int(r.i), int(r.top_i)
    pts = {k: int(getattr(r, "p_" + k)) for k in ("A", "N", "Hd", "N2", "R") if getattr(r, "p_" + k, np.nan) == getattr(r, "p_" + k, np.nan)}
    t_break = int(r.break_i)
    a0 = max(0, min(top, pts["A"]) - 40)
    x = np.arange(a0, e + 1)  # 判断の足まで
    fig, ax = plt.subplots(figsize=(11, 5.5), dpi=110)
    ax.vlines(x - a0, L.l[x], L.h[x], color="#444", lw=1.2)
    ax.hlines(L.c[x], x - a0, x - a0 + 0.45, color="#444", lw=1)
    hi = (lambda i: L.h[i]) if s > 0 else (lambda i: L.l[i])
    lo = (lambda i: L.l[i]) if s > 0 else (lambda i: L.h[i])
    n1 = pts["N"]
    if r.pattern == "IHS":
        n2 = pts["N2"]
        g = (hi(n2) - hi(n1)) / (n2 - n1)
    else:
        g = 0.0
    line = lambda i: hi(n1) + g * (i - n1)
    xs = np.array([pts["A"], t_break])
    ax.plot(xs - a0, line(xs), color="#1f6fd0", lw=1.6)
    ax.text(pts["A"] - a0, line(pts["A"]), "首 ", color="#1f6fd0", ha="right", va="center", fontsize=12)
    order = ["A", "N", "Hd", "N2", "R"]
    path = [(pts[k], hi(pts[k]) if k in ("N", "N2") else lo(pts[k])) for k in order if k in pts] + [(t_break, L.c[t_break])]
    ax.plot([i - a0 for i, _ in path], [v for _, v in path], color="#e08000", lw=1.4, marker="o", ms=5)
    # scan.py と同じ範囲: 二番底は左の底の次から抜けの足の前まで・首と比べる。逆三尊は頭から・2つ目の首と比べる
    start, ref = (pts["Hd"], pts["N2"]) if r.pattern == "IHS" else (pts["A"] + 1, n1)
    inside = np.arange(start, t_break)
    j = int(inside[np.argmax(L.h[inside]) if s > 0 else np.argmin(L.l[inside])])
    lv = hi(ref)
    assert s * (hi(j) - lv) > 0
    ax.plot(np.array([ref, t_break]) - a0, [lv, lv], color="#c00000", lw=0.9, ls="--")
    ax.plot(j - a0, hi(j), "x", color="#c00000", ms=11, mew=2.5)
    ax.annotate("首の山より先の足がある\n→このルールで外した", (j - a0, hi(j)), xytext=(0, 28 * s), textcoords="offset points",
                ha="center", va="bottom" if s > 0 else "top", color="#c00000", fontsize=11, arrowprops=dict(arrowstyle="-", color="#c00000"))
    ax.plot(top - a0, hi(top), "s", color="#777", ms=7)
    ax.text(top - a0, hi(top), " 押しの始まり" if s > 0 else " 戻りの始まり", fontsize=10, color="#555")
    end = e - a0
    ax.plot(end, r.entry, marker="^" if s > 0 else "v", color="#008a3a", ms=12, ls="none")
    for val, col, name in ((r.entry, "#008a3a", "入る"), (r.stop, "#c00000", "損切り"), (r.target, "#6a3fb5", "利確")):
        ax.hlines(val, end - 6, end + 6, color=col, lw=2)
        ax.text(end + 7, val, f"{name} {val:.3f}", color=col, va="center", fontsize=11)
    ax.set_xlim(-2, end + 28)
    ax.margins(y=0.14)
    tf = "1時間足→5分足" if r.ladder.startswith("H1") else "15分足→5分足"
    side = "買い" if s > 0 else "売り"
    kind = ("逆三尊" if s > 0 else "三尊") if r.pattern == "IHS" else ("二番底" if s > 0 else "二番天井")
    how = "抜けで入る" if r.etype == "break" else "戻りで入る"
    ax.set_title(f"{n:02d}  {side}・{kind}・{how}  {tf}  {r.time} UTC  利益は損の{r.rr_top:.1f}倍(判断の足まで)", fontsize=12)
    ax.set_xticks([])
    fig.tight_layout()
    fig.savefig(OUT / f"neckmax_{n:02d}.png")
    plt.close(fig)

# このルールだけで消えた機会の中身: 首の山よりどれだけ先まで行ったか、どこで行ったか
M = {l: mk.bars("M5") for l in ("M5",)}
rows = []
for r in pool.itertuples():
    s = 1 if r.side == "long" else -1
    t = int(r.break_i)
    ihs = r.pattern == "IHS"
    ref = int(r.p_N2) if ihs else int(r.p_N)
    start = int(r.p_Hd) if ihs else int(r.p_A) + 1
    v = (L.h[start:t] if s > 0 else -L.l[start:t])
    lv = L.h[ref] if s > 0 else -L.l[ref]
    j = start + int(np.argmax(v))
    over = np.nonzero(v > lv)[0] + start
    assert len(over)
    R = int(r.p_R)
    where = "右の底の後だけ(抜ける直前に首を少し出た)" if over.min() > R else "型の中(右の底より前)にもっと高い所がある"
    rows.append(dict(pattern=r.pattern, where=where, excess_atr=float((v.max() - lv) / L.a[t])))
x = pd.DataFrame(rows)
x["excess"] = pd.cut(x.excess_atr, [0, 0.3, 1, 2, 1e9], labels=["0.3以内", "0.3-1", "1-2", "2超"])
g = x.groupby(["where", "excess"], observed=False).size().rename("opportunities").reset_index()
g["of"] = len(x)
g["owner_goal"] = GOAL
g.to_csv(HERE / "tables/neckmax_detail.csv", index=False, encoding="utf-8-sig")
print(g.to_string(index=False))

for n, r in enumerate(pick.itertuples(), 1):  # 10件それぞれ、首より先の足が右の底の後だけか
    s, t = (1 if r.side == "long" else -1), int(r.break_i)
    ref, start = (int(r.p_N2), int(r.p_Hd)) if r.pattern == "IHS" else (int(r.p_N), int(r.p_A) + 1)
    over = np.nonzero((L.h[start:t] > L.h[ref]) if s > 0 else (L.l[start:t] < L.l[ref]))[0] + start
    print(n, "右の底の後だけ" if over.min() > int(r.p_R) else "右の底より前にもある")
