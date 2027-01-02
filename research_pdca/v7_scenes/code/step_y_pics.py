"""実験。観測専用 / READY通知不可 / 売買未使用。手順Y の列の絵(手順X の絵と同じ形。上の3行が手順Y の列)。場面の記録で、入る所ではない。
python -B step_y_pics.py DIR key / draw Y01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


XP = _load("v7stepyxp", HERE / "code/step_x_pics.py")
YT = _load("v7stepyyt", HERE / "code/step_y_table.py")
SP, L, S, read, pd, np, END, COL = XP.SP, XP.L, XP.S, XP.read, XP.pd, XP.np, XP.END, XP.COL
SP.OUT = HERE.parents[1] / "docs/research/v7_scenes/step_y"
KEY = HERE / "tables/step_y_key.csv"
YC = YT.NEW


def table(suf):
    A = XP.table(suf); R = pd.read_csv(HERE / f"tables/step_y_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return A.merge(R[["id"] + YC], on="id")


def make_key():
    A = pd.concat([table("halfyear").assign(source="halfyear"), table("2y_extra").assign(source="2y_extra")]).sort_values(["time_utc", "side"], kind="stable").reset_index(drop=True)
    drawn = set()
    for f in sorted(HERE.glob("tables/step_*_key.csv")):
        if f.name != KEY.name:
            k = pd.read_csv(f, dtype=str)
            if "id" in k: drawn |= set(k.id)
    base = A.k36_y.str.replace(YT.WILD, "", regex=False)

    def row(group, r):
        return dict(group=group, source=r.source, id=r.id, time_utc=r.time_utc, side=r.side, p_tf=r.p_tf, p_px=r.p_px, k36_x=r.k36_x, **{c: getattr(r, c) for c in YC})
    X = pd.read_csv(HERE / "tables/step_x_key.csv", dtype=str); X = X.set_index("name")
    out = [row("手順X の " + n, next(A[A.id == X.id[n]].itertuples())) for n in [f"X{i:02d}" for i in range(1, 13)] + ["X13", "X14", "X15", "X17", "X23"]]

    def take(group, mask, n):
        pool = A[mask & (A.source == "2y_extra") & ~A.id.isin(drawn | {o["id"] for o in out})]; print(group, "の行数", int((mask & (A.source == "2y_extra")).sum()), "まだ絵にしていない", len(pool))
        for r in pool.head(n).itertuples(): out.append(row(group, r))
    take("X→Y で答えが変わった", base != A.k36_x, 4)
    take("変わらず ○", (base == "○") & (A.k36_x == "○"), 3)
    out = [dict(name=f"Y{i:02d}", **x) for i, x in enumerate(out, 1)]
    pd.DataFrame(out).to_csv(KEY, index=False); print(len(out)); print(pd.DataFrame(out)[["name", "id", "group", "k36_x", "k36_y"]].to_string(index=False))


def draw(d, c, r, suf, work, name):
    Pp = pd.read_csv(HERE / f"tables/step_p_{suf}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    y = YT.measure(d, c, r, next(Pp[Pp.id == r.id].itertuples()))
    TFJ = SP.I.TFJ[y["tf"]]
    banner = L.banner

    def with_y(lines, w):
        a = (f"{name}  手順Y: k36_y={r.k36_y}   (k36_x={r.k36_x} / k36_t12={r.k36_t12})   holds_n={r.holds_n}   cross_after={r.cross_after}", SP.RED, 17)
        b = (f"pre_side_share={r.pre_side_share}(other_side_x={r.other_side_x})   holds_after24={r.holds_after24}(数えた守りだけ {r.holds_after24_counted})   big_x={r.big_x} big_but_held={r.big_but_held}   "
             f"bars_break_to_now_linetf={r.bars_break_to_now_linetf}本({TFJ}足) old_break_y={r.old_break_y}", COL, 14)
        e = (f"range24_datr={r.range24_datr} wild_day={r.wild_day}   run_after_break={r.run_after_break_pips}pips(場面の足ATRの{r.run_after_break_atr}倍) shallow={r.shallow}   "
             f"pre_side_run_bars={r.pre_side_run_bars}本   chop_x={r.chop_x}→chop_y={r.chop_y}(上にいた割合 {r.above_share24} / またぎ {r.cross_before24}回)", COL, 14)
        return banner([a, b, e] + lines[2:], w)
    L.banner = with_y
    try: XP.draw(d, r, suf, work, name)
    finally: L.banner = banner


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(YT.CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); SP.OUT.mkdir(parents=True, exist_ok=True); T = {}
        for name, suf, i in zip(K["name"], K.source, K.id):
            if name not in sys.argv[3:]: continue
            if suf not in T: T[suf] = table(suf)
            draw(d, c, next(T[suf][T[suf].id == i].itertuples()), suf, work, name)
