"""よい版(形の端も帯38.2〜61.8・利確=直近の主要な線・始まりは250本まで)の絵。組ごと、25件より多ければ種を固定したくじで25件。
判断の足より後は描かない。  python draw39.py <S1|S6|S4|S2|S3>"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
from PIL import Image
import lib39
L = lib39.L
import draw36 as D

WAVE_JA = {"H1": "1時間足", "M30": "30分足", "M15": "15分足"}
PIC = lib39.OUT / "pictures"
NOW = {}
_Panel = D.Panel


class Panel(_Panel):
    def __init__(self, ax, d, title, *a, **k):
        if title.startswith("①"):
            title = f"① 波({NOW['wave']})"
        super().__init__(ax, d, title, *a, **k)
        if title.startswith("②"):
            self.ax.axhspan(*NOW["band"], color=D.BAND, alpha=.3, lw=0, zorder=1)


D.Panel = Panel


def draw(bars, r, path):
    NOW["wave"] = WAVE_JA[L.B.LADDERS[r.ladder][0]]
    NOW["band"] = sorted(r.wave_end - f * (r.wave_end - r.wave_start) for f in (0.382, 0.618))
    info = D.draw_one(bars, r, path, quality=90)
    im = Image.open(path)
    im.resize((450, 1350), Image.LANCZOS).save(path, "WEBP", quality=62, method=6)
    return info


def plan(name):
    d = pd.read_csv(lib39.OUT / f"scenes_{name}_z38.csv", encoding="utf-8-sig")
    total = len(d)
    if total > 25:
        d = d.iloc[np.sort(np.random.default_rng(39).choice(total, 25, replace=False))]
    return total, list(D.rows_of(d).itertuples(index=False))


if __name__ == "__main__":
    name = sys.argv[1]
    P, bars = L.Z.load()
    PIC.mkdir(parents=True, exist_ok=True)
    total, rows = plan(name)
    out = []
    for r in rows:
        f = PIC / f"{name}_{int(r.number):03d}.webp"
        info = draw(bars, r, f)
        out.append(dict(picture=f.name, pair=name, number=int(r.number), total_in_pair=total, decision_utc=r.time, side=r.side,
                        etype=r.etype, form=r.form, big_last_minute=str(info["big"]), shape_last_minute=str(info["shape"]),
                        entry_last_minute=str(info["entry"]),
                        bar_after_decision=any(info[x] >= pd.Timestamp(r.time) for x in ("big", "shape", "entry")),
                        labels=info["labels"], label_overlaps=info["overlaps"]))
    pd.DataFrame(out).to_csv(lib39.SCR / f"pictures_{name}.csv", index=False, encoding="utf-8-sig")
    o = pd.DataFrame(out)
    print(name, len(o), "of", total, "after", int(o.bar_after_decision.sum()), "overlaps", int(o.label_overlaps.sum()))
