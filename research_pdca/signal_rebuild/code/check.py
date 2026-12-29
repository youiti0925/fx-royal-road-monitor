"""python -B check.py cut 0|1 : 15 of 30 random entries rebuilt from data that ends at the signal time.
python -B check.py engine     : vectorised X3 against broad_outcome's one-trade loop on 100 random entries. 実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / "code"), str(ROOT / "scripts")]
import conditions_gate                                    # noqa: E402
BANNER = conditions_gate.require(HERE)
import signals as S                                       # noqa: E402
from signals import np, pd, gen                           # noqa: E402
import outcomes as O                                      # noqa: E402

SEED = 20261229


def saved():
    return pd.concat([pd.read_csv(O.TAB / f"trades_{s}.csv", comment="#", parse_dates=["time_utc"]) for s in ("BIG", "SMALL")], ignore_index=True)


def cut(part):
    """part 0/1: the 30 of the task (S1..S4). part 2: 10 extra from the pattern signals only (S3 dominates the 30)."""
    A = saved(); A = A[A.signal.isin(["S1", "S2", "S3", "S4"] if part < 2 else ["S1", "S2", "S4"])].reset_index(drop=True)
    pick = np.random.default_rng(SEED).choice(len(A), 30, replace=False)[part::2] if part < 2 else np.random.default_rng(SEED).choice(len(A), 10, replace=False)
    m1 = gen.load_m1(); rows = []
    for k in pick:
        r = A.iloc[k]; T = r.time_utc
        X = S.prepare(m1[m1.t < T].reset_index(drop=True), T)
        E, _, _ = S.detect(X, r["size"], tail=2)
        q = [e for e in E[r.signal] if pd.Timestamp(e["time_utc"]) == T]
        same = bool(q)
        if same:
            e = q[0]; v = lambda a, b: (pd.isna(a) and pd.isna(b)) or abs(a - b) < .0011
            same = ("buy" if e["sg"] > 0 else "sell") == r.side and v(e["stop"], r.stop) and v(e["t1"], r.target1) and v(e["t2"], r.target2)
        rows.append(dict(size=r["size"], signal=r.signal, time_utc=T, found=bool(q), same=int(same)))
        print(rows[-1]["size"], r.signal, T, same, flush=True)
    O.save(pd.DataFrame(rows), f"cutcheck_{part}.csv")


def engine():
    sys.path.insert(0, str(ROOT / "research_pdca/broad_outcome/code"))
    import run as BO                                      # read only
    A = saved(); pick = np.random.default_rng(SEED).choice(len(A), 100, replace=False)
    M = BO.market(); n = bad = 0
    for k in pick:
        r = A.iloc[k]
        s = dict(side=r.side, time_utc=str(r.time_utc), stop=str(r.stop), target1="" if pd.isna(r.target1) else str(r.target1),
                 target2="" if pd.isna(r.target2) else str(r.target2))
        z = BO.trade(M, s, O.DAYS[r["size"]])
        if z is None or z == "hole": continue
        a, b = z["X3_pips"], r.x3_pips
        n += 1; bad += not ((pd.isna(a) and pd.isna(b)) or abs(a - b) < .11)
    print("engine check: X3 compared", n, "differ", bad)


if __name__ == "__main__":
    engine() if sys.argv[1] == "engine" else cut(int(sys.argv[2]))
