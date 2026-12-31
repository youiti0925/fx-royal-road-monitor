"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 50 回:入り直す瞬間で止めた絵(もう一度入るかを先を見ずに決める用)。結果は描かない・書かない。
入り直しの 1 分足は、始値から入る値段に届いた所まで(その分の残りの高値・安値・終値は使わない)。
  python -B research_pdca/bb_playbook/code/r50_pics.py"""
import glob
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
from r30_pics import bars                                                    # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image = D.plt, D.Image
ROOT = CODE.parents[2]
TAB = CODE.parent / "tables"
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r50"
CUT = "2024-02-01"
RULE = ("# experiment only / not traded / AI-assumed. Scenes: r33_late+r35_late with alive=1, valid_A=1, rr_A>=2, "
        "first N per row, stop_pips_A>=40 (74 scenes). Replay of check_r49_by_designer sim(touch,3): attempt 1 at "
        "late_utc at late_price; near stop = half of stop_pips_A; after a stop-out re-enter at late_price on the first "
        "later 1m bar whose Bid high (BUY) / Ask low (SELL) trades back to it, until signal_utc+10 days. Rows = "
        "attempts 2 and 3 (max 48, RandomState(50)), shuffled with the same seed. Data before 2024-02-01. "
        "Times UTC (1m bar open).\n")


def load():
    fs = sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz")))
    m1 = []
    for f in fs:
        x = pd.read_csv(f)
        x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
        m1.append(x[x.t < CUT])
    return pd.concat(m1).sort_values("t").reset_index(drop=True)


def scenes():
    d = pd.concat([pd.read_csv(TAB / f, comment="#") for f in ("r33_late.csv", "r35_late.csv")])
    d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].copy()
    d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1)
    d["t"] = pd.to_datetime(d.late_utc)
    f1 = d.sort_values(["row", "N"]).groupby("row").head(1)
    return f1[f1.stop_pips_A >= 40]


def sim_attempts(T, A, q, K=3, k=.5):
    """check_r49_by_designer.sim(q, "touch", 3) と同じ流れで、入るたびに (回, 時刻の位置, 切られた位置) を残す。"""
    BH, BL, AH, AL = A
    sg, e, sp = q.sg, q.late_price, k * q.stop_pips_A / 100
    stop, tgt = e - sg * sp, e + sg * q.target_pips_A / 100
    i0 = np.searchsorted(T, np.datetime64(q.t))
    i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)))
    hi, lo = (BH, BL) if sg > 0 else (AH, AL)
    tries, inpos, n = [dict(attempt=1, i=i0, out=None)], True, 1
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]
        fav = hi[i] if sg > 0 else lo[i]
        if not inpos:
            if (fav - e) * sg >= 0:
                inpos, n = True, n + 1
                tries.append(dict(attempt=n, i=i, out=None))
            else:
                continue
        if (worst - stop) * sg <= 0:
            tries[-1]["out"], inpos = i, False
            if n >= K:
                break
            continue
        if (fav - tgt) * sg >= 0:
            break
    return stop, tgt, tries


def panel(ax, f, q, stop, tgt, earlier, now, step, title):
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    for col, style in (("mid", "-"), ("up", "-"), ("dn", "-")):
        ax.plot(x, f[col].values, color="#3060c0" if col != "mid" else "#e08000", ls=style, lw=1, zorder=1.5)
    half = q.stop_pips_A / 2
    levels = [(q.late_price, "black", "-", f"入る値段 {q.late_price:.3f}"),
              (stop, "#d00000", "--", f"近い損切り {half:.1f} p"),
              (tgt, "#008a2e", "--", f"利確 {q.target_pips_A:.1f} p")]
    lo = min([f.bl.min(), f.dn.min()] + [v[0] for v in levels])
    hi = max([f.bh.max(), f.up.max()] + [v[0] for v in levels])
    pad = (hi - lo) * .08
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n * 1.14)
    for val, color, style, text in levels:
        ax.axhline(val, color=color, ls=style, lw=1.3, zorder=2)
        ax.text(n * 1.015, val, text, color=color, fontsize=10, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    at = lambda ts: max(f.index.searchsorted(ts, side="right") - 1, 0)
    off = []
    for a in earlier:
        k = a["attempt"]
        if a["in_utc"] >= f.index[0]:
            i = at(a["in_utc"])
            ax.axvline(i, color="black", ls=":", lw=1.1, zorder=2)
            ax.plot(i, q.late_price, marker="^" if q.sg > 0 else "v", ms=9, color="#0050d0", mec="black", ls="", zorder=8)
            ax.text(i, .985 - .06 * (k - 1), str(k), fontsize=11, transform=ax.get_xaxis_transform(), va="top",
                    ha="center", zorder=9, bbox=dict(facecolor="white", edgecolor="black", pad=1.5))
        else:
            off.append(f"入り{k} {a['in_utc']:%m-%d %H:%M}")
        if a["out_utc"] >= f.index[0]:
            i = at(a["out_utc"])
            ax.plot(i, stop, marker="X", ms=11, color="#ff00ff", mec="black", ls="", zorder=8)
            ax.annotate(str(k), (i, stop), textcoords="offset points", xytext=(6, -12 if q.sg > 0 else 6),
                        color="#a000a0", fontsize=10, zorder=9)
        else:
            off.append(f"切られ{k} {a['out_utc']:%m-%d %H:%M}")
    if off:
        title += "  ※図の左の外: " + "、".join(off)
    ticks = list(range(n - 1, -1, -max(n // 10, 1)))[::-1]
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)
    assert f.index[-1] <= now < f.index[-1] + step


def banded(b):
    mid = b.bc.rolling(20).mean()
    sd = b.bc.rolling(20).std(ddof=0)
    return b.assign(mid=mid, up=mid + 2 * sd, dn=mid - 2 * sd)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = load()
    assert m1.t.max() < pd.Timestamp(CUT)
    T = m1.t.values
    A = tuple(m1[c].values for c in ("BidHigh", "BidLow", "AskHigh", "AskLow"))
    bid = m1.set_index("t").rename(columns=dict(BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc"))[
        ["bo", "bh", "bl", "bc"]]
    s = scenes()
    assert len(s) == 74, len(s)
    cand = []
    for q in s.itertuples():
        stop, tgt, tries = sim_attempts(T, A, q)
        for a in tries:
            a["in_utc"] = pd.Timestamp(T[a["i"]])
            a["out_utc"] = None if a["out"] is None else pd.Timestamp(T[a["out"]])
        cand += [(q, stop, tgt, tries[:j], tries[j]) for j in range(1, len(tries))]
    total = len(cand)
    rng = np.random.RandomState(50)
    if total > 48:
        cand = [cand[i] for i in sorted(rng.choice(total, 48, replace=False))]
    cand = [cand[i] for i in rng.permutation(len(cand))]
    rows = []
    for num, (q, stop, tgt, earlier, cur) in enumerate(cand, 1):
        name, now, e, k = f"Q{num:02d}", cur["in_utc"], q.late_price, cur["attempt"]
        # 入り直しの分は、始値 → 入る値段まで
        cut = bid[(bid.index >= now - pd.Timedelta(days=21)) & (bid.index <= now)].copy()
        o = cut.bo.iloc[-1]
        cut.iloc[-1] = [o, max(o, e), min(o, e), e]
        h = banded(bars(cut, 60)).iloc[-120:]
        five = banded(bars(cut, 5)).iloc[-144:]
        half = q.stop_pips_A / 2
        fig = plt.figure(figsize=(16, 12), dpi=100)
        fig.text(.05, .975, f"{name}  {q.side.upper()}  入り直し {k} 回目   近い損切り {half:.1f} pips / 利確 "
                            f"{q.target_pips_A:.1f} pips", fontsize=15, va="center")
        ok = picture_gate.check(q.sg, e, stop, tgt)[0]
        fig.text(.05, .948, f"{picture_gate.headline(q.sg, e, stop, tgt)}   実験 / 売買未使用  時刻は UTC  "
                            f"右端 = 入り直した分 {now:%Y-%m-%d %H:%M}(その先は描かない)",
                 fontsize=11, va="center", color="black" if ok else "#d00000")
        a1, a2 = (fig.add_axes([.055, b, .93, .39]) for b in (.515, .045))
        panel(a1, h, q, stop, tgt, earlier, now, pd.Timedelta(hours=1), "60分足 Bid + ボリンジャー(20, 2σ) 直近 5 日分")
        panel(a2, five, q, stop, tgt, earlier, now, pd.Timedelta(minutes=5),
              "5分足 Bid + ボリンジャー(20, 2σ) 直近 12 時間分")
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
        rows.append(dict(name=name, row=q.row, N=q.N, side=q.side, attempt=k, in_utc=now,
                         in_price=round(e, 3), stop_price=round(stop, 4), target_price=round(tgt, 4)))
    with open(TAB / "r50_key.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        pd.DataFrame(rows).to_csv(fh, index=False)
    print("re-entries", total, "pictures", len(rows), "max bytes", max(f.stat().st_size for f in DOC.glob("Q*.png")))


if __name__ == "__main__":
    main()
