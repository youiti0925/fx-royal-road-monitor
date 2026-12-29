"""実験・点検用。python -B cutcheck.py : 20 の判断時刻で「後の足を消して作った値」と「全部の足から時刻で切った値」が同じか。結果は数えない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import upper                                              # noqa: E402
from upper import np, pd, gen                             # noqa: E402

SCV2 = HERE.parents[1] / "research_pdca/scenes_v2/tables"
SEED = 20261231


def values(F, price, sg, size):
    D = upper.directions(F)
    out = dict(directions=D, gate=upper.higher_tf_gate(D, sg, size), sharp=upper.sharp_move(F), leg=upper.leg(F[upper.DIR_TF[size]]),
               walls=upper.walls(F, price, sg))
    for tf in ("D", "H4"):
        out["trendlines_" + tf] = upper.trendlines(F[tf], tf)
        out["levels_" + tf] = upper.levels(F, tf)
    return {k: repr(v) for k, v in out.items()}


def main():
    m1 = gen.load_m1()
    full = upper.frames(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    rows = []
    rng = np.random.default_rng(SEED + 1)
    for size in ("BIG", "SMALL"):
        T = pd.read_csv(SCV2 / f"scenes_{size}.csv", dtype=str, keep_default_na=False)
        for k in np.sort(rng.choice(len(T), 10, replace=False)):
            r = T.iloc[k]; t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "buy" else -1; price = float(r.price)
            a = values(upper.frames(m1, t), price, sg, size)
            b = values(upper.slice_frames(full, t), price, sg, size)
            diff = [q for q in a if a[q] != b[q]]
            rows.append(dict(size=size, row=int(k), time_utc=str(t), items=len(a), same=len(a) - len(diff), differs=" ".join(diff)))
            print(rows[-1], flush=True)
    d = pd.DataFrame(rows); d.to_csv(HERE / "tables/cutcheck.csv", index=False)
    print("identical times:", int((d.differs == "").sum()), "/", len(d))


if __name__ == "__main__":
    main()
