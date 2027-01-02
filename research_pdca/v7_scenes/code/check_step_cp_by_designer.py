"""実験。観測専用。損切り s6 が「入る時刻までの一番新しい 5 分足の山谷の外」になっているかを別に確かめる。勝ち負けは計算しない。水平・首の線だけ。"""
import numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'; z=np.load(D+'step_ch_m5.npz'); t=z['end'].astype('datetime64[m]'); h,l=z['h'],z['l']
r=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False).set_index('id')
m=r('step_cm_trades.csv.gz'); p=r('step_co_points.csv.gz'); s=r('step_cp_stop.csv')
def stop(side,end,L):
    i=int(np.searchsorted(t,np.datetime64(end,'m'),'right'))-3; v=l if side=='買い' else -h; Lv=L if side=='買い' else -L
    for k in range(i,max(i-3000,2),-1):
        if v[k]<Lv and (v[k-2:k+3]>=v[k]).all(): return round(abs(v[k]-.01),3)
n=a=b=0; near=far=lo=bad=0; ex=[]
for i,q in m[m['形']=='e2'].iterrows():
    if p.kind.get(i) not in ('水平','首'): continue
    n+=1; L=float(p.C_line_px[i]); cur=float(q['損切り']); s0=stop(q['向き'],p['T'][i],L); s1=stop(q['向き'],q['入る時刻_utc'],L)
    a+=s0!=cur; b+=s1!=float(s['同じ値も山谷(入るまで)'][i])
    if s1!=cur:
        e=float(q['入る値段']); near+=abs(e-s1)<abs(e-cur); far+=abs(e-s1)>abs(e-cur); lo+=abs(float(q['利確'])-e)/abs(e-s1)<2-1e-9
print('水平・首',n,'場面の時刻までの山谷で表と違う',a,'| 入る時刻までの山谷で係と違う',b,'| 変わる行: 近く',near,'遠く',far,'2倍に足りなくなる',lo)
