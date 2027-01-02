"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 20 回:入り方は r18(流れに付いて行く入り、2 年)のまま。入った後の 20 分の値動きの表と絵。勝ち負け・pips の合計は計算しない。
対象=r18_entries_2y の with_trend ○ かつ ok2x_b ○。
表の決め(AI の仮):
  値は 1 分足の決済側(買いは Bid、売りは Ask)。窓は入った時刻から 20 分(その中に始まる 1 分足)。
  stopped20 / target20 は r17_follow.leave と同じ見方で先に掛かった方だけ ○(同じ足なら損切り)。
  含みの列は、途中で損切り・利確に掛かった回も 20 分全部の値動きで出す。
  5 分足の 21 本平均と足の向きは、チャートと同じ Bid の 5 分足(向き=始値と終値の比べ)。
  python -B r20_after20.py table | draw 開始 終了 | after 開始 終了"""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r17_follow as r17                                                     # noqa: E402
import r18_follow2y as r18                                                   # noqa: E402
import signals                                                               # noqa: E402
from signals import TABLES, JST, PIP, write, np, pd                          # noqa: E402

picture_gate, yn = r17.picture_gate, r17.yn
MIN = pd.Timedelta(minutes=1)
W = 20 * MIN
H = pd.Timedelta(hours=1)


def prepare():
    d = r18.read_long()
    full = {n: d[n].values for n in ["t", *r18.COLS.values()]}
    m1 = d.rename(columns=dict(bo="o", bh="h", bl="l", bc="c"))[["t", "o", "h", "l", "c", "ao"]]
    b = signals.bars(m1, "5min")
    return full, b, signals.indicators(b)


def entries():
    t = pd.read_csv(TABLES / "r18_entries_2y.csv", comment="#", parse_dates=["signal_utc", "entry_utc"])
    return t[(t.with_trend == "○") & (t.ok2x_b == "○")].sort_values(["entry_utc", "side"])


def idx(t, when):
    return int(np.searchsorted(t, np.datetime64(when)))


def table():
    full, b, x = prepare()
    t, bt = full["t"], b.t.values
    rows = []
    for it in entries().itertuples():
        sg, k = 1 if it.side == "buy" else -1, int(it.k)
        assert b.t.iat[k] == it.signal_utc
        p = "b" if sg > 0 else "a"
        o, hi, lo, c = (full[p + n] for n in "ohlc")
        best_px, worst_px = (hi, lo) if sg > 0 else (lo, hi)
        i0, i1, before = idx(t, it.entry_utc), idx(t, it.entry_utc + W), idx(t, it.entry_utc - 60 * MIN)
        assert i1 > i0 and before < i0
        stopped = target = False
        for i in range(i0, i1):                                                # r17_follow.leave と同じ順
            if sg * (o[i] - it.stop) <= 0:
                stopped = True
            elif sg * (o[i] - it.target_b) >= 0:
                target = True
            elif sg * (worst_px[i] - it.stop) <= 0:
                stopped = True
            elif sg * (best_px[i] - it.target_b) >= 0:
                target = True
            if stopped or target:
                break
        fav = sg * (best_px[i0:i1] - it.entry) / PIP
        adv = sg * (worst_px[i0:i1] - it.entry) / PIP
        level = best_px[before:i0].max() if sg > 0 else best_px[before:i0].min()
        k20 = int(np.searchsorted(bt, np.datetime64(it.entry_utc + W))) - 1     # 20 分の所で閉じた 5 分足
        after = slice(k + 1, k20 + 1)
        body = sg * (b.c.values[after] - b.o.values[after])
        rows.append(dict(
            row=it.row, side=it.side, entry_utc=it.entry_utc, entry_jst=it.entry_utc + JST, entry=it.entry, stop=it.stop,
            stop_pips=it.stop_pips, target_b=it.target_b, pips_b=it.pips_b,
            stopped20=yn(stopped), target20=yn(target), m1_bars20=i1 - i0,
            float20_pips=round(sg * (c[i1 - 1] - it.entry) / PIP, 1),
            best20_pips=round(float(fav.max()), 1), worst20_pips=round(float(adv.min()), 1),
            best20_minute=int((pd.Timestamp(t[i0 + int(fav.argmax())]) - it.entry_utc) / MIN) + 1,
            m5mid_side20="above" if b.c.iat[k20] > x["sma"][k20] else "below" if b.c.iat[k20] < x["sma"][k20] else "on",
            m5mid_with_trend20=yn(sg * (b.c.iat[k20] - x["sma"][k20]) > 0),
            broke_prior60_m1close20=yn(np.any(sg * (c[i0:i1] - level) > 1e-9)), prior60_level=level,
            m5_with20=int((body > 1e-9).sum()), m5_against20=int((body < -1e-9).sum()), m5_bars20=k20 - k))
    out = pd.DataFrame(rows)
    write(out, "r20_after20.csv")

    half = out[(out.entry_utc >= "2022-09-01") & (out.entry_utc < "2023-03-01")]
    for name, z in (("2年", out), ("半年", half)):
        u = z[(z.stopped20 == "×") & (z.target20 == "×")]
        print(name, len(z), "20分内 損切り", int((z.stopped20 == "○").sum()), "利確", int((z.target20 == "○").sum()),
              "どちらも無し", len(u), "20分の含みの真ん中 全部", z.float20_pips.median(), "どちらも無し", u.float20_pips.median(),
              "1分足20本未満", int((z.m1_bars20 < 20).sum()))
    pool = half[(half.stopped20 == "×") & (half.target20 == "×")].sort_values(["entry_utc", "side"])
    got = pool.iloc[[int(len(pool) / 48 + i * len(pool) / 24) for i in range(24)]] if len(pool) > 24 else pool
    write(pd.DataFrame(dict(picture=[f"H{i + 1:02d}" for i in range(len(got))], row=got.row.values)), "r20_pics.csv")
    print("絵の母数", len(pool), "絵", len(got), got.side.value_counts().to_dict())


# ---------------------------------------------------------------- 絵

def labels(ax, items, right, xtext):
    """右の札。重ならないように縦にずらす。"""
    lo, hi = ax.get_ylim()
    items = sorted(items)
    step = (hi - lo) * .07
    ys = []
    for val, _, _ in items:
        ys.append(val if not ys else max(val, ys[-1] + step))
    over = max(0, ys[-1] - (hi - step / 2))
    ys = [v - over for v in ys]
    for i in range(len(ys) - 2, -1, -1):
        ys[i] = min(ys[i], ys[i + 1] - step)
    for (val, text, color), y in zip(items, ys):
        ax.annotate(text, xy=(right, val), xytext=(xtext, y), fontsize=10, color=color, va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=.6), zorder=7)


def panel(D, ax, ohlc, at, at20, it, sg, extra, lines=None):
    n = len(ohlc[0])
    if lines:
        xs = np.arange(n)
        ax.plot(xs, lines["u2"], color=D.NAVY, lw=1.3, zorder=2)
        ax.plot(xs, lines["l2"], color=D.NAVY, lw=1.3, zorder=2)
        ax.plot(xs, lines["sma"], color=D.PINK, lw=1.5, zorder=2)
    D.candles(ax, np.arange(n), *ohlc, "#1a9850", "#d73027")
    values = [it.entry, it.stop, it.target_b]
    lo = min(ohlc[2].min(), *values, *([np.nanmin(lines["l2"])] if lines else []))
    hi = max(ohlc[1].max(), *values, *([np.nanmax(lines["u2"])] if lines else []))
    pad = (hi - lo) * .07
    ax.set_ylim(lo - pad, hi + pad)
    end = max(n - .5, at20)
    ax.set_xlim(-1, end + max(4, end * .2))
    ax.hlines(it.stop, 0, end, colors="#d00000", lw=2, ls=":", zorder=6)
    ax.hlines(it.target_b, 0, end, colors="#008000", lw=2, ls=":", zorder=6)
    ax.hlines(it.entry, at, end, colors="black", lw=.8, ls="--", zorder=5)
    ax.axvline(at, color="gray", lw=1, zorder=1)
    ax.axvline(at20, color="black", lw=1, ls=":", zorder=4)
    ax.plot(at, it.entry, "^" if sg > 0 else "v", ms=12, color="gold", mec="black", zorder=8)
    labels(ax, [(it.stop, f"stop {it.stop:.3f}", "#d00000"), (it.target_b, f"target b {it.target_b:.3f}", "#008000"),
                (it.entry, f"entry {it.entry:.3f}", "black"), *extra], end, end + max(1, end * .025))


def draw(lo, hi, after=False):
    import draw as D
    plt, Image = D.plt, D.Image
    out = r17.DOCS / ("r20_after" if after else "r20")
    out.mkdir(parents=True, exist_ok=True)
    full, b, x = prepare()
    t, bt = full["t"], b.t.values
    a = pd.read_csv(TABLES / "r20_after20.csv", comment="#", parse_dates=["entry_utc"])
    a = pd.read_csv(TABLES / "r20_pics.csv", comment="#").merge(a, on="row")
    ks = entries().set_index("row").k
    for it in a.iloc[lo:hi].itertuples():
        sg, k = 1 if it.side == "buy" else -1, int(ks[it.row])
        p = "b" if sg > 0 else "a"
        end = it.entry_utc + (6 * H if after else W)                           # ここから先は読み出さない
        head = (f"{it.picture}  {it.side.upper()} (follow)   stop {it.stop_pips:.1f}p   target b {it.pips_b:.1f}p   "
                f"at 20 min: {it.float20_pips:+.1f}p")
        if not picture_gate.check(sg, it.entry, it.stop, it.target_b)[0]:
            head = "SKIP(<2x)  " + head
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .975, head, fontsize=14, va="center")
        note = ("AFTER: up to 6h, black x = exit (stop / target b / 6h)" if after else "drawn only up to 20 min after entry")
        fig.text(.05, .95, f"experiment only / no trading.  {note}.  gray line = entry time, black dotted line = +20 min", fontsize=10,
                 color="#8b0000", va="center")
        top = fig.add_axes([.06, .535, .92, .37])
        low = fig.add_axes([.06, .055, .92, .41])
        s, z = k - 35, idx(bt, end)
        ohlc = [b[n].values[s:z] for n in "ohlc"]
        lines = {n: x[n][s:z] for n in ("sma", "u2", "l2")}
        at, at20 = 35.5, idx(bt, it.entry_utc + W) - s - .5
        panel(D, top, ohlc, at, at20, it, sg, [], lines)
        i_entry = idx(t, it.entry_utc)
        i0, i1 = idx(t, it.entry_utc - 40 * MIN), idx(t, end)
        ohlc1 = [full[p + n][i0:i1] for n in "ohlc"]
        at1, at1_20 = i_entry - i0 - .5, idx(t, it.entry_utc + W) - i0 - .5
        px20 = full[p + "c"][idx(t, it.entry_utc + W) - 1]
        panel(D, low, ohlc1, at1, at1_20, it, sg, [(px20, f"20 min {px20:.3f}", "#1f4e9c")])
        low.plot(at1_20 - .5, px20, "o", ms=7, color="#1f4e9c", zorder=9)
        if after:
            z2 = SimpleNamespace(entry_utc=it.entry_utc, stop=it.stop, target_b=it.target_b)
            when, price = r17.leave(full, z2, sg)
            when = pd.Timestamp(when)
            qm = int(np.searchsorted(bt, np.datetime64(when), side="right")) - 1 - s
            q1 = int(np.searchsorted(t, np.datetime64(when), side="right")) - 1 - i0
            for ax, q in ((top, qm), (low, q1)):
                ax.plot(q, price, "x", ms=15, mew=3.5, color="black", zorder=10)
        top.set_title("M5 Bid (from 3h before entry)   blue = +-2 sigma   pink = mid (21)", fontsize=11)
        step = max(6, (z - s) // 8)
        ticks = list(range(0, z - s, step))
        top.set_xticks(ticks, [f"{b.t.iat[s + q] + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        low.set_title(f"M1 {'Bid' if sg > 0 else 'Ask'} (exit side, from 40 min before entry)   blue dot = close at +20 min", fontsize=11)
        ticks = list(range(0, i1 - i0, 10 if not after else max(30, (i1 - i0) // 8)))
        low.set_xticks(ticks, [f"{pd.Timestamp(t[i0 + q]) + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        path = out / f"{it.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (it.picture, path.stat().st_size)
    print("描いた", lo, "〜", min(hi, len(a)), "最大バイト", max(q.stat().st_size for q in out.glob("H*.png")))


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "table":
        table()
    else:
        draw(*map(int, args), after=mode == "after")
