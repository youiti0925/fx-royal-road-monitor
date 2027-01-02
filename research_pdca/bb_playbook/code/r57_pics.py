"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 57 回の絵:r57_turn.csv で入った場面の、別々の売買(同じ向き・入る時刻・損切りは 1 回。結果では選ばない。60 を超えたら 1 つおき)。
上から 4 時間足、60 分足(ボリンジャー)、1 分足。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r57_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
from r30_pics import bars                                                    # noqa: E402
from r53_stops import load, TAB, ROOT                                        # noqa: E402
from r56_pics import panel, WHY                                              # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image = D.plt, D.Image
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r57"


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    bid = load().set_index("t").rename(columns=dict(BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc"))[
        ["bo", "bh", "bl", "bc"]]
    h4, h1 = bars(bid, 240), bars(bid, 60)
    h4["mid"] = h4.bc.rolling(20).mean()
    mid, sd = h1.bc.rolling(20).mean(), h1.bc.rolling(20).std(ddof=0)
    h1 = h1.assign(mid=mid, up=mid + 2 * sd, dn=mid - 2 * sd)
    m1 = bid.assign(mid=bid.bc.rolling(20).mean())
    d = pd.read_csv(TAB / "r57_turn.csv", comment="#")
    d = d[d.entry_utc.notna()].copy()
    d["t"], d["tl"], d["out"] = (pd.to_datetime(d[c]) for c in ("entry_utc", "late_utc", "out_utc"))
    s = d.sort_values(["t", "row"], kind="stable")
    entered = len(s)
    s = s.drop_duplicates(["side", "entry_utc", "stop_price"])
    total = len(s)
    if total > 60:
        s = s.iloc[::2]
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    key, skipped = [], 0
    for num, q in enumerate(s.itertuples(), 1):
        name, sg = f"T{num:02d}", 1 if q.side.lower() == "buy" else -1
        key.append(dict(name=name, row=q.row, N=q.N, side=q.side, entry_utc=q.entry_utc, reason=q.reason))
        skipped += not picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        if not a <= num <= b:
            continue

        def span(f, before, after):
            il = max(f.index.searchsorted(q.tl, side="right") - 1, 0)
            ie = max(f.index.searchsorted(q.t, side="right") - 1, 0)
            iz = max(f.index.searchsorted(q.out, side="right") - 1, ie)
            return f.iloc[max(il - before, 0):min(iz, ie + after) + 1]

        f1 = m1[(m1.index >= q.t - pd.Timedelta(minutes=90)) & (m1.index <= q.t + pd.Timedelta(minutes=180))]
        got = sg * (q.out_price - q.entry_price) * 100
        fig = plt.figure(figsize=(16, 13), dpi=100)
        fig.text(.05, .98, f"{name}  {q.side.upper()}({'買い' if sg > 0 else '売り'})  損切り {q.stop_pips:.1f} pips"
                           f" / 利確 {q.target_pips:.1f} pips / 倍率 {q.rr:.2f} / 待ち {q.wait_hours:.1f} 時間   "
                           f"結果: {WHY[q.reason]} {got:+.1f} pips(費用前)", fontsize=15, va="center")
        fig.text(.05, .957, f"{picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)}      実験 / 売買未使用  "
                            f"入った時刻 {q.t:%Y-%m-%d %H:%M} UTC  青の三角 = 最初の折り返し後の入り  灰の丸 = 元の遅い入り  紫の X = 出た所",
                 fontsize=11, va="center")
        a4, a1, am = (fig.add_axes([.055, y, .93, ht]) for y, ht in ((.69, .24), (.39, .26), (.03, .32)))
        panel(a4, span(h4, 60, 60), q, sg, pd.Timedelta(hours=4), "4時間足 Bid + SMA20", avg=True)
        panel(a1, span(h1, 48, 120), q, sg, pd.Timedelta(hours=1), "60分足 Bid + ボリンジャー(20, 2σ)", band=True)
        panel(am, f1, q, sg, pd.Timedelta(minutes=1), "1分足 Bid + SMA20  入る 90 分前〜180 分後", avg=True, fit=True)
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "r57_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Distinct trades (side+entry_utc+stop_price) of r57_turn.csv in entry_utc order"
                 f"{' (every 2nd)' if total > 60 else ''}.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("entries", entered, "distinct", total, "scenes", len(s), "skip(rr<2)", skipped, "drawn", a, b,
          "pngs", len(list(DOC.glob("T*.png"))))


if __name__ == "__main__":
    main()
