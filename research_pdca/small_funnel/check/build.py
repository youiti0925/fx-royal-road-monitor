"""点検役の作り直し: 反転+線の入りを1分足から自分のコードで作る。成績は計算しない。判断の足より後は使わない。
使い方: python build.py 作業フォルダ 足の組(M15>M1 など)…   首の読みは now と afterR の両方"""
import sys, time
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent; DW = HERE.parents[1] / "deck_wave/check"; sys.path[:0] = [str(DW / "m1")]
from base import *          # 点検役が前に書いた物(deck_wave/check/m1/base.py)
TMP = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finder(after):
    """deck_wave/check/my.py(点検役)の反転の型。直した決まり2つと、首の読みを当てる。"""
    src = (DW / "my.py").read_text()
    rep = [("Rr+rsw<=t)", "Rr+rsw<=t+1)"), ("if not A<N1<Hd or not PH[N1]", "if A<N1<Hd and L.l[Hd]>L.l[N1:N2+1].min(): continue\n                        if not A<N1<Hd or not PH[N1]")]
    if after: rep += [("L.h[Hd:t].max()>L.h[N2]", "L.h[Hd:Rr+1].max()>L.h[N2]"), ("L.h[A+1:t].max()>L.h[N]", "L.h[A+1:Rr+1].max()>L.h[N]")]
    for a, b in rep: assert a in src; src = src.replace(a, b)
    g = dict(__name__="mine", __file__=str(DW / "my.py")); exec(compile(src, "mine", "exec"), g); return g


def lines(F, ST, ht, lt, cal):
    out = []; J = np.searchsorted(F[ht].end, F[lt].end, side="right") - 1
    for s in (1, -1):
        L = R.flip(F[lt], s)
        for (sd, t, et), v in R.my_line_rows(F[ht], F[lt], ST[ht], s, 2).items():
            e = int(np.searchsorted(L.end, np.datetime64(t))); en, sp, tg = s * v["entry"], s * v["stop"], s * v["target"]
            k = max(0, e - 6000); q = np.nonzero(np.abs(L.h[k:e + 1] - tg) < 1e-6)[0] + k
            tops = [u for u in q if not (L.h[u + 1:e + 1] > tg + 1e-9).any()]; top = int(tops[-1]) if tops else -1
            out.append(dict(side=sd, time=pd.Timestamp(t), etype=et, method="line_htf", pattern="LINE", entry=v["entry"], stop=v["stop"], target=v["target"], i=e, top=top,
                            news=bool((np.abs((cal - np.datetime64(t)) / np.timedelta64(1, "m")) <= 60).any()), fall=R.spike(F[lt], e, 4, s) or R.spike(F[ht], J[e], 6, s), band=s > 0 and 158 <= en <= 162, over=top < 0))
    return out


if __name__ == "__main__":
    m, F, ST = get(TMP); cal = R.news_times(); mt = m.t.values.astype("datetime64[ns]")
    for lad in sys.argv[2:]:
        ht, lt = lad.split(">"); ln = pd.DataFrame(lines(F, ST, ht, lt, cal))
        for neck in ("now", "afterR"):
            t0 = time.time(); g = finder(neck == "afterR"); d, _ = g["reversal"](g["load"](), htf=ht, ltf=lt, rsw=2)
            d = pd.concat([d.drop(columns=["ok", "rr"]).assign(method="reversal"), ln], ignore_index=True).assign(ladder=lad).drop_duplicates(["side", "time", "etype", "method"], ignore_index=True)  # 2つの抜けが同じ足で戻る時は先の抜け
            s = np.where(d.side == "long", 1, -1); d["rr"] = (d.target - d.entry) / (d.entry - d.stop); d["ok"] = (d.rr >= 1.9995) & ~d.news.astype(bool) & ~d.fall.astype(bool) & ~d.band.astype(bool) & ~d.over.astype(bool)
            L = F[lt]; opp, sp = [], []
            for x in d.itertuples():
                if x.top < 0: opp.append(None); sp.append(np.nan); continue
                v = L.l if x.side == "long" else -L.h; low = x.top + 1 + int(np.argmin(v[x.top + 1:x.i + 1])); a, b = np.searchsorted(mt, [L.t[low], L.end[low]]); w = (m.l if x.side == "long" else -m.h).values[a:b]
                opp.append(mt[a + int(np.argmin(w))]); z = np.searchsorted(mt, L.end[x.i]) - 1; sp.append(m.ac.values[z] - m.c.values[z])
            d["opp"] = opp; d["spread"] = sp; d["stop_w"] = (d.entry - d.stop).abs(); d["top_time"] = [L.t[k] if k >= 0 else None for k in d.top]
            d.to_pickle(TMP / f"{lad.replace('>', '-')}_{neck}.pkl"); print(lad, neck, len(d), int(d.ok.sum()), round(time.time() - t0), "秒", flush=True)
