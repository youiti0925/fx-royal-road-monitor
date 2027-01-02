"""実験。観測専用 / READY通知不可 / 売買未使用。BJ の確かめ用 12 行だけ。xA〜xD で降りる時刻と値段を、設計の文から別に書いて比べる。合計・勝率は出さない。"""
import glob, numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'
K=pd.read_csv(D+'step_bj_check12.csv',comment='#',dtype=str,keep_default_na=False)
P=pd.read_csv(D+'step_bj_pre.csv.gz',comment='#',dtype=str,keep_default_na=False).set_index('id')
L=[]
for x in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')):
    m=pd.read_csv(x);m['t']=pd.to_datetime(m.DateTime,format='%m/%d/%Y %H:%M:%S.%f');L.append(m[m.t<'2024-02-01'])
m=pd.concat(L).drop_duplicates('t').sort_values('t').set_index('t')
B=m.groupby(m.index.floor('5min')).agg(o=('BidOpen','first'),h=('BidHigh','max'),l=('BidLow','min'),c=('BidClose','last'))
p=B.c.shift();B['atr']=(np.maximum(B.h,p.fillna(B.h))-np.minimum(B.l,p.fillna(B.l))).ewm(alpha=1/14,adjust=False).mean();B['ma']=B.c.rolling(20).mean()
five=pd.Timedelta('5min');n=bad=0
for r in K.to_dict('records'):
    s=1 if r['side']=='買い' else -1
    for e in('e0','e1'):
        if not r[e+'_xA_t']:continue
        t0=pd.Timestamp(r[e+'_entry_t']);st=float(r[e+'_stop']);tp=float(r[e+'_target'])
        q=m[(m.index>=t0)&(m.index<t0+pd.Timedelta('5D'))]
        hi,lo,op=(q.BidHigh,q.BidLow,q.BidOpen) if s>0 else (q.AskHigh,q.AskLow,q.AskOpen)
        hs=(lo<=st+1e-9) if s>0 else (hi>=st-1e-9);ht=(hi>=tp-1e-9) if s>0 else (lo<=tp+1e-9)
        ev=q.index[(hs|ht).values];tA=ev[0];why='損切り' if hs[tA] else '利確'
        pA=(min(op[tA],st) if s>0 else max(op[tA],st)) if why=='損切り' else tp
        res={'xA':(why,tA,pA)}
        W=B[(B.index>=t0-pd.Timedelta('4D'))&(B.index<=tA)]
        low=(W.l if s>0 else -W.h).values;c=(s*W.c).values;ma=(s*W.ma).values;at=W.atr.values;ix=W.index
        # 線:12 行のうち水平は同じ値。斜めは xD の時刻だけ別なので e0・e1 の 2 点から傾きは取らず、水平だけ確かめる
        flat=('水平' in r['line']) or ('首' in r['line'] and False);ln=float(P.loc[r['id'],e+'_line_px'])*s
        k0=ix.searchsorted(t0,'right')-1;k0=k0 if ix[k0]+five>t0 else k0+1
        armed=False
        prev=k0-1
        armed=c[prev]>ma[prev]
        xB=xC=xD=None
        for k in range(k0,len(ix)):
            end=ix[k]+five
            if end>tA:break
            pv=[j for j in range(max(2,k-300),k-1) if low[j]<min(low[j-2:j]) and low[j]<=min(low[j+1:j+3])]
            if xB is None and pv and c[k]<low[pv[-1]]-1e-9:xB=end
            if xC is None:
                if armed and c[k]<ma[k]-1e-9:xC=end
                if c[k]>ma[k]:armed=True
            if xD is None and flat and c[k]<ln-.25*at[k]-1e-9:xD=end
        def out(z):
            if z is None:return res['xA']
            a=q[q.index>=z]
            if a.index[0]>tA:return res['xA']
            return('形',a.index[0],a.BidOpen.iloc[0] if s>0 else a.AskOpen.iloc[0])
        res.update(xB=out(xB),xC=out(xC))
        if flat:res['xD']=out(xD)
        for z,(w,t,v) in res.items():
            n+=1;ok=(w==r[f'{e}_{z}_reason'] and t==pd.Timestamp(r[f'{e}_{z}_t']) and abs(v-float(r[f'{e}_{z}_px']))<.0011)
            if not ok:bad+=1;print(r['no'],e,z,'私',w,t,round(v,3),'係',r[f'{e}_{z}_reason'],r[f'{e}_{z}_t'],r[f'{e}_{z}_px'])
print('比べた所',n,'違い',bad)
w=(pd.to_datetime(P.e1_t,errors='coerce')-pd.to_datetime(P.e0_t,errors='coerce')).dt.total_seconds()/60
print('e1 で入る行',int(w.notna().sum()),'e0 の 1 分後',int((w<=1).sum()),'5 分以内',int((w<=5).sum()))
