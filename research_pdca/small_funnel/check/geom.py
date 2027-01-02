"""三尊・逆三尊の首の傾きと肩のそろい方。点検役の一覧から。判断の足まで。成績は計算しない。使い方: python geom.py 作業フォルダ 作った側の置き場"""
from build import *
m, F, ST = get(TMP); V = {}
def geo(d, lt):
    L = {"long": R.flip(F[lt], 1), "short": R.flip(F[lt], -1)}; out = []
    for x in d.itertuples():
        b = L[x.side]; A, N, H, N2, Q, t = (int(v) for v in (x.p_A, x.p_N, x.p_Hd, x.p_N2, x.p_R, x.brk)); f = lambda u: b.h[N] + (b.h[N2] - b.h[N]) / (N2 - N) * (u - N); ht = f(H) - b.l[H]
        ls, rs = f(A) - b.l[A], f(Q) - b.l[Q]                    # 肩の深さ = 首の線から肩の先まで
        out.append(dict(side=x.side, time=x.time, neck=abs(b.h[N2] - b.h[N]) / ht, down=b.h[N2] < b.h[N], ls=ls / ht, rs=rs / ht, shr=min(ls, rs) / max(ls, rs), width=min(H - A, Q - H) / max(H - A, Q - H), lr=(H - A) / (Q - H), lvl=abs(b.l[A] - b.l[Q]) / ht, below2=b.c[x.i] < b.h[N2], rbars=Q - N2, bars=t - A))
    return pd.DataFrame(out)
if __name__ == "__main__":
    for lad in ("M15>M1", "M5>M1", "H1>M5", "M15>M5"):
        d = pd.read_pickle(TMP / f"{lad.replace('>', '-')}_now.pkl"); d = d[d.ok & (d.pattern == "IHS")]
        for nm, y in (("全部", d),) + ((("差の10倍以上・機会の最初", d[(d.spread > 1e-9) & (d.stop_w / d.spread >= 10)].sort_values("time").drop_duplicates(["side", "opp"])),) if lad == "M15>M1" else ()):
            g = geo(y, lad.split(">")[1]); q = lambda c: "/".join(f"{v:.2f}" for v in g[c].quantile([.1, .25, .5, .75, .9]))
            print(lad, nm, len(g), "\n   首の上下の差÷頭の高さ 1割/4分の1/半分/4分の3/9割", q("neck"), "| 0.25以下", f"{(g.neck <= .25).mean():.0%}", "0.5超", f"{(g.neck > .5).mean():.0%}", "1超", f"{(g.neck > 1).mean():.0%}", "入る向きと逆に傾く(買いなら下がり)", f"{g.down.mean():.0%}",
                  "\n   肩の深さの比(浅い÷深い)", q("shr"), "0.5未満", f"{(g.shr < .5).mean():.0%}", "0.25未満", f"{(g.shr < .25).mean():.0%}", "| 右肩÷頭", q("rs"), "0.2未満", f"{(g.rs < .2).mean():.0%}", "| 左肩÷頭", q("ls"),
                  "\n   横幅の比(短い÷長い)", q("width"), "0.33未満", f"{(g.width < .33).mean():.0%}", "左が3倍以上長い", f"{(g.lr > 3).mean():.0%}", "| 肩の先の高さの差÷頭", q("lvl"),
                  "\n   02・06のように 首0.5超 かつ 肩の比0.5未満", f"{((g.neck > .5) & (g.shr < .5)).mean():.0%}", "| 首0.25以下・肩の比0.5以上・横の比0.33以上(絵に近い)", f"{((g.neck <= .25) & (g.shr >= .5) & (g.width >= .33)).mean():.0%}", "| 入る値段が2つ目の首の手前", f"{g.below2.mean():.0%}")
    b = pd.read_csv(DW.parents[1] / "small_funnel/tables/scenes_m1.csv", encoding="utf-8-sig"); d = pd.read_pickle(TMP / "M15-M1_now.pkl"); d = d[d.ok & (d.pattern == "IHS")]
    d["k"] = d.time.astype(str); s = d.merge(b.reset_index().rename(columns={"time": "k"})[["k", "side", "index"]], on=["k", "side"]).sort_values("index"); g = geo(s, "M1"); g.insert(0, "絵", s["index"].values + 1); print(g.drop(columns=["time"]).round(2).to_string(index=False))
