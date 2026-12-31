"""別ルートの実験(所有者 M630「入るタイミングと利確と諦めるタイミング」、M659「勝てる入り方といい利確の仕方を見つけろ」)。王道の検証ではない。門は通っていない。
半年分の場面 12,276 行(買い・売りの向きは表のまま)で、入り方 5 通り × 降り方 6 通り = 30 通りを全部並べる。1 分足を順に見る(同じ足で損切りと利確の両方なら損切り)。費用 0.5 pips。
入り方(合図の足から 30 分以内。条件が来なければ入らない):
  すぐ      = 合図の足の終値で入る
  線で待つ  = 値段が場面の線(一番近い線)まで戻ったら、線の値段で入る
  線で返す  = 線まで戻った後、入る向きに閉じた最初の 1 分足の終値で入る
  5戻って返す= 合図から 5 pips 逆へ行った後、入る向きに閉じた最初の 1 分足の終値で入る
  勢いで入る = 合図の後、入る向きに 3 pips 以上の実体の 1 分足が出たら、その終値で入る
降り方:
  10/10   = 利確 10・損切り 10
  5/10    = 利確 5・損切り 10
  15/7    = 利確 15・損切り 7
  20/7    = 利確 20・損切り 7
  伸びねば降りる = 損切り 7。5 分たって +2 未満なら降りる。+5 に届いたら損切りを入った値段へ。その後は一番良い所から 5 戻したら降りる。最長 60 分
  追いかける    = 損切り 7。一番良い所から 7 戻したら降りる(最初から)。最長 120 分
出力: tables/entry_exit.csv(1 行 = 1 場面 × 入り方、降り方ごとの pips)。前半(〜2022-11)・後半で分けて出す。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
T = m[tc].values; O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values; n = len(C); Tm = T.astype("datetime64[m]").astype(np.int64)
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
def fixed(j, e, sg, tp, sl, mx=240):
    for k in range(j + 1, min(j + mx, n)):
        lo = (L[k] - e) * sg if sg == 1 else (e - H[k]); hi = (H[k] - e) if sg == 1 else (e - L[k])
        if lo <= -sl: return -sl * 100
        if hi >= tp: return tp * 100
    return (C[min(j + mx, n - 1)] - e) * sg * 100
def giveup(j, e, sg):
    stop = -.07; best = 0
    for a, k in enumerate(range(j + 1, min(j + 61, n)), 1):
        lo = (L[k] - e) * sg if sg == 1 else (e - H[k]); hi = (H[k] - e) if sg == 1 else (e - L[k]); c = (C[k] - e) * sg
        if lo <= stop: return stop * 100
        best = max(best, hi)
        if best >= .05: stop = max(stop, 0.0, best - .05)
        if a == 5 and c < .02: return c * 100
    return (C[min(j + 60, n - 1)] - e) * sg * 100
def trail(j, e, sg):
    stop = -.07; best = 0
    for k in range(j + 1, min(j + 121, n)):
        lo = (L[k] - e) * sg if sg == 1 else (e - H[k]); hi = (H[k] - e) if sg == 1 else (e - L[k])
        if lo <= stop: return stop * 100
        best = max(best, hi); stop = max(stop, best - .07)
    return (C[min(j + 120, n - 1)] - e) * sg * 100
rows = []
for r in s.itertuples():
    i = np.searchsorted(T, np.datetime64(pd.Timestamp(r.time_utc))) - 1
    if i < 300 or i + 400 > n or Tm[i + 300] - Tm[i] > 320: continue
    sg = 1 if r.side == "買い" else -1; e0 = float(r.close); px = [float(v) for v in r.line_px.split(" / ") if v.strip()]; line = min(px, key=lambda p: abs(p - e0)) if px else e0
    ent = {"すぐ": (i, e0)}; touched = None; dipped = None
    for j in range(i + 1, i + 31):
        adv = (L[j] if sg == 1 else H[j])
        if touched is None and (adv - line) * sg <= 0: touched = j; ent.setdefault("線で待つ", (j, line if (O[j] - line) * sg > 0 else O[j]))
        if dipped is None and (adv - e0) * sg <= -.05: dipped = j
        up = (C[j] - O[j]) * sg > 0
        if touched is not None and up and "線で返す" not in ent: ent["線で返す"] = (j, C[j])
        if dipped is not None and up and "5戻って返す" not in ent: ent["5戻って返す"] = (j, C[j])
        if (C[j] - O[j]) * sg >= .03 and "勢いで入る" not in ent: ent["勢いで入る"] = (j, C[j])
    for nm, (j, e) in ent.items():
        rows.append(dict(id=r.id, t=r.time_utc, entry=nm, wait=j - i, slip=(e - e0) * sg * 100, **{"10/10": fixed(j, e, sg, .10, .10), "5/10": fixed(j, e, sg, .05, .10), "15/7": fixed(j, e, sg, .15, .07), "20/7": fixed(j, e, sg, .20, .07), "伸びねば降りる": giveup(j, e, sg), "追いかける": trail(j, e, sg)}))
d = pd.DataFrame(rows); d.to_csv(R + "research_pdca/v8_timing116/tables/entry_exit.csv", index=False); d["half"] = np.where(d.t < "2022-12-01", "前", "後")
for nm in ("すぐ", "線で待つ", "線で返す", "5戻って返す", "勢いで入る"):
    q = d[d.entry == nm]; print(f"== {nm}: {len(q)} 回(前 {(q.half == '前').sum()}・後 {(q.half == '後').sum()})、待った分の真ん中 {q.wait.median():.0f}、合図の値段より {q.slip.median():+.1f} pips")
    for x in ("10/10", "5/10", "15/7", "20/7", "伸びねば降りる", "追いかける"):
        print(f"   {x:8s}", " | ".join(f"{h} 勝{(y[x] - .5 > 0).mean():.0%} 1回{(y[x] - .5).mean():+.2f} 計{(y[x] - .5).sum():+.0f}" for h, y in q.groupby("half", sort=False)))
