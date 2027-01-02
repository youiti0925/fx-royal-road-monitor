import sys
sys.path.insert(0,'/home/user/fx-royal-road-monitor/scripts')
import picture_gate  # noqa  損切りの線を描く絵の決まり(利確 30・損切り 10 = 3 倍)
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
fs=[f.name for f in fm.fontManager.ttflist if any(k in f.name for k in('Noto Sans CJK','IPAGothic','IPAPGothic','IPAexGothic','TakaoPGothic','VL PGothic','VL Gothic','WenQuanYi'))]
plt.rcParams['font.family']=fs[0]; print(fs[0])
fig,ax=plt.subplots(3,1,figsize=(7.5,12),gridspec_kw=dict(height_ratios=[4,4,3.4]))
pre=[0,-4,3,-2,4,0]
def d(a,post,t,c,dot):
    a.plot(range(6),pre,color='#222',lw=3); a.plot(range(5,5+len(post)),post,color=c,lw=3,ls='-')
    a.axvline(5,color='#888',lw=1,ls=':'); a.axhline(30,color='#0a7a33',lw=2,ls='--'); a.axhline(-10,color='#c22',lw=2,ls='--')
    a.plot(5,0,'o',ms=13,color='#1c4fc4'); a.text(4.8,6,'ここで入る(買い)',ha='right',fontsize=13,color='#1c4fc4')
    a.text(.1,32,'利確',fontsize=14,color='#0a7a33'); a.text(.1,-16.5,'損切り',fontsize=14,color='#c22')
    a.plot(dot[0],dot[1],'*',ms=26,color=c); a.text(.1,23,'← ○×は付け終わった',fontsize=12,color='#444'); a.text(5.2,-16.5,'ここから先をまだ見ていない →',fontsize=12,color='#444')
    a.set_title(t,fontsize=17,loc='left',color=c); a.set_xlim(0,14); a.set_ylim(-20,39); a.set_xticks([]); a.set_yticks([])
d(ax[0],[0,7,4,14,10,20,17,30],'勝ち = 先に「利確」に着いた','#0a7a33',(12,30))
d(ax[1],[0,5,2,6,-3,0,-10],'負け = 先に「損切り」に着いた','#cc2222',(11,-10))
a=ax[2]; a.axis('off'); a.set_xlim(0,10); a.set_ylim(0,10)
a.text(0,9,'それを、条件ごとに分けて比べる',fontsize=17)
for y,(x1,x2,x3,c) in zip((7,5.3,3.6),(('条件','○ の時','× の時','#222'),('条件 A','勝ちが多い','負けが多い','#0a7a33'),('条件 B','同じくらい','同じくらい','#555'))):
    a.text(.3,y,x1,fontsize=15,color=c); a.text(3.4,y,x2,fontsize=15,color=c); a.text(6.9,y,x3,fontsize=15,color=c)
a.text(.3,1.9,'→ 条件 A は役に立つ。条件 B は違いが見えない',fontsize=14)
a.text(0,.2,'説明のための作り物の絵。本当の結果ではない(観測専用)',fontsize=11,color='#777')
plt.tight_layout(); plt.savefig('docs/research/v7_scenes/explain_win/WIN_LOSE_01.png',dpi=110)
