"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 63 回の絵:第 62 回と同じ形(入って 2 時間後まで。先は隠す)を、第 62 回が描かなかった入りで作る。
同じ並び(r61_path.csv の別々の入り、alive_120=1 かつ rr>=2、入る+120分に市場が開いている物、入る時刻順)の
3 つに 1 つの 2 番目(第 62 回は 1 番目)。r62_key.csv にある物は除く。
違いは 5 分足に「入ってからの一番先」(買いは 5 分足終値の最高、売りは最低)の細い横線を足しただけ。
T=120 分より後の列と、出た時刻・出た値段・理由の列は読み込まない。
  python -B research_pdca/bb_playbook/code/r63_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r62_pics as P                                                         # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image, TAB, H, mi = P.plt, P.Image, P.TAB, P.H, P.mi
DOC = P.ROOT / "docs" / "research" / "bb_playbook" / "r63"
ID = ["row", "N", "attempt"]


def select(times):
    """r62_pics.select と同じ並びで、3 つに 1 つの 2 番目を取る。"""
    d = pd.read_csv(TAB / "r61_path.csv", comment="#", usecols=P.COLS)
    r = pd.read_csv(TAB / "r59_entries.csv", comment="#", usecols=ID + ["rr", "target_pips"])
    d = d.merge(r[r.attempt >= 1], on=ID, validate="one_to_one")
    d = d[(d.alive_120 == 1) & (d.rr >= 2)].copy()
    d["t"] = pd.to_datetime(d.entry_utc)
    d = d.sort_values(["t", "row"], kind="stable").drop_duplicates(["side", "entry_utc", "stop_price"])
    end = d.t + H
    assert (end <= P.CUT).all()
    d = d[times.searchsorted(end) - times.searchsorted(end - 10 * mi) > 0]
    old = pd.read_csv(TAB / "r62_key.csv", comment="#")
    used = set(map(tuple, old[ID].values.tolist()))
    assert set(map(tuple, d.iloc[::3][ID].values.tolist())) == used, "pool differs from r62"
    s = d.iloc[1::3]
    s = s[[tuple(v) not in used for v in s[ID].values.tolist()]]
    print("pool", len(d), "selected", len(s))
    return s


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m = P.load().set_index("t")
    s = select(m.index)
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    px = {sg: m[[p + c for c in ("Open", "High", "Low", "Close")]].set_axis(list("ohlc"), axis=1)
          for sg, p in ((1, "Bid"), (-1, "Ask"))}
    ren = dict(o="bo", h="bh", l="bl", c="bc")

    def resample(f, minutes):
        return P.bars(f.rename(columns=ren), minutes).set_axis(list("ohlc"), axis=1)

    h1 = resample(px[1], 60)                       # 線は各足の終値まで(後ろを見ない)
    mid, sd = h1.c.rolling(20).mean(), h1.c.rolling(20).std(ddof=0)
    h1["mid"], h1["up"], h1["dn"] = mid, mid + 2 * sd, mid - 2 * sd
    m5 = {sg: resample(px[sg], 5) for sg in px}
    key = []
    for num, q in enumerate(s.itertuples(index=False), 1):
        name, sg = f"G{num:02d}", 1 if q.side.lower() == "buy" else -1
        key.append(dict(name=name, row=q.row, N=q.N, attempt=q.attempt, side=q.side, entry_utc=q.entry_utc))
        if not a <= num <= b:
            continue
        end = q.t + H
        done = lambda f, mins: f.loc[:end - mins * mi]     # 入る+120分 までに終わった足
        f60 = done(h1, 60).iloc[-96:]
        f5 = done(m5[sg], 5)
        f5 = f5[f5.index >= q.t - 180 * mi]
        f1 = done(px[sg], 1)
        f1 = f1[f1.index >= q.t - 30 * mi]
        assert abs(sg * (f1.c.iat[-1] - q.entry_price) * 100 - q.pl_120) < .051, ("pl_120 mismatch", q.row, q.N)
        now = f1.c.iat[-1]
        word = "Bid" if sg > 0 else "Ask"
        fig = plt.figure(figsize=(16, 14), dpi=100)
        head = picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        fig.text(.05, .985, f"{name}  {q.side.upper()}({'買い' if sg > 0 else '売り'})  損切り {q.stop_pips:.1f} pips / "
                            f"倍率 {q.rr:.2f}    {head}", fontsize=14, va="center", color="black" if ok else "#d00000")
        fig.text(.05, .962, f"今 {q.pl_120:+.1f} pips(損切り幅の {q.pl_120 / q.stop_pips:+.2f} 倍)/ここまでの最大 "
                            f"+{q.mfe_120:.1f} pips", fontsize=16, va="center")
        fig.text(.05, .940, f"利確まで 今の値段から {sg * (q.target - now) * 100:.0f} pips(入りから {q.target_pips:.0f} pips、"
                            f"{q.target:.3f})", fontsize=12, va="center", color="#008a2e")
        fig.text(.05, .920, f"実験 / 売買未使用   入る {q.t:%Y-%m-%d %H:%M} UTC(縦の点線・青の三角)   "
                            f"絵は {end:%m-%d %H:%M} まで(入って 2 時間後。先は描いていない)", fontsize=10, va="center")
        boxes = ((.66, .235), (.355, .26), (.035, .275))
        axes = [fig.add_axes([.055, y, .93, ht]) for y, ht in boxes]
        for ax, f, mins, title, bb in ((axes[0], f60, 60, "60分足 Bid + ボリンジャー(20, 2σ)", True),
                                       (axes[1], f5, 5, f"5分足 {word}  入る 3 時間前から", False),
                                       (axes[2], f1, 1, f"1分足 {word}  入る 30 分前から", False)):
            P.panel(ax, f, mins, q, sg, title, bb)
        since = f5[f5.index + 5 * mi > q.t]                # 入った後に終わった 5 分足(全部 T=120 まで)
        far = since.c.max() if sg > 0 else since.c.min()
        axes[1].axhline(far, color="#7a30a0", lw=.8, zorder=3)
        axes[1].text(0, far, f"入ってからの一番先 {far:.3f}", color="#7a30a0", fontsize=9, va="bottom", zorder=7,
                     bbox=dict(facecolor="white", edgecolor="none", pad=1))
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "r63_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at entry+120m. Same pool and order as r62, "
                 "offset 1 of every 3 (r62 = offset 0); r62 entries excluded.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("pics", len(s), "drawn", a, b, "pngs", len(list(DOC.glob("G*.png"))))


if __name__ == "__main__":
    main()
