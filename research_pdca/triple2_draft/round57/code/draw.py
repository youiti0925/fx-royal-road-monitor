"""57回目: 絵を描く。値段は判断の時より前の1分足だけを読む(SW_CUT)。
    python draw.py panel <picks.json> <番号> <out.png>
    python draw.py join <out.png> <1件の絵...>"""
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
W, H, S = 1170, 900, 2                                  # 2倍で描いて縮める
PRICE, INK, STOP, WAVE, C618, C786 = "#8C8C8C", "#111111", "#C8102E", "#7B1FA2", "#1260CC", "#E8710A"
X0, XE = 40, 800                                        # 値段の左端 / 判断の足


def m1_before(p, start):
    import pandas as pd
    t = pd.Timestamp(p["time"])
    os.environ["SW_CUT"] = str(t)
    sys.path.insert(0, str(ROOT / "small_wave/code"))
    import data
    d = data.load_bars()["M1"]
    assert d.t.max() < t, "判断より後の足がある"
    assert abs(d.c.iat[-1] - p["entry"]) < 1e-6, (d.c.iat[-1], p["entry"])
    return d[d.t >= start].reset_index(drop=True)


class Canvas:
    def __init__(self, d, values):
        lo, hi = min(values), max(values)
        pad = (hi - lo) * 0.09
        self.lo, self.hi, self.d = lo - pad, hi + pad, d
        self.im = Image.new("RGB", (W * S, H * S), "white")
        self.g = ImageDraw.Draw(self.im)
        self.boxes, self.ink = [], []                   # 字の枠 / 字を置きたくない点

    def x(self, t):
        import pandas as pd
        i = int(self.d.t.searchsorted(pd.Timestamp(t)))
        return X0 + (XE - X0) * min(i, len(self.d) - 1) / max(len(self.d) - 1, 1)

    def y(self, v):
        return 30 + (self.hi - v) / (self.hi - self.lo) * (H - 60)

    def line(self, pts, color, width, dash=0, avoid=True):
        if dash:
            (x1, y1), (x2, y2) = pts
            n = max(1, int((x2 - x1) // dash))
            for k in range(n):
                a, b = k / n, (k + 0.6) / n
                self.g.line([((x1 + (x2 - x1) * a) * S, (y1 + (y2 - y1) * a) * S), ((x1 + (x2 - x1) * b) * S, (y1 + (y2 - y1) * b) * S)], fill=color, width=width * S)
        else:
            self.g.line([(x * S, y * S) for x, y in pts], fill=color, width=width * S, joint="curve")
        if avoid:
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                n = max(2, int(max(abs(x2 - x1), abs(y2 - y1)) / 6))
                self.ink += [(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n) for k in range(n + 1)]

    def price(self, buckets=330):
        d, n, pts = self.d, len(self.d), []
        step, k = max(1, n / buckets), 0.0
        while k < n - 0.5:                              # 区切りごとに安値と高値を時間の順に通る
            g = d.iloc[int(k):max(int(k) + 1, int(k + step))]
            a, b = int(g.l.values.argmin()), int(g.h.values.argmax())
            pts += sorted([(int(k) + a, g.l.iat[a]), (int(k) + b, g.h.iat[b])])
            k += step
        pts.append((n - 1, d.c.iat[-1]))
        self.line([(X0 + (XE - X0) * i / max(n - 1, 1), self.y(v)) for i, v in pts], PRICE, 3)

    def dot(self, x, y, color, r=14, hollow=False):
        box = [(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S]
        self.g.ellipse(box, fill="white" if hollow else color, outline=color if hollow else "white", width=(6 if hollow else 3) * S)
        self.ink += [(x + dx, y + dy) for dx in (-r, 0, r) for dy in (-r, 0, r)]

    def label(self, text, point, color, size=50):
        """点のそばの空いた所に字を置いて、短い線で結ぶ。字どうしは重ねない。線や点となるべく重ならない所を選ぶ。"""
        f = ImageFont.truetype(FONT, size * S)
        l, t, r, b = self.g.multiline_textbbox((0, 0), text, font=f, spacing=4 * S)
        w, h = (r - l) / S + 12, (b - t) / S + 12
        px, py = point
        best = None
        for cx in range(int(w / 2) + 4, int(W - w / 2 - 3), 12):
            for cy in range(int(h / 2) + 4, int(H - h / 2 - 3), 12):
                box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
                if any(box[0] < o[2] and o[0] < box[2] and box[1] < o[3] and o[1] < box[3] for o in self.boxes):
                    continue
                hit = sum(box[0] <= x <= box[2] and box[1] <= y <= box[3] for x, y in self.ink)
                nx, ny = min(max(px, box[0]), box[2]), min(max(py, box[1]), box[3])
                score = hit * 1000 + ((nx - px) ** 2 + (ny - py) ** 2) ** 0.5
                if best is None or score < best[0]:
                    best = (score, box, (nx, ny), hit)
        _, box, near, hit = best
        self.boxes.append(box)
        self.g.line([(px * S, py * S), (near[0] * S, near[1] * S)], fill=color, width=3 * S)
        self.g.rectangle([v * S for v in box], fill="white", outline=color, width=3 * S)
        self.g.multiline_text((((box[0] + box[2]) / 2) * S, ((box[1] + box[3]) / 2) * S), text, font=f, fill=color, anchor="mm", align="center", spacing=4 * S)
        return hit

    def save(self, out):
        self.im.resize((W, H), Image.LANCZOS).save(out)


def panel(p, out):
    import pandas as pd
    t = pd.Timestamp(p["time"])
    up = p["side"] == "long"
    entry_word = "入る\n(買い)" if up else "入る\n(売り)"
    if p["q"] == 1:
        d = m1_before(p, pd.Timestamp(p["start_time"]))
        c = Canvas(d, [d.l.min(), d.h.max(), p["l786"], p["stop"], p["wave_start"], p["wave_end"]])
        c.price()
        c.line([(X0, c.y(p["l618"])), (XE + 20, c.y(p["l618"]))], C618, 7)
        c.line([(X0, c.y(p["l786"])), (XE + 20, c.y(p["l786"]))], C786, 7)
        a, b = (c.x(p["start_time"]), c.y(p["wave_start"])), (c.x(p["end_time"]), c.y(p["wave_end"]))
        c.line([a, b], WAVE, 10)
        c.dot(*a, WAVE, 11)
        c.dot(*b, WAVE, 11)
        c.line([(XE - 220, c.y(p["stop"])), (XE + 20, c.y(p["stop"]))], STOP, 6, dash=34)
        e = (XE, c.y(p["entry"]))
        c.dot(*e, INK, 17)
        c.label("波", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), WAVE, 56)
        c.label(entry_word, e, INK)
        c.label("損切り", (XE + 20, c.y(p["stop"])), STOP)
        c.label("今は\nここまで", (XE + 20, c.y(p["l618"])), C618)
        c.label("深くても\nここまで", (XE + 20, c.y(p["l786"])), C786)
    else:
        low_word = "底" if up else "天井"
        first = pd.Timestamp(p["first_low_time"])
        start = max(pd.Timestamp(p["start_time"]), first - (t - first) * 0.6)
        d = m1_before(p, start)
        c = Canvas(d, [d.l.min(), d.h.max(), p["stop"], p["first_low"], p["new_low"]])
        c.price()
        a, b = (c.x(p["first_low_time"]), c.y(p["first_low"])), (c.x(p["new_low_time"]), c.y(p["new_low"]))
        c.line([(a[0], a[1]), (XE, a[1])], C618, 3, dash=24, avoid=False)          # 1回目の底の高さ
        c.line([(XE - 200, c.y(p["stop"])), (XE + 20, c.y(p["stop"]))], STOP, 6, dash=34)
        c.dot(*a, C618)
        c.dot(*b, C786)
        fe = None
        if p["first_what"] == "entry":
            fe = (c.x(pd.Timestamp(p["first_time"]) - pd.Timedelta("1min")), c.y(p["first_entry"]))
            c.dot(*fe, INK, 15, hollow=True)
        e = (XE, c.y(p["entry"]))
        c.dot(*e, INK, 17)
        c.label("1回目の" + low_word, a, C618)
        c.label("もっと" + ("下の底" if up else "上の天井"), b, C786)
        if fe:
            c.label("1回目の\n入り" + ("(買い)" if up else "(売り)"), fe, INK)
        c.label("2回目\nここで" + entry_word.replace("\n", ""), e, INK)
        c.label("損切り", (XE + 20, c.y(p["stop"])), STOP)
    c.save(out)


def join(out, files):
    ims = [Image.open(f).convert("RGB") for f in files]
    sep = 40
    big = Image.new("RGB", (W, H * len(ims) + sep * (len(ims) - 1)), "white")
    g = ImageDraw.Draw(big)
    for k, i in enumerate(ims):
        y = k * (H + sep)
        big.paste(i, (0, y))
        if k:
            g.rectangle([0, y - sep + 12, W, y - 12], fill="#C9C9C9")
    big.save(out, optimize=True)


if __name__ == "__main__":
    if sys.argv[1] == "panel":
        panel(json.load(open(sys.argv[2]))["picks"][int(sys.argv[3])], sys.argv[4])
    else:
        join(sys.argv[2], sys.argv[3:])
