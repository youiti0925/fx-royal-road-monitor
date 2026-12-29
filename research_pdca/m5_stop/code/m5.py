"""python -B m5.py : M5 entry + three stop candidates, sample pictures only. NOTHING after the fill; no outcome. 実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "research_pdca/signal_rebuild/code"), str(ROOT / "scripts")]
import conditions_gate                                    # noqa: E402
BANNER = conditions_gate.require(HERE)
import signals as S                                       # noqa: E402  (read only)
from signals import np, pd, gen, broad                    # noqa: E402
import matplotlib; matplotlib.use("Agg")                  # noqa: E402,E702
import matplotlib.pyplot as plt                           # noqa: E402
from matplotlib import font_manager as fm                 # noqa: E402
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
S.SIG = dict(BIG="M5", SMALL="M5")                        # in this process only: patterns on M5 in both settings
OUT = ROOT / "docs/research/m5_stop"
SEED, N, K = 20261229, 12, 2


def orders(X, size):
    x = X["M5"]; A = X["atr"]["M5"]; ep = S.episodes(X, size); out, seen = [], set()
    for b in sorted(S.patterns(X, size, ep), key=lambda b: b["j"]):
        if b["plain"] or b["j"] in seen: continue
        seen.add(b["j"]); j, sg = b["j"], b["sg"]; pts = {n: v for n, _, v in b["pts"]}
        low = pts["head"] if b["kind"] == "ihs" else b["end"]
        Ei = int(ep["Ei"][j])
        out.append(dict(size=size, kind=b["kind"], sg=sg, i=b["i"], j=j, pts=b["pts"], neck=float(b["neck"]), end=float(b["end"]),
                        low=float(low), MM=float(2 * b["neck"] - low), Ei=Ei, PE=float((x.h if sg > 0 else x.l).iat[Ei])))
    return out, ep


def fill(X, ep, r):
    """minute index of the first touch of the neckline (buy: ask, sell: bid) after the confirming bar, within N bars of the break."""
    x = X["M5"]; m = X["m1"]; t = m.t.values; sg = r["sg"]; last = r["i"] + N
    for k in range(r["j"] + 1, last + 1):
        if k >= len(x) or ep["side"][k] != sg: last = k - 1; break
    if last <= r["j"]: return None
    a = int(np.searchsorted(t, np.datetime64(x.end.iat[r["j"]]), "left")); z = int(np.searchsorted(t, np.datetime64(x.end.iat[last]), "left"))
    px = np.maximum(m.AskLow.values[a:z], m.BidLow.values[a:z] + .004) if sg > 0 else m.BidHigh.values[a:z]
    hit = np.flatnonzero(sg * (px - r["neck"]) <= 1e-9)
    return a + int(hit[0]) if len(hit) else None


def geometry(X, r, k):
    x = X["M5"]; m = X["m1"]; sg = r["sg"]; t = m.t.values[k]; e = r["neck"]
    fk = int(np.searchsorted(x.end.values, t, "right"))                        # M5 bar holding the fill minute
    spread = max(float(m.AskOpen.iat[k] - m.BidOpen.iat[k]), .004); buf = spread + .01
    adv = (x.l if sg > 0 else x.h).values
    sw = None
    for q in range(fk - 1 - K, K, -1):                                         # confirmed by the close of bar fk-1
        seg = adv[q - K:q + K + 1]
        if adv[q] == (seg.min() if sg > 0 else seg.max()) and sg * (e - adv[q]) > 0: sw = q; break
    stops = dict(A=float(adv[sw] - sg * buf), B=float(e - sg * buf), C=float(r["low"] - sg * buf), D=float(r["end"] - sg * buf))
    pips = lambda v: round(float(100 * abs(e - v)), 1)
    tg = dict(MM=round(float(100 * sg * (r["MM"] - e)), 1), PE=round(float(100 * sg * (r["PE"] - e)), 1))
    ran = (x.h if sg > 0 else x.l).values[r["i"]:fk]                           # furthest past the neck before the fill bar
    ran = float(100 * sg * ((ran.max() if sg > 0 else ran.min()) - e))
    height = 100 * sg * (e - r["low"])
    row = dict(size=r["size"], time_jst=str(pd.Timestamp(t) + broad.JST)[:16], side="buy" if sg > 0 else "sell", shape=r["kind"],
               entry=round(e, 3), right_shoulder_or_2nd=round(r["end"], 3), deepest=round(r["low"], 3), height_pips=round(float(height), 1), spread_pips=round(100 * spread, 1),
               buffer_pips=round(100 * buf, 1))
    for n, v in stops.items():
        row.update({f"stop{n}": round(v, 3), f"stop{n}_pips": pips(v), f"stop{n}_x_height": round(pips(v) / height, 2),
                    f"MM_div_stop{n}": round(tg["MM"] / pips(v), 2), f"PE_div_stop{n}": round(tg["PE"] / pips(v), 2)})
    row.update(MM_pips=tg["MM"], PE_pips=tg["PE"], bars_break_to_fill=fk - r["i"], swingA_bars_before_fill=fk - sw,
               ran_past_neck_pips=round(ran, 1), leg_back_pct_at_entry=round(float(100 * sg * (e - r["low"]) / (sg * (r["PE"] - r["low"]))), 0)
               if sg * (r["PE"] - r["low"]) > 0 else np.nan)
    return row, stops, sw, fk


def candles(ax, w, lw=1.1):
    for k, (o, h, l, c) in enumerate(zip(w.o, w.h, w.l, w.c)):
        col = "#1a9b8a" if c >= o else "#e04848"
        ax.vlines(k, l, h, color=col, lw=lw)
        ax.add_patch(plt.Rectangle((k - .35, min(o, c)), .7, max(abs(c - o), .0015), color=col))


def cut(X, tf, a, z, t, e):
    """bars a..z-1 of tf; the last one rebuilt from minutes up to the fill minute only."""
    w = X[tf].iloc[a:z].copy(); m = X["m1"]
    start = X[tf].end.values[z - 2]
    s = m[(m.t >= start) & (m.t < t)]; fo = float(m.BidOpen[m.t == t].iat[0])          # fill minute: only up to the entry price
    hs = [fo, e] + ([s.BidHigh.max()] if len(s) else []); ls = [fo, e] + ([s.BidLow.min()] if len(s) else [])
    for col, v in (("o", s.BidOpen.iat[0] if len(s) else fo), ("h", max(hs)), ("l", min(ls)), ("c", e)):
        w.iloc[-1, w.columns.get_loc(col)] = v
    return w


def spread_labels(ys, gap, lo, hi):
    """label heights: same order as the prices, at least gap apart."""
    idx = np.argsort(ys); pos = np.array(ys, float)[idx]
    pos = np.clip(pos, lo, hi)
    for _ in range(200):
        for q in range(1, len(pos)):
            d = gap - (pos[q] - pos[q - 1])
            if d > 0: pos[q - 1] -= d / 2; pos[q] += d / 2
        pos = np.clip(pos, lo, hi)
    out = np.empty(len(pos)); out[idx] = pos
    return out


def ticks(ax, w, count):
    n = len(w); step = max(1, n // count)
    ax.set_xticks(range(0, n, step)); ax.set_xticklabels([f"{t.month}/{t.day}\n{t.hour:02d}:{t.minute:02d}" for t in w.t.iloc[::step]], fontsize=12)
    ax.tick_params(axis="y", labelsize=13); ax.grid(alpha=.25)


def draw(X, r, k, path, title):
    row, stops, sw, fk = geometry(X, r, k)
    x = X["M5"]; m = X["m1"]; sg = r["sg"]; e = r["neck"]; t = m.t.values[k]
    fig = plt.figure(figsize=(17, 14))
    ax = fig.add_axes([.055, .455, .66, .465]); ax2 = fig.add_axes([.055, .152, .66, .215])
    first = min(b for _, b, _ in r["pts"]); a = max(0, first - 60)
    w = cut(X, "M5", a, fk + 1, t, e); candles(ax, w); n = len(w); right = n + max(6, n // 14)
    buy = sg > 0
    names = dict(L1="底1", L2="底2", neck="首の山", LS="左肩", N1="首の山a", head="頭", N2="首の山b", RS="右肩") if buy else \
        dict(L1="天井1", L2="天井2", neck="首の谷", LS="左肩", N1="首の谷a", head="頭", N2="首の谷b", RS="右肩")
    base = [w.l.min(), w.h.max(), stops["A"], stops["C"], stops["D"]]
    lo, hi = min(base), max(base); span = hi - lo
    on = {}
    for key in ("MM", "PE"):
        v = r[key]; on[key] = lo - .45 * span <= v <= hi + .45 * span
    lo, hi = min([lo] + [r[q] for q in on if on[q]]), max([hi] + [r[q] for q in on if on[q]]); span = hi - lo
    ylo, yhi = lo - .09 * span, hi + .09 * span
    ax.set_ylim(ylo, yhi); ax.set_xlim(-2, right)
    for nm, b, v in r["pts"]:
        up = (nm in ("neck", "N1", "N2")) == buy
        ax.plot(b - a, v, "o", ms=14, mfc="none", mec="#0044dd", mew=2.2)
        ax.annotate(names[nm], (b - a, v), xytext=(0, 13 if up else -13), textcoords="offset points", ha="center", va="bottom" if up else "top",
                    fontsize=14, color="#0044dd", fontweight="bold", bbox=dict(fc="white", ec="none", alpha=.75, pad=1))
    ax.axvspan(r["i"] - a - .5, r["i"] - a + .5, color="#7a00cc", alpha=.18)
    ax.annotate("首を抜けた足", (r["i"] - a, .985 if buy else .015), xycoords=("data", "axes fraction"), ha="right", va="top" if buy else "bottom",
                fontsize=13, color="#7a00cc")
    ax.plot(sw - a, (x.l if buy else x.h).iat[sw], "D", ms=10, mfc="none", mec="#c00000", mew=2.2)
    neck_from = min(b for nm, b, _ in r["pts"] if nm in ("neck", "N1", "N2")) - a
    ax.hlines(e, neck_from, right, color="#0044dd", lw=2)
    ax.hlines(stops["A"], sw - a, right, color="#c00000", lw=5, ls="-", alpha=.5)
    ax.hlines(stops["B"], n - 9, right, color="#ff8c00", lw=2, ls="--")
    ax.hlines(stops["C"], min(b for nm, b, _ in r["pts"] if nm in ("L1", "L2", "head", "RS")) - a, right, color="#8b008b", lw=2, ls=":")
    last_end = dict((nm, b) for nm, b, _ in r["pts"])["RS" if r["kind"] == "ihs" else "L2"] - a
    ax.hlines(stops["D"], last_end, right, color="#007c99", lw=2.2, ls=(0, (7, 3)), zorder=4)
    for key, col, ls in (("MM", "#007700", "--"), ("PE", "#8a6d00", "-.")):
        if on[key]: ax.hlines(r[key], n - 1, right, color=col, lw=2, ls=ls)
    ax.plot(n - 1, e, marker="*", ms=22, color="black", zorder=6)
    same = lambda s: (lambda t: f"({t}と同じ)" if t else "")("・".join(o for o in "ABCD" if o < s and abs(stops[o] - stops[s]) < 5e-4))
    q = lambda s: f"{row[f'stop{s}_pips']}pips" + same(s)
    hs = r["kind"] == "ihs"
    dname = ("右肩" if hs else f"2つ目の{'底' if buy else '天井'}(右肩の代わり)") + "の外"
    lab = [(e, f"首の線 = ★入る値段 {e:.3f}", "#0044dd"),
           (stops["A"], f"損切りA 直前の{'押し安値' if buy else '戻り高値'}(◇)の外\n  {stops['A']:.3f}  入る所から {q('A')}", "#c00000"),
           (stops["B"], f"損切りB 首の線の外\n  {stops['B']:.3f}  入る所から {q('B')}", "#d97000"),
           (stops["D"], f"損切りD {dname}\n  {stops['D']:.3f}  入る所から {q('D')}", "#007c99"),
           (stops["C"], f"損切りC 型の一番{'下' if buy else '上'}{'(頭)' if hs else ''}の外\n  {stops['C']:.3f}  入る所から {q('C')}", "#8b008b")]
    for key, col, name in (("MM", "#007700", "利確1 型の高さぶん"), ("PE", "#8a6d00", f"利確2 流れの前の{'高値' if buy else '安値'}")):
        out = "" if on[key] else f"(図の{'上' if buy else '下'}の外)"
        lab.append((r[key] if on[key] else (yhi if buy else ylo), f"{name}{out}\n  {r[key]:.3f}  入る所から {row[key + '_pips']}pips", col))
    ys = spread_labels([v for v, _, _ in lab], .108 * (yhi - ylo), ylo + .05 * (yhi - ylo), yhi - .05 * (yhi - ylo))
    tx = right + .045 * (right + 2)
    for (v, txt, col), y in zip(lab, ys):                                       # leader lines first, texts on top of them
        ax.plot([right, tx - .3], [min(max(v, ylo), yhi), y], color=col, lw=1, clip_on=False, zorder=2)
    for (v, txt, col), y in zip(lab, ys):
        ax.text(tx, y, txt, fontsize=13.5, color=col, va="center", ha="left", clip_on=False, zorder=8, bbox=dict(fc="white", ec="none", pad=1))
    ticks(ax, w, 7)
    ax.set_title("上の図: 5分足(★で切ってあります。その先は描いていません)", fontsize=15, loc="left")
    # ---- H1: the whole pullback
    h1 = X["H1"]; hend = h1.end.values
    ih = int(np.searchsorted(hend, x.end.values[r["Ei"]], "left")); fh = int(np.searchsorted(hend, t, "right"))
    a2 = max(0, min(ih - 24, fh - 60)); w2 = cut(X, "H1", a2, fh + 1, t, e); candles(ax2, w2, 1.0); n2 = len(w2)
    p0 = int(np.searchsorted(hend, x.end.values[first], "left")) - a2
    ax2.axvspan(p0 - .5, n2 - .5, color="#0044dd", alpha=.13)
    ax2.plot(ih - a2, r["PE"], "v" if buy else "^", ms=13, color="#8a6d00")
    ax2.hlines(r["PE"], ih - a2, n2 + 1, color="#8a6d00", lw=1.5, ls="-.")
    ax2.hlines(e, p0, n2 + 1, color="#0044dd", lw=1.5)
    ax2.plot(n2 - 1, e, marker="*", ms=18, color="black", zorder=6)
    y0, y1 = min(w2.l.min(), r["PE"]), max(w2.h.max(), r["PE"]); s2 = y1 - y0
    ax2.set_ylim(y0 - .08 * s2, y1 + .08 * s2); ax2.set_xlim(-1, n2 + max(2, n2 // 40))
    ys = spread_labels([r["PE"], e, (w2.l.min() if buy else w2.h.max())], .2 * s2, y0, y1)
    ax2.annotate(f"▼流れの前の{'高値' if buy else '安値'}\n  ここから{'下げ' if buy else '上げ'}(戻し)が始まった" if buy else
                 f"▲流れの前の安値\n  ここから上げ(戻し)が始まった", xy=(1.01, ys[0]), xycoords=("axes fraction", "data"), fontsize=13.5, color="#8a6d00", va="center", annotation_clip=False)
    ax2.annotate("青い線 = 首の線\n★ = 入った所\n青い帯 = 上の図の型の所", xy=(1.01, ys[1]), xycoords=("axes fraction", "data"), fontsize=13.5, color="#0044dd", va="center", annotation_clip=False)
    ticks(ax2, w2, 8)
    ax2.set_title("下の図: 1時間足で見た戻し全体(同じく★まで)", fontsize=15, loc="left")
    # ---- words
    big = r["size"] == "BIG"
    shape = ("逆三尊" if buy else "三尊") if r["kind"] == "ihs" else ("二つ底" if buy else "二つ天井")
    fig.text(.055, .975, f"{title}  {'大きい波(向き=4時間足)' if big else '小さい波(向き=1時間足)'}  {'買い' if buy else '売り'}  5分足の{shape}   入った時 {row['time_jst']}(日本時間)", fontsize=19, fontweight="bold")
    fig.text(.055, .949, f"型の高さ {row['height_pips']}pips / 抜けた足から{row['bars_break_to_fill']}本目で首まで戻った / 戻る前に首の先へ最大 {row['ran_past_neck_pips']}pips / 「少し外」= スプレッド+1pip = {row['buffer_pips']}pips(AIの仮の決め方)" + (" ※スプレッドが広い時間" if row["spread_pips"] > 2 else ""), fontsize=13.5)
    rt = lambda ss: "      ".join(f"損切り{s}: 利確1は{row['MM_div_stop' + s]}倍・利確2は{row['PE_div_stop' + s]}倍" for s in ss)
    fig.text(.055, .087, "利確までの幅 ÷ 損切りまでの幅      " + rt("AB"), fontsize=14)
    fig.text(.262, .069, rt("CD"), fontsize=14)
    fig.text(.055, .048, "損切りBは「5分足の実体が首の線の向こうで終わったら降りる」の意味。実際の損はこの幅より大きくなることがあります。", fontsize=12.5, color="#d97000")
    fig.text(.055, .027, "【実験・見本】王道の検証ではありません。結果は描いていません。観測専用 / READY通知不可 / 売買未使用", fontsize=13)
    fig.text(.055, .008, BANNER.split(" 入っていない:")[0], fontsize=12)
    fig.savefig(path, dpi=90); plt.close(fig)
    return dict(file=str(path), **row)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"): f.unlink()
    m1 = gen.load_m1(); assert m1.t.max() < pd.Timestamp("2024-02-01")
    X = S.prepare(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    rows, counts = [], []
    for size in ("BIG", "SMALL"):
        O, ep = orders(X, size)
        F = [(r, k) for r in O for k in [fill(X, ep, r)] if k is not None]
        counts.append(dict(size=size, patterns=len(O), filled=len(F), patterns_buy=sum(r["sg"] > 0 for r in O), filled_buy=sum(r["sg"] > 0 for r, _ in F)))
        rng = np.random.default_rng([SEED, size == "BIG"])
        t0, t1 = np.datetime64("2022-03-01"), np.datetime64("2023-10-15")
        at = t0 + np.timedelta64(int(rng.integers(0, int((t1 - t0) / np.timedelta64(1, "h")))), "h")
        F.sort(key=lambda q: q[1]); t = X["m1"].t.values
        q = [f for f in F if t[f[1]] >= at] + [f for f in F if t[f[1]] < at]
        pick = q[:6]
        sides = {r["sg"] for r, _ in pick}
        if len(sides) == 1: pick += [f for f in q[6:] if f[0]["sg"] not in sides][:2]
        taken = {k for _, k in pick}
        drawn = {d["time_jst"] for d in rows}          # the same fill can be in both settings: not drawn twice
        hsx = [f for f in q if f[0]["kind"] == "ihs" and f[1] not in taken and str(pd.Timestamp(t[f[1]]) + broad.JST)[:16] not in drawn][:2]
        hs = [r for r in O if r["kind"] == "ihs"]; hf = [r for r, _ in F if r["kind"] == "ihs"]
        counts[-1].update(hs_patterns=len(hs), hs_filled=len(hf), hs_patterns_sell=sum(r["sg"] < 0 for r in hs), hs_filled_sell=sum(r["sg"] < 0 for r in hf))
        base_n = len(pick)
        for n, (r, k) in enumerate(pick + hsx, 1):
            tag = "(三尊の追加)" if n > base_n else "(反対側の追加)" if n > 6 else ""
            rows.append(draw(X, r, k, OUT / f"sample_{size}_{n}.png", f"見本{'大' if size == 'BIG' else '小'}{n}{tag}"))
        print(size, "seed moment", at)
    head = f"# {BANNER}\n# 実験。形の寸法だけ(結果ではない)。観測専用 / READY通知不可 / 売買未使用。\n"
    for name, d in (("samples.csv", rows), ("counts.csv", counts)):
        with open(HERE / "tables" / name, "w", encoding="utf-8") as f:
            f.write(head); pd.DataFrame(d).to_csv(f, index=False)
    print(pd.DataFrame(counts).to_string(index=False))
    print(pd.DataFrame(rows).drop(columns="file").T.to_string())


if __name__ == "__main__":
    main()
