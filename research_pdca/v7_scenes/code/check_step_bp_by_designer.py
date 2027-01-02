"""実験。観測専用 / READY通知不可 / 売買未使用。BP の主の表(e2・s6・t10・2倍以上)を元の表から作り直して照らす。勝ち負けは見ない。"""
import pandas as pd,numpy as np
D='research_pdca/v7_scenes/tables/';R=lambda f,**k:pd.read_csv(D+f,comment='#',low_memory=False,**k)
a=R('step_bp_main.csv');p=R('step_bj_pre.csv.gz',usecols=['id','time_utc','side','stop_s6','target_t7','line_name']);e=R('step_bj_e2.csv.gz').drop(columns=[c for c in('time_utc','side') if c in R('step_bj_e2.csv.gz').columns]);t=R('step_ba5_t10.csv.gz',usecols=['id','t10_px','t10_src'])
m=p.merge(e,on='id').merge(t,on='id');s=m.side.map({'買い':1,'売り':-1});ok=m.e2_px.notna()
risk=(100*s*(m.e2_px-m.stop_s6)).round(1);gain=(100*s*(m.t10_px-m.e2_px)).round(1);rr=gain/risk
M=m[ok&(risk>0)&(rr>=2-1e-9)].copy();M['risk']=risk;M['rr']=rr
b=a[a['形']=='e2'];x=M.merge(b,on='id',how='outer',indicator=True,suffixes=('','_b'))
print('私の行',len(M),'係',len(b),x._merge.value_counts().to_dict(),'値のずれ',int(((x['利確']-x.t10_px).abs()>1e-6).sum()),int(((x['損切り']-x.stop_s6).abs()>1e-6).sum()),int(((x['入る値段']-x.e2_px).abs()>1e-6).sum()))
s=M.side.map({'買い':1,'売り':-1})
M['t7_rr']=(s*(M.target_t7-M.e2_px)*100)/M.risk
M['late']=(pd.to_datetime(M.e2_t)-pd.to_datetime(M.e2_break_t)).dt.total_seconds()/60
M['stop_inside']=s*(M.stop_s6-M.e2_bottom_px)>1e-9
pu=M.e2_push_px.notna()
M['stop_in_push']=pu&(s*(M.stop_s6-M.e2_push_px)>1e-9)
print('別の利確 t7 だと2倍に足りない',(M.t7_rr<2).sum(),'うち t7 の方が近い',((M.t7_rr<2)&(M.t7_rr<M.rr)).sum())
print('越えた足の始まりから入るまでの分',pd.cut(M.late,[-1,1,5,15,30,999]).value_counts(sort=False).to_dict())
print('損切りが直前の底の内側',M.stop_inside.sum(),'押しの内側',M.stop_in_push.sum(),' 内側の深さpips',((s*(M.stop_s6-M.e2_bottom_px)*100)[M.stop_inside]).describe().round(1).to_dict())
print(M.e2_status.value_counts().to_dict());print('損切り3pips未満',(M.risk<3).sum(),'スプレッドの3倍未満',(M.risk<3*M.e2_spread_pips).sum())
M[['id','risk','rr','t7_rr','late','stop_inside','stop_in_push','e2_status','t10_src']].round(2).to_csv(D+'step_bp_main_flags.csv',index=False)
tr=R('step_bl_tri.csv.gz');print('三角 2倍以上 元',(tr.c_rr_t10>=2-1e-9).sum(),'係',(a['形']!='e2').sum(),[c for c in tr.columns][:30])
print(M[M.id.isin(['X5535','R2088','R2145','X4390'])][['id','late','stop_inside','e2_status','e2_bottom_px','stop_s6','e2_break_t','e2_t']])
