"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 49 回:「近い損切り(元の半分)で早く切って、入り直す」形の絵 33 枚(数える前に見る用)。合計・勝率は計算しない。
r44_rows.csv の 33 回。R01 は r44 の A01 と同じ回。60 分足・5 分足(Bid)。
  python -B research_pdca/bb_playbook/code/r49_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
import r30_fills as F                                                        # noqa: E402
from r30_pics import bars                                                    # noqa: E402

plt, Image, np, pd = D.plt, D.Image, F.np, F.pd
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r49"
H, MIN = pd.Timedelta(hours=1), pd.Timedelta(minutes=1)
OUTCOME = {"stop": "損切り", "target": "利確", "life_end": "期限"}
RULE = ("# experiment only / not traded / AI-assumed. BUY (SELL mirrored). D=stop_pips_A/100; e=late_price; "
        "near stop = e - sg*0.5*D; target = e + sg*target_pips_A/100; life end = signal_utc+10 days. "
        "Attempt 1 enters at late_utc at e; after a stop-out re-enter at e on the first later 1m bar whose favourable "
        "side trades back to e (BUY Bid high>=e, SELL Ask low<=e), max 3 attempts. BUY entered at Ask, stop/target on Bid "
        "high/low; SELL entered at Bid, checked on Ask; stop checked before target in a bar (also the re-entry bar); "
        "fill at the level; life_end = last close before life end. pips per attempt, 0.5 cost subtracted from every "
        "attempt. Data before 2024-02-01. Times UTC (bar open).\n")


def attempts(m1, q, sg):
    e = q.late_price
    near = e - sg * .5 * q.stop_pips_A / 100
    target = e + sg * q.target_pips_A / 100
    f = m1[(m1.index >= q.late) & (m1.index < q.t + F.LIFE)]
    s = "Bid" if sg > 0 else "Ask"
    hi, lo, cl = (f[s + c].to_numpy() for c in ("High", "Low", "Close"))
    fav, bad = (hi, lo) if sg > 0 else (lo, hi)
    out, i = [], 0
    for k in (1, 2, 3):
        if k > 1:
            back = np.flatnonzero((fav[i:] - e) * sg >= -1e-9)
            if not len(back):
                break
            i += back[0]
        for j in range(i, len(f)):
            if (bad[j] - near) * sg <= 1e-9:
                reason, price = "stop", near
                break
            if (fav[j] - target) * sg >= -1e-9:
                reason, price = "target", target
                break
        else:
            j, reason, price = len(f) - 1, "life_end", cl[-1]
        out.append(dict(attempt=k, in_utc=f.index[i], out_utc=f.index[j], out_reason=reason, price=price,
                        pips=round(float(sg * (price - e) * 100 - .5), 1)))
        if reason != "stop":
            break
        i = j + 1
    return near, target, out


def panel(ax, f, q, sg, near, target, tries, step, title):
    n = len(f)
    D.candles(ax, np.arange(n), f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    half = q.stop_pips_A / 2
    levels = [(q.late_price, "black", "-", 1.3, picture_gate.entry_label(sg, q.late_price, near, target)),
              (near, "#d00000", "--", 1.3, f"近い損切り {half:.1f} p"),
              (q.stop_A, "grey", "--", .8, f"元の損切り {q.stop_pips_A:.1f} p"),
              (target, "#008a2e", "--", 1.3, f"利確 {q.target_pips_A:.1f} p")]
    lo = min([f.bl.min()] + [v[0] for v in levels])
    hi = max([f.bh.max()] + [v[0] for v in levels])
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
            ax.plot(x, q.late_price, marker="^" if sg > 0 else "v", ms=9, color="#0050d0", mec="black", ls="", zorder=8)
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
    m1 = F.load_m1()
    assert m1.DateTime.max() < F.CUT
    m1 = m1.set_index("DateTime")
    want = pd.read_csv(F.TABLES / "r44_rows.csv", comment="#")
    t = pd.concat([pd.read_csv(F.TABLES / f, comment="#") for f in ("r33_late.csv", "r35_late.csv")])
    p = want[["row", "N"]].merge(t, on=["row", "N"], how="left", validate="one_to_one")
    assert (p.alive == 1).all() and (p.valid_A == 1).all()
    p = p.assign(t=pd.to_datetime(p.signal_utc), late=pd.to_datetime(p.late_utc))
    p = p.sort_values(["late", "row", "N"]).reset_index(drop=True)
    old = pd.read_csv(F.TABLES / "r44_pics.csv", comment="#")
    assert list(zip(p.row, p.N)) == list(zip(old.row, old.N))
    bid = m1.rename(columns=dict(BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc"))[["bo", "bh", "bl", "bc"]]
    b60, b5 = bars(bid, 60), bars(bid, 5)
    rows = []
    for n, q in enumerate(p.itertuples(), 1):
        name, sg = f"R{n:02d}", 1 if q.side == "buy" else -1
        near, target, tries = attempts(m1, q, sg)
        rows += [dict(name=name, row=q.row, N=q.N, side=q.side, **{k: a[k] for k in
                      ("attempt", "in_utc", "out_utc", "out_reason", "pips")}) for a in tries]
        start = (q.late - 24 * H).floor("60min")
        h = b60[(b60.index >= start) & (b60.index <= tries[-1]["out_utc"] + 12 * H)]
        cut = len(h) > 300
        h = h.iloc[:300]
        five = b5[(b5.index >= q.late - 2 * H) & (b5.index <= q.late + 36 * H)]
        half = q.stop_pips_A / 2
        fig = plt.figure(figsize=(16, 12), dpi=100)
        fig.text(.05, .982, f"{name}  {q.side.upper()}  {q.N} 時間後  元の損切り {q.stop_pips_A:.1f} / 近い損切り "
                            f"{half:.1f} / 利確 {q.target_pips_A:.1f} pips", fontsize=15, va="center")
        res = " / ".join(f"{a['attempt']} 回目 {OUTCOME[a['out_reason']]} {a['pips']:+.1f}" for a in tries)
        fig.text(.05, .958, f"{res} pips(各回 0.5 pips の費用込み)", fontsize=13, va="center")
        ok = picture_gate.check(sg, q.late_price, near, target)[0]
        fig.text(.05, .936, f"近い損切りで: {picture_gate.headline(sg, q.late_price, near, target)}   "
                            f"row {q.row}  実験 / 売買未使用  時刻は UTC", fontsize=11, va="center",
                 color="black" if ok else "#d00000")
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
    with open(F.TABLES / "r49_attempts.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        pd.DataFrame(rows).to_csv(fh, index=False)
    got = list(DOC.glob("R*.png"))
    print("pictures", len(got), "names", len({r["name"] for r in rows}), "max bytes", max(f.stat().st_size for f in got))
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
