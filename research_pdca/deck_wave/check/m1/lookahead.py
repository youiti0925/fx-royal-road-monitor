"""先を見ていないかの試験。判断の時より後の1分足を作り物(乱数の動き。時刻は同じ)に替え、study の探し方で作り直す。
その時までの一覧が、今の一覧と全部同じかを見る。使い方: python lookahead.py c2のフォルダ 作業フォルダ"""
import sys, time
from base import *
sys.path.insert(0, str(R.STUDY / "code")); import data as D, scan as S
C, TMP = sys.argv[1:3]; full = D.read_m1("USDJPY"); rng = np.random.default_rng(4242)
for lad in ("M15>M1", "M5>M1"):
    ht, lt = lad.split(">"); b = pd.read_pickle(Path(C) / f"USDJPY_{ht}-{lt}_base.pkl"); ok = b[(b.rr_top >= 2) & (b.pull_over == 0) & (b.news == 0) & (b.fall == 0) & (b.band == 0)]
    for meth, et in (("reversal", "break"), ("reversal", "return"), (("line_htf", None) if ht == "M15" else ("cont_pull", None))):
        q = ok[(ok.method == meth) & ((ok.etype == et) if et else True)]; x = q.iloc[int(rng.integers(len(q)))]; cut = pd.Timestamp(x.time); t0 = time.time()
        z = full[full.t < cut + pd.Timedelta("20D")].copy(); k = (z.t >= cut).values; n = int(k.sum()); last = z.c.values[~k][-1]; c = last + np.cumsum(rng.normal(0, .04, n)); o = np.r_[last, c[:-1]]
        for nm, y in (("o", o), ("c", c), ("h", np.maximum(o, c) + rng.random(n) * .03), ("l", np.minimum(o, c) - rng.random(n) * .03), ("ac", c + .01)): z.loc[k, nm] = y
        got = S.find(D.Market(m1=z.reset_index(drop=True)), ht, lt); A = b[pd.to_datetime(b.time) <= cut].reset_index(drop=True); B = got[pd.to_datetime(got.time) <= cut].reset_index(drop=True).reindex(columns=A.columns)
        try: pd.testing.assert_frame_equal(A, B, check_dtype=False, check_exact=False, atol=1e-6, rtol=0); same = True
        except AssertionError as err: same = str(err)[:300]
        print(lad, meth, x.etype, x.side, x.time, "その時までの行", len(A), len(B), "全部の列が同じ", same, "| 後ろの作り物から出た行", len(got) - len(B), round(time.time() - t0), "秒", flush=True)
