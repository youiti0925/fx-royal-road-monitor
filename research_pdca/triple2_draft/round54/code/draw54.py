"""54回目 点検役の絵。判断の足まで。成績は計算しない。  python draw54.py <pickleのフォルダ> small|big [件数]
上=入る足(形の線・続かなかった抜け(橙の×)・数えた抜け・入る所・損切り)、下=波と、理由に数えた線。"""
import pickle
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
kind = sys.argv[2]
sys.path.insert(0, str(HERE.parents[2] / f"{kind}_wave/code"))
sys.path.insert(0, str(HERE))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

import checks_small as K

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
OUT = HERE.parent / "charts"
ORANGE, BLUE, RED, PURPLE, GREEN = "#d9730d", "#1457c8", "#d40000", "#7b1fa2", "#0a8a2a"


def candles(ax, o, h, l, c):
    x = np.arange(len(o))
    ax.vlines(x, l, h, color="#777", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(abs(c - o), 0.0006), bottom=np.minimum(o, c), width=0.7, color=np.where(c >= o, "#fff", "#999"), edgecolor="#666", lw=0.6, zorder=3)


def entry_ax(ax, d, r, pts, line, other, tb, stop, stop_from, n0):
    """d: 判断の足までの足。pts: [(足, 名前, 上か)]。"""
    t, s = len(d) - 1, 1 if r["side"] == "long" else -1
    first = max(0, min([p[0] for p in pts] + [stop_from]) - 12)
    e = d.iloc[first:]
    candles(ax, *(e[k].values for k in "ohlc"))
    xs = np.arange(min(p[0] for p in pts if p[1].startswith(("首", "線"))), t + 1)
    ax.plot(xs - first, s * line(xs), color="black", lw=1.6, zorder=5)
    if other is not None:
        xs2 = np.arange(min(p[0] for p in pts if p[1].startswith("反対")), t + 1)
        ax.plot(xs2 - first, s * other(xs2), color=PURPLE, lw=1.4, zorder=5)
    for i, name, high in pts:
        y = d.h.iat[i] if high == (s > 0) else d.l.iat[i]
        up = high == (s > 0)
        ax.annotate(name, (i - first, y), xytext=(0, 20 if up else -20), textcoords="offset points", ha="center", color=BLUE, fontsize=11, arrowprops=dict(arrowstyle="-", color=BLUE))
    k = np.arange(n0, tb)
    c, a = s * d.c.values, d.a.values
    f = k[c[k] > line(k) + 0.3 * a[k]]
    ax.plot(f - first, d.c.values[f], "x", color=ORANGE, ms=11, mew=3, zorder=8)
    ax.annotate("数えた抜け", (tb - first, d.c.iat[tb]), xytext=(-30 if tb == t - 1 else 0, 46 * s), textcoords="offset points", ha="center", color=GREEN, fontsize=11, arrowprops=dict(arrowstyle="->", color=GREEN))
    ax.plot([t - first], [d.c.iat[t]], "o", color="black", ms=9, zorder=9)
    ax.plot([stop_from - first, t - first + 2], [stop] * 2, color=RED, lw=2)
    ax.margins(x=0.02, y=0.12)


def small(res, n):
    import candidates as C, data, rules
    d = pickle.loads((res / "s_all.pkl").read_bytes())["pool"]["far"]
    chk = pd.read_csv(HERE.parent / "checks_small.csv", encoding="utf-8-sig")
    chk = chk[chk.target == "far"].reset_index(drop=True)
    assert list(chk.time) == list(d.time)
    new = [i for i in range(len(d)) if chk.new.iat[i]]
    picks = sorted(random.Random(54).sample(new, n))
    base = K.m1()
    B = {tf: K.bars_of(base, tf) for tf in K.MIN}
    bars = data.load_bars()
    ctx, pairs = rules.Ctx(bars), {}
    for no, i in enumerate(picks, 1):
        r, q = d.iloc[i].to_dict(), chk.iloc[i]
        s, t, tb = int(r["s"]), int(r["i"]), int(q.tb)
        e = B[r["bar_tf"]].iloc[:t + 1]
        h, l = (e.h.values, e.l.values) if s > 0 else (-e.l.values, -e.h.values)
        other = None
        g = lambda k: int(r[k])
        seg = lambda y, a, b: (lambda x: y[a] + (y[b] - y[a]) / (b - a) * (np.asarray(x, float) - a))
        if r["form"] == "HS":
            pts = [(g("hs_p1"), "左肩", 0), (g("hs_n1"), "首1", 1), (g("low_i"), "頭", 0), (g("hs_n2"), "首2", 1), (g("hs_p2"), "右肩", 0)]
            line, n0 = seg(h, g("hs_n1"), g("hs_n2")), g("hs_n2") + 1
        elif r["form"] == "SH":
            pts = [(g("s_i"), "線", 1), (g("b_i"), "線", 1), (g("c1_i"), "反対", 0), (g("c2_i"), "反対", 0)]
            line, other, n0 = seg(h, g("s_i"), g("b_i")), seg(l, g("c1_i"), g("c2_i")), g("b_i") + 1
        else:
            lv = h[g("a1")]
            pts = [(g("low_i"), "底1" if r["form"] == "C3" else "底", 0), (g("a1"), "首", 1)] + ([(g("low3_i"), "底2", 0)] if r["form"] == "C3" else [])
            line, n0 = (lambda x: lv + 0 * np.asarray(x, float)), g("a1") + 1
        fig, (ax, bx) = plt.subplots(2, 1, figsize=(13, 14), dpi=85)
        entry_ax(ax, e, r, pts, line, other, tb, r["stop"], g("ref_i"), n0)
        ax.set_title(f"小{no} {r['time'][:16]} {r['ladder']} {r['side']} {r['etype']} {r['form']} / 続かなかった抜けの足 {q.failed_bars}本、首の内側へ戻った={not q.still_outside and q.failed_bars > 0}", fontsize=13)
        name = r["ladder"]
        if name not in pairs:
            pairs[name] = C.Pair(bars, name)
        P, T = pairs[name], np.datetime64(pd.Timestamp(r["time"]))
        h1 = base[base.index < T]
        w = P.D[s].times[g("start_i")]
        tf = next(z for z in ("5min", "15min", "30min", "1h", "4h") if (T - w) / np.timedelta64(1, "s") / pd.Timedelta(z).total_seconds() < 130)
        gg = h1[h1.index >= pd.Timestamp(w) - 40 * pd.Timedelta(tf)].resample(tf).agg(dict(o="first", h="max", l="min", c="last")).dropna()
        candles(bx, *(gg[k].values for k in "ohlc"))
        at = lambda z: int(gg.index.searchsorted(pd.Timestamp(z), side="right")) - 1
        bx.plot([at(w), at(P.D[s].times[g("end_i")])], [r["wave_start"], r["wave_end"]], color=BLUE, lw=2.5)
        W = r["wave_end"] - r["wave_start"]
        bx.axhspan(*sorted((r["wave_end"] - .382 * W, r["wave_end"] - .618 * W)), color="#ffcc33", alpha=0.25)
        words = []
        for tf_, kd, z in rules.counted_lines(ctx, P.D[s], r, T):
            y = s * (z["lo"] if kd == "flip" else z["level"] if kd == "level" else z["ya"] + z["slope"] * (len(ctx.lines(s, tf_, T)["c"]) - 1 - z["a"]))
            bx.axhline(y, color={"flip": ORANGE, "slant": GREEN, "level": PURPLE}[kd], lw=1.4, ls="--" if kd == "slant" else "-")
            words.append(f"{tf_} {kd} {y:.3f}")
        bx.plot([len(gg) - 1], [r["entry"]], "o", color="black", ms=8, zorder=9)
        bx.set_title(f"波({tf}の足)。橙=役目が逆 緑=斜め(今の値) 紫=3回以上 : " + (" / ".join(words) or "数えた線なし(旗・三角の自分の線だけ)") + f"\n入る {r['entry']} 損切り {r['stop']}", fontsize=10)
        fig.tight_layout()
        fig.savefig(OUT / f"s{no:02d}.png")
        plt.close(fig)
        print(no, i, r["time"], r["ladder"], r["side"], r["etype"], r["form"], q[["used", "higher_top_between", "back_in_03", "left_other_side", "still_outside", "only_extra", "failed_bars", "wait_break", "wait_return"]].to_dict())


def big(res, _):
    import rules as Q
    d = pickle.loads((res / "b_all.pkl").read_bytes())["ver1"].reset_index(drop=True)
    chk = pd.read_csv(HERE.parent / "checks_big.csv", encoding="utf-8-sig")
    chk = chk[chk.ver == "ver1"].reset_index(drop=True)
    base = K.m1()
    B5 = K.bars_of(base, "M5")
    J = Q.load()
    for i in range(len(d)):
        if not chk.new.iat[i]:
            continue
        r, row = d.iloc[i].to_dict(), next(d.iloc[[i]].itertuples())
        s, t, tb, T = 1 if r["side"] == "long" else -1, int(r["i"]), int(r["brk_i"]), pd.Timestamp(r["time"])
        e = B5.iloc[:t + 1]
        h, l = (e.h.values, e.l.values) if s > 0 else (-e.l.values, -e.h.values)
        g = lambda k: int(r[k])
        seg = lambda y, a, b: (lambda x: y[a] + (y[b] - y[a]) / (b - a) * (np.asarray(x, float) - a))
        other = None
        if r["kind"] in ("S", "T"):
            pts = [(g("s"), "線", 1), (g("b"), "線", 1), (g("c1"), "反対", 0), (g("c2"), "反対", 0)]
            line, other, n0, sb = seg(h, g("s"), g("b")), seg(l, g("c1"), g("c2")), g("b") + 1, g("low_i")
        else:
            pts = [(g("test1_i"), "左肩" if r["form"] == "hs" else "底", 0), (g("neck1_i"), "首1", 1), (g("low_i"), "頭", 0), (g("neck_i"), "首2", 1), (g("low2_i"), "右肩", 0)]
            line, n0, sb = seg(h, g("neck1_i"), g("neck_i")), g("neck_i") + 1, g("right_i")
        fig, (ax, bx) = plt.subplots(2, 1, figsize=(13, 14), dpi=85)
        entry_ax(ax, e, r, pts, line, other, tb, r["stop3"], sb, n0)
        ax.set_title(f"大{i + 1} {r['time'][:16]} {r['side']} {r['kind']} {r['form'] or r['shape']} 入る {r['entry']} 損切り {r['stop3']} / 続かなかった抜けの足 {chk.failed_bars.iat[i]}本", fontsize=13)
        x = J.record(row)
        h4 = J.book.bars["H4"]
        n = J.book.closed("H4", np.datetime64(T))
        a = max(0, min(g("wave_start_h4") - 60, n - 200))
        v = h4.iloc[a:n]
        candles(bx, *(v[k].values for k in "ohlc"))
        bx.plot([g("wave_start_h4") - a, min(g("wave_end_h4"), n) - a], [r["wave_start"], r["wave_end"]], color=BLUE, lw=2.5)
        W = r["wave_end"] - r["wave_start"]
        bx.axhspan(*sorted((r["wave_end"] - .5 * W, r["wave_end"] - .618 * W)), color="#ffcc33", alpha=0.3)
        for q in str(chk.lines.iat[i]).split(" / "):
            col = ORANGE if q.startswith("役目") else GREEN if q.startswith("斜め") else PURPLE
            y = float(q.split("(")[0].split()[-1])
            bx.axhline(y, color=col, lw=1.4, ls="--" if col == GREEN else "-")
        bx.plot([n - a], [r["entry"]], "o", color="black", ms=8, zorder=9)
        bx.set_title(f"4時間足。橙=役目が逆 緑=斜め 紫=3回以上 / 根拠A={x['axis_a']} C={x['axis_c']} 4時間足の向き={x['favour']['H4']}", fontsize=11)
        fig.tight_layout()
        fig.savefig(OUT / f"b{i + 1:02d}.png")
        plt.close(fig)
        print("big", i + 1, r["time"])


if __name__ == "__main__":
    globals()[kind](Path(sys.argv[1]), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
