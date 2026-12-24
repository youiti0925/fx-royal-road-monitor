"""round2 の絵を 1 つの HTML にまとめる(docs/research/round2/index.html)。絵は WebP にして中に埋める。
成績は計算しない。絵は draw_round2.py が描いたものをそのまま使う。

使い方: python build_page.py
"""
import base64
import io
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "round2"
OUT = HERE.parents[2] / "docs" / "research" / "round2" / "index.html"
N_WAVE, N_SHAPE = 8, 24


def uri(path):
    im = Image.open(path).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=72, method=6)
    return im.size, "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def card(group, n, path, yes, no, note):
    (w, h), data = uri(path)
    memo = (f'<input class="memo" type="text" data-memo="{group}{n}" placeholder="メモ(書かなくてもいい)" '
            f'aria-label="{n}番のメモ">') if note else ""
    return (f'<section class="card" id="{group}{n}"><img src="{data}" width="{w}" height="{h}" alt="{n}番の絵">'
            f'<div class="btns"><button type="button" class="yes" data-k="{group}{n}" data-v="o">{yes}</button>'
            f'<button type="button" class="no" data-k="{group}{n}" data-v="x">{no}</button></div>{memo}</section>')


CSS = """
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;font-size:18px;line-height:1.6;
color:#1c1c1c;background:#f4f2ee;padding:0 0 110px}
main{max-width:760px;margin:0 auto;padding:12px}
.top{background:#1c1c1c;color:#fff;font-weight:700;padding:10px 12px;border-radius:8px;margin:0 0 14px}
h2{font-size:24px;margin:26px 0 4px}
p{margin:0 0 12px}
.card{background:#fff;border-radius:10px;padding:8px;margin:0 0 18px;box-shadow:0 1px 3px rgba(0,0,0,.15)}
.card img{display:block;width:100%;height:auto}
.btns{display:flex;gap:10px;margin-top:8px}
.btns button{flex:1 1 0;min-width:0;min-height:60px;font:inherit;font-size:21px;font-weight:700;border-radius:10px;
border:3px solid #9a9a9a;background:#fff;color:#1c1c1c;padding:6px 4px;cursor:pointer}
.btns button.yes[aria-pressed=true]{background:#17663a;border-color:#17663a;color:#fff}
.btns button.no[aria-pressed=true]{background:#b3261e;border-color:#b3261e;color:#fff}
button:focus-visible,input:focus-visible{outline:3px solid #1b5ec0;outline-offset:2px}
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

JS = """
(function(){
var KEY='fx_round2_answers_v1',NW=%d,NS=%d,st={a:{},m:{}};
try{var s=JSON.parse(localStorage.getItem(KEY)||'null');if(s&&s.a&&s.m)st=s;}catch(e){}
function save(){try{localStorage.setItem(KEY,JSON.stringify(st));}catch(e){}}
function text(){
  function row(g,n){var t=[];for(var i=1;i<=n;i++){var v=st.a[g+i];t.push(i+(v==='o'?'\\u25cb':v==='x'?'\\u00d7':'-'));}return t.join(' ');}
  var out='\\u6ce2: '+row('w',NW)+'\\n\\u578b: '+row('s',NS),memo=[];
  for(var i=1;i<=NW;i++){var m=(st.m['w'+i]||'').trim();if(m)memo.push('\\u6ce2'+i+'\\u300c'+m+'\\u300d');}
  if(memo.length)out+='\\n\\u30e1\\u30e2: '+memo.join(' ');
  return out;
}
function paint(){
  var done=0;
  document.querySelectorAll('button[data-k]').forEach(function(b){
    var on=st.a[b.dataset.k]===b.dataset.v;b.setAttribute('aria-pressed',on?'true':'false');if(on)done++;});
  document.getElementById('count').textContent=done+' / '+(NW+NS);
  document.getElementById('out').value=text();
}
document.querySelectorAll('button[data-k]').forEach(function(b){b.addEventListener('click',function(){
  var k=b.dataset.k;if(st.a[k]===b.dataset.v)delete st.a[k];else st.a[k]=b.dataset.v;save();paint();});});
document.querySelectorAll('input[data-memo]').forEach(function(i){
  i.value=st.m[i.dataset.memo]||'';
  i.addEventListener('input',function(){st.m[i.dataset.memo]=i.value;save();document.getElementById('out').value=text();});});
document.getElementById('copy').addEventListener('click',function(){
  var t=text(),msg=document.getElementById('msg'),out=document.getElementById('out');
  function ok(){msg.textContent='\\u30b3\\u30d4\\u30fc\\u3057\\u307e\\u3057\\u305f\\u3002\\u30c1\\u30e3\\u30c3\\u30c8\\u306b\\u8cbc\\u3063\\u3066\\u304f\\u3060\\u3055\\u3044\\u3002';}
  function manual(){out.scrollIntoView({block:'center'});out.focus();out.select();var done=false;
    try{done=document.execCommand('copy');}catch(e){}
    if(done)ok();else msg.textContent='\\u4e0b\\u306e\\u6587\\u5b57\\u3092\\u9577\\u62bc\\u3057\\u3057\\u3066\\u30b3\\u30d4\\u30fc\\u3057\\u3066\\u304f\\u3060\\u3055\\u3044\\u3002';}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(ok,manual);}else manual();
});
paint();
})();
""" % (N_WAVE, N_SHAPE)


def main():
    waves = "".join(card("w", n, SRC / f"wave_{n}.png", "これでいい", "違う", True) for n in range(1, N_WAVE + 1))
    shapes = "".join(card("s", n, SRC / f"shape_{n:02d}.png", "型に見える", "見えない", False)
                     for n in range(1, N_SHAPE + 1))
    html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>絵で確かめる 2回目</title><style>{CSS}</style></head><body><main>
<p class="top">成績は計算していません</p>
<p>ドル円。絵は、判断する時までしか描いていません。</p>
<h2>1　大きい波({N_WAVE}枚)</h2>
<p>4時間足。太い線の始めと終わりは、これでいいですか。どこまでさかのぼるかは、まだ決まっていません。</p>
{waves}
<h2>2　型({N_SHAPE}枚)</h2>
<p>5分足。青い点とネックの線で、その型に見えますか。</p>
{shapes}
<h2>答え</h2>
<p id="msg" role="status" aria-live="polite"></p>
<textarea id="out" readonly aria-label="答えの文字"></textarea>
</main>
<div class="bar"><span class="count">答えた数 <span id="count">0 / {N_WAVE + N_SHAPE}</span></span>
<button type="button" id="copy">答えをコピー</button></div>
<script>{JS}</script></body></html>
"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(OUT, len(html.encode("utf-8")), "bytes")


if __name__ == "__main__":
    main()
