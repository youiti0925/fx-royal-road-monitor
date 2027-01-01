"""AI(設計)の確かめ。三角の K24:今の抜けが始まった足から見た答えを作り、BN の表(K24_tri_main)と比べる。勝ち負けは計算しない。観測専用。"""
import sys, importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parents[1]
def L(n,f):
    sp=importlib.util.spec_from_file_location(n,H/'code'/f); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
X=L('x','step_cz_k24x.py'); T,K,np,pd,S=X.T,X.K,X.np,X.pd,X.S
D=X._load("czx_db","step_db_tri.py"); m1,c,d=D.A.load(); assert str(m1.t.max())<"2024-02-01"
B=X.rd("step_bl_tri.csv.gz").set_index("id",drop=False); J=S.Judge(); b5=J.b5; e5=d.end["M5"]
ix=lambda t:int(np.searchsorted(b5["end"],np.datetime64(t,"ns"),"left"))
cf=X.rd("step_cx2_tri_confirmed.csv.gz"); cf=cf[cf.確かめ_2倍以上==K.OK].set_index("id")
old=pd.read_csv(H/'tables/step_cz_k24_tri.csv.gz'); old=old[old['組']=='確かめ後'].set_index('id')
# own ATR
o,h,l,cl=b5["o"],b5["h"],b5["l"],b5["c"]; pc=np.r_[cl[0],cl[:-1]]
tr=np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc))); atr=pd.Series(tr).ewm(alpha=1/14,adjust=False).mean().to_numpy()
rows=[]
for i in cf.index:
    y=B.loc[i]; side,Ts,bt=cf.at[i,"確かめ_向き"],cf.at[i,"確かめ_入る時刻"][:16],cf.at[i,"届いた足_終わり"]
    sg=1 if side=="上" else -1; ln=D.line(d,y,"upper" if sg>0 else "lower")
    tn=lambda j:float(D.at(ln,d.n_at(y.tf,D.CY.read.prev5(d,int(np.searchsorted(e5,b5["end"][j],"left"))))))
    Tn=np.datetime64(Ts,"ns"); n=K.V.n_at(b5,Tn); w=max(0.25*float(J.B[y.tf]["w"][K.V.n_at(J.B[y.tf],Tn)-1]),0.01)
    found=int(np.searchsorted(b5["end"],np.datetime64(y.found_t,"ns"),"right")); k=ix(bt)
    # episode: latest bar before k closing back inside by more than band
    s=found
    for j in range(k,found-1,-1):
        if sg*(cl[j]-tn(j))<-w-1e-9: s=j+1; break
    brk=next((j for j in range(s,k+1) if sg*(cl[j]-tn(j))>=0.3*atr[j]-1e-9),k)
    J.R[i]=dict(ev=dict(side="買い" if sg>0 else "売り"))
    J.one=lambda _i,_T,brk=brk:dict(_brk=brk,_n=n,_w=w,_line=tn,_o=dict(K24="まだ"))
    r=T.one(J,i,Ts)
    rows.append(dict(id=i,main=old.at[i,'K24_tri_main'],close=old.at[i,'K24_tri_close'],ep=r["K24_sign2"],brk=str(b5["end"][brk])[:16],bars=n-brk-1,sign_t=r["sign2_t"],kind=r["sign2_kind"],Ts=Ts))
R=pd.DataFrame(rows)
print(len(R),R.ep.value_counts().to_dict(),'違い',int((R.ep!=R.main).sum()),'抜けた足の違い',int((R.brk!=old.brk_t.reindex(R.id).str[:16].values).sum()))
# 285 の後:今の抜けの始まりを K28 の「外へ出た足」にそろえた時の答え(三角の主。FIX_HISTORY 287)
N=pd.read_csv(H/'tables/step_cx2_trirows2.csv.gz',comment='#').set_index('id'); q=[]
for i in cf.index:
    y=B.loc[i]; side,Ts=cf.at[i,"確かめ_向き"],cf.at[i,"確かめ_入る時刻"][:16]; sg=1 if side=="上" else -1; ln=D.line(d,y,"upper" if sg>0 else "lower")
    tn=lambda j:float(D.at(ln,d.n_at(y.tf,D.CY.read.prev5(d,int(np.searchsorted(e5,b5["end"][j],"left"))))))
    Tn=np.datetime64(Ts,"ns"); n=K.V.n_at(b5,Tn); w=max(0.25*float(J.B[y.tf]["w"][K.V.n_at(J.B[y.tf],Tn)-1]),0.01)
    nid=i if i in N.index else i+"_cf"; brk=ix(str(N.at[nid,"今の抜けの始まり"])[:16])
    J.one=lambda _i,_T,brk=brk:dict(_brk=brk,_n=n,_w=w,_line=tn,_o=dict(K24="まだ"))
    J.R[i]=dict(ev=dict(side="買い" if sg>0 else "売り")); q.append((nid,old.at[i,'K24_tri_main'],T.one(J,i,Ts)["K24_sign2"]))
Q=pd.DataFrame(q,columns=["id","前","K24_out"]); print(Q.K24_out.value_counts().to_dict(),"変わった",int((Q.前!=Q.K24_out).sum())); print(pd.crosstab(Q.前,Q.K24_out))
Q.to_csv(H/'tables/step_cz_k24_tri_out.csv',index=False)
