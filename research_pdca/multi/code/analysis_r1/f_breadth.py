"""Causal breadth: at each ORB signal, what had the other four pairs already done (first break of the day, any pdir status)?"""
import warnings; warnings.filterwarnings("ignore")
from common import *
from b_bins import table
pd.set_option("display.width",250)
u=pd.concat([pd.read_csv(OUT/"analysis_r1"/f"orb_unfiltered_{p}.csv") for p in PAIRS],ignore_index=True)
u["signal_close"]=pd.to_datetime(u.signal_close); u["date"]=u.signal_close.dt.normalize()
u["R"]=u.post_R; u["win"]=(u.R>0).astype(int); u["al"]=u.prev_day_dir_align
exp={"EURUSD":{"EUR":1,"USD":-1},"GBPUSD":{"GBP":1,"USD":-1},"USDJPY":{"USD":1,"JPY":-1},"AUDUSD":{"AUD":1,"USD":-1},"EURJPY":{"EUR":1,"JPY":-1}}
byd={d:g for d,g in u.groupby("date")}
res=[]
for r in u.itertuples():
    g=byd[r.date]; o=g[(g.pair!=r.pair)]
    prior=o[o.signal_close<r.signal_close]; same=o[o.signal_close==r.signal_close]; pb=o[o.signal_close<=r.signal_close]
    conf=opp=0
    for q in pb.itertuples():
        sh=set(exp[r.pair])&set(exp[q.pair])
        for c in sh:
            if exp[r.pair][c]*r.side==exp[q.pair][c]*q.side: conf+=1
            else: opp+=1
    res.append((len(prior),len(pb),conf,opp,int((pb.al==1).sum()),len(g)-1))
u[["n_prior","n_sofar","ccy_conf","ccy_opp","n_sofar_with","n_day_other"]]=res
u["ccy_net"]=u.ccy_conf-u.ccy_opp
for name,s in (("WITH pdir (the traded set)",u[u.al==1]),("AGAINST pdir",u[u.al==-1])):
    print("#########",name)
    for f,c in (("n_sofar",[-1,0,1,2,4]),("ccy_conf",[-1,0,1,4]),("ccy_opp",[-1,0,4]),("ccy_net",[-5,-1,0,1,4]),("n_sofar_with",[-1,0,1,4]),("n_day_other",[-1,1,2,3,4])):
        table(s,f,cuts=c)
u.to_pickle(OUT/"analysis_r1"/"orb_unfiltered_breadth.pkl")
