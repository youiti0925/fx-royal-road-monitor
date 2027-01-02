"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
入ってから 2 時間たった時点の絵(その先は隠す)。r62_pics.py と同じ形 + 5 分足に「入ってからの一番先」の線。
dride37_path.csv の別々の入り(向き・入る時刻・損切りが同じ物は 1 回)のうち alive_120=1 かつ rr>=2 で
入る+120分の前 10 分に 1 分足がある物を、入る時刻順に 3 つに 1 つ(先頭から)。
T=120 分より後の列と、出た時刻・出た値段・理由の列は読み込まない。
  python -B research_pdca/v9_maride/code/dride37_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
ROOT = CODE.parents[2]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(ROOT / "research_pdca" / "bb_playbook" / "code"))
sys.path.insert(0, str(ROOT / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
from r30_pics import bars                                                    # noqa: E402
from dride33_horizon import load, END as CUT                                 # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

TAB = ROOT / "research_pdca" / "v9_maride" / "tables"
plt, Image = D.plt, D.Image
DOC = ROOT / "docs" / "research" / "v9_maride" / "dride37"
COLS = ["row", "N", "side", "attempt", "entry_utc", "entry_price", "stop_price", "stop_pips", "target",
        "alive_120", "pl_120", "mfe_120"]                                    # T=120 分までの列だけ
H = pd.Timedelta(minutes=120)
mi = pd.Timedelta(minutes=1)


def select(times):
    d = pd.read_csv(TAB / "dride37_path.csv", comment="#", usecols=COLS)
    r = pd.read_csv(TAB / "dride35_entries.csv", comment="#", usecols=["row", "N", "attempt", "rr", "target_pips"])
    d = d.merge(r[r.attempt >= 1], on=["row", "N", "attempt"], validate="one_to_one")
    d = d[(d.alive_120 == 1) & (d.rr >= 2)].copy()
    d["t"] = pd.to_datetime(d.entry_utc)
    d = d.sort_values(["t", "row"], kind="stable").drop_duplicates(["side", "entry_utc", "stop_price"])
    end = d.t + H
    assert (end <= CUT).all()
    is_open = times.searchsorted(end) - times.searchsorted(end - 10 * mi) > 0   # [T-10分, T) に始まる足
    closed = int((~is_open).sum())
    d = d[is_open]
    step = 3
    s = d.iloc[::step]
    print("distinct", len(d) + closed, "closed", closed, "step", step, "selected", len(s))
    return s


def panel(ax, f, minutes, q, sg, title, bb=False, best=False):
    """f の index は足の始まり。全部の足が 入る+120分 までに終わっていること。"""
    end = q.t + H
    ends = f.index + pd.Timedelta(minutes=minutes)
    assert len(f) and ends.max() <= end, ("future bar", q.row, q.N, minutes, ends.max(), end)
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    ys = [f.l.min(), f.h.max(), q.entry_price, q.stop_price]
    if bb:
        ax.plot(x, f["mid"].values, color="#e08000", lw=1, zorder=1.5)
        for col in ("up", "dn"):
            ax.plot(x, f[col].values, color="#3060c0", lw=1, zorder=1.5)
        ys += [f.dn.min(), f.up.max()]
    lo, hi = np.nanmin(ys), np.nanmax(ys)
    pad = (hi - lo) * .07
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-n * .02 - 1, n * 1.15)
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    for val, color, style, text in ((q.entry_price, "#0050d0", "-", f"{enter} {q.entry_price:.3f}"),
                                    (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}")):
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.005, val, text, color=color, fontsize=9, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    if best:                                            # 入ってからの 5 分足終値の一番先(入る+120分 まで)
        c = f.c[f.index >= q.t]
        assert len(c), ("no bar since entry", q.row, q.N)
        far = c.max() if sg > 0 else c.min()
        ax.axhline(far, color="#7030a0", lw=.7, zorder=2)
        ax.text(0, far, f"入ってからの一番先 {far:.3f}", color="#7030a0", fontsize=9, va="bottom", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1, alpha=.85))
    k = int((ends <= q.t).sum()) - .5                   # 入る時刻の縦線(足と足の間)
    ax.axvline(k, color="#0050d0", lw=1.2, ls=":", zorder=4)
    ax.plot(k, q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="#0050d0", mec="black", ls="", zorder=8)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(f"{title}   最後の足の終わり {ends.max():%m-%d %H:%M}", fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m = load()
    s = select(m.index)
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    px = {sg: m[[p + c for c in ("Open", "High", "Low", "Close")]].set_axis(list("ohlc"), axis=1)
          for sg, p in ((1, "Bid"), (-1, "Ask"))}
    ren = dict(o="bo", h="bh", l="bl", c="bc")

    def resample(f, minutes):
        return bars(f.rename(columns=ren), minutes).set_axis(list("ohlc"), axis=1)

    h1 = resample(px[1], 60)                       # 線は各足の終値まで(後ろを見ない)
    mid, sd = h1.c.rolling(20).mean(), h1.c.rolling(20).std(ddof=0)
    h1["mid"], h1["up"], h1["dn"] = mid, mid + 2 * sd, mid - 2 * sd
    m5 = {sg: resample(px[sg], 5) for sg in px}
    key = []
    for num, q in enumerate(s.itertuples(index=False), 1):
        name, sg = f"H{num:02d}", {"BUY": 1, "SELL": -1}[q.side]
        key.append(dict(name=name, row=q.row, N=q.N, attempt=int(q.attempt), side=q.side, entry_utc=q.entry_utc))
        if not a <= num <= b:
            continue
        end = q.t + H
        done = lambda f, mins: f.loc[:end - mins * mi]     # 入る+120分 までに終わった足
        f60 = done(h1, 60).iloc[-96:]
        f5 = done(m5[sg], 5)
        f5 = f5[f5.index >= q.t - 180 * mi]
        f1 = done(px[sg], 1)
        f1 = f1[f1.index >= q.t - 30 * mi]
        assert abs(sg * (f1.c.iat[-1] - q.entry_price) * 100 - q.pl_120) < .051, ("pl_120 mismatch", q.row, q.N)
        now = f1.c.iat[-1]
        word = "Bid" if sg > 0 else "Ask"
        fig = plt.figure(figsize=(16, 14), dpi=100)
        head = picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        fig.text(.05, .985, f"{name}  {q.side.upper()}({'買い' if sg > 0 else '売り'})  損切り {q.stop_pips:.1f} pips / "
                            f"倍率 {q.rr:.2f}    {head}", fontsize=14, va="center", color="black" if ok else "#d00000")
        fig.text(.05, .962, f"今 {q.pl_120:+.1f} pips(損切り幅の {q.pl_120 / q.stop_pips:+.2f} 倍)/ここまでの最大 "
                            f"+{q.mfe_120:.1f} pips", fontsize=16, va="center")
        fig.text(.05, .940, f"利確まで 今の値段から {sg * (q.target - now) * 100:.0f} pips(入りから {q.target_pips:.0f} pips、"
                            f"{q.target:.3f})", fontsize=12, va="center", color="#008a2e")
        fig.text(.05, .920, f"実験 / 売買未使用   入る {q.t:%Y-%m-%d %H:%M} UTC(縦の点線・青の三角)   "
                            f"絵は {end:%m-%d %H:%M} まで(入って 2 時間後。先は描いていない)", fontsize=10, va="center")
        boxes = ((.66, .235), (.355, .26), (.035, .275))
        axes = [fig.add_axes([.055, y, .93, ht]) for y, ht in boxes]
        for ax, f, mins, title, bb in ((axes[0], f60, 60, "60分足 Bid + ボリンジャー(20, 2σ)", True),
                                       (axes[1], f5, 5, f"5分足 {word}  入る 3 時間前から", False),
                                       (axes[2], f1, 1, f"1分足 {word}  入る 30 分前から", False)):
            panel(ax, f, mins, q, sg, title, bb, best=mins == 5)
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "dride37_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at entry+120m. Every 3rd (offset 0) distinct entry "
                 "(side+entry_utc+stop_price, entry_utc order) of dride37_path.csv with alive_120=1 and rr>=2.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("pics", len(s), "drawn", a, b, "pngs", len(list(DOC.glob("H*.png"))))


if __name__ == "__main__":
    main()
