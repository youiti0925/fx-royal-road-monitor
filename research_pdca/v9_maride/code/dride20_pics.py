"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
遅く入る形の目隠し絵(dride20_rows.csv の row,N。他の列は読まない)。遅い入りの分より後は描かない。
  python -B dride20_pics.py"""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride11_pics as P  # noqa: E402
from dride11_pics import H, L, R, Image, np, pd, picture_gate, plt, panel  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride20"


def pick():
    k = pd.read_csv(R.OUT / "dride20_rows.csv", comment="#", usecols=["row", "N"]).sort_values(["row", "N"])
    use = ["row", "side", "N", "time_utc", "alive", "late_utc", "late_price", "g1", "stop_C", "stop_pips_C"]
    t = pd.concat([pd.read_csv(R.OUT / f, comment="#", usecols=use, parse_dates=["time_utc", "late_utc"])
                   for f in ("dride10_late.csv", "dride11_late.csv")])
    z = k.merge(t[t.alive == 1], on=["row", "N"], how="left", validate="one_to_one")
    assert len(z) == len(k) and z.stop_C.notna().all()
    p = z.iloc[np.random.RandomState(20).permutation(len(z))].reset_index(drop=True)
    p["entry"] = L.rows().set_index("row").entry.loc[p.row].to_numpy()
    p.insert(0, "name", [f"X{i + 1:02d}" for i in range(len(p))])
    return p


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    old = pd.read_csv(R.ROOT / "data/ohlc/fxcm_m1_old/USDJPY_m1_2021.csv.gz")  # 日足の助走だけ
    old.index = pd.to_datetime(old.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    warm = pd.concat([old[old.index < m1.index[0]], m1]).sort_index()
    p = pick()
    gate_no, gaps = 0, []
    for q in p.itertuples():
        sg = 1 if q.side == "BUY" else -1
        past = m1[(m1.index >= q.time_utc - pd.Timedelta("40D")) & (m1.index < q.late_utc)]  # 入る分より後は使わない
        day = R.bars(warm[(warm.index >= q.late_utc - pd.Timedelta("200D")) & (warm.index < q.late_utc)], "1D")
        day = day[day.index + pd.Timedelta("1D") <= q.late_utc]  # 終わった日だけ
        d20 = day.BidClose.rolling(20).mean()
        day = day.tail(60)
        hour = R.bars(past, "60min")
        mean, sd, s75 = (hour.BidClose.rolling(20).mean(), hour.BidClose.rolling(20).std(ddof=0),
                         hour.BidClose.rolling(75).mean())
        h = hour.tail(96)
        five = R.bars(past[past.index >= q.time_utc - 3 * H], "5min")
        f20 = R.bars(past, "5min").BidClose.rolling(20).mean()
        one = past[past.index >= q.late_utc - pd.Timedelta("90min")]
        gap = len(one) < 30  # 週末などの空きの時は直前の 90 本
        if gap:
            one = past.tail(90)
            gaps.append(q.name)
        assert max(day.index[-1], h.index[-1], five.index[-1], one.index[-1]) < q.late_utc and len(day) == 60
        fig = plt.figure(figsize=(14, 19), dpi=100)
        gate_no += not picture_gate.check(sg, q.late_price, q.stop_C, q.g1)[0]
        ok = picture_gate.check(sg, q.late_price, q.stop_C, q.g1)[0]
        fig.text(.05, .988, f"{q.name}  {q.side}  {q.N} 時間後", fontsize=15, va="center")
        fig.text(.05, .975, f"損切り: {picture_gate.headline(sg, q.late_price, q.stop_C, q.g1)}", fontsize=13,
                 va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, b, .92, .208]) for b in (.744, .502, .260, .018)]
        step = lambda f: max(len(f) // 10, 1)
        hours = lambda ts: f"{(ts - q.time_utc) / H:+.0f}h"
        mins = lambda ts: f"{(ts - q.late_utc) / pd.Timedelta('1min'):+.0f}m"
        nov = SimpleNamespace(**{**q._asdict(), "time_utc": pd.Timestamp("1900-01-01")})  # 日足には縦線なし
        panel(axes[0], day, nov, sg, "日足 Bid(終わった日 60 本。橙 = 20日平均。横軸は何本前か)", 6,
              lambda ts: f"{day.index.get_loc(ts) - len(day)}")
        for t in list(axes[0].texts):  # 日足は線が近いので、名前は右に値段の高い順で並べる
            t.remove()
        for i, (v, color, _, text) in enumerate(sorted(P.levels_of(q, sg), key=lambda x: -x[0])):
            axes[0].text(.79, .85 - .12 * i, text, color=color, fontsize=11, va="center", transform=axes[0].transAxes)
        panel(axes[1], h, q, sg, "60分足 Bid(直近 96 本。橙 = SMA20、灰の点線 = ±2σ、青 = SMA75。横軸は元の入りからの時間)",
              step(h), hours)
        panel(axes[2], five, q, sg, "5分足 Bid(元の入りの3時間前 〜 遅い入りの直前。橙 = SMA20)", step(five), hours)
        panel(axes[3], one, q, sg, "1分足 Bid(市場が開いていた直前の 90 本。横軸は遅い入りまでの分)" if gap
              else "1分足 Bid(遅い入りの直前 90 分。横軸は遅い入りまでの分)", step(one), mins)
        for ax, f, s, color, style in ((axes[0], day, d20, "orange", "-"), (axes[1], h, mean, "orange", "-"),
                                       (axes[1], h, mean + 2 * sd, "grey", ":"), (axes[1], h, mean - 2 * sd, "grey", ":"),
                                       (axes[1], h, s75, "blue", "-"), (axes[2], five, f20, "orange", "-")):
            ax.plot(np.arange(len(f)), s.loc[f.index].to_numpy(), color=color, ls=style, lw=1.4, zorder=2, scaley=False)
        path = DOC / f"{q.name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
    with open(R.OUT / "dride20_key.csv", "w") as f:
        f.write("# blind key: picture name -> row (0-based data row of dride2_entries.csv), N. stop C, target g1\n")
        p[["name", "row", "N"]].to_csv(f, index=False)
    got = list(DOC.glob("X*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got), "gate_no", gate_no, "gap_1m", len(gaps), gaps)


if __name__ == "__main__":
    main()
