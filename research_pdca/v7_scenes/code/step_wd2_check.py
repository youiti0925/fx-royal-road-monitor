"""実験。観測専用 / 売買未使用。手順WD2の点検: 置いた理由の文の言い切りを値で1つずつ確かめる。表は書かない。勝ち負けは読まない。
step_wd_words.py と step_wd2_values.py を流した後に: python3 -B code/step_wd2_check.py"""
import importlib.util,sys,re,collections,os
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parents[1]; os.chdir(HERE)
sp=importlib.util.spec_from_file_location('w','code/step_wd_words.py'); W=importlib.util.module_from_spec(sp); sp.loader.exec_module(W)
got,bad=W.load([]); pd=W.pd
w=pd.read_csv('tables/step_wd_words.csv.gz',dtype=str,keep_default_na=False,comment='#')
m=W.rd('step_dw7_main'); cx=W.rd('step_cx2b_cols'); V={}
for r in pd.read_csv('tables/step_wd2_values.csv.gz',dtype=str,keep_default_na=False,comment='#').itertuples(): V.setdefault((r.id,r.項目),{})[r.値の名前]=r.値
R={}
for r in w.itertuples(): R[(r.id,r.項目)]=(r.答え,r.理由_言葉)
N=collections.Counter(); F=collections.defaultdict(list)
def chk(name,ok,i):
    N[name]+=1
    if not ok: F[name].append(i)
def jstmin(mo,d,t,year): return pd.Timestamp(f'{year}-{int(mo):02d}-{int(d):02d} {t}')
for (i,k),(a,s) in R.items():
    sg=1 if got['向き'][i]=='買い' else -1; px=float(got['入る値段'][i]); sl=float(got['損切り'][i]); tp=float(got['利確'][i])
    Tj=pd.Timestamp(got['入る時刻_utc'][i][:16])+pd.Timedelta('9h')
    # 時刻: 文の日時は入る時刻より後でない(発表の予定は除く)
    if k!='K03':
        for mo,d,t in re.findall(r'(\d+)/(\d+) (\d\d:\d\d)',s):
            x=jstmin(mo,d,t,Tj.year)
            if x-Tj>pd.Timedelta('180D'): x=x.replace(year=Tj.year-1)
            chk('文の時刻は入る時刻より後でない',x<=Tj,(i,k,s))
    mm=re.search(r'上([\d.]+)・下([\d.]+)',s)
    if k=='K25' and mm:
        u,l=float(mm[1]),float(mm[2]); inside=min(u,l)-6e-4<=px<=max(u,l)+6e-4
        if 'まだ2本の間' in s: chk('まだ2本の間→値段が間',inside,i)
        if '間に戻った' in s: chk('間に戻った→値段が間',inside,i)
        if '2本の間にいる' in s: chk('2本の間にいる→値段が間',inside,i)
        if '線の外' in s and 'まだ' not in s: chk('線の外→値段が外',not min(u,l)+6e-4<px<max(u,l)-6e-4,i)
        opp=px<l+6e-4 if sg>0 else px>u-6e-4; own=px>u-6e-4 if sg>0 else px<l+6e-4
        if '逆の向きへ抜けた' in s or re.search('逆の.の線へ抜けた',s) and '間に戻' not in s: chk('逆へ抜けた→値段が逆の線の外',opp,(i,s))
        if '入る向きへ抜けた' in s: chk('入る向きへ抜けた→値段が向きの線の外',own,(i,s))
        x=re.search('逆の(?:側へ|.の線へ)抜け|逆の(.)の線',s)
        b=re.search('入る向きの(.)の線を抜け',s)
        if b: chk('入る向きの線→上下が向きと合う',b[1]==('上' if sg>0 else '下'),(i,s))
        b=re.search('逆の(.)の線へ',s)
        if b: chk('逆の線→上下が向きと逆',b[1]==('下' if sg>0 else '上'),(i,s))
    if 'すぼまっていない' in s: chk('すぼまっていない→K25は○',a=='○',i)
    mm=re.search(r'の([-\d.]+)pips外\(要(.*?)\)',s)
    if k=='K53' and mm:
        out=float(mm[1]); need=re.match(r'([\d.]+)pips',mm[2]); need=float(need[1]) if need else 0
        chk('○なのに外でない/×なのに要る幅を満たす',(a=='○')==(out>0 and out>=need-1e-3),(i,s))
        chk('「pips外」の数が負でない',out>=0,(i,s))
    mm=re.search(r'損切り([\d.]+)は.*山谷([\d.]+)の外',s)
    if k=='K54' and mm: chk('山谷の外→損切りが山谷より先',sg*(float(mm[2])-float(mm[1]))>0,(i,s))
    if k=='K54' and '記録が無い' in s: chk('記録が無い行は○×を言い切らない(○)',a!='○',i)
    mm=re.search(r'利確([\d.]+)の3pips以内に(.*)',s)
    if k=='K57' and mm:
        near=re.findall(r'(?<!\d)(\d{2,3}\.\d+)',mm[2])
        if near and 'も無い' not in mm[2]: chk('3pips以内の節目',abs(float(near[0])-float(mm[1]))<=0.0305,(i,s))
    if k=='K10':
        mm=re.search(r'([\d.]+)まで([\d.]+)pips=.*?([\d.]+)本分',s)
        if mm:
            chk('K10のpips=節目と値段の差',abs(abs(float(mm[1])-px)*100-float(mm[2]))<=0.15,(i,s))
            chk('K10の○×と本分',(a=='○')==(float(mm[3])>3) or abs(float(mm[3])-3)<0.006,(i,s))
    if k=='K05' and '158円より下' in s: chk('158円より下',px<158,i)
    if k=='K05' and '円売りではない' in s: chk('円売りでない→売り',sg<0,i)
    if k=='K52':
        chk('K52の値段が表と同じ',all(f'{v:.3f}' in s for v in (sl,tp)),(i,s)); chk('K52 損切りと利確が値段の両側',sg*(px-sl)>0 and sg*(tp-px)>0 or a!='○',(i,s))
    mm=re.search(r'損([\d.]+)pips・得([\d.]+)pipsで([\d.]+)倍',s)
    if mm:
        a_,b_=abs(px-sl)*100,abs(tp-px)*100
        chk('K56の損得pips',abs(a_-float(mm[1]))<=0.15 and abs(b_-float(mm[2]))<=0.15,(i,s)); chk('K56 2倍の○×',(a=='○')==(b_>=2*a_-1e-6),(i,s))
    if k=='K48':
        mm=re.search(r'(\d)項目で逆がある\((.*?)\)',s) or None
        n=re.search(r'で逆がある\((.*?)\)',s)
        if n:
            names=re.sub(r'ほか\d+$','',n[1]).replace('支え・抵抗','支え抵抗').split('・'); extra=re.search(r'ほか(\d+)$',n[1])
            tot=len(names)+(int(extra[1]) if extra else 0)
            k47=re.search(r'逆(\d)',R[(i,'K47')][1])
            chk('K48の逆の数=K47の逆の数',k47 is not None and int(k47[1])==tot,(i,s,R[(i,'K47')][1]))
            chk('K48 逆がある→×',a=='×',i)
    if k=='K47':
        mm=re.search(r'味方(\d)・逆(\d)・不明(\d)',s)
        if mm: chk('K47の数の合計が8',sum(map(int,mm.groups()))==8,i)
    if k=='K22':
        mm=re.search(r'距離([\d.?]+)本分',s) or re.search(r'斜めの線は([\d.?]+)本分',s)
        if mm:
            chk('距離の値がある',mm[1]!='?',(i,s))
            if mm[1]!='?': chk('斜めの線の距離と2本',(float(mm[1])<=2.005) if '以内' in s else float(mm[1])>=1.995,(i,s))
    if '逆向きの型ので' in s: chk('文の誤字',False,i)
    if k=='K29' or k=='K30':
        mm=re.search(r'(帯.)×?.*?で(\d)/(\d)',s); c=len(re.findall(r'(?:帯|型|線)○',s))
        n=re.search(r'で(\d)/3',s)
        if n: chk('軸の○の数',int(n[1])==c,(i,s))
    if k=='K49':
        n=re.search(r'=(\d)',s); 
fd=W.rd('step_fd_cols'); fr=W.rd('step_fr5_brk'); fw=W.rd('step_fw_k36why')
J=lambda u: (pd.Timestamp(u[:16])+pd.Timedelta('9h')).strftime('%-m/%-d %H:%M')
for (i,k),(a,s) in R.items():
    if k=='K42':
        n=int(V[(i,'K42')]['確認の足の数'])
        if '抜けから入るまでに無い' in s: chk('K42 無い→確認の足が0本',n==0,(i,s))
        if '確認の足(' in s: chk('K42 ある→確認の足が1本以上',n>0,(i,s))
    if k=='K36' and 'に抜け' in s and fw.get(i,{}).get('抜けた時刻'): chk('K36の抜けた時刻=表のUTC+9時間',J(fw[i]['抜けた時刻']) in s,(i,s,fw[i]['抜けた時刻']))
    if k=='K25' and cx.get(i,{}).get('K25_brk_t') and re.search(r'\d+/\d+ \d\d:',s): chk('K25の抜けた時刻=表のUTC+9時間',J(cx[i]['K25_brk_t']) in s,(i,s,cx[i]['K25_brk_t']))
    if k=='K42' and fr.get(i,{}).get('K42_確認の足の時刻') and a=='○': chk('K42の足の時刻=表のUTC+9時間',J(fr[i]['K42_確認の足の時刻']) in s,(i,s))
for n,v in sorted(N.items()): print(n,v,'外れ',len(F[n]), [str(x)[:170] for x in F[n][:3]])

W.gate((i,k,s) for (i,k),(a,s) in R.items())
print('言い切りの種類',len(N),'成り立たない行',sum(map(len,F.values())))

# ---- 文の数字と、絵の「欄」の数字(step_fy_pics の SPEC が読む表)と、答えを取る表の照らし ----
import ast, tempfile
src = (HERE / "code/step_fy_pics.py").read_text(encoding="utf-8")
g = {}
for n in ast.parse(src).body:
    if (isinstance(n, ast.FunctionDef) and n.name == "S") or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SPEC"):
        exec(compile(ast.Module([n], []), "spec", "exec"), g)
with tempfile.TemporaryDirectory() as t:
    P = W.J.build(W.tables_dir(t))[0]
PAIRS = {"K06": [("K06_下げATR", r"下げ\d+pips\(([\d.]+)本分", 1), ("K06_上げATR", r"上げ\d+pips\(([\d.]+)本分", 1)],
         "K10": [("K10_壁", r"([\d.]+)まで", 1), ("K10_距離pips", r"まで([\d.]+)pips", 1), ("K10_距離ATR", r"値幅([\d.]+)本分", 1)],
         "K14": [("K14_main_値段", r"(1\d\d\.\d+)を", 1)], "K27": [("K27_値幅の比", r"値幅比([\d.]+)", 1)], "K28": [("k28_gap_pips", r"([\d.]+)pips=", 1)],
         "K36": [("band_lo", r"(1\d\d\.\d+)〜", 1), ("band_hi", r"〜(1\d\d\.\d+)", 1)], "K40": [("線の値段", r"(?:線|山谷)(1\d\d\.\d+)で出た", 1)],
         "K53": [("K53_線", r"(1\d\d\.\d+)(?:の|より内側)", 1), ("K53_外へpips", r"(?:の|内側)([\d.]+)pips", -1)]}
print("== 表の出どころ(欄の表が、答え・理由の表と違う項目)")
for k, s in g["SPEC"].items():
    show = {x[0] for x in s["px"] + s["t"] + s["val"]}
    used = {p[c] for p in P if p["項目"] == k and p["種類"] == "答え" for c in ("元の表", "理由の表") if p[c]}
    if show - used: print("  ", k, "欄", sorted(show - used), "答え・理由", sorted(used))
print("== 文の数字と欄の数字")
tabs = {}
def table(n):
    if n not in tabs: tabs[n] = W.rd(n)
    return tabs[n]
tot = bad_n = 0
for k, pairs in PAIRS.items():
    spec = g["SPEC"][k]
    for col, pat, sign in pairs:
        where = [x[0] for x in spec["px"] + spec["t"] + spec["val"] if x[1] == col or (isinstance(x[1], list) and col in x[1])]
        if not where: print("  ", k, col, "欄に無い(照らさない)"); continue
        n = 0; ng = []
        for (i, kk), (a, s) in R.items():
            if kk != k: continue
            m = re.search(pat, s); v = table(where[0]).get(i, {}).get(col, "")
            if not m or not v: continue
            n += 1; x = float(m[1]); y = float(v); y = abs(y) if sign < 0 else y
            if abs(x - y) > 0.5 * 10 ** -(len(m[1].split(".")[1]) if "." in m[1] else 0) + 1e-9: ng.append((i, m[1], v))
        tot += n; bad_n += len(ng); print("  ", k, col, "欄の表", where[0], "照らした", n, "違い", len(ng), ng[:2])
print("数字の照らし 合計", tot, "違い", bad_n)
