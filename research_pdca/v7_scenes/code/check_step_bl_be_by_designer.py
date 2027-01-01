"""実験。観測専用 / READY通知不可 / 売買未使用。BL(三角の抜け)と BE(○×のまとめ方)を別に確かめる。勝ち負けは無い。"""
import glob, numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'
L=[]
for x in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')):
    m=pd.read_csv(x);m['t']=pd.to_datetime(m.DateTime,format='%m/%d/%Y %H:%M:%S.%f');L.append(m[m.t<'2024-02-01'])
m=pd.concat(L).drop_duplicates('t').sort_values('t').set_index('t')
B={}
for n in(5,15):
    g=m.resample(f'{n}min',label='right',closed='left').agg({'BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna();B[f'M{n}']=g
T=pd.read_csv(D+'step_bl_tri.csv.gz',comment='#',low_memory=False)
bad={};n=0
def err(k,i):bad.setdefault(k,[]).append(i)
for r in T.itertuples():
    b=B[r.tf];ix=b.index;n+=1
    try:ua,ub,la,lb,f,z=(ix.get_loc(pd.Timestamp(t)) for t in(r.upper_a_t,r.upper_b_t,r.lower_a_t,r.lower_b_t,r.found_t,r.c_break_t))
    except KeyError:err('時刻が足に無い',r.id);continue
    for k,col,px in((ua,'BidHigh',r.upper_a_px),(ub,'BidHigh',r.upper_b_px),(la,'BidLow',r.lower_a_px),(lb,'BidLow',r.lower_b_px)):
        if abs(b[col].iloc[k]-px)>.0011:err('線の点が足の高値安値',r.id);break
    i=np.arange(f,z+1);U=r.upper_a_px+(r.upper_b_px-r.upper_a_px)*(i-ua)/(ub-ua);W=r.lower_a_px+(r.lower_b_px-r.lower_a_px)*(i-la)/(lb-la);c=b.BidClose.values[f:z+1]
    up,dn=c>U+.001,c<W-.001
    if (up[:-1]|dn[:-1]).any():err('もっと早く抜けている',r.id)
    if not (up[-1] if r.c_side=='上' else dn[-1]):err('抜けた側',r.id)
    if abs((U if r.c_side=='上' else W)[-1]-r.c_line_px)>.0011:err('線の値段',r.id)
    if pd.notna(r.c_entry_px):
        e=m.loc[m.index>=pd.Timestamp(r.c_break_t)].iloc[0]if 0 else m.iloc[m.index.searchsorted(pd.Timestamp(r.c_break_t))]
        s=1 if r.c_side=='上' else -1
        if abs((e.AskOpen if s>0 else e.BidOpen)-r.c_entry_px)>.0011:err('入る値段',r.id)
        if pd.notna(r.c_stop_px) and abs(s*(r.c_entry_px-r.c_stop_px)*100-r.c_stop_pips)>.11:err('損切り幅',r.id)
        for q in('t7','t10'):
            p,w,k=(getattr(r,f'c_{a}') for a in(q+'_px',q+'_pips','K56_'+q))
            if pd.notna(p):
                if abs(s*(p-r.c_entry_px)*100-w)>.11:err('利確幅 '+q,r.id)
                if (w>=2*r.c_stop_pips)!=(k=='倍率合格') and abs(w-2*r.c_stop_pips)>.25:err('倍率 '+q,r.id)
print('BL',n,{k:(len(v),v[:5]) for k,v in bad.items()},'同じ抜けをまとめた数',T.c_break_key_first.nunique(),'今の行に無い',int(T.c_ids_same_break.isna().sum()))
E=pd.concat([pd.read_csv(D+f'step_be_{p}.csv.gz',comment='#',low_memory=False) for p in('halfyear','2y_extra')])
def three(x):return np.where((x=='×').any(axis=1),'×',np.where((x!='○').any(axis=1),'分からない','○'))
q=lambda p:[c for c in E if c.startswith(p+'_') and not c.endswith('_why')]
k47=[c for c in E if c.startswith('K47_') and not c.endswith('_why') and c[4:] not in('agree','disagree','unknown')]
k49=['K49_'+a for a in('ダウ','線','平均線','オシレーター','値動き')]
k50=[c for c in q('K50') if c[4:5] in '123567' and c[4:5].isdigit() and not c.startswith('K50_4')]
o,u=(E[k49]=='○').sum(axis=1),(~E[k49].isin(['○','×'])).sum(axis=1)
# 「分からない」には「見たがどちらでもない」と「材料が無い」がある。多い場合の数は理由の文から読み、○の数と範囲は自分で数えて照らす
h=E.K49_why.str.extract(r'○は(\d)(?:〜(\d))?個').astype(float);lo,hi=h[0],h[1].fillna(h[0])
print('K49 ○の数の違い',int((lo.values!=o.values).sum()),'多い場合が範囲の外',int(((hi.values<o.values)|(hi.values>(o+u).values)).sum()))
e49=np.where(o>=3,'○',np.where(hi>=3,'分からない','×'))
print('BE',len(E),'K47の列',len(k47),'違い K48',int((three(E[k47])!=E.K48).sum()),'K49',int((e49!=E.K49).sum()),'K50',int((three(E[k50])!=E.K50).sum()))
S=E[E.K18!='対象外']
print('K18 対象',len(S),'どちらか違い',int((((S.K18_steep=='○')|(S.K18_outer=='○'))!=(S.K18_j1_either=='○')).sum()),'両方違い',int((((S.K18_steep=='○')&(S.K18_outer=='○'))!=(S.K18_j2_both=='○')).sum()))
noind=(E[['K49_ダウ','K49_線','K49_値動き']]=='○').sum(axis=1)
print('K49○',int((E.K49=='○').sum()),'指標抜きで3個',int(((E.K49=='○')&(noind>=3)).sum()),'K50問2',E['K50_2 反発を支える線がある'].value_counts().to_dict())
print('K48を止める×',{c[4:]:int((E[c]=='×').sum()) for c in k47})
