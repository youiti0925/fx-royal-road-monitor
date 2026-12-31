"""別ルートの実験(所有者 M630・M631)。王道の検証ではない。門(study_gate)は通っていない。
すぐ入った時の勝ち(10 pips 先に伸びた)と負け(10 pips 先に逆)を、入る時点までの値動きで比べる。
先の足は使わない。分け目は 2023-02-10 の 116 個のまん中の値で決め、残りの 4 日(400 個)でも同じ分け目で確かめる。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))])
tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
m = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["o", "h", "l", "c"]]
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_5days.csv", comment="#", dtype=str, keep_default_na=False)
rows = []
for _, r in s.iterrows():
    t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1; e = float(r.close)
    w = m.loc[t:t + pd.Timedelta(minutes=240)]
    if len(w) < 30: continue
    fav = ((w.h - e) if sg == 1 else (e - w.l)).values * 100; adv = ((e - w.l) if sg == 1 else (w.h - e)).values * 100
    f = np.where(fav >= 10)[0]; a = np.where(adv >= 10)[0]
    fi = f[0] if len(f) else 10**9; ai = a[0] if len(a) else 10**9
    if fi == ai: continue
    b = m.loc[t - pd.Timedelta(minutes=240):t - pd.Timedelta(minutes=1)]  # 入る時点までの 1 分足
    def last(n): return b.iloc[-n:]
    mv = lambda n: (e - last(n).o.iloc[0]) * 100 * sg                      # 直前 n 分で、入る向きに何 pips 動いたか
    rng = lambda n: (last(n).h.max() - last(n).l.min()) * 100
    def room(n):  # 直前 n 分の端まで、入る向きにあと何 pips(0 = もう端にいる)
        x = last(n); return (x.h.max() - e) * 100 if sg == 1 else (e - x.l.min()) * 100
    def back(n):  # 直前 n 分の反対の端から、もう何 pips 来たか
        x = last(n); return (e - x.l.min()) * 100 if sg == 1 else (x.h.max() - e) * 100
    b5 = last(5); body = (b5.c.iloc[-1] - b5.o.iloc[0]) * 100 * sg; r5 = max(rng(5), 0.1)
    px = [float(x) for x in r.line_px.split(" / ") if x]
    over = min(abs(e - p) for p in px) * 100
    one = (last(15).c - last(15).o).values * sg; run = 0
    for v in one[::-1]:
        if v > 0: run += 1
        else: break
    d = dict(id=r.id, day=r.time_jst[:10], win=int(fi < ai),
             抜けた足の実体=body, 抜けた足で端の近くで閉じた割合=((b5.c.iloc[-1] - b5.l.min()) if sg == 1 else (b5.h.max() - b5.c.iloc[-1])) * 100 / r5,
             線をどれだけ越えて閉じたか=over, 直前15分の動き=mv(15), 直前30分の動き=mv(30), 直前60分の動き=mv(60), 直前120分の動き=mv(120), 直前240分の動き=mv(240),
             直前60分の幅=rng(60), 直前240分の幅=rng(240), 直前60分の端まで=room(60), 直前240分の端まで=room(240),
             直前60分の反対の端から=back(60), 直前240分の反対の端から=back(240), 直前240分の幅の中の位置=back(240) / max(rng(240), 0.1),
             同じ向きの1分足が続いた本数=run, 直前5分の幅=r5, 直前15分の幅=rng(15),
             その線の何回目の抜けか=float(r.min_nth or 0), 線の本数=float(r.n_lines), 時刻=int(r.time_jst[11:13]),
             四時間足の向きと同じ=float(int(r.view_h4 or 0) * sg), 型がある=float(r.has_type123 == "○"), 新しい線=float(r.any_fresh == "○"))
    rows.append(d)
o = pd.DataFrame(rows); o.to_csv(R + "research_pdca/v8_timing116/tables/hints.csv", index=False)
A = o[o.day == "2023-02-10"]; B = o[o.day != "2023-02-10"]
print(f"2/10: {len(A)} 回 勝ち {A.win.sum()} ({A.win.mean():.0%})   残り 4 日: {len(B)} 回 勝ち {B.win.sum()} ({B.win.mean():.0%})")
res = []
for c in o.columns[3:]:
    cut = A[c].median()
    if A[c].nunique() <= 3: cut = 0.5 if set(A[c].unique()) <= {0.0, 1.0} else 0
    def wr(X, hi): g = X[X[c] > cut] if hi else X[X[c] <= cut]; return len(g), g.win.sum(), (g.win.mean() if len(g) else np.nan)
    ah, al, bh, bl = wr(A, 1), wr(A, 0), wr(B, 1), wr(B, 0)
    res.append((c, round(cut, 2), ah, al, bh, bl, (ah[2] - al[2]), (bh[2] - bl[2])))
res.sort(key=lambda x: -abs(x[6]) if np.sign(x[6]) == np.sign(x[7]) else 1)
for c, cut, ah, al, bh, bl, da, db in res:
    same = "同じ向き" if np.sign(da) == np.sign(db) else "逆"
    print(f"{c}(分け目 {cut}) 2/10: 大 {ah[1]}/{ah[0]}={ah[2]:.0%} 小 {al[1]}/{al[0]}={al[2]:.0%} | 4日: 大 {bh[1]}/{bh[0]}={bh[2]:.0%} 小 {bl[1]}/{bl[0]}={bl[2]:.0%}  差 {da:+.0%} / {db:+.0%} {same}")
