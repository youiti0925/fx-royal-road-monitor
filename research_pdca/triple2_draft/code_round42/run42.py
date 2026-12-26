"""直しを1つずつ入れて、版ごとの行を作る。 python run42.py <M5|M15|leg> <直し(+でつなぐ。none=元のまま)>"""
import sys
import lib42 as Z
from lib42 import F, N, Q, np, pd
import finder42 as G

KINDS = ("none", "alt", "alt+line", "alt+line+right", "alt+line+k5")   # 採る直しは alt+line。残りは数えるだけ


def fixes(name):
    return () if name == "none" else tuple(x for x in name.split("+") if x != "k5")


def rows(P, bars, ctx, fix, leg=False, K=F.PIVOT):
    a = (P, bars, ctx)
    f = lambda: pd.concat([G.pattern_rows(*a, fix=fix, K=K), F.shape_rows(*a)], ignore_index=True)
    if not leg:
        return f()
    keep, F._Side = F._Side, N.Leg
    try:
        return f()
    finally:
        F._Side = keep


if __name__ == "__main__":
    what, name = sys.argv[1:3]
    Z.B.use_pair("USDJPY")
    P = F.Params(None, None if what in ("M5", "leg") else what)
    bars = F.load_bars(P)
    ctx = F.context(P, bars)
    d = rows(P, bars, ctx, fixes(name), what == "leg", 5 if "k5" in name else F.PIVOT)
    d.to_pickle(Z.SCR / f"rows_{what}_{name}.pkl")
    print(what, name, len(d), d.groupby(["kind", "form"]).size().to_dict())
