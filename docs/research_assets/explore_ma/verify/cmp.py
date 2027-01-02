import pickle,json,numpy as np
d=pickle.load(open("res_repo.pkl","rb"))["res"]
J=json.load(open("../part_b.json"))
mx=0;bad=0;tot=0
for k,tr in d.items():
    if k.startswith("C|"): op=J["counter"][k[2:]]
    elif k.startswith("E|"): op=J["every"][k[2:]]
    else: op=J["main"][k]
    tot+=1
    n=len(tr)
    if n==0:
        if op["n"]!=0: print("N mismatch",k,n,op["n"]); bad+=1
        continue
    R=np.mean([x[2] for x in tr]); W=np.mean([x[3]>0 for x in tr]); P=np.mean([x[3] for x in tr])
    if n!=op["n"] or abs(R-op["R"])>0.005 or abs(W-op["win"])>0.005:
        bad+=1; print(k,"mine",n,round(W,3),round(R,3),"op",op["n"],round(op["win"],3),round(op["R"],3))
print("cells",tot,"mismatch",bad)
