"""round3 の絵 18 枚から、所有者に見せるページ docs/research/round3/index.html を作る。

成績は計算しない。絵を WebP にして埋め込むだけ。使い方: python build_page.py
"""
import base64
import io
from pathlib import Path

import pandas as pd
from PIL import Image

REPO = Path(__file__).resolve().parents[3]
SRC = REPO / "research_pdca/triple2_draft/round3"
DST = REPO / "docs/research/round3/index.html"

QUESTIONS = [
    ("q1", "ネックを抜けた次の足が小さくても、入りますか?",
     "「大きい足」= 実体が、ふだんの5分足1本分より大きい足(ドル円でだいたい5pips以上)。",
     ["小さくても入る", "大きい足の時だけ入る"]),
    ("q2", "5分足の山や谷は、左右に何分くらい離れた高値・安値なら「山・谷」ですか?",
     "短いほど、小さい形まで拾います。今は25分です。",
     ["15分(小さい形も)", "25分", "50分(大きい形だけ)"]),
    ("q3", "週足や1時間足が逆向きの時は、どうしますか?",
     "今は、逆向きでも入っています。",
     ["見送る", "気にせず入る"]),
    ("q4", "日足の向きも、4時間足と同じ決め方(押し安値・戻り高値を終値で割るまで同じ向き)でよいですか?",
     "",
     ["同じでいい", "日足は別の決め方", "絵で見て決めたい"]),
    ("q5", "フィボは、どこから引きますか?",
     "今は、ヒゲの先です。",
     ["ヒゲの先から", "実体(ローソクの太い所)から"]),
]

CSS = """
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;font-size:18px;line-height:1.6;
color:#1c1c1c;background:#f4f2ee;padding:0 0 110px}
main{max-width:760px;margin:0 auto;padding:12px}
.top{background:#1c1c1c;color:#fff;font-weight:700;padding:10px 12px;border-radius:8px;margin:0 0 14px}
h2{font-size:24px;margin:26px 0 4px}
h3{font-size:22px;margin:0 0 6px;padding:2px 4px}
p{margin:0 0 12px}
.card{background:#fff;border-radius:10px;padding:8px;margin:0 0 22px;box-shadow:0 1px 3px rgba(0,0,0,.15)}
.card img{display:block;width:100%;height:auto;margin:0 0 8px}
.q{font-weight:700;font-size:20px;margin:4px 4px 2px}
.hint{color:#555;font-size:16px;margin:0 4px 6px}
.btns{display:flex;flex-direction:column;gap:8px;margin-top:8px}
.btns button{width:100%;min-height:58px;font:inherit;font-size:21px;font-weight:700;border-radius:10px;
border:3px solid #9a9a9a;background:#fff;color:#1c1c1c;padding:6px 8px;cursor:pointer}
.btns button[aria-pressed=true]{background:#1b5ec0;border-color:#1b5ec0;color:#fff}
.btns button.yes[aria-pressed=true]{background:#17663a;border-color:#17663a}
.btns button.no[aria-pressed=true]{background:#b3261e;border-color:#b3261e}
.btns button.line[aria-pressed=true]{background:#8a5a00;border-color:#8a5a00}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #1b5ec0;outline-offset:2px}
.memo{display:block;width:100%;margin-top:8px;font:inherit;font-size:16px;padding:10px;border:1px solid #9a9a9a;border-radius:8px}
.bar{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:2px solid #1c1c1c;padding:8px 12px;
display:flex;gap:10px;align-items:center;justify-content:center}
.bar .count{font-weight:700;font-size:18px;white-space:nowrap}
.bar button{flex:1 1 0;max-width:420px;min-height:56px;font:inherit;font-size:21px;font-weight:700;border:0;border-radius:10px;
background:#1b5ec0;color:#fff;cursor:pointer}
#out{display:block;width:100%;min-height:96px;font:inherit;font-size:16px;padding:10px;border:1px solid #9a9a9a;border-radius:8px;
margin-top:6px;overflow-wrap:anywhere}
#msg{font-weight:700;color:#17663a;min-height:1.6em}
"""

JS = r"""
(function(){
var KEY='round3_answers_v1',st={};
try{st=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch(e){st={}}
function save(){try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}}
var cards=[].slice.call(document.querySelectorAll('[data-id]'));
function paint(){
  var done=0;
  cards.forEach(function(c){
    var id=c.getAttribute('data-id'),v=st[id];
    if(v)done++;
    [].forEach.call(c.querySelectorAll('.btns button'),function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-v')===v))});
  });
  document.getElementById('count').textContent=done+' / '+cards.length;
  document.getElementById('out').value=text();
}
function text(){
  var a=[],b=[];
  cards.forEach(function(c){
    var id=c.getAttribute('data-id'),v=st[id]||'未回答',m=(st[id+'_memo']||'').trim();
    var s=c.getAttribute('data-name')+':'+v+(m?'('+m+')':'');
    (id.charAt(0)==='s'?a:b).push(s);
  });
  return '【3回目の答え】\n場面 '+a.join(' / ')+'\n質問 '+b.join(' / ');
}
cards.forEach(function(c){
  var id=c.getAttribute('data-id');
  [].forEach.call(c.querySelectorAll('.btns button'),function(b){
    b.addEventListener('click',function(){
      var v=b.getAttribute('data-v');
      if(st[id]===v)delete st[id];else st[id]=v;
      save();paint();
    });
  });
  var m=c.querySelector('.memo');
  if(m){m.value=st[id+'_memo']||'';m.addEventListener('input',function(){st[id+'_memo']=m.value;save();document.getElementById('out').value=text()})}
});
document.getElementById('copy').addEventListener('click',function(){
  var t=text(),out=document.getElementById('out'),msg=document.getElementById('msg');
  out.value=t;
  function ok(){msg.textContent='コピーしました。チャットに貼ってください。'}
  function fallback(){
    out.focus();out.select();
    var done=false;try{done=document.execCommand('copy')}catch(e){}
    if(done)ok();else msg.textContent='下の文字を長押しでコピーしてください。';
  }
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(ok,fallback)}else fallback();
});
paint();
})();
"""


def uri(path):
    im = Image.open(path).convert("RGB")
    im = im.resize((880, round(im.height * 880 / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=72, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def when(utc):
    t = pd.Timestamp(utc) + pd.Timedelta(hours=9)
    return f"{t.year}年{t.month}月{t.day}日 {t.hour}時{t.minute:02d}分"


def main():
    pics = pd.read_csv(SRC / "pictures.csv")
    alts = ("4時間足。大きい波と、待つ所", "5分足。形とネック", "5分足。入る・損切り・利確")
    out = ['<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>絵で確かめる 3回目</title><style>{CSS}</style></head><body><main>',
           '<p class="top">成績は計算していません</p>',
           '<p>ドル円。絵は、入るか決める時までしか描いていません。その後は見ていません。</p>',
           f'<h2>1　場面({len(pics)}つ)</h2>',
           '<p>6つとも、2022年8月の同じ下げの波の売りです。上から、4時間足・5分足の形・注文の線。</p>']
    for r in pics.itertuples():
        n = r.number
        out.append(f'<section class="card" data-id="s{n}" data-name="{n}"><h3>場面 {n}　<small>{when(r.decision_close_utc)}</small></h3>')
        for k in (1, 2, 3):
            out.append(f'<img alt="場面{n} {alts[k - 1]}" src="{uri(SRC / f"scene{n:02d}_{k}.png")}">')
        out.append('<div class="btns">'
                   '<button type="button" class="yes" data-v="入る" aria-pressed="false">自分もここで入る</button>'
                   '<button type="button" class="no" data-v="入らない" aria-pressed="false">入らない</button>'
                   '<button type="button" class="line" data-v="線が違う" aria-pressed="false">線が違う</button></div>'
                   f'<input class="memo" type="text" aria-label="場面{n}のメモ" placeholder="メモ(なくてもよい)"></section>')
    out.append(f'<h2>2　質問({len(QUESTIONS)}つ)</h2><p>場面の数が大きく変わる決まりです。まだ決まっていません。</p>')
    for i, (qid, q, hint, choices) in enumerate(QUESTIONS, 1):
        out.append(f'<section class="card" data-id="{qid}" data-name="{i}"><p class="q">{i}　{q}</p>')
        if hint:
            out.append(f'<p class="hint">{hint}</p>')
        out.append('<div class="btns">' + "".join(
            f'<button type="button" data-v="{c}" aria-pressed="false">{c}</button>' for c in choices) + '</div>'
            f'<input class="memo" type="text" aria-label="質問{i}のメモ" placeholder="メモ(なくてもよい)"></section>')
    out.append('<h2>答え</h2><p id="msg" role="status"></p>'
               '<textarea id="out" readonly aria-label="答えの文字"></textarea></main>'
               '<div class="bar"><span class="count" id="count">0</span>'
               '<button type="button" id="copy">答えをコピー</button></div>'
               f'<script>{JS}</script></body></html>\n')
    DST.write_text("\n".join(out), encoding="utf-8")
    print(DST, DST.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
