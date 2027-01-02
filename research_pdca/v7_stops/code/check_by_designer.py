import sys; sys.path[:0]=['/home/user/fx-royal-road-monitor/research_pdca/v7_reading/code']
import numpy as np, pandas as pd, test_read, read, csv, re
m1,c=test_read.load(sys.argv[1]); d=read.prep(c)
R=lambda p:{x['id']:x for x in csv.DictReader(l for l in open(p) if not l.startswith('#'))}
s=R('research_pdca/v7_stops/tables/stops_131.csv'); k=R('research_pdca/v7_checks/tables/checks_131.csv')
print('空',[(i,c) for i,x in s.items() for c in('d14_brk_pips','d17_brk_no','d18_bars_since_touch','line_px') if x[c]==''])
diff=[]
for i,x in s.items():
    a,b=k[i]['line_a_t'],k[i]['line_b_t']
    if not a or not b: continue
    tf=x['tf']; T=np.datetime64(pd.Timestamp(x['T_utc']).tz_localize(None),'ns'); o,h,l,cl=d.arr[tf]; e=d.end[tf]; n=d.n_at(tf,T)
    st=1 if x['side']=='買い' else -1; far=h if st>0 else l
    f=lambda t:int(np.argmin(np.abs(e-np.datetime64(pd.Timestamp(t).tz_localize(None),'ns'))))
    ia,ib=f(a),f(b)
    cur=float(x['line_px'])
    sl=(far[ib]-far[ia])/(ib-ia); L=lambda j:far[ib]+sl*(j-ib)
    last=max([j for j in range(ia,n) if st*(far[j]-L(j))>=-.01 and (st*((l if st>0 else h)[j]-L(j))<=.01)] or [-1])
    # 今の足より前
    prev=max([j for j in range(ia,n-1) if st*(far[j]-L(j))>=-.01] or [-1])
    diff.append((i,tf,x['d18_bars_since_touch'],n-1-prev,round((L(n)-cur)*100,1),x['d17_brk_no']))
D=pd.DataFrame(diff,columns='id tf 表 目 線の差 何回目'.split()); D['表']=D['表'].astype(float)
print(D.線の差.abs().describe()[['50%','max']].to_dict(), len(D))
print('表=目',(abs(D.表-D.目)<=1).sum(),'違う',(abs(D.表-D.目)>1).sum()); print(D[abs(D.表-D.目)>1].head(25).to_string())
n=0;ch=[]
for i,x in s.items():
    m=re.search(r'\(([\d.]+)pips差',x['K57_why'])
    if x['K57']=='○' and m:
        n+=1
        if float(m[1])>=float(x['tp_pips']): ch.append(i)
print('K57 ○',n,'線より入る値段に近い利確',len(ch),ch)
