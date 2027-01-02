"""実験。観測専用 / READY通知不可 / 売買未使用。BI 3 回目の K14(5 分足・4 時間足)を別に作り直して照らす。勝ち負けは見ない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
D='research_pdca/v7_scenes/tables/';R=lambda f:pd.read_csv(D+f,comment='#',low_memory=False)
a=R('step_bi_table.csv.gz');b=R('step_bi3_table.csv.gz');d=a.merge(b,on='id');m,_=load();m=m.set_index('t')
g=m.resample('5min',label='right',closed='left').agg({'BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna();x=g.index.values;H,L,C=g.BidHigh.values,g.BidLow.values,g.BidClose.values
t=pd.to_datetime(d.time_utc).values;s=np.where(d.side=='買い',1,-1)
e=np.searchsorted(x,t,'right')-1;now=C[e]
for k in('m5','scene','h4','d'):
    for v in('k14','k14b'):
        px=d[f'{v}_{k}_px'];ok=px.notna();w=(s*(now-px)*100)
        dd=d[f'{v}_{k}_dist_pips'];print(k,v,'pips 違い',int((abs(w-dd)[ok]>.11).sum()),'/',int(ok.sum()),'崩れた行で線の向こう側に今もいる',int(((d[f'{v}_{k}_held']=='×')&(w<0)).sum()),'崩れ',int((d[f'{v}_{k}_held']=='×').sum()),'崩れていないのに向こう側',int(((d[f'{v}_{k}_held']=='○')&(w<0)).sum()))
# 5 分足:使った値段が本当に山谷の値段か、そこから後に終値で崩れたか
bad=nf=n=0
for i in range(len(d)):
    p=d.k14_m5_px[i]
    if pd.isna(p):continue
    n+=1;src=L if s[i]>0 else H;j=e[i]-int(d.k14_m5_age[i]) if not pd.isna(d.k14_m5_age[i]) else None
    c=[z for z in(j-1,j,j+1) if 0<=z<len(src) and abs(src[z]-p)<1.1e-3]
    if not c:nf+=1;continue
    br=(s[i]*(C[c[0]+1:e[i]+1]-p)<-1e-9).any();bad+=br!=(d.k14_m5_held[i]=='×')
print('5分足の値段が山谷に無い',nf,'崩れたかの違い',bad,'/',n)
print('k20 場面の線',d.k20_scene_line_lost_why.value_counts().to_dict())
# 違う行の中身:値段と並んだ終値か、同じ値段の山谷が 2 つあるか
for i in range(len(d)):
    p=d.k14_m5_px[i];src=L if s[i]>0 else H;j=e[i]-int(d.k14_m5_age[i]);c=[z for z in(j-1,j,j+1) if abs(src[z]-p)<1.1e-3];w=s[i]*(C[c[0]+1:e[i]+1]-p)*100
    if (w<-1e-7).any()!=(d.k14_m5_held[i]=='×'):print(d.id[i],d.k14_m5_held[i],'一番深い終値',round(w.min(),3),'候補',len(c),'崩れた足は何本目',int(np.argmax(w<-1e-7))+1,'全',len(w))
