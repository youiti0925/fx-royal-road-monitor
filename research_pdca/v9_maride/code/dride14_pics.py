"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
遅く入る形の目隠し絵(dride11_late の N=4/6、alive=1、valid_C=1、rr_C>=2、pos_R>=0.25。dride10〜13 に出た行は除く。
両方で当たる行は N=6 だけ)。遅い入りの分より後は描かない。
  python -B dride14_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride11_pics as P  # noqa: E402
from dride11_pics import H, L, R, Image, np, pd, picture_gate, plt, panel  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride14"


def pick():
    use = ["row", "side", "N", "time_utc", "alive", "late_utc", "late_price", "pos_R", "g1", "valid_C", "stop_C", "rr_C"]
    t = pd.read_csv(R.OUT / "dride11_late.csv", comment="#", usecols=use, parse_dates=["time_utc", "late_utc"])
    seen = set()
    for f in ("dride10_key.csv", "dride11_key.csv", "dride12_key.csv", "dride13_rows.csv"):
        seen |= set(pd.read_csv(R.OUT / f, comment="#", usecols=["row"]).row)
    z = t[t.N.isin((4, 6)) & (t.alive == 1) & (t.valid_C == 1) & (t.rr_C >= 2) & (t.pos_R >= .25) & ~t.row.isin(seen)]
    z = z.sort_values(["row", "N"]).drop_duplicates("row", keep="last").sort_values(["time_utc", "row"])
    p = z.iloc[np.random.RandomState(14).permutation(len(z))].reset_index(drop=True)
    p["entry"] = L.rows().set_index("row").entry.loc[p.row].to_numpy()
    p.insert(0, "micro", [f"T{i + 1:02d}" for i in range(len(p))])
    return p


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    p = pick()
    gate_no, gaps = 0, []
    for q in p.itertuples():
        sg = 1 if q.side == "BUY" else -1
        past = m1[(m1.index >= q.time_utc - pd.Timedelta("40D")) & (m1.index < q.late_utc)]  # 入る分より後は使わない
        hour = R.bars(past, "60min")
        s20, s75 = hour.BidClose.rolling(20).mean(), hour.BidClose.rolling(75).mean()
        h = hour[hour.index >= q.time_utc - pd.Timedelta("3D")]
        five = R.bars(past[past.index >= q.time_utc - 3 * H], "5min")
        one = past[past.index >= q.late_utc - pd.Timedelta("90min")]
        gap = len(one) < 30  # 週末などの空きで直前 90 分に足がほぼ無い時は、直前の 90 本
        if gap:
            one = past.tail(90)
            gaps.append(q.micro)
        fig = plt.figure(figsize=(14, 15), dpi=100)
        fig.text(.05, .984, f"{q.micro}  {q.side}", fontsize=15, va="center")
        ok = picture_gate.check(sg, q.late_price, q.stop_C, q.g1)[0]
        gate_no += not ok
        fig.text(.05, .966, f"損切り: {picture_gate.headline(sg, q.late_price, q.stop_C, q.g1)}", fontsize=13,
                 va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, b, .92, .272]) for b in (.669, .351, .033)]
        hours = lambda ts: f"{(ts - q.time_utc) / H:+.0f}h"
        mins = lambda ts: f"{(ts - q.late_utc) / pd.Timedelta('1min'):+.0f}m"
        panel(axes[0], h, q, sg, "60分足 Bid(橙 = SMA20、青 = SMA75。横軸は元の入りからの時間)",
              max(len(h) // 10, 1), hours)
        for s, color in ((s20, "orange"), (s75, "blue")):
            axes[0].plot(np.arange(len(h)), s.loc[h.index].to_numpy(), color=color, lw=1.4, zorder=2, scaley=False)
        panel(axes[1], five, q, sg, "5分足 Bid(元の入りの3時間前 〜 遅い入りの直前)", max(len(five) // 10, 1), hours)
        panel(axes[2], one, q, sg, "1分足 Bid(市場が開いていた直前の 90 本。間に休みあり。横軸は遅い入りまでの分)" if gap
              else "1分足 Bid(遅い入りの直前 90 分。横軸は遅い入りまでの分)",
              max(len(one) // 10, 1), mins)
        path = DOC / f"{q.micro}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.micro, path.stat().st_size)
    with open(R.OUT / "dride14_key.csv", "w") as f:
        f.write("# blind key: picture micro -> row (0-based data row of dride2_entries.csv), N. stop C, target g1\n")
        p[["micro", "row", "N"]].to_csv(f, index=False)
    got = list(DOC.glob("T*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got), "gate_no", gate_no, "gap_1m", len(gaps), gaps)


if __name__ == "__main__":
    main()
