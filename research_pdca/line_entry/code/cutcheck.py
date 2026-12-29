"""python -B cutcheck.py 0|1 : each sample L1/L2 order rebuilt from data that ends at the fill minute. No outcome. 実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import le_core as C                                       # noqa: E402
from le_core import np, pd, S, O, broad                   # noqa: E402


def pad(X, size):
    """signal_rebuild's pattern loop stops before the last bar. Add one dummy flat bar (no information) so the last closed bar is looked at."""
    tf = S.SIG[size]; x = X[tf]; c = x.c.iat[-1]
    d = dict(t=x.t.iat[-1], end=x.end.iat[-1], o=c, h=c, l=c, c=c)
    X[tf] = pd.concat([x, pd.DataFrame([d])], ignore_index=True)
    X["atr"][tf] = np.append(X["atr"][tf], X["atr"][tf][-1]); X["end"][tf] = X[tf].end.values
    return X


def main(part):
    A = pd.read_csv(C.TAB / "samples.csv", comment="#")
    A = A[A.type.isin(["L1", "L2", "L2plain"])].reset_index(drop=True)
    full = C.data(); rows = []
    for _, q in A.iloc[part::2].iterrows():
        fill = pd.Timestamp(q.time_jst) - broad.JST                  # minute of the fill (UTC)
        m1 = full[full.t <= fill].reset_index(drop=True)
        X = pad(S.prepare(m1, fill + pd.Timedelta("1min")), q["size"]); M = O.Market(m1, C.DAYS)
        r_, ep = C.orders(X, q["size"]); E, _ = C.build(M, X, q["size"], ep, r_)
        v = f"{'L1' if q.type == 'L1' else 'L2'}|{'plain' if q.type == 'L2plain' else 'K28'}|N12"
        hit = [e for e in E if e["variant"] == v and pd.Timestamp(M.t[e["i0"]]) == fill and abs(e["entry"] - q.entry) < .0011]
        same = any(abs(e["r"]["stop"] - q.stop) < .0011 and abs(e["r"]["neck"] - q.neck) < .0011
                   and abs(100 * e["r"]["sg"] * (e["r"]["MM"] - e["entry"]) - q.MM_pips) < .11
                   and abs(100 * e["r"]["sg"] * (e["r"]["PE"] - e["entry"]) - q.PE_pips) < .11 for e in hit)
        rows.append(same); print(q.type, q["size"], q.n, "same" if same else "DIFFERENT", flush=True)
    print("part", part, "same", sum(rows), "of", len(rows))


if __name__ == "__main__":
    main(int(sys.argv[1]))
