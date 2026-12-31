"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride24_reveal.py の「conf・最大 3 回」の入り直し(2・3 回目)の、入り直す瞬間で止めた絵。
その後の値動きも結果も描かない・表に入れない。最大 48 枚(RandomState(25))。
  python -B research_pdca/v9_maride/code/dride25_pics.py"""
import glob
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dride13_pics import R, Image, np, pd, picture_gate, plt, candles  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride25"
V = R.OUT
RULE = ("# AI-assumed, no outcomes. Scenes: d as in dride24_reveal.py, first row per row among N in (8,12), "
        "stop_pips_C>=30. Attempt logic sim(conf, K=3): near stop = e - sg*0.5*stop_pips_C/100; target = "
        "e + sg*target_pips_C/100; after a stop-out, the first later 5m bar (clock-aligned; BUY Bid, SELL Ask) closing "
        "beyond e (and short of target) re-enters at the next 1m bar at in_price = that close; same stop and target. "
        "Rows = attempts 2 and 3 (max 48, RandomState(25), order shuffled with it). Data before 2024-02-01. UTC.\n")

m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(R.ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz")))])
m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
m1 = m1[m1.t < "2024-02-01"].sort_values("t")
T = m1.t.values
MIN = m1.t.dt.minute.values
BH, BL, BC, AH, AL, AC = (m1[c].values for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))


def scenes():
    d = pd.concat([pd.read_csv(V / "dride10_late.csv", comment="#"), pd.read_csv(V / "dride11_late.csv", comment="#")])
    d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2)].copy()
    d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1)
    d["t"] = pd.to_datetime(d.late_utc)
    f8 = d[d.N.isin([8, 12])].sort_values(["row", "N"]).groupby("row").head(1)
    f8 = f8[f8.stop_pips_C >= 30]
    assert len(f8) == 61, len(f8)
    return f8


def sim(q, K=3, k=0.5):
    """dride24_reveal.sim(q, "conf", K) の入り方だけ。入るたびに記録する。"""
    sg, e, sp = q.sg, q.late_price, k * q.stop_pips_C / 100
    stop = e - sg * sp
    tgt = e + sg * q.target_pips_C / 100
    i0 = np.searchsorted(T, np.datetime64(q.t))
    i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.time_utc) + pd.Timedelta(days=10)))
    hi, lo, cl = (BH, BL, BC) if sg > 0 else (AH, AL, AC)
    inpos, n, arm = True, 1, False
    tries = [dict(k=1, i=i0, price=e, stop_i=None)]
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]
        fav = hi[i] if sg > 0 else lo[i]
        if not inpos:
            if arm:
                arm, inpos = False, True
                n += 1
                tries.append(dict(k=n, i=i, price=c5, stop_i=None))
            else:
                if MIN[i] % 5 == 4 and i > istop:
                    c5 = cl[i]
                    if (c5 - e) * sg > 0 and (c5 - tgt) * sg < 0:
                        arm = True
                continue
        if (worst - stop) * sg <= 0:
            tries[-1]["stop_i"] = i
            inpos, istop = False, i
            if n >= K:
                break
            continue
        if (fav - tgt) * sg >= 0:
            break
    return stop, tgt, tries


def panel(ax, f, q, stop, tgt, cur, earlier, step, title, zoom=False):
    candles(ax, f)
    n = len(f)
    sg, e, c = q.sg, q.late_price, cur["price"]
    ax.plot(np.arange(n), f.ma.to_numpy(), color="#888888", lw=1.0, zorder=2)
    levels = [(e, "black", "-", 1.3, "入る値段(元)"),
              (c, "#0050d0", "-", 1.3, f"入り直し({picture_gate.entry_label(sg, c, stop, tgt)})"),
              (stop, "#d00000", "--", 1.3, f"近い損切り {(c - stop) * sg * 100:.1f} p"),
              (tgt, "#008a2e", "--", 1.3, f"利確 {(tgt - c) * sg * 100:.1f} p")]
    inc = levels[:3] if zoom else levels  # 下の図は足が潰れないよう、利確を縦の範囲に入れない
    lo = min([f.BidLow.min()] + [v[0] for v in inc])
    hi = max([f.BidHigh.max()] + [v[0] for v in inc])
    pad = (hi - lo) * .09
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n * 1.16)
    if not lo <= tgt <= hi:
        levels = levels[:3]
        ax.text(.995, .97 if sg > 0 else .03, f"利確 {(tgt - c) * sg * 100:.1f} p は図の{'上' if sg > 0 else '下'}の外",
                color="#008a2e", fontsize=10, transform=ax.transAxes, ha="right", va="top" if sg > 0 else "bottom")
    used = []
    for val, color, style, width, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=style, lw=width, zorder=2)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .065 for u in used):
            y += .01
        used.append(y)
        ax.text(n * 1.008, lo + y * (hi - lo), text, color=color, fontsize=10, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    at = lambda ts: max(f.index.searchsorted(ts, side="right") - 1, 0)
    inside = lambda ts: ts >= f.index[0]
    off = []
    for t in earlier:
        ti, to = pd.Timestamp(T[t["i"]]), pd.Timestamp(T[t["stop_i"]])
        if inside(ti):
            ax.axvline(at(ti), color="black", ls=":", lw=1.1, zorder=2)
            ax.plot(at(ti), t["price"], marker="^" if sg > 0 else "v", ms=9, color="#0050d0", mec="black", ls="", zorder=8)
            ax.text(at(ti), .985, str(t["k"]), fontsize=11, transform=ax.get_xaxis_transform(), va="top", ha="center",
                    zorder=9, bbox=dict(facecolor="white", edgecolor="black", pad=1.5))
        else:
            off.append(f"入り{t['k']} {ti:%m-%d %H:%M}")
        if inside(to):
            ax.axvline(at(to), color="#a000a0", ls=":", lw=1.1, zorder=2)
            ax.plot(at(to), stop, marker="X", ms=11, color="#ff00ff", mec="black", ls="", zorder=8)
        else:
            off.append(f"損切り{t['k']} {to:%m-%d %H:%M}")
    ax.plot(n - 1, c, marker="^" if sg > 0 else "v", ms=10, color="white", mec="#0050d0", mew=2, ls="", zorder=9)
    if off:
        title += "  ※図の前: " + "、".join(off)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    cases = []
    for q in scenes().itertuples():
        stop, tgt, tries = sim(q)
        cases += [(q, stop, tgt, tries[:j], t) for j, t in enumerate(tries) if t["k"] in (2, 3)]
    total = len(cases)
    rng = np.random.RandomState(25)
    keep = rng.choice(total, 48, replace=False) if total > 48 else np.arange(total)
    order = rng.permutation(keep)
    bid = m1.set_index("t")
    bid = bid[~bid.index.duplicated()]
    rows = []
    for no, idx in enumerate(order, 1):
        q, stop, tgt, earlier, cur = cases[idx]
        name, c, sg = f"W{no:02d}", cur["price"], q.sg
        now = pd.Timestamp(T[cur["i"]])
        past = bid[bid.index < now]  # 入り直す 1 分足より前だけ(決めた時点で見えている物)
        past = past[past.index >= now - pd.Timedelta(days=40)]
        frames = []
        for rule, count in (("60min", 120), ("5min", 144)):
            b = R.bars(past, rule)
            b["ma"] = b.BidClose.rolling(20).mean()
            frames.append(b.iloc[-count:])
        fig = plt.figure(figsize=(16, 12), dpi=100)
        fig.text(.05, .978, f"{name}  {q.side}  入り直し {cur['k']} 回目   損切りまで {(c - stop) * sg * 100:.1f} / "
                            f"利確まで {(tgt - c) * sg * 100:.1f} pips", fontsize=15, va="center")
        ok = picture_gate.check(sg, c, stop, tgt)[0]
        fig.text(.05, .953, f"{picture_gate.headline(sg, c, stop, tgt)}   右端 = 入り直す時 {now:%Y-%m-%d %H:%M} UTC",
                 fontsize=12, va="center", color="black" if ok else "#d00000")
        a1, a2 = (fig.add_axes([.055, b, .93, .40]) for b in (.515, .045))
        panel(a1, frames[0], q, stop, tgt, cur, earlier, "60min", "60分足 Bid(直近 5 日分 = 120 本、灰 = 20本平均)")
        panel(a2, frames[1], q, stop, tgt, cur, earlier, "5min", "5分足 Bid(直近 12 時間分 = 144 本、灰 = 20本平均)", zoom=True)
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
        rows.append(dict(name=name, row=q.row, N=q.N, side=q.side, attempt=cur["k"], in_utc=now,
                         in_price=round(float(c), 3), stop_price=round(float(stop), 3),
                         e=round(float(q.late_price), 3), target_price=round(float(tgt), 3)))
    with open(V / "dride25_key.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        pd.DataFrame(rows).to_csv(fh, index=False)
    got = list(DOC.glob("W*.png"))
    print("re-entries", total, "pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
