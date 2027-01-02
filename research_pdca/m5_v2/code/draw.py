"""python -B draw.py : sample pictures, chosen by fixed seed AFTER all rules. Every picture ends at the entry (or at the cancel). 実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import v2                                                  # noqa: E402  (runs the conditions gate first)
from v2 import np, pd, JST, SEED                           # noqa: E402
import matplotlib; matplotlib.use("Agg")                   # noqa: E402,E702
import matplotlib.pyplot as plt                            # noqa: E402
from matplotlib import font_manager as fm                  # noqa: E402
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/m5_v2"
DIR = {1: "上", -1: "下", 0: "不明"}
C_LINE, C_STOP, C_TGT, C_MM = "#0044dd", "#c00000", "#8a6d00", "#007700"


def candles(ax, w, lw=1.1):
    for k, (o, h, l, c) in enumerate(zip(w.o, w.h, w.l, w.c)):
        col = "#1a9b8a" if c >= o else "#e04848"
        ax.vlines(k, l, h, color=col, lw=lw)
        ax.add_patch(plt.Rectangle((k - .35, min(o, c)), .7, max(abs(c - o), .0015), color=col))


def spread_labels(ys, gap, lo, hi):
    idx = np.argsort(ys); pos = np.clip(np.array(ys, float)[idx], lo, hi)
    for _ in range(300):
        for q in range(1, len(pos)):
            x = gap - (pos[q] - pos[q - 1])
            if x > 0: pos[q - 1] -= x / 2; pos[q] += x / 2
        pos = np.clip(pos, lo, hi)
    out = np.empty(len(pos)); out[idx] = pos
    return out


def ticks(ax, w, count):
    n = len(w); step = max(1, n // count)
    ax.set_xticks(range(0, n, step)); ax.set_xticklabels([f"{t.month}/{t.day}\n{t.hour:02d}:{t.minute:02d}" for t in w.t.iloc[::step]], fontsize=13)
    ax.tick_params(axis="y", labelsize=14); ax.grid(alpha=.25)


def bars(d, tf, a, upto, price, entry_bar=True):
    """bars of tf from index a up to the moment `upto` (UTC). price = entry price: then a last partial bar is made from the minutes before."""
    X = d.X[tf]; end = d.end[tf]
    z = int(np.searchsorted(end, upto, "right"))                     # closed bars
    w = X.iloc[a:z].copy()
    if price is None: return w
    k = d.minute(upto); s = d.minute(end[z - 1]) if z else 0
    if not entry_bar and k <= s: return w
    m = d.m; fo = float(m["BidOpen"][k]) if entry_bar else price
    hs = [fo, price] + ([m["BidHigh"][s:k].max()] if k > s else []); ls = [fo, price] + ([m["BidLow"][s:k].min()] if k > s else [])
    last = dict(t=pd.Timestamp(upto).floor(dict(M5="5min", H1="1h")[tf]) + JST, end=pd.Timestamp(upto),
                o=float(m["BidOpen"][s]) if k > s else fo, h=float(max(hs)), l=float(min(ls)), c=price)
    return pd.concat([w, pd.DataFrame([last])], ignore_index=True)


def big_leg(d, upto, price, sg):
    x = d.X["H4"]; z = int(np.searchsorted(d.end["H4"], upto, "right"))
    w = x.iloc[:z]; day = (w.t - pd.Timedelta("7h")).dt.date
    keep = set(pd.unique(day)[-60:]); w = w[day.isin(keep)].reset_index(drop=True)
    best = (0, 0, 0, 1)
    lo_i = hi_i = 0
    for i in range(1, len(w)):
        if w.h.iat[i] - w.l.iat[lo_i] > best[0]: best = (w.h.iat[i] - w.l.iat[lo_i], lo_i, i, 1)
        if w.h.iat[hi_i] - w.l.iat[i] > best[0]: best = (w.h.iat[hi_i] - w.l.iat[i], hi_i, i, -1)
        if w.l.iat[i] < w.l.iat[lo_i]: lo_i = i
        if w.h.iat[i] > w.h.iat[hi_i]: hi_i = i
    size, a, b, s = best
    v0 = w.l.iat[a] if s > 0 else w.h.iat[a]; v1 = w.h.iat[b] if s > 0 else w.l.iat[b]
    pct = 100 * s * (v1 - price) / size
    md = lambda t: f"{t.month}/{t.day}"
    where = "動きの先端を超えた所" if pct < 0 else f"その {pct:.0f}% を戻した所" if pct <= 100 else f"全部戻して始点の先(戻り {pct:.0f}%)"
    return (f"大きい流れの中の位置(参考): 4時間足の直近60日で一番大きい動き = {'上げ' if s > 0 else '下げ'} {v0:.2f}→{v1:.2f}"
            f"({100 * size:.0f}pips, {md(w.t.iat[a])}〜{md(w.t.iat[b])})。今の値段は{where}。この{'買い' if sg > 0 else '売り'}は大きい動きと{'同じ向き' if s == sg else '逆向き'}。")


def cond_line():
    import csv
    rows = list(csv.DictReader(open(HERE / "CONDITIONS_USED.csv", encoding="utf-8")))
    n = {k: sum(r["in_reading"] == k for r in rows) for k in ("in", "part", "no")}
    return f"【条件の点検】資料の必須45項目のうち 入っている {n['in']}(うち絵で確かめた {n['in']})・半分 {n['part']}・入っていない {n['no']}。全部の条件での評価ではない。"


def span_hint(d, a, z):
    return float(d.h[a:z].max() - d.l[a:z].min())


def draw(d, r, path, title, reject=""):
    sg = r["sg"]; buy = sg > 0; pat = r["type"] == "pattern"; size = r["size"]; m = d.m
    entered = "km" in r
    if entered:
        upto = d.t[r["km"]]; entry = r["entry"]; stop = r["stop"]; spread = r["spread_pips"]
    else:
        if r.get("cancel_min") is not None:
            upto = d.t[r["cancel_min"]] + np.timedelta64(1, "m")          # the minute that cancelled it is shown
        else:
            upto = d.end["M5"][r["cancel_bar"]]
        km = max(d.minute(upto) - 1, 0)
        spread = round(100 * max(float(m["AskOpen"][km] - m["BidOpen"][km]), .004), 1)
        entry = r["neck"]; stop = r["end"] - sg * (spread / 100 + v2.BUF) if pat else None
    price = entry if entered else float(m["BidClose"][d.minute(upto) - 1]) if r.get("cancel_min") is not None else None
    i, j = r["brk"], r["conf"]
    first = min(b for _, b, _ in r["pts"]) if pat else i
    fk = int(np.searchsorted(d.end["M5"], upto, "right"))
    a = max(0, first - (50 if pat else 40))
    if fk - a < 90: a = max(0, fk - 90)
    w = bars(d, "M5", a, upto, price, entered); n = len(w); right = n + max(5, n // 14)
    F = r["F"]
    fig = plt.figure(figsize=(18, 15.5))
    ax = fig.add_axes([.052, .430, .665, .405 if reject else .430]); ax2 = fig.add_axes([.052, .105, .665, .225])
    candles(ax, w)
    MM = 2 * r["neck"] - r["deep"] if pat else None          # neck + pattern height in the trade direction
    vals = [w.l.min(), w.h.max(), r["neck"]] + ([stop] if stop else [])
    lo, hi = min(vals), max(vals); span = hi - lo
    on = {}
    for key, v in (("MM", MM), ("F", F)):
        if v is None: continue
        on[key] = lo - .5 * span <= v <= hi + .5 * span
    allv = vals + [MM if k == "MM" else F for k, q in on.items() if q]
    lo, hi = min(allv), max(allv); span = hi - lo
    ylo, yhi = lo - .11 * span, hi + .11 * span
    ax.set_ylim(ylo, yhi); ax.set_xlim(-2, right)
    ax.axvspan(i - a - .5, i - a + .5, color="#7a00cc", alpha=.18)
    ax.annotate("首を抜けた足" if pat else "線を抜けた足", (i - a, .99 if buy else .01), xycoords=("data", "axes fraction"), ha="right",
                va="top" if buy else "bottom", fontsize=14, color="#7a00cc")
    if pat:
        hs = r["kind"] == "hs"
        names = (dict(L1="底1", L2="底2", neck="首の山", LS="左肩", N1="首a", head="頭", N2="首b", RS="右肩") if buy else
                 dict(L1="天井1", L2="天井2", neck="首の谷", LS="左肩", N1="首a", head="頭", N2="首b", RS="右肩"))
        for nm, b, val in r["pts"]:
            up = (nm in ("neck", "N1", "N2")) == buy
            ax.plot(b - a, val, "o", ms=14, mfc="none", mec=C_LINE, mew=2.2)
            ax.annotate(names[nm], (b - a, val), xytext=(0, 12 if up else -12), textcoords="offset points", ha="center",
                        va="bottom" if up else "top", fontsize=14, color=C_LINE, fontweight="bold", bbox=dict(fc="white", ec="none", alpha=.7, pad=.5))
        line_from = min(b for nm, b, _ in r["pts"] if nm in ("neck", "N1", "N2")) - a
        ax.hlines(r["neck"], line_from, right, color=C_LINE, lw=2)
        stop_from = max(b for nm, b, _ in r["pts"]) - a
    else:
        L = r["line"]
        ax.hlines(L, -2, right, color=C_LINE, lw=2)
        ax.axhspan(L - v2.ZONE, L + v2.ZONE, color=C_LINE, alpha=.09)
        tb = r.get("touch_bar"); sb = r.get("sign_bar")
        if tb is not None:
            ax.plot(tb - a, (d.l if buy else d.h)[tb] - sg * .012 * span_hint(d, a, fk), "^" if buy else "v", ms=12, color=C_LINE, zorder=5)
        if sb is not None:
            ax.axvspan(sb - a - .5, sb - a + .5, color="#ffb000", alpha=.35)
            ax.annotate("反転の足", (sb - a, .01 if buy else .99), xycoords=("data", "axes fraction"), ha="right", va="bottom" if buy else "top", fontsize=14, color="#a06000")
        stop_from = (tb - a) if tb is not None else n - 12
    if stop: ax.hlines(stop, stop_from, right, color=C_STOP, lw=2.6, ls=(0, (7, 3)))
    if MM is not None and on["MM"]: ax.hlines(MM, n - 6, right, color=C_MM, lw=2, ls="--")
    if on["F"]: ax.hlines(F, n - 6, right, color=C_TGT, lw=2.4, ls="-.")
    if entered: ax.plot(n - 1, entry, marker="*", ms=24, color=C_STOP if reject else "black", mfc="none" if reject else "black", mew=2, zorder=6)
    else:
        ax.axvline(n - .4, color=C_STOP, lw=1.5, ls=":")
        ax.annotate("ここで取りやめ", (n - .4, .02 if buy else .98), xycoords=("data", "axes fraction"), ha="left", va="bottom" if buy else "top", fontsize=14, color=C_STOP)
    stop_pips = round(100 * sg * (entry - stop), 1) if stop else None
    height = r.get("height_pips")
    lab = [(r["neck"], (f"首の線 = {('★入る値段' if not reject else '☆入るはずの値段') if entered else '注文を置く所'}\n  {r['neck']:.3f}") if pat else
            (f"H1の{'山' if buy else '谷'}の線(帯 ±3pips)\n  {r['neck']:.3f}\n  {'▲' if buy else '▼'}=線まで戻った足" if r.get("touch_bar") is not None else f"H1の{'山' if buy else '谷'}の線\n  {r['neck']:.3f}"), C_LINE)]
    if not pat and entered:
        lab.append((entry, f"{'☆入るはずの値段' if reject else '★入る値段'} {entry:.3f}\n  線から {r['dist_line_pips']}pips", "black"))
    if stop:
        where = ("右肩" if r["kind"] == "hs" else f"2つ目の{'底' if buy else '天井'}") if pat else f"戻った時の{'安値' if buy else '高値'}"
        lab.append((stop, f"損切り {where}の少し外\n  {stop:.3f}  入る所から {stop_pips}pips", C_STOP))
    off = lambda k: "" if on[k] else f"(図の{'上' if buy else '下'}の外)"
    f_pips = round(100 * sg * (F - entry), 1)
    lab.append((F if on["F"] else (yhi if buy else ylo), f"利確1 流れの前の{'高値' if buy else '安値'}{off('F')}\n  {F:.3f}  入る所から {f_pips}pips", C_TGT))
    if MM is not None:
        lab.append((MM if on["MM"] else (yhi if buy else ylo), f"参考 型の高さぶん{off('MM')}\n  {MM:.3f}  入る所から {round(100 * sg * (MM - entry), 1)}pips", C_MM))
    ys = spread_labels([v for v, _, _ in lab], .12 * (yhi - ylo), ylo + .06 * (yhi - ylo), yhi - .06 * (yhi - ylo))
    tx = right + .045 * (right + 2)
    for (val, txt, col), y in zip(lab, ys):
        ax.plot([right, tx - .2], [min(max(val, ylo), yhi), y], color=col, lw=1, clip_on=False, zorder=2)
        ax.text(tx, y, txt, fontsize=14.5, color=col, va="center", ha="left", clip_on=False, zorder=8, bbox=dict(fc="white", ec="none", pad=1))
    ticks(ax, w, 7)
    stopword = ("☆(入るはずだった所)" if reject else "★(入る所)") if entered else "取りやめの時"
    ax.set_title(f"上の図: 5分足({stopword}で切ってあります。その先は描いていません)", fontsize=16, loc="left")
    # ---- H1: the whole pullback
    he = d.end["H1"]; ih = int(np.searchsorted(he, d.t[r["fm"]], "right"))
    fh = int(np.searchsorted(he, upto, "right"))
    a2 = max(0, min(ih - 30, fh - 60))
    if not pat: a2 = max(0, min(a2, r["q"] - 8))
    w2 = bars(d, "H1", a2, upto, price, entered); n2 = len(w2)
    candles(ax2, w2, 1.0)
    ih2 = min(ih - a2, n2 - 1)
    p0 = int(np.searchsorted(he, d.end["M5"][first], "left")) - a2
    ax2.axvspan(p0 - .5, n2 - .5, color=C_LINE, alpha=.11)
    ax2.plot(ih2, F, "v" if buy else "^", ms=14, color=C_TGT)
    ax2.hlines(F, ih2, n2 + 1, color=C_TGT, lw=1.8, ls="-.")
    ax2.hlines(r["neck"], p0 if pat else r["q"] - a2, n2 + 1, color=C_LINE, lw=1.6)
    if not pat: ax2.plot(r["q"] - a2, r["line"], "o", ms=14, mfc="none", mec=C_LINE, mew=2.2)
    if entered: ax2.plot(n2 - 1, entry, marker="*", ms=19, color=C_STOP if reject else "black", mfc="none" if reject else "black", mew=1.8, zorder=6)
    y0, y1 = min(w2.l.min(), F), max(w2.h.max(), F); s2 = y1 - y0
    ax2.set_ylim(y0 - .09 * s2, y1 + .09 * s2); ax2.set_xlim(-1, n2 + max(2, n2 // 40))
    other = w2.l.min() if buy else w2.h.max()
    ys = spread_labels([F, r["neck"], other], .26 * s2, y0, y1)
    ax2.annotate((f"▼流れの前の高値(利確1)\n  ここから戻し(下げ)が始まった" if buy else f"▲流れの前の安値(利確1)\n  ここから戻し(上げ)が始まった"),
                 xy=(1.01, ys[0]), xycoords=("axes fraction", "data"), fontsize=14, color=C_TGT, va="center", annotation_clip=False)
    ax2.annotate(("青い線 = 首の線" if pat else f"青い線と○ = 1時間足の{'山' if buy else '谷'}") + (("\n☆ = 入るはずの所" if reject else "\n★ = 入った所") if entered else "") + "\n青い帯 = 上の図の型の所" * pat
                 + "\n青い帯 = 抜けてから後" * (not pat), xy=(1.01, ys[1]), xycoords=("axes fraction", "data"), fontsize=14, color=C_LINE, va="center", annotation_clip=False)
    ticks(ax2, w2, 8)
    ax2.set_title("下の図: 1時間足で見た戻し全体(同じ所で切ってあります)", fontsize=16, loc="left")
    # ---- words
    shape = (("逆三尊" if buy else "三尊") if r["kind"] == "hs" else ("二つ底" if buy else "二つ天井")) if pat else "レジサポ転換(線を抜けて戻る)"
    when = str(pd.Timestamp(upto) + JST)[:16]
    x = lambda y: fig.text(.030, y[0], y[1], **y[2])
    x((.975, f"{title}  {'大きい波(向き=4時間足)' if size == 'BIG' else '小さい波(向き=1時間足)'}  {'買い' if buy else '売り'}  5分足 {shape}   "
       f"{('入るはずだった時' if reject else '入った時') if entered else '取りやめた時'} {when}(日本時間)", dict(fontsize=18.5, fontweight="bold")))
    rr = r.get("rr") if entered else None
    h_txt = f"型の高さ {height}pips" if pat else f"型の高さ なし(線の入り方。入る所から損切りまで {height}pips)" if entered else "型の高さ なし"
    ratio = "" if not stop else f"利確1まで {f_pips}pips ÷ 損切りまで {stop_pips}pips = RR {rr if rr is not None else round(f_pips / stop_pips, 2)}(2.0以上で入る)"
    x((.950, f"{h_txt} / スプレッド {spread}pips / {ratio}", dict(fontsize=15)))
    z = lambda tf: int(np.searchsorted(d.end[tf], upto, "right"))
    st = {tf: int(d.X["dir"][tf]["state"][z(tf) - 1]) if z(tf) else 0 for tf in ("D", "H4", "H1")}
    x((.927, f"プログラムの向き: 日足 {DIR[st['D']]} / 4時間足 {DIR[st['H4']]} / 1時間足 {DIR[st['H1']]}", dict(fontsize=15)))
    x((.905, big_leg(d, upto, price if price is not None else float(w.c.iat[-1]), sg), dict(fontsize=13.5, color="#444444")))
    if reject:
        x((.882, f"【入らない】理由: {reject}", dict(fontsize=18, color=C_STOP, fontweight="bold")))
    x((.045, "【実験・見本】王道の検証ではありません。結果は描いていません。観測専用 / READY通知不可 / 売買未使用", dict(fontsize=14)))
    x((.022, cond_line(), dict(fontsize=14)))
    fig.savefig(path, dpi=90); plt.close(fig)


def pick(pool, n, rng, used):
    pool = sorted([r for r in pool if ident(r) not in used], key=lambda r: (r["size"], r["brk"], r["sg"]))
    out = []
    for k in rng.permutation(len(pool)):
        r = pool[k]
        if ident(r) in used or len(out) == n: continue
        used.add(ident(r)); out.append(r)
    return out


def ident(r):
    return (r["sg"], r["type"], r["brk"])


def main():
    m1 = v2.load()
    d, res = v2.run(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"): f.unlink()
    pool = lambda size=None, typ=None, f=lambda r: True: [r for s in ("BIG", "SMALL") for t in ("pattern", "flip") for r in res[s][t]
                                                          if size in (None, s) and typ in (None, t) and f(r)]
    ok = lambda kind: (lambda r: r["drop"] == "" and r["kind"] == kind)
    rng = np.random.default_rng(SEED); used = set(); index = []
    todo = []
    for size in ("BIG", "SMALL"):
        todo += [("double", r) for r in pick(pool(size, "pattern", ok("double")), 2, rng, used)]
    todo += [("hs", r) for r in pick(pool(None, "pattern", ok("hs")), 4, rng, used)]
    for size in ("BIG", "SMALL"):
        todo += [("flip", r) for r in pick(pool(size, "flip", ok("flip")), 4, rng, used)]
    for n, (tag, r) in enumerate(todo, 1):
        name = f"sample_{n:02d}_{tag}_{r['size']}.png"
        draw(d, r, OUT / name, f"見本{n}"); index.append(dict(file=name, **v2.row(r), dropped_at=""))
    rej = []
    for reasons in (("height",), ("gap", "week"), ("spread",), ("ran",), ("ran",), ("rr",)):
        pass
    rej += pick(pool(f=lambda r: r["drop"] == "height"), 2, rng, used)
    wk = pick(pool(f=lambda r: r["drop"] in ("gap", "week")), 1, rng, used)
    rej += wk + pick(pool(f=lambda r: r["drop"] == "spread"), 2 - len(wk), rng, used)
    rej += pick(pool(f=lambda r: r["drop"] == "ran"), 2, rng, used)
    rej += pick(pool("BIG", "flip", lambda r: r["drop"] == "rr"), 1, rng, used) + pick(pool("SMALL", None, lambda r: r["drop"] == "rr"), 1, rng, used)
    seen = {(r["sg"], r["brk"]) for r in rej}
    for r in sorted(pool(None, "pattern", lambda r: r["kind"] == "hs" and r["drop"] != ""), key=lambda r: (r["brk"], r["size"])):
        if (r["sg"], r["brk"]) not in seen: seen.add((r["sg"], r["brk"])); rej.append(r)
    for n, r in enumerate(rej, 1):
        name = f"reject_{n:02d}_{r['drop']}_{r['size']}.png"
        why = v2.WHY[r["drop"]]
        if r["drop"] == "height": why += f"(型の高さ {r['height_pips']}pips < {v2.MIN_H[r['size']]:.0f}pips)"
        if r["drop"] == "rr": why += f"  RR {r['rr']} < 2.0"
        if r["drop"] == "ran": why += "(首の先へ型の高さより大きく走った後は、戻っても入らない)"
        if r["drop"] == "spread": why += f"(入る時 {r['spread_pips']}pips)"
        draw(d, r, OUT / name, f"見送り{n}" + ("(三尊の追加)" if n > 8 else ""), why); index.append(dict(file=name, **v2.row(r), dropped_at=r["drop"]))
    for q in index: q.pop("drop", None)
    with open(HERE / "tables/pictures.csv", "w", encoding="utf-8") as f:
        f.write(f"# {v2.BANNER}\n# 実験。結果なし。\n"); pd.DataFrame(index).to_csv(f, index=False)
    print(pd.DataFrame(index).to_string(index=False))
    # counts for the README
    P = pool(None, "pattern")
    for size in ("BIG", "SMALL"):
        L = [r for r in res[size]["pattern"] if r["drop"] == "ran"]
        print(size, "ran: already at the time the order would be placed", sum(r["cancel_bar"] == r["place_bar"] and r.get("cancel_min") is None for r in L), "of", len(L))


if __name__ == "__main__":
    main()
