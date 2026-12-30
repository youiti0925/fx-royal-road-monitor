"""実験。観測専用 / READY通知不可 / 売買未使用。
次に数える前に見る 60 枚(入る所だけ。右端 = 判断の足)。出方は一切呼ばない。  python -B look_n.py
選び方(固定):終値の形で overlaps_prev=× から、S・X・L で描いた合図と A23 の見送り(入る時に利確1まで 0 以下)を除き、
時刻順に N 件おき(N//2 番目から 60 件)。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib                                              # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                 # noqa: E402
from PIL import Image                                           # noqa: E402
from draw import OUT, draw, sheet, pick                         # noqa: E402
from look import signals, pool, pick_x                          # noqa: E402
from conditions import Context                                  # noqa: E402
from signals import NOTE, TABLES, load, indicators, write, pd, np   # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
JST = pd.Timedelta(hours=9)


def strip(ctx, k, r, v, title="記録の列(止めない)"):
    """下の帯:5分足(判断の足までに閉じた60本)と記録の列。"""
    n, top, bot, way = ctx.m5_at(k)
    a = n - 60
    w = ctx.m5.iloc[a:n]
    fig = plt.figure(figsize=(19.2, 5.2), dpi=100)
    ax = fig.add_axes([.045, .11, .64, .80])
    i = np.arange(60)
    o, h, l, c = (w[x].values for x in "ohlc")
    col = np.where(c >= o, "#1a9850", "#d73027")
    ax.vlines(i, l, h, colors=col, lw=1)
    ax.bar(i, np.maximum(np.abs(c - o), .0008), bottom=np.minimum(o, c), width=.65, color=col)
    ax.plot(i, w.sma20.values, color="red", lw=1.3)
    lo, hi = l.min(), h.max()
    pad = (hi - lo) * .14
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, 64)
    # 窓の中の確定した山谷。向きに使った直近2つには名前(窓より前の物は下の字に値だけ)
    for idx, vals, marker, off, tag, color in ((ctx.tops, ctx.m5.h.values, "v", 8, "山", "#000000"),
                                               (ctx.bottoms, ctx.m5.l.values, "^", -8, "谷", "#5b2a86")):
        conf = idx[(idx >= a) & (idx <= n - 3)]
        ax.plot(conf - a, vals[conf] + (pad * .22 if off > 0 else -pad * .22), marker, color=color, ms=7, ls="none")
        last = top if tag == "山" else bot
        for num, j in enumerate(last, 1):
            if j >= a:
                ax.annotate(f"{tag}{num}", (j - a, vals[j]), xytext=(0, 11 if off > 0 else -22), textcoords="offset points",
                            ha="center", fontsize=13, color=color)
    ticks = list(range(0, 60, 10))
    ax.set_xticks(ticks)
    ax.set_xticklabels([(w.index[j] + JST).strftime("%m/%d %H:%M") for j in ticks], fontsize=11)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.grid(alpha=.25)
    fig.text(.045, .94, "5分足(bid・判断の足までに閉じた 60 本)  赤=20本の平均  ▼▲=確定した山と谷(左右2本)", fontsize=15)
    word = dict(up="上(山も谷も切り上げ)", down="下(山も谷も切り下げ)", none="どちらでもない")[way]
    ext = ("高値", "安値") if r.side == "buy" else ("安値", "高値")
    two = lambda idx, vals: " → ".join(f"{vals[j]:.3f}" for j in idx)
    rows = [title,
            f"m5_dir:{way} {word}",
            f"  山 {two(top, ctx.m5.h.values)}",
            f"  谷 {two(bot, ctx.m5.l.values)}",
            f"m5_with(入る向きと同じか):{v['m5_with']}",
            f"pull_depth(押し・戻りの深さ):{v['pull_depth']:.2f}",
            f"bars_since_extreme({ext[0]}からの本数):{v['bars_since_extreme']}",
            f"stop_vs_noise(損切り÷ふだんの揺れ):{v['stop_vs_noise']:.2f}",
            f"sma200_slope(入る向きが正):{v['sma200_slope']:+.2f}",
            f"band_w_vs_spread(バンド幅÷スプレッド):{v['band_w_vs_spread']:.1f}"]
    for j, text in enumerate(rows):
        fig.text(.7, .89 - .088 * j, text, fontsize=17 if j == 0 else 15.5)
    fig.canvas.draw()
    im = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy())
    plt.close(fig)
    return im


def main():
    s = signals()
    used = {r.id for r in pick(s)} | {r.id for r in pick_x(s)}
    for name in ("look_set.csv",):
        used |= set(pd.read_csv(TABLES / name, comment="#").id)
    p = pool(s)
    p = p[~p.id.isin(used) & (p.target1_pips > 1e-6)].reset_index(drop=True)
    step = len(p) // 60
    offset = step // 2
    chosen = [p.iloc[offset + j * step] for j in range(60)]
    d = load()
    x = indicators(d)
    ctx = Context(d)
    index = pd.Series(np.arange(len(d)), index=d.t)
    names, table = [], []
    for n, r in enumerate(chosen, 1):
        name = f"N{n:02d}"
        k = int(index[pd.Timestamp(r.trigger_utc)])
        v = ctx.columns(k, r.side, r.stop_pips, r.u2, r.l2, r.spread_pips)
        assert draw(d, x, r, k, name), name
        top = Image.open(OUT / f"{name}.png").convert("RGB")
        bottom = strip(ctx, k, r, v)
        im = Image.new("RGB", (1920, top.height + bottom.height), "white")
        im.paste(top, (0, 0))
        im.paste(bottom, (0, top.height))
        im.save(OUT / f"{name}.png")
        names.append(name)
        table.append(dict(picture=name, id=r.id, side=r.side, trigger_utc=r.trigger_utc, trigger_jst=r.trigger_jst,
                          **v, N=step, offset=offset, pool=len(p)))
    for j in range(10):
        sheet(names[j * 6:j * 6 + 6], f"contact_n_{j + 1:02d}", h=round(900 * (1080 + 520) / 1920))
    t = pd.DataFrame(table)
    write(t, "look_set_n.csv")
    print("N =", step, "offset =", offset, "pool =", len(p), "drawn =", len(t), "overlap with drawn =", len(used & set(t.id)), "used =", len(used))


if __name__ == "__main__":
    main()
