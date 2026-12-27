"""所有者がチャートの絵に線と言葉を書き込むページを作る(1 つの HTML)。
使い方: python draw.py 出力.html 絵1.png 絵2.png ...   成績は扱わない。"""
import base64, json, sys
from pathlib import Path

HTML = r"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>チャートに書き込む</title><style>
body{margin:0;font-family:sans-serif;background:#fff;color:#111}
#top{padding:6px 8px;font-size:13px;background:#fff3cd}
#bar{position:sticky;top:0;background:#fff;border-bottom:1px solid #ccc;padding:6px;display:flex;flex-wrap:wrap;gap:6px;z-index:5}
button,select{font-size:17px;padding:9px 11px;border:1px solid #888;border-radius:8px;background:#f4f4f4}
button.on{background:#c62828;color:#fff;border-color:#c62828}
#save{background:#1565c0;color:#fff;border-color:#1565c0}
canvas{display:block;width:100%;touch-action:none}
#note{width:96%;margin:6px 2%;font-size:17px;height:70px;box-sizing:border-box}
#msg{padding:4px 10px;font-size:14px;color:#555}
</style></head><body>
<div id="top">観測専用 / READY通知不可 / 売買未使用</div>
<div id="bar">
<select id="pic"></select>
<button id="tLine" class="on">線</button><button id="tText">文字</button><button id="tMove">動かす</button>
<button id="undo">1つ戻す</button><button id="clear">全部消す</button><button id="save">保存して送る</button>
</div>
<div id="msg">「線」: 指でなぞる。「文字」: 置きたい所を押す。「動かす」: 画面を上下に動かす。終わったら「保存して送る」→ 出来た絵を会話に貼ってください。</div>
<canvas id="c"></canvas>
<textarea id="note" placeholder="この絵への一言(保存した絵の下に入ります)"></textarea>
<script>
const PICS=__PICS__;
const c=document.getElementById('c'),x=c.getContext('2d'),sel=document.getElementById('pic'),note=document.getElementById('note');
let img=new Image(),tool='line',cur=null,store={};
PICS.forEach((p,i)=>{const o=document.createElement('option');o.value=i;o.textContent=p.name;sel.appendChild(o)});
function st(){const k=sel.value;if(!store[k])store[k]={items:[],note:''};return store[k]}
function load(){img=new Image();img.onload=()=>{c.width=img.width;c.height=img.height;note.value=st().note;draw()};img.src=PICS[sel.value].src}
function draw(){x.drawImage(img,0,0);const s=Math.max(3,c.width/160);
 for(const it of st().items.concat(cur?[cur]:[])){x.strokeStyle='#e60000';x.fillStyle='#e60000';x.lineWidth=s;x.lineCap='round';
  if(it.t=='line'){x.beginPath();x.moveTo(it.a[0],it.a[1]);x.lineTo(it.b[0],it.b[1]);x.stroke()}
  else{x.font='bold '+Math.round(c.width/22)+'px sans-serif';x.lineWidth=s*1.5;x.strokeStyle='#fff';x.strokeText(it.s,it.a[0],it.a[1]);x.fillText(it.s,it.a[0],it.a[1])}}}
function pos(e){const r=c.getBoundingClientRect();return[(e.clientX-r.left)*c.width/r.width,(e.clientY-r.top)*c.height/r.height]}
c.addEventListener('pointerdown',e=>{if(tool=='move')return;e.preventDefault();const p=pos(e);
 if(tool=='line'){cur={t:'line',a:p,b:p};c.setPointerCapture(e.pointerId)}
 else{const s=prompt('書く言葉');if(s){st().items.push({t:'text',a:p,s:s});draw()}}});
c.addEventListener('pointermove',e=>{if(cur){cur.b=pos(e);draw()}});
function up(){if(cur){const d=Math.hypot(cur.b[0]-cur.a[0],cur.b[1]-cur.a[1]);if(d>c.width/60)st().items.push(cur);cur=null;draw()}}
c.addEventListener('pointerup',up);c.addEventListener('pointercancel',up);
function setTool(t){tool=t;for(const k of['Line','Text','Move'])document.getElementById('t'+k).className=(t==k.toLowerCase())?'on':'';c.style.touchAction=(t=='move')?'auto':'none'}
tLine.onclick=()=>setTool('line');tText.onclick=()=>setTool('text');tMove.onclick=()=>setTool('move');
undo.onclick=()=>{st().items.pop();draw()};clear.onclick=()=>{if(confirm('この絵の書き込みを全部消しますか')){st().items=[];draw()}};
note.oninput=()=>{st().note=note.value};sel.onchange=load;
function out(){const o=document.createElement('canvas'),pad=Math.round(c.width/9);o.width=c.width;o.height=c.height+pad;const y=o.getContext('2d');
 y.fillStyle='#fff';y.fillRect(0,0,o.width,o.height);draw();y.drawImage(c,0,0);y.fillStyle='#111';y.font=Math.round(c.width/30)+'px sans-serif';
 y.fillText('絵: '+PICS[sel.value].name,10,c.height+pad*0.38);y.fillStyle='#e60000';y.fillText('一言: '+(note.value||'(なし)').slice(0,60),10,c.height+pad*0.8);return o}
save.onclick=()=>{out().toBlob(async b=>{const f=new File([b],'kakikomi_'+PICS[sel.value].name+'.png',{type:'image/png'});
 try{if(navigator.canShare&&navigator.canShare({files:[f]})){await navigator.share({files:[f]});return}}catch(e){if(e&&e.name=='AbortError')return}
 const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=f.name;document.body.appendChild(a);a.click();a.remove();
 document.getElementById('msg').textContent='絵を保存しました。会話に貼ってください。'},'image/png')};
load();
</script></body></html>"""

def main(out, pngs):
    pics = [dict(name=Path(p).stem, src="data:image/png;base64," + base64.b64encode(Path(p).read_bytes()).decode()) for p in pngs]
    Path(out).write_text(HTML.replace("__PICS__", json.dumps(pics, ensure_ascii=False)), encoding="utf-8")
    print(out, len(pics), "pics", Path(out).stat().st_size // 1024, "KB")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
