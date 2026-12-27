"""python -B pics.py  (after run.py). 6 shortest / 6 longest waves, before-picture only. Data < 2024-02-01."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/exit_design_pics"))
import pandas as pd
import cards79 as c
from PIL import Image

OUT = ROOT / "docs/research/round80"
OUT.mkdir(parents=True, exist_ok=True)
P = c.Pics()
e = pd.read_csv(ROOT / "research_pdca/wave_quality/tables/entries.csv", parse_dates=["time"])
for name, asc in (("shortest", True), ("longest", False)):
    pick = e.sort_values(["wave_bars", "time"], ascending=[asc, True], kind="stable").head(6)
    ims = []
    for n, x in enumerate(pick.itertuples(), 1):
        r = next(P.t[(P.t.time == x.time) & (P.t.s == x.s)].itertuples())
        fig = c.plt.figure(figsize=(c.W, c.H), dpi=100)
        c.title(fig, r, n, 0.978, 0.955)
        fig.text(0.96, 0.978, f"波の長さ {x.wave_bars}本", fontsize=22, ha="right", va="center")
        axes = [fig.add_axes([0.04, y, 0.92, h]) for y, h in ((0.705, 0.18), (0.37, 0.26), (0.035, 0.26))]
        P.daily(axes[0], r)
        info = P.wave(axes[1], r)
        P.entry(axes[2], r, False)
        c.footer(fig)
        path = Path(sys.argv[1]) / f"{name}_{n}.png"
        fig.savefig(path, dpi=100)
        c.plt.close(fig)
        ims.append(Image.open(path).convert("RGB"))
        print(name, n, x.time, x.s, x.htf, x.wave_bars, info["wave_bars"], round(x.height_pips), round(x.target_pips, 1), round(x.stop_pips))
    w, h = ims[0].size
    can = Image.new("RGB", (3 * w + 60, 2 * h + 30), "#dddddd")
    for i, im in enumerate(ims):
        can.paste(im, ((i % 3) * (w + 30), (i // 3) * (h + 30)))
    can.save(OUT / f"waves_{name}_6.png")
