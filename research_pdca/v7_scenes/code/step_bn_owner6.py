"""実験。観測専用 / READY通知不可 / 売買未使用。数える前の OK をもらう時に所有者へ見せる見本 6 枚。
選びは先に tables/step_bn_owner6.csv に控えた物(描いた後に替えない)。**入る時刻までに閉じた足だけ**。勝ち負けは読まない。
python3 -B code/step_bn_owner6.py 出す先のフォルダ   (同じ名前があれば止まる)
値段の照らしは 出す先/price_check.csv。"""
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(HERE / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from matplotlib import font_manager
import picture_gate
import step_fh_sheets as FH

JST = np.timedelta64(9, "h")
W = 1150
UP, DOWN, INK, GREY, LINE, BLUE = (10, 138, 58), (204, 34, 34), (20, 20, 20), (120, 120, 120), (200, 140, 0), (30, 80, 200)
STOP = dict(K03="大きな発表の前後", K05="円の介入がありそう", K06="急落・急騰に逆らう", K08="大きい流れに逆らう", K30="入る理由が1つ以下")   # 資料の「この時は入るな」
_f = sorted((f for f in font_manager.findSystemFonts() if "ipag" in f.lower() or "NotoSansCJK" in f), key=lambda f: (not f.lower().endswith("ipagp.ttf"), f))[0]
_c = {}


def F(n):
    if n not in _c: _c[n] = ImageFont.truetype(_f, n)
    return _c[n]


def rd(p): return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")


def jst(t, fmt="%-m/%-d %H:%M"): return pd.Timestamp(np.datetime64(t, "ns") + JST).strftime(fmt)


def wrap(dr, text, font, width):
    out, cur = [], ""
    for tok in re.findall(r"[0-9A-Za-z.]+|.", text):
        if cur and dr.textlength(cur + tok, font=font) > width and tok not in "。、)」":
            out.append(cur); cur = tok
        else:
            cur += tok
    return out + [cur]


def flow_line(k08, answer, side):
    """K08 の理由の文の言葉と K08 の答えから 1 文。日足と4時間足の『流れ』が同じならその向き、そろわず4時間足だけで決める文なら4時間足。"""
    m = re.search(r"日足は流れ(上|下)・並び(.+?)(?:、|でそろわないので)4時間足", k08)
    h = re.search(r"(?:4時間足は|で決める。)流れ(上|下)・並び(.+?)→", k08)
    assert m and h, k08
    word = h[1] if "でそろわないので" in k08 or m[1] == h[1] else "はっきりしない"
    say = {"○": "流れに合う", "×": "流れに逆らう扱い"}.get(answer, "流れに合うかどちらとも言えない")
    text = f"大きい流れ:{word}。この{side}は{say}"
    with_flow = word == ("上" if side == "買い" else "下")
    if answer == "×" and with_flow:
        assert h[2] == ("下" if side == "買い" else "上") or h[2] != word, k08
        text += f"(流れは{word}だが、4時間足の山と谷の並びは{h[2]})"
    assert not (answer == "○" and word != "はっきりしない" and not with_flow), k08
    return word, text


def stops(row, Te):
    """-> 資料の『この時は入るな』に当たる物の言葉。"""
    out = []
    for k, t in STOP.items():
        if row[k] != "×": continue
        if k == "K03":
            m = re.search(r"([A-Za-z0-9一-龠ぁ-んァ-ヶ・]+?)が(\d+/\d+ \d\d:\d\d)\((\d+)分(前|後)に入る\)", row["K03_理由"])
            if m: t += f"({m[3]}分{'後' if m[4] == '前' else '前'}に{m[1].split('。')[-1]}の発表 {m[2]})"
        out.append(t)
    return out


def candles(dr, o, h, l, c, x0, step, Y):
    for k in range(len(c)):
        x = x0 + (k + .5) * step; col = UP if c[k] >= o[k] else DOWN; w = max(1.5, step * .36)
        dr.line([(x, Y(h[k])), (x, Y(l[k]))], fill=col, width=2)
        a, b = sorted((Y(o[k]), Y(c[k])))
        dr.rectangle([x - w, a, x + w, max(b, a + 1)], fill=col)


def axis(dr, ends, x0, step, y, every):
    for k in range(every // 2, len(ends), every):
        x = x0 + (k + .5) * step
        dr.line([(x, y), (x, y + 6)], fill=GREY)
        dr.text((x, y + 8), jst(ends[k]), font=F(20), fill=GREY, anchor="ma")


def tag(dr, x, y, text, col, x1=20, x2=880):
    w = dr.textlength(text, font=F(22))
    x = min(max(x - w / 2, x1), x2 - w)
    dr.rectangle([x - 4, y - 3, x + w + 4, y + 25], fill="white", outline=col, width=2)
    dr.text((x, y), text, font=F(22), fill=col)
    return (x + w / 2, y)


class Data:
    def __init__(self):
        C = FH._load("bn_d65", HERE / "code/step_d65_cols.py")
        self.c = C.Ctx(); self.d, self.NS, self.J = self.c.d, C.NS, C.J
        _ = self.c.S
        self.M = rd(TAB / "step_dw7_main.csv.gz").set_index("id")
        self.T = rd(TAB / "step_ck_items3.csv.gz").set_index("id")
        self.L = pd.read_csv(HERE / "LOOKED.csv", dtype=str, keep_default_na=False).set_index("name")
        self.O = rd(TAB / "step_bn_owner6.csv")
        self.words = rd(TAB / "step_bn_owner6_words.csv").set_index("項目"); assert len(self.words) == 45
        self.ev = rd(TAB / "step_bn_events.csv.gz").set_index("id")

    def bars(self, tf, T, n):
        end = self.d.end[tf]; k = int(np.searchsorted(end, T, "right")); a = max(0, k - n)
        return [np.asarray(v[a:k], float) for v in self.d.arr[tf]], end[a:k], a

    def lines(self, i):
        """-> [(5分足の番号の関数, 抜けた線か)], 斜めか"""
        if i.endswith("_cf"):
            j = i[:-3]; broke_up = self.M.at[i, "向き"] == "買い"
            return [(self.c.tri_fn(j, up), up == broke_up) for up in (True, False)], True
        x, G, B3 = self.c.S[i]; s = self.J.scene(self.d, x, G, B3[i])
        return [(s["fn"], True)], str(s["r"].type) in "12"


def times(T_row, T):
    """表の文から、抜けた足と戻って触れた足の時刻(UTC)。"""
    m = re.search(r"(\d+)/(\d+) (\d\d):(\d\d)に出て", T_row["K28_理由"]); assert m, T_row["K28_理由"]
    y = pd.Timestamp(T).year
    brk = np.datetime64(pd.Timestamp(y, int(m[1]), int(m[2]), int(m[3]), int(m[4])), "ns") - JST
    v = re.search(r"K43_戻って触れた足=(.+)$", T_row["K43_内訳"])[1]
    back = [] if v == "無し" else [np.datetime64(x.split("〜")[0], "ns") for x in v.split(";")]
    return brk, back


def times_(gain, risk):
    """絵に書いた幅どうしを割って、小数 1 けたに四捨五入(切り捨てにしない)。"""
    a, b = Decimal(f"{gain:g}"), Decimal(f"{risk:g}"); assert a >= 2 * b, (gain, risk)
    return (a / b).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def sheet(D, n, i, check):
    r = D.M.loc[i]; row = D.T.loc[i]; T = D.NS(r["入る時刻_utc"]); side = r["向き"]; sg = 1 if side == "買い" else -1
    E, S, P = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
    ok, risk, gain, rr = picture_gate.check(sg, E, S, P)
    brk, back = times(row, T); fns, slant = D.lines(i)
    img = Image.new("RGB", (W, 3200), "white"); dr = ImageDraw.Draw(img)
    # ① 題
    dr.text((20, 14), f"{side}  {jst(T, '%Y-%m-%d %H:%M')}(日本時間)", font=F(38), fill=UP if sg > 0 else DOWN)
    dr.text((20, 62), f"見本 {n}/6。結果はまだ見ていない", font=F(28), fill=INK)
    dr.text((20, 100), "王道/観測専用/売買未使用   " + picture_gate.NOTICE, font=F(20), fill=GREY)
    y = 132
    st = stops(row, T)
    msg = ("資料の『この時は入るな』に当たる:" + "、".join(st) + "(今は止めずに記録だけ)") if st else "資料の『この時は入るな』:当たる物は無い"
    for t in wrap(dr, msg, F(26), W - 44):          # 太字の字形が無いので、色の地で目立たせる
        if st: dr.rectangle([12, y - 4, W - 12, y + 32], fill=(255, 240, 170))
        dr.text((20, y), t, font=F(26), fill=DOWN if st else INK); y += 36
    y += 4
    if not ok:
        dr.text((20, y), picture_gate.headline(sg, E, S, P), font=F(26), fill=DOWN); y += 36
    # ② 大きい流れ
    word, sentence = flow_line(row["K08_理由"], row["K08"], side)
    dr.line([(0, y + 4), (W, y + 4)], fill=GREY, width=2)
    y += 16
    for t in wrap(dr, sentence, F(30), W - 44):
        dr.text((20, y), t, font=F(30), fill=INK); y += 40
    dr.text((20, y), "4時間足(1本=4時間)", font=F(20), fill=GREY)
    (o, h, l, c), ends, _ = D.bars("H4", T, 70)
    top, bot = y + 32, y + 312
    lo, hi = min(l.min(), E), max(h.max(), E); lo, hi = lo - (hi - lo) * .04, hi + (hi - lo) * .12
    Y = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)
    step = 880 / len(c)
    candles(dr, o, h, l, c, 20, step, Y)
    xe = 20 + len(c) * step
    dr.ellipse([xe - 9, Y(E) - 9, xe + 9, Y(E) + 9], outline=BLUE, width=4)
    dr.line([(xe + 12, Y(E)), (xe + 40, Y(E))], fill=BLUE, width=3)
    dr.text((xe + 46, Y(E) - 12), f"今ここ {E:.3f}", font=F(22), fill=BLUE)
    for v in (hi - (hi - lo) * .1, lo + (hi - lo) * .1):
        dr.text((1135, Y(v)), f"{v:.2f}", font=F(20), fill=GREY, anchor="rm")
    axis(dr, ends, 20, step, bot, 18)
    y = bot + 44
    # ③ 5分足
    dr.line([(0, y), (W, y)], fill=GREY, width=2)
    e5 = D.d.end["M5"]
    kb = int(np.searchsorted(e5, brk, "left")); ke = int(np.searchsorted(e5, T, "right"))
    assert e5[kb] == brk, (i, brk, e5[kb])
    nb = int(min(150, max(96, ke - kb + 55)))
    (o, h, l, c), ends, a = D.bars("M5", T, nb)
    idx = np.arange(a, ke)
    vals = [(np.array([float(fn(int(j))) for j in idx]), main) for fn, main in fns]
    kind = "三角の線(上と下)" if len(vals) == 2 else ("斜めの線" if abs(vals[0][0][-1] - vals[0][0][0]) > 5e-4 else "水平の線")
    dr.text((20, y + 12), f"5分足(1本=5分)  入る足まで。オレンジ={kind}", font=F(24), fill=INK)
    top, bot = y + 60, y + 640
    lo, hi = min(l.min(), S, E), max(h.max(), S, E)
    shown = (max(hi, P) - min(lo, P)) <= 2.0 * (hi - lo)
    if shown: lo, hi = min(lo, P), max(hi, P)
    pad = (hi - lo) * .10; lo, hi = lo - pad, hi + pad
    Y = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)
    step = 850 / (len(c) + 2)
    X = lambda k: 20 + (k + .5) * step
    candles(dr, o, h, l, c, 20, step, Y)
    for v, main in vals:
        pts = [(X(k), Y(val)) for k, val in enumerate(v) if lo <= val <= hi]
        if len(pts) > 1: dr.line(pts, fill=LINE, width=4 if main else 3)
    xr = 20 + (len(c) + 2) * step
    boxes = []
    for px, col, head in ((E, BLUE, ["ここで入る", f"{E:.3f}"]),
                          (S, DOWN, ["ここまで逆に行ったら", "負けで終わる", f"{S:.3f} (幅{risk:g}pips)"]),
                          (P, UP, ["ここまで行ったら", "勝ちで終わる", f"{P:.3f} (幅{gain:g}pips)"])):
        hgt = 26 * len(head)
        inside = lo <= px <= hi
        if inside:
            x_from = X(len(c) - 1) if px == E else X(int(len(c) * .55))
            for x in np.arange(x_from, xr, 14): dr.line([(x, Y(px)), (min(x + 9, xr), Y(px))], fill=col, width=3)
            want = Y(px) - hgt / 2
        else:
            want = top - 6 if px > hi else bot - hgt + 6
            head = [("↑ 絵の外(上)" if px > hi else "↓ 絵の外(下)")] + head; hgt += 26
            want = top - 6 if px > hi else bot - hgt + 6
        boxes.append([want, hgt, col, head, Y(px) if inside else None])
    boxes.sort(key=lambda b: b[0])
    cur = top - 8
    for b in boxes: b[0] = max(b[0], cur); cur = b[0] + b[1] + 6
    cur = bot + 10
    for b in reversed(boxes): b[0] = min(b[0], cur - b[1]); cur = b[0] - 6
    for yy, hgt, col, head, ly in boxes:
        if ly is not None: dr.line([(xr, ly), (896, yy + hgt / 2)], fill=col, width=2)
        for k, t in enumerate(head): dr.text((900, yy + 26 * k), t, font=F(22), fill=col)
    # 抜けた・戻った(足の真上か真下に札、矢印で足へ)
    def mark(ks_, text, col, above):
        """札は、札の幅に入る足の全部より外へ置く(足に重ねない)。矢印は ks_ の足の先へ。"""
        tips = [(X(k), Y(h[k]) - 6 if above else Y(l[k]) + 6) for k in ks_]
        w = dr.textlength(text, font=F(22))
        tx = min(max(float(np.mean([t[0] for t in tips])) - w / 2, 20), 870 - w)
        under = [k for k in range(len(c)) if tx - 10 <= X(k) <= tx + w + 10] + list(ks_)
        ty = min(Y(h[k]) for k in under) - 56 if above else max(Y(l[k]) for k in under) + 32
        ty = min(max(ty, top - 10), bot - 28)
        base = ty + 26 if above else ty - 4
        for cx, tip in tips:
            dr.line([(tx + w / 2, base), (cx, tip)], fill=col, width=3)
            ang = np.arctan2(tip - base, cx - (tx + w / 2))
            dr.polygon([(cx, tip)] + [(cx - 14 * np.cos(ang + t), tip - 14 * np.sin(ang + t)) for t in (.45, -.45)], fill=col)
        tag(dr, tx + w / 2, ty, text, col)

    mark([kb - a], "ここで抜けた", INK, sg > 0)
    if back:
        ks_ = []
        for t in back:
            k = int(np.searchsorted(e5, t, "left")) - a
            assert e5[k + a] == t, (i, t)
            ks_.append(k)
        mark(ks_, "線に戻った" if len(ks_) == 1 else f"線に戻った({len(ks_)}回)", INK, sg < 0)
    axis(dr, ends, 20, step, bot + 14, max(24, len(c) // 4))
    y = bot + 66
    dr.text((20, y), f"利確を決めた線:{r['利確の種類']}   利確の幅は損切りの {times_(gain, risk)} 倍", font=F(24), fill=INK); y += 34
    if row["K57"] == "×" and "小さい山谷" in r["利確の種類"]:
        dr.text((20, y), f"(利確の線「{r['利確の種類']}」は、大きい節目ではない)", font=F(24), fill=INK); y += 34
    if not back:
        dr.text((20, y), "線へは、まだ戻っていない。", font=F(24), fill=INK); y += 34
    dr.text((20, y), "1pips=0.01円。緑=上げ、赤=下げ。時刻は日本時間(足の終わり)。", font=F(20), fill=GREY); y += 36
    # ④ ○×
    dr.line([(0, y), (W, y)], fill=GREY, width=2); y += 14
    ks = list(STOP) + [k for k in D.words.index if k not in STOP]
    vals_k = {k: ("まだ" if k == "K59" else row[k]) for k in ks}
    assert len(ks) == 45 and all(v in ("○", "×", "まだ", "分からない", "対象外") for v in vals_k.values()), (i, vals_k)
    groups = [("○", [k for k in ks if vals_k[k] == "○"], UP, (235, 247, 238), "○の文"),
              ("×", [k for k in ks if vals_k[k] == "×"], DOWN, (252, 236, 236), "×の文"),
              ("どちらとも言えない", [k for k in ks if vals_k[k] not in ("○", "×")], GREY, (240, 240, 240), "名詞")]
    dr.text((20, y), "条件の○×(資料の45個)  " + "・".join(f"{g[0]} {len(g[1])}" for g in groups), font=F(28), fill=INK); y += 46
    for title, items, col, bg, form in groups:
        rows_ = (len(items) + 1) // 2; hgt = 44 + 30 * rows_ + 8
        dr.rectangle([12, y, W - 12, y + hgt], fill=bg, outline=col, width=3)
        head = f"{title}  {len(items)}個" + ("(分からない・まだ・この場面に関係ない)" if title.startswith("ど") else "")
        dr.text((24, y + 10), head, font=F(26), fill=col if title != "どちらとも言えない" else INK)
        for m_, k in enumerate(items):
            cx, cy = 24 + 558 * (m_ % 2), y + 46 + 30 * (m_ // 2)
            t = "・" + D.words.at[k, form]
            assert dr.textlength(t, font=F(22)) <= 550, t
            dr.text((cx, cy), t, font=F(22), fill=INK)
            if k in STOP: dr.line([(cx, cy + 26), (cx + dr.textlength(t, font=F(22)), cy + 26)], fill=INK, width=2)
        y += hgt + 10
    # ⑤ 感想
    enter, why = D.L.at[i, "enter"], D.L.at[i, "reason"]
    y += 6
    lines_ = wrap(dr, "理由 " + why, F(26), W - 60)
    hgt = 52 + 34 * len(lines_)
    dr.rectangle([12, y, W - 12, y + hgt], outline=INK, width=3)
    dr.text((24, y + 10), f"AI が絵を見た感想:{'入る' if enter == 'yes' else '入らない'}", font=F(30), fill=INK if enter == "yes" else DOWN)
    for k, t in enumerate(lines_): dr.text((24, y + 50 + 34 * k), t, font=F(26), fill=INK)
    y += hgt + 8
    m = re.search(r"(上げ|下げ)の流れ", why)
    if m and word != m[1][0]:
        dr.text((20, y), f"(感想の『{m[0]}』は上の5分足の絵の中の動き。大きい流れは{word})", font=F(22), fill=INK); y += 34
    y += 4
    dr.text((20, y), "感想が『入らない』の場面も、勝ち負けを比べるために数える。", font=F(22), fill=INK); y += 44
    # 値段の照らし
    chk = [("入る", r["入る値段"], E), ("損切り", r["損切り"], S), ("利確", r["利確"], P)]
    if len(vals) == 1:
        at_b = float(vals[0][0][kb - a])
        if i in D.ev.index: chk.append(("線(抜けた足の所)/抜けの表 step_bn_events", D.ev.at[i, "line_px"], at_b))
    else:
        want = re.search(r"線([0-9.]+)を", row["K33_理由"])[1]
        now = float([fn for fn, main in fns if main][0](ke))          # 文の値段は、入った時の線の値段
        chk.append(("線(入った時の所)/K33の理由の文", want, now))
    for name, want, got in chk:
        check.append(dict(id=i, 見本=n, 項目=name, 表の値=want, 絵の値=f"{got:.3f}", 合う="○" if abs(float(want) - got) < 0.0015 else "×"))
    check.append(dict(id=i, 見本=n, 項目="抜けた足の時刻(日本時間)/K28の理由の文", 表の値=jst(brk), 絵の値=jst(e5[a + (kb - a)]), 合う="○"))
    check.append(dict(id=i, 見本=n, 項目="利確の幅÷損切りの幅/表の倍率", 表の値=r["倍率"], 絵の値=str(times_(gain, risk)), 合う="○" if abs(float(r["倍率"]) - gain / risk) < 0.006 else "×"))
    check.append(dict(id=i, 見本=n, 項目="○×の数", 表の値="45", 絵の値="+".join(str(len(g[1])) for g in groups), 合う="○" if sum(len(g[1]) for g in groups) == 45 else "×"))
    return img.crop((0, 0, W, y))


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    D = Data(); check = []
    order = D.O.assign(n=D.O["順番"].astype(int)).sort_values("n")
    for n, i in enumerate(order.id, 1):
        p = out / f"OWN_{n:02d}_v3.png"
        assert not p.exists(), f"同じ名前がある: {p}"
        sheet(D, n, i, check).convert("P", palette=Image.ADAPTIVE, colors=160).save(p, optimize=True)
        print(p, i, p.stat().st_size // 1024, "KB")
    C = pd.DataFrame(check); assert not (out / "price_check_v3.csv").exists(); C.to_csv(out / "price_check_v3.csv", index=False); print(C.to_string())


if __name__ == "__main__":
    main(sys.argv[1])
