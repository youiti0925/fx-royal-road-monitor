"""python -B pics8.py : 8 Z1 trades, every (n // 8)-th. zone_shape/code/zs_pics.picture source with the title tag replaced."""
from collections import Counter
from common import *
import zs_pics as Q

src_picture = P._rerun(Q.picture, dict(Q.__dict__), "【実験】波の半分", "【実験・確かめ】波の半分")
OUT = ROOT / "docs/research/round144"


def main():
    X = Env("new")
    tr = sorted([u for u in X.take("R3x", "E2a", signals(X, "E2a"), Counter()) if u["band"] == zs.ZONE], key=lambda u: u["i"])
    n = len(tr); N = n // 8
    print("zone trades", n, "N", N)
    for q, k in enumerate(range(n) if n < 8 else range(0, 8 * N, N), 1):
        src_picture(X, k + 1, q, n, tr[k], OUT / f"confirm_zone_{q}.png")


if __name__ == "__main__":
    main()
