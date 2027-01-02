"""実験。観測専用 / READY通知不可 / 売買未使用。手順CF-2,3: 数える前に AI が見る絵の並べ方と、描く道具(step_cd_draw.py の後の版)。
主に数える行 = step_cf_held.csv の held_main が × の行。時刻順の n 行を、k 枚目に k, k+P, k+2P, k+3P 番目(P = 枚数)。
見る順は 1 回に 6 枚(k, k+w, k+2w…、w = P÷6 の切り上げ)。leak ○ = 自分より前の回か同じ回の絵に、自分の入る時刻より後の足が写る
(後の場面の絵の 1 時間足 60 本が、自分の入る時刻まで届いている)。部品は step_cb_pics.py の card()。入る足より前の分だけを描き、結果は描かない。
  python3 -B step_cf_draw.py --order       # 並び・見る順・leak の一覧(tables/step_cf_order.csv)。絵は描かない
  python3 -B step_cf_draw.py --part 0/8    # 1 回が約 1 分以内。描いてある絵は飛ばす(--force で描き直す)
  python3 -B step_cf_draw.py --list        # 全部描いた後に name, picture, sha256, pos の一覧(足りなければ止まる)
  --only 回-枚目,…(試し。最後の 20 が入る枚は描かない)  --out 場所(既定 docs/research/v7_scenes/step_cf)"""
import argparse
import hashlib
import importlib.util
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("v7cfcd", HERE / "code/step_cd_draw.py")
CD = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(CD)
CB, C, pd, Image, ImageDraw, ImageFont = CD.CB, CD.C, CD.pd, CD.Image, CD.ImageDraw, CD.ImageFont
np = CB.np
PER = 6


def scenes():
    P = pd.read_csv(TAB / "step_bp_main.csv", comment="#", dtype=str, keep_default_na=False)
    H = pd.read_csv(TAB / "step_cf_held.csv", comment="#", dtype=str, keep_default_na=False)[["id", "held_main"]]
    q = P.merge(H, on="id", how="left", validate="1:1"); assert q.held_main.isin(["○", "×"]).all()
    return q[q.held_main == "×"].sort_values(["入る時刻_utc", "id"], kind="stable").to_dict("records")


def layout(n):
    """-> (P, w, [(回, 枚目, 時刻順の番号の一覧)])。回・枚目は 1 から。"""
    P = -(-n // 4); w = -(-P // PER)
    return P, w, [(k % w + 1, k // w + 1, list(range(k, n, P))) for k in range(P)]


def leaks(te, start, batch):
    """te=入る時刻, start=その絵の 1 時間足の最初の足の始まり, batch=回。-> (leak, 写る絵の id の番号 or -1, 時期を問わず後の場面がある)"""
    got = []
    for i in range(len(te)):
        later = (batch <= batch[i]) & (te > te[i])
        hit = np.flatnonzero(later & (start <= te[i]))
        got.append((bool(len(hit)), int(hit[0]) if len(hit) else -1, bool(later.any())))
    return got


def order():
    q = scenes(); P, w, S = layout(len(q))
    m1, _c, d = C.A.load(); D = C.Data.__new__(C.Data); D.d, D.m = d, C.B.arrays(m1)
    te = np.array([C.NS(r["入る時刻_utc"]) for r in q], dtype="datetime64[ns]")
    start = np.array([C.bars(D, "H1", 60, t, False)[4][0] for t in te], dtype="datetime64[ns]")
    assert (start < te).all()
    where = {}
    for b, s, idx in S:
        for pos, i in enumerate(idx, 1): where[i] = (b, s, pos)
    assert len(where) == len(q)
    batch = np.array([where[i][0] for i in range(len(q))]); L = leaks(te, start, batch); bad = CD.last20()
    rows = []
    for i, r in enumerate(q):
        b, s, pos = where[i]; leak, j, any_ = L[i]
        rows.append(dict(id=r["id"], time_rank=i + 1, batch=b, sheet=s, pos=pos, picture=name(b, s), leak="○" if leak else "×",
                         leak_first_id=q[j]["id"] if j >= 0 else "", later_scene_seen="○" if any_ else "×", h1_start_utc=str(start[i])[:16], last20="○" if r["id"] in bad else "×"))
    R = pd.DataFrame(rows).sort_values(["batch", "sheet", "pos"])
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順CF: 見る順と leak。1行=1場面。結果は入っていない。code/step_cf_draw.py --order。\n"
    (TAB / "step_cf_order.csv").write_text(head); R.to_csv(TAB / "step_cf_order.csv", mode="a", index=False)
    print("場面", len(R), "絵", P, "回", w, "回ごとの枚数", R.drop_duplicates("picture").groupby("batch").size().value_counts().to_dict())
    print("leak", R.leak.value_counts().to_dict(), "最後の20のうち leak ○", int(((R.leak == "○") & (R.last20 == "○")).sum()), "時期を問わず後の場面を先に見る行", int((R.later_scene_seen == "○").sum()))


def name(b, s):
    return f"CF_{b:02d}_{s}.png"


def draw(D, group, b, s, P, w):
    CW, CH = CB.CW, CB.CH
    im = Image.new("RGB", (CW * 2, CH * 2 + 26), (255, 255, 255)); g = ImageDraw.Draw(im)
    g.text((8, 4), f"実験・観測専用・入ってよいではない  CF {b}回目・{s}枚目(全{w}回・{P}枚)  入る足より前だけ。結果は描いていない。1場面ずつ「入るか・理由」を書く", font=ImageFont.truetype(C.FONT, 18), fill=C.BLACK)
    for k, r in enumerate(group):
        x, y = (k % 2) * CW, 26 + (k // 2) * CH
        im.paste(CB.card(D, CD.MARK[k], r), (x, y)); g.rectangle([x, y, x + CW - 1, y + CH - 1], outline=C.BLACK, width=3)
    return im.quantize(palette=C.PALIMG, dither=Image.Dither.NONE)


def listing(q, P, w, S, out):
    missing = [name(b, s) for b, s, _ in S if not (out / name(b, s)).is_file()]
    if missing: sys.exit(f"まだ描けていない絵 {len(missing)} 枚: {missing[:5]}")
    rows = []
    for b, s, idx in sorted(S):
        p = (out / name(b, s)).resolve(); sha = hashlib.sha256(p.read_bytes()).hexdigest()
        rel = str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)
        rows += [dict(name=q[i]["id"], picture=rel, sha256=sha, pos=k + 1) for k, i in enumerate(idx)]
    dest = TAB / "step_cf_pics_list.csv" if out.resolve().is_relative_to(ROOT) else out / "step_cf_pics_list.csv"
    pd.DataFrame(rows).to_csv(dest, index=False); print("一覧", len(rows), "行", dest)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--order", action="store_true"); ap.add_argument("--part", default="0/1"); ap.add_argument("--only", default="")
    ap.add_argument("--out", default=str(ROOT / "docs/research/v7_scenes/step_cf")); ap.add_argument("--force", action="store_true"); ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.order: order(); return
    q = scenes(); P, w, S = layout(len(q)); out = Path(a.out)
    if a.list: listing(q, P, w, S, out); return
    if a.only:
        want = [tuple(map(int, x.split("-"))) for x in a.only.split(",")]; bad = CD.last20()
        todo = [x for x in S if (x[0], x[1]) in want]; assert len(todo) == len(want)
        assert not any(q[i]["id"] in bad for _, _, idx in todo for i in idx), "最後の 20 が入る枚は試しに使わない"
    else:
        i, n = map(int, a.part.split("/")); assert 0 <= i < n
        todo = [x for k, x in enumerate(sorted(S)) if k % n == i]
    if not a.force: todo = [x for x in todo if not (out / name(x[0], x[1])).is_file()]
    if not todo: print("描く絵は無い"); return
    t0 = time.time(); D = C.Data([q[i]["id"] for _, _, idx in todo for i in idx], []); t1 = time.time(); out.mkdir(parents=True, exist_ok=True); sizes = []
    for b, s, idx in todo:
        tmp = out / (name(b, s) + ".tmp"); draw(D, [q[i] for i in idx], b, s, P, w).save(tmp, "PNG", compress_level=9)
        assert tmp.stat().st_size <= 300_000, (b, s, tmp.stat().st_size); tmp.replace(out / name(b, s)); sizes.append((out / name(b, s)).stat().st_size)
    print(f"{len(todo)} 枚 読み込み {t1 - t0:.1f}秒 描き {time.time() - t1:.1f}秒 大きさの平均 {sum(sizes) // len(sizes)} 最大 {max(sizes)}", [name(b, s) for b, s, _ in todo[:5]])


if __name__ == "__main__":
    main()
