"""実験。観測専用 / READY通知不可 / 売買未使用。手順DA: D64 の 15 項目を要求の文ごとに並べる(表を読むだけ)。python -B step_da_table.py"""
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
# 手順DA: 読むだけ。D64 の 15 項目を要求の文(tables/req45.csv)ごとに並べる
import pandas as pd
rd=lambda f,**k: pd.read_csv('tables/'+f,comment='#',dtype=str,keep_default_na=False,**k)
cm=rd('step_cm_trades.csv.gz'); m=cm[cm['数える組']=='主'].set_index('id'); ids=list(m.index)
ln=m.index[m['形']!='c']; tri=m.index[m['形']=='c']
T=lambda f: rd(f).drop_duplicates('id').set_index('id')
bn=T('step_bn_items.csv.gz'); bi=T('step_bi_table.csv.gz'); bi2=T('step_bi2_table.csv.gz'); bi3=T('step_bi3_table.csv.gz'); bg=T('step_bg2_table.csv.gz'); bh=T('step_bh_table.csv.gz'); cx=T('step_cx2b_cols.csv.gz')
bc=pd.concat([rd(f'step_bc5_{p}.csv.gz') for p in ('halfyear','2y_extra')]).set_index('id')
def cnt(s,ok='○',ng='×'): return int((s==ok).sum()), int((s==ng).sum())
def C(c): return cnt(m[c])
def L(t,c,tr=True):                       # 線の行は t、三角の行は step_bn_items
    s=t.loc[ln,c]
    if tr and c in bn: s=pd.concat([s,bn.loc[tri,c]])
    return cnt(s)
cls=lambda c: (lambda s: (int(s.isin(['上げ','下げ','レンジ']).sum()), int((s=='決まらない').sum())))(pd.concat([bi.loc[ln,c],bn.loc[tri,c]]))
cx1='CX1_01〜12(12枚。合う11・半分1=K10。場面の時刻の版)'
cx2a='CX2a_01〜10(10枚。描き直し後 合う8・半分2=K25)'
cx2b='CX2_B_01〜07(7枚。描き直し後 合う6・半分1=K36)'
cx3='CX3_X3460・X5863(2枚。直した後 合う1・半分1)'
bi_='step_bi/BI_'
R=[]
def add(k,n,col,code,ox,pic,state,why=''):
    R.append(dict(項目=k,要素=n,列=col,コード=code,**({'○':ox[0],'×':ox[1]} if ox else {'○':'','×':''}),絵=pic,状態=state,理由と付け方=why))
it='v7_items/code/items.py'
# K05
add('K05',1,'K05','v7_guard/code/d05_06.py:138-146',C('K05'),cx1+'。K05×の絵は重ねの行','×が3未満','決まりと期間のせい。直近24時間の大臣の強い言葉に当たる買いは全2,744行で2行(重ねの組)。主は0')
add('K05',2,'K05','v7_guard/code/d05_06.py:138',C('K05'),'無し(158円以上の場面が無い)','×が3未満','期間のせい。この期間の買いの値段は158に届かない。上の端162は見ていない')
add('K05',3,'K05(分からない)・K05_announced','step_bg2_table.py',L(bg,'K05_announced'),'無し','有る','分からないは今の主で0。×2は別の版の列')
add('K05',4,'K05_yen_flag(まとめ表に無い)','step_bh_table.py:88',None,'step_bh/BH_01〜12(K05の欄は判定していない)','無い','今の列は「記録が無い時の印」で古い(主に263行残るが記録は後で埋まった)。資料の言葉だけなら:通貨の組に円があれば印。表の場面はドル円だけなら全部印')
# K06
add('K06',1,'K06','v7_guard・step_bs_k06.py:14',C('K06'),cx1,'一部','「最初の戻り」を数える列は無い。急落中の買いを全部×。資料の言葉だけなら:急落の印がある間の逆張り買い=×(何番目かは定義が無い)')
add('K06',2,'K06・k06_crash_mark(表に無い)','step_bs_k06.py:12-14 / step_bh_table.py:91',C('K06'),cx1+';BH_01〜12','有る','急落の大きさは24時間とH4のATR3倍(AIの仮)。3日・5日の列は step_bh にある')
add('K06',3,'無し','v7_scenes/code/items45.py:153',None,'無し','無い','急落中でも他の項目は普通に○×。資料の言葉だけなら:K06の急落の印の行に「通常の判定は無効」の列を足す(行は残す)')
add('K06',4,'K06(売りは×にしない)','step_bs_k06.py / step_ck_build.py:130',C('K06'),cx1,'有る','急騰の後は資料に書いていない。売りは×にならない')
# K13
add('K13',1,'K13・K13_why・k13_*_swings','v7_items/code/items.py:149 / step_bi_table.py:278',C('K13'),cx1+';'+bi_+'03,10','有る')
add('K13',2,'K13(記録。全部○)/ k13_w,d,h4,h1,m15,m5(まとめ表に無い)','step_bi_table.py:278',C('K13'),bi_+'03(半分),10(合う)','×が3未満','決まり(FIX_HISTORY 185:記録の項目)。足ごとの列は分類あり/決まらない = 週1651/77 日1613/115 4時間1533/195 1時間1542/186 15分1613/115 5分1667/61。これを○×にすれば両方出る')
add('K13',3,'K13_why・k13_*_swings','step_bi_table.py:278',None,bi_+'03,10(2枚)','有る','○×の列は作らず、絵で確かめる要素')
# K14
add('K14',1,'K14(場面の足)。k14_m5/h4/d_held は表に無い','step_bt_k14.py:21 / items.py:159',C('K14'),cx1+';BI3_01,04;BI_03,10','有る','上の足の崩れの○/×(まとめ表に無い):5分 %d/%d 4時間 %d/%d 日 %d/%d'%(L(bi,'k14_m5_held')+L(bi,'k14_h4_held')+L(bi,'k14_d_held')))
add('K14',2,'無し(式が終値を使う)','items.py:159・step_bt_k14.py:16-21',None,'無し','無い(確かめの例)','CORE の確かめは「ひげだけの抜けは崩れでない」の試験例。その試験が tests にも check にも見つからない')
# K20
add('K20',1,'K20 / k20_no_loss_true(表に無い)','items.py:220 / step_bi3_table.py:147',C('K20'),cx2a+';BI3_02,05','有る','k20_no_loss_true(線の1680行)○%d ×%d'%cnt(bi3.loc[ln,'k20_no_loss_true']))
add('K20',2,'k20_lines_owner・k20_scene_line_lost(表に無い)','step_bi3_table.py:147',None,'BI3_02(半分),05(合う)','一部','消えた線の本数はある。「必要な線が消えた」の○×は場面の線と型の線だけ')
# K22
add('K22',1,'K22・K22_by','step_bm3_build.py:99-100',C('K22'),cx2a+';BI_04,11;BI2_05,06','有る')
add('K22',2,'k22_support,resistance,horizontal,slant,neck(表に無い)','step_bi_table.py:106-115',L(bi,'k22_support'),'BI_04(いいえ),11(いいえ);BI2_05(合う),06(半分)','まとめ表に無い',
    '「ある」の列はほぼ全部ある(支え・抵抗の×は2行、水平の×は0。線は探せばほぼ必ず出るため)。近さ2ATRの列(線1680行)なら 水平%d/%d 斜め%d/%d 首%d/%d'%(cnt(bi2.loc[ln,'k22_horizontal_near_2'])+cnt(bi2.loc[ln,'k22_slant_near_2'])+cnt(bi2.loc[ln,'k22_neck_near_2'])))
# K23
add('K23',1,'K23','step_cl_build.py:143-150',C('K23'),cx2a+';step_cl/CL_01〜18','有る','通らない線の場面も残る(M524)。4つ全部の○は15')
for n,c,nm in ((2,'bc_a_c1','上の足で引ける'),(3,'bc_a_c2','3回以上'),(4,'bc_a_c3','キリ番の近く'),(5,'bc_a_c4','抜けが3回未満')):
    add('K23',n,c+'(step_bc5。まとめ表に無い)','step_bc2_table.py(bc_a)',cnt(bc.loc[[i for i in ln],c]),cx2a+'(4つの内訳は文で出る)','まとめ表に無い',nm+'。場面の線(a)だけ。表の K23 は一瞬のひげを除いた数え直し(bc5_a_n_1_k05)と役割の線で決めるので、この列とは数え方が違う')
# K25
add('K25',1,'K25 / K25_fix(step_cx2b。表に無い)','items.py:364 / step_bm3_build.py:101 / step_cx2b.py',C('K25'),cx2a+';BI_04,11','一部','直し(名前の無い2本の組は対象外)が表に入っていない。K25_fix なら○%d ×%d。内側の行は消さず印'%cnt(cx.loc[ids,'K25_fix']))
add('K25',2,'K25_side(表に無い)','step_bf2_table.py',L(T('step_bf2_table.csv.gz'),'K25_side'),cx2a,'まとめ表に無い','どちらに抜けても K25 は○。入る向きに抜けたかは K25_side')
# K27
add('K27',1,'K27','items.py:394',C('K27'),cx2a+';BI_07,13,16;BI2_07,08','有る','×の行も残る(M524)')
add('K27',2,'k27_squeeze_10 / k27_squeeze_body_10(表に無い)','step_bi_table.py:250-257 / step_bi2_table.py',L(bi,'k27_squeeze_10'),'BI_07(半分),13・16(合う);BI2_07(半分),08(合う)','まとめ表に無い','実体の版(線1680行)○%d ×%d'%cnt(bi2.loc[ln,'k27_squeeze_body_10']))
add('K27',3,'k27_dir_brk(表に無い)','step_bi_table.py:263',L(bi,'k27_dir_brk',False),'BI_07,13,16','まとめ表に無い','線の1680行')
add('K27',4,'k27_stops_other(表に無い)','step_bi_table.py:258-262',L(bi,'k27_stops_other'),'BI_07,13,16','まとめ表に無い')
# K31
add('K31',1,'K31 / k31C_past618_fix(表に無い)','items.py:486 / step_bi3_table.py',C('K31'),cx1+';BI_02,09,15;BI2_01,02;BI3_03,06','有る','61.8%%を通り過ぎた(線1680行)○%d ×%d'%cnt(bi3.loc[ln,'k31C_past618_fix']))
add('K31',2,'K31 / k31A_in_zone・k31B_in_zone(表に無い)','step_bi_table.py:142-161',L(bi,'k31A_in_zone'),'BI_02(半分),09(いいえ),15(合う);BI2_01,02(合う)','有る','A=最後の一区切り(ここの数)。B=○%d ×%d。どちらにするか未決なら両方残す(M626)'%L(bi,'k31B_in_zone'))
add('K31',3,'無し(作りの決まり)','v7_reading/code/read.py:185',None,'CX1・BI_02(脚と帯を描いている)','有る','○×の要素でない')
# K33
for n,s in ((1,'有る'),(2,'有る'),(3,'有る'),(4,'有る')):
    add('K33',n,'K33・K38_name' if n!=4 else 'K33(×・まだ)','step_cl_build.py:124-139 / v7_reading/code/read.py:528',C('K33'),cx2b+';step_cg/CG_01〜16',s,{1:'まだ146',2:'三つの山%d 三つの底%d(型の名前の行数)'%((m.K38_name=='三つの山').sum(),(m.K38_name=='三つの底').sum()),3:'首を終値で抜けた時だけ○',4:'行は残り軸に数えないだけ(M524)'}[n])
# K38
add('K38',1,'無し(一覧の表)','notes/step_bi.md の下',None,'無し','無い','一覧が古い(三つの山・底を「認識しない」のまま)。コードの場所と、軸Bに数えるかの欄が無い。資料の言葉だけで作れる')
for n,nm,names in ((2,'二つの山・底',['二つの山','二つの底']),(3,'三尊・逆三尊',['三尊','逆三尊']),(5,'旗',['上昇フラッグ','下降フラッグ']),(6,'三角',['対称三角','上昇三角','下降三角']),(7,'くさび',['上昇ウェッジ','下降ウェッジ'])):
    k=int(m.K38_name.isin(names).sum()); tk=int(((m.K38_name.isin(names))&(m.K38=='○')).sum())
    add('K38',n,'K38_name・K38','step_cg_build.py・step_cl_build.py / read.py:513,528',(tk,k-tk),cx2b+';step_cg;step_cl;BS_sheet_01〜03;BI2_03,04','○が3未満' if tk<3 else ('×が3未満' if k-tk<3 else '有る'),'名前が%sの主の行%d。○=その中でK38が○'%(nm,k)+('。旗は全表でも12行:2本の斜めの線の組でだけ呼ぶ作りのせい(旗の棒から探さない)' if nm=='旗' else ''))
add('K38',4,'K43(K38には無い)','items.py(K43)・step_bm3_build.py',C('K43'),cx2b,'一部','抜けて戻るは K43 の列。型の一覧に「K43で見る」と書けば足りる')
add('K38',8,'無し','-',None,'無し','無い','第2波の定義が資料に無い(言葉だけ)。付けるには仮の定義が要る。例の案:抜けた後の最初の戻りからの再開=K43、を第2波と呼ぶ(AIの仮)')
add('K38',9,'K38_dir / k38_with_flow_h4・h1(表に無い)','step_cg_build.py / step_bi_table.py:174',C('K38_dir'),cx2b,'有る','4時間の流れと合う(表に無い列)○%d ×%d'%L(bi,'k38_with_flow_h4'))
# K40
add('K40',1,'K40・K40_harami_candle_name(表に無い)','step_bs_k40.py',C('K40'),cx3+';BI_12','有る')
add('K40',2,'K40_harami_zone_kind・lo・hi(表に無い)','step_bs_k40.py',C('K40'),'BI_12(合う)','一部','足と帯の名前・時刻の列がまとめ表に無い(CORE の確かめは名指し)')
add('K40',3,'K40','step_bs_k40.py',C('K40'),cx3,'有る','反転の足が無い行は×で残る(M524)')
# K42
add('K42',1,'K42 / k42_from_break_1atr(表に無い)','items.py:890 / step_bi_table.py:195-203',C('K42'),cx2b+';BI_05,12','有る')
add('K42',2,'k42_from_break_2atr(表に無い)','step_bi_table.py:195-203',L(bi,'k42_from_break_2atr'),'BI_05(半分)','まとめ表に無い')
add('K42',3,'無し(K42の式の中)','items.py:890 / missing_items/code/items.py:211',None,'無し','一部','長い逆ひげで落とした行が数えられない。資料の言葉だけなら:確認の足の逆側のひげが長い=×の列(長さの数字は資料に無い)')
# K45
add('K45',1,'無し(K45_why の文だけ)','v7_checks/code/checks.py:215-223',None,cx3,'無い','RSI の列が無い。資料の言葉だけなら:レンジなら70/30の逆張りを使う、トレンドなら使わない の○/対象外の列')
add('K45',2,'無し(状態の列が無い。まだ=スクイーズ)','missing_items/code/items.py:450',None,cx3+';BI_06','一部','squeeze/expansion/band walk の区別は文だけ。資料の言葉だけなら:状態を3値で列にする')
add('K45',3,'K45「まだ」/ k45_wait','step_bi_table.py:214',(int((m.K45!='まだ').sum()),int((m.K45=='まだ').sum())),'BI_06(合う)','有る','○=待ちでない ×=待ち')
add('K45',4,'k45_macd_zero・cross・hist(表に無い)','step_bi_table.py:208-213',L(bi,'k45_macd_zero'),cx3+';BI_06','まとめ表に無い','cross ○%d ×%d / hist ○%d ×%d'%(L(bi,'k45_macd_cross')+L(bi,'k45_macd_hist')))
add('K45',5,'K45','checks.py:223',C('K45'),cx3,'一部','K45 の×はどの指標で×かが列で分からない。分からない306')
q=rd('req45.csv'); D=pd.DataFrame(R)
D['要素']=D['要素'].astype(str); q['clause_no']=q['clause_no'].astype(str)
D=D.merge(q[['id','clause_no','requirement']],left_on=['項目','要素'],right_on=['id','clause_no'],how='left')
assert D.requirement.notna().all()
want=q[q.id.isin(D.項目)]; miss=set(zip(want.id,want.clause_no))-set(zip(D.項目,D.要素)); assert not miss,miss
D=D.rename(columns={'requirement':'要求の原文'})[['項目','要素','要求の原文','列','コード','○','×','絵','状態','理由と付け方']]
D.to_csv('tables/step_da_elements.csv',index=False)
print(len(D), D.状態.value_counts().to_dict())
for _,r in D[D.状態!='有る'].iterrows(): print(r.項目,r.要素,r.状態,r['○'],r['×'])
print('値段',m['入る値段'].astype(float).min(),m[m['向き']=='買い']['入る値段'].astype(float).max())
