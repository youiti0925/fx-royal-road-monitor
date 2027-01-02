"""実験。観測専用。手順DV(1): 列が最後に変わった後に yes と書かれた絵を、項目×答えの種類で数える(1枚=1場面と読む。場面が分からない組の絵は数えない)。-> tables/step_dv_need.csv。python -B code/step_dv_need.py"""
import re,sys
from pathlib import Path
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parents[1]
src=(H/'code/step_dk_cover.py').read_text(encoding='utf-8')
src=src[:src.index('# ---- 人が書く列')]
g={'__file__':str(H/'code/step_dk_cover.py')}; exec(compile(src,'dk','exec'),g)
pd=g['pd']; L=g['L']; changed=g['changed']; OWN=g['OWN']; M=g['M']; T=g['T']; read=g['read']
cols={}
for k in 'K03 K08 K15 K17 K18 K28 K31 K36 K41 K54'.split():
    if k in OWN:
        f,c=OWN[k]; d=read((T/f).read_bytes(),True); cols[k]=d.drop_duplicates('id').set_index('id')[c]
    else: cols[k]=M.set_index('id')[k]
    print(k, cols[k].reindex(M.id).value_counts().to_dict(), "tri:", cols[k].reindex(M.id[M['形']=='c']).value_counts().to_dict())
rows=[]
import csv
dv=[]                                                          # DV の絵は名前に項目と場面がある(LOOK_STEP_DV)
for r in list(csv.reader((T/'LOOK_STEP_DV_BY_DESIGNER.csv').open(encoding='utf-8')))[1:]:
    x=re.search(r'DV_(K\d\d)_(?:BL|R|X)\d{4}',r[0])
    if x: dv.append((x[1],r[0],10**12,r[1]))
L=pd.concat([L[~L.pic.str.contains('/step_dv/')],pd.DataFrame(dv,columns=['item','pic','t','v'])]).drop_duplicates(['item','pic'],keep='last')
PAT=r'(?:BL|R|X)\d{4}'
notes={}
for f in sorted(T.glob('LOOK_STEP_*_BY_DESIGNER.csv')):
    rr=list(csv.reader(f.open(encoding='utf-8')))
    for r in rr[1:]:
        pic=re.sub(r'[((].*$','',r[0]); x=re.search(PAT,' '.join(r[1:]))
        if x: notes[pic]=x[0]
picks={}
for name in ('cx1','cx2a','cx3'):
    q=pd.read_csv(T/f'step_{name}_pick.csv',dtype=str)
    if 'no' in q: picks[name.upper().replace('CX2A','CX2a')]={int(n):i for n,i in zip(q.no,q.id) if str(n).isdigit()}
def scene_of(pic):
    base=pic.split('/')[-1]; x=re.search(PAT,base)
    if x: return x[0]
    if pic in notes and not base.startswith('CX1_'): return notes[pic]
    m_=re.match(r'(CX1|CX2a|CX3)_(\d+)\.png',base)
    return picks.get(m_[1],{}).get(int(m_[2])) if m_ else notes.get(pic)
for k,s in cols.items():
    m=s.reindex(M.id).dropna()
    new=L[(L['item']==k)&(L.t>=changed[k])&(L.v=='yes')]
    per={}; unk=0
    for pic in new.pic:
        i0=scene_of(pic); ids=[i0] if i0 in m.index else []
        if not ids: unk+=1
        for i in set(ids): per.setdefault(m[i],set()).add(i)
    for a in ('○','×','まだ'):
        n=int((m==a).sum())
        if n==0: continue
        have=len(per.get(a,()))
        rows.append(dict(item=k,answer=a,主の行=n,yes_の場面=have,足りない=max(0,min(3,n)-have),yes_の絵で場面が主に無い=unk))
R=pd.DataFrame(rows); R.to_csv(H/'tables/step_dv_need.csv',index=False); print(R.to_string(index=False))
for k in cols:
    n=L[(L['item']==k)&(L.t>=changed[k])&(L.v=='yes')].pic.tolist(); print(k,len(n),n[:8])
print(M.id[M['形']=='c'].head(3).tolist(), M.id.str[:1].value_counts().to_dict())
