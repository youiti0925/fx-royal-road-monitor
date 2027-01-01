# AI(設計)の別計算: K06 の 24 本の窓を 1 分足から自分で作る(係のプログラムは見ない)
import pandas as pd, numpy as np, glob, sys
MODE=sys.argv[1]
T='/home/user/fx-royal-road-monitor/research_pdca/v7_scenes/tables/'
k=pd.read_csv(T+'step_tr_k06k01.csv.gz',dtype=str,keep_default_na=False,comment='#').set_index('id')
fs=sorted(glob.glob('/home/user/fx-royal-road-monitor/data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz'))
L=[]
for f in fs:
    d=pd.read_csv(f,usecols=['DateTime','BidHigh','BidLow','BidClose']); d['t']=pd.to_datetime(d['DateTime'],format='%m/%d/%Y %H:%M:%S.%f'); L.append(d[d.t<'2024-02-01'])
d=pd.concat(L).drop_duplicates('t').set_index('t').sort_index()
h=d.resample('1h').agg({'BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna()
rng=np.random.default_rng(7); ch=k[k['K06_新']!=k['K06_前']]; ids=list(ch.index)+list(rng.choice(k.index,200,replace=False))
bad=0;n=0
for i in ids:
    r=k.loc[i]; t=pd.Timestamp(r['入る時刻_utc'])
    part=d.loc[t.floor('1h'):t-pd.Timedelta(minutes=1)] if t!=t.floor('1h') else d.iloc[:0]
    full=h[h.index<t.floor('1h')]
    w=full.iloc[-23:] if len(part) else full.iloc[-24:]
    H=list(w.BidHigh)+([part.BidHigh.max()] if len(part) else []); Lo=list(w.BidLow)+([part.BidLow.min()] if len(part) else []); c=part.BidClose.iloc[-1] if len(part) else w.BidClose.iloc[-1]
    atr=float(r['K06_ATRpips'])/100
    H=np.array(H);Lo=np.array(Lo); V={}
    for nm,off in (('同じ足も',0),('後の足だけ',1)):
        V[nm]=(max((H[a]-Lo[a+off:].min()) for a in range(len(H)-off))/atr, max((H[a+off:].max()-Lo[a]) for a in range(len(H)-off))/atr)
    dn,up=V[MODE]; rn=0
    n+=1
    ok=abs(dn-float(r['K06_下げATR']))<0.03 and abs(up-float(r['K06_上げATR']))<0.03
    if not ok:
        bad+=1
        if bad<6: print(i,t,round(dn,2),round(up,2),round(rn,2),r['K06_下げATR'],r['K06_上げATR'],r['K06_窓の始まり'],w.index[0])
print('見た',n,'違い',bad)
