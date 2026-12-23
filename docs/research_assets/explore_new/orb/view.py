import json,numpy as np
J=json.load(open("orb.json"));C=J["cells"]
print(J["meta"],J["span"],J["n"],J["nev"])
for k,v in C.items():
    if v["n"]==0: print(k,0);continue
    print(k,v["n"],v["skipped"],f'{v["win"]*100:.0f} be{v["be"]*100:.0f}/{v["be_real"]*100:.0f} pips{v["pips"]:+.2f}[{v["pips_ci"][0]:+.1f},{v["pips_ci"][1]:+.1f}] R{v["R"]:+.3f}[{v["R_ci"][0]:+.2f},{v["R_ci"][1]:+.2f}] g{v["gross_pips"]:+.2f} rnd{v["rand_pips"]:+.2f} pct{v["pct"]:.0f}/{v["pct_pips"]:.0f} sub',[round(s["pips"],1) if s["n"] else None for s in v["sub"]],"stop",round(v["stop_pips"]),"dd",round(v["dd"],1),"tail",v["ntail"],"worst",round(v["worst"],2),v["minpool"])
for mode in ("break","fade",None):
    K=[v for k,v in C.items() if v["n"] and (mode is None or k.split("|")[1]==mode)]
    f=lambda g:sum(map(g,K))
    print(mode,len(K),"above R",f(lambda v:v["R_ci"][0]>0),"pips",f(lambda v:v["pips_ci"][0]>0),"below R",f(lambda v:v["R_ci"][1]<0),"pips",f(lambda v:v["pips_ci"][1]<0),
      "sub3 R",f(lambda v:all(s["R"] is not None and s["R"]>0 for s in v["sub"])),"pips",f(lambda v:all(s["pips"] is not None and s["pips"]>0 for s in v["sub"])),
      "exp",{m:{x:round(sum(v["ch_"+m][x] for v in K),2) for x in ("above","below","sub3")} for m in ("R","pips")},
      "pct>=97.5",f(lambda v:v["pct"]>=97.5),"<=2.5",f(lambda v:v["pct"]<=2.5),"meanpos",f(lambda v:v["pips"]>0),"gpos",f(lambda v:v["gross_pips"]>0))
# factor marginals
for s in ("LDN","NY"):
  for mode in ("break","fade"):
    for j,nm in enumerate(["narrow","agree","quiet"]):
        d=[C[f"{s}|{mode}|{e}|{fl[:j]}1{fl[j+1:]}"]["pips"]-C[f"{s}|{mode}|{e}|{fl[:j]}0{fl[j+1:]}"]["pips"] for e in ("S1","S2","S3") for fl in [a+b+c for a in "01" for b in "01" for c in "01"] if fl[j]=="0"]
        print(s,mode,nm,round(np.mean(d),2),sum(x>0 for x in d),len(d))
