"""実験。観測専用 / READY通知不可 / 売買未使用。手順CZ2: 波形の事例集のページ(M707)。記録済みの 1 回ずつの結果を並べるだけ。
値動きは読まない。勝ち負けは計算しない。合計・勝率・平均は出さない。最後に見る 20 場面は入れない。
  python3 -B step_cz2_casebook.py build   docs/research/v7_scenes/casebook/index.html を作る
  python3 -B step_cz2_casebook.py check   作ったページを元の表と突き合わせる"""
import json
import random
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
TAB = HERE / "tables"
OUT = ROOT / "docs/research/v7_scenes/casebook/index.html"
PICS = ROOT / "docs/research/v7_scenes/step_rv"
REPS = ("骨組み", "勢い", "足ごとの向き", "言葉")          # 「ただ新しい」は似ている度合いではないので出さない
FULL = {"足ごとの向き": 12, "言葉": 5}                      # 個数で持つ表し方は % に直す
TOP = 5
KINDS = ("入る時が悪い", "逃げる所だった", "両方", "価値が無い", "分からない")


def csv(p):
    return pd.read_csv(p, comment="#", low_memory=False)


def bare(s):
    return re.sub(r"_cf$", "", str(s))


def reserved():
    line = next(x for x in (HERE / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if x.startswith("- 20 場面:"))
    out = set(re.findall(r"(?:R|X|BL)\d{4}", line))
    assert len(out) == 20
    return out


def keyed(d, col):
    d = d.assign(k=d[col].map(bare))
    assert not d.k.duplicated().any()
    return d.set_index("k")


def sources():
    T = keyed(csv(HERE / "TRADES_royal1.csv"), "name")
    R = keyed(csv(HERE / "REVIEW_royal1.csv"), "name")
    B = keyed(csv(HERE / "BUNRUI_royal1.csv"), "name")
    L = csv(TAB / "LOOK_RV_BY_DESIGNER.csv")
    L.columns = ["絵", "番", "id", "分け", "見えた事"]
    return T, R, B, keyed(L, "id")


def jst(s):
    return (pd.Timestamp(s) + pd.Timedelta(hours=9)).strftime("%Y-%m-%d %H:%M")


def cond_names(cell):
    if not isinstance(cell, str):
        return []
    return [re.sub(r"^K\d\d\s*", "", x.strip()) for x in cell.split(" / ") if x.strip()]


def build():
    T, R, B, L = sources()
    out20 = reserved()
    ids = [i for i in T.index[T["組"] == "主"] if i not in out20]
    ids.sort(key=lambda i: (T.at[i, "入る時刻"], i))
    pos = {i: n for n, i in enumerate(ids)}
    conds, code_name = [], {}
    for cell in list(R.aligned) + list(R.missing):
        if isinstance(cell, str):
            for x in cell.split(" / "):
                m = re.match(r"\s*(K\d\d)\s*(.+)", x)
                if m:
                    code_name[m.group(1)] = m.group(2).strip()

    def words(v):                                   # 文の中の K 番号は名前に直す
        if not isinstance(v, str):
            return ""
        return re.sub(r"K\d\d", lambda m: "「" + code_name.get(m.group(0), "条件") + "」", v)

    rows = []
    for i in ids:
        t, r, look = T.loc[i], R.loc[i], L.loc[i]
        ok = []
        for name in cond_names(r.aligned):
            if name not in conds:
                conds.append(name)
            ok.append(conds.index(name))
        kinds = [k for k in KINDS if B.at[i, k] == "○"]
        assert t["勝ち負け"] == "勝ち" or len(kinds) == 1, (i, kinds)
        pre = r["数える前の記録(参考)"]
        pre = re.sub(r"^yes:\s*", "入る — ", re.sub(r"^no:\s*", "入らない — ", words(pre)))
        rows.append([i, int(look["絵"][3:-4]), int(look["番"]), 1 if t["向き"] == "買い" else 0, jst(t["入る時刻"]),
                     round(abs(t["入る値段"] - t["損切り"]) * 100, 1), round(abs(t["利確"] - t["入る値段"]) * 100, 1),
                     float(t.pips), 1 if t["勝ち負け"] == "勝ち" else 0, t["理由"], kinds[0] if kinds else "",
                     words(look["見えた事"]), pre, 1 if "逆らっている" in str(r.against_higher_tf) else 0, ok])
    S = csv(TAB / "step_eb3_similar.csv.gz")
    S = S[S.相手のid.notna() & S.表し方.isin(REPS)].sort_values(["今のid", "表し方", "順番"], kind="stable")
    entry = {i: pd.Timestamp(T.at[i, "入る時刻"]) for i in ids}
    known = {i: pd.Timestamp(T.at[i, "出た時刻"]) + pd.Timedelta("1min") for i in ids}
    sim = {rep: {} for rep in REPS}
    for (now, rep), g in S.groupby(["今のid", "表し方"], sort=False):
        a = bare(now)
        if a not in pos:
            continue
        days, got = set(), []
        g = g.sort_values(["似ている度合い", "順番"], ascending=[False, True], kind="stable")
        for other, v in zip(g.相手のid, g.似ている度合い):
            b = bare(other)
            if b not in pos or not v > 0 or entry[b] > entry[a] - pd.Timedelta("24h") or known[b] > entry[a]:
                continue
            day = entry[b].date()
            if day in days:
                continue
            days.add(day)
            got.append([pos[b], round(float(v) / FULL.get(rep, 100) * 100)])
            if len(got) == TOP:
                break
        if got:
            sim[rep][pos[a]] = got
    data = dict(rows=rows, conds=conds, sim=sim, reps=REPS, kinds=KINDS)
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(PAGE.replace("__DATA__", blob), encoding="utf-8")
    print("場面", len(rows), "/ 主", int((T["組"] == "主").sum()), "/ 除いた", int((T["組"] == "主").sum()) - len(rows), "/ 大きさ", OUT.stat().st_size)


def check():
    T, _R, _B, L = sources()
    text = OUT.read_text(encoding="utf-8")
    D = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', text, re.S).group(1))
    rows, out20 = D["rows"], reserved()
    main = [i for i in T.index if T.at[i, "組"] == "主"]
    print("(a) 場面", len(rows), "= 主", len(main), "- 除いた", len(set(main) & out20), ":", len(rows) == len(main) - len(set(main) & out20),
          "/ 20 場面の混入", len(out20 & {r[0] for r in rows}))
    # 絵の番は、表とは別に、絵を作る道具と同じ並べ方(負けが先、時刻、id)でも出して比べる
    X = csv(HERE / "TRADES_royal1.csv")
    X = X.assign(k=X["勝ち負け"].map({"負け": 0, "勝ち": 1}), j=X["name"].map(bare))
    order = list(X.sort_values(["k", "入る時刻", "name"]).j)
    bad = 0
    for r in random.Random(20270102).sample(rows, 20):
        i, page, no = r[0], r[1], r[2]
        t = T.loc[i]
        n = order.index(i)
        bad += not (abs(r[7] - t.pips) < 1e-9 and r[4] == jst(t["入る時刻"]) and L.at[i, "絵"] == f"RV_{page:03d}.png" and int(L.at[i, "番"]) == no
                    and (n // 4 + 1, n % 4 + 1) == (page, no) and (PICS / f"RV_{page:03d}.png").exists())
    print("(b) 無作為 20 場面の違い", bad)
    n = late = unended = day = 0
    for rep, m in D["sim"].items():
        for a, got in m.items():
            ta = pd.Timestamp(T.at[rows[int(a)][0], "入る時刻"])
            seen = [pd.Timestamp(T.at[rows[b][0], "入る時刻"]).date() for b, _v in got]
            day += len(seen) != len(set(seen))
            for b, _v in got:
                q = T.loc[rows[b][0]]
                n += 1
                late += pd.Timestamp(q["入る時刻"]) > ta - pd.Timedelta("24h")
                unended += pd.Timestamp(q["出た時刻"]) >= ta
    print("(c) 似た相手", n, "件 / 24 時間以内", late, "/ まだ終わっていない", unended, "/ 同じ日の重なり", day)
    print("相手が無い場面", {k: len(rows) - len(v) for k, v in D["sim"].items()})
    print("入る時刻の最後", max(r[4] for r in rows), "/ K 番号の残り", len(re.findall(r"K\d\d", text)))


PAGE = r"""<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>波形の事例集(実験)</title>
<style>
:root{--bg:#f6f6f4;--card:#fff;--fg:#161616;--sub:#5d5d5d;--line:#d5d5d0;--win:#086b08;--lose:#b80000;--warn:#fff3cd}
@media (prefers-color-scheme:dark){:root{--bg:#131416;--card:#1d1f22;--fg:#ececec;--sub:#a8a8a8;--line:#36393e;--win:#63d463;--lose:#ff7b72;--warn:#3a3013}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 system-ui,sans-serif;overflow-wrap:anywhere}
main{max-width:1100px;margin:0 auto;padding:10px}
h1{font-size:19px;margin:6px 0}h2{font-size:17px;margin:18px 0 6px}
.warn{background:var(--warn);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font-size:13px}
.filters{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin:10px 0}
.filters label{font-size:12px;color:var(--sub);display:block;min-width:0}
select,input,button{width:100%;font:inherit;color:var(--fg);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 8px}
button{cursor:pointer}
.row{text-align:left;display:block;margin:6px 0}
.row b{margin-right:8px}
.small{font-size:12px;color:var(--sub)}
.win{color:var(--win);font-weight:700}.lose{color:var(--lose);font-weight:700}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px;margin:10px 0}
.card.now{border:2px solid var(--fg)}
.pics{display:grid;grid-template-columns:1000fr 820fr;gap:4px}
@media (max-width:700px){.pics{grid-template-columns:1fr}}
.crop{position:relative;overflow:hidden;background:#fff;border:1px solid var(--line);align-self:start;cursor:zoom-in}
.crop img{position:absolute;max-width:none;height:auto;display:block}
dl{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:2px 10px;margin:8px 0}
dt{color:var(--sub);font-size:13px}dd{margin:0}
.tags span{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:1px 8px;margin:2px;font-size:12px}
#zoom{position:fixed;inset:0;background:var(--bg);overflow:auto;z-index:9;display:none}
#zoom button{position:sticky;top:0;left:0;width:100vw;z-index:1}
#zoom .crop{width:1820px;cursor:zoom-out}
.back{position:sticky;top:0;z-index:2;margin-top:8px}
</style></head><body><main>
<h1>波形の事例集(王道の場面を 1 つずつ)</h1>
<div class="warn"><b>実験 / 観測専用 / READY通知不可 / 売買未使用</b><br>後から見た記録で、勝てる形の証明ではない。似ているほど良くなる、とはまだ言えていない。<br>1 場面ごとの結果だけを出している(合計・勝率・平均は出さない)。最後に見る予定の 20 場面は入れていない。</div>
<section id="listview">
<div class="filters">
<label>買い・売り<select id="f_side"><option value="">全部</option><option value="1">買い</option><option value="0">売り</option></select></label>
<label>上の足の向き<select id="f_up"><option value="">全部</option><option value="0">逆らっていない</option><option value="1">逆らっている</option></select></label>
<label>結果<select id="f_res"><option value="">全部</option><option value="1">勝ち</option><option value="0">負け</option></select></label>
<label>負けの分け<select id="f_kind"><option value="">全部</option></select></label>
<label>月(日本時間)<select id="f_month"><option value="">全部</option></select></label>
<label>文字で探す<input id="f_text" type="search" placeholder="例:急落、壁、X0007"></label>
</div>
<div id="list"></div>
<button id="more">さらに表示</button>
</section>
<section id="detail" hidden></section>
</main>
<div id="zoom"><button>閉じる(指で横に動かせる)</button><div></div></div>
<script id="data" type="application/json">__DATA__</script>
<script>
"use strict";
const D=JSON.parse(document.getElementById("data").textContent),$=s=>document.querySelector(s);
const ID=0,PAGE=1,NO=2,BUY=3,TIME=4,STOP=5,TAKE=6,PIPS=7,WIN=8,WHY=9,KIND=10,SEEN=11,PRE=12,AGAINST=13,OK=14;
const byId=new Map(D.rows.map((r,i)=>[r[ID],i]));
let shown=30,rep=D.reps[0],listY=0;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const side=r=>r[BUY]?"▲買い":"▼売り";
const res=r=>`<span class="${r[WIN]?"win":"lose"}">${r[WIN]?"勝ち":"負け"} ${r[PIPS]>0?"+":""}${r[PIPS].toFixed(1)}pips</span>`;
for(const k of D.kinds)$("#f_kind").add(new Option(k,k));
for(const m of [...new Set(D.rows.map(r=>r[TIME].slice(0,7)))].sort())$("#f_month").add(new Option(m,m));
function matches(){
  const s=$("#f_side").value,u=$("#f_up").value,w=$("#f_res").value,k=$("#f_kind").value,m=$("#f_month").value,q=$("#f_text").value.trim().toLowerCase();
  return D.rows.map((r,i)=>i).filter(i=>{const r=D.rows[i];
    return (s===""||r[BUY]==s)&&(u===""||r[AGAINST]==u)&&(w===""||r[WIN]==w)&&(!k||r[KIND]===k)&&(!m||r[TIME].startsWith(m))&&
      (!q||(r[ID]+" "+r[TIME]+" "+r[SEEN]+" "+r[PRE]+" "+r[KIND]+" "+r[OK].map(n=>D.conds[n]).join(" ")).toLowerCase().includes(q));});
}
function draw(){
  const a=matches();
  $("#list").innerHTML=a.slice(0,shown).map(i=>{const r=D.rows[i];
    return `<button class="row" data-id="${r[ID]}"><b>${esc(r[TIME])}</b>${side(r)} ${res(r)} <span class="small">${esc(r[KIND])}</span><br><span class="small">${esc(r[SEEN])}</span></button>`;}).join("")||"<p>当てはまる場面がない。</p>";
  $("#more").hidden=a.length<=shown;
}
function crop(r,x,y,w,h){
  const top=90+(r[NO]-1)*974+y,src="../step_rv/RV_"+String(r[PAGE]).padStart(3,"0")+".png";
  return `<div class="crop" data-page="${r[PAGE]}" data-no="${r[NO]}" style="aspect-ratio:${w}/${h}"><img loading="lazy" alt="${r[ID]} の絵" src="${src}" style="width:${1820/w*100}%;left:${-x/w*100}%;top:${-top/h*100}%"></div>`;
}
function card(i,head,now){
  const r=D.rows[i];
  return `<article class="card${now?" now":""}" data-scene="${r[ID]}"><div><b>${head}</b></div>
<div>${side(r)} ${res(r)} <span class="small">(${esc(r[WHY])}で終わった)</span></div>
<div class="pics">${crop(r,0,84,1000,760)}${crop(r,1000,84,820,760)}</div><div class="small">絵を押すと大きく見える。左=入る前まで、右=入った後。</div>
<dl><dt>入った時刻</dt><dd>${esc(r[TIME])}(日本時間)</dd>
<dt>損の幅</dt><dd>${r[STOP].toFixed(1)} pips(損切りまで)</dd>
<dt>利確の幅</dt><dd>${r[TAKE].toFixed(1)} pips</dd>
<dt>この 1 回</dt><dd>${res(r)}</dd>
<dt>負けの分け</dt><dd>${r[WIN]?"勝った回(分けは付けない)":esc(r[KIND])}</dd>
<dt>上の足</dt><dd>${r[AGAINST]?"逆らっている":"逆らっていない"}</dd>
<dt>入る前の AI の目</dt><dd>${esc(r[PRE])}</dd>
<dt>結果を見た後の AI の感想</dt><dd>${esc(r[SEEN])}</dd>
<dt>場面の番号</dt><dd>${r[ID]}</dd></dl>
<details><summary>○ が付いた条件の一覧</summary><div class="tags">${r[OK].map(n=>`<span>○ ${esc(D.conds[n])}</span>`).join("")}</div></details></article>`;
}
function detail(i){
  const got=D.sim[rep][i]||[];
  $("#detail").innerHTML=`<button class="back">← 一覧へ戻る</button>${card(i,"この場面",true)}
<h2>似ている過去の場面(最大 5 つ)</h2>
<label class="small">何が似ているかの測り方(混ぜない。別々に並ぶ)<select id="rep">${D.reps.map(x=>`<option${x===rep?" selected":""}>${x}</option>`).join("")}</select></label>
<div class="small">この場面より 24 時間以上前に入り、もう終わっていた場面だけ。同じ日は 1 つ。売りと買いは上下を裏返して比べるので、向きが違う相手も出る。${rep==="足ごとの向き"||rep==="言葉"?"この測り方は段階が少なく、同じ % が多く並ぶ。":""}</div>
${got.map(([j,v],n)=>card(j,`${n+1} 番目に似ている:${v}%`+(v<60?"(あまり似ていない)":""),false)).join("")||"<p>この測り方では、比べられる過去の場面がない(三角の場面、または相手がまだ無い早い時期)。</p>"}`;
  $("#rep").onchange=e=>{rep=e.target.value;const y=scrollY;detail(i);scrollTo(0,y);};
  $("#detail .back").onclick=()=>{location.hash="";};
}
function route(){
  const i=byId.get(location.hash.slice(1));
  $("#listview").hidden=i!==undefined;$("#detail").hidden=i===undefined;
  if(i===undefined){$("#detail").innerHTML="";scrollTo(0,listY);}else{detail(i);scrollTo(0,0);}
}
$(".filters").addEventListener("input",()=>{shown=30;draw();});
$("#more").onclick=()=>{shown+=30;draw();};
$("#list").onclick=e=>{const b=e.target.closest(".row");if(b){listY=scrollY;location.hash=b.dataset.id;}};
document.addEventListener("click",e=>{
  const z=$("#zoom");
  if(e.target.closest("#zoom")){z.style.display="none";return;}
  const c=e.target.closest(".crop");
  if(c){const r=[];r[PAGE]=+c.dataset.page;r[NO]=+c.dataset.no;r[ID]="";z.lastElementChild.innerHTML=crop(r,0,0,1820,974);z.style.display="block";z.scrollTo(0,0);}
});
addEventListener("hashchange",route);
draw();route();
</script></body></html>
"""

if __name__ == "__main__":
    {"build": build, "check": check}[sys.argv[1]]()
