import sys; from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/"scripts"))
import conditions_gate; B=conditions_gate.require(ROOT/"research_pdca/four_causes")
import pandas as pd, numpy as np
out=[]
for size,per,nper in (("BIG","週",102.9),("SMALL","日",514.0)):
    s=pd.read_csv(ROOT/f"research_pdca/broad_scenes/tables/scenes_{size}.csv",comment="#")
    t=pd.read_csv(ROOT/f"research_pdca/broad_outcome/tables/trades_{size}.csv",comment="#")
    d=t.merge(s,left_on="scene",right_index=True,suffixes=("","_s"))
    a=(d.K07_daily_dir=="same")&(d.K07_weekly_dir!="opposite")
    nb=~(d.K53_beyond_786.astype(str).str.lower()=="true")
    b=(d.depth_last_pct>=38.2)&nb; b50=(d.last_in_50_618.astype(str).str.lower()=="true")&nb
    c=d.rr2>=2; c1=d.rr2>=1
    w=d.K10_wall_level_atr_h1; dd=(w>=1)|w.isna(); d3=(w>=3)|w.isna()
    for name,m in (("A a+b+c+d",a&b&c&dd),("B 資料どおり a+b50+c+d3",a&b50&c&d3),("C a+c1+d",a&c1&dd),("D aだけ",a),("全部",a|True)):
        for X in ("X2","X3"):
            for yr,lab in ((0,"2年"),(1,"1年目"),(2,"2年目")):
                q=d[m&d[X+"_pips"].notna()&((d.year==yr)|(yr==0))]; p=q[X+"_pips"]
                if len(p)==0: out.append([size,name,X,lab,0,0,0,np.nan,0,0,0,np.nan]); continue
                wn=(p>0).sum(); be=(-p[p<=0].mean())/((-p[p<=0].mean())+p[p>0].mean())*100 if wn and wn<len(p) else np.nan
                out.append([size,name,X,lab,len(p),wn,len(p)-wn,round(wn/len(p)*100,1),round(p.sum()),round(p.sum()*100),round(p.sum()-p.nlargest(5).sum()),round(len(p)/(nper*(1 if yr==0 else .5)),2)])
r=pd.DataFrame(out,columns="size rule exit span n win loss winpct pips yen ex5 freq".split())
r.to_csv(ROOT/"research_pdca/four_causes/results.csv",index=False)
pd.set_option("display.width",220,"display.max_rows",200); print(r.to_string(index=False))
