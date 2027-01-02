"""実験。観測専用 / READY通知不可 / 売買未使用。
作り物の足で exits.simulate の道を全部通す(データは読まない)。  python -B test_exits.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from exits import simulate, np, pd   # noqa: E402

T0 = np.datetime64("2022-10-03T00:00", "ns")
MIN = np.timedelta64(1, "m")
K = 2                                     # 合図の 5 分足。入るのは 3 本目の始め(15 分)
ENTRY_T = T0 + 15 * MIN
SPREAD = 0.01


def world(side, minutes=None, bars=None, sd=None, sma=None, u2=None, times=None):
    """買いの形で作り、売りは 100 を中心に裏返す。minutes: {分: (o,h,l,c)} 出る側の値。"""
    ts = times if times is not None else list(range(15, 40))
    px = {m: (100.0, 100.02, 99.98, 100.0) for m in ts}
    px.update(minutes or {})
    a = np.array([px[m] for m in ts])
    o, h, l, c = a.T
    if side == "sell":
        o, h, l, c = 200 - o, 200 - l, 200 - h, 200 - c
    m1 = dict(t=np.array([T0 + m * MIN for m in ts]))
    own, other = ("b", "a") if side == "buy" else ("a", "b")
    for n, v in zip("ohlc", (o, h, l, c)):
        m1[own + n] = v
        m1[other + n] = v + 50                                # 反対側の値段を使ったら分かるように大きくずらす
    n = bars or 10
    base = dict(sd=np.full(n, .1), sma=np.full(n, 100.10), u2=np.full(n, 100.20))
    for name, over in (("sd", sd), ("sma", sma), ("u2", u2)):
        for i, v in (over or {}).items():
            base[name][i] = v
    far = base["u2"]
    if side == "sell":
        base["sma"], far = 200 - base["sma"], 200 - far
    m5 = dict(t=np.array([T0 + 5 * i * MIN for i in range(n)]), sd=base["sd"], sma=base["sma"], u2=far, l2=far)
    return m1, m5


def run(side, variant="C", tactic="T1", **kw):
    m1, m5 = world(side, **kw)
    flip = (lambda v: v) if side == "buy" else (lambda v: 200 - v)
    r = simulate(m1, m5, side, tactic, K, ENTRY_T, flip(100.0), flip(99.90), variant)
    r["x"], r["ln"] = flip(r["exit"]), flip(r["line"])
    r["min"] = int((np.datetime64(r["exit_utc"]) - T0) / MIN)
    return r


CASES = [
    ("stop", dict(minutes={17: (100, 100.01, 99.89, 99.95)}), "stop", 17, 99.90),
    ("stop touch exactly", dict(minutes={17: (100, 100.01, 99.90, 99.95)}), "stop", 17, 99.90),
    ("stop gap open", dict(minutes={17: (99.80, 99.85, 99.75, 99.8)}), "stop_gap", 17, 99.80),
    ("target C", dict(minutes={18: (100, 100.12, 99.99, 100.05)}), "target", 18, 100.10),
    ("target W", dict(variant="W", minutes={18: (100, 100.12, 99.99, 100.05), 21: (100.1, 100.25, 100.05, 100.2)}), "target", 21, 100.20),
    ("same minute stop+target", dict(minutes={18: (100, 100.15, 99.85, 100.0)}), "stop", 18, 99.90),
    ("open beyond target", dict(minutes={18: (100.13, 100.14, 100.11, 100.12)}), "target_open", 18, 100.13),
    ("target already passed at entry", dict(sma={2: 99.95}), "target_at_entry", 15, 100.0),
    # 4 本目の値(15-19分の間は未確定)ではなく 3 本目の前の値を使う
    ("line from previous closed bar", dict(sma={3: 100.04, 4: 100.10}, minutes={17: (100, 100.05, 99.99, 100)}), "before_gap_or_end", None, None),
    ("line updates next bar", dict(sma={3: 100.04}, minutes={22: (100, 100.05, 99.99, 100)}), "target", 22, 100.04),
    ("expansion T1", dict(sd={4: .16}), "expansion", 25, 100.0),
    ("expansion exactly 1.5 stays", dict(sd={4: .15}), "before_gap_or_end", None, None),
    ("expansion not for T2", dict(tactic="T2", sd={4: .16}), "before_gap_or_end", None, None),
    ("width before entry ignored", dict(sd={1: .5}), "before_gap_or_end", None, None),
    ("stop gap beats expansion", dict(sd={4: .16}, minutes={25: (99.8, 99.85, 99.7, 99.8)}), "stop_gap", 25, 99.80),
    ("forced before gap", dict(times=[15, 16, 17, 90, 91], bars=20, minutes={17: (100, 100.02, 99.98, 100.03)}), "before_gap", 18, 100.03),
    ("59 min gap holds", dict(times=[15, 16, 17, 76], bars=20, minutes={76: (100, 100.15, 99.99, 100)}), "target", 76, 100.10),
    ("stop in last minute before gap", dict(times=[15, 16, 17, 90], bars=20, minutes={17: (100, 100.0, 99.85, 100)}), "stop", 17, 99.90),
    ("data end", dict(times=[15, 16]), "data_end", 17, 100.0),
    ("entry minute stop", dict(minutes={15: (100, 100.01, 99.85, 99.9)}), "stop", 15, 99.90),
]


def main():
    ok = total = 0
    for side in ("buy", "sell"):
        for name, kw, reason, minute, price in CASES:
            r = run(side, **kw)
            if reason == "before_gap_or_end":
                good = r["reason"] == "data_end"
            else:
                good = r["reason"] == reason and r["min"] == minute and np.isclose(r["x"], price)
            net = (r["x"] - 100.0) / .01
            good = good and np.isclose(r["pips_no_extra"], net) and np.isclose(r["pips"], net - .5)
            total += 1
            ok += good
            if not good:
                print("NG", side, name, r)
    print(f"pass {ok}/{total}")
    sys.exit(0 if ok == total else 1)


if __name__ == "__main__":
    main()
