"""実験。観測専用。手順FJ2 の 4: 絵で見た時の答えと今の答えが違う行に、変わった理由の直しの記録(FIX_HISTORY)の番号を付ける。勝ち負けは読まない。
python -B code/step_fj_changed.py -> tables/step_fj_changed.csv(番号が無い行が先)
番号は、答えが今の値に替わった表と列を git で追い、直しの記録の節を読んで当てた固定の対応。1 件ずつの再計算はしていない。"""
import sys,subprocess,re; from pathlib import Path; sys.dont_write_bytecode=True
H=Path(__file__).resolve().parents[1]
src=(H/'code/step_fj_cover.py').read_text()
src=src[:src.index('R = pd.DataFrame(rows)\n')]
G={'__file__':str(H/'code/step_fj_cover.py'),'__name__':'fj'}; exec(compile(src,'fj','exec'),G)
pd,L,M,P,versions,git=G['pd'],G['L'],G['M'],G['P'],G['versions'],G['git']
def chain(k,shape):
    c=[]
    for r in (r for r in P if r['項目']==k and r['種類']=='答え' and r['形']==shape and '?' not in r['列']):
        for s in r['元の表'].split('+'): c+=[(t,d,s,r['列']) for t,d in versions(s,r['列'])]
    if k in ('K29','K30'): c+=[(t,d,'step_dp_axes',k) for t,d in versions('step_dp_axes',k)]
    for prev in ('step_ck_items','step_cy_trades'):
        first=min((x[0] for x in c),default=10**10); c=[(t,d,prev,k) for t,d in versions(prev,k) if t<first]+c
    return sorted(c,key=lambda x:x[0])
log={}
for line in git('log','--format=%ct\x01%h\x01%s').decode().strip().split('\n'):
    t,h,s=line.split('\x01'); log.setdefault(int(t),(h,s))
def fixes(t):
    if t not in log: return '未コミット'
    h=log[t][0]
    return ' '.join(re.findall(r'^\+## (\d+)\.',git('show',h,'--format=','--unified=0','--','docs/research/FIX_HISTORY.md').decode(),re.M))
out=[]
redo=L[(L['then']!='')&(L['now']!='')&(L['then']!=L['now'])]
CH={}
for r in redo.sort_values(['item','id']).itertuples():
    shape=M.at[r.id,'形'] if r.id in M.index else 'e2'
    c=CH.setdefault((r.item,shape),chain(r.item,shape))
    after=[x for x in c if x[0]>r.t and x[1].get(r.id)]
    step=None
    for x in after:
        if x[1][r.id]==r.now: step=step or x
        else: step=None
    if step: t,_,tab,col=step; h,s=log.get(t,('',''))
    else: t,tab,col,h,s=None,'(今の値を持つ版がコミットに無い)','','',''
    out.append(dict(項目=r.item,id=r.id,見た時=r.then,今=r.now,見た記録=r.set,替わった表=tab,列=col,コミット=h,コミットの題=s,コミットで足したFIX=fixes(t) if t else ''))
X=pd.DataFrame(out)
cy_none="番号なし"
def why(r):
    k,t,a,b=r['項目'],r['替わった表'],r['見た時'],r['今']
    if t=='step_dq2_k20': return '256','K20 は「そばの必要な線が消えた時だけ ×」(K20_need)に替えた'
    if k=='K20': return '303','作り直しで落ちた場面(数えない)'
    if k=='K02': return '229','要人の会見の時刻を足した(K02_fix)'
    if t=='step_ea_k36': return '275・278','役割が変わった線を「1 回の出入り」で数える形(K36_turn)'
    if k=='K36' and t=='step_ck_items': return '230・278','抜け返された帯は ×(K36_kept、その後 K36_turn)'
    if k=='K38': return '292','首の型の向きが入る向きと逆なら ×'
    if k=='K39': return '300・305','型の点がある行を全部照らし、骨組みの式を直した'
    if k=='K40': return '304','支える側の線だけにした(K40_side)'
    if k=='K41': return '303','反転の足の名前は、今の足だけでなく帯の反転の足から取る(D48)'
    if k=='K25' and t=='step_fa2_cols': return '257・305','対象外の行は線の場面の収束で見る。2 つの見方のどちらかが × なら ×'
    if k=='K31' and t=='step_fa2_cols': return '300・303','戻りの帯の中か触れて返した時だけ ○。波が逆は対象外'
    if k=='K33' and t=='step_fb2_cols': return '300・304','三角の抜けも数える。線が交わった後の抜けは数えない'
    if k=='K34' and t=='step_fb2_cols': return '298','二つの山・底の間の深さ ATR1.5 以上を足した'
    if k=='K33' and r['id'].startswith('BL'): return '238・240','三角の K33 が全部 ○ だったのを直した'
    if k=='K24': return '248・303','反転の足の列を直した(K24_sign2、抜けた次の足は戻りに数えない)'
    if k=='K57': return '243・248','利確が主要な線か(K57_fix)。まとめ表の漏れを直した'
    if t=='step_ck_items' and k in ('K05','K10','K33','K56'): return '197','○× を場面を見つけた時刻でなく入る時刻に付け直した'
    return cy_none,'当てられる節が見つからない(古い絵の一覧の答えと今の定義が違う)'
X['FIX'],X['理由']=zip(*[why(r) for r in X.to_dict('records')])
X['先']=(X.FIX!=cy_none).astype(int)
X=X.sort_values(['先','項目','id'])[['項目','id','見た時','今','FIX','理由','見た記録','替わった表','列','コミット']]
(H/'tables/step_fj_changed.csv').write_text('# 実験。観測専用。手順FJ2(code/step_fj_changed.py)。勝ち負けは読んでいない。番号なしの行が先。\n'+X.to_csv(index=False),encoding='utf-8')
print(len(X),'番号なし',X[X.FIX==cy_none][['項目','id','見た時','今']].values.tolist()); print(X.groupby(['項目','FIX']).size().to_dict())
