"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
Z01-Z08:まだ絵の無い 8 回(r70_left.csv)の伏せた絵(r69_pics と同じ形、入る足まで)。
C01-C12:目の答えと turn_a が食い違った回に、判定に使った谷(山)の印を付けた確認用の絵(入る足まで)。
  python -B research_pdca/bb_playbook/code/r71_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r69_pics as P                                                         # noqa: E402
import r71_turn as T                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, K, TAB, picture_gate = P.plt, P.K, P.TAB, P.picture_gate
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r71"
PRE = "# experiment only / not traded / AI-assumed. "


def draw(c, q, name, extra=None, marks=()):
    sg = 1 if q.side.lower() == "buy" else -1
    f5 = P.closed(c.m5[sg], q.t, 6 * P.H1, 5 * P.MI)
    f60 = P.closed(c.h1[sg], q.t, pd.Timedelta(days=3), P.H1)
    t5 = [(i, f"{t:%H:%M}") for i, t in enumerate(f5.index) if t.minute == 0]
    pos = {}
    for k in (3, 2, 1):
        pos[int(f60.index.searchsorted(q.t - pd.Timedelta(days=k)))] = f"-{k}日"
    t60 = sorted((i, v) for i, v in pos.items() if i < len(f60))
    gain = (q.target - q.entry_price) * sg * 100
    ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
    fig = plt.figure(figsize=(16, 13), dpi=100)
    fig.text(.06, .975, f"{name}  {'買い' if sg > 0 else '売り'}  損切り {q.stop_pips:.1f} pips  利確 {gain:.1f} pips  "
                        f"倍率 {gain / q.stop_pips:.2f}", fontsize=16, va="center")
    fig.text(.06, .953, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target), fontsize=11,
             va="center", color="black" if ok else "#d00000")
    if extra:
        fig.text(.99, .975, extra, fontsize=12, va="center", ha="right", color="#6a1b9a")
    axes = [fig.add_axes([.06, .39, .925, .53]), fig.add_axes([.06, .04, .925, .30])]
    P.panel(axes[0], f5, q, sg, t5, "5分足")
    P.panel(axes[1], f60, q, sg, t60, "60分足 + SMA20(青い線)")
    for utc, price, text, color, mark in marks:
        if not utc:
            continue
        i = f5.index.get_loc(pd.Timestamp(utc))
        axes[0].plot(i, price, marker=mark, ms=17, mfc="none", mec=color, mew=2.5, ls="", zorder=9)
        axes[0].annotate(text, (i, price), xytext=(0, -20 if sg > 0 else 20), textcoords="offset points",
                         ha="center", va="center", fontsize=12, color=color, zorder=9,
                         bbox=dict(fc="white", ec="none", alpha=.8, pad=1))
    path = DOC / f"{name}.png"
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        if path.stat().st_size <= 300_000:
            break
        P.Image.open(path).convert("RGB").quantize(colors, dither=P.Image.Dither.NONE).save(path, optimize=True)
    assert path.stat().st_size <= 300_000, (name, path.stat().st_size)


def write(df, name, note):
    with open(TAB / name, "w", encoding="utf-8") as fh:
        fh.write(PRE + note + "\n")
        df.to_csv(fh, index=False)


def spread(z, n):
    return z.iloc[[i * len(z) // n for i in range(n)]]


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    c = K.R.Ctx()
    d = K.table()

    left = pd.read_csv(TAB / "r70_left.csv", comment="#")[K.KEYS]
    assert len(left) == 8
    key = left.iloc[np.random.RandomState(71).permutation(len(left))].copy()
    key.insert(0, "name", [f"Z{i:02d}" for i in range(1, 9)])
    write(key, "r71_key.csv", "Blind set: the 8 rows of r70_left.csv, shuffled by numpy RandomState(71).")
    for q in key.merge(d, on=K.KEYS, validate="one_to_one").itertuples(index=False):
        draw(c, q, q.name)

    res = pd.read_csv(TAB / "r71_turn.csv", comment="#")
    m = T.eye().merge(res, on=K.KEYS, validate="one_to_one").sort_values("name").rename(columns=dict(name="blind"))
    miss = m[m.turn != m.turn_a]
    yn, ny = miss[miss.turn == "yes"], miss[miss.turn == "no"]
    n_yn = min(6, len(yn))
    sel = pd.concat([spread(yn, n_yn), spread(ny, 12 - n_yn)]).copy()
    sel.insert(0, "name", [f"C{i:02d}" for i in range(1, 13)])
    write(sel[["name", "blind", *K.KEYS, "turn", "turn_a", "turn_b", "turn_c", "turn_d"]], "r71_check_key.csv",
          "Check pictures: eye answer (turn) differs from turn_a; up to 6 eye-yes/a-no, the rest eye-no/a-yes, "
          "evenly spaced in blind-name order.")
    for q in sel.merge(d, on=K.KEYS, validate="one_to_one").itertuples(index=False):
        sg = 1 if q.side.lower() == "buy" else -1
        word = "谷" if sg > 0 else "山"
        marks = [(q.a_first_utc, q.a_first_price, f"一番の{'安値' if sg > 0 else '高値'}", "#e65100", "o")]
        if isinstance(q.a_last_utc, str):
            marks.append((q.a_last_utc, q.a_last_price, f"最後の{word}", "#6a1b9a", "D"))
        extra = f"元の絵 {q.blind}  目={q.turn}  a={q.turn_a} b={q.turn_b} c={q.turn_c} d={q.turn_d}"
        draw(c, q, q.name, extra, marks)
    print("Z", len(key), "C", len(sel), "eye_yes_a_no", n_yn, "miss", len(yn), len(ny),
          "max_kb", max(p.stat().st_size for p in DOC.glob("*.png")) // 1000)


if __name__ == "__main__":
    main()
