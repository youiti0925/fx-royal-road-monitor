"""Period as a parameter. EXPERIMENT (study gate not passed). No rule is written here: loaders are copies with the dates
made parameters, or the original source run with substituted globals; bands / shapes / signals / trades are imported unchanged."""
import gzip, inspect, io, pickle, sys, time, types
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/run_cut2/code"))
import rc2                                                    # noqa: E402  (main() is guarded; rule code)
import e3                                                     # noqa: E402
import small as SM                                            # noqa: E402
import own                                                    # noqa: E402
import core as CORE                                           # noqa: E402  (scene4: load_bars source)
import numpy as np, pandas as pd

SCR = Path("/dev/shm/confirm_ls")     # cache only (the /tmp volume filled during the run)
# data start is 2022-02-11 in both (as before); entries only in [lo, hi); two segments [lo, mid), [mid, hi) as year1 / year2 before
PERIODS = {"old": dict(data_end="2024-02-01", lo="2022-02-11", mid="2023-02-01", hi="2024-02-01"),
           "new": dict(data_end="2025-07-01", lo="2024-02-01", mid="2024-10-16", hi="2025-07-01")}
DATA_START = pd.Timestamp("2022-02-11")


def minutes(period):
    """own.load() with the years and the cut as parameters. Reading stops at the first line of the cut month."""
    cut = pd.Timestamp(PERIODS[period]["data_end"])
    parts = []
    for y in range(2022, (cut - pd.Timedelta("1min")).year + 1):
        buf = io.StringIO()
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            buf.write(f.readline())
            for line in f:
                if (int(line[6:10]), int(line[:2])) >= (cut.year, cut.month):
                    break
                buf.write(line)
        buf.seek(0)
        parts.append(pd.read_csv(buf))
    m = pd.concat(parts)
    m["t"] = pd.to_datetime(m.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    m = m.sort_values("t").reset_index(drop=True)
    assert m.t.max() < cut
    return m


def _rerun(fn, ns, old=None, new=None):
    """the original function's source, unchanged (or one token replaced), with other globals."""
    src = inspect.getsource(fn)
    if old:
        assert src.count(old) == 1
        src = src.replace(old, new)
    exec(src, ns)
    return ns[fn.__name__]


def build(period, size):
    """world + signals, as line_shape_small/tiny build.py and entry3 build.py make them."""
    T = time.time(); say = lambda x: print(f"[{period} {size} {time.time() - T:.0f}s] {x}", flush=True)
    m = minutes(period); say(f"minutes {len(m)} {m.t.iloc[0]} .. {m.t.iloc[-1]}")
    O = types.SimpleNamespace(load=lambda: m, bars=own.bars, PIP=own.PIP)
    end = pd.Timestamp(PERIODS[period]["data_end"])
    load_bars = _rerun(CORE.load_bars, dict(CORE.__dict__, own=O, T0=DATA_START, T1=end))
    bars = load_bars(("D", "H4", "M15", "H1"))
    # base world: minute prices only (the lines of ride.World / zt.ZTWorld that slots() and the trades use)
    base = e3.W3.__new__(e3.W3)
    x = m[m.t >= DATA_START].reset_index(drop=True)
    base.t = x.t.values.astype("datetime64[ns]")
    v = lambda c: x[c].values.astype(float)
    PIP = own.PIP
    base.bo, base.bc = v("BidOpen"), v("BidClose")
    base.ao = np.maximum(v("AskOpen"), base.bo + 0.4 * PIP)
    base.ac = np.maximum(v("AskClose"), base.bc + 0.4 * PIP)
    base.bl, base.bh = v("BidLow"), v("BidHigh")
    base.al = np.maximum(v("AskLow"), base.bl + 0.4 * PIP)
    base.ah = np.maximum(v("AskHigh"), base.bh + 0.4 * PIP)
    base.B = {}
    if size == "small":
        shape = _rerun(SM.m5_bars, dict(SM.__dict__, own=O))()
        line, swing = bars["H1"], bars["H4"]
    else:
        shape = _rerun(SM.m5_bars, dict(SM.__dict__, own=O), 'pd.Timedelta("5min")', 'pd.Timedelta("1min")')()
        line, swing = bars["M15"], bars["H1"]
    say(f"bars line {len(line['c'])} shape {len(shape['c'])}")
    W = SM.slots(base, line, swing, shape); say(f"lines {len(W.L)} LS signals {len(W.ls['M15'])}")
    S = dict(E2=[dict(s, k=k) for k, s in enumerate(W.ls["M15"])], E3=W.rt["M15"])
    for kind in ("E2a", "E1"):
        S[kind] = e3.signals(W.B["H4"], W.B["M15"], W.S4, kind, {}); say(f"{kind} {len(S[kind])}")
    SCR.mkdir(parents=True, exist_ok=True)
    with open(SCR / f"{period}_{size}.pkl", "wb") as f: pickle.dump((W, S), f)
    say("saved")


def load(period, size):
    with open(SCR / f"{period}_{size}.pkl", "rb") as f: W, S = pickle.load(f)
    SM.set_wl(W.B["H4"], W.B["D"])
    return W, S


def ends(period, t):
    """small.ends with the three dates as parameters."""
    p = PERIODS[period]
    a, b, c = (np.datetime64(p[k], "ns") for k in ("lo", "mid", "hi"))
    return [(np.searchsorted(t, x), np.searchsorted(t, y)) for x, y in ((a, b), (b, c))]


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
