"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 15 回:戦術①②の「入る回」の表と絵。場所・合図・損切り・利確は PLAN_R11・PLAN_R12 のまま(r11.places / r12.places を使う)。
環境(第 14 回の物差し r14)は止める条件ではなく列。勝ち負け・pips・後の値動きは表に書かず、画面にも出さない。
  python -B r15_entries.py table | draw 開始 終了 | after 開始 終了"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r11                                                                   # noqa: E402
import r12                                                                   # noqa: E402
import r14                                                                   # noqa: E402
import exits                                                                 # noqa: E402
from signals import TABLES, HERE, JST, PIP, START, END, load, gap_starts, write, np, pd   # noqa: E402

DOCS = HERE.parent.parent / "docs" / "research" / "bb_playbook"
M5 = pd.Timedelta(minutes=5)
H = pd.Timedelta(hours=1)
yn = r11.yn


def environment(h, y):
    a, c, n = r14.params()
    return r14.classify(r14.measures(h, y), a, c, n)


def table():
    m1 = load()
    prep = r11.prepare(m1)
    b, h, x, y, j, jc, v, sq = prep
    env = environment(h, y)
    nothing = np.zeros(len(h), bool)
    every = np.ones(len(h), bool)
    # 戦術①:環境で止めない(場所は「5 分足が 60 分足の -2σ に届く」だけ)。戦術②の場所はここでは作らせない。
    y1 = dict(y, exp_up=nothing, exp_down=nothing)
    t1 = r11.places((b, h, x, y1, j, jc, v, np.ones(len(h), bool)))
    t1 = t1[(t1.tactic == "T1") & (t1.c4 == "○")].assign(dip_h=-1, place_q=lambda z: jc[z.start_i.astype(int)])
    # 戦術②:①の前の拡散(B15)を止める条件にしない
    t2 = r12.places(prep, trends={1: every, -1: every})
    t2 = t2[t2.c4 == "○"].assign(tactic="T2", place_q=lambda z: z.dip_h.astype(int) - 1)
    t = pd.concat([t1, t2], ignore_index=True, sort=False)
    t = t[(t.entry_utc >= START) & (t.entry_utc < END)].sort_values(["signal_utc", "tactic", "side"]).reset_index(drop=True)

    gaps = gap_starts(m1)
    rows = []
    for r in t.itertuples():
        k, low_i, sg, one = int(r.k), int(r.low_i), 1 if r.side == "buy" else -1, r.tactic == "T1"
        q = int(jc[k])
        now, before = env[q], env[int(r.place_q)]
        want = "up" if sg > 0 else "down"
        # 1 列目=r14 で見た「環境が戦術に合う」。①は届いた時と合図の時の両方が平行(B55)、②は急落の前の足が順向き(B15)
        c2 = yn(now == "parallel" and before == "parallel") if one else yn(before == want)
        c1 = yn(r9_dir(y, q) != ("down" if sg > 0 else "up"))
        risk = round(sg * (r.entry - r.stop) / PIP, 1)
        ok2x, rr = False, np.nan
        if risk > 0:
            ok2x, risk, gain, rr = picture_gate.check(sg, r.entry, r.stop, r.target_far)
        c3 = yn(ok2x)                                                          # 遠い方(2σ)が 2 倍なら「どちらか」も同じ
        four = yn(c1 == c2 == c3 == "○")
        blue = sg * x["ha_c"][low_i:k + 1] > sg * x["ha_o"][low_i:k + 1]
        turned = bool(np.any(blue[1:] & ~blue[:-1]) and blue[-1])
        ahead_c, ahead_f = sg * (r.target_centre - r.entry) > 0, sg * (r.target_far - r.entry) > 0
        known = "分からない"
        p = dict.fromkeys([f"P{i:02d}" for i in range(1, 20)], "対象外")
        p["P01"] = "○"
        p["P02"] = yn(r9_dir(y, q) == ("flat" if one else want))
        p["P03"] = "○" if now != "neither" else known
        if one:
            p["P04"] = "○" if now == "parallel" else "×" if now in ("up", "down") else known
            p["P05"] = yn(now == "parallel")
            p["P06"] = "○"
            p["P07"] = yn(ahead_c and ahead_f)
        else:
            p["P04"] = "○" if before == want else known if before == "neither" else "×"
            p["P09"] = yn(before == want)
            p["P10"] = "○"
            p["P11"] = "○"
        p["P13"] = yn(turned)
        p["P14"] = c1
        p["P15"] = yn(risk > 0)
        p["P16"] = yn(ahead_c or ahead_f)
        p["P17"] = c3
        p["P18"] = four
        p["P19"] = "○"
        rows.append(dict(
            tactic=r.tactic, side=r.side, signal_utc=r.signal_utc, entry_utc=r.entry_utc, entry_jst=r.entry_utc + JST,
            entry=r.entry, stop=r.stop, target=r.target_far, target_centre=r.target_centre,
            stop_pips=risk, target_pips=sg * (r.target_far - r.entry) / PIP, centre_pips=sg * (r.target_centre - r.entry) / PIP,
            rr=rr, rr_centre=sg * (r.target_centre - r.entry) / PIP / risk if risk > 0 else np.nan,
            env_r14=now, env_r14_place=before, c1=c1, c2_r14=c2, c3=c3, c4="○", four_r14=four,
            trigger=r.trigger, after_gap=yn(np.any((gaps <= np.datetime64(r.entry_utc)) & (np.datetime64(r.entry_utc) - gaps < np.timedelta64(60, "m")))),
            **p, k=k, low_i=low_i, start_i=int(r.start_i) if one else -1, dip_h=int(r.dip_h), bounce_h=-1 if one else int(r.bounce_h),
            touch_i=-1 if one else int(r.touch_i)))
    out = pd.DataFrame(rows)
    out.insert(0, "row", np.arange(1, len(out) + 1))
    write(out, "r15_entries.csv")

    def even(z, n):
        return z.iloc[[int(len(z) / n / 2 + i * len(z) / n) for i in range(n)]] if len(z) > n else z

    got = pd.concat([even(out[out.tactic == tac], 12) for tac in ("T1", "T2")]).sort_values(["signal_utc", "tactic", "side"])
    write(pd.DataFrame(dict(picture=[f"B{i + 1:02d}" for i in range(len(got))], row=got.row.values)), "r15_pics.csv")

    print("週", r11.weeks(m1), "入る回", len(out), out.tactic.value_counts().to_dict(), "損切り≤0", int((out.stop_pips <= 0).sum()))
    print("env_r14", out.groupby(["tactic", "env_r14"]).size().to_dict())
    print("env_r14_place", out.groupby(["tactic", "env_r14_place"]).size().to_dict())
    print("4つ", out[out.four_r14 == "○"].tactic.value_counts().to_dict(), {c: out.groupby("tactic")[c].apply(lambda s: int((s == "○").sum())).to_dict() for c in ("c1", "c2_r14", "c3")})
    for tac, z in out.groupby("tactic"):
        print(tac, "中央値 stop", round(float(z.stop_pips.median()), 1), "target(2σ)", round(float(z.target_pips.median()), 1), "centre", round(float(z.centre_pips.median()), 1),
              "比", round(float(z.rr.median()), 2), "2倍未満", int((z.c3 == "×").sum()), "中心線が後ろ", int((z.centre_pips <= 0).sum()), "2σが後ろ", int((z.target_pips <= 0).sum()))
    print("絵", len(got), got.tactic.value_counts().to_dict())


def r9_dir(y, q):
    return r11.r9.h1_move(y, q)[1]


# ---------------------------------------------------------------- 絵

def read():
    t = pd.read_csv(TABLES / "r15_entries.csv", comment="#", parse_dates=["signal_utc", "entry_utc"])
    pics = pd.read_csv(TABLES / "r15_pics.csv", comment="#")
    return pics.merge(t, on="row")


def leave(m1, it, sg):
    """入ってから 6 時間で、損切りか利確(反対の 2σ、入る時の値で固定)に先に触れた所。(時刻, 値段) か None。表には残さない。"""
    p = "b" if sg > 0 else "a"
    worst, best = (m1["bl"], m1["bh"]) if sg > 0 else (m1["ah"], m1["al"])
    o, t = m1[p + "o"], m1["t"]
    i0 = int(np.searchsorted(t, np.datetime64(it.entry_utc)))
    i1 = int(np.searchsorted(t, np.datetime64(it.entry_utc + 6 * H)))
    for i in range(i0, i1):
        if sg * (o[i] - it.stop) <= 0 or sg * (o[i] - it.target) >= 0:
            return t[i], o[i]
        if sg * (worst[i] - it.stop) <= 0:
            return t[i], it.stop
        if sg * (best[i] - it.target) >= 0:
            return t[i], it.target
        if i + 1 < len(t) and t[i + 1] - t[i] >= exits.GAP and i + 1 < i1:
            return t[i], m1[p + "c"][i]
    return None


def panel(D, ax, lines, ohlc, n_hist, it, sg, total):
    i = np.arange(len(ohlc[0]))
    xs = np.arange(len(lines["sma"]))
    for name, style in (("u3", ":"), ("l3", ":"), ("u2", "-"), ("l2", "-")):
        ax.plot(xs, lines[name], color=D.NAVY, lw=1.3, ls=style, zorder=2)
    for m in (1, -1):
        ax.plot(xs, lines["sma"] + m * lines["sd"], color="#7f8fa6", lw=.9, ls="--", zorder=2)
    ax.plot(xs, lines["sma"], color=D.PINK, lw=1.5, zorder=2)
    D.candles(ax, i, *ohlc, "#1a9850", "#d73027")
    ax.plot(n_hist, it.entry, "^" if sg > 0 else "v", ms=14, color="gold", mec="black", zorder=8)
    left = max(0, n_hist - max(6, total // 6))
    for val, color, name in ((it.stop, "#d00000", "stop"), (it.target, "#008000", "target 2s"), (it.target_centre, "#008000", "mid")):
        ax.hlines(val, left, total + .5, colors=color, lw=2.2 if name != "mid" else 1.4, ls=":", zorder=6)
        ax.text(total + .8, val, f"{name} {val:.3f}", fontsize=10, color=color, va="center", zorder=7)
    ax.text(total + .8, it.entry, f"entry {it.entry:.3f}", fontsize=10, color="black", va="bottom" if sg > 0 else "top", zorder=7)
    lo = min(ohlc[2].min(), np.nanmin(lines["l3"]), it.stop, it.target, it.target_centre, it.entry)
    hi = max(ohlc[1].max(), np.nanmax(lines["u3"]), it.stop, it.target, it.target_centre, it.entry)
    pad = (hi - lo) * .05
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, total + max(8, total * .13))


def draw(lo, hi, after=False):
    import draw as D
    plt, Image = D.plt, D.Image
    out = DOCS / ("r15_after" if after else "r15")
    out.mkdir(parents=True, exist_ok=True)
    m1 = load()
    b, h, x, y, j, jc, v, sq = r11.prepare(m1)
    full = exits.load_m1() if after else None
    for it in read().iloc[lo:hi].itertuples():
        sg, k, buy = 1 if it.side == "buy" else -1, int(it.k), it.side == "buy"
        jj = int(j[k])
        head = f"{it.picture}  {'BUY' if buy else 'SELL'}  tactic {1 if it.tactic == 'T1' else 2}  stop {it.stop_pips:.1f} pips  target {it.target_pips:.1f} pips  ratio {it.rr:.2f}"
        if it.stop_pips <= 0:
            head = "SKIP(bad stop)  " + head
        elif not picture_gate.check(sg, it.entry, it.stop, it.target)[0]:
            head = "SKIP(<2x)  " + head
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .975, head, fontsize=14, va="center")
        note = "experiment only / no trading.  " + ("AFTER: 6h after entry, x = exit" if after else "drawn only up to the entry bar")
        fig.text(.05, .952, note, fontsize=10, color="#8b0000", va="center")
        top = fig.add_axes([.05, .53, .93, .38])
        low = fig.add_axes([.05, .06, .93, .40])
        mark = leave(full, it, sg) if after else None
        end = it.entry_utc + 6 * H
        # 上:60 分足 60 本(右端は合図の時までの作りかけ)
        h0 = jj - 58
        part = np.flatnonzero(j[:k + 1] == jj)
        if not after:
            forming = (b.o.values[part[0]], b.h.values[part].max(), b.l.values[part].min(), b.c.values[k])
            ohlc = [np.r_[h[n].values[h0:jj + 1], f] for n, f in zip("ohlc", forming)]
            lines = {n: np.r_[y[n][h0:jj + 1], v[n][k]] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
            last = jj + 1
        else:
            last = int(np.searchsorted(h.t.values, np.datetime64(end), side="right")) - 1
            ohlc = [h[n].values[h0:last + 1] for n in "ohlc"]
            lines = {n: y[n][h0:last + 1] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        n_hist = 59                                                           # 入る足がある 60 分足の位置
        if it.entry_utc.floor("60min") > b.t.iat[k].floor("60min"):
            n_hist = 60
        panel(D, top, lines, ohlc, n_hist, it, sg, max(60, len(ohlc[0])))
        top.set_title("H1 (60 bars)  solid=+-2 sigma  dashed=+-1  dotted=+-3  pink=mid", fontsize=11)
        ticks = [0, 12, 24, 36, 48, 59]
        top.set_xticks(ticks, [f"{h.t.iat[h0 + q] + JST:%m/%d %H:%M}" if h0 + q <= jj else f"{b.t.iat[k].floor('60min') + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        # 下:5 分足、入る前 3 時間
        s = k - 35
        z = k + 1 if not after else int(np.searchsorted(b.t.values, np.datetime64(end)))
        ohlc = [b[n].values[s:z] for n in "ohlc"]
        lines = {n: (x[n] if n != "sd" else x["sd"])[s:z] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        panel(D, low, lines, ohlc, 36, it, sg, max(36, z - s))
        side = "l2" if buy else "u2"
        low.plot(np.arange(z - s), v[side][s:z], color="#ff8c00", lw=1.8, zorder=3)
        low.set_title(f"M5 (3h before entry)  same bands on M5.  orange = H1 {'-' if buy else '+'}2 sigma", fontsize=11)
        ticks = list(range(0, z - s, max(6, (z - s) // 8)))
        low.set_xticks(ticks, [f"{b.t.iat[s + q] + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        if not after:
            for ax, at in ((top, n_hist), (low, 36)):
                ax.axvline(at + .5, color="gray", lw=.8, ls="-.")
        elif mark is not None:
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
    print("描いた", lo, "〜", min(hi, len(read())), "最大バイト", max(p.stat().st_size for p in out.glob("B*.png")))


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "table":
        table()
    else:
        draw(*map(int, args), after=mode == "after")
