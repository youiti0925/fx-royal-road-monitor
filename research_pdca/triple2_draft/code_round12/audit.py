"""round12: 「昔の天井が床に変わった線」の点検。場面の1回目の判断の足までのデータだけで、線を3種類引いて絵にする。
勝ち負け・利確や損切りに届いたかは計算しない。判断の足より後の足は、絵にも計算にも使わない。
使い方: python audit.py          -> round12/flipline.csv、round12/pictures/NN_{clean,lines}.png、meta.json
"""
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code_round11"))
os.environ["TRIPLE2_CACHE"] = "/tmp/claude-0/s/297670254253/scratchpad/round12_cache"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd

import finder as F

OUT = HERE.parent / "round12"
ROUND10 = HERE.parent / "round10"
FONT = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
fm.fontManager.addfont(FONT)
plt.rcParams["font.family"] = fm.FontProperties(fname=FONT).get_name()
SHOW = 250
COL = dict(flip="#d62728", simple="#1f5fd0", round="#1a9641")
THR = (0.25, 0.5, 1.0)


def bars_all(P):
    cache = F.CACHE / "r12.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    b = F.load_bars(P)
    b["M15"] = F._frame(P, b["M5"].groupby(b["M5"].t.dt.floor("15min"), sort=True), "15min")
    pd.to_pickle(b, cache)
    return b


def scene_list():
    """L0 は全部。L1 は時刻の順に等間隔で20。各場面の1回目の判断の行。"""
    out = []
    for lad in ("L0", "L1"):
        d = pd.read_csv(ROUND10 / f"scenes_{lad}.csv", encoding="utf-8-sig")
        first = d.sort_values(["time", "kind"]).drop_duplicates("scene").sort_values("time").reset_index(drop=True)
        if lad == "L1":
            first = first.iloc[np.round(np.linspace(0, len(first) - 1, 20)).astype(int)]
        out += [r for r in first.to_dict("records")]
    return out


def compute(P, bars, r):
    lad = r["ladder"]
    wave_tf, entry_tf = F.LADDERS[lad][0], F.LADDERS[lad][1]
    until = pd.Timestamp(r["time"])
    ctx = F.context(P, bars, lad, until=until)          # ここで判断の足より後を全部捨てる
    b, sides = ctx[0], ctx[4]
    E, W = b[entry_tf], b["H4"]
    D, Wk = (bars[k][bars[k].end <= until] for k in ("D", "W"))   # 前の日・前の週はいつも日足・週足
    for x in (E, W, D, Wk):
        assert not len(x) or x.end.max() <= until
    sign = 1 if r["side"] == "long" else -1
    t, L = int(r["i"]), int(r["low_i"])
    assert t == len(E) - 1 and E.end.iloc[t] == until
    ext = float(E.l.iloc[L] if sign > 0 else E.h.iloc[L])
    assert abs(ext - r["low"]) < 0.002 and abs(E.c.iloc[t] - r["entry"]) < 0.002
    price = float(E.c.iloc[t])
    j = int(r["h4_j"])
    assert j == len(W) - 1
    atr = float(W.atr.iloc[j])

    # 作りかけの波の足(判断の足までの分)
    rest = E[E.t >= W.end.iloc[j]]
    V = W[["t", "o", "h", "l", "c", "end"]].copy()
    if len(rest):
        V.loc[len(V)] = [rest.t.iloc[0], rest.o.iloc[0], rest.h.max(), rest.l.min(), rest.c.iloc[-1], until]
    vend = V.end.values
    pos = lambda tm: int(min(np.searchsorted(vend, np.datetime64(tm), side="right"), len(V) - 1))
    x_ext = pos(E.t.iloc[L])
    x_end = pos(E.t.iloc[int(r["end_i"])])

    # (1) 前のコードの転換の線
    flip = [sorted((sign * z["lo"], sign * z["hi"])) + [int(z["a"])] for z in sides[sign].flip_zones(j)]
    # (2) 単純な「昔の天井が床に」(売りは「昔の床が天井に」)
    hi, lo = F.pivot_flags(W.h.values, W.l.values, P.k_h4)
    first = max(0, j - P.flip_back + 1)
    simple = []
    for i in np.nonzero(hi if sign > 0 else lo)[0]:
        if i < first or i + P.k_h4 > j:
            continue
        p = float(W.h.iloc[i] if sign > 0 else W.l.iloc[i])
        later = W.c.values[i + 1:j + 1]
        if (sign * (later - p) > 0).any() and sign * (price - p) > 0:
            simple.append([p, p, int(i)])
    # (3) キリのよい値段、前の日と前の週の高値・安値
    lo_px, hi_px = float(V.l.iloc[-SHOW:].min()), float(V.h.iloc[-SHOW:].max())
    step = 1.0
    rounds = [float(x) for x in np.arange(np.floor(lo_px), np.ceil(hi_px) + step, step)]
    other = [[x, x, "キリ"] for x in rounds]
    ext_time = E.t.iloc[L]
    dropped = []
    for name, X in (("前日", D), ("前週", Wk)):
        if not len(X):                                     # データの最初の週は前の週が無い
            dropped.append(name + "(データなし)")
            continue
        row = X.iloc[-1]
        for side_name, col in (("高値", "h"), ("安値", "l")):
            p = float(row[col])
            own = row.t <= ext_time < row.end and abs(p - ext) < 0.001     # 戻りの端そのものが作った値段
            if own:
                dropped.append(name + side_name)
            else:
                other.append([p, p, name + side_name])

    def nearest(lines):
        if not lines:
            return None
        ds = [max(0.0, z[0] - ext, ext - z[1]) for z in lines]
        k = int(np.argmin(ds))
        return ds[k], k

    res = dict(flip=nearest(flip), simple=nearest(simple), round=nearest(other))
    sub = dict(rn=nearest([z for z in other if z[2] == "キリ"]),
               pday=nearest([z for z in other if z[2].startswith("前日")]),
               pweek=nearest([z for z in other if z[2].startswith("前週")]))
    # たまたま当たる割合: 帯(38.2〜78.6%)の中の値段を等間隔に1000点取り、線の近くにある割合
    ws, we = r["wave_start"], r["wave_end"]
    pts = we + (ws - we) * np.linspace(0.382, 0.786, 1000)
    chance = {}
    for kname, lines in (("flip", flip), ("simple", simple), ("round", other)):
        if lines:
            a = np.array([z[:2] for z in lines], float)
            dist = np.maximum(0, np.maximum(a[:, 0][None] - pts[:, None], pts[:, None] - a[:, 1][None])).min(axis=1)
        else:
            dist = np.full(len(pts), np.inf)
        for th in THR:
            chance[f"{kname}_{th}"] = float((dist <= th * atr).mean())
    return dict(sign=sign, ext=ext, price=price, atr=atr, V=V, x_ext=x_ext, x_end=x_end, x_start=int(r["wave_start_h4"]),
                ws=ws, we=we, flip=flip, simple=simple, other=other, res=res, sub=sub, chance=chance,
                dropped=dropped, wave_tf=wave_tf, until=until)


def draw(c, n, r, lines, path):
    V = c["V"]
    N = len(V)
    s = max(0, N - SHOW)
    D = V.iloc[s:]
    x = np.arange(s, N)
    fig, ax = plt.subplots(figsize=(14, 7.6), dpi=100)
    o, h, l, cl = (D[k].values for k in "ohlc")
    up = cl >= o
    ax.vlines(x, l, h, color="#777", lw=0.7, zorder=2)
    ax.bar(x, np.maximum(abs(cl - o), 0.003), bottom=np.minimum(o, cl), width=0.7,
           color=np.where(up, "#ffffff", "#9a9a9a"), edgecolor="#777", lw=0.7, zorder=3)
    lo_px, hi_px = l.min(), h.max()
    pad = (hi_px - lo_px) * 0.05
    ylim = (lo_px - pad, hi_px + pad)
    ws, we, ext = c["ws"], c["we"], c["ext"]
    xs, ys = [c["x_start"], c["x_end"], c["x_ext"], N - 1], [ws, we, ext, c["price"]]
    ax.plot(xs, ys, color="#111", lw=1.3, zorder=4)
    ax.scatter([c["x_ext"]], [ext], s=150, color="#111", zorder=6)
    if lines:
        z1, z2 = sorted((we + (ws - we) * 0.382, we + (ws - we) * 0.786))
        ax.fill_between([max(c["x_end"], s), N + 2], z1, z2, color="#ffd54a", alpha=0.28, zorder=0, lw=0)
        for zlo, zhi, _ in c["other"]:
            ax.axhline((zlo + zhi) / 2, color=COL["round"], lw=0.9, ls=(0, (2, 3)), zorder=1)
        for zlo, zhi, tag in c["other"]:
            if tag != "キリ" and ylim[0] < zlo < ylim[1]:
                ax.text(s - 2, zlo, tag, color=COL["round"], fontsize=9, va="center", ha="left",
                        bbox=dict(fc="white", ec="none", pad=0.3), zorder=7)
        for zlo, zhi, i in c["simple"]:
            ax.plot([max(i, s), N + 2], [zlo, zlo], color=COL["simple"], lw=0.9, zorder=1.5)
            if i >= s:
                ax.plot([i], [zlo], marker="_", ms=12, mew=2.5, color=COL["simple"], zorder=5)
        for zlo, zhi, i in c["flip"]:
            ax.fill_between([max(i, s), N + 2], zlo, max(zhi, zlo + (ylim[1] - ylim[0]) * 0.004),
                            color=COL["flip"], alpha=0.45, lw=0, zorder=1.8)
            ax.plot([max(i, s), N + 2], [zlo, zlo], color=COL["flip"], lw=2.2, zorder=1.9)
        handles = [Line2D([], [], color=COL["flip"], lw=4, label=f"前の作りの線({len(c['flip'])}本)"),
                   Line2D([], [], color=COL["simple"], lw=1.5,
                          label="昔の天井が床に(一度上に抜けた山)" if c["sign"] > 0 else "昔の床が天井に(一度下に抜けた谷)"),
                   Line2D([], [], color=COL["round"], lw=1.5, ls=":", label="キリのよい値段・前日と前週の高値安値"),
                   Line2D([], [], color="#ffd54a", lw=6, label="戻りを待つ帯"),
                   Line2D([], [], color="#111", marker="o", ms=10, lw=1.3, label="波の線と、戻りの端(黒丸)")]
        ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=5, fontsize=10, frameon=False)
    ax.set_ylim(*ylim)
    ax.set_xlim(s - 3, N + 3)
    ticks = np.linspace(s, N - 1, 8).astype(int)
    ax.set_xticks(ticks)
    ax.set_xticklabels([(V.t.iloc[i] + pd.Timedelta("9h")).strftime("%y/%m/%d") for i in ticks], fontsize=9)
    ax.yaxis.tick_right()
    tfj = {"H4": "4時間足", "H1": "1時間足"}[c["wave_tf"]]
    jst = (c["until"] + pd.Timedelta("9h")).strftime("%Y-%m-%d %H:%M")
    ax.set_title(f"{n}番  {'買い' if c['sign'] > 0 else '売り'}  {tfj}  入ると決めた時 {jst}(日本時間)まで", fontsize=13)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    P = F.params()
    bars = bars_all(P)
    (OUT / "pictures").mkdir(parents=True, exist_ok=True)
    rows, meta = [], []
    for n, r in enumerate(scene_list(), 1):
        c = compute(P, bars, r)
        draw(c, n, r, False, OUT / "pictures" / f"{n:02d}_clean.png")
        draw(c, n, r, True, OUT / "pictures" / f"{n:02d}_lines.png")
        row = dict(no=n, ladder=r["ladder"], scene=r["scene"], side=r["side"], time_utc=r["time"],
                   extreme=round(c["ext"], 3), atr_wave_pips=round(c["atr"] * 100, 1),
                   n_flip=len(c["flip"]), n_simple=len(c["simple"]))
        for k, v in list(c["res"].items()) + list(c["sub"].items()):
            row[f"{k}_pips"] = "" if v is None else round(v[0] * 100, 1)
            row[f"{k}_atr"] = "" if v is None else round(v[0] / c["atr"], 3)
        row.update({"chance_" + k: round(v, 3) for k, v in c["chance"].items()})
        row["own_level_dropped"] = " ".join(c["dropped"])
        rows.append(row)
        print(n, r["ladder"], r["scene"], r["side"], row["flip_atr"], row["simple_atr"], row["round_atr"], c["dropped"])
    pd.DataFrame(rows).to_csv(OUT / "flipline.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
