"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 70 回の伏せた絵:r68_key にも r69_key にも無い行から。形は r69_pics.py と同じ(入る足より後は描かない)。
  python -B research_pdca/bb_playbook/code/r70_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r69_pics as P                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image, K, TAB, H1, MI = P.plt, P.Image, P.K, P.TAB, P.H1, P.MI
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r70"
HEAD = "# experiment only / not traded / AI-assumed. "


def write(path, note, frame):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(HEAD + note + "\n")
        frame.to_csv(fh, index=False)


def keys(d):
    seen = set()
    for name in ("r68_key.csv", "r69_key.csv"):
        k = pd.read_csv(TAB / name, comment="#")[K.KEYS]
        assert len(k) == 48
        seen |= set(map(tuple, k.values.tolist()))
    assert len(seen) == 96
    out = [tuple(v) not in seen for v in d[K.KEYS].values.tolist()]
    rest = d[out].sort_values(["t", "row"], kind="stable")
    assert len(d) - len(rest) == 96
    pick = (np.arange(48) * len(rest)) // 48                     # 等間隔で 48
    sel = rest.iloc[pick]
    left = rest.drop(sel.index)
    sel = sel.iloc[np.random.RandomState(70).permutation(len(sel))]
    key = sel[K.KEYS].copy()
    key.insert(0, "name", [f"Y{i:02d}" for i in range(1, len(sel) + 1)])
    write(TAB / "r70_key.csv", "Blind set: r68_all rows in neither r68_key nor r69_key, entry_utc order, 48 evenly "
          "spaced (index i*n//48), shuffled by numpy RandomState(70).", key)
    write(TAB / "r70_left.csv", "Rows in none of r68_key, r69_key, r70_key. No pictures.", left[K.KEYS])
    print("all", len(d), "rest", len(rest), "selected", len(sel), "left", len(left))


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    c = K.R.Ctx()
    d = K.table()
    keys(d)
    key = pd.read_csv(TAB / "r70_key.csv", comment="#")
    s = key.merge(d, on=K.KEYS, validate="one_to_one")
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    for num, q in enumerate(s.itertuples(index=False), 1):
        if not a <= num <= b:
            continue
        sg = 1 if q.side.lower() == "buy" else -1
        f5 = P.closed(c.m5[sg], q.t, 6 * H1, 5 * MI)
        f60 = P.closed(c.h1[sg], q.t, pd.Timedelta(days=3), H1)
        t5 = [(i, f"{t:%H:%M}") for i, t in enumerate(f5.index) if t.minute == 0]
        pos = {}
        for k in (3, 2, 1):                       # 土日で重なる時は近い方の名前を残す
            pos[int(f60.index.searchsorted(q.t - pd.Timedelta(days=k)))] = f"-{k}日"
        t60 = sorted((i, v) for i, v in pos.items() if i < len(f60))
        rr = (q.target - q.entry_price) * sg * 100 / q.stop_pips
        fig = plt.figure(figsize=(16, 13), dpi=100)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        fig.text(.06, .975, f"{q.name}  {'買い' if sg > 0 else '売り'}  損切り {q.stop_pips:.1f} pips  利確 "
                            f"{(q.target - q.entry_price) * sg * 100:.1f} pips  倍率 {rr:.2f}", fontsize=16, va="center")
        fig.text(.06, .95, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target), fontsize=11,
                 va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, .39, .925, .53]), fig.add_axes([.06, .04, .925, .30])]
        P.panel(axes[0], f5, q, sg, t5, "5分足")
        P.panel(axes[1], f60, q, sg, t60, "60分足 + SMA20(青い線)")
        path = DOC / f"{q.name}.png"
        fig.savefig(path, metadata={"Software": None})
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
    pngs = list(DOC.glob("Y*.png"))
    print("set", len(s), "drawn", a, b, "pngs", len(pngs), "max_bytes", max(p.stat().st_size for p in pngs))


if __name__ == "__main__":
    main()
