"""別ルートの実験(所有者 M630)。王道の検証ではない。門(study_gate)は通っていない。
2023-02-10 の 116 個の場面について、場面の足が閉じた後、1 分足で値段がどう動いたかを測る。
入る・損切り・利確の決まりは作らない。測るだけ。"""
import sys, glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_2023*.csv.gz"))])
tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
m = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["o", "h", "l", "c"]]
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_5days.csv", comment="#", dtype=str, keep_default_na=False)
day = sys.argv[1] if len(sys.argv) > 1 else "2023-02-10"
if day != "all": s = s[s.time_jst.str.startswith(day)]
H = 240  # 後ろを見る分数
rows = []
for _, r in s.iterrows():
    t0 = pd.Timestamp(r.time_utc.replace("Z", "")).tz_localize(None) if "T" in r.time_utc or "Z" in r.time_utc else pd.Timestamp(r.time_utc)
    sg = 1 if r.side == "買い" else -1
    e = float(r.close)
    w = m.loc[t0:t0 + pd.Timedelta(minutes=H)]
    w = w[w.index > t0 - pd.Timedelta(seconds=1)]
    if len(w) < 30: continue
    fav = (w.h - e) * 100 if sg == 1 else (e - w.l) * 100
    adv = (e - w.l) * 100 if sg == 1 else (w.h - e) * 100
    mins = ((w.index - t0).total_seconds() / 60).values
    d = dict(id=r.id, time_jst=r.time_jst, side=r.side, types=r.types, tf=r.tf, min_nth=r.min_nth, any_fresh=r.any_fresh,
             has_type123=r.has_type123, view_h4=r.view_h4, after_outcome=r.after_outcome, group_px_no=r.group_px_no, close=e)
    for hz in (15, 30, 60, 120, 240):
        k = mins <= hz
        d[f"fav{hz}"] = round(fav[k].max(), 1); d[f"adv{hz}"] = round(adv[k].max(), 1)
    d["t_fav240"] = int(mins[fav.values.argmax()])
    # 一番伸びた所までの間に、どれだけ逆に行ったか(待てば良かった深さ)と、その時刻
    k = mins <= d["t_fav240"]
    d["adv_before_best"] = round(adv[k].max(), 1) if k.any() else 0.0
    d["t_adv_before_best"] = int(mins[k][adv[k].values.argmax()]) if k.any() else 0
    # どっちに先に届いたか(同じ 1 分足で両方なら「不明」)
    for X in (5, 10, 15, 20):
        f = np.where(fav.values >= X)[0]; a = np.where(adv.values >= X)[0]
        fi = f[0] if len(f) else 10**9; ai = a[0] if len(a) else 10**9
        d[f"first{X}"] = "どちらも届かず" if fi == ai == 10**9 else ("不明" if fi == ai else ("先に伸びた" if fi < ai else "先に逆"))
    # 逆に 5 / 10 行ったら諦める時、その前にどこまで伸びたか
    for S in (5, 10, 15):
        a = np.where(adv.values >= S)[0]
        end = a[0] if len(a) else len(fav)
        d[f"fav_before_adv{S}"] = round(fav.values[:end].max(), 1) if end > 0 else 0.0
    rows.append(d)
o = pd.DataFrame(rows)
out = R + f"research_pdca/v8_timing116/tables/timing_{day}.csv"
o.to_csv(out, index=False); print(len(o), out)
