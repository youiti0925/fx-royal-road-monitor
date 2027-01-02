"""実験。観測専用 / READY通知不可 / 売買未使用。AI(設計者)の別計算: K41(確かめの足の型)を、係と別の書き方で全部の線の行に当てる。勝ち負けは読まない。
型の決め(missing_items A16〜A19。数字は AI の仮): ひげ > 実体(0.1pips の整数で比べる)/包み足=色が逆の前の足の実体を全部包み、実体 0.5ATR 以上/はらみ足=高値も安値も前の足の実体の中/大きい足=実体 2ATR 以上。python -B check_step_fd_by_designer.py"""
import sys; sys.dont_write_bytecode=True
import pandas as pd, numpy as np, importlib.util
from pathlib import Path
H=Path(__file__).resolve().parents[1]; T=H/'tables'
sp=importlib.util.spec_from_file_location('ba',H/'code/step_ba_table.py'); A=importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
d=(A.A if hasattr(A,'A') else A).load()[2]
rd=lambda f: pd.read_csv(T/f,comment='#',dtype=str,keep_default_na=False).set_index('id')
B=rd('step_dw7_main.csv.gz'); F=rd('step_fd_cols.csv.gz'); K=rd('step_fg_k40.csv.gz')
def R(x): return int(round(x*1000))
def judge(tf,j,sg):
    o,h,l,c=(np.asarray(a) for a in d.arr[tf]); e=lambda k:(R(o[k]),R(h[k]),R(l[k]),R(c[k]))
    O,Hh,L,C=e(j); po,ph,pl,pc=e(j-1); body=abs(C-O); near=(min(O,C)-L) if sg>0 else (Hh-max(O,C))
    w=near>body
    col=np.sign(C-O); pcol=np.sign(pc-po)
    eng=col==sg and pcol==-sg and min(O,C)<=min(po,pc) and max(O,C)>=max(po,pc) and body>abs(pc-po) and body/1000>=.5*float(d.X['atr'][tf][j])-1e-9
    har=col==sg and Hh<=max(po,pc) and L>=min(po,pc)
    atr=float(d.X['atr'][tf][j]); big=col==sg and body/1000>=atr*BIG
    return w,eng,har,big
BIG=2.0
i2=B.index[B.形=='e2']; out=[]
for i in i2:
    r=F.loc[i]; sg=1 if B.at[i,'向き']=='買い' else -1; Te=np.datetime64(B.at[i,'入る時刻_utc'][:16],'ns')
    if r.K41_source=='K40の足':
        k=K.loc[i]; tf={'5分足':'M5','15分足':'M15'}[k['足の分足']]; tc=[c for c in K.columns if '時刻' in c and '足' in c]
        js=[int(np.searchsorted(d.end[tf],np.datetime64(k[tc[0]][:16],'ns')))]
    else:
        tf='M5'; n=int(np.searchsorted(d.end[tf],Te,'right'))
        js=list(range(int(np.searchsorted(d.end[tf],np.datetime64(r.K24_start_t,'ns'))),n)) if r.K41_source=='K24の戻りの足' else [n-1]
    q=[judge(tf,j,sg) for j in js]; out.append((i,'○' if any(any(x) for x in q) else '×',[sum(x[z] for x in q) for z in range(4)],r.K41_main,r.K41_source,r.K41_name,len(js)))
X=pd.DataFrame(out,columns=['id','mine','parts','K41','src','name','n']).set_index('id'); print(len(X),(X.mine!=X.K41).sum()); print(X[X.mine!=X.K41].head(20).to_string())
