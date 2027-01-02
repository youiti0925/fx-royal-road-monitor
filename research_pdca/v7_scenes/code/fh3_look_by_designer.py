"""実験・観測専用。案の比べに足した 659 場面を見た記録を付ける道具(設計した AI 用。fh2_look_by_designer.py と同じ形)。勝ち負けは読まない。王道の数える回(LOOKED.csv)とは別に LOOKED_FH3.csv へ書く。
next 数      まだ見ていない紙を、scratchpad/fh3_out から docs へ移して場所を出す(番号の順。最後に見る 20 場面の紙も飛ばさない。飛ばすと後の紙で先が見える。○× は描いていないので直しには使えない)
add         標準入力「紙.場所 y|n 見えた事」を LOOKED.csv に足す(紙の 6 場面がそろっていない・理由が短い・同じ文は止まる)
count       何枚・何場面を見たか"""
import csv, hashlib, re, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; DOC = R / "docs/research/v7_scenes/step_fh3"; SRC = Path("/tmp/claude-0/s/297670254253/scratchpad/fh3_out"); OUT = H / "LOOKED_FH3.csv"
sys.path.insert(0, str(R / "scripts"))
plan = {}
for r in csv.DictReader(l for l in open(H / "tables/step_fh3_list.csv", encoding="utf-8") if not l.startswith("#")): plan.setdefault(int(r["枚"]), {})[int(r["場所"])] = r["name"]
line = next(v for v in (H / "FINAL20B.md").read_text(encoding="utf-8").split("\n") if v.startswith("- 20 場面:")); last = set(re.findall(r"\b(?:BL|R|X)\d{4}(?:_cf)?", line)); assert len(last) == 20
late = {n for n, v in plan.items() if any(i in last for i in v.values())}; assert not late, late
rows = list(csv.DictReader(open(OUT, encoding="utf-8"))) if OUT.exists() else []
have = {r["name"] for r in rows}; seen = {n for n, v in plan.items() if all(i in have for i in v.values())}


def pic(n, d): return sorted(d.glob(f"FH3_{n:04d}*.png"), key=lambda p: (len(p.stem), p.stem))


cmd = sys.argv[1]
if cmd == "count":
    print("見た紙", len(seen), "/", len(plan), " 場面", len(have), "/", sum(map(len, plan.values())), " 入る", sum(r["enter"] == "yes" for r in rows), " 入らない", sum(r["enter"] == "no" for r in rows), " 最後の 20 が載る紙の残り", len(late - seen))
elif cmd == "next":
    k = int(sys.argv[2]); got = []
    for n in sorted(plan):
        if n in seen or len(got) >= k: continue
        if not pic(n, DOC):
            p = pic(n, SRC)
            if not p: break
            shutil.copy2(p[-1], DOC / p[-1].name)
        got.append(str(pic(n, DOC)[-1]))
    print("\n".join(got) or "出せる紙が無い")
elif cmd == "add":
    new = {}; words = {r["reason"] for r in rows}
    for v in sys.stdin.read().strip().split("\n"):
        m = re.fullmatch(r"(\d+)\.(\d) ([yn]) (.+)", v.strip()); assert m, v
        n, s, e, why = int(m[1]), int(m[2]), m[3], m[4].strip(); i = plan[n][s]
        assert i not in have, f"{v}: もう書いてある"; assert len(why) >= 20, f"短い: {v}"; assert why not in words, f"同じ文: {v}"; words.add(why); p = pic(n, DOC)[-1]
        new.setdefault(n, {})[s] = dict(name=i, picture=str(p.relative_to(R)), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), enter={"y": "yes", "n": "no"}[e], reason=why)
    for n, v in new.items(): assert set(v) == set(plan[n]), f"紙 {n}: 場所がそろわない {sorted(v)} / {sorted(plan[n])}"
    rows += [v[s] for v in new.values() for s in sorted(v)]
    with open(OUT, "w", encoding="utf-8", newline="") as f: w = csv.DictWriter(f, ["name", "picture", "sha256", "enter", "reason"], lineterminator="\n"); w.writeheader(); w.writerows(rows)
    print("足した", sum(map(len, new.values())), " 合計", len(rows))
