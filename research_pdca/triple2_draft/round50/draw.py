"""絵を描く。値段は判断の時より前の1分足だけを読む(小さい波は SW_CUT、大きい波は Params(end=))。
    python draw.py panel <picks.json> <番号> <out.png>   1件
    python draw.py join <out.png> <1件の絵...>"""
import json, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
W, H = 1170, 900
NEAR, FAR, STOP, PRICE, INK = "#E8710A", "#1260CC", "#111111", "#8C8C8C", "#111111"
X0, XE, XL, TX = 30, 760, 800, 870      # 値段の左端 / 判断の足 / 線の右端 / 字の左端

def m1_before(p):
    import pandas as pd
    t = pd.Timestamp(p["time"])
    if p["kind"] == "small":
        os.environ["SW_CUT"] = str(t)
        sys.path.insert(0, str(ROOT / "small_wave/code"))
        import data
        d = data.load_bars()["M1"]
    else:
        sys.path.insert(0, str(ROOT / "big_wave/code"))
        import common
        d = common.load_bars(common.Params(end=str(t)))["M1"]
    assert d.t.max() < t, "判断より後の足がある"
    assert abs(d.c.iat[-1] - p["entry"]) < 1e-6, (d.c.iat[-1], p["entry"])
    return d[d.t >= pd.Timestamp(p["start_time"])].reset_index(drop=True)

def path(d, buckets=320):
    """時間の順の値段の線。区切りごとに安値と高値を通るので、ひげの先まで届く。"""
    n, pts = len(d), []
    step = max(1, n / buckets)
    k = 0.0
    while k < n - 0.5:
        g = d.iloc[int(k):max(int(k) + 1, int(k + step))]
        a, b = int(g.l.values.argmin()), int(g.h.values.argmax())
        two = sorted([(int(k) + a, g.l.iat[a]), (int(k) + b, g.h.iat[b])])
        pts += two
        k += step
    pts.append((n - 1, d.c.iat[-1]))
    return [(X0 + (XE - X0) * i / max(n - 1, 1), v) for i, v in pts]

def panel(p, out):
    pts = path(m1_before(p))
    vals = [v for _, v in pts] + [p["near"], p["far"], p["stop"], p["entry"]]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.07
    lo, hi = lo - pad, hi + pad
    Y = lambda v: 20 + (hi - v) / (hi - lo) * (H - 40)
    S = 2                                                        # 2倍で描いて縮める
    im = Image.new("RGB", (W * S, H * S), "white")
    g = ImageDraw.Draw(im)
    line = lambda xy, c, w: g.line([(x * S, y * S) for x, y in xy], fill=c, width=w * S, joint="curve")
    line([(x, Y(v)) for x, v in pts], PRICE, 3)
    line([(X0, Y(p["near"])), (XL, Y(p["near"]))], NEAR, 9)
    line([(X0, Y(p["far"])), (XL, Y(p["far"]))], FAR, 9)
    for x in range(X0, XL, 34):
        line([(x, Y(p["stop"])), (min(x + 20, XL), Y(p["stop"]))], STOP, 5)
    ex, ey = XE, Y(p["entry"])
    g.ellipse([(ex - 15) * S, (ey - 15) * S, (ex + 15) * S, (ey + 15) * S], fill=INK, outline="white", width=3 * S)
    f = ImageFont.truetype(FONT, 58 * S)
    labels = [["近い線", NEAR, Y(p["near"]), XL], ["波の端", FAR, Y(p["far"]), XL],
              ["損切り", STOP, Y(p["stop"]), XL], ["入る", INK, ey, ex + 15]]
    labels.sort(key=lambda a: a[2])
    GAP, HALF = 84, 36
    ys = [min(max(a[2], 50), H - 50) for a in labels]
    for i in range(1, 4):
        ys[i] = max(ys[i], ys[i - 1] + GAP)
    ys[3] = min(ys[3], H - 50)
    for i in (2, 1, 0):
        ys[i] = min(ys[i], ys[i + 1] - GAP)
    boxes = []
    for (name, col, y, sx), ty in zip(labels, ys):
        if name == "入る":            # 入るの引き出し線は点から。横の線とまぎれないように細い黒
            line([(sx, y), (XL + 20, y), (TX - 12, ty)], col, 3)
        else:
            line([(sx, y), (XL + 20, y), (TX - 12, ty)], col, 5)
        g.text((TX * S, ty * S), name, font=f, fill=col, anchor="lm")
        b = g.textbbox((TX * S, ty * S), name, font=f, anchor="lm")
        boxes.append([v / S for v in b])
    for i, a in enumerate(boxes):
        assert a[0] >= XL + 20 and a[2] <= W and a[1] >= 0 and a[3] <= H, ("はみ出し", a)
        for b in boxes[i + 1:]:
            assert a[3] <= b[1] or b[3] <= a[1], ("字の重なり", a, b)
    im.resize((W, H), Image.LANCZOS).save(out)

def join(out, files):
    ims = [Image.open(f).convert("RGB") for f in files]
    sep = 36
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
        panel(json.load(open(sys.argv[2]))[int(sys.argv[3])], sys.argv[4])
    else:
        join(sys.argv[2], sys.argv[3:])
