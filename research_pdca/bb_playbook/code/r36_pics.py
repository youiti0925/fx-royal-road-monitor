"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 36 回の結果を隠した絵(r33_late.csv の N=12、alive=1、valid_A=1、rr_A>=1)。作りは r34_pics.py と同じ
(60 分足、5 分足、直前の 1 分足 90 本、Bid)。遅れて入る足より後は描かない。日付は出さない。損切りは A だけ。
  python -B r36_pics.py [最初 最後]  (番号は 1 から。省略で全部)"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r34_pics as P                                                         # noqa: E402

F, plt, Image, np, pd, H = P.F, P.plt, P.Image, P.np, P.pd, P.H
OUT = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r36"


def main(first=1, last=10 ** 6):
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = F.load_m1()
    assert m1.DateTime.max() < F.CUT
    m1 = m1.rename(columns=dict(DateTime="t", BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc")).set_index("t")
    m1 = m1[["bo", "bh", "bl", "bc"]]
    t = pd.read_csv(F.TABLES / "r33_late.csv", comment="#", usecols=P.COLS)
    p = t[(t.N == 12) & (t.alive == 1) & (t.valid_A == 1)]
    total, p = len(p), p[p.rr_A >= 1]
    p = p.assign(t=pd.to_datetime(p.signal_utc)).sort_values(["t", "row"]).reset_index(drop=True)
    assert p.row.is_unique
    order = np.random.RandomState(36).permutation(len(p))
    key = []
    for n, k in enumerate(order, 1):
        q = next(p.iloc[[k]].itertuples())
        name, sg = f"L{n:02d}", 1 if q.side == "buy" else -1
        key.append(dict(micro=name, row=q.row))
        if not first <= n <= last:
            continue
        late = pd.Timestamp(q.late_utc)
        past = m1[(m1.index >= q.t - pd.Timedelta(days=40)) & (m1.index < late)]
        hours = P.bars(past, 60)
        roll = hours.bc.rolling(20)
        hours["mid"] = roll.mean()
        sd = roll.std(ddof=0)
        hours["u2"], hours["l2"] = hours["mid"] + 2 * sd, hours["mid"] - 2 * sd
        fig = plt.figure(figsize=(14, 14), dpi=100)
        fig.text(.05, .985, f"{name}  {q.side.upper()}", fontsize=15, va="center")
        ok = picture_gate.check(sg, q.late_price, q.stop_A, q.target)[0]
        fig.text(.95, .985, picture_gate.headline(sg, q.late_price, q.stop_A, q.target), fontsize=11,
                 ha="right", va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .27]) for y in (.69, .36, .03)]
        P.panel(axes[0], hours[hours.index >= q.t - 72 * H], q, 60,
                "60-min Bid   pink = 20-bar mid, grey = ±2σ   (hours from signal)", True)
        P.panel(axes[1], P.bars(past[past.index >= q.t - 6 * H], 5), q, 5, "5-min Bid", False)
        P.panel(axes[2], P.bars(past.iloc[-90:], 1), q, 1, "1-min Bid, last 90 bars before late entry", False)
        path = OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(F.TABLES / "r36_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# blind key, experiment only. do not open before the pictures are judged\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    got = list(OUT.glob("L*.png"))
    print("population", total, "to draw", len(p), "pictures", len(got),
          "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main(*map(int, sys.argv[1:3]))
