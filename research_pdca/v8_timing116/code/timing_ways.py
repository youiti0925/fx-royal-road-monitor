"""別ルートの実験(所有者 M630)。王道の検証ではない。門(study_gate)は通っていない。
同じ場面で、入る時を 3 通りに変えて、その後の 1 分足を測る。
 A すぐ:抜けた足が閉じた時、抜けた向き
 B 戻って返した後:線まで戻って、返したと分かった足が閉じた時、抜けた向き
 C 抜け失敗の後:抜けが失敗したと分かった足が閉じた時、逆の向き
同じ時刻・同じ向きは 1 回にまとめる。先を見て選んでいない(B・C の時刻は、その時点までの足で決まる)。"""
import sys, os, glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))])
tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
m = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["o", "h", "l", "c"]]
l = pd.read_csv(R + "research_pdca/v7_scenes/tables/scene_lines_" + os.environ.get("SRC", "5days") + ".csv", comment="#", dtype=str, keep_default_na=False)
day = sys.argv[1]
if day != "all": l = l[l.time_jst.str.startswith(day)]
ent = []
for _, r in l.iterrows():
    t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1
    ent.append(("A すぐ", t, sg, r.type))
    if r.after_outcome == "戻って返した": ent.append(("B 戻って返した後", pd.Timestamp(r.after_back_t), sg, r.type))
    if r.after_outcome == "抜け失敗": ent.append(("C 抜け失敗の後に逆", t + pd.Timedelta(minutes=5 * int(r.after_bars)), -sg, r.type))
e = pd.DataFrame(ent, columns=["way", "t", "sg", "type"]).drop_duplicates(["way", "t", "sg"])
H = 240; rows = []
for _, r in e.iterrows():
    p = m.c.asof(r.t - pd.Timedelta(minutes=1)); w = m.loc[r.t:r.t + pd.Timedelta(minutes=H)]
    if len(w) < 30: continue
    fav = ((w.h - p) if r.sg == 1 else (p - w.l)).values * 100; adv = ((p - w.l) if r.sg == 1 else (w.h - p)).values * 100
    d = dict(way=r.way, time_jst=str(r.t + pd.Timedelta(hours=9)), side="買い" if r.sg == 1 else "売り", type=r.type, px=p,
             fav240=round(fav.max(), 1), adv240=round(adv.max(), 1))
    for T, S in ((10, 10), (20, 10), (30, 10), (10, 5), (20, 5)):
        f = np.where(fav >= T)[0]; a = np.where(adv >= S)[0]
        fi = f[0] if len(f) else 10**9; ai = a[0] if len(a) else 10**9
        d[f"T{T}_S{S}"] = "届かず" if fi == ai == 10**9 else ("同じ足" if fi == ai else ("利" if fi < ai else "損"))
    rows.append(d)
o = pd.DataFrame(rows); o.to_csv(R + f"research_pdca/v8_timing116/tables/ways_{day}_" + os.environ.get("SRC", "5days") + ".csv", index=False)
for way, g in o.groupby("way"):
    print(f"\n{way}: {len(g)} 回(買い {(g.side=='買い').sum()}・売り {(g.side=='売り').sum()}) 伸びの真ん中 {g.fav240.median()} 逆の真ん中 {g.adv240.median()}")
    for c in [c for c in o.columns if c.startswith("T")]:
        v = g[c].value_counts(); w_, l_ = v.get("利", 0), v.get("損", 0); T, S = [int(x[1:]) for x in c.split("_")]
        print(f"  利 {T} / 損 {S}: 利 {w_}・損 {l_}・同じ足 {v.get('同じ足',0)}・届かず {v.get('届かず',0)}  率 {w_/max(w_+l_,1):.0%}  合計 {w_*T-l_*S:+d} pips(同じ足は損と数えると {w_*T-(l_+v.get('同じ足',0))*S:+d})")
