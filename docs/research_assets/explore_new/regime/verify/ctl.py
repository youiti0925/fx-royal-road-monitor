import sys,json,numpy as np,pandas as pd,time
import v; v.MODE_GAPTR=1; v.WARM=69; v.FRI17=1
d=v.prep(v.load()); cells,thr,ok,D=v.run(d)
op=json.load(open("../result.json"))["cells"]
uh=d.uh.to_numpy(); atr=d.atr.to_numpy(); n=len(d); ym=d.ym.to_numpy()
pool={hh:np.flatnonzero(ok[:-1]&(uh[1:]==hh)) for hh in range(24)}
def wilson(w,nn,z=1.959964):
    p=w/nn; q=1+z*z/nn; m=(p+z*z/(2*nn))/q; hw=z*np.sqrt(p*(1-p)/nn+z*z/(4*nn*nn))/q; return m-hw,m+hw
keys=[("FADE",24,1.5,"low"),("FADE",24,2.0,"low"),("FOLLOW",48,None,"mid"),("FADE",48,2.5,"high"),("FADE",48,2.0,"high"),("FADE",24,2.0,"mid")]
S=int(sys.argv[1]) if len(sys.argv)>1 else 1000
for key in keys:
    df=cells[key]; name=f"{key[0]}|{key[1]}|{key[2] if key[2] else '-'}|{key[3]}"
    rng=np.random.default_rng(hash(name)%2**31)
    k=df.k.to_numpy(); s=df.s.to_numpy(); mult=df.D.to_numpy()*1e-4/atr[k]; hr=uh[k+1]
    means=[]; allpos=0
    for sd in range(S):
        R=[];M=[]
        for i in range(len(k)):
            kk=pool[hr[i]][rng.integers(len(pool[hr[i]]))]
            p,x,why=v.simulate(D,kk,int(s[i]),mult[i]*atr[kk])
            if p is None: continue
            R.append(p/(mult[i]*atr[kk]/1e-4)); M.append(ym[kk+1])
        R=np.array(R);M=np.array(M); means.append(R.mean())
        allpos+= all(R[(M>=lo)&(M<=hi)].mean()>0 for lo,hi in [("2024-03","2024-08"),("2024-09","2025-01"),("2025-02","2025-06")])
    means=np.array(means); real=df.R.mean()
    w=(df.P>0).sum(); wl=wilson(w,len(df))
    em=ym[k+1]; bm=df.R.groupby(em).sum()
    q=op[name]
    print(f"{name:18s} real={real:+.3f} ctl_mean={means.mean():+.3f}/{q['ctl']['R']:+.3f} pct={(means<real).mean()*100:.1f}/{q['ctl']['pct']:.1f} ctl_allpos={allpos/S:.3f}/{q['ctl']['p_allpos']:.3f} wilson=[{wl[0]*100:.1f},{wl[1]*100:.1f}]/[{q['wilson'][0]*100:.1f},{q['wilson'][1]*100:.1f}] bestmonth={bm.idxmax()} {bm.max():+.2f}R of total {df.R.sum():+.2f}R / op {q['best_month']} {q['best_R']:+.2f} {q['totR']:+.2f}",flush=True)
