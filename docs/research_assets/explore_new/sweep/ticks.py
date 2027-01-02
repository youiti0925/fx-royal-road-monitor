# count only (no outcomes): piercings of one price step that fell just short of 1.2 pips
exec(open("run.py").read().split("res=dict(cells")[0])
import numpy as np
for ref in ("PD","PW","ASIA"):
    rh,rl=REF[ref]
    with np.errstate(invalid="ignore"):
        a=((h-rh>=0.9*PIP)&(h-rh<1.2*PIP-TOL)&(c<rh-TOL)).sum(); b=((rl-l>=0.9*PIP)&(rl-l<1.2*PIP-TOL)&(c>rl+TOL)).sum()
    print(ref,int(a+b))
