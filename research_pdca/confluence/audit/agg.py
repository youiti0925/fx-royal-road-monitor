import re,glob,numpy as np,pandas as pd
tot={}
for f in glob.glob('out/??????.txt'):
    for l in open(f):
        m=re.match(r'A (.*) checked (\d+) different (\d+) sum_net (\S+) wins (\d+) sumwin (\S+)',l)
        if m: k=m[1]; tot[k]=tot.get(k,0)+np.array([float(m[i]) for i in range(2,7)])
        m=re.match(r'B (\S+) mine (\d+) theirs (\d+) .* price (\d+) ',l)
        if m: k='B '+m[1]; tot[k]=tot.get(k,0)+np.array([int(m[i]) for i in(2,3,4)])
for k,v in sorted(tot.items()):
    if k[:2]=='B ': print(k,'mine/theirs/same',v)
    else:
        n,b,s,w,sw=v; aw=sw/w; al=(sw-s)/(n-w); print(f'{k}: checked {n:.0f} different {b:.0f} win {100*w/n:.1f} BE {100*al/(aw+al):.1f} net {s/n:+.2f}')
# buckets, weekly-resampled, and years, own code
C='../trackA/out/cache/'; M=np.load(C+'meta.npz'); t=M['t']; wk=(t//1440+3)//7; yr=t.astype('datetime64[m]').astype('datetime64[Y]').astype(int)+1970
def st(v): w=v>0; return f'{100*w.mean():.1f}/{100*-v[~w].mean()/(v[w].mean()-v[~w].mean()):.1f} {v.mean():+.2f}'
for c,q in(('GBM_S10',0),('GBM_S15',1),('GBM_S07',2),('LOG_S07',2)):
    z=np.load(C+f'pred/{c}_real.npz'); r=z['rows']; p=100*z['p']; g=M['pips'][r,q]-.3; assert set(np.unique(yr[r]))==set(range(2018,2024))
    print(c,[(f'{a}-{b}',int(m.sum()),round(float(p[m].mean()),1),st(g[m])) for a,b in((0,45),(45,50),(50,55),(55,60),(60,65),(65,70),(70,100)) for m in [(p>=a)&(p<b)] if m.sum()>=100])
    if c=='GBM_S07':
        m=p>=70; print('  70+ by year',[(int(y),int((m&(yr[r]==y)).sum()),st(g[m&(yr[r]==y)])) for y in range(2018,2024) if (m&(yr[r]==y)).sum()>5])
    m=yr[z['top5']]; v=M['pips'][z['top5'],q]-.3; print('  top5',len(v),st(v),'%+.2f'%(v.mean()-.5))
def nw(x):
    e=x-x.mean(); n=len(x); return x.mean()/np.sqrt((e@e+2*sum((1-l/5)*(e[l:]@e[:-l]) for l in range(1,5)))/n/n)
d=pd.read_csv('../trackB/results/daily.csv.gz',parse_dates=['date']); d=d[d.date.dt.year.between(2018,2023)]
def wks(s): return s.groupby(d.date.dt.to_period('W')).sum().values
x=d['ball_0.3_base']; e=x.cumsum(); w=wks(x); print('B-ALL %.2f%% / 0.8 %.2f%% / nocredit0.8 %.2f%% t %.2f maxDD %.2f no5best %.2f'%(100*x.sum(),100*d['ball_0.8_base'].sum(),100*d['ball_0.8_nocredit'].sum(),nw(w),100*(e.cummax().clip(lower=0)-e).max(),100*(w.sum()-np.sort(w)[-5:].sum())),(100*x.groupby(d.date.dt.year).sum()).round(2).to_dict())
for b in range(1,9): s=d[f'B{b}_0.3']; print(f'B{b} %.2f%% t %.2f'%(100*s.sum(),nw(wks(s))),end='; ')
