"""実験。観測専用 / READY通知不可 / 売買未使用。v6o の絵(入った型の回から時刻順の等間隔で6枚)。返しの1分足と入る値段まで。入った後は描かない。
python -B draw_o.py sheets  /  contact"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6o                                                   # noqa: E402
from v6o import v6, v6i, v6h, np, pd                         # noqa: E402
import draw_m as dm                                          # noqa: E402
from PIL import Image                                        # noqa: E402

plt, db, dc, candles = dm.plt, dm.db, dm.dc, dm.dk.di.candles
TFJ = dict(M5="5分足", M15="15分足")


def pick():
    E = db.csv("entries_o_new").sort_values("time_utc").reset_index(drop=True)
    return E if len(E) <= 6 else E.iloc[[int((i + .5) * len(E) / 6) for i in range(6)]]


def ticks(ax, times, n, fmt="%m/%d %H:%M"):
    t = list(range(0, len(times), max(1, len(times) // n)))
    ax.set_xticks(t); ax.set_xticklabels([format(pd.Timestamp(times[i]) + v6.JST, fmt) for i in t], fontsize=12)


def mark(ax, x, y, text, xy, col):
    ax.plot(x, y, "o", ms=17, mfc="none", mec=col, mew=2.6, zorder=12)
    ax.annotate(text, (x, y), xytext=xy, textcoords="offset points", ha="center", fontsize=14, color=col, zorder=13,
                arrowprops=dict(arrowstyle="->", color=col), bbox=dict(fc="white", ec=col, alpha=.92, pad=.3))


def sheet(c, row):
    sg = int(row["sg"]); d = c.d; size = row["size"]; ptf = v6i.PTF[size]
    x = next(x for x in v6i.breaks(c, int(row["k0"]), int(row["k0"]) + 1, ptf) if x["sg"] == sg and x["ln"][0] == row["line_a"])
    x["size"] = size
    end = len(d.end["M5"]); b, why, _ = v6o.confirm(c, x, end)
    f = v6o.follow(c, x, b, len(d.t)); assert b == row["break_bar"] and f["trig"] + 1 == row["km"], (row["name"], why, f)
    k = int(row["k"]); e, st, tp = float(row["entry"]), float(row["stop"]), float(row["tp1"])
    E5 = d.end["M5"]; det = x["det"]; up = sg > 0
    fig = plt.figure(figsize=(20, 15.5))
    fig.text(.03, .975, f"{row['name']}  {'大きい波' if size == 'BIG' else '小さい波'}・{'買い' if up else '売り'}・線を抜けて戻って返した  {row['time_jst']}(日本時間)  "
                        "実験。観測専用 / READY通知不可 / 売買未使用", fontsize=20)
    xs = " ".join(sorted(a[4:] for a in row if str(a).startswith("ans_") and row[a] == "×"))
    fig.text(.03, .952, f"入る {e:.3f} / 線から {row['chase']}pips / 損切り {st:.3f} = {row['stop_pips']}pips(スプレッド {row['spread_pips']}) / "
                        f"利確1 {tp:.3f} = {row['t_pips']}pips({row['tp1_name']}) = {row['rr']}倍 / 止める条件 5pips・K03・K05・K06・K56 は全部○", fontsize=14)
    fig.text(.03, .933, f"記録だけ(止めない)で×の項目: {xs}    絵は返しの1分足と入る値段まで(後は描いていない)。所有者は未確認。", fontsize=12)
    # 上: 5分足
    ax = fig.add_axes([.05, .555, .85, .345])
    z = b + 2; j0 = max(0, min(v6h.m5_of_m15(c, det["first"]) if ptf == "M15" else det["first"], b - 80) - 5); j0 = max(j0, b - 420)
    o, h, l, cl = (a_[j0:z] for a_ in (d.o, d.h, d.l, d.c))
    candles(ax, o, h, l, cl)
    for ln, col, lw in ((x["ln"], db.PUR, 2.4), ((det["D"] if x["ln"] == det["U"] else det["U"]), dc.BLUE, 1.6)):
        pts = [(i - j0, v6h.at(ln, c.n_at(ptf, E5[i - 1]))) for i in range(j0, z + 4) if c.n_at(ptf, E5[i - 1]) >= ln[0]]
        ax.plot(*zip(*pts), color=col, lw=lw)
    ax.axvspan(b - j0 - .5, b - j0 + .5, color="#ff9800", alpha=.4); ax.axvspan(b - j0 + .5, b - j0 + 1.5, color=dc.BLUE, alpha=.25)
    lv = float(d.c[b])
    ax.annotate("抜けの足(橙)と次の足(青)", (b - j0, lv), xytext=(-170, -75 if up else 65), textcoords="offset points", ha="center", fontsize=14, color="#e65100",
                arrowprops=dict(arrowstyle="->", color="#e65100"), bbox=dict(fc="white", ec="#e65100", alpha=.92, pad=.3), zorder=13)
    ax.set_xlim(-2, z - j0 + 6); ticks(ax, E5[j0:z] - np.timedelta64(5, "m"), 10)
    R = h.max() - l.min(); ax.set_ylim(l.min() - .1 * R, h.max() + .1 * R)
    ax.set_title(f"5分足(型は{TFJ[ptf]}。紫=抜けた斜め線、青=反対の線)。次の足まで", fontsize=15, loc="left")
    # 下: 1分足
    ax = fig.add_axes([.05, .055, .85, .43])
    m = d.m; key = "Bid"; a = max(0, f["m0"] - 15); zz = f["trig"] + 1
    o, h, l, cl = (m[key + n][a:zz] for n in ("Open", "High", "Low", "Close"))
    candles(ax, o, h, l, cl)
    xx = list(range(a, zz + 3))
    ax.plot([i - a for i in xx], [sg * v6o.line_at(c, x, int(np.searchsorted(E5, d.t[min(i, len(d.t) - 1)], "right"))) for i in xx], color=db.PUR, lw=2.4, label="線")
    ax.axvline(f["m0"] - a - .5, color="#e65100", ls="--", lw=1.6)
    ax.text(f["m0"] - a, .985, " 抜けの確認(次の足が閉じた)", transform=ax.get_xaxis_transform(), color="#e65100", fontsize=13, va="top")
    low_px = float(l[f["low"] - a] if up else h[f["low"] - a]); tt = float(l[f["touch"] - a] if up else h[f["touch"] - a])
    hi_px = float(h[f["hi"] - a] if up else l[f["hi"] - a])
    mark(ax, f["touch"] - a, tt, "線に触れた", (-60, -62 if up else 52), db.PUR)
    mark(ax, f["hi"] - a, hi_px, f"越える{'山' if up else '谷'}" + ("" if f["kind"] == "小さな山" else "(戻りの端の足)"), (-30, 48 if up else -60), dc.BLUE)
    ax.hlines(hi_px, f["hi"] - a, zz - a - .5, color=dc.BLUE, lw=1.6)
    mark(ax, f["low"] - a, low_px, "戻りの一番" + ("安い所" if up else "高い所"), (55, -48 if up else 40), dc.RED)
    ax.plot(zz - a, e, "*", ms=24, color="black", zorder=14)
    ax.text(zz - a + 1.2, e, f"★入る {e:.3f}\n(次の1分足の始値)", fontsize=14, va="bottom" if up else "top", clip_on=False)
    ax.axhline(st, color=dc.RED, lw=2); ax.text(zz - a + 1.2, st, f"損切り {st:.3f}\n{row['stop_pips']}pips", color=dc.RED, fontsize=14, va="center", clip_on=False)
    ax.set_xlim(-1, zz - a + max(4, (zz - a) // 9))
    lo_, hi_ = min(l.min(), st, e), max(h.max(), st, e); R = hi_ - lo_; lo_, hi_ = lo_ - .2 * R, hi_ + .2 * R; ax.set_ylim(lo_, hi_)
    if lo_ < tp < hi_:
        ax.axhline(tp, color=dm.dl.TP1, ls="-.", lw=2); ax.text(1, tp, f"利確1 {tp:.3f}", color=dm.dl.TP1, fontsize=14, va="bottom")
    else:
        ax.text(.995, .97 if up else .03, f"{'↑' if up else '↓'} 利確1 {tp:.3f} = {row['t_pips']}pips(図の外)", transform=ax.transAxes, ha="right",
                va="top" if up else "bottom", color=dm.dl.TP1, fontsize=14)
    ticks(ax, d.t[a:zz], 10, "%H:%M")
    ax.set_title("1分足(Bid)。確認の15分前から返しの足まで。★は次の1分足の始値", fontsize=15, loc="left")
    fig.savefig(dc.OUT / f"{row['name']}.png", dpi=80); plt.close(fig)


if __name__ == "__main__":
    S = pick(); names = list(S.name)
    if sys.argv[1] == "sheets":
        m1, c = v6.load_all()
        for row in S.to_dict("records"):
            sheet(c, row); print(row["name"], flush=True)
    else:
        pal = dm.palette()
        for n in range(0, len(names), 2):
            ims = [Image.open(dc.OUT / f"{nm}.png").convert("RGB") for nm in names[n:n + 2]]
            page = Image.new("RGB", (ims[0].width, sum(i.height for i in ims) + 12), "black"); y = 0
            for im in ims: page.paste(im, (0, y)); y += im.height + 12
            out = dc.OUT / f"contact_p_{n // 2 + 1:02d}.png"
            for w in (1600, 1500, 1400, 1300, 1200):
                small = page.resize((w, round(page.height * w / page.width)), Image.LANCZOS).quantize(palette=pal, dither=Image.Dither.NONE)
                small.save(out, optimize=True)
                if out.stat().st_size <= 300_000: break
            print(out.name, small.size, out.stat().st_size)
