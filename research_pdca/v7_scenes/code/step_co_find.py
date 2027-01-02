"""実験。観測専用 / READY通知不可 / 売買未使用。手順CO: step_cj_find をそのまま読み込み、線の点の表だけ step_co_points にする(三角は step_cj_tri のまま)。
FINAL32.md の「最後の 20 個」は、今の場面にも相手の絵にも出さない(先に見る 12 個は使ってよい組)。勝ち負けは計算しない・出さない。
python3 -B step_co_find.py <id>.. / --sample / --count"""
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
src = (HERE / "code/step_cj_find.py").read_text()
for a, b in (('"step_cj_points.csv.gz"', '"step_co_points.csv.gz"'), ('"docs/research/v7_scenes/step_cj"', '"docs/research/v7_scenes/step_co"'), ('f"CJ_{i}.png"', 'f"CO_{i}.png"')):
    assert src.count(a) == 1, a; src = src.replace(a, b)
CJF = dict(__name__="v7cofind", __file__=str(HERE / "code/step_cj_find.py")); exec(compile(src, "cj_find", "exec"), CJF)
np, pd, read, TAB = CJF["np"], CJF["pd"], CJF["read"], CJF["TAB"]
FINAL = set(re.findall(r"\b(?:X|R|BL)\d{4}\b", "\n".join(v for v in (HERE / "FINAL32.md").read_text().splitlines() if v.startswith("- 最後の"))))
Book = CJF["Book"]
SEED = 20270108                                   # くじの種。引く前に決めた


class NoFinal(Book):
    def near(self, i, n=CJF["NEAR"]):
        """最後の 20 個と、A と B が同じ足(比べられない)の場面は相手に出さない。"""
        out = FINAL | self.same_ab()
        return [g for g in Book.near(self, i, n + len(out)) if g[0] not in out][:n]

    def same_ab(self):
        p = self.lines.pts
        return set(p.id[(p.src == "行") & (p.ok == "○") & (p.A_t == p.B_t)])


def moved_ids():
    """CJ で B が表の抜けより前だった主の線の行 と、抜けの足が同じ主の線の行。"""
    main = set(read("step_bp_main.csv").query("形 == 'e2'").id)
    cj = read("step_cj_points.csv.gz").set_index("id"); co = read("step_co_points.csv.gz").set_index("id"); ca = read("step_ca_entry.csv.gz").set_index("id")
    m = sorted(i for i in main if cj.B_t[i] and cj.B_t[i] < ca.brk_fix[i])
    same = sorted(i for i in main if co.old_break_t[i] and co.old_break_ago_bars[i] == co.break_ago_bars[i])
    return m, same


def sample(bk):
    m, same = moved_ids(); rs = np.random.RandomState(SEED); got = []
    for label, ids, n in (("ずれていた", m, 6), ("ずれていない", same, 4)):
        z = [i for i in ids if i not in FINAL and i in bk.tr.index]
        got += [dict(id=z[k], kind=label) for k in rs.choice(len(z), n, replace=False)]
    head = f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順CO の絵のくじ。種 {SEED}。ずれていた {len(m)} 行から 6、抜けの足が同じ {len(same)} 行から 4。FINAL32.md の最後の 20 個を外す。\n"
    path = TAB / "step_co_sample.csv"; path.write_text(head); pd.DataFrame(got).to_csv(path, mode="a", index=False)
    return [g["id"] for g in got]


def count(bk):
    """主の線の行ごと: 24 時間以上前・似ている 70% 以上の相手が何日分あるか。CJ の点と CO の点を並べる。"""
    ids = read("step_bp_main.csv").query("形 == 'e2'").id.values
    new = bk.lines
    for a, b in (('"step_co_points.csv.gz"', '"step_cj_points.csv.gz"'),): ns = dict(__name__="v7cocj0", __file__=CJF["__file__"]); exec(compile(src.replace(a, b), "cj0", "exec"), ns)
    old = ns["Lines"]()
    kind = new.pts.kind
    out = {}
    for name, S in (("CJ", old), ("CO", new)):
        inpool = np.isin(S.ids, bk.tr.index.values); days = S.t.astype("datetime64[D]"); got = {}
        for i in ids:
            v, _w = S.score(i); k = int(np.flatnonzero(S.ids == i)[0])
            ok = inpool & (S.t < S.t[k] - np.timedelta64(24, "h")) & (v >= 70)
            got[i] = len(np.unique(days[ok]))
        out[name] = pd.Series(got)
    for kd in ("水平", "首", "斜め"):
        z = [i for i in ids if kind[i] == kd]
        print(kd, len(z), "行", "  ".join(f"{n}: まん中 {out[n][z].median():.0f}日 / 平均 {out[n][z].mean():.1f}日 / 0日 {int((out[n][z] == 0).sum())}行 / 合計 {int(out[n][z].sum())}" for n in ("CJ", "CO")))
    print("全部", len(ids), "  ".join(f"{n}: まん中 {out[n].median():.0f}日 / 0日 {int((out[n] == 0).sum())}行 / 合計 {int(out[n].sum())}" for n in ("CJ", "CO")), " 増えた行", int((out["CO"] > out["CJ"]).sum()), "減った行", int((out["CO"] < out["CJ"]).sum()))


def main():
    arg = sys.argv[1:]; bk = NoFinal(TAB / "step_co_results.csv")
    if arg == ["--sample"]: print("くじ", " ".join(sample(bk))); return
    if arg == ["--count"]: count(bk); return
    K = CJF["CH"].bars(); t0 = time.time()
    for i in arg:
        assert i not in FINAL and i in bk.tr.index, i
        p, got = CJF["draw"](bk, K, i, CJF["OUT"])
        print(p.name, p.stat().st_size, f"{time.time() - t0:.0f}秒", "  ".join(f"{k}番 {j} {v:.0f}%" for k, (j, v, w) in enumerate(got, 1)))


if __name__ == "__main__":
    main()
