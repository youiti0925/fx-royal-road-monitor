"""実験。観測専用 / READY通知不可 / 売買未使用。手順CD: 数える前に AI が見る絵を全部描く道具。主に数える 1,563 行を時刻の順に 4 場面ずつ(391 枚)。
部品は step_cb_pics.py の card()。入る足より前の分だけを描き、結果は描かない。倍率の文は card() の中で scripts/picture_gate を使う。
  python3 -B step_cd_draw.py --part 0/6      # 1 回が約 1 分以内。0/6〜5/6 を順に。描いてある絵は飛ばす(--force で描き直す)
  python3 -B step_cd_draw.py --list          # 全部描いた後に name, picture, sha256, pos の一覧を書く(足りなければ止まる)
  --shuffle 種(行を混ぜる。描く時と --list で同じ物を渡す。混ぜた時は別の --out にする)
  --out 場所(既定 docs/research/v7_scenes/step_cd)  --limit N(試し。最後の 20 が入る枚は飛ばす)"""
import argparse
import hashlib
import importlib.util
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("v7cdcb", HERE / "code/step_cb_pics.py")
CB = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(CB)
C, pd, Image, ImageDraw, ImageFont = CB.C, CB.pd, CB.Image, CB.ImageDraw, CB.ImageFont
MARK = "①②③④"


def sheets(shuffle=None):
    """shuffle=None は時刻の順。数字を渡すと、その種で行を混ぜる(時刻の順だと、後の場面の絵に前の場面の入った後の足が写るため)。"""
    q = CB.scenes_1563().sort_values(["入る時刻_utc", "id"], kind="stable").to_dict("records")
    assert len(q) == 1563
    if shuffle is not None: q = [q[k] for k in CB.np.random.RandomState(shuffle).permutation(len(q))]
    return [q[i:i + 4] for i in range(0, len(q), 4)]


def last20():
    line = next(x for x in (HERE / "FINAL32.md").read_text().splitlines() if x.startswith("- 最後の 20"))
    got = set(re.findall(r"\b(?:X|R|BL)\d{4}\b", line)); assert len(got) == 20
    return got


def name(s):
    return f"CD_{s + 1:03d}.png"


def draw(D, group, s, total):
    CW, CH = CB.CW, CB.CH
    im = Image.new("RGB", (CW * 2, CH * 2 + 26), (255, 255, 255)); g = ImageDraw.Draw(im)
    g.text((8, 4), f"実験・観測専用・入ってよいではない  CD {s + 1}/{total}  入る足より前の足だけ。結果は描いていない。1場面ずつ「入るか・理由」を書く", font=ImageFont.truetype(C.FONT, 18), fill=C.BLACK)
    for k, r in enumerate(group):
        x, y = (k % 2) * CW, 26 + (k // 2) * CH
        im.paste(CB.card(D, MARK[k], r), (x, y)); g.rectangle([x, y, x + CW - 1, y + CH - 1], outline=C.BLACK, width=3)
    return im.quantize(palette=C.PALIMG, dither=Image.Dither.NONE)


def listing(S, out):
    missing = [name(s) for s in range(len(S)) if not (out / name(s)).is_file()]
    if missing: sys.exit(f"まだ描けていない絵 {len(missing)} 枚: {missing[:5]}")
    rows = []
    for s, group in enumerate(S):
        p = (out / name(s)).resolve(); sha = hashlib.sha256(p.read_bytes()).hexdigest()
        rel = str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)
        rows += [dict(name=r["id"], picture=rel, sha256=sha, pos=k + 1) for k, r in enumerate(group)]
    dest = TAB / "step_cd_pics_list.csv" if out.resolve().is_relative_to(ROOT) else out / "step_cd_pics_list.csv"
    pd.DataFrame(rows).to_csv(dest, index=False); print("一覧", len(rows), "行", dest)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--part", default="0/1"); ap.add_argument("--out", default=str(ROOT / "docs/research/v7_scenes/step_cd"))
    ap.add_argument("--limit", type=int, default=0); ap.add_argument("--force", action="store_true"); ap.add_argument("--list", action="store_true"); ap.add_argument("--shuffle", type=int, default=None)
    a = ap.parse_args(); S = sheets(a.shuffle); out = Path(a.out)
    if a.list: listing(S, out); return
    i, n = map(int, a.part.split("/")); assert 0 <= i < n
    todo = [s for s in range(len(S)) if s % n == i]
    if a.limit:
        bad = last20(); todo = [s for s in todo if not bad & {r["id"] for r in S[s]}][:: max(1, len(todo) // (a.limit + 1))][1:a.limit + 1]
    if not a.force: todo = [s for s in todo if not (out / name(s)).is_file()]
    if not todo: print("描く絵は無い"); return
    t0 = time.time(); D = C.Data([r["id"] for s in todo for r in S[s]], []); t1 = time.time(); out.mkdir(parents=True, exist_ok=True); sizes = []
    for s in todo:
        tmp = out / (name(s) + ".tmp"); draw(D, S[s], s, len(S)).save(tmp, "PNG", compress_level=9)
        assert tmp.stat().st_size <= 300_000, (s, tmp.stat().st_size); tmp.replace(out / name(s)); sizes.append((out / name(s)).stat().st_size)
    print(f"{len(todo)} 枚 読み込み {t1 - t0:.1f}秒 描き {time.time() - t1:.1f}秒 大きさの平均 {sum(sizes) // len(sizes)} 最大 {max(sizes)}", [name(s) for s in todo[:5]])


if __name__ == "__main__":
    main()
