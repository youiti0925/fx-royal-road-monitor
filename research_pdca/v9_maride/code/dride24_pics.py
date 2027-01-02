"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
「近い損切り(元の半分)で早く切って、切り替わりを確かめてから入り直す」形の絵 39 枚(数える前に見る用)。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride24_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride21_pics as D  # noqa: E402
from dride21_pics import H, MIN, R, Image, np, pd, picture_gate, plt, candles  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride24"
OUTCOME = {"stop": "損切り", "target": "利確", "life_end": "期限"}
RULE = ("# AI-assumed. near stop = e - sg*0.5*stop_pips_C/100; target = e + sg*target_pips_C/100; life end = time_utc+10 days. "
        "Attempt 1 enters at late_utc at e. After a stop-out, 5m bars (clock-aligned; BUY Bid, SELL Ask) are built from 1m bars "
        "after the stop-out minute; at the first completed 5m bar closing beyond e (BUY close>e, SELL close<e) re-enter at the "
        "next 1m bar open time at price e2 = that close (no re-entry if e2 is already beyond target; max 3 attempts). Stop and "
        "target stay at attempt 1 levels. Exits BUY Bid / SELL Ask, stop checked before target in a bar (also in the entry bar), "
        "fill at the level, life_end = last close before life end (data before 2024-02-01). pips = (out - in_price)*sg*100 per "
        "attempt. Times UTC (bar open).\n")


def pick():
    k = pd.read_csv(R.OUT / "dride24_rows.csv", comment="#")
    t = pd.concat([pd.read_csv(R.OUT / f, comment="#", parse_dates=["time_utc", "late_utc"])
                   for f in ("dride10_late.csv", "dride11_late.csv")])
    p = k.merge(t, on=["row", "N"], how="left", validate="one_to_one")
    assert len(p) == len(k) == 39 and p.late_utc.notna().all() and (p.valid_C == 1).all()
    p = p.sort_values(["late_utc", "row"]).reset_index(drop=True)
    p.insert(0, "name", [f"V{i + 1:02d}" for i in range(len(p))])
    return p


def confirm(f, s, e, sg, j):
    """j = 損切りの 1 分足。次に入る (1 分足の位置, 値段)。無ければ None。"""
    five = f[s + "Close"].iloc[j + 1:].resample("5min").last().dropna()
    for t, close in five[(five - e) * sg > 0].items():
        i = f.index.searchsorted(t + 5 * MIN)
        return (i, float(close)) if i < len(f) else None
    return None


def attempts(m1, q, sg):
    e = q.late_price
    near = e - sg * .5 * q.stop_pips_C / 100
    target = e + sg * q.target_pips_C / 100
    f = m1[(m1.index >= q.late_utc) & (m1.index < q.time_utc + pd.Timedelta(days=10))]
    s = "Bid" if sg > 0 else "Ask"
    hi, lo, cl = (f[s + c].to_numpy() for c in ("High", "Low", "Close"))
    fav, bad = (hi, lo) if sg > 0 else (lo, hi)
    out, i, entry = [], 0, e
    for k in (1, 2, 3):
        if k > 1:
            nxt = confirm(f, s, e, sg, j)
            if nxt is None or (nxt[1] - target) * sg >= 0:
                break
            i, entry = nxt
        for j in range(i, len(f)):
            if (bad[j] - near) * sg <= 0:
                reason, price = "stop", near
                break
            if (fav[j] - target) * sg >= 0:
                reason, price = "target", target
                break
        else:
            j, reason, price = len(f) - 1, "life_end", cl[-1]
        out.append(dict(attempt=k, in_utc=f.index[i], in_price=round(float(entry), 3), out_utc=f.index[j],
                        out_reason=reason, price=price,
                        pips=round(float(sg * (price - entry) * 100), 1)))
        if reason != "stop":
            break
    return near, target, out


def panel(ax, f, q, sg, near, target, tries, step, title):
    candles(ax, f)
    n = len(f)
    levels = [(q.late_price, "black", "-", 1.3, picture_gate.entry_label(sg, q.late_price, near, target)),
              (near, "#d00000", "--", 1.3, f"近い損切り {q.stop_pips_C / 2:.1f} p"),
              (q.stop_C, "grey", "--", .8, f"元の損切り {q.stop_pips_C:.1f} p"),
              (target, "#008a2e", "--", 1.3, f"利確 {q.target_pips_C:.1f} p")]
    lo = min([f.BidLow.min()] + [v[0] for v in levels])
    hi = max([f.BidHigh.max()] + [v[0] for v in levels])
    pad = (hi - lo) * .09
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n * 1.14)
    used = []
    for val, color, style, width, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=style, lw=width, zorder=2)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .05 for u in used):
            y += .01
        used.append(y)
        ax.text(n * 1.008, lo + y * (hi - lo), text, color=color, fontsize=10, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    inside = lambda ts: f.index[0] <= ts < f.index[-1] + step
    at = lambda ts: max(f.index.searchsorted(ts, side="right") - 1, 0)
    off, stack = [], {}
    for t in tries:
        k = t["attempt"]
        if inside(t["in_utc"]):
            x = at(t["in_utc"])
            level = stack.get(x // max(n // 60, 1), 0)  # 近い番号は縦にずらす
            stack[x // max(n // 60, 1)] = level + 1
            ax.axvline(x, color="black", ls=":", lw=1.1, zorder=2)
            ax.plot(x, t["in_price"], marker="^" if sg > 0 else "v", ms=9, color="#0050d0", mec="black", ls="", zorder=8)
            ax.text(x, .985 - .06 * level, str(k), color="black", fontsize=11, transform=ax.get_xaxis_transform(),
                    va="top", ha="center", zorder=9, bbox=dict(facecolor="white", edgecolor="black", pad=1.5))
        else:
            off.append(f"入り{k} {t['in_utc']:%m-%d %H:%M}")
        if inside(t["out_utc"]):
            x = at(t["out_utc"])
            ax.plot(x, t["price"], marker="X", ms=11, color="#ff00ff", mec="black", ls="", zorder=8)
            ax.annotate(str(k), (x, t["price"]), textcoords="offset points", xytext=(6, -12 if sg > 0 else 6),
                        color="#a000a0", fontsize=10, zorder=9)
        else:
            off.append(f"出口{k} {t['out_utc']:%m-%d %H:%M}")
    if off:
        title += "  ※図の外: " + "、".join(off)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    m1 = m1[m1.index < pd.Timestamp("2024-02-01", tz=m1.index.tz)]
    b60, b5 = R.bars(m1, "60min"), R.bars(m1, "5min")
    rows = []
    for q in pick().itertuples():
        name = q.name
        sg = 1 if q.side == "BUY" else -1
        near, target, tries = attempts(m1, q, sg)
        rows += [dict(name=name, row=q.row, N=q.N, side=q.side, **{k: t[k] for k in
                      ("attempt", "in_utc", "in_price", "out_utc", "out_reason", "pips")}) for t in tries]
        start = (q.late_utc - 24 * H).floor("60min")
        h = b60[(b60.index >= start) & (b60.index <= tries[-1]["out_utc"] + 12 * H)]
        cut = len(h) > 300
        h = h.iloc[:300]
        five = b5[(b5.index >= q.late_utc - 2 * H) & (b5.index <= q.late_utc + 36 * H)]
        fig = plt.figure(figsize=(16, 12), dpi=100)
        fig.text(.05, .982, f"{name}  {q.side}  {q.N} 時間後  元の損切り {q.stop_pips_C:.1f} / 近い損切り "
                            f"{q.stop_pips_C / 2:.1f} / 利確 {q.target_pips_C:.1f} pips", fontsize=15, va="center")
        res = " / ".join(f"{t['attempt']} 回目 {OUTCOME[t['out_reason']]} {t['pips']:+.1f}" for t in tries)
        fig.text(.05, .958, f"{res} pips", fontsize=13, va="center")
        fig.text(.05, .936, f"近い損切りで: {picture_gate.headline(sg, q.late_price, near, target)}   時刻は UTC",
                 fontsize=11, va="center")
        a1, a2 = (fig.add_axes([.055, b, .93, .39]) for b in (.51, .045))
        panel(a1, h, q, sg, near, target, tries, H, "60分足 Bid" + ("(長いので 300 本まで)" if cut else ""))
        panel(a2, five, q, sg, near, target, tries, 5 * MIN, "5分足 Bid(入る 2 時間前 〜 36 時間後)")
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(R.OUT / "dride24_attempts.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        pd.DataFrame(rows).to_csv(fh, index=False)
    got = list(DOC.glob("V*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
