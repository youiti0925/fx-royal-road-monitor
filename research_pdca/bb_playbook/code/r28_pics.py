"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 28 回の目隠しの絵 24 枚:損切り s4 で 2 倍以上の回を時間順に等間隔。入る分の 1 分前までの 15 分足 120 本・5 分足 72 本・1 分足 60 本。
入る値段、損切り(s4)、近い損切り(s1)の線と利確の向き。日付と回の番号は描かない。対応は tables/r28_key.csv(画面に出さない)。
2 倍の判定は picture_gate(r27_pics.panel の中で r21.picture_gate.check)。
  python -B r28_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import draw as D                                                             # noqa: E402
import r21_follow_daily as r21                                              # noqa: E402
import r27_pics as old                                                      # noqa: E402
from signals import TABLES, np, pd                                          # noqa: E402

plt, Image, micro = D.plt, D.Image, old.micro
OUT = r21.DOCS / "r28"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = r21.r18.read_long().set_index("t")
    assert m1.index.max() < pd.Timestamp("2024-02-01")
    e = pd.read_csv(TABLES / "r28_entries.csv", comment="#", parse_dates=["entry_utc"])
    z = e[e.ok2x_b_s4 == "○"].sort_values(["entry_utc", "row"])
    p = z.iloc[[int((i + .5) * len(z) / 24) for i in range(24)]]
    assert len(p) == 24 and p.row.is_unique
    p = p.iloc[np.random.RandomState(28).permutation(24)].reset_index(drop=True)
    p.insert(0, "micro", [f"P{i + 1:02d}" for i in range(24)])
    for q in p.itertuples():
        sg, T = (1 if q.side == "buy" else -1), q.entry_utc
        assert r21.picture_gate.check(sg, q.entry, q.s4, q.target_b)[0]
        b = m1.iloc[:m1.index.searchsorted(T)]                               # 入る分より前だけ
        b = b[b.index >= T - pd.Timedelta(days=8)]
        quarter = micro.bars(b, 15)
        quarter["mid"] = quarter.bc.rolling(20).mean()
        quarter, five, one = quarter.iloc[-120:], micro.bars(b, 5).iloc[-72:], b.iloc[-60:]
        assert max(quarter.index[-1], five.index[-1], one.index[-1]) < T
        fig = plt.figure(figsize=(14, 14), dpi=100)
        fig.text(.05, .982, f"{q.micro}  {q.side.upper()}", fontsize=15, va="center")
        axes = [fig.add_axes([.06, y, .92, .27]) for y in (.69, .36, .03)]
        for ax, f, title, step in zip(axes, (quarter, five, one),
                                      ("15-min Bid, last 30 hours (120 bars)   pink = 20-bar mid   (times JST)",
                                       "5-min Bid, last 6 hours",
                                       "1-min Bid, last 60 minutes (ends the minute before entry)"), (12, 6, 5)):
            old.panel(ax, f, q, sg, title, step)
        axes[0].plot(np.arange(len(quarter)), quarter["mid"].values, color=D.PINK, lw=1.6, zorder=2)
        path = OUT / f"{q.micro}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.micro, path.stat().st_size)
    p[["micro", "row"]].to_csv(TABLES / "r28_key.csv", index=False)
    got = list(OUT.glob("P*.png"))
    print("pictures", len(got), "from", len(z), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
