"""実験。観測専用 / READY通知不可 / 売買未使用。手順 FQ の絵(作り物の結果の見本。値段の線は描かない)。同じ名前では描き直さない。"""
import sys
sys.dont_write_bytecode = True
import numpy as np
from step_fq_hint_join import COLS, DEFAULT, ROOT, Study, fake_y

PIC = ROOT / "docs/research/v7_scenes/step_fq"


def figure():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = next((f for f in ("Noto Sans CJK JP", "IPAexGothic", "IPAGothic", "Noto Sans JP", "WenQuanYi Zen Hei") if f in have), "sans-serif")
    S = Study(DEFAULT); rng = np.random.default_rng(7)
    line, r = S.run(fake_y(rng, len(S.first)), fake_y(rng, len(S.later)))
    fig, ax = plt.subplots(figsize=(15, 11)); ax.set_xlim(0, 100); ax.set_ylim(len(COLS) + 0.2, -1.6); ax.axis("off")
    fig.suptitle("作り物の結果(勝ち負けは乱数。本物ではない)— 前の 1 年、18 個の良い側・悪い側", fontsize=18, color="#c00000", fontweight="bold")
    for x, t in ((1, "ヒント"), (8, "良い側:回数と先に得の割合"), (34, "悪い側:回数と先に得の割合"), (61, f"差(赤い線 = まぐれの線 {100 * line:.1f} 点)")): ax.text(x, -0.9, t, fontsize=12, fontweight="bold")
    scale = 35 / max(25.0, 100 * line * 1.4)
    for i, x in enumerate(r):
        s = x["良い側"]; ax.text(1, i, x["列"], fontsize=12, va="center")
        for px, k in ((8, s[0]), (34, s[1])):
            ax.text(px, i, f"{S.names[i][k]}  {int(x['den'][k])} 回  {100 * x['num'][k] / x['den'][k]:.1f}%", fontsize=11, va="center")
        ax.barh(i, 100 * x["差"] * scale, left=61, height=0.6, color="#c00000" if x["候補"] else "#8a8a8a")
        ax.text(61 + 100 * x["差"] * scale + 0.5, i, f"{100 * x['差']:.1f}", fontsize=10, va="center")
    ax.plot([61 + 100 * line * scale] * 2, [-0.5, len(COLS) - 0.4], color="#c00000", lw=2)
    ax.text(1, len(COLS) + 0.1, "灰色 = まぐれの線より小さい(候補にしない)。赤い棒 = 線を越えた。数の列は「上の組と下の組」(仮)、H1 は 4 つの言葉の一番良い組と悪い組。", fontsize=11)
    PIC.mkdir(parents=True, exist_ok=True); out = PIC / "FQ_01.png"; v = 2
    while out.exists(): out = PIC / f"FQ_01_v{v}.png"; v += 1
    fig.savefig(out, dpi=100, bbox_inches="tight"); print(out)


if __name__ == "__main__":
    figure()
