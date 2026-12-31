"""ボリンジャーの実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 51 回:近い損切り(元の半分)で入った後、どこで勢いがなくなるか、簡単な「降りる決まり」ならどこで出るか。
回ごとの表と絵だけを作る。合計・平均・勝率は計算しない。
  python -B research_pdca/bb_playbook/code/r51_exits.py"""
import glob
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
ROOT = CODE.parents[2]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(ROOT / "scripts"))
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
from r30_pics import bars                                                    # noqa: E402

plt, Image = D.plt, D.Image
B = ROOT / "research_pdca" / "bb_playbook" / "tables"
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r51"
H, M = pd.Timedelta(hours=1), pd.Timedelta(minutes=1)
RULES = ("base", "be1", "tr1", "ma5", "ma60", "band60")
RULE = ("# experiment only / not traded / AI-assumed. Scenes: r33_late+r35_late, alive, valid_A, rr_A>=2, first N per "
        "row, stop_pips_A>=40. Attempts as check_r49 sim(touch,3): attempt 1 at late_utc at e=late_price; after a base "
        "stop-out re-enter at e when a later 1m bar trades back to e (max 3). stop=e-sg*0.5*stop_pips_A/100; "
        "target=e+sg*target_pips_A/100; life end=signal_utc+10 days (close of last 1m bar). BUY checked on Bid, SELL on "
        "Ask. In each 1m bar: stop first, then target, then MA/band exit at that bar's close. R=|in-stop|. "
        "be1: after +1R (1m high/low) stop=in_price; tr1: after +1R stop=best-1R, never loosened; both changes apply "
        "from the next 1m bar. ma5/ma60: after +1R (same bar counts), close of first completed 5m/60m clock bar closing "
        "on losing side of its 20-bar SMA. band60: close of first completed 60m bar closing beyond 20,2sd band (ddof=0) "
        "on winning side (no +1R needed). mf_pips = best favourable move before base exit (stop bar excluded; capped at "
        "target). Prices only, no costs. Data before 2024-02-01. Times UTC (1m bar open).\n")


def load():
    m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz")))])
    m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    return m1[m1.t < "2024-02-01"].sort_values("t").set_index("t")


def frames(m1):
    """side ごとの 5 分足・60 分足と、1 分足の位置にそろえた「足が閉じた所で決まりに当たる」旗。"""
    out = {}
    for sg, s in ((1, "Bid"), (-1, "Ask")):
        x = m1[[s + c for c in ("Open", "High", "Low", "Close")]].set_axis(["bo", "bh", "bl", "bc"], axis=1)
        o = dict(m1=x)
        for n in (5, 60):
            b = bars(x, n).copy()
            r = b.bc.rolling(20)
            b["mid"], sd = r.mean(), r.std(ddof=0)
            b["up"], b["dn"] = b.mid + 2 * sd, b.mid - 2 * sd
            key = x.index.floor(f"{n}min")
            last = np.r_[key[1:] != key[:-1], False]          # その足の最後の 1 分足
            j = b.index.get_indexer(key)
            assert (j >= 0).all()
            c, mid = b.bc.to_numpy()[j], b.mid.to_numpy()[j]
            o[f"ma{n}"] = last & ((c - mid) * sg < 0)
            if n == 60:
                edge = b["up" if sg > 0 else "dn"].to_numpy()[j]
                o["band60"] = last & ((c - edge) * sg > 0)
            o[f"b{n}"] = b
        out[sg] = o
    return out


def walk(rule, hi, lo, cl, flag, i, i1, sg, ent, stop, tgt, R):
    """1 回の入り(1 分足 i)を 1 つの決まりで出るまで追う。-> (出た位置, 値段, 理由)"""
    cur, why, best, armed = stop, "stop", ent, False
    for j in range(i, i1):
        worst, fav = (lo[j], hi[j]) if sg > 0 else (hi[j], lo[j])
        if (worst - cur) * sg <= 0:
            return j, cur, why
        if (fav - tgt) * sg >= 0:
            return j, tgt, "target"
        if (fav - best) * sg > 0:
            best = fav
        armed = armed or (best - ent) * sg >= R - 1e-9
        if flag is not None and (armed or rule == "band60") and flag[j]:
            return j, cl[j], rule
        if armed and rule == "be1":
            cur, why = ent, "be_stop"
        if armed and rule == "tr1":
            new = best - sg * R
            if (new - cur) * sg > 0:
                cur, why = new, "trail_stop"
    return i1 - 1, cl[i1 - 1], "life_end"


def scenes():
    d = pd.concat([pd.read_csv(B / "r33_late.csv", comment="#"), pd.read_csv(B / "r35_late.csv", comment="#")])
    d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].copy()
    d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1)
    d["t"] = pd.to_datetime(d.late_utc)
    f1 = d.sort_values(["row", "N"]).groupby("row").head(1)
    f1 = f1[f1.stop_pips_A >= 40]
    assert len(f1) == 74
    return f1


def table(fr):
    rows = []
    for q in scenes().itertuples():
        sg, e = q.sg, q.late_price
        x = fr[sg]["m1"]
        T = x.index
        hi, lo, cl = x.bh.to_numpy(), x.bl.to_numpy(), x.bc.to_numpy()
        stop = e - sg * .5 * q.stop_pips_A / 100
        tgt = e + sg * q.target_pips_A / 100
        R = abs(e - stop)
        i = T.searchsorted(q.t)
        i1 = T.searchsorted(pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10))
        for k in (1, 2, 3):
            row = dict(row=q.row, N=q.N, side=q.side, attempt=k, in_utc=T[i], in_price=e, stop_price=round(stop, 6),
                       target_price=round(tgt, 6), R_pips=round(R * 100, 2))
            res = {}
            for rule in RULES:
                j, price, why = walk(rule, hi, lo, cl, fr[sg].get(rule), i, i1, sg, e, stop, tgt, R)
                res[rule] = (j, why)
                row.update({f"out_utc_{rule}": T[j], f"out_price_{rule}": round(float(price), 6), f"reason_{rule}": why})
            j, why = res["base"]
            end = j + 1 if why == "life_end" else j
            fav = ((hi if sg > 0 else lo)[i:end] - e) * sg
            mf, at = 0.0, i
            if len(fav) and fav.max() > 0:
                mf, at = fav.max(), i + int(fav.argmax())
            if why == "target":
                mf, at = (tgt - e) * sg, j
            row.update(mf_pips=round(float(mf * 100), 2), mf_utc=T[at])
            rows.append(row)
            if why != "stop" or k == 3:
                break
            back = np.flatnonzero(((hi if sg > 0 else lo)[j + 1:i1] - e) * sg >= 0)
            if not len(back):
                break
            i = j + 1 + back[0]
    return pd.DataFrame(rows)


MARK = dict(base=("X", "#ff00ff", 13), be1=("s", "#ff8c00", 9), tr1=("D", "#00b0d0", 9),
            ma5=("o", "#8a2be2", 10), ma60=("P", "#8b4513", 11), band60=("*", "#ffd700", 15))


def panel(ax, f, a, sg, step, title):
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    ax.plot(x, f.up.values, color="#3060c0", lw=.9)
    ax.plot(x, f.dn.values, color="#3060c0", lw=.9)
    ax.plot(x, f.mid.values, color="#e08000", lw=1.0)
    e, R = a.in_price, abs(a.in_price - a.stop_price)
    levels = [(e, "black", "-", 1.3, picture_gate.entry_label(sg, e, a.stop_price, a.target_price)),
              (a.stop_price, "#d00000", "--", 1.3, f"損切り {a.R_pips:.1f} p"),
              (e + sg * R, "grey", ":", 1.2, "+1R"), (e + sg * 2 * R, "grey", ":", 1.2, "+2R")]
    prices = [getattr(a, f"out_price_{r}") for r in RULES]
    lo = min([f.bl.min(), f.dn.min()] + [v[0] for v in levels])
    hi = max([f.bh.max(), f.up.max()] + [v[0] for v in levels])
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    tp = f"利確 {(a.target_price - e) * sg * 100:.1f} p"
    if lo < a.target_price < hi:
        levels.append((a.target_price, "#008a2e", "--", 1.3, tp))
    else:
        ax.text(.005, .97 if sg > 0 else .03, f"{tp}({a.target_price:.3f})は図の外", color="#008a2e",
                transform=ax.transAxes, fontsize=10, va="top" if sg > 0 else "bottom",
                bbox=dict(facecolor="white", edgecolor="#008a2e", pad=2))
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n * 1.1)
    for val, color, style, width, text in levels:
        ax.axhline(val, color=color, ls=style, lw=width, zorder=2)
        ax.text(n * 1.006, val, text, color=color, fontsize=9, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    at = lambda ts: max(f.index.searchsorted(ts, side="right") - 1, 0)
    ax.axvline(at(a.in_utc), color="black", ls=":", lw=1, zorder=2)
    ax.plot(at(a.in_utc), e, marker="^" if sg > 0 else "v", ms=10, color="#0050d0", mec="black", ls="", zorder=8,
            label="入る")
    stack = {}
    for r, price in zip(RULES, prices):
        ts = getattr(a, f"out_utc_{r}")
        mk, color, ms = MARK[r]
        inside = ts < f.index[-1] + step
        label = f"{r} {getattr(a, 'reason_' + r)} {(price - e) * sg * 100:+.1f}p {ts:%m-%d %H:%M}"
        if not inside:
            ax.plot([], [], marker=mk, ms=ms, color=color, mec="black", ls="", label=label + "(図の外)")
            continue
        xx = at(ts)
        ax.plot(xx, price, marker=mk, ms=ms, color=color, mec="black", ls="", zorder=9 + len(stack) * .01, label=label)
        key = (xx // max(n // 40, 1), round((price - lo) / (hi - lo) * 25))  # 重なる名札はずらす
        lv = stack.get(key, 0)
        stack[key] = lv + 1
        ax.annotate(r, (xx, price), textcoords="offset points", xytext=(7, 7 + 11 * lv), fontsize=9, color="black",
                    zorder=11, bbox=dict(facecolor="white", edgecolor=color, pad=.8),
                    arrowprops=dict(arrowstyle="-", color=color, lw=.7))
    ax.legend(loc="upper left", bbox_to_anchor=(1.005, 1.0), fontsize=8.5)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def draw(name, a, fr):
    sg = 1 if a.side.upper() == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    b60, b5 = fr[sg]["b60"], fr[sg]["b5"]
    h = b60.iloc[max(b60.index.searchsorted(a.in_utc.floor("60min")) - 48, 0):]  # 週末を除いた 48 本前から
    h = h[h.index <= min(a.out_utc_base + 6 * H, a.in_utc + 120 * H)]
    five = b5[(b5.index >= (a.in_utc - 3 * H).floor("5min")) &
              (b5.index <= min(a.out_utc_base + 3 * H, a.in_utc + 36 * H))]
    fig = plt.figure(figsize=(16, 12), dpi=100)
    fig.text(.05, .98, f"{name}  {a.side.upper()}  {a.attempt} 回目  R(損切り){a.R_pips:.1f} pips / "
                       f"利確 {(a.target_price - a.in_price) * sg * 100:.1f} pips", fontsize=15, va="center")
    fig.text(.05, .955, f"{picture_gate.headline(sg, a.in_price, a.stop_price, a.target_price)}   "
                        f"実験 / 売買未使用  時刻は UTC  価格は {s}  青線=ボリンジャー 2σ、橙=中心線", fontsize=11, va="center")
    a1, a2 = (fig.add_axes([.05, y, .755, .39]) for y in (.53, .045))
    panel(a1, h, a, sg, H, f"60分足 {s}(入る 48 本前 〜)")
    panel(a2, five, a, sg, 5 * M, f"5分足 {s}(入る 3 時間前 〜)")
    path = DOC / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        if path.stat().st_size <= 300_000:
            break
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
    assert path.stat().st_size <= 300_000, (name, path.stat().st_size)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    fr = frames(load())
    t = table(fr)
    with open(B / "r51_exits.csv", "w", encoding="utf-8") as fh:
        fh.write(RULE)
        t.to_csv(fh, index=False)
    pool = t[t.mf_pips >= t.R_pips - 1e-6].reset_index(drop=True)
    pick = np.random.RandomState(51).choice(len(pool), min(36, len(pool)), replace=False)
    key = []
    for n, i in enumerate(pick, 1):
        a = next(pool.iloc[[i]].itertuples())
        draw(f"E{n:02d}", a, fr)
        key.append(dict(name=f"E{n:02d}", row=a.row, N=a.N, attempt=a.attempt))
    pd.DataFrame(key).to_csv(B / "r51_key.csv", index=False)
    print("attempts", len(t), "mf>=R", len(pool), "pictures", len(key))


if __name__ == "__main__":
    main()
