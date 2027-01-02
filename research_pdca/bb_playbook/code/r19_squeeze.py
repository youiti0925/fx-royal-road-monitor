"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 19 回:60 分足のスクイーズ → 広がり始めに、抜けた向きへ入る形の表と絵。勝ち負け・pips の合計は計算しない。
資料にある所:スクイーズ=収縮、方向なし、「ブレイクを待つか厳格なレンジ内逆張り」(スライド 4)。エクスパンション=順張りのみ(4・6)。
              押し目買い・戻り売り(6)。触れた瞬間に入らない(11)。損切り=直近安値の少し下(13)。利確の 3σ(5)。2 倍に届く時だけ(13・14)。
AI の仮の所:スクイーズ=60 分足の幅が直近 120 本の下から 2 割以内 / 抜け=5 分足の終値が「今見える」60 分足の ±2σ の外に出た最初の足 /
              押し=終値が前の足の安値より下 → また前の足の高値を終値で越える(抜けから 2 時間以内)/ 0.5 pips / 利確 b=スクイーズ中の高安の幅。
表にはスクイーズでない時の抜けも同じ形で出す(列 in_squeeze。止めない)。絵は in_squeeze ○ だけ。
  python -B r19_squeeze.py table | draw 開始 終了 | after 開始 終了"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
from numpy.lib.stride_tricks import sliding_window_view                      # noqa: E402
import r17_follow as r17                                                     # noqa: E402
from r18_follow2y import read_long, LONG_START, LONG_END                     # noqa: E402
from signals import TABLES, JST, PIP, bars, indicators, write, np, pd        # noqa: E402

M5, H, BUF, yn, picture_gate, r14 = r17.M5, r17.H, r17.BUF, r17.yn, r17.picture_gate, r17.r14
DOCS = r17.DOCS
WAIT = pd.Timedelta(hours=2)
PICS_FROM, PICS_TO = pd.Timestamp("2022-09-01"), pd.Timestamp("2023-03-01")


def prepare():
    """b=5 分足(ビッド), h=60 分足。j=その 5 分足がある時間より前の最後の 60 分足, jc=5 分足が閉じた時に閉じている最後の 60 分足。
    v=5 分足ごとの「今見える」60 分足の線(閉じた 20 本の終値 + 今の 5 分足の終値。r11 と同じ)。"""
    d = read_long()
    m1 = d.rename(columns=dict(bo="o", bh="h", bl="l", bc="c"))[["t", "o", "h", "l", "c", "ao"]]
    b, h = bars(m1, M5), bars(m1, H)
    x, y = indicators(b), indicators(h)
    j = np.searchsorted(h.t.values, b.t.dt.floor("60min").values) - 1
    jc = np.searchsorted((h.t + H).values, (b.t + M5).values, side="right") - 1
    v = {n: np.full(len(b), np.nan) for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
    ok = j >= 19
    w = np.c_[sliding_window_view(h.c.values, 20)[j[ok] - 19], b.c.values[ok]]
    v["sma"][ok], v["sd"][ok] = w.mean(axis=1), w.std(axis=1)
    for n, m in (("u2", 2), ("l2", -2), ("u3", 3), ("l3", -3)):
        v[n] = v["sma"] + m * v["sd"]
    g = d.groupby(d.t.dt.floor(M5), sort=True)
    ask = pd.DataFrame(dict(ah=g.ah.max(), al=g.al.min(), ac=g.ac.last()))
    assert (ask.index.values == b.t.values).all()
    # スクイーズ:閉じた 60 分足の幅(4σ)が、その足を含む直近 120 本の下から 2 割以内
    pct = np.full(len(h), np.nan)
    ww = sliding_window_view(y["sd"], 120)
    pct[119:] = (ww <= ww[:, -1:]).mean(axis=1) * 100
    pct[:139] = np.nan
    sq = pct <= 20
    return SimpleRun(d=d, b=b, h=h, x=x, y=y, j=j, jc=jc, v=v, ask=ask, pct=pct, sq=sq)


class SimpleRun:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def setups(p, sg, allow, gap):
    """抜け → 押し → また抜けた向き。返り値 (抜けの足, 押しの確かめの足, 入る足)。足 i は i までの値だけ。
    allow=その足で抜けを数えてよいか。1 つの抜けを待っている間は次の抜けを数えない。"""
    c = p.b.c.values
    lo = p.b.l.values if sg > 0 else -p.b.h.values
    hi = p.b.h.values if sg > 0 else -p.b.l.values
    outside = sg * (c - p.v["u2" if sg > 0 else "l2"]) > 0
    t = p.b.t.values
    out, wait = [], None
    for i in range(1, len(c)):
        if gap[i]:
            wait = None
        if wait and t[i] - t[wait[0]] > WAIT.to_timedelta64():
            wait = None
        if wait:
            bo, pull = wait
            if pull is None:
                if sg * c[i] < lo[i - 1]:
                    wait = (bo, i)
            elif sg * c[i] > hi[i - 1]:
                out.append((bo, pull, i))
                wait = None
            continue
        if outside[i] and not outside[i - 1] and not gap[i] and allow[i]:
            wait = (i, None)
    return out


def direction(bars_, when):
    """閉じた足の 20 本平均線の傾き(最後の 2 本の差の向き)。when=入る時刻。"""
    end = bars_.end.values
    s = bars_.c.rolling(20).mean().values
    q = np.searchsorted(end, when, side="right") - 1
    return int(np.sign(s[q] - s[q - 1])) if q >= 20 else 0


def higher(d, rule, shift):
    g = d.groupby((d.t + shift).dt.floor(rule), sort=True)
    out = pd.DataFrame(dict(c=g.bc.last()))
    out["end"] = out.index + pd.Timedelta(rule) - shift
    return out.reset_index(drop=True)


def table():
    p = prepare()
    b, h, v, j, jc, ask = p.b, p.h, p.v, p.j, p.jc, p.ask
    a_, c_, n_ = r14.params()
    env = r14.classify(r14.measures(h, p.y), a_, c_, n_)
    day = higher(p.d, "1D", pd.Timedelta(hours=2))                             # 日の区切り=22:00 UTC
    h4 = higher(p.d, "4h", pd.Timedelta(0))
    gap = np.r_[False, np.diff(b.t.values) >= np.timedelta64(60, "m")]
    size = (b.h - b.l).values
    avg = pd.Series(size).rolling(20).mean().shift(1).values                    # 抜けた足より前の 20 本
    in_sq = (j >= 0) & p.sq[np.clip(j, 0, None)]
    ready = (j >= 0) & np.isfinite(p.pct[np.clip(j, 0, None)]) & np.isfinite(v["u2"])
    rows = []
    for sg, side in ((1, "buy"), (-1, "sell")):
        for flag, allow in (("○", ready & in_sq), ("×", ready & ~in_sq)):
            for bo, pull, k in setups(p, sg, allow, gap):
                done = b.t.iat[k] + M5
                if done < LONG_START or done >= LONG_END:
                    continue
                jb = int(j[bo])
                run = r17.run_length(p.sq, jb)
                line = v["u2" if sg > 0 else "l2"][bo]
                entry = ask.ac.iat[k] if sg > 0 else b.c.iat[k]
                seg = slice(bo + 1, k + 1)
                if sg > 0:
                    low_i = bo + 1 + int(np.argmin(b.l.values[seg]))
                    edge = b.l.values[low_i]
                else:                                                          # 売りの損切りはアスクで当たる
                    low_i = bo + 1 + int(np.argmax(ask.ah.values[seg]))
                    edge = ask.ah.values[low_i]
                stop = edge - sg * BUF
                risk = round(sg * (entry - stop) / PIP, 1)
                if risk <= 0:
                    continue
                t_a = v["u3" if sg > 0 else "l3"][k]
                width = (h.h.values[jb - run + 1:jb + 1].max() - h.l.values[jb - run + 1:jb + 1].min()) if run else np.nan
                t_b = line + sg * width
                rec = {}
                for name, target in (("a", t_a), ("b", t_b)):
                    if np.isfinite(target):
                        ok, _, gain, rr = picture_gate.check(sg, entry, stop, target)
                    else:
                        ok, gain, rr = False, np.nan, np.nan
                    rec.update({f"target_{name}": target, f"pips_{name}": gain, f"rr_{name}": rr, f"ok2x_{name}": yn(ok)})
                q = int(jc[k])
                dd, d4 = direction(day, np.datetime64(done)), direction(h4, np.datetime64(done))
                rows.append(dict(
                    side=side, in_squeeze=flag, breakout_utc=b.t.iat[bo], pull_utc=b.t.iat[pull], signal_utc=b.t.iat[k],
                    entry_utc=done, entry_jst=done + JST, entry=entry, stop=stop, stop_pips=risk, **rec,
                    break_line=line, width_pct=p.pct[jb], squeeze_bars=run, squeeze_range_pips=round(width / PIP, 1),
                    band_width_pips=round(4 * p.y["sd"][jb] / PIP, 1), breakout_bar_x=round(size[bo] / avg[bo], 2),
                    env_r14=env[q], with_r14=yn(env[q] == ("up" if sg > 0 else "down")),
                    wait_min=int((k - bo) * 5) if (b.t.iat[k] - b.t.iat[bo]) == (k - bo) * M5 else int((b.t.iat[k] - b.t.iat[bo]).total_seconds() // 60),
                    with_daily=yn(dd == sg), with_h4=yn(d4 == sg),
                    entry_from_line_pips=round(sg * (entry - line) / PIP, 1),
                    k=k, bo_i=bo, pull_i=pull, low_i=low_i))
    out = pd.DataFrame(rows).sort_values(["signal_utc", "side", "in_squeeze"]).reset_index(drop=True)
    out.insert(0, "row", np.arange(1, len(out) + 1))
    write(out, "r19_entries.csv")

    s = out[out.in_squeeze == "○"]
    half = s[(s.entry_utc >= PICS_FROM) & (s.entry_utc < PICS_TO)]
    print("閉じた 60 分足のうちスクイーズの割合", round(float(np.nanmean(np.where(np.isfinite(p.pct), p.sq, np.nan))), 3))
    for name, z in (("スクイーズ○ 2年", s), ("スクイーズ○ 半年", half), ("スクイーズ× 2年(参考)", out[out.in_squeeze == "×"])):
        print(name, len(z), z.side.value_counts().to_dict(), "年", z.entry_utc.dt.year.value_counts().sort_index().to_dict())
        print("  中央値 stop", round(float(z.stop_pips.median()), 1), "a", round(float(z.pips_a.median()), 1),
              "b", round(float(z.pips_b.median()), 1), "rr_a", round(float(z.rr_a.median()), 2), "rr_b", round(float(z.rr_b.median()), 2),
              "2倍未満 a b", int((z.ok2x_a == "×").sum()), int((z.ok2x_b == "×").sum()), "両方未満",
              int(((z.ok2x_a == "×") & (z.ok2x_b == "×")).sum()), "後ろ a b", int((z.pips_a <= 0).sum()), int((z.pips_b <= 0).sum()))
        print("  本数", round(float(z.squeeze_bars.median()), 1), "幅", round(float(z.squeeze_range_pips.median()), 1),
              "抜け足倍", round(float(z.breakout_bar_x.median()), 2), "待ち分", round(float(z.wait_min.median()), 1),
              "線からの入り", round(float(z.entry_from_line_pips.median()), 1), "線の内側で入る", int((z.entry_from_line_pips <= 0).sum()),
              "r14○", int((z.with_r14 == "○").sum()), "日足○", int((z.with_daily == "○").sum()), "4h○", int((z.with_h4 == "○").sum()))

    pool, used = half[half.ok2x_b == "○"], "b"
    if len(pool) < 24:
        pool, used = half[half.ok2x_a == "○"], "a"
    if len(pool) < 24:
        pool, used = half, "all"
    got = pool.iloc[[int(len(pool) / 48 + i * len(pool) / 24) for i in range(24)]] if len(pool) > 24 else pool
    write(pd.DataFrame(dict(picture=[f"Q{i + 1:02d}" for i in range(len(got))], row=got.row.values)), "r19_pics.csv")
    print("絵の母数", used, len(pool), "絵", len(got), got.side.value_counts().to_dict())


# ---------------------------------------------------------------- 絵

def read():
    t = pd.read_csv(TABLES / "r19_entries.csv", comment="#", parse_dates=["breakout_utc", "signal_utc", "entry_utc"])
    return pd.read_csv(TABLES / "r19_pics.csv", comment="#").merge(t, on="row")


def levels(ax, items, lo_data, hi_data, total):
    """横線と右側の札。札は重ならないように上下へずらす。"""
    values = [val for val, *_ in items]
    lo, hi = min(lo_data, *values), max(hi_data, *values)
    pad = (hi - lo) * .07
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, total + max(12, total * .22))
    step = (hi - lo + 2 * pad) * .068
    labels = sorted(items)
    ys = []
    for val, *_ in labels:
        ys.append(val if not ys else max(val, ys[-1] + step))
    over = max(0, ys[-1] - (hi + pad * .5))
    ys = [v - over for v in ys]
    for i in range(len(ys) - 2, -1, -1):
        ys[i] = min(ys[i], ys[i + 1] - step)
    for (val, text, color, lw), at_y in zip(labels, ys):
        ax.annotate(text, xy=(total + .5, val), xytext=(total + 1.8, at_y), fontsize=9.5, color=color, va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=.6), zorder=7)


def draw(lo, hi, after=False):
    import draw as D
    plt, Image = D.plt, D.Image
    out = DOCS / ("r19_after" if after else "r19")
    out.mkdir(parents=True, exist_ok=True)
    p = prepare()
    b, h, x, y, v = p.b, p.h, p.x, p.y, p.v
    full = {n: p.d[n].values for n in p.d.columns}
    for it in read().iloc[lo:hi].itertuples():
        sg, k, bo = 1 if it.side == "buy" else -1, int(it.k), int(it.bo_i)
        jj, jb = int(p.j[k]), int(p.j[bo])
        head = (f"{it.picture}  {it.side.upper()} (squeeze breakout)  stop {it.stop_pips:.1f}p   "
                f"a(H1 3s) {it.pips_a:.1f}p x{it.rr_a:.1f}   b(squeeze range) {it.pips_b:.1f}p x{it.rr_b:.1f}")
        if not picture_gate.check(sg, it.entry, it.stop, it.target_b)[0]:
            head = "SKIP(<2x)  " + head
        note = "experiment only / no trading.  " + ("AFTER: up to 6h, exit at target b / stop, x = exit" if after
                                                    else "drawn only up to the entry bar")
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .975, head, fontsize=14, va="center")
        fig.text(.05, .952, note + f"   H1 width rank={it.width_pct:.0f}% of 120  squeeze bars={it.squeeze_bars}  "
                 f"H1 env={it.env_r14}", fontsize=10, color="#8b0000", va="center")
        top = fig.add_axes([.05, .53, .93, .38])
        low = fig.add_axes([.05, .06, .93, .40])
        mark = r17.leave(full, it, sg) if after else None
        end = it.entry_utc + 6 * H
        stop = (it.stop, f"stop {it.stop:.3f}", "#d00000", 2.2)
        ta = (it.target_a, f"target a (H1 3s) {it.target_a:.3f}", "#7b1fa2", 1.6)
        tb = (it.target_b, f"target b (range) {it.target_b:.3f}", "#008000", 2.2)
        ent = (it.entry, f"entry {it.entry:.3f}", "black", .8)
        marker = "^" if sg > 0 else "v"

        # 上:60 分足
        h0 = jj - 58
        if not after:
            part = np.flatnonzero(p.j[:k + 1] == jj)
            forming = (b.o.values[part[0]], b.h.values[part].max(), b.l.values[part].min(), b.c.values[k])
            ohlc = [np.r_[h[n].values[h0:jj + 1], f] for n, f in zip("ohlc", forming)]
            lines = {n: np.r_[y[n][h0:jj + 1], v[n][k]] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        else:
            last = int(np.searchsorted(h.t.values, np.datetime64(end))) - 1
            ohlc = [h[n].values[h0:last + 1] for n in "ohlc"]
            lines = {n: y[n][h0:last + 1] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        xs = np.arange(len(lines["sma"]))
        for name, style in (("u3", ":"), ("l3", ":"), ("u2", "-"), ("l2", "-")):
            top.plot(xs, lines[name], color=D.NAVY, lw=1.3, ls=style, zorder=2)
        top.plot(xs, lines["sma"], color=D.PINK, lw=1.5, zorder=2)
        D.candles(top, np.arange(len(ohlc[0])), *ohlc, "#1a9850", "#d73027")
        first_sq = jb - int(it.squeeze_bars) + 1 - h0
        top.axvspan(first_sq - .5, jb - h0 + .5, color="#ffe08a", alpha=.45, zorder=0)
        top.plot(59, it.entry, marker, ms=13, color="gold", mec="black", zorder=8)
        total = max(60, len(ohlc[0]))
        for val, _, color, lw in (stop, ta, tb):
            top.hlines(val, 48, total + .5, colors=color, lw=lw, ls=":", zorder=6)
        levels(top, [stop, ta, tb, ent], min(ohlc[2].min(), np.nanmin(lines["l2"])),
               max(ohlc[1].max(), np.nanmax(lines["u2"])), total)
        top.set_title("H1 (60 bars, last = forming)  solid=+-2 sigma  dotted=+-3  pink=mid  yellow = squeeze bars", fontsize=11)
        ticks = [0, 12, 24, 36, 48, 59]
        top.set_xticks(ticks, [f"{h.t.iat[h0 + q] + JST:%m/%d %H:%M}" if h0 + q <= jj
                               else f"{b.t.iat[k].floor('60min') + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)

        # 下:5 分足
        s = k - 35
        z = k + 1 if not after else int(np.searchsorted(b.t.values, np.datetime64(end)))
        ohlc = [b[n].values[s:z] for n in "ohlc"]
        xs = np.arange(z - s)
        for name in ("u2", "l2"):
            low.plot(xs, v[name][s:z], color="#e07b00", lw=1.6, zorder=2)
        low.plot(xs, x["sma"][s:z], color=D.PINK, lw=1.2, zorder=2)
        D.candles(low, xs, *ohlc, "#1a9850", "#d73027")
        bi = bo - s
        low.plot(bi, b.c.iat[bo], "x", ms=14, mew=3, color="#777777", zorder=9)
        li = int(it.low_i) - s                                                 # 押しの端
        low.plot(li, b.l.values[int(it.low_i)] if sg > 0 else b.h.values[int(it.low_i)], "o", ms=13, mfc="none",
                 mec="black", mew=1.6, zorder=9)
        low.plot(35, it.entry, marker, ms=13, color="gold", mec="black", zorder=8)
        total = max(37, z - s)
        for val, _, color, lw in (stop, ta, tb):
            low.hlines(val, 24, total + .5, colors=color, lw=lw, ls=":", zorder=6)
        levels(low, [stop, ta, tb, ent], min(ohlc[2].min(), np.nanmin(v["l2"][s:z])),
               max(ohlc[1].max(), np.nanmax(v["u2"][s:z])), total)
        low.set_title("M5  orange = H1 +-2 sigma (as seen then)  pink = M5 mid  gray x = breakout bar  circle = end of pullback",
                      fontsize=11)
        ticks = list(range(0, z - s, max(6, (z - s) // 8)))
        low.set_xticks(ticks, [f"{b.t.iat[s + q] + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        if not after:
            top.axvline(60, color="gray", lw=.8, ls="-.")
            low.axvline(36, color="gray", lw=.8, ls="-.")
        else:
            low.axvline(35.5, color="gray", lw=.8, ls="-.")
            if mark is not None:
                when, price = pd.Timestamp(mark[0]), mark[1]
                qh = int(np.searchsorted(h.t.values, np.datetime64(when), side="right")) - 1 - h0
                qm = int(np.searchsorted(b.t.values, np.datetime64(when), side="right")) - 1 - s
                for ax, q in ((top, qh), (low, qm)):
                    ax.plot(q, price, "x", ms=15, mew=3.5, color="black", zorder=10)
        path = out / f"{it.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (128, 64, 32):
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
            if path.stat().st_size <= 300_000:
                break
        assert path.stat().st_size <= 300_000, (it.picture, path.stat().st_size)
    print("描いた", lo, "〜", min(hi, len(read())), "最大バイト", max(q.stat().st_size for q in out.glob("Q*.png")))


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "table":
        table()
    else:
        draw(*map(int, args), after=mode == "after")
