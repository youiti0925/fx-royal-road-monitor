"""The port against the earlier app's own functions (imported read-only) on random real windows."""
import numpy as np
import pandas as pd
import wm

sys_path = "/home/user/youiti0925/test/src"
wm.sys.path.insert(0, sys_path)
from fx import waveform_matcher as orig  # noqa: E402
from fx.patterns import analyse  # noqa: E402

CODE = {"HH": 1, "HL": 2, "LH": 3, "LL": 4}
rng = np.random.default_rng(1)
mkt = wm.load_market("EURUSD")
worst = {"z": 0, "dtw": 0, "composite": 0, "cos_vs_pearson": 0}
bad_struct, n = 0, 0
for tf in wm.TFS:
    b = wm.bars(mkt, tf)
    ends = rng.integers(60, len(b["c"]), 300)
    z = wm.zscore(wm.windows(b["c"], ends))
    s, cnt = wm.structures(b["h"], b["l"], b["c"], ends)
    sigs = []
    for k, e in enumerate(ends):
        df = pd.DataFrame({x: b[y][e - 59:e + 1] for x, y in (("high", "h"), ("low", "l"), ("close", "c"))},
                          index=pd.DatetimeIndex(b["ts"][e - 59:e + 1]))
        df["open"], df["volume"] = df.close, 0
        ms = analyse(df).market_structure
        bad_struct += [CODE[x] for x in ms] != list(s[k, wm.K - cnt[k]:])
        v = orig.normalize_window(df.close.to_numpy(float))
        worst["z"] = max(worst["z"], np.abs(v - z[k]).max())
        sigs.append(orig.WaveformSignature(v, ms, [], "RANGE", None, 60))
        n += 1
    lib = list(range(150, 300))
    q = list(range(150))
    oi, os_ = wm.search(z[q], np.ascontiguousarray(s[q]), np.ascontiguousarray(cnt[q]), np.full(150, 150),
                        z[lib], np.ascontiguousarray(s[lib]), np.ascontiguousarray(cnt[lib]), kpre=10)
    for i in range(0, 150, 2):
        brute = sorted((orig.similarity(sigs[i], sigs[j]) for j in lib), reverse=True)
        brute = [x for x in brute if x >= wm.MIN_SCORE][:30]
        got = os_[i][~np.isnan(os_[i])]
        assert len(got) == len(brute)
        worst["composite"] = max(worst["composite"], np.abs(got - brute).max(initial=0))
        a, c = sigs[i].vector, sigs[150 + i].vector
        worst["dtw"] = max(worst["dtw"], abs(orig.dtw_distance(a, c)
                           - wm.kernel().wm_dtw(wm.ptr(np.ascontiguousarray(a), np.float64), wm.ptr(np.ascontiguousarray(c), np.float64))))
        worst["cos_vs_pearson"] = max(worst["cos_vs_pearson"], abs(orig.cosine_similarity(a, c) - orig.correlation_similarity(a, c)))
for i in range(150):
    a, c = sigs[i].vector, sigs[150 + i].vector
    worst["cos_port"] = max(worst.get("cos_port", 0), abs(orig.cosine_similarity(a, c) - wm.cosine_similarity(a, c)))
    worst["pearson_port"] = max(worst.get("pearson_port", 0), abs(orig.correlation_similarity(a, c) - wm.correlation_similarity(a, c)))
txt = f"windows {n}; structure-code mismatches {bad_struct}; max abs differences {worst}\n"
(wm.OUT / "verify_port.txt").write_text(txt)
print(txt)
