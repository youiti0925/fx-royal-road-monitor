"""実験。観測専用 / READY通知不可 / 売買未使用。手順CS の絵: 上に今の場面、下に表し方 4 つ(骨組み・勢い・向き・言葉)の上から 3 つ。勝ち負けは出さない。
相手の選び方は step_cs_near.Near(追記8)。終わりの時刻は作り物(入って6時間後)。相手にも FINAL32.md の最後の 20 個を出さない。
python3 -B step_cs_pics.py 1 2 ..(くじの何番目を描くか)"""
import importlib.util
import re
import sys
import types
from pathlib import Path
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parents[1]
def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
N = _load("v7cspn", HERE / "code/step_cs_near.py"); P = _load("v7cspp", HERE / "code/step_cq_pics.py")
Q, np, pd, TAB = N.Q, N.np, N.pd, N.TAB
CH, F, RED, BLACK = P.CH, P.F, P.RED, P.BLACK
DOCS = HERE.parents[1] / "docs/research/v7_scenes"
OUT = DOCS / "step_cs"
SEED, CW, CHH, HEAD = 20270113, 800, 400, 78
ID = r"(?<![A-Z0-9])(?:X|R|BL)\d{4}(?!\d)"


def shown():
    """これまでのくじの表と、絵の名前に出た番号。"""
    got = set()
    for f in TAB.glob("*sample*.csv"):
        if not f.name.startswith("step_cs"): got |= set(re.findall(ID, f.read_text()))
    for f in DOCS.rglob("*.png"):
        if f.parent != OUT: got |= set(re.findall(ID, f.name))
    return got


def main(nos):
    final = P.CO.FINAL; assert len(final) == 20
    near = N.Near(points=P.CO.CJF["Lines"]()); ends = N.fake_ends(); ends = ends[~ends.index.isin(final)]
    R = Q.read("step_cq_ways.csv.gz").set_index("id"); W = Q.read("step_cs_words.csv.gz").set_index("id")
    R["words"] = W.words5.reindex(R.index).where(lambda v: v != "", R.words)
    S = types.SimpleNamespace(R=R, pts=near.L.pts); K = CH.bars()
    old = shown() | final
    got = {i: {m: near.near(i, m, ends) for m in N.METHODS} for i in near.ids if i not in old}
    z = sorted(i for i, v in got.items() if all(g is not None and len(g) == N.N for g in v.values()))
    picks = list(np.array(z)[np.random.RandomState(SEED).choice(len(z), 4, replace=False)])
    (TAB / "step_cs_sample.csv").write_text(f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順CS の絵のくじ。種 {SEED}。これまでのくじ・絵の名前の番号と最後の 20 個を外し、4 つとも 20 個そろう {len(z)} 行から 4。\nid\n" + "\n".join(picks) + "\n")
    sc = {m: None for m in N.METHODS}
    for no in nos:
        i = str(picks[no - 1]); sc = {m: dict(zip(near.ids, near.scores(i, m))) for m in N.METHODS}
        def nums(j):
            return f"骨組み {sc['骨組み'][j]:.0f}%  勢い {sc['勢い'][j]:.0f}%  向き {sc['向き'][j]:.0f}/12  言葉 {sc['言葉'][j]:.0f}/5"
        im = Image.new("RGB", (CW * 4, HEAD + CHH * 4), (255, 255, 255)); g = ImageDraw.Draw(im)
        g.text((8, 6), f"実験・観測専用・入ってよいではない  {i} に似た場面(表し方 4 つ、上から 3 つ)  入る時刻までの足だけ。売りは上下を裏返し、上が入る向き。言葉は左端が「手前」(Aの前24本)", font=F[20], fill=BLACK)
        P.card(g, K, S, i, (1200, HEAD, 2000 - 1, HEAD + CHH - 4), ("今の場面", "言葉: 手前 → A→B → B→C → C→D の順"))
        for col, m in enumerate(N.METHODS):
            g.text((col * CW + 400, 46), f"{m}で似ている順", font=F[20], fill=RED, anchor="ma")
            for n, (j, _v) in enumerate(got[i][m][:3]):
                y = HEAD + CHH * (n + 1)
                P.card(g, K, S, j, (col * CW, y, col * CW + CW - 1, y + CHH - 4), (f"{m} {n + 1}番", nums(j)))
        OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"CS_{i}.png"
        im.quantize(32, dither=Image.Dither.NONE).save(p, "PNG", compress_level=9)
        print(p.name, p.stat().st_size, " | ".join(m + " " + " ".join(f"{j}:{v:.0f}" for j, v in got[i][m][:3]) for m in N.METHODS))
    # 20 個の中身(全場面。相手を減らさない素の道具で)
    if nos[0] == 1:
        ends = N.fake_ends(); top = {"向き": 12, "言葉": 5}
        for m in N.METHODS:
            lo, hi, full, cut, age = [], [], [], [], []
            for i in near.ids:
                v = near.near(i, m, ends)
                if v is None or len(v) < N.N: continue
                s = [x for _j, x in v]; hi.append(s[0]); lo.append(s[-1]); full.append(sum(x == top.get(m) for x in s))
                age.append(np.median([(near.t[near.pos[i]] - near.t[near.pos[j]]).astype(int) / 1440 for j, _x in v]))
                if m in top:
                    every = near.near(i, m, ends, 10000); cut.append((sum(x == s[-1] for _j, x in every), sum(x == s[-1] for x in s)))
            line = f"{m}: 1番の点 中央 {np.median(hi):.1f} / 20番の点 中央 {np.median(lo):.1f} / 相手が何日前か 中央 {np.median(age):.0f}"
            if cut: c = np.array(cut); line += f" / 全部一致の数 中央 {np.median(full):.0f} / 20番と同じ点の候補 中央 {np.median(c[:,0]):.0f}日分のうち {np.median(c[:,1]):.0f}個を新しい順で採る"
            print(line)


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]])
