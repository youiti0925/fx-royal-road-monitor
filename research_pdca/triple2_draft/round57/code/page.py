"""57回目: picks.json から所有者に聞くページ(docs/research/round57/index.html)を作る。  python page.py"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[3] / "docs/research/round57/index.html"
P = json.loads((HERE.parent / "picks.json").read_text(encoding="utf-8"))["picks"]
side = lambda p: "買い" if p["side"] == "long" else "売り(上下が逆)"
q1 = "".join(f"<li>例{n} {side(p)}: 波の{p['retrace'] * 100:.0f}%まで戻った</li>" for n, p in enumerate(P[:2], 1))


def again(n, p):
    up = p["side"] == "long"
    far = abs(p["new_low"] - p["first_low"]) * 100
    text = f"例{n} {side(p)}: 1回目の{'底' if up else '天井'}より{far:.0f}銭{'下' if up else '上'}へ行ってから、また形が出た"
    if (p["stop"] - p["new_low"]) * (1 if up else -1) >= 0.01:      # 1銭未満の差は書かない
        text += f"。この例の損切りは、一番{'下より上' if up else '上より下'}"
    return f"<li>{text}</li>"


q2 = "".join(again(n, p) for n, p in enumerate(P[2:], 1))
buttons = lambda a, b: (f'<div class="buttons"><button type="button" class="yes" data-a="{a}">入る</button>'
                        f'<button type="button" class="no" data-a="{b}">入らない</button></div>\n<p class="msg" aria-live="polite">押すと答えがコピーされます</p>\n'
                        '<input class="answer" readonly aria-label="答え">')
OUT.write_text(f'''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>入る？ 入らない？ 2つの質問</title>
<style>
body{{margin:0;font-family:sans-serif;background:#fff;color:#111}}
main{{max-width:390px;margin:0 auto;padding:0 0 32px}}
h1{{font-size:22px;margin:28px 12px 8px}}
ul{{margin:8px 12px;padding:0;list-style:none;font-size:17px;line-height:1.6}}
img{{display:block;width:100%;height:auto}}
.buttons{{display:flex;gap:12px;margin:16px 12px 8px}}
button{{flex:1;font-size:22px;padding:18px 0;border:3px solid;border-radius:12px;background:#fff;font-weight:bold}}
.yes{{color:#1260CC;border-color:#1260CC}}
.no{{color:#333;border-color:#777}}
.msg{{margin:0 12px;font-size:17px;min-height:1.5em}}
.answer{{display:none;box-sizing:border-box;width:calc(100% - 24px);margin:8px 12px;font-size:18px;padding:8px}}
hr{{margin:32px 0 0;border:0;border-top:8px solid #ddd}}
footer{{margin:24px 12px 0;font-size:13px;color:#555}}
</style>
</head>
<body>
<main>
<section>
<h1>質問1 ここまで深く<br>戻っても、入る？</h1>
<ul><li>今の作りは、青い線より深いと入らない</li>{q1}</ul>
<img src="q1.png" alt="深く戻った後に形が出た例が2つ。波、2本の線、入る所、損切り">
{buttons("質問1 深い戻り: 入る", "質問1 深い戻り: 入らない")}
</section>
<hr>
<section>
<h1>質問2 一度下がり直した後の、<br>2回目の形でも入る？</h1>
<ul><li>白い丸が1回目に入った所</li>{q2}</ul>
<img src="q2.png" alt="1回目の後にもう一段進んでから2回目の形が出た例が2つ">
{buttons("質問2 下がり直した後の2回目: 入る", "質問2 下がり直した後の2回目: 入らない")}
</section>
<footer>絵は、入る時に見えていた所まで<br>観測専用 / READY通知不可 / 売買未使用</footer>
</main>
<script>
document.querySelectorAll('section').forEach(function(s){{
  var msg=s.querySelector('.msg'),box=s.querySelector('.answer');
  function byHand(t){{box.style.display='block';box.value=t;box.focus();box.select();box.setSelectionRange(0,t.length);
    var ok=false;try{{ok=document.execCommand('copy')}}catch(e){{}}
    msg.textContent=ok?'コピーしました: '+t:'下の字を長押しでコピーしてください';}}
  s.querySelectorAll('button').forEach(function(b){{b.addEventListener('click',function(){{
    var t=b.getAttribute('data-a');
    if(navigator.clipboard&&navigator.clipboard.writeText){{
      navigator.clipboard.writeText(t).then(function(){{box.style.display='none';msg.textContent='コピーしました: '+t}},function(){{byHand(t)}});
    }}else byHand(t);
  }});}});
}});
</script>
</body>
</html>
''', encoding="utf-8")
print(OUT)
