"""実験。観測専用 / READY通知不可 / 売買未使用。
確認して入る 案 M・案 H:入る所で分かる数と絵。出方(exits)は当てない。勝ち負けは出さない。  python -B confirm_run.py [count|cm|cn]"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib                                              # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                 # noqa: E402
from PIL import Image                                           # noqa: E402
from exits import load                                          # noqa: E402
from signals_confirm import confirm, arrays                     # noqa: E402
from signals import NOTE, HERE, TABLES, indicators, write, pd, np   # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
OUT = HERE.parent.parent / "docs" / "research" / "scalp_bb1m"
JST = pd.Timedelta(hours=9)
BEFORE = 40
HOWS = (("now", "今の形"), ("M", "案M"), ("H", "案H"))
STYLE = {"now": ("*", "gold", 24), "M": ("D", "#1f4fff", 13), "H": ("o", "#e000e0", 14)}
WHY = {"cancel_below": "取り消し(終値がまた外の1σの向こうで確定)", "expired": "取り消し(20本たっても起きない)",
       "cancel_gap": "取り消し(足が60分以上空いた)", "skipped_past_target": "見送り(もう利確の線以上)", "data_end": "データの終わり"}


def small(path, colors=(128, 64, 32, 16, 8)):
    im = Image.open(path).convert("RGB")
    for w in (im.width, int(im.width * .9), int(im.width * .8)):
        j = im if w == im.width else im.resize((w, im.height * w // im.width), Image.LANCZOS)
        for n in colors:
            j.convert("P", palette=Image.ADAPTIVE, colors=n, dither=Image.NONE).save(path, optimize=True)
            if path.stat().st_size <= 300_000:
                return
    raise AssertionError(f"{path.name} が 300KB を超える")


def signals(d):
    s = pd.read_csv(TABLES / "signals.csv", comment="#")
    s = s[s.break_by == "close"].reset_index(drop=True)
    index = pd.Series(np.arange(len(d)), index=d.t)
    s["k"] = index[pd.to_datetime(s.trigger_utc)].values
    s["b"] = s.k - s.bars_break_to_trigger
    return s


def count(d, x):
    s = signals(d)
    rows = []
    for r in s.itertuples():
        for how, _ in HOWS:
            v = confirm(d, x, r.k, r.b, r.side, how)
            v.pop("level_bar")
            rows.append(dict(id=r.id, side=r.side, how=how, trigger_utc=r.trigger_utc, **v))
    t = pd.DataFrame(rows)
    write(t, "confirm_entries.csv")
    days = int((d.t >= pd.Timestamp("2022-09-01")).sum()) / 1440
    out = []
    for how, label in HOWS:
        a = t[t.how == how]
        e = a[a.status == "entered"]
        assert not e.assign(bar=e.j).duplicated(["side", "bar"]).any(), "同じ足で 2 回入っている"
        row = dict(how=label, ready=len(a), entered=len(e), per_day=len(e) / days,
                   cancel_below=int((a.status == "cancel_below").sum()), expired=int((a.status == "expired").sum()),
                   cancel_gap=int((a.status == "cancel_gap").sum()), skipped_past_target=int((a.status == "skipped_past_target").sum()),
                   data_end=int((a.status == "data_end").sum()), no_pivot=int((a["pivot"] == False).sum()) if how == "H" else "",  # noqa: E712
                   wait_median=e.wait.median(), wait_p25=e.wait.quantile(.25), wait_p75=e.wait.quantile(.75))
        ratio = (e.target_pips / e.stop_pips)[e.stop_pips > 1e-6]
        for name, v in (("target", e.target_pips), ("stop", e.stop_pips), ("ratio", ratio), ("spread", e.spread_pips)):
            q = v.quantile([.25, .5, .75])
            row.update({f"{name}_p25": q[.25], f"{name}_median": q[.5], f"{name}_p75": q[.75]})
        row.update(touched=int((e.touched == "○").sum()), stop_le0=int((e.stop_pips <= 1e-6).sum()),
                   spread_ge_stop=int((e.spread_pips >= e.stop_pips - 1e-6).sum()), target_lt_stop=int((e.target_pips < e.stop_pips).sum()))
        out.append(row)
    summary = pd.DataFrame(out)
    write(summary, "confirm_summary.csv")
    print(f"market days(1440本) {days:.2f}")
    print(summary.set_index("how").T.to_string(float_format=lambda v: f"{v:.2f}"))
    # 先読みの点検:決めた足の次の足で切っても同じになるか
    ok = n = 0
    for r in s.iloc[::65].itertuples():
        for how in ("M", "H"):
            full = confirm(d, x, r.k, r.b, r.side, how)
            part = d.iloc[:full["j"] + 2].reset_index(drop=True)
            ok += confirm(part, indicators(part), r.k, r.b, r.side, how) == full
            n += 1
    print("cut same", ok, "/", n)


def candles(ax, d, x, a, z):
    i = np.arange(z - a + 1)
    o, h, l, c = (d[v].values[a:z + 1] for v in "ohlc")
    y = {v: x[v][a:z + 1] for v in ("sma200", "sma20", "u1", "l1", "u2", "l2")}
    ax.fill_between(i, y["l2"], y["u2"], color="#cfe4ff", alpha=.35, lw=0)
    for v, col, w in (("sma200", "orange", 4.5), ("sma20", "red", 2), ("u1", "#00b7d4", 1.3), ("l1", "#00b7d4", 1.3),
                      ("u2", "#0b2c8a", 1.5), ("l2", "#0b2c8a", 1.5)):
        ax.plot(i, y[v], color=col, lw=w, zorder=2)
    col = np.where(c >= o, "#1a9850", "#d73027")
    ax.vlines(i, l, h, colors=col, lw=1.6, zorder=3)
    ax.bar(i, np.maximum(np.abs(c - o), .0008), bottom=np.minimum(o, c), width=.7, color=col, zorder=3)
    return o, h, l, c, y


def limits(d, x, a, z, extra):
    lo = min(d.l.values[a:z + 1].min(), *extra)
    hi = max(d.h.values[a:z + 1].max(), *extra)
    pad = (hi - lo) * .2
    return lo - pad, hi + pad


def axes_text(ax, d, a, n, size=12):
    ticks = list(range(0, n, 10))
    ax.set_xticks(ticks)
    ax.set_xticklabels([(d.t.iat[a + t] + JST).strftime("%H:%M") for t in ticks], fontsize=size)
    ax.tick_params(axis="y", labelsize=size)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.grid(alpha=.25)


def level_line(ax, v, a, n):
    """案 H の「小さな戻り高値」の線。"""
    j0 = max(0, v["level_bar"] - a)
    ax.hlines(v["level"], j0, min(n, v["j"] - a + .5), colors="#e000e0", lw=1.8, ls="-.", zorder=4)
    ax.text(j0, v["level"], "案H の線(小さな高値)" if v["pivot"] else "案H の線(準備の足の高値)", color="#a000a0",
            fontsize=12, va="bottom", ha="left", zorder=6, bbox=dict(fc="white", ec="none", alpha=.7, pad=.5))


def ready_mark(ax, d, k, a, sg):
    tip = d.l.iat[k] if sg > 0 else d.h.iat[k]
    ax.annotate("準備の足", (k - a, tip), xytext=(0, -34 if sg > 0 else 34), textcoords="offset points", ha="center", va="center",
                fontsize=14, arrowprops=dict(arrowstyle="->", lw=1.2), bbox=dict(fc="white", ec="black", pad=2), zorder=9)


def describe(label, v, sg):
    if v["status"] != "entered":
        return [f"{label}:入らない", f"  {WHY[v['status']]}"]
    return [f"{label}:準備の {v['wait']} 本後の足で決めて次の始値",
            f"  入る {v['entry']:.3f}  損切り {v['stop_pips']:.1f} / 利確 {v['target_pips']:+.1f} pips", f"  スプレッド {v['spread_pips']:.1f} pips"]


def draw_cm(d, x, r, picture, name):
    sg = 1 if r.side == "buy" else -1
    vs = {how: confirm(d, x, r.k, r.b, r.side, how) for how, _ in HOWS}
    a = r.k - BEFORE
    last = max(v["j"] + (1 if v["status"] == "entered" else 0) for v in vs.values())
    z = min(len(d) - 1, last + 40)
    n = z - a + 1
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    ax = fig.add_axes([.04, .06, .69, .84])
    candles(ax, d, x, a, z)
    prices = [v[key] for v in vs.values() if v["status"] == "entered" for key in ("entry", "stop", "target")]
    ax.set_ylim(*limits(d, x, a, z, prices))
    ax.set_xlim(-1, n)
    axes_text(ax, d, a, n)
    ready_mark(ax, d, r.k, a, sg)
    level_line(ax, vs["H"], a, n)
    ax.axvspan(last - a + .5, n, color="gray", alpha=.08, lw=0)
    spots = dict(now=.16, M=.46, H=.76)
    for how, label in HOWS:
        v = vs[how]
        marker, color, size = STYLE[how]
        top = sg < 0
        if how != "now" and top is not None:
            pass
        fy = .955 if top else .045
        if v["status"] == "entered":
            e = v["j"] + 1 - a
            ax.plot(e, v["entry"], marker, ms=size, color=color, mec="black", zorder=8 if how == "now" else 7)
            for key, style, col in (("stop", "--", "#8b0000"), ("target", ":", "#006400")):
                ax.hlines(v[key], e - 2, e + 4, colors=col, lw=2.2, ls=style, zorder=5)
                ax.text(e + 4.2, v[key], label.replace("今の形", "今") + ("損" if key == "stop" else "利"), color=col, fontsize=11, va="center", zorder=6)
            ax.annotate(f"{label} 入る {v['entry']:.3f}", (e, v["entry"]), xytext=(spots[how], fy), textcoords="axes fraction",
                        ha="center", va="center", fontsize=15, arrowprops=dict(arrowstyle="->", color=color, lw=1.4),
                        bbox=dict(fc="white", ec=color, lw=2, pad=3), zorder=9)
        else:
            j = v["j"] - a
            ax.plot(j, d.c.iat[v["j"]], "X", ms=13, color=color, mec="black", zorder=8)
            ax.annotate(f"{label}:入らない", (j, d.c.iat[v["j"]]), xytext=(spots[how], fy), textcoords="axes fraction",
                        ha="center", va="center", fontsize=15, arrowprops=dict(arrowstyle="->", color=color, lw=1.4),
                        bbox=dict(fc="white", ec=color, lw=2, pad=3), zorder=9)
    side = "買い" if sg > 0 else "売り"
    fig.text(.008, .955, f"{name}({picture})  見た回の描き直し  {side}  ドル円 1分足  {r.trigger_jst[:16]}(日本時間・準備の足)", fontsize=25)
    fig.text(.008, .915, NOTE + "  /  太いオレンジ=200SMA 赤=20SMA 水色=±1σ 紺=±2σ  ★今の形 ◆案M ●案H ×入らないと決まった足", fontsize=15)
    rows = []
    for how, label in HOWS:
        rows += describe(label, vs[how], sg) + [""]
    rows += ["赤茶の破線=損切り(入る時の線)", "緑の点線=利確(入る時の線)", "灰色=最後に入った後", "案M=20SMA を陽線で越えて確定" if sg > 0 else "案M=20SMA を陰線で割って確定",
             "案H=小さな戻り" + ("高値を終値で越えた" if sg > 0 else "安値を終値で割った"), "", "出る所・勝ち負けは描いていない"]
    for j, text in enumerate(rows):
        fig.text(.74, .875 - .034 * j, text, fontsize=13.5)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)
    small(OUT / f"{name}.png")


def draw_cn(d, x, r, name):
    """左=案M、右=案H。どちらも、その案が決めた足で切る。"""
    sg = 1 if r.side == "buy" else -1
    vs = {how: confirm(d, x, r.k, r.b, r.side, how) for how in ("M", "H")}
    a = r.k - BEFORE
    prices = [v[key] for v in vs.values() if v["status"] == "entered" for key in ("entry", "stop", "target")]
    zmax = max(v["j"] for v in vs.values())
    ylim = limits(d, x, a, zmax, prices)
    width = max(BEFORE + 13, zmax - a + 13)
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    for col, (how, label) in enumerate((("M", "案M"), ("H", "案H"))):
        v = vs[how]
        ax = fig.add_axes([.038 + .5 * col, .17, .455, .71])
        candles(ax, d, x, a, v["j"])
        n = v["j"] - a + 1
        ax.set_ylim(*ylim)
        ax.set_xlim(-1, width)
        axes_text(ax, d, a, n)
        ready_mark(ax, d, r.k, a, sg)
        ax.axvline(n - .5, color="gray", lw=1, ls=":")
        marker, color, size = STYLE[how]
        if how == "H":
            level_line(ax, v, a, n)
        if v["status"] == "entered":
            ax.plot(n, v["entry"], marker, ms=size + 2, color=color, mec="black", zorder=8)
            for key, c2, word in (("stop", "#8b0000", "損切り"), ("target", "#006400", "利確"), ("entry", color, "入る")):
                if key != "entry":
                    ax.hlines(v[key], n - 9, n + 2, colors=c2, lw=2.4, ls="--", zorder=5)
                ax.text(n + 2.3, v[key], f"{word}\n{v[key]:.3f}", color=c2, fontsize=12, va="center", zorder=9,
                        bbox=dict(fc="white", ec=c2, pad=1.5))
        else:
            ax.plot(v["j"] - a, d.c.iat[v["j"]], "X", ms=15, color=color, mec="black", zorder=8)
        title = f"{label}({'20SMA' if how == 'M' else '小さな高値・安値'}) " + ("入る" if v["status"] == "entered" else "入らない")
        ax.set_title(title, fontsize=20, color=color)
        for j, text in enumerate(describe(label, v, sg)):
            fig.text(.038 + .5 * col, .095 - .035 * j, text, fontsize=15)
    side = "買い" if sg > 0 else "売り"
    fig.text(.008, .955, f"{name}  {side}  ドル円 1分足  {r.trigger_jst[:16]}(日本時間・準備の足)  入る前まで", fontsize=25)
    fig.text(.008, .917, NOTE + "  /  太いオレンジ=200SMA 赤=20SMA 水色=±1σ 紺=±2σ  ◆案M ●案H ×入らないと決まった足  左右とも、決めた足で切っている", fontsize=14)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)
    small(OUT / f"{name}.png")


def sheet(names, out):
    w, h = 1600, 900
    im = Image.new("RGB", (w, h * len(names) + 50), "white")
    for n, name in enumerate(names):
        im.paste(Image.open(OUT / f"{name}.png").convert("RGB").resize((w, h), Image.LANCZOS), (0, 50 + h * n))
    fig = plt.figure(figsize=(16, .5), dpi=100)
    fig.text(.005, .25, f"{out}  {NOTE}", fontsize=20)
    fig.canvas.draw()
    im.paste(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()), (0, 0))
    plt.close(fig)
    im.save(OUT / f"{out}.png")
    small(OUT / f"{out}.png")


def cm(d, x):
    s = signals(d).set_index("id", drop=False)
    t = pd.read_csv(TABLES / "count_look48.csv", comment="#")
    six = t[t.reason.isin(["S12", "S12_gap"])].head(6)
    assert list(six.picture) == ["L02", "L04", "L07", "L08", "L12", "L13"]
    for n, row in enumerate(six.itertuples(), 1):
        draw_cm(d, x, s.loc[row.id], row.picture, f"CM{n:02d}")
    for j in range(3):
        sheet([f"CM{2 * j + 1:02d}", f"CM{2 * j + 2:02d}"], f"contact_c_{j + 1:02d}")


def cn(d, x):
    s = signals(d)
    seen = set()
    for f in TABLES.glob("look_set*.csv"):
        if f.name != "look_set_c.csv":
            seen |= set(pd.read_csv(f, comment="#").id)
    pool = s[(s.overlaps_prev == "×") & ~s.id.isin(seen)].reset_index(drop=True)
    step = len(pool) // 12
    table = []
    for n in range(12):
        r = pool.iloc[step // 2 + n * step]
        name = f"CN{n + 1:02d}"
        draw_cn(d, x, r, name)
        table.append(dict(picture=name, id=r.id, side=r.side, trigger_utc=r.trigger_utc, trigger_jst=r.trigger_jst,
                          N=step, offset=step // 2, pool=len(pool), seen_excluded=len(seen)))
    write(pd.DataFrame(table), "look_set_c.csv")
    for j in range(6):
        sheet([f"CN{2 * j + 1:02d}", f"CN{2 * j + 2:02d}"], f"contact_c_{j + 4:02d}")
    print("N", step, "offset", step // 2, "pool", len(pool), "seen", len(seen))


if __name__ == "__main__":
    d = load()
    x = indicators(d)
    dict(count=count, cm=cm, cn=cn)[sys.argv[1]](d, x)
