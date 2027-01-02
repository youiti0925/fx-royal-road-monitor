"""実験。観測専用 / READY通知不可 / 売買未使用。手順 RV(2): 振り返りの絵。1 枚に 4 回。左 = 入る前まで(札)、右 = 入った後(結果が付くまで+2 時間)、下 = そろっていた・足りなかった条件。
負けを先に、時刻の順。本物は全部、作り物は 1 枚だけ。同じ名前では描き直さない。
  python3 -B step_rv_pics.py --作り物 | --許し 王道を1回数えた後"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
import step_rv_tables as R  # noqa: E402
import step_rv_lines as L  # noqa: E402

OUT = ROOT / "docs/research/v7_scenes/step_rv"
P = L.P
WR, HC, HT, HEAD = 820, 760, 130, 90
HB = 84                                   # 1 回ごとの上の 2 行(機械が見つけた場面・AI の目)
LOOKED = R.FOLDER / "LOOKED.csv"           # 読むだけ
L.P.IF_WORDS = True
LIMIT = 90_000
BLACK, RED, GREEN, BLUE, GREY = (0, 0, 0), (221, 0, 0), (0, 128, 0), (26, 79, 208), (110, 110, 110)


def label_place(bbox, x, y, ahead, area, taken):
    """丸の字を置く所。上下 → 左右の順にずらして、先に置いた物と重ならず枠に入る所。-> (中心, 四角)"""
    hit = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    for dy in (-22, 22, -40, 40, -58, 58, -76, 76):
        for dx in (0, 90, -90, 180, -180):
            xy = (min(max(x + dx, area[0] + 72), area[2] - 72), y + ahead * dy); box = bbox(xy)
            if box[1] >= area[1] and box[3] <= area[3] and not any(hit(box, t) for t in taken): return xy, box
    raise ValueError("字を重ねずに置く所がない")


def after_panel(r, m, sc):
    """入った後。足は多すぎる時は 5・15・60 分にまとめる。"""
    im = Image.new("RGB", (WR, HC), (255, 255, 255)); g = ImageDraw.Draw(im); F = P.F
    s = sc["sg"]; E, st, tp = sc["E"], sc["stop"], sc["tp"]; side = "Bid" if s > 0 else "Ask"
    step = next(n for n in (1, 5, 15, 60, 240) if len(m) / n <= 300 or n == 240)
    b = m.groupby(m.t.dt.floor(f"{step}min")).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    px0, px1, py0, py1 = 8, WR - 160, 100, HC - 40
    ln = sc["main_line"]; lv = [ln["at"](P.NS(t), P.NS(t)) for t in b.index]
    lo = min(b.l.min(), st, tp, E); hi = max(b.h.max(), st, tp, E); pad = .06 * (hi - lo); lo, hi = lo - pad, hi + pad
    X = lambda i: px0 + (i + .5) * (px1 - px0) / max(len(b), 30); Y = lambda v: py1 - (v - lo) / (hi - lo) * (py1 - py0)
    bw = max(1, int((px1 - px0) / max(len(b), 30) * .6))
    for i, q in enumerate(b.itertuples()):
        col = P.UP if q.c >= q.o else P.DOWN; x = int(X(i))
        g.line([(x, Y(q.h)), (x, Y(q.l))], fill=col); g.rectangle([x - bw // 2, Y(max(q.o, q.c)), x - bw // 2 + bw - 1, max(Y(min(q.o, q.c)), Y(max(q.o, q.c)) + 1)], fill=col)
    pts = [(X(i), Y(v)) for i, v in enumerate(lv) if lo <= v <= hi]
    if len(pts) > 1: g.line(pts, fill=ln["color"], width=2)
    right = []
    W_ = picture_gate.IF_WORDS
    for v, name, col, kind in ((st, W_["損切り"], RED, "--"), (tp, W_["利確"], GREEN, "--"), (E, W_["入る"], BLUE, "-")):
        P.dashed(g, px0, px1, Y(v), col, kind); right.append([Y(v), f"{name} {v:.3f}", col])
    if len(pts): right.append([Y(lv[-1]) if lo <= lv[-1] <= hi else py0, f"{ln['name']} {lv[-1]:.3f}", ln["color"]])
    for y, it in P.spread(right, py0, py1, 16): g.text((px1 + 6, y), it[1], font=F[13], fill=it[2], anchor="lm")
    end = pd.Timestamp(r["出た時刻"]) if r["出た時刻"] else m.t.iat[-1]; held = m[m.t <= end]
    good = held[side + ("High" if s > 0 else "Low")]; bad = held[side + ("Low" if s > 0 else "High")]
    ig, ib = (good.idxmax(), bad.idxmin()) if s > 0 else (good.idxmin(), bad.idxmax())
    mfe, mae = 100 * s * (good[ig] - E), 100 * s * (bad[ib] - E)
    ix = lambda t: int(b.index.get_indexer([t.floor(f"{step}min")])[0])
    taken = []                                             # 先に置いた字と丸の四角。字はここに重ねない
    if r["出た時刻"]:
        x = X(ix(end)); g.line([(x, py0), (x, py1)], fill=GREY, width=1)
        xy, word = (min(x + 3, px1 - 90), py0 + 2), f"ここで{r['理由']}"; g.text(xy, word, font=F[14], fill=BLACK); taken.append(g.textbbox(xy, word, font=F[14]))
    marks = []
    for k, val, word, col, ahead in ((ig, good[ig], f"一番得 {mfe:+.1f}pips", GREEN, s), (ib, bad[ib], f"一番損 {mae:+.1f}pips", RED, -s)):
        x, y = X(ix(m.t[k])), Y(min(max(val, lo), hi)); g.ellipse([x - 6, y - 6, x + 6, y + 6], outline=col, width=3)
        taken.append((x - 8, y - 8, x + 8, y + 8)); marks.append((x, y, word, col, ahead))
    for x, y, word, col, ahead in marks:
        xy, box = label_place(lambda q: g.textbbox(q, word, font=F[14], anchor="mm"), x, y, ahead, (px0, py0 - 12, px1, py1), taken)
        g.rectangle(box, fill=(255, 255, 255)); g.text(xy, word, font=F[14], fill=col, anchor="mm"); taken.append(box)
    for i in range(0, len(b), max(1, len(b) // 6)): g.text((max(X(i), px0 + 30), py1 + 6), P.jst(b.index[i], "%d日%H:%M"), font=F[11], fill=GREY, anchor="ma")
    minutes = int((end - m.t.iat[0]) / pd.Timedelta(minutes=1)) + 1
    g.text((8, 10), f"入った後({step}分足)  {r['勝ち負け']} {'' if r['勝ち負け'] == 'まだ' else f'{r[chr(112) + chr(105) + chr(112) + chr(115)]:+.1f}pips'}  {r['理由']}まで {minutes}分", font=F[18], fill=RED if r["勝ち負け"] == "負け" else BLACK)
    g.text((8, 40), picture_gate.headline(s, E, st, tp), font=F[14], fill=BLACK)
    g.text((8, 62), "右は結果が付くまで+その後 2 時間。時刻は日本時間。", font=F[12], fill=GREY)
    return im


def wrap(g, text, font, width):
    lines, cur = [], ""
    for ch in text:
        if g.textlength(cur + ch, font=font) > width: lines.append(cur); cur = ""
        cur += ch
    return lines + [cur]


def banner(g, y, W, k, scene_id, looked):
    """1 回の一番上。AI の目が「入らない」の時は、赤の大きい「見送り」。理由は折り返すだけで切らない。"""
    F = P.F; g.text((8, y + 6), f"{k}番  {picture_gate.NOTICE}", font=F[18], fill=BLACK)
    text, skip = picture_gate.ai_eye(looked, scene_id); x = 8
    if skip:
        g.text((x, y + 40), picture_gate.SKIP, font=F[26], fill=RED); x += int(g.textlength(picture_gate.SKIP, font=F[26])) + 16
    for n, s in enumerate(wrap(g, text, F[18], W - x - 12)[:2]): g.text((x, y + 34 + 24 * n), s, font=F[18], fill=RED if skip else BLACK)
    assert len(wrap(g, text, F[18], W - x - 12)) <= 2, (scene_id, "AI の目の文が 2 行に入らない")


def page(no, rows, paths, S, words, fake):
    W = P.W + WR; im = Image.new("RGB", (W, HEAD + len(rows) * (HB + HC + HT)), (255, 255, 255)); g = ImageDraw.Draw(im); F = P.F
    looked = picture_gate.load_looked(LOOKED)
    title = "作り物の値動き(右側と勝ち負けは乱歩。本物ではない)" if fake else f"王道の振り返り {no}"
    g.text((W // 2, 35), title, font=F[40], fill=RED if fake else BLACK, anchor="mm")
    g.text((W // 2, 72), "左 = 本物の場面の、入る時刻より前まで。右 = 入った後。実験・観測専用・入ってよいではない", font=F[16], fill=BLACK, anchor="mm")
    for k, r in enumerate(rows):
        top = HEAD + k * (HB + HC + HT); y = top + HB; sc = S.scene(r["id"])
        banner(g, top, W, k + 1, r["id"], looked)
        im.paste(S.card(k + 1, r["id"]), (0, y)); im.paste(after_panel(r, paths[r["id"]], sc), (P.W, y))
        g.text((W - 8, y + HC + HT - 20), f"組: {r['数える組の名前']}", font=F[16], fill=BLACK, anchor="ra")
        yy = y + HC + 4
        for label, key in (("そろっていた", "aligned"), ("足りなかった", "missing")):
            ls = wrap(g, f"{label}: {words[r['id']][key]}", F[13], W - 16)
            if len(ls) > 3: ls = ls[:3]; ls[-1] = ls[-1][:-12] + " …(表に全部)"
            for s in ls: g.text((8, yy), s, font=F[13], fill=BLACK if key == "aligned" else (150, 0, 0)); yy += 17
        g.text((8, yy), f"上の足: {words[r['id']]['against_higher_tf']}  ファンダ: {words[r['id']]['against_fundamentals']}", font=F[13], fill=BLACK)
        g.rectangle([0, top, W - 1, y + HC + HT - 2], outline=BLACK, width=2)
    return im


def save(im, p):
    """縮めない(縮めると字が読めず、大きさもかえって増える)。色を 32、LIMIT を超えたら 16。-> 大きさ"""
    for colors in (32, 16):
        im.quantize(colors=colors, dither=Image.Dither.NONE).save(p, optimize=True)
        if p.stat().st_size <= LIMIT: break
    return p.stat().st_size


def main():
    argv, part = sys.argv[1:], None
    per = 1 if "--1枚1回" in argv else 4; argv = [x for x in argv if x != "--1枚1回"]      # 90KB 以下にできるのは 1 枚 1 回だけ(4 回は約 230KB)
    if "--ページ" in argv: i = argv.index("--ページ"); part = tuple(map(int, argv[i + 1].split("-"))); argv = argv[:i] + argv[i + 2:]
    # 本番の門は打ったプログラムの名前も調べる。require を書いてあるプログラムだけが PREREG に並ぶ(step_ok_pack.programs)
    a = R.mode(argv); out = a.place or OUT
    if not a.fake: import study_gate; study_gate.require(R.FOLDER.parent / "oudo1")
    made = [a.place / f"TRADES_{R.ROUND}.csv", a.place / f"REVIEW_{R.ROUND}_下書き.csv"] if a.place else []
    if made and all(p.exists() for p in made): files = made      # 置き場にもう表があれば作り直さない(並列で同じファイルを書き合わない)
    else: files, _ = R.tables(True) if a.fake else ((R.FOLDER / f"TRADES_{R.ROUND}.csv", R.FOLDER / f"REVIEW_{R.ROUND}_下書き.csv"), None)
    T, paths = R.trades(a.fake); words = R.read(files[1]).set_index("name").to_dict("index")
    order = T.assign(_k=T["勝ち負け"].map({"負け": 0, "勝ち": 1, "まだ": 2})).sort_values(["_k", "入る時刻", "id"]).to_dict("records")
    pages = [order[i:i + per] for i in range(0, len(order), per)]; total = len(pages)
    if a.fake and not a.place:      # 1 枚だけ。三角を 1 つ、勝ちを 1 つ入れて、描き方を確かめる
        losses = [r for r in order if r["勝ち負け"] == "負け"]; win = next(r for r in order if r["勝ち負け"] == "勝ち"); tri = next(r for r in order if r["id"].endswith("_cf"))
        first = [r for r in losses if r["id"] != tri["id"]][:2] + [tri, win]
        pages = [first]
    todo = [(no, rows) for no, rows in enumerate(pages, 1) if part is None or part[0] <= no <= part[1]]
    S = L.Scenes([r["id"] for _n, rows in todo for r in rows], a.fake); out.mkdir(parents=True, exist_ok=True)
    for no, rows in todo:
        stem = f"RV_FAKE_{'T' if per == 1 else ''}{no:0{4 if per == 1 else 3}d}" if a.place else f"RV_FAKE_{no:02d}" if a.fake else f"RV_T{no:04d}" if per == 1 else f"RV_{no:03d}"; p = out / f"{stem}.png"; v = 2
        if p.exists() and not a.fake: continue
        while p.exists(): p = out / f"{stem}_v{v}.png"; v += 1
        if a.place: p = R.RH.out(a.place, p.name)
        size = save(page(no, rows, paths, S, words, a.fake), p)
        print(p.name, f"{no}/{total}", size, [r["id"] for r in rows], flush=True)


if __name__ == "__main__":
    main()
