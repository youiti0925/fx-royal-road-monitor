from v import *
import pickle, itertools
mine,=pickle.load(open("mine.pkl","rb"))
for s in ("LDN","NY"):
  for mode in ("break","fade"):
    for fi,nm in enumerate(["narrow","agree","quiet"]):
        d=[]
        for ex in RR:
            for fl in itertools.product([0,1],repeat=3):
                if fl[fi]==0:
                    f2=list(fl); f2[fi]=1
                    d.append(mine[f"{s}|{mode}|{ex}|{''.join(map(str,f2))}"]["pips"]-mine[f"{s}|{mode}|{ex}|{''.join(map(str,fl))}"]["pips"])
        print(s,mode,nm,"mean diff %.2f better %d/12"%(np.mean(d),sum(x>0 for x in d)))
print("NY break cells negative:",sum(v["pips"]<0 for k,v in mine.items() if k.startswith("NY|break")),"worst R overall",min((v["worst"],k) for k,v in mine.items()))
src=open("v.py").read().replace("0.2*PIP","0.0").replace("0.5*PIP","0.0")
ns={}; exec(compile(src,"vz","exec"),ns)
df=load(); EV=evdays(); D=ns["Data"](df); D.sp=D.sp*0
for s,mode,ex in [("NY","break","S1"),("NY","break","S2"),("LDN","break","S1")]:
    I=ns["dayinfo"](D,s,EV); sig=ns["signals"](D,s,I); T=ns["trades"](D,s,I,sig,mode,ex)
    print("zero cost",s,mode,ex,"000 mean pips %.2f"%np.mean([x["pips"] for x in T]), "010 %.2f"%np.mean([x["pips"] for x in T if I[x["d"]]["pdir"]==x["sb"]]))
