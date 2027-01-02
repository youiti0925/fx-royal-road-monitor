import sys,time,pickle
sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/fx-royal-road-monitor/research_pdca/v6_three_ways/code')
import fix; from fix import v6,v6h,np,pd
t0=time.time(); r=v6.load_all(); c=r[1]; print('load',time.time()-t0,flush=True)
out=[]
for q in fix.rows():
    x=fix.the_break(c,q); f=x['ptf']; det=x['det']; o,h,l,cl=c.arr[f]; n=int(x.get('n',det['n'])); atr=float(c.X['atr'][f][n-1])
    k=dict(id=q['id'],t=q['break_time_jst'],size=q['size'],side=q['sg'],name=q['pattern'],n=n)
    for nm,ln in(('brk',x['ln']),('oth',det['D'] if x['ln']==det['U'] else det['U'])):
        up=ln==det['U']; i=np.arange(ln[0],n); L=ln[1]+ln[3]*(i-ln[0]); p=(h[i]-L) if up else (L-l[i])
        k[nm+'_a']=int(ln[0]);k[nm+'_b']=int(ln[2]);k[nm+'_len']=n-int(ln[0]);k[nm+'_poke']=round(100*float(p.max()),1);k[nm+'_poke_atr']=round(float(p.max())/atr,2)
        k[nm+'_last_touch_ago']=n-1-max([ln[2]]+list(ln[4]))
    out.append(k)
D=pd.DataFrame(out); D.to_csv('/home/user/fx-royal-road-monitor/research_pdca/v6_three_ways/tables/line_check_131.csv',index=False); print(time.time()-t0)
print(D.head(12).to_string())
for nm in('brk','oth'): print(nm,'poke>.25ATR',(D[nm+'_poke_atr']>.25).sum(),'>.5',(D[nm+'_poke_atr']>.5).sum(),'>1',(D[nm+'_poke_atr']>1).sum())
print('either >.5',((D.brk_poke_atr>.5)|(D.oth_poke_atr>.5)).sum(),'either>.25',((D.brk_poke_atr>.25)|(D.oth_poke_atr>.25)).sum())
print('distinct broken lines',D.drop_duplicates(['size','brk_a','brk_b','side']).shape[0])
