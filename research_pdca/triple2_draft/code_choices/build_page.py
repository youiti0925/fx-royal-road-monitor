"""choices/ の絵と manifest.json から、所有者が携帯で選ぶページを作る(1つのHTML、外の物は読まない)。
成績は計算しない。どれを選ぶかはここでは決めない。  使い方: python build_page.py"""
import base64
import html
import io
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "choices"
OUT = HERE.parents[2] / "docs" / "research" / "three_choices" / "index.html"
QUALITY = 62

Q = {
    1: ("点1 フィボナッチはどこから引きますか", "紫の点線が引く波、黄色の帯が50〜61.8%です。",
        [("イ", "4時間足の向きが変わる前の、反対向きの間の一番端から"),
         ("ロ", "大きい山谷(左右10本)の切り上げ・切り下げの最初から"),
         ("ハ", "4時間足250本の中の一番端(最安値・最高値)から")], "場面"),
    2: ("点2 4時間足の上昇・下降はどう決めますか", "背景の色: 緑=上昇、赤=下降、灰=レンジ。右上の箱が判断の時の向きです。",
        [("イ", "押し安値・戻り高値を終値で割るまで同じ向き(山谷は左右5本)"),
         ("ロ", "同じ決まりを大きい山谷(左右10本)で"),
         ("ハ", "山と谷の切り上げ・切り下げだけ(片方だけならレンジ)")], "場面"),
    3: ("点3 どこまでを「型」と呼びますか", "緑の線がネック、赤い矢印が型の高さです。",
        [("イ", "高さ+ネックの斜め・肩や谷のずれは高さの4分の1まで+型の前がネックの外"),
         ("ロ", "イの「4分の1」を「半分」にゆるめる。順に切り上がるトリプルは除く"),
         ("ハ", "高さだけ(4時間足ATRの半分以上)")], "形"),
}


def data_uri(name):
    im = Image.open(SRC / name).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=QUALITY, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode(), im.size


def build():
    man = json.loads((SRC / "manifest.json").read_text(encoding="utf-8"))
    e = html.escape
    body, scenes_js = [], []
    for q in (1, 2, 3):
        title, legend, opts, unit = Q[q]
        body.append(f'<section><h2>{e(title)}</h2><p class="lg">{e(legend)}</p><ul class="opts">')
        body += [f"<li><b>案{k}</b> {e(v)}</li>" for k, v in opts]
        body.append("</ul>")
        if q == 1:
            body.append('<p class="lg">案イの線は点2の答えで変わります。絵は点2の案イの向きで描いています。</p>')
        nums = sorted({m["scene"] for m in man if m["q"] == q})
        for n in nums:
            items = [m for m in man if m["q"] == q and m["scene"] == n]
            key = f"q{q}s{n}"
            head = f"{unit}{n}/{len(nums)} {items[0]['name']}"
            scenes_js.append({"key": key, "head": f"点{q} {head}"})
            body.append(f'<div class="scene" data-key="{key}"><h3>{e(head)}</h3>')
            for m in items:
                lab = "・".join(m["labels"])
                if m["file"] is None:
                    body.append(f'<p class="nopic">{e(m["text"])}</p>')
                    continue
                uri, (w, h) = data_uri(m["file"])
                body.append(f'<div class="card"><div class="lab">案{lab}</div>'
                            f'<img src="{uri}" width="{w}" height="{h}" alt="点{q} {e(head)} 案{lab}">')
                if m["text"]:
                    body.append(f'<p class="cap">{e(m["text"])}</p>')
                body.append(f'<button type="button" class="pick" data-v="案{lab}">これが自分の見方</button></div>')
            if q == 3 and len(items) == 1:
                body.append('<p class="lg">自分はこれを型と呼ぶ、という時は「どれも違う」を押してください。</p>')
            body.append('<button type="button" class="pick none" data-v="どれも違う">どれも違う</button>'
                        '<textarea class="note" rows="2" placeholder="メモ(書かなくてもよい)" aria-label="メモ"></textarea></div>')
        body.append("</section>")
    page = TEMPLATE.replace("__BODY__", "\n".join(body)).replace("__SCENES__", json.dumps(scenes_js, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(OUT, len(page.encode()), "bytes", sum(1 for m in man if m["file"]), "pictures")


TEMPLATE = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>3つの決めごと(絵で選ぶ)</title>
<style>
*{box-sizing:border-box}
html,body{margin:0;padding:0;overflow-x:hidden}
body{font-family:-apple-system,"Hiragino Sans","Noto Sans JP","Yu Gothic",sans-serif;font-size:16px;line-height:1.6;color:#1a1a1a;background:#f4f4f1}
main{max-width:640px;margin:0 auto;padding:12px}
h1{font-size:20px;margin:6px 0 8px}
h2{font-size:18px;margin:28px 0 6px;padding:8px 10px;background:#1f3a5f;color:#fff;border-radius:6px}
h3{font-size:16px;margin:0 0 8px}
.top{background:#fff7d6;border:2px solid #b8860b;border-radius:6px;padding:8px 10px;margin:0 0 10px;font-weight:bold}
.top p{margin:0}
.lg{margin:6px 0;font-size:14px;color:#333}
.opts{margin:6px 0;padding-left:1.2em;font-size:14px}
.scene{background:#fff;border:1px solid #c9c9c4;border-radius:8px;padding:10px;margin:14px 0}
.card{border-top:3px solid #1f3a5f;padding:8px 0 14px}
.lab{font-weight:bold;font-size:17px;margin-bottom:4px}
img{display:block;width:100%;height:auto;border:1px solid #ddd}
.cap,.nopic{font-size:14px;margin:6px 0;overflow-wrap:anywhere}
.nopic{background:#eee;border-radius:6px;padding:8px}
button{font:inherit;font-size:16px;width:100%;min-height:48px;margin-top:8px;border-radius:8px;border:2px solid #1f3a5f;background:#fff;color:#1f3a5f;cursor:pointer}
button.none{border-color:#777;color:#333}
button.on{background:#1f3a5f;color:#fff}
button.none.on{background:#555;border-color:#555;color:#fff}
button.on::before{content:"✓ "}
textarea{font:inherit;font-size:16px;width:100%;margin-top:8px;border:1px solid #999;border-radius:6px;padding:6px}
#copy{background:#0a6b2c;border-color:#0a6b2c;color:#fff}
#done{font-size:14px;margin:6px 0;min-height:1.6em}
</style></head><body><main>
<h1>3つの決めごと(絵で選ぶ)</h1>
<div class="top"><p>成績(勝ち負け・その後の値動き)は計算していません。絵は判断の足までです。</p>
<p>ここにある決まりは全部、候補です。決めるのはあなたです。</p></div>
<p class="lg">ドル円。日付は日本時間。絵の下のボタンを押すと選べます。もう一度押すと取り消せます。答えはこの端末に残ります。</p>
__BODY__
<section><h2>答えを送る</h2>
<p class="lg" id="count"></p>
<button type="button" id="copy">答えをコピー</button>
<p id="done" role="status"></p>
<textarea id="out" rows="8" readonly aria-label="答えの文"></textarea>
</section>
</main>
<script>
(function(){
var SCENES=__SCENES__, KEY="three_choices_v2", st={};
try{st=JSON.parse(localStorage.getItem(KEY)||"{}")||{}}catch(e){st={}}
function keep(){try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}}
function text(){
  var a=["3つの決めごとの答え"];
  SCENES.forEach(function(s){var v=st[s.key]||{};
    a.push(s.head+": "+(v.pick||"まだ")+(v.note?" / メモ: "+v.note:""))});
  return a.join("\\n")}
function show(){
  var n=0;
  document.querySelectorAll(".scene").forEach(function(d){
    var v=st[d.dataset.key]||{}; if(v.pick)n++;
    d.querySelectorAll(".pick").forEach(function(b){
      var on=b.dataset.v===v.pick; b.classList.toggle("on",on); b.setAttribute("aria-pressed",on?"true":"false")})});
  document.getElementById("count").textContent="答えた数: "+n+" / "+SCENES.length+"(全部でなくても送れます)";
  document.getElementById("out").value=text()}
document.querySelectorAll(".scene").forEach(function(d){
  var k=d.dataset.key, t=d.querySelector(".note");
  t.value=(st[k]||{}).note||"";
  t.addEventListener("input",function(){st[k]=st[k]||{};st[k].note=t.value;keep();document.getElementById("out").value=text()});
  d.querySelectorAll(".pick").forEach(function(b){b.addEventListener("click",function(){
    st[k]=st[k]||{}; st[k].pick=(st[k].pick===b.dataset.v)?"":b.dataset.v; keep(); show()})})});
document.getElementById("copy").addEventListener("click",function(){
  var t=text(), done=document.getElementById("done");
  function ok(){done.textContent="コピーしました。チャットに貼り付けてください。"}
  function old(){var o=document.getElementById("out");o.focus();o.select();
    try{if(document.execCommand("copy")){ok();return}}catch(e){}
    done.textContent="コピーできませんでした。下の文を長押しして写してください。"}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(ok,old)}else{old()}});
show();
})();
</script></body></html>
"""

if __name__ == "__main__":
    build()
