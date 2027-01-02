"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 18 回:(1) r17_follow と同じ決まりのまま期間だけ 2022-02-11〜2024-01-31 に広げた表。
          (2) 半年の表の付いて行く回で最初の入りが損切りに掛かった回の、入り直しの表と絵。勝ち負け・pips の合計は計算しない。
入り直しは AI の仮の形(所有者の言葉「勢いを確かめたら再度入っていい」):
  損切りに掛かった後 60 分以内に、5 分足の終値(入る値と同じ側。買いはアスク、売りはビッド)が最初の入る値を入る向きへ越えた最初の足の終値。
  損切り=掛かった 1 分足からその足の終わりまでの端の 0.5 pips 外(買いはビッドの安値、売りはアスクの高値)。利確は最初と同じ a・b・c。
「最初の入りが損切りに掛かった」=r17_follow.leave と同じ見方(6 時間以内に、利確 b より先に損切り。同じ足なら損切り。穴の前で閉じる)。
  python -B r18_follow2y.py years | reentry | draw 開始 終了 | after 開始 終了"""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r17_follow as r17                                                     # noqa: E402
from signals import DATA, TABLES, JST, PIP, write, np, pd                    # noqa: E402

LONG_WARM, LONG_START, LONG_END = pd.Timestamp("2022-01-01"), pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
M5, H, BUF, yn, picture_gate = r17.M5, r17.H, r17.BUF, r17.yn, r17.picture_gate
COLS = dict(BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc", AskOpen="ao", AskHigh="ah", AskLow="al", AskClose="ac")


def read_long():
    """2022〜2024 の 1 分足。LONG_END 以降の行は読んだ直後に捨てる。"""
    parts = []
    for y in (2022, 2023, 2024):
        d = pd.read_csv(DATA / f"USDJPY_m1_{y}.csv.gz")
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= LONG_WARM) & (d.t < LONG_END)])
    d = pd.concat(parts).sort_values("t").reset_index(drop=True).rename(columns=COLS)
    assert not d.t.duplicated().any() and d.t.max() < LONG_END
    return d


# ---------------------------------------------------------------- (1) 2 年分の表

def years():
    d = read_long()
    got = {}
    # r17_follow.table はそのまま使う。読む期間と書き先だけ差し替える(既存の表は書き換えない)。
    r17.load = lambda: d.rename(columns=dict(bo="o", bh="h", bl="l", bc="c"))[["t", "o", "h", "l", "c", "ao"]]
    r17.exits.load_m1 = lambda: {n: d[n].values for n in ["t", *COLS.values()]}
    r17.START, r17.END = LONG_START, LONG_END
    r17.write = lambda df, name: got.__setitem__(name, df)
    r17.table()
    out = got["r17_entries.csv"]
    write(out, "r18_entries_2y.csv")

    new = pd.read_csv(TABLES / "r18_entries_2y.csv", comment="#")
    old = pd.read_csv(TABLES / "r17_entries.csv", comment="#")
    part = new[(new.entry_utc >= "2022-09-01") & (new.entry_utc < "2023-03-01")]
    m = old.merge(part, on=["side", "signal_utc"], how="outer", suffixes=("_old", "_new"), indicator=True)
    both = m[m._merge == "both"]
    cols = [c for c in old.columns if c not in ("row", "side", "signal_utc", "k", "low_i", "start_i")]
    diff = pd.DataFrame({c: ~((both[c + "_old"] == both[c + "_new"]) | (np.abs(pd.to_numeric(both[c + "_old"], errors="coerce") -
                                                                          pd.to_numeric(both[c + "_new"], errors="coerce")) < 2e-6))
                         for c in cols})
    print("半年の行 r17", len(old), "r18 の同じ期間", len(part), "r17 だけ", int((m._merge == "left_only").sum()),
          "r18 だけ", int((m._merge == "right_only").sum()), "両方にあって違う行", int(diff.any(axis=1).sum()),
          {c: int(v) for c, v in diff.sum().items() if v})
    print(m[m._merge != "both"][["side", "signal_utc", "_merge"]].to_string(index=False))
    print(both[diff.any(axis=1).values][["side", "signal_utc"]].head(10).to_string(index=False))
    w = new[new.with_trend == "○"]
    print("年ごと 全部", new.entry_utc.str[:4].value_counts().sort_index().to_dict())
    print("年ごと with_trend", w.entry_utc.str[:4].value_counts().sort_index().to_dict(), "計", len(w))
    print("年ごと with_trend で b 2倍以上", w[w.ok2x_b == "○"].entry_utc.str[:4].value_counts().sort_index().to_dict(), "計", int((w.ok2x_b == "○").sum()))
    print("after_gap with_trend", int((w.after_gap == "○").sum()), "最初", new.entry_utc.min(), "最後", new.entry_utc.max())


# ---------------------------------------------------------------- (2) 入り直し(半年)

def old_entries():
    return pd.read_csv(TABLES / "r17_entries.csv", comment="#", parse_dates=["signal_utc", "entry_utc"])


def stop_hit(full, it, sg):
    """最初の入りが損切りに掛かった 1 分足の時刻。掛からなければ None。利確 b が後ろの回は利確なしで見る。"""
    z = SimpleNamespace(entry_utc=it.entry_utc, stop=it.stop, target_b=it.target_b if it.pips_b > 0 else sg * np.inf)
    mark = r17.leave(full, z, sg)
    return pd.Timestamp(mark[0]) if mark is not None and sg * (mark[1] - it.stop) <= 1e-9 else None


def reentry():
    b, h, x, y, j, jc, v, ask, full = r17.prepare()
    a_, c_, n_ = r17.r14.params()
    env = r17.r14.classify(r17.r14.measures(h, y), a_, c_, n_)
    e = old_entries()
    e = e[e.with_trend == "○"]
    bt, t = b.t.values, full["t"]
    rows, bid_only = [], 0
    for it in e.itertuples():
        sg = 1 if it.side == "buy" else -1
        hit = stop_hit(full, it, sg)
        if hit is None:
            continue
        rec = dict(row=it.row, side=it.side, entry_utc=it.entry_utc, entry=it.entry, stop=it.stop, stop_pips=it.stop_pips,
                   stop_hit_utc=hit, reentered="×")
        close = ask.ac.values if sg > 0 else b.c.values
        first = int(np.searchsorted(bt, np.datetime64(hit.floor("5min"))))
        for k in range(first, len(b)):
            done = b.t.iat[k] + M5
            if done - hit > H:
                break
            if not sg * (close[k] - it.entry) > 1e-9:
                continue
            i0, i1 = np.searchsorted(t, np.datetime64(hit)), np.searchsorted(t, np.datetime64(done))
            edge = full["bl"][i0:i1].min() if sg > 0 else full["ah"][i0:i1].max()
            entry, stop = close[k], edge - sg * BUF
            more = {}
            for name in "abc":
                target = getattr(it, "target_" + name)
                ok, risk, gain, rr = picture_gate.check(sg, entry, stop, target)
                more.update({f"target_{name}": target, f"re_pips_{name}": gain, f"re_rr_{name}": rr})
                if name == "b":
                    more["ok2x_b"] = yn(ok)
            rec.update(reentered="○", re_signal_utc=b.t.iat[k], re_entry_utc=done, re_entry_jst=done + JST, re_entry=entry,
                       re_stop=stop, re_stop_pips=risk, **more, still_trend=yn(env[int(jc[k])] == ("up" if sg > 0 else "down")),
                       mins_stop_to_reentry=int((done - hit) / pd.Timedelta(minutes=1)),
                       edge_beyond_first_stop_pips=round(sg * (it.stop - edge) / PIP, 1), re_k=k)
            bid_only += int(not sg * (b.c.iat[k] - it.entry) > 1e-9)
            break
        rows.append(rec)
    out = pd.DataFrame(rows)
    out["re_k"] = out.re_k.astype("Int64")
    out["mins_stop_to_reentry"] = out.mins_stop_to_reentry.astype("Int64")
    write(out, "r18_reentry.csv")

    r = out[out.reentered == "○"]
    pool = r[r.ok2x_b == "○"].sort_values("re_entry_utc")
    got = pool.iloc[[int(len(pool) / 48 + i * len(pool) / 24) for i in range(24)]] if len(pool) > 24 else pool
    write(pd.DataFrame(dict(picture=[f"G{i + 1:02d}" for i in range(len(got))], row=got.row.values)), "r18_pics.csv")
    print("with_trend", len(e), "損切りに掛かった", len(out), "入り直し", len(r), "b 2倍以上", len(pool), "2倍未満", len(r) - len(pool),
          "b が後ろ", int((r.re_pips_b <= 0).sum()))
    print("真ん中 re_stop", r.re_stop_pips.median(), "re_pips_b", r.re_pips_b.median(), "分", r.mins_stop_to_reentry.median(),
          "端が最初の損切りを越えた", r.edge_beyond_first_stop_pips.median(), "最小", r.edge_beyond_first_stop_pips.min(),
          "最大", r.edge_beyond_first_stop_pips.max())
    print("流れがまだ同じ", int((r.still_trend == "○").sum()), "チャートの終値(ビッド)では越えていない買い", bid_only,
          "絵", len(got), got.side.value_counts().to_dict())


# ---------------------------------------------------------------- 絵

def draw(lo, hi, after=False):
    import draw as D
    plt, Image = D.plt, D.Image
    out = r17.DOCS / ("r18_after" if after else "r18")
    out.mkdir(parents=True, exist_ok=True)
    b, h, x, y, j, jc, v, _, full = r17.prepare()
    t = pd.read_csv(TABLES / "r18_reentry.csv", comment="#", parse_dates=["entry_utc", "stop_hit_utc", "re_entry_utc"])
    t = pd.read_csv(TABLES / "r18_pics.csv", comment="#").merge(t, on="row")
    first = old_entries().set_index("row")
    bar = lambda frame, when: int(np.searchsorted(frame.t.values, np.datetime64(when), side="right")) - 1
    for it in t.iloc[lo:hi].itertuples():
        sg, k2, k1 = 1 if it.side == "buy" else -1, int(it.re_k), int(first.k[it.row])
        jj = int(j[k2])
        z2 = SimpleNamespace(entry=it.re_entry, stop=it.re_stop, target_a=it.target_a, target_b=it.target_b, target_c=it.target_c,
                             entry_utc=it.re_entry_utc)
        head = (f"{it.picture}  {it.side.upper()} (re-entry)  stop {it.re_stop_pips:.1f}p   a {it.re_pips_a:.1f}p x{it.re_rr_a:.1f}   "
                f"b {it.re_pips_b:.1f}p x{it.re_rr_b:.1f}   c {it.re_pips_c:.1f}p x{it.re_rr_c:.1f}")
        if not picture_gate.check(sg, it.re_entry, it.re_stop, it.target_b)[0]:
            head = "SKIP(<2x)  " + head
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .975, head, fontsize=14, va="center")
        note = "experiment only / no trading.  " + ("AFTER: up to 6h, exit at target b / stop, black x = exit" if after else "drawn only up to the re-entry bar")
        fig.text(.05, .952, note + f"   H1 trend still same={'yes' if it.still_trend == '○' else 'no'}   {it.mins_stop_to_reentry:.0f} min after stop",
                 fontsize=10, color="#8b0000", va="center")
        fig.text(.05, .931, f"gray triangle + gray dashed line = first entry {it.entry:.3f}   gray x = first stop hit {it.stop:.3f}   "
                 "gold triangle = re-entry   red dotted = re-entry stop", fontsize=10, color="#444444", va="center")
        top = fig.add_axes([.05, .53, .93, .36])
        low = fig.add_axes([.05, .06, .93, .40])
        mark = r17.leave(full, z2, sg) if after else None
        end = it.re_entry_utc + 6 * H
        h0 = jj - 58
        if not after:                                                          # jj = 今の時間より前の最後の 60 分足。今の時間の足は作りかけ
            part = np.flatnonzero(j[:k2 + 1] == jj)
            forming = (b.o.values[part[0]], b.h.values[part].max(), b.l.values[part].min(), b.c.values[k2])
            ohlc = [np.r_[h[n].values[h0:jj + 1], f] for n, f in zip("ohlc", forming)]
            lines = {n: np.r_[y[n][h0:jj + 1], v[n][k2]] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
            now = 59
        else:
            last = bar(h, end - pd.Timedelta(seconds=1))
            ohlc = [h[n].values[h0:last + 1] for n in "ohlc"]
            lines = {n: y[n][h0:last + 1] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
            now = bar(h, it.re_entry_utc - M5) - h0
        r17.panel(D, top, lines, ohlc, now + 1.1, z2, sg, max(60, len(ohlc[0])))
        top.set_xlim(-1, top.get_xlim()[1] + .05 * max(60, len(ohlc[0])))   # 札が枠に掛からないように
        s = k1 - 35
        z = k2 + 1 if not after else int(np.searchsorted(b.t.values, np.datetime64(end)))
        ohlc5 = [b[n].values[s:z] for n in "ohlc"]
        lines5 = {n: x[n][s:z] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        r17.panel(D, low, lines5, ohlc5, k2 - s + .6, z2, sg, max(37, z - s))
        hit_price = it.stop
        h_first = min(bar(h, it.entry_utc - M5) - h0, now)
        h_hit = min(bar(h, it.stop_hit_utc) - h0, now)
        for ax, q_first, q_hit, q_re, ms in ((top, h_first, h_hit, now + 1.1, 8), (low, k1 - s + .6, bar(b, it.stop_hit_utc) - s, k2 - s + .6, 11)):
            ax.plot(q_first, it.entry, "^" if sg > 0 else "v", ms=ms, color="#9e9e9e", mec="black", zorder=7)
            ax.plot(q_hit, hit_price, "X", ms=ms, color="#9e9e9e", mec="black", zorder=7)        # 入り直しの▲▼(zorder 8)が上
            ax.hlines(it.entry, q_first, q_re, colors="#757575", lw=1.1, ls="--", zorder=5)
        top.set_title("H1 (60 bars%s)  solid=+-2 sigma  dashed=+-1  dotted=+-3  pink=mid" % (", last = forming" if not after else " + after"), fontsize=11)
        ticks = [0, 12, 24, 36, 48, 59]
        top.set_xticks(ticks, [f"{h.t.iat[h0 + q] + JST:%m/%d %H:%M}" if h0 + q <= jj else f"{b.t.iat[k2].floor('60min') + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        low.set_title("M5 (from 3h before first entry)  pink = M5 mid (21)  (re-entry = close of signal bar)", fontsize=11)
        ticks = list(range(0, z - s, max(6, (z - s) // 8)))
        low.set_xticks(ticks, [f"{b.t.iat[s + q] + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        if not after:
            top.axvline(61, color="gray", lw=.8, ls="-.")
            low.axvline(k2 - s + 1, color="gray", lw=.8, ls="-.")
        else:
            low.axvline(k2 - s + .5, color="gray", lw=.8, ls="-.")
            if mark is not None:
                when, price = pd.Timestamp(mark[0]), mark[1]
                for ax, q in ((top, bar(h, when) - h0), (low, bar(b, when) - s)):
                    ax.plot(q, price, "x", ms=15, mew=3.5, color="black", zorder=10)
        path = out / f"{it.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):                                          # 減色すると印の金色が消えるので、大きい時だけ
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (it.picture, path.stat().st_size)
    print("描いた", lo, "〜", min(hi, len(t)), "最大バイト", max(p.stat().st_size for p in out.glob("G*.png")))


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode in ("years", "reentry"):
        {"years": years, "reentry": reentry}[mode]()
    else:
        draw(*map(int, args), after=mode == "after")
