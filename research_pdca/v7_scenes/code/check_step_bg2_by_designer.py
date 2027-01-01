"""実験。観測専用 / READY通知不可 / 売買未使用。設計者が BG 2 回目の K02・K05・K05_announced を別の書き方で出し直して比べる。勝ち負けは計算しない。
おまけ:金融庁の URL にページが無かった火曜・金曜が直近 24 時間にかかる買いの行に印を付ける(D57「集められない所は行ごとに出る」)。"""
import re
from pathlib import Path
import numpy as np, pandas as pd
T=Path(__file__).resolve().parents[1]/'tables'; P=T.parents[1]
rd=lambda p,**k: pd.read_csv(p,comment='#',**k)
R=rd(T/'step_bg2_table.csv.gz',keep_default_na=False); R['t']=pd.to_datetime(R.time_utc)
px=rd(T/'step_bd_table2.csv.gz',usecols=['id','now']).set_index('id').now
R['now']=R.id.map(px)
a=pd.read_csv(P/'official_remarks/data/remarks.csv'); b=rd(T/'step_bg2_remarks.csv')
E=pd.concat([a,b],ignore_index=True)
E['s']=pd.to_datetime(E.datetime_utc,errors='coerce'); E['e']=pd.to_datetime(E.datetime_end_utc,errors='coerce').fillna(E.s+pd.Timedelta('1h'))
W=pd.concat([pd.read_csv(P/'official_remarks/data/fx_words.csv'),rd(T/'step_bg2_fx_words.csv')],ignore_index=True)
W=W[W.quote_ja.notna()]
def ends(ids): return E[E.event_id.isin(set(ids))&E.e.notna()].e
def within(ts): # 直近24時間に終わった会見
    o=np.zeros(len(R),bool)
    for e in ts: o|=((R.t>=e)&(R.t<=e+pd.Timedelta('24h'))).values
    return o
buy=(R.side=='買い').values
strong=W[W.quote_ja.str.contains('断固|スタンバイ|最後の警告|退避勧告')].event_id
yu=W[W.quote_ja.str.contains('断固|スタンバイ|最後の警告|退避勧告|憂慮')].event_id
m5=np.where(buy&(within(ends(strong))|(R.now>=158).values),'×','○')
my=np.where(buy&(within(ends(yu))|(R.now>=158).values),'×','○')
# 介入を「今日した」と大臣が言った会見は、言葉を全部読んで R0014 だけと私が決めた
ma=np.where(buy&within(ends(['R0014'])),'×',m5)
# K02: 時刻不明の発言が同じ現地の日にあれば「分からない」
u=E[E.s.isna()]; U={o:set(g.date_local) for o,g in u.groupby('org')}
tz=dict(FED='America/New_York',BOJ='Asia/Tokyo')
L=R.t.dt.tz_localize('UTC'); un=np.zeros(len(R),bool)
for o,z in tz.items(): un|=L.dt.tz_convert(z).dt.strftime('%Y-%m-%d').isin(U.get(o,set())).values
for h in (-12,0,14): un|=(R.t+pd.Timedelta(hours=h)).dt.strftime('%Y-%m-%d').isin(U.get('MOF',set())).values
m2=np.where(un,'分からない','○')
for nm,mine,col in (('K02',m2,'K02_2y'),('K05',m5,'K05_2y'),('憂慮',my,'K05_2y_yuryo'),('介入',ma,'K05_announced')):
    d=R[mine!=R[col].values]; print(nm,'違い',len(d),d.assign(m=mine[d.index]).groupby([col,'m']).size().to_dict(),list(d.id[:12]),d.time_utc.min(),d.time_utc.max())
MISS='2022-02-11 2022-04-22 2022-04-29 2022-05-03 2022-05-06 2022-05-17 2022-06-24 2022-07-01 2022-07-12 2022-08-09 2022-08-12 2022-08-16 2022-08-19'.split()
J=R.t+pd.Timedelta('9h'); d1=J.dt.strftime('%Y-%m-%d'); d0=(J-pd.Timedelta('1D')).dt.strftime('%Y-%m-%d')
hit=[next((x for x in (p,q) if x in MISS),'') if f else '' for p,q,f in zip(d1,d0,buy)]
O=pd.DataFrame(dict(id=R.id,time_utc=R.time_utc,K05_page_missing_24h=hit)); O=O[O.K05_page_missing_24h!='']
(T/'step_bg3_page_missing.csv').write_text('# 実験。観測専用 / READY通知不可 / 売買未使用。買いの行で、直近24時間の日に、金融庁の URL に大臣会見のページが無かった火曜・金曜がかかる物。会見が無かったのか、ページが無いだけかは分からない。K05 の ○ はその分だけ弱い。\n'+O.to_csv(index=False))
print('ページが無い日がかかる買い',len(O),O.K05_page_missing_24h.value_counts().to_dict())
print('FOMC会見の時刻不明',len(u[(u.org=='FED')&(u.kind=='press_conference')]),'時刻不明の内訳',u.groupby(['org','kind']).size().to_dict())
