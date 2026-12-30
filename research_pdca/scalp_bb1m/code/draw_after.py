"""実験。観測専用 / READY通知不可 / 売買未使用。
look48 の数え終わった回を、原因を読むために広く描くだけ(S12・S12_gap と S10)。数え直さない。決まりも変えない。  python -B draw_after.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib                                              # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                 # noqa: E402
from draw import OUT, sheet                                     # noqa: E402
from exits import load                                          # noqa: E402
from signals import NOTE, PIP, TABLES, indicators, pd, np       # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
BEFORE, AFTER = 90, 40
JST = pd.Timedelta(hours=9)


def candles(ax, o, h, l, c):
    i = np.arange(len(o))
    col = np.where(c >= o, "#1a9850", "#d73027")
    ax.vlines(i, l, h, colors=col, lw=1, zorder=3)
    ax.bar(i, np.maximum(np.abs(c - o), .0008), bottom=np.minimum(o, c), width=.65, color=col, zorder=3)


def times(ax, t, n, size):
    step = max(1, len(t) // n)
    ticks = list(range(0, len(t), step))
    ax.set_xticks(ticks)
    ax.set_xticklabels([(t[j] + JST).strftime("%m/%d %H:%M") for j in ticks], fontsize=size)
    ax.tick_params(axis="y", labelsize=size)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.grid(alpha=.25)


def draw(d, x, m5, row, name):
    sg = 1 if row.side == "buy" else -1
    index = lambda s: int(d.t.searchsorted(pd.Timestamp(s) - JST))
    e, ex = index(row.entry_jst), index(row.exit_jst)
    k = e - 1
    a, z = k - BEFORE, min(len(d) - 1, ex + AFTER)
    n = z - a + 1
    i = np.arange(n)
    target = x["u2"][k] if sg > 0 else x["l2"][k]
    stop = x["l2"][k] if sg > 0 else x["u2"][k]
    # 出た後(出た足は含めない)40本。買いは bid、売りは ask(A18 と同じ)
    after = d.iloc[ex + 1:z + 1]
    worst = after.l if sg > 0 else after.ah
    jw = int(worst.idxmin() if sg > 0 else worst.idxmax())
    vw = float(worst.loc[jw])
    reached = bool((after.h >= target).any() if sg > 0 else (after.al <= target).any())

    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    ax = fig.add_axes([.04, .07, .63, .82])
    y = {v: x[v][a:z + 1] for v in ("sma200", "sma20", "u1", "l1", "u2", "l2")}
    ax.fill_between(i, y["l2"], y["u2"], color="#cfe4ff", alpha=.45, lw=0)
    for v, col, w in (("sma200", "orange", 4.5), ("sma20", "red", 1.4), ("u1", "#00b7d4", 1.3), ("l1", "#00b7d4", 1.3),
                      ("u2", "#0b2c8a", 1.5), ("l2", "#0b2c8a", 1.5)):
        ax.plot(i, y[v], color=col, lw=w, zorder=2)
    candles(ax, *(d[v].values[a:z + 1] for v in "ohlc"))
    marks = [row.entry, row.exit, vw, target, stop]
    lo = min(d.l.iloc[a:z + 1].min(), y["l2"].min(), y["sma200"].min(), *marks)
    hi = max(d.h.iloc[a:z + 1].max(), y["u2"].max(), y["sma200"].max(), *marks)
    pad = (hi - lo) * .14
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n + 1)
    ax.axvline(k - a + .5, color="gray", lw=1, ls=":")
    ax.axvspan(ex - a + .5, n + 1, color="gray", alpha=.10, lw=0)
    ax.hlines(target, k - a, n, colors="#006400", lw=1.6, ls="--", zorder=4)
    ax.hlines(stop, k - a, ex - a + 3, colors="#8b0000", lw=1.6, ls="--", zorder=4)
    ax.plot(e - a, row.entry, "*", ms=22, color="gold", mec="black", zorder=7)
    ax.plot(ex - a, row.exit, "X", ms=16, color="magenta", mec="black", zorder=8)
    ax.plot(jw - a, vw, "v" if sg < 0 else "^", ms=13, color="black", zorder=8)

    def note(j, price, text, fx, top, color):
        ax.annotate(text, (j - a, price), xytext=(fx, .945 if top else .055), textcoords="axes fraction", ha="center", va="center",
                    fontsize=14, color=color, arrowprops=dict(arrowstyle="->", color=color, lw=1),
                    bbox=dict(fc="white", ec=color, pad=2), zorder=9)

    word = "最安値" if sg > 0 else "最高値"
    note(e, row.entry, f"★入る {row.entry:.3f}", .36, sg < 0, "black")
    note(ex, row.exit, f"× 出る {row.exit:.3f}({row.reason})", .60, sg > 0, "#a000a0")
    note(jw, vw, f"出た後{len(after)}本の{word} {vw:.3f}", .82, sg < 0, "black")
    times(ax, d.t.iloc[a:z + 1].reset_index(drop=True), 7, 12)

    # 5分足(bid)。入る前60本〜出た後8本
    pe = int(m5.index.searchsorted(d.t.iat[e], "right")) - 1
    px = int(m5.index.searchsorted(d.t.iat[ex], "right")) - 1
    w = m5.iloc[pe - 60:px + 9]
    bx = fig.add_axes([.715, .07, .275, .42])
    candles(bx, *(w[v].values for v in "ohlc"))
    bx.plot(np.arange(len(w)), w.sma20.values, color="red", lw=1.4)
    bx.plot(60, row.entry, "*", ms=16, color="gold", mec="black", zorder=7)
    bx.plot(60 + px - pe, row.exit, "X", ms=11, color="magenta", mec="black", zorder=8)
    bx.set_title("5分足(bid)と20本の平均  ★入る ×出る", fontsize=14)
    times(bx, w.index.to_series().reset_index(drop=True), 4, 10)

    side = "買い" if sg > 0 else "売り"
    num = row.picture
    fig.text(.008, .958, f"{num}({name})  数えた後の原因読み  {side}  ドル円 1分足  入る {row.entry_jst[:16]}(日本時間)", fontsize=25)
    fig.text(.008, .918, NOTE + "  /  太いオレンジ=200SMA  赤=20SMA  水色=±1σ  紺=±2σ  灰色=出た後", fontsize=15)
    rows = [f"理由:{row.reason}   AI の目:{row.grade}   時間帯:{row.session}",
            f"入る {row.entry:.3f} → 出る {row.exit:.3f}({int(row.bars_held)} 本後)",
            f"この回:費用込み {row.pips_cost05:+.1f} pips",
            f"入る時:損切りまで {row.stop_pips:.1f} / 利確1まで {row.target1_pips:+.1f} pips",
            f"スプレッド {row.spread_pips:.1f} pips",
            f"出た後{len(after)}本の{word}:{vw:.3f}",
            f"   出た値段から {sg * (vw - row.exit) / PIP:+.1f} pips(自分の向きで数える)",
            f"出た後{len(after)}本で、入る時の利確1の線に届いた:{'○' if reached else '×'}",
            f"緑の点線=入る時の利確1の線 {target:.3f}", f"茶の点線=入る時の損切りの線 {stop:.3f}"]
    if sg < 0:
        rows.append("売りの出る値・最高値は ask(足は bid)")
    for j, text in enumerate(rows):
        fig.text(.69, .875 - .033 * j, text, fontsize=16)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def main():
    d = load()
    x = indicators(d)
    m5 = d.set_index("t")[["o", "h", "l", "c"]].resample("5min").agg(dict(o="first", h="max", l="min", c="last")).dropna()
    m5["sma20"] = m5.c.rolling(20).mean()
    t = pd.read_csv(TABLES / "count_look48.csv", comment="#")
    for prefix, sheetname, reasons, head in (("LS", "contact_ls", ("S12", "S12_gap"), "損切り(S12)の回"),
                                            ("W", "contact_w", ("S10",), "利確1(S10)の回")):
        sub = t[t.reason.isin(reasons)].reset_index(drop=True)
        names = []
        for j, row in enumerate(sub.itertuples(), 1):
            name = f"{prefix}{j:02d}"
            draw(d, x, m5, row, name)
            names.append(name)
            print(name, row.picture)
        for j in range(0, len(names), 6):
            sheet(names[j:j + 6], f"{sheetname}_{j // 6 + 1:02d}", head)


if __name__ == "__main__":
    main()
