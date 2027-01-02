"""実験。観測専用 / READY通知不可 / 売買未使用。BA の表を別に計算し直す(勝ち負けは無い)。"""
import pandas as pd, numpy as np, glob
t=pd.concat([pd.read_csv(f'research_pdca/v7_scenes/tables/step_ba_{s}.csv.gz',comment='#',low_memory=False) for s in('halfyear','2y_extra')],ignore_index=True)
print(len(t),list(t.columns))
sg=np.where(t.side=='買い',1,-1)
for s in('s1','s2','s3','s4'):
    w=sg*(t.entry-t[s+'_px'])*100;print(s,'幅の違い',int(((w-t[s+'_pips']).abs()>.06).sum()),'置けるの違い',int(((w>0)!=(t[s+'_ok']=='置ける')).sum()),'幅<3',int(((w>0)&(w<3)).sum()))
    d=t.rep_name.str.contains('斜め');out=sg*(t.line_now-t[s+'_px'])*100
    ok=(t[s+'_ok']=='置ける');a=d&ok;print('   斜めの線 行',int(a.sum()),'ATR半分に足りない',int((a&(out<.5*t.atr_m5_pips-.06)).sum()),'表の×',int((a&(t['K53_'+s]=='×')).sum()))
    for k in('t1','t2','t3','t4'):
        r=sg*(t[k+'_px']-t.entry)*100/w;g=ok&r.notna();print('   ',k,'2倍以上',int((g&(r>=2)).sum()),'表',int((t[f'K56_{s}_{k}']=='○').sum()),'食い違い',int((g&((r>=2)!=(t[f'K56_{s}_{k}']=='○'))).sum()),end='')
    print()
print('線の種類',t.rep_type.value_counts().to_dict());print('K53×の内訳 s4',t[t.K53_s4=='×'].rep_type.value_counts().to_dict(),'s2',t[t.K53_s2=='×'].rep_type.value_counts().to_dict())
fs=[f for f in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz')+glob.glob('data/ohlc/fxcm_m1_gapfill/USDJPY_m1_202[234]*.csv.gz'))]
m=pd.concat([pd.read_csv(f) for f in fs]);c=m.columns[0];m[c]=pd.to_datetime(m[c],utc=True,format='%m/%d/%Y %H:%M:%S.%f');m=m[m[c]<'2024-02-01'];m=m.drop_duplicates(c).sort_values(c)
print(list(m.columns));x=t.sample(400,random_state=7).copy();x['T']=pd.to_datetime(x.time_utc,utc=True)
j=pd.merge_asof(x.sort_values('T'),m.assign(k=m[c]+pd.Timedelta(minutes=1)).sort_values('k'),left_on='T',right_on='k')
ac=[q for q in m.columns if 'ask' in q.lower() and 'close' in q.lower() or q.lower() in('askclose','ask_c')];bc=[q for q in m.columns if 'bid' in q.lower() and 'close' in q.lower() or q.lower() in('bidclose','bid_c')]
print(ac,bc)
if ac and bc:
    e=np.where(j.side=='買い',j[ac[0]],j[bc[0]]);print('入る値段 400 行のうち違い',int((np.abs(e-j.entry)>.0006).sum()))
