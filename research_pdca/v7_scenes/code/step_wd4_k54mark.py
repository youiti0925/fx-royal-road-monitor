"""実験。観測専用。K54: 目印を越えていた行の目印と一番端を 1 分足で確かめる。code/ で python3 -B - < step_wd4_k54mark.py。勝ち負けは読まない。"""
import importlib.util, sys
sys.dont_write_bytecode=True
import numpy as np, pandas as pd
sp=importlib.util.spec_from_file_location("cv","step_cv_build.py"); CV=importlib.util.module_from_spec(sp); sp.loader.exec_module(CV)
m1=CV.A.load()[0]; m1=m1[m1.t<pd.Timestamp("2024-02-01")]
t=m1.t.values.astype("datetime64[ns]"); lo=m1.BidLow.values; hi=m1.BidHigh.values
m=pd.read_csv('../tables/step_dw7_main.csv.gz',dtype=str,keep_default_na=False,comment='#')
k=pd.read_csv('../tables/step_wd3_k54add.csv',comment='#',dtype=str,keep_default_na=False).set_index('id')
m=m[m.直した理由.str.startswith('目印')|m.直した理由.str.startswith('前の損切り')]
out=[]
for r in m.itertuples():
    sg=1 if r.向き=='買い' else -1; px=lo if sg>0 else hi
    T=np.datetime64(r.入る時刻_utc,'ns'); n=int(np.searchsorted(t,T-np.timedelta64(1,'m'),'right'))
    stop=float(r.損切り); end=round(stop+sg*.01,3)
    if r.直した理由.startswith('目印'):
        mark=round(float(r.損切り_前)+sg*.01,3); start=None
        pips=float(r.直した理由.split('入る前に')[1].split('pips')[0])
        assert abs(round(sg*(mark-end)*100,1)-pips)<.051,(r.id,mark,end,pips)
    else:
        x=k.loc[r.id]; mark=float(x['同じ部品の山谷']); 
        d=x['同じ部品の山谷の時刻']; y=r.入る時刻_utc[:4]
        start=d
    # 目印を付けた 1 分足(端が目印と同じ)を新しい方から探し、その後で越えて一番端が end か
    ok=False; info=''
    for j in np.flatnonzero(np.abs(px[:n]-mark)<5e-4)[::-1]:
        if t[j] < T-np.timedelta64(20,'D'): break
        seg=px[j+1:n]
        if not len(seg): continue
        broke=np.flatnonzero(sg*(mark-seg)>5e-4)
        if not len(broke): continue
        ext=seg.min() if sg>0 else seg.max()
        if abs(ext-end)<5e-4:
            ok=True; info=(str(t[j])[:16], str(t[j+1+broke[0]])[:16], str(t[j+1:n][np.argmin(seg) if sg>0 else np.argmax(seg)])[:16]); break
    out.append((r.id,r.向き,mark,end,stop,ok,info,start))
bad=[o for o in out if not o[5]]
print(len(out),'合う',len(out)-len(bad),'合わない',len(bad))
for o in bad: print(o)
for o in out:
    if o[0] in ('R0625','R2410','R2444','X5027','R0039'): print(o)
pd.DataFrame([(o[0],o[2],o[3]) for o in out if o[5]],columns=['id','目印','一番端']).to_csv('../tables/step_wd4_k54mark.csv',index=False)
