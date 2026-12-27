"""python -B loss.py  Description of the G (k=2.3, S1, 1:1, no early exit) trades. No rule is changed or added. EXPERIMENT."""
from g import *
from pics import draw, plt, OUT, BG, INK

B = Book(); B.W = W; x1 = W.S[1]
E = signals(2.3)
dt = W.D.m.t
# daily state: last closed daily close above / below the daily 20 EMA (NY 17:00 days, Friday stubs dropped)
b = W.D.B["D"]
ny = pd.DatetimeIndex(b["start"]).tz_localize("UTC").tz_convert("America/New_York")
keep = np.asarray(~((ny.dayofweek == 4) & (ny.hour >= 17)))
dc = pd.Series(b["c"][keep]); day = np.sign((dc - dc.ewm(span=20, adjust=False).mean()).values); dend = b["end"][keep]
rng_h = x1["h"] - x1["l"]
med = pd.Series(rng_h).rolling(120).median().shift(1).values
big = rng_h > 3 * med

T = []
for e in E:
    s, i = e["s"], e["i"]; x = W.S[s]
    r = B.trade(s, i, B.stop(s, i, "S1", e["low"]), None)
    if not r: continue
    px, w = r["px"], r["width"] * PIP
    jx = int(np.searchsorted(W.start, W.D.t[r["k"]], side="right")) - 1          # 1H bar of the exit
    after = slice(i + 1, jx + 1)
    mfe = max(0.0, (x["h"][i+1:jx].max() - px) / w) if jx > i + 1 else 0.0      # before the exit bar
    later = slice(jx, min(W.n, i + 49))
    hi48, lo48 = x["h"][i+1:i+49], x["l"][i+1:i+49]
    peak = int(np.argmax(x["h"][i-47:i+1]))                                     # 0..47, 47 = the trigger bar
    prior_peak = x["h"][i-47:i].max()
    T.append(dict(year=e["year"], side=s, i=i, time=pd.Timestamp(W.end[i]), pips=r["pips"], width=r["width"], how=r["how"], k=r["k"],
                  fill=s * px, stop=s * (px - w), target=s * (px + w), hours=jx - i, jx=jx,
                  daily=int(day[np.searchsorted(dend, W.end[i], side="right") - 1] * s),
                  spike_before=bool(big[i-5:i+1].any()), spike_after=bool(big[i+1:i+7].any()),
                  peak_age=47 - int(np.argmax(x["h"][i-47:i])), room_to_peak_R=(prior_peak - px) / w,
                  slope=x["slope"][i], above75=(x["c"][i] - x["s75"][i]) / W.a[i], hour=int(B.hour[i]),
                  mfe_R=mfe, exit_bar_size=rng_h[jx] / med[jx],
                  target_after_stop=bool(r["how"] == "stop" and (x["h"][later] >= px + w).any()),
                  end48_R=(x["c"][min(W.n - 1, i + 48)] - px) / w))
T = pd.DataFrame(T)


def stats():
    for y in (1, 2):
        d = T[T.year == y]; win, lose = d[d.pips > 0], d[d.pips <= 0]
        big_l = lose[lose.pips < -100]
        print(f"Y{y}: n {len(d)} wins {len(win)} losses {len(lose)} net {d.pips.sum():.0f} | avg win {win.pips.mean():.1f} avg loss {lose.pips.mean():.1f} "
              f"| stop dist mean {d.width.mean():.1f} median {d.width.median():.1f} (wins {win.width.mean():.1f}, losses {lose.width.mean():.1f}) "
              f"| losses >100: {len(big_l)} sum {big_l.pips.sum():.0f} | without 5 largest losses {d.pips.sum() - d.pips.nsmallest(5).sum():.0f} "
              f"(without 5 largest wins {d.pips.sum() - d.pips.nlargest(5).sum():.0f}) | exits {d.how.value_counts().to_dict()}")
        for name, m in (("daily agrees", d.daily > 0), ("daily disagrees", d.daily < 0), ("big bar in 6h before", d.spike_before),
                        ("big bar in 6h after", d.spike_after), ("buys", d.side > 0), ("sells", d.side < 0),
                        ("48h peak older than 12 bars", d.peak_age > 12), ("target beyond the 48h peak", d.room_to_peak_R < 1),
                        ("stop dist > 60", d.width > 60)):
            q = d[m]
            print(f"   {name}: {len(q)} ({(q.pips > 0).sum()}W {(q.pips <= 0).sum()}L) {q.pips.sum():+.0f}pips")
        for c in ("width", "slope", "above75", "peak_age", "room_to_peak_R"):
            print(f"   {c}: median wins {win[c].median():.2f} losses {lose[c].median():.2f}")
        print(f"   losses: stopped within 6 bars {(lose.hours <= 6).sum()}, within 24 {(lose.hours <= 24).sum()}; had gone +0.5R first {(lose.mfe_R >= .5).sum()}; "
              f"exit bar >3x median {(lose.exit_bar_size > 3).sum()}; reached target later within 48 bars {int(lose.target_after_stop.sum())}")
        g = d.assign(m=d.time.dt.strftime("%Y-%m")).groupby("m").pips.agg(["size", lambda p: int((p > 0).sum()), "sum"])
        print("   month (n, wins, pips): " + "; ".join(f"{m} {int(r.iloc[0])}/{int(r.iloc[1])}/{r.iloc[2]:+.0f}" for m, r in g.iterrows()))


def card(t, name, label):
    s, i = t.side, t.i
    end = min(W.n - 1, i + 48)
    V = draw.__globals__
    a = max(0, i - 71)
    fig, ax = plt.subplots(figsize=(12, 10.125), dpi=100, facecolor=BG); ax.set_facecolor(BG)
    for k, j in enumerate(range(a, end + 1)):
        o, h, l, c = (x1[q][j] for q in "ohlc"); col = "#ffffff" if c >= o else "#66717e"
        ax.plot([k, k], [l, h], color=col, lw=1.2)
        ax.add_patch(plt.Rectangle((k - .32, min(o, c)), .64, max(abs(c - o), .004), color=col))
    xs = np.arange(end - a + 1)
    ax.plot(xs, x1["s75"][a:end+1], color="#d8363f", lw=2.5); ax.plot(xs, x1["s20"][a:end+1], color="#2f86e0", lw=2.5)
    n = i - a
    ax.axvspan(n + .5, end - a + .5, color="#4a5a70", alpha=.28)
    for price, col, lab in ((t.fill, "#f2c200", "入る"), (t.stop, "#ff6b6b", "損切り"), (t.target, "#4fd18b", "利確")):
        ax.plot([n, end - a + 1], [price, price], color=col, lw=2)
        ax.text(end - a + 2, price, f"{lab}\n{price:.2f}", color=col, fontsize=15, va="center")
    ax.axvline(n, color="#f2c200", lw=1, ls=":")
    if t.jx <= end:
        ax.plot([t.jx - a], [t.target if t.how == "target" else t.stop], marker="X", ms=18, color="#ffffff", mec="#000000", zorder=10)
    ax.set_xlim(-1, end - a + 11)
    ticks = np.arange(0, end - a + 1, 24)
    ax.set_xticks(ticks, [pd.Timestamp(W.start[a + q]).strftime("%m/%d") for q in ticks])
    ax.tick_params(colors=INK, labelsize=14); ax.grid(color="#2a3440", lw=.6)
    for sp in ax.spines.values(): sp.set_color("#2a3440")
    ax.set_title(f"{label}  {t.time:%Y-%m-%d %H時}  {'買い' if s > 0 else '売り'}  {t.pips:+.0f}pips(損切り幅{t.width:.0f}・{t.hours}本後に決着)", color=INK, fontsize=21, pad=10)
    fig.text(.5, .992, "観測専用 / READY通知不可 / 売買未使用(実験)", ha="center", va="top", color="#111", fontsize=17, bbox=dict(fc="#f2c200", ec="none"))
    fig.text(.01, .008, "影の部分 = 入った後(48本)。× = 決着。赤=75本線 青=20本線 1時間足ドル円", color=INK, fontsize=13)
    fig.subplots_adjust(left=.08, right=.985, top=.89, bottom=.075)
    fig.savefig(OUT / f"{name}.png", facecolor=BG); plt.close(fig)


def sheets(prefix, n, out):
    from PIL import Image
    for p in range((n + 5) // 6):
        S_ = Image.new("RGB", (2400, 1350), "black")
        for q in range(6):
            m = p * 6 + q + 1
            if m <= n:
                S_.paste(Image.open(OUT / f"{prefix}_{m:02d}.png").resize((800, 675), Image.LANCZOS), ((q % 3) * 800, (q // 3) * 675))
        S_.save(OUT / f"{out}{p+1}.png")


if __name__ == "__main__":
    stats()
    d = T[T.year == 1].sort_values("time")
    lose = d[d.pips <= 0]
    wins = d[d.pips > 0]
    wins = wins.iloc[sorted(np.random.default_rng(1024).choice(len(wins), 12, replace=False))]
    cards = []
    for pre, group, lab in (("g_loss", lose, "負け"), ("g_win", wins, "勝ち")):
        for n, t in enumerate(group.itertuples(), 1):
            card(t, f"{pre}_{n:02d}", f"{lab}{n}"); cards.append(dict(card=f"{pre}_{n:02d}", **{k: getattr(t, k) for k in T.columns}))
    sheets("g_loss", len(lose), "g_loss_sheet"); sheets("g_win", len(wins), "g_win_sheet")
    C = pd.DataFrame(cards).drop(columns=["i", "k", "jx"]); C.round(2).to_csv(HERE / "tables/g_cards_y1.csv", index=False)
    T.drop(columns=["i", "k", "jx"]).round(2).to_csv(HERE / "tables/g_trades.csv", index=False)
    pd.set_option("display.width", 250)
    print(C[["card", "side", "pips", "width", "hours", "mfe_R", "exit_bar_size", "target_after_stop", "end48_R", "daily", "spike_before", "spike_after", "peak_age", "room_to_peak_R", "above75", "slope"]].round(2).to_string(index=False))
