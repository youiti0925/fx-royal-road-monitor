"""実験。観測専用 / READY通知不可 / 売買未使用。手順FR4: 設計役が確かめた例が 2 つに足りない項目の絵。勝ち負けは読まない。
場面は主の行(伏せた行と FINAL32 を除く)から、id の sha256 の小さい順(良い例を選ばない)。描き方は step_fj3_pics と step_fj_pics の物。
python3 -B code/step_fr4_pics.py 下書きのフォルダ   (下書きを開いて見てから docs/research/v7_scenes/step_fr/ へ写す)"""
import csv, hashlib, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]
sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG
import step_fj3_pics as F
import step_fj_pics as P
np, pd, plt, Image, T = F.np, F.pd, F.plt, F.Image, F.T
WANT = [("K20", "○", 2), ("K27", "○", 2), ("K28", "○", 2), ("K36", "×", 2), ("K40", "○", 2), ("K41", "×", 2), ("K42", "○", 2), ("K42", "×", 2),
        ("K43", "○", 2), ("K43", "×", 2), ("K45", "○", 2), ("K53", "○", 2)]
LINE_ONLY = {"K41", "K42", "K43"}                      # K41・K42 の三角は直している途中。K43 の描き方は線の場面だけ
FJ2 = {"K20", "K43", "K45", "K53"}
PAGES = [4, 4, 4, 4, 4, 4]


def main(out):
    out = Path(out); (out / "cells").mkdir(parents=True, exist_ok=True)
    B = F.Book("/tmp/claude-0/s/297670254253/scratchpad/fr4/ans.pkl"); X = B.X
    ban = set(re.findall(r"(?:BL|R|X)\d{4}", (H / "FINAL32.md").read_text(encoding="utf-8")))
    with open(T / "step_fr4_cover.csv", encoding="utf-8") as h:
        seen = {(r["項目"], r["場面"]) for r in csv.DictReader(x for x in h if not x.startswith("#")) if r["数える印(一番新しい記録の時)"] == "1" and r["場面の取り方"] != "文"}
    order = sorted((i for i in B.ids if i.split("_")[0] not in ban), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    log = []
    for k, a, n in WANT:
        got = 0
        for i in order:
            if got == n: break
            if B.ans(k, i) != a or (k, i) in seen or (k in LINE_ONLY and B.main.at[i, "形"] != "e2"): continue
            p = out / "cells" / f"{k}_{i}.png"; meta = p.with_suffix(".txt")   # 途中で止まっても、描いたマスは使い回す
            if meta.exists(): log.append((k, i, a, meta.read_text(encoding="utf-8"), p)); got += 1; continue
            try:
                if k in FJ2:
                    fig, reason, ans = P.FN[k](X, i)
                    if ans != a: plt.close(fig); print("描く道具の表の答えが違う", k, i, a, ans); continue
                    r, Te, sg, E, st, tp = X.row(i)
                    fig.text(.012, .99, f"{k} = {a}   {i}({'三角' if r['形'] == 'c_cf' else '線'}・{r['向き']})入る {str(Te)[:16].replace('T', ' ')} UTC   実験・観測専用・入ってよいではない", fontsize=13, fontweight="bold", va="top")
                    fig.text(.012, .945, "理由: " + reason, fontsize=11, va="top")
                    fig.text(.012, .895 if "\n" not in reason else .875, PG.headline(sg, E, st, tp), fontsize=9.5, va="top")
                else:
                    c = F.Cell(B, k, i); F.__dict__[k.lower()](c); fig = c.finish(); reason = c.why
                fig.savefig(p, dpi=85); plt.close(fig); meta.write_text(reason, encoding="utf-8")
            except Exception as e:
                plt.close("all"); print(k, i, "描けない:", type(e).__name__, str(e)[:150]); continue
            log.append((k, i, a, reason, p)); got += 1
        if got < n: print(k, a, "足りない", got, "/", n)
    s = 0; rows = []
    for no, size in enumerate(PAGES, 1):
        part = log[s:s + size]; s += size
        if not part: break
        ims = [Image.open(q[4]).convert("RGB") for q in part]; w = max(m.width for m in ims); hh = max(m.height for m in ims)
        page = Image.new("RGB", (w * 2 + 6, (hh + 6) * ((len(ims) + 1) // 2)), "#555")
        for j, m in enumerate(ims):
            cell = Image.new("RGB", (w, hh), "white"); cell.paste(m, (0, 0)); page.paste(cell, ((w + 6) * (j % 2), (hh + 6) * (j // 2)))
        path = out / f"FR4_{no:02d}.png"
        for colors in (96, 48, 32, 16):
            page.quantize(colors).save(path, optimize=True)
            if path.stat().st_size <= 300_000: break
        print(path.name, path.stat().st_size // 1000, "KB", [(q[0], q[1], q[2]) for q in part])
        rows += [(q[0], q[1], q[2], path.name, q[3].replace("\n", " ")) for q in part]
    with open(out / "list.csv", "w", encoding="utf-8") as h:
        w_ = csv.writer(h); w_.writerow(["項目", "id", "答え", "絵", "理由"]); w_.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1])
