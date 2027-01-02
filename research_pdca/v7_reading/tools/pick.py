import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'research_pdca/v6_three_ways/code')); 
import fix; from fix import v6,v6h,np,pd
c=v6.load_all()[1]; d=c.d
D=pd.read_csv(str(ROOT/'research_pdca/v6_three_ways/tables/breaks.csv'),comment='#',low_memory=False)
def majors(T,sg,e):
    out=[]
    for tf,nm in(('H4','4時間足'),('D','日足')):
        try: o,h,l,cl=c.arr[tf][:4]; n=c.n_at(tf,T)
        except Exception as x: print(tf,repr(x)[:80]); continue
        s=h if sg>0 else l
        for j in range(5,n-5):
            w=sg*s[j-5:j+6]
            if sg*s[j]>=w.max() and sg*(s[j]-e)>0: out.append((abs(s[j]-e),float(s[j]),nm+('の山' if sg>0 else 'の谷'),tf,j))
    r=np.floor(e)+1 if sg>0 else np.ceil(e)-1; out.append((abs(r-e),float(r),'1円のキリ番',None,None))
    return sorted(out)[:3]
if __name__=='__main__':
    print(list(c.arr.keys()))
    x=D[(D.e1_tp1_name.astype(str).str.contains('1時間足'))&(D.e1_rr<1)].head(9)
    for q in x.to_dict('records'):
        T=d.end['M5'][int(q['k0'])]; print(q['id'],q['size'],q['side'],q['pattern'],q['break_time_jst'],'入',q['e1_entry'],'損',q['e1_stop'],q['e1_stop_pips'],'利',q['e1_tp1'],q['e1_tp1_pips'],[(m[1],m[2],round(100*m[0],1)) for m in majors(T,int(q['sg']),q['e1_entry'])])
