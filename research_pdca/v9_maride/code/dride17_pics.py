"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
戻りを待って入る形の目隠し絵(dride17_pull の MA5、W=4、N=8、filled=1、valid=1、rr>=2、pos_R>=0.25 を約定順に
並べて等間隔に 24 枚)。約定した 1 分足より前しか描かない。
  python -B dride17_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride11_pics as P  # noqa: E402
from dride11_pics import H, L, R, Image, np, pd, picture_gate, plt  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride17"


def levels_of(q, sg):
    return [(q.entry, "grey", "-", "元の入り"),
            (q.late_price, "#8a5a00", ":", f"{q.N}時間後の値段"),
            (q.fill_price, "black", "-", picture_gate.entry_label(sg, q.fill_price, q.stop_C, q.g1)),
            (q.stop_C, "#d00000", "--", f"stop {q.stop_pips:.1f} p"),
            (q.g1, "#0077aa", "--", f"target {q.target_pips:.1f} p")]


P.levels_of = levels_of  # dride11_pics.panel の線だけ差し替える


def pick():
    t = pd.read_csv(R.OUT / "dride17_pull.csv", comment="#", parse_dates=["time_utc", "late_utc", "fill_utc"])
    z = t[(t.variant == "MA5") & (t.W == 4) & (t.N == 8) & (t.filled == 1) & (t.rr >= 2) & (t.pos_R >= .25)]
    print("match", len(z), "of which valid", int((z.valid == 1).sum()))
    z = z[z.valid == 1].sort_values(["fill_utc", "row"]).reset_index(drop=True)
    p = z.iloc[np.linspace(0, len(z) - 1, min(24, len(z))).round().astype(int)].reset_index(drop=True)
    p["entry"] = L.rows().set_index("row").entry.loc[p.row].to_numpy()
    p.insert(0, "micro", [f"W{i + 1:02d}" for i in range(len(p))])
    return p


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    p = pick()
    gate_no, gaps = 0, []
    for q in p.itertuples():
        sg = 1 if q.side == "BUY" else -1
        past = m1[(m1.index >= q.fill_utc - pd.Timedelta("40D")) & (m1.index < q.fill_utc)]  # 約定の足より前だけ
        hour = R.bars(past, "60min")
        s20, s75 = hour.BidClose.rolling(20).mean(), hour.BidClose.rolling(75).mean()
        h = hour[hour.index >= q.fill_utc - pd.Timedelta("72h")]
        five = R.bars(past, "5min")
        f20 = five.BidClose.rolling(20).mean()
        five = five[five.index >= q.time_utc - 3 * H]
        one = past[past.index >= q.fill_utc - pd.Timedelta("90min")]
        gap = len(one) < 30
        if gap:
            one = past.tail(90)
            gaps.append(q.micro)
        fig = plt.figure(figsize=(14, 15), dpi=100)
        fig.text(.05, .984, f"{q.micro}  {q.side}  損切り {q.stop_pips:.1f} pips / 利確 {q.target_pips:.1f} pips / "
                 f"{q.rr:.2f} 倍", fontsize=15, va="center")
        ok = picture_gate.check(sg, q.fill_price, q.stop_C, q.g1)[0]
        gate_no += not ok
        fig.text(.05, .966, f"損切り: {picture_gate.headline(sg, q.fill_price, q.stop_C, q.g1)}", fontsize=13,
                 va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, b, .92, .272]) for b in (.669, .351, .033)]
        hours = lambda ts: f"{(ts - q.time_utc) / H:+.0f}h"
        mins = lambda ts: f"{(ts - q.fill_utc) / pd.Timedelta('1min'):+.0f}m"
        P.panel(axes[0], h, q, sg, "60分足 Bid(約定前 72 時間。橙 = SMA20、青 = SMA75。横軸は元の入りからの時間)",
                max(len(h) // 10, 1), hours)
        for s, color in ((s20, "orange"), (s75, "blue")):
            axes[0].plot(np.arange(len(h)), s.loc[h.index].to_numpy(), color=color, lw=1.4, zorder=2, scaley=False)
        P.panel(axes[1], five, q, sg, "5分足 Bid(元の入りの3時間前 〜 約定の直前。橙 = SMA20)",
                max(len(five) // 10, 1), hours)
        axes[1].plot(np.arange(len(five)), f20.loc[five.index].to_numpy(), color="orange", lw=1.4, zorder=2,
                     scaley=False)
        P.panel(axes[2], one, q, sg, "1分足 Bid(市場が開いていた直前の 90 本。間に休みあり。横軸は約定までの分)" if gap
                else "1分足 Bid(約定の直前 90 分。横軸は約定までの分)", max(len(one) // 10, 1), mins)
        path = DOC / f"{q.micro}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.micro, path.stat().st_size)
    with open(R.OUT / "dride17_key.csv", "w") as f:
        f.write("# blind key: picture micro -> row (0-based data row of dride2_entries.csv), N, variant, W\n")
        p[["micro", "row", "N", "variant", "W"]].to_csv(f, index=False)
    got = list(DOC.glob("W*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got), "gate_no", gate_no, "gap_1m", gaps)


if __name__ == "__main__":
    main()
