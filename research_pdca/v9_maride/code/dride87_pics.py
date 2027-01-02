"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
短い箱(2・3 本)の a(B001〜)と入り直し(R001〜)を入る所まで描く。絵の作りは dride86 の A・Q と同じ(損切りを描くので scripts/picture_gate を使う)。
  python -B research_pdca/v9_maride/code/dride87_pics.py b|r 最初 最後"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride86_pics as p86  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402,F401
import dride87_scenes as s87  # noqa: E402

DOC = p86.sc.ROOT / "docs/research/v9_maride/dride87"


def main():
    kind, a0, z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    DOC.mkdir(parents=True, exist_ok=True)
    p86.DOC = p86.p85.DOC = DOC
    if kind == "b":
        rows, m1, _, _ = s87.a_trades()
        for i in range(a0, min(z, len(rows))):
            p86.draw_a(f"B{i + 1:03d}", dict(rows[i], box=f"短い箱 {rows[i]['box']}"), m1)
        total, pat = len(rows), "B*.png"
    else:
        b = s87.build()
        rows = s87.pictures(b)
        for q in rows[a0:z]:
            p86.p85.draw(q, b["stopped"][q["name"]], b["m1"], b["prior"])
        total, pat = len(rows), "R*.png"
    files = list(DOC.glob(pat))
    print(kind, "planned", total, "| files", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
