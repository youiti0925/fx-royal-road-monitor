"""look-ahead check: with the data cut at a date, every entry (and its stop, T-a, T-b) before the cut must be unchanged."""
from lib import *

full = Data(); load = own.load
def sig(D, E):
    out = []
    for x in E:
        i = D.minute(x["time"])
        if i >= D.N: continue
        q = D.tb(x["s"], x["htf"], x["time"], D.X[x["s"]]["fill"][i])
        out.append((x["time"], x["s"], round(float(D.stop_of(x)), 5), round(float(x["ta"]), 5), None if q is None else round(float(q[0]), 5)))
    return out
A = {tuple(n.values()): sig(full, E) for n, E in rows(full)}
for cut in ("2022-07-13 11:07", "2023-03-22 15:40", "2023-10-05 03:02"):
    own.load = lambda: (lambda m: m[m.t < pd.Timestamp(cut)].reset_index(drop=True))(load())
    D = Data(); total = bad = 0
    for n, E in rows(D):
        a = [x for x in A[tuple(n.values())] if x[0] < np.datetime64(cut) - np.timedelta64(1, "D")]
        b = [x for x in sig(D, E) if x[0] < np.datetime64(cut) - np.timedelta64(1, "D")]
        total += len(a); bad += len(set(a) ^ set(b))
    print("cut", cut, "entries compared", total, "differences", bad)
