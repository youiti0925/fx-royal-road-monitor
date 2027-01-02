"""所有者に見せる絵の2回目: 大きい波(8枚)と型(24枚)。

研究のコード(triple2/code、triple2_draft/code_choices)は読み込むだけで、変えない。
判断の足より後は描かない。勝ち負け・その後の値動きは計算しない。場面はその後の値動きで選ばない。

使い方: python draw_round2.py
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "round2"
sys.path.insert(0, str(HERE.parent / "code_choices"))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from draw_choices import (BARS, IX, P, SCENES, Side, STATES, DIR, Walker,  # noqa: E402
                          push_pivot, shape_measure)
from find_scenes import NAMES  # noqa: E402

assert (P.start, P.end) == ("2022-01-01", "2025-07-01")

ORANGE, BLUE = "#d2501a", "#1b5ec0"
LOOKBACK = 250          # AI の仮の数字(所有者は未決)
N_WAVE, N_SHAPE, N_BARS = 8, 24, 150
LEFT = 60               # 絵の左に足す4時間足の本数(見せるためだけ。決まりではない)
FORCED = ["S00017", "S00022", "S00180", "S00258", "S00059", "S00087", "S00257"]


# ---------------------------------------------------------------- 絵の共通(q1_s1_simple.png と同じ形)
def canvas(title, color, d, height=7.2):
    fig = plt.figure(figsize=(11, height), dpi=100)
    fig.text(0.09, 0.955, title, fontsize=34, color="white", va="center", bbox=dict(fc=color, ec=color, pad=0.25))
    ax = fig.add_axes([0.095, 0.03, 0.885, 0.85])
    x = np.arange(len(d))
    ax.vlines(x, d.l.values, d.h.values, color="#555", lw=1.2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, (d.h.max() - d.l.min()) * 0.002),
           bottom=np.minimum(d.o, d.c).values, width=0.75, color="#555", lw=0)
    ax.set_xticks([])
    ax.tick_params(labelsize=18)
    return fig, ax


def word(ax, x, y, text, color, dx, dy, ha="center"):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", color=color, fontsize=29,
                ha=ha, va="center", zorder=10, annotation_clip=False,
                bbox=dict(fc="white", ec="none", alpha=0.8, pad=1))


# ---------------------------------------------------------------- 1: 大きい波
def extremes(d, states):
    """push_states(2-イ)と同じ進め方で、足ごとの「今の向きの一番端の足」を出す。向きは push_states と照合する。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    from draw_choices import dow_states
    snaps = dow_states(d, P.k_htf)[1]
    st, ext, out, sts = "unknown", None, [], []
    for i in range(len(d)):
        highs = [p[1] for p in snaps[i] if p[0] == "H"]
        lows = [p[1] for p in snaps[i] if p[0] == "L"]
        if st == "unknown":
            up = highs and c[i] > h[highs[-1]]
            dn = lows and c[i] < l[lows[-1]]
            if up or dn:
                st, ext = ("up" if up else "down"), i
        elif st == "up":
            if h[i] > h[ext]:
                ext = i
            p = next((x for x in reversed(lows) if x < ext), None)
            if p is not None and c[i] < l[p]:
                st, ext = "down", ext + int(np.argmin(l[ext:i + 1]))
        else:
            if l[i] < l[ext]:
                ext = i
            p = next((x for x in reversed(highs) if x < ext), None)
            if p is not None and c[i] > h[p]:
                st, ext = "up", ext + int(np.argmax(h[ext:i + 1]))
        out.append(ext)
        sts.append(st)
    assert (np.array(sts) == states).all()
    return out


def scene_bars(H4, st, t0, t1):
    """期間を8つに分けた真ん中の日ごとに、その日以後で向きが上か下の最初の4時間足の確定(5分足の判断の足でもある)。
    上と下が半分ずつでない時は、多い方の中で、反対の向きが一番早く出る日を反対の向きに替える。"""
    dates = [t0 + (t1 - t0) * (n + 0.5) / N_WAVE for n in range(N_WAVE)]

    def first(date, ok):
        return next(i for i in range(len(H4)) if H4.end.iloc[i] >= date and st[i] in ok)

    picks = [first(d, ("up", "down")) for d in dates]
    while True:
        ups = [n for n, j in enumerate(picks) if st[j] == "up"]
        if len(ups) == N_WAVE // 2:
            return picks
        many, other = ("down", "up") if len(ups) < N_WAVE // 2 else ("up", "down")
        cand = [(H4.end.iloc[first(dates[n], (other,))] - dates[n], n) for n, j in enumerate(picks) if st[j] == many]
        _, n = min(cand)
        picks[n] = first(dates[n], (other,))


def waves():
    H4 = BARS["H4"]
    st = DIR["2A"][0]
    ext = extremes(H4, st)
    t0, t1 = pd.Timestamp(P.start), pd.Timestamp(P.end)
    out = []
    for n, j in enumerate(scene_bars(H4, st, t0, t1)):
        want = str(st[j])
        e = ext[j]
        a = max(0, e - LOOKBACK + 1)
        up = want == "up"
        s = a + int(np.argmin(H4.l.values[a:e + 1]) if up else np.argmax(H4.h.values[a:e + 1]))
        start = H4.l.iloc[s] if up else H4.h.iloc[s]
        end = H4.h.iloc[e] if up else H4.l.iloc[e]
        first = max(0, min(j - LOOKBACK + 1, s - LEFT))   # 始点の左も見せる(始点が探す範囲の端の時に分かるように)
        d = H4.iloc[first:j + 1]
        fig, ax = canvas(f"{n + 1}　大きい波はここでいい？", ORANGE, d)
        # 点検役が帯と帯の言葉を外した: 1枚で聞くのは「始点と端」だけ(見本 q1_s1_simple.png と同じ)
        ylo, yhi = min(d.l.min(), start), max(d.h.max(), end)
        pad = (yhi - ylo) * 0.16
        ax.set_xlim(-3, len(d) + max(6, len(d) * 0.04))
        ax.set_ylim(ylo - pad, yhi + pad)
        sx, ex = s - first, e - first
        ax.plot([sx, ex], [start, end], color=ORANGE, lw=10, alpha=0.75, zorder=5, solid_capstyle="round")
        ax.plot([sx, ex], [start, end], "o", color=ORANGE, ms=22, zorder=6)
        sign = 1 if up else -1
        for x, y, text, dy in ((sx, start, "ここから", -34 * sign), (ex, end, "ここまで", 34 * sign)):
            frac = x / len(d)
            ha = "left" if frac < 0.1 else "right" if frac > 0.85 else "center"
            word(ax, x, y, text, ORANGE, 0, dy, ha)
        name = f"wave_{n + 1}.png"
        fig.savefig(OUT / name)
        plt.close(fig)
        out.append(dict(file=name, decision_close_utc=str(H4.end.iloc[j]), direction=want,
                        start_utc=str(H4.t.iloc[s]), start=round(float(start), 3),
                        end_utc=str(H4.t.iloc[e]), end=round(float(end), 3),
                        bars_start_to_end=int(e - s), start_is_oldest_bar_searched=bool(s == a), price_now=round(float(H4.c.iloc[j]), 3),
                        retrace_now=round(float((end - H4.c.iloc[j]) / (end - start)), 2)))
        print(out[-1])
    pd.DataFrame(out).to_csv(OUT / "waves.csv", index=False, encoding="utf-8")


# ---------------------------------------------------------------- 2: 型
def scan(S):
    """研究の Walker と同じ順で型を作り、ネックを抜けた足(型の完成)で記録する。場所・向きではしぼらない。"""
    w = Walker(S, IX, None, [], "q2")
    h, l, c, atr = S.M5_h, S.M5_l, S.M5_c, S.M5_atr
    seq, pending, found = [], None, {}
    k = P.k_m5
    for t in range(len(c)):
        new_low = False
        q = t - k
        if q >= 0:
            if S.pivh[q]:
                push_pivot(seq, "H", q, h[q])
            if S.pivl[q]:
                new_low = push_pivot(seq, "L", q, l[q])
            if len(seq) > 40:
                del seq[:-20]
        if not np.isfinite(atr[t]):
            continue
        if pending is not None and l[t] < pending["low"]:
            pending = None
        if new_low:
            pat = w.make_pattern(seq, t, atr[t], 0)
            if pat is not None:
                pending = pat
                for m in range(pat["pts"][-1] + 1, t):
                    if c[m] >= w.neck(pat, m) + P.brk_atr * atr[m]:
                        if m == t - 1:
                            found[(pat["kind"], pat["pts"][-1])] = dict(pat, brk=m)
                        pending = None
                        break
        if pending is not None and t > pending["pts"][-1] and c[t] >= w.neck(pending, t) + P.brk_atr * atr[t]:
            found[(pending["kind"], pending["pts"][-1])] = dict(pending, brk=t)
            pending = None
    return list(found.values())


def measure(S, pat):
    """買いの向きにそろえた値で測る(測るだけで、しぼらない)。型の完成の足までしか使わない。"""
    pts, necks, brk = pat["pts"], pat["necks"], pat["brk"]
    seq = []                                   # 型の前の山: 件数を数える時と同じ並べ方
    for i in range(max(0, pts[0] - 1500), pts[0]):
        if S.pivh[i]:
            push_pivot(seq, "H", i, S.M5_h[i])
        if S.pivl[i]:
            push_pivot(seq, "L", i, S.M5_l[i])
    if seq and seq[-1][0] == "L":
        seq.pop()
    pre = (seq[-1][1], seq[-1][2]) if seq else None
    lows = [S.M5_l[i] for i in pts]
    m = shape_measure(pat["line"], pat["kind"], pts, lows, np.mean([S.M5_h[i] for i in necks]), pre,
                      S.H4_atr[IX["H4"][brk]])
    height = m["height"]
    sign, kind = S.sign, pat["kind"]
    return dict(
        side=S.side, kind=NAMES[(S.side, kind)],
        completed_utc=str(pd.Timestamp(IX["T"][brk]) + pd.Timedelta("5min")),
        height_pips=round(height / P.pip, 1),
        height_per_atr5=round(height / S.M5_atr[brk], 2),
        height_per_atr4=round(m["h_atr4"], 3),
        # 実際の値段で 後の点 - 前の点(+ は右上がり)
        neck_slope_per_height=None if len(necks) < 2 else round(sign * (S.M5_h[necks[1]] - S.M5_h[necks[0]]) / height, 3),
        tops_bottoms_diff_per_height=None if kind == "hs" else round((max(lows) - min(lows)) / height, 3),
        shoulder_diff_per_height=None if kind != "hs" else round(abs(lows[0] - lows[2]) / height, 3),
        bars_wide_first_to_last_point=pts[-1] - pts[0],
        bars_first_point_to_completion=brk - pts[0],
        bars_between_points=";".join(str(b - a) for a, b in zip(pts, pts[1:])),
        lead_move_per_height=None if pre is None else round((pre[1] - lows[0]) / height, 2),
        prior_price_beyond_neckline=None if pre is None else bool(m["pre_ok"]),
    )


def forced_shapes(sides):
    out = []
    for sid in FORCED:
        r = SCENES.loc[sid]
        S = sides[r.side]
        pts = [i for i, _ in json.loads(r.points)]
        necks = [i for i, _ in json.loads(r.neck_points)]
        line = (int(r.neck_x0), S.sign * r.neck_y0, S.sign * r.neck_slope)
        out.append(dict(kind=r.pattern_kind, pts=pts, necks=necks, line=line, brk=int(r.break_i), sid=sid))
    return out


def every_kth(items, n):
    """並んだ物から、n 等分の真ん中を1つずつ。"""
    return [items[int((i + 0.5) * len(items) / n)] for i in range(n)]


def choose(sides):
    """24個を機械的に選ぶ。見るのは型の寸法だけ。"""
    rows = []
    for side, S in sides.items():
        for pat in scan(S):
            rows.append(dict(measure(S, pat), pat=pat, scene_id=""))
    total = len(rows)
    picked = []
    for pat in forced_shapes(sides):
        side = SCENES.loc[pat["sid"]].side
        picked.append(dict(measure(sides[side], pat), pat=pat, scene_id=pat["sid"], why="scene"))
    used = {(p["side"], p["pat"]["brk"]) for p in picked}
    free = [r for r in rows if (r["side"], r["pat"]["brk"]) not in used and r["height_pips"] > 0
            and np.isfinite(r["height_per_atr4"])]      # 4時間足ATRがまだない最初の数日は除く

    def take(pool, key, qs, why):
        pool = sorted([r for r in pool if (r["side"], r["pat"]["brk"]) not in used], key=key)
        for q in qs:
            r = pool[int(q * (len(pool) - 1))]
            used.add((r["side"], r["pat"]["brk"]))
            picked.append(dict(r, why=why))

    tie = lambda r: (r["completed_utc"], r["side"])
    necked = [r for r in free if r["neck_slope_per_height"] is not None]
    # 平たい = 高さが4時間足ATRに比べて小さい
    take(free, lambda r: (r["height_per_atr4"],) + tie(r), [0.02, 0.06, 0.10], "flat")
    # ネックが急 = 傾き/高さが大きい
    take(necked, lambda r: (abs(r["neck_slope_per_height"]),) + tie(r), [0.90, 0.95, 0.98], "steep_neck")
    # きれい = 傾き・そろい方の差が 0.1 以内、型の前がネックの外、高さが全体の中央値以上(選ぶためだけの AI の数字)
    mid = np.median([r["height_per_atr4"] for r in free])
    clean = [r for r in free if r["prior_price_beyond_neckline"] and r["height_per_atr4"] >= mid
             and abs(r["neck_slope_per_height"] or 0) <= 0.1
             and (r["tops_bottoms_diff_per_height"] if r["shoulder_diff_per_height"] is None
                  else r["shoulder_diff_per_height"]) <= 0.1]
    take(clean, tie, [0.2, 0.5, 0.8], "clean")
    # 残りは高さ(pips)の順に等間隔
    rest = sorted([r for r in free if (r["side"], r["pat"]["brk"]) not in used],
                  key=lambda r: (r["height_pips"],) + tie(r))
    for r in every_kth(rest, N_SHAPE - len(picked)):
        picked.append(dict(r, why="height_order"))
    picked.sort(key=tie)                        # 番号は日付順(選んだ理由が番号から分からないように)
    print("見つかった型", total, "きれいの条件に合う型", len(clean))
    return picked, total


def draw_shape(n, r, S):
    pat = r["pat"]
    pts, brk = pat["pts"], pat["brk"]
    first = max(0, min(brk - N_BARS + 1, pts[0] - 15))
    d = BARS["M5"].iloc[first:brk + 1]
    sign = S.sign
    x0, y0, slope = pat["line"]
    neck = lambda i: sign * (y0 + slope * (i - x0))
    fig, ax = canvas(f"{n}　{r['kind']}に見える？", BLUE, d, 6.6)
    xs = [i - first for i in pts]
    ys = [sign * S.M5_l[i] for i in pts]
    # ネックの線は、線を決めた最初の山(谷)から完成の足まで。値段のない所へはのばさない(ダブルは水平なので少し左から)
    nx = np.array([pts[0] - 8 if len(pat["necks"]) == 1 else pat["necks"][0], brk])
    ny = neck(nx)
    ylo, yhi = min(d.l.min(), ny.min()), max(d.h.max(), ny.max())
    pad = (yhi - ylo) * 0.12
    ax.set_xlim(-3, len(d) + 3)
    ax.set_ylim(ylo - pad, yhi + pad)
    ax.plot(xs, ys, color=BLUE, lw=8, alpha=0.6, zorder=5, solid_capstyle="round")
    ax.plot(xs, ys, "o", color=BLUE, ms=20, zorder=6)
    ax.plot(nx - first, ny, color=ORANGE, lw=8, alpha=0.85, zorder=4, solid_capstyle="round")
    # 「ネック」は線の左の端の外側(型の点と反対側)
    word(ax, nx[0] - first, ny[0], "ネック", ORANGE, 0, 36 * sign,
         "left" if (nx[0] - first) < len(d) * 0.5 else "center")
    name = f"shape_{n:02d}.png"
    fig.savefig(OUT / name)
    plt.close(fig)
    return name


def shapes():
    sides = {s.side: s for s in (Side(BARS, sign, P, STATES) for sign in (1, -1))}
    picked, total = choose(sides)
    out = []
    for n, r in enumerate(picked, 1):
        name = draw_shape(n, r, sides[r["side"]])
        row = dict(number=n, file=name, **{k: v for k, v in r.items() if k not in ("pat", "why", "scene_id")},
                   picked_by=r["why"], scene_id=r["scene_id"])
        out.append(row)
    df = pd.DataFrame(out)
    df.to_csv(OUT / "shapes.csv", index=False, encoding="utf-8")
    print(df[["number", "kind", "height_pips", "height_per_atr4", "neck_slope_per_height", "picked_by",
              "scene_id"]].to_string(index=False))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for old in list(OUT.glob("wave_*.png")) + list(OUT.glob("shape_*.png")):
        old.unlink()
    waves()
    shapes()
