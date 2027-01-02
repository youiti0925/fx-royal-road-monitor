"""実験。観測専用。斜めの線の B(線から一番遠い所)を、5分足から別の書き方で確かめる(手順CJ)。勝ち負けは計算しない。"""
import numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'; z=np.load(D+'step_ch_m5.npz'); t=z['end'].astype('datetime64[m]')
r=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False).set_index('id')
p=r('step_cj_points.csv.gz'); o=r('step_bk5_points.csv.gz').loc[p.index]
s=p[(p.kind!='三角')&(pd.to_numeric(p.slope_per_h).abs()>1e-9)]; far=short=0; bad=[]
for q in s.itertuples():
    sg=1 if q.side=='買い' else -1; f=lambda x:int(np.searchsorted(t,np.datetime64(x,'m'))); a,b,c=f(q.A_t),f(q.B_t),f(q.C_t)
    ta,la,tc,lc=t[a],float(q.A_line_px),t[c],float(q.C_line_px); i=np.arange(a,c)
    if c<=a: short+=1; continue
    ln=la+(lc-la)*((t[i]-ta)/(tc-ta)); d=sg*((z['h'] if sg>0 else z['l'])[i]-ln); k=i[int(np.argmax(d))]; far+=1
    if k!=b and d.max()-d[b-a if b<c else -1]>.0015: bad.append((q.Index,q.B_t,str(t[k]),round(100*(d.max()-d[min(b,c-1)-a]),2)))
print('斜め',len(s),'確かめた',far,'A〜C で線からもっと遠い足がある',len(bad),bad[:6],'短い',short)
fl=p.index.difference(s.index); print('水平・首・三角の点の違い',int((p.loc[fl,['A_t','B_t','C_t','D_t','B_px']]!=o.loc[fl,['A_t','B_t','C_t','D_t','B_px']]).any(axis=1).sum()),'B が変わった斜め',int((s.B_t!=o.loc[s.index].B_t).sum()))
n=0
for i,b,k,_ in bad:
    T=np.datetime64(p['T'][i],'m'); br=t[np.searchsorted(t,T)-int(float(p.break_ago_bars[i]))]; n+=np.datetime64(k)<br
print('そのうち、もっと遠い足が「抜けた足」より前にある(前のだまし抜け)',n,'/',len(bad))
for i,b,k,v in bad:
    T=np.datetime64(p['T'][i],'m'); br=t[np.searchsorted(t,T)-int(float(p.break_ago_bars[i]))]
    if not np.datetime64(k)<br: print(i,p.side[i],'抜けた足',br,'表のB',b,'もっと遠い',k,'差pips',v,'C',p.C_t[i],'T',T)
# 週末をまたぐ線は、時計の時間でなく足の本数で進む。上の 3 行を足の本数で見直す
for i,b,k,v in bad:
    T=np.datetime64(p['T'][i],'m'); e=np.searchsorted(t,T); ic=e-int(float(p.break_ago_bars[i]))
    if np.datetime64(k)<t[ic]: continue
    f=lambda x:int(np.searchsorted(t,np.datetime64(x,'m'))); a,c=f(p.A_t[i]),f(p.C_t[i]); la,lc=float(p.A_line_px[i]),float(p.C_line_px[i]); sg=1 if p.side[i]=='買い' else -1
    j=np.arange(ic,c); d=sg*((z['h'] if sg>0 else z['l'])[j]-(la+(lc-la)*(j-a)/(c-a))); print('足の本数で見直し',i,'一番遠い',t[j[int(np.argmax(d))]],'表のB',b)
