"""Compare old_port with the old modules (imported read-only) on 600 random H1 windows over five pairs."""
import sys

import numpy as np
import pandas as pd

import w2data
import old_port as A

sys.path.insert(0, "/home/user/youiti0925/test_rr/src")
from fx.pattern_shape_matcher import match_skeleton  # noqa: E402
from fx.patterns import detect_swings  # noqa: E402
from fx.waveform_encoder import encode_wave_skeleton  # noqa: E402
from fx.wave_derived_lines import build_wave_derived_lines  # noqa: E402


def main():
    rng = np.random.default_rng(w2data.SEED)
    res = {k: 0 for k in ("windows", "nonempty", "swing_mismatch", "pivot_mismatch", "atr_mismatch", "score_mismatch",
                          "top_mismatch", "parts_mismatch", "lines_mismatch")}
    maxd = 0.0
    for pair in w2data.PAIRS:
        b = w2data.bars(pair, "H1")
        b = b.cut(0, int(np.searchsorted(b.t, pd.Timestamp("2024-01-01").value // 10**9)))
        pr = A.Prep(b)
        for k in range(120):
            sc = A.SCALES[k % 4]
            e = int(rng.integers(sc, len(b)))
            s = e - sc
            df = pd.DataFrame({"open": b.o[s:e], "high": b.h[s:e], "low": b.l[s:e], "close": b.c[s:e]},
                              index=pd.to_datetime(b.t[s:e], unit="s"))
            res["windows"] += 1
            hs, ls = detect_swings(df, lookback=3)
            old_sw = sorted(hs + ls, key=lambda x: x.index)
            if [(x.index, x.kind) for x in old_sw] != [(i, k_) for i, _, k_ in A.swings(pr, s, e)]:
                res["swing_mismatch"] += 1
            sk = encode_wave_skeleton(df, scale=str(sc))
            piv, atr = A.encode(pr, s, e)
            if not sk.pivots:
                if piv is not None:
                    res["pivot_mismatch"] += 1
                continue
            res["nonempty"] += 1
            if piv is None or [(p.index, p.kind, p.price) for p in sk.pivots] != [(i, k_, p) for i, p, k_ in piv]:
                res["pivot_mismatch"] += 1
                continue
            if abs(sk.atr_value - atr) > 1e-12:
                res["atr_mismatch"] += 1
            old = match_skeleton(sk)
            new = A.scores(piv)
            om = {m.kind: m.shape_score for m in old}
            d = max(abs(om[A.KINDS[i]] - new[i][0]) for i in range(len(A.KINDS)))
            maxd = max(maxd, d)
            res["score_mismatch"] += d > 1e-12
            score, ti, st, _ = A.top_match(piv)
            top = old[0]
            if (top.kind, top.status, top.template_id) != (A.ALL_TEMPLATES[ti].kind, st,
                                                          A.ALL_TEMPLATES[ti].template_id):
                res["top_mismatch"] += 1
                continue
            parts = A.map_parts(ti, piv)
            if {k_: v for k_, v in top.matched_parts.items()} != parts:
                res["parts_mismatch"] += 1
            d_ = build_wave_derived_lines(best_pattern=top.to_dict(), skeleton=sk.to_dict(), atr_value=sk.atr_value)
            price = {p[0]: p[1] for p in piv}
            nl, sl, tp = A.lines(top.kind, top.side_bias, parts, price, atr)
            get = lambda ids: next((x["price"] for x in d_ if x["id"] == ids), None)
            onl = get("WNL1") if get("WNL1") is not None else get("WBR")
            for a_, b_ in ((onl, nl), (get("WSL1"), sl), (get("WTP1"), tp)):
                if (a_ is None) != (b_ is None) or (a_ is not None and abs(a_ - b_) > 1e-9):
                    res["lines_mismatch"] += 1
                    break
        print(pair, res, flush=True)
    ok = all(v == 0 for k, v in res.items() if k.endswith("mismatch"))
    txt = "".join(f"{k}: {v}\n" for k, v in res.items()) + f"max_abs_score_diff: {maxd:.3g}\nRESULT: {'PASS' if ok else 'FAIL'}\n"
    w2data.OUT.mkdir(exist_ok=True)
    (w2data.OUT / "verify_old_port.txt").write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()
