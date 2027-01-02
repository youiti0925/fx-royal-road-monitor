"""実験。観測専用 / READY通知不可 / 売買未使用。
tp5:入る所で分かる幅の分布と絵 12 枚。出方(exits)は本物の値動きに当てない。勝ち負け・結果は出さない。  python -B tp5.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib                                              # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                 # noqa: E402
from PIL import Image                                           # noqa: E402
from exits import load                                          # noqa: E402
from exits_tp5 import m5_bands, closed_index                    # noqa: E402
from signals import NOTE, HERE, TABLES, PIP, indicators, write, pd, np   # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
OUT = HERE.parent.parent / "docs" / "research" / "scalp_bb1m"
BEFORE, N = 120, 12
JST = pd.Timedelta(hours=9)


def small(path, colors=(128, 64, 32, 16)):
    im = Image.open(path).convert("RGB")
    for n in colors:
        im.convert("P", palette=Image.ADAPTIVE, colors=n, dither=Image.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            return
    raise AssertionError(f"{path.name} が 300KB を超える")


def distances(d, m5):
    s = pd.read_csv(TABLES / "signals.csv", comment="#")
    index = pd.Series(np.arange(len(d)), index=d.t)
    k = index[pd.to_datetime(s.trigger_utc)].values
    j = closed_index(m5, d.t.values[k + 1])                      # 入る足の始まりまでに閉じた 5 分足
    sg = np.where(s.side == "buy", 1, -1)
    entry = np.where(sg > 0, d.ao.values[k + 1], d.o.values[k + 1])
    assert np.allclose(entry, s.entry.values)
    line = np.where(sg > 0, m5.u2.values[j], m5.l2.values[j])
    one = np.where(sg > 0, m5.u1.values[j], m5.l1.values[j])
    out = s[["id", "break_by", "side", "trigger_utc", "trigger_jst", "overlaps_prev", "spread_pips", "stop_pips", "target1_pips"]].copy()
    out["m5_line1"], out["m5_line2"] = one, line
    out["tp5_pips"] = sg * (line - entry) / PIP
    out["skip_tp5"] = np.where(out.tp5_pips <= 1e-6, "○", "×")     # A30
    out["tp5_over_stop"] = np.where((out.tp5_pips > 1e-6) & (out.stop_pips > 1e-6), out.tp5_pips / out.stop_pips, np.nan)
    out["tp5_nearer_than_m1"] = np.where(out.tp5_pips < out.target1_pips, "○", "×")
    return out, k


def distribution(t):
    rows = []
    for v in ("close", "wick"):
        a = t[t.break_by == v]
        for group, x in (("全部の合図", a), ("tp5 で入る合図", a[a.skip_tp5 == "×"])):
            for col in ("tp5_pips", "target1_pips", "stop_pips", "tp5_over_stop", "spread_pips"):
                q = x[col].quantile([.25, .5, .75])
                rows.append(dict(break_by=v, group=group, value=col, n=int(x[col].notna().sum()), p25=q[.25], median=q[.5], p75=q[.75]))
            for name, m in (("入らない(5分足の±2σをもう越えている)", x.skip_tp5 == "○"),
                            ("5分足の±2σが1分足の±2σより近い(越えている分を含む)", x.tp5_nearer_than_m1 == "○"),
                            ("うち 越えていなくて 1分足の±2σより近い", (x.tp5_nearer_than_m1 == "○") & (x.skip_tp5 == "×")),
                            ("1分足の±2σをもう越えている(今の形の見送り)", x.target1_pips <= 1e-6)):
                rows.append(dict(break_by=v, group=group, value=name, n=int(m.sum()), of=len(x)))
    return pd.DataFrame(rows)


def draw(d, x, m5, r, k, name):
    sg = 1 if r.side == "buy" else -1
    e = k + 1
    a = k - BEFORE
    i = np.arange(BEFORE + 1)
    o, h, l, c = (d[v].values[a:k + 1] for v in "ohlc")
    entry = float(d.ao.iat[e] if sg > 0 else d.o.iat[e])
    y = {v: x[v][a:k + 1] for v in ("sma200", "sma20", "u1", "l1", "u2", "l2")}
    # 5 分足の線:各 1 分足の始まりまでに閉じた値。最後の 1 点は入る足で使う値
    j = closed_index(m5, d.t.values[a:e + 1])
    five1 = (m5.u1 if sg > 0 else m5.l1).values[j]
    five2 = (m5.u2 if sg > 0 else m5.l2).values[j]
    stop = float(x["l2"][k] if sg > 0 else x["u2"][k])
    old = float(x["u2"][k] if sg > 0 else x["l2"][k])
    new = float(five2[-1])
    skip = sg * (entry - new) >= -1e-9
    pips = lambda v: sg * (v - entry) / PIP

    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    ax = fig.add_axes([.045, .07, .66, .83])
    ax.fill_between(i, y["l2"], y["u2"], color="#cfe4ff", alpha=.45, lw=0)
    for v, col, w in (("sma200", "orange", 4.5), ("sma20", "red", 1.3), ("u1", "#00b7d4", 1.3), ("l1", "#00b7d4", 1.3),
                      ("u2", "#0b2c8a", 1.5), ("l2", "#0b2c8a", 1.5)):
        ax.plot(i, y[v], color=col, lw=w, zorder=2)
    step = np.arange(len(five2))
    ax.step(step, five1, where="post", color="#c77cff", lw=2, zorder=2.5)
    ax.step(step, five2, where="post", color="#7a0099", lw=2.8, zorder=2.5)
    col = np.where(c >= o, "#1a9850", "#d73027")
    ax.vlines(i, l, h, colors=col, lw=1, zorder=3)
    ax.bar(i, np.maximum(np.abs(c - o), .0008), bottom=np.minimum(o, c), width=.65, color=col, zorder=3)
    lo = min(l.min(), y["l2"].min(), y["sma200"].min(), five1.min(), five2.min(), entry)
    hi = max(h.max(), y["u2"].max(), y["sma200"].max(), five1.max(), five2.max(), entry)
    pad = (hi - lo) * .08
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, BEFORE + 30)
    ax.axvline(BEFORE + .5, color="gray", lw=1, ls=":")
    ax.text(BEFORE + 1.5, .99, "ここより後は描いていない", transform=ax.get_xaxis_transform(), va="top", fontsize=12, color="gray")
    ax.plot(BEFORE + 1, entry, "*", ms=22, color="gold", mec="black", zorder=7)
    items = [(new, f"利確1(tp5)5分足{'+' if sg > 0 else '-'}2σ\n{new:.3f}  {pips(new):+.1f} pips", "#7a0099"),
             (old, f"今までの利確 1分足{'+' if sg > 0 else '-'}2σ\n{old:.3f}  {pips(old):+.1f} pips", "#006400"),
             (entry, f"★入る {entry:.3f}" + ("(tp5 は見送り)" if skip else ""), "black"),
             (stop, f"損切り 1分足{'-' if sg > 0 else '+'}2σ\n{stop:.3f}  距離 {-pips(stop):.1f} pips", "#8b0000")]
    for val, _, color in items:
        if val != entry:
            ax.hlines(val, BEFORE - 14, BEFORE + 3, colors=color, lw=2.2, ls="--", zorder=5)
    items.sort(key=lambda v: v[0])
    y0, y1 = ax.get_ylim()
    gap = (y1 - y0) * .085
    pos = [v[0] for v in items]
    for n in range(1, len(pos)):
        pos[n] = max(pos[n], pos[n - 1] + gap)
    over = pos[-1] - (y1 - gap * .9)                              # 上にはみ出すなら全体を下げる
    if over > 0:
        pos = [p - over for p in pos]
    for p, (val, text, color) in zip(pos, items):
        ax.annotate(text, (BEFORE + (1.8 if val == entry else 3), val), xytext=(BEFORE + 6, p), textcoords="data", fontsize=13,
                    color=color, va="center", arrowprops=dict(arrowstyle="-", color=color, lw=1),
                    bbox=dict(fc="white", ec=color, pad=2), zorder=9 if val == entry else 8)
    ticks = list(range(0, BEFORE + 1, 20))
    ax.set_xticks(ticks)
    ax.set_xticklabels([(d.t.iat[a + t] + JST).strftime("%m/%d %H:%M") for t in ticks], fontsize=12)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.tick_params(axis="y", labelsize=12)
    ax.grid(alpha=.25)
    side = "買い" if sg > 0 else "売り"
    sign = "+" if sg > 0 else "-"
    fig.text(.008, .962, f"{name}  tp5(利確を5分足に)  {side}  ドル円 1分足  {r.trigger_jst[:16]}(日本時間・合図の足)", fontsize=24)
    fig.text(.008, .924, NOTE + f"  /  1分足:太いオレンジ=200SMA 赤=20SMA 水色=±1σ 紺=±2σ  5分足:薄紫={sign}1σ 濃い紫={sign}2σ(階段)", fontsize=15)
    ratio = "—" if skip or pips(stop) >= 0 else f"{pips(new) / -pips(stop):.1f} 倍"
    rows = ["入る所で分かる幅", f"利確1(5分足{sign}2σ):{pips(new):+.1f} pips", f"今までの利確(1分足{sign}2σ):{pips(old):+.1f} pips",
            f"損切り(1分足):{-pips(stop):.1f} pips", f"5分足の利確 ÷ 損切り:{ratio}", f"スプレッド:{r.spread_pips:.1f} pips",
            f"時間帯:{r.session}", "", "tp5 の判定:" + ("入らない" if skip else "入る"), "",
            "5分足の線は、その時までに", "閉じた 5 分足の値", "", "結果(勝ち負け)は", "計算していない。"]
    for n, text in enumerate(rows):
        fig.text(.735, .87 - .042 * n, text, fontsize=19 if n == 0 else 16)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)
    small(OUT / f"{name}.png")


def sheet(names, out):
    w, h = 900, 506
    im = Image.new("RGB", (w * 2, h * 2 + 50), "white")
    for n, name in enumerate(names):
        im.paste(Image.open(OUT / f"{name}.png").convert("RGB").resize((w, h), Image.LANCZOS), (w * (n % 2), 50 + h * (n // 2)))
    fig = plt.figure(figsize=(18, .5), dpi=100)
    fig.text(.005, .25, f"{out}  {NOTE}  (絵の右端 = 判断の足。結果は描いていない)", fontsize=20)
    fig.canvas.draw()
    im.paste(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()), (0, 0))
    plt.close(fig)
    im.save(OUT / f"{out}.png")
    small(OUT / f"{out}.png")


def main():
    d = load()
    x = indicators(d)
    m5 = m5_bands(d)
    t, k = distances(d, m5)
    write(t, "tp5_distance.csv")
    dist = distribution(t)
    write(dist, "tp5_distribution.csv")
    s = pd.read_csv(TABLES / "signals.csv", comment="#")
    s["k"] = k
    pool = s[(s.break_by == "close") & (s.overlaps_prev == "×")].reset_index(drop=True)
    step = len(pool) // N
    names, table = [], []
    for n in range(N):
        r = pool.iloc[step // 2 + n * step]
        name = f"T{n + 1:02d}"
        draw(d, x, m5, r, int(r.k), name)
        names.append(name)
        table.append(dict(picture=name, id=r.id, side=r.side, trigger_utc=r.trigger_utc, trigger_jst=r.trigger_jst, N=step, offset=step // 2, pool=len(pool)))
    write(pd.DataFrame(table), "look_set_t.csv")
    for j in range(3):
        sheet(names[j * 4:j * 4 + 4], f"contact_t_{j + 1:02d}")
    pd.set_option("display.width", 200)
    print(dist.round(2).to_string(index=False))
    print("N", step, "offset", step // 2, "pool", len(pool))


if __name__ == "__main__":
    main()
