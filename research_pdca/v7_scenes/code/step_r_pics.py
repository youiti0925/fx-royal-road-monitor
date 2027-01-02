"""実験。観測専用 / READY通知不可 / 売買未使用。手順R の列の絵(手順Q の絵と同じ作り)。場面の記録で、入る所ではない。
python -B step_r_pics.py DIR key / draw R01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


PP = _load("v7steppp", HERE / "code/step_p_pics.py")
L, B, S, read, np, pd = PP.L, PP.B, PP.S, PP.read, PP.np, PP.pd
PP.OUT = HERE.parents[1] / "docs/research/v7_scenes/step_r"
KEY = HERE / "tables/step_r_key.csv"
RC = ["retest_held_r", "r_dropped", "chop24_r", "line_dist_pips", "near_now", "k36_r", "k29_r", "k29_n_r"]


def table():
    A = PP.table("halfyear"); R = pd.read_csv(HERE / "tables/step_r_halfyear.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return A.merge(R[["id"] + RC], on="id")


def make_key():
    A = table().sort_values(["time_utc", "side"]).reset_index(drop=True); picked = []

    def free(i):
        r = A.iloc[i]
        return all(not ((r.id == p.id) or ((r.p_tf, r.p_px) == (p.p_tf, p.p_px) and abs(pd.Timestamp(r.time_utc) - pd.Timestamp(p.time_utc)) < pd.Timedelta("24h"))) for p in picked)

    out = []
    for word, n in (("○", 8), ("まだ", 4)):
        pool = list(A.index[A.k36_r == word]); print(word, "の行数", len(pool))
        for k in range(n):
            mid = int((k + .5) * len(pool) / n)
            hit = next((pool[j] for j in sorted(range(len(pool)), key=lambda j: (abs(j - mid), j)) if free(pool[j])), None)
            if hit is None: break
            r = A.iloc[hit]; picked.append(r)
            out.append(dict(name=f"R{len(out) + 1:02d}", group=word, id=r.id, time_utc=r.time_utc, side=r.side, p_tf=r.p_tf, p_px=r.p_px, p_retest_held=r.p_retest_held, p_retest_fail=r.p_retest_fail, **{c: r[c] for c in RC}))
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out)[["name", "id", "p_tf", "p_retest_held", "retest_held_r", "chop24_r", "line_dist_pips", "k36_r"]].to_string(index=False))


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(folder); assert str(m1.t.max()) < PP.END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work_r"; work.mkdir(exist_ok=True); PP.OUT.mkdir(parents=True, exist_ok=True); T = table(); banner = L.banner
        for name, i in zip(K["name"], K.id):
            if name not in sys.argv[3:]: continue
            r = next(T[T.id == i].itertuples())

            def with_r(lines, w, r=r, name=name):
                head = (f"{name}  手順R   {r.id} {r.side} {r.time_jst[:16]}(日本時間)  今の値段 {float(r.now_px):.3f}", lines[0][1], lines[0][2])
                q = (f"手順R: k36_r={r.k36_r}    retest_held_r={r.retest_held_r}(外した守の番号: {r.r_dropped or 'なし'})   chop24_r={r.chop24_r}   near_now={r.near_now}(線まで {r.line_dist_pips}pips)   fail={r.p_retest_fail}   k29_r={r.k29_r}(3つのうち {r.k29_n_r})", "#1b7f3b", 16)
                return banner([head, q] + lines[1:], w)
            L.banner = with_r
            try: PP.draw(d, r, "halfyear", work, name)
            finally: L.banner = banner
