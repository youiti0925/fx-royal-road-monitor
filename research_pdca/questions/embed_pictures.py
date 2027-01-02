# -*- coding: utf-8 -*-
"""make_charts.py の図を、所有者への質問ページに入れる。成績は計算しない。
使い方: python3 embed_pictures.py   (何度実行しても同じ結果。前に入れた図は入れ直す)
- docs/research/owner_questions.html : 各選択肢のボタンのすぐ下に、その選択肢の図(データURI)を入れる
- docs/research/owner_questions.md   : 各質問の選択肢の下に、図のファイル名を書く
図は 64 色の PNG に減らして入れる(ファイルを 6MB より小さくするため。絵は落とさない)。"""
import base64, glob, io, os, re
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DOC = os.path.join(ROOT, "docs", "research")
IMG = os.path.join(DOC, "owner_questions_img")
HTML = os.path.join(DOC, "owner_questions.html")
MD = os.path.join(DOC, "owner_questions.md")

# 質問ごとの、図についての一言(ページに文字で出す)
NOTE = {
    "Q1": "同じチャートに、A・B・C の引き方を1つずつ描きました。",
    "Q2": "同じチャートです。赤い矢印が、帯から外れている幅です。",
    "Q3": "上が日足、下が4時間足です。A・B・C で変わるのは、その後の扱いだけです。",
    "Q4": "フラッグとトライアングルの例です。A なら数えない、B なら数える、の違いだけです。ウェッジの図はありません。",
    "Q5": "A と C の図は、抜けた足までしか描いていません。B の図だけ、戻って反発した足まで描いています。",
    "Q6": "同じチャートに、損切りの線を1つずつ描きました。入る所は仮です(Q5 で決まります)。",
    "Q7": "同じチャートに、2つの目標を描きました。赤い線が、その選択肢で選ぶ方です。損切りは Q6 が決まるまで描いていません。",
}
COMMON = ("図は、選択肢の意味を見せるための例です。成績や勝ち負けは計算していません。判断の時点より先の足は描いていません。"
          "図の下の「仮の決め方」は図を描くためだけのもので、ルールではありません。図をタップすると大きくなります。"
          "D(チャートの例を見て決める)の図はありません。")
ALT = {"1": "場面1", "2": "場面2"}

CSS = """
.pics{display:grid;gap:6px;margin:0 0 6px}
.pic{display:block;width:100%;padding:0;border:1px solid var(--line);border-radius:8px;overflow:hidden;background:#fff}
.pic img{display:block;width:100%;height:auto}
.picnote{font-size:13px;color:var(--sub);margin:8px 0 0}
#zoom{position:fixed;inset:0;z-index:20;background:rgba(0,0,0,.85);overflow:auto;-webkit-overflow-scrolling:touch}
#zoom[hidden]{display:none}
#zoom img{display:block;width:780px;max-width:none;height:auto;background:#fff}
#zoomx{position:fixed;top:8px;right:8px;z-index:21;padding:10px 14px;font-weight:700}
"""
ZOOM = ('<div id=zoom hidden><button type=button id=zoomx>閉じる</button><img alt=""></div>')
JS = """
<script>
(function(){
var z=document.getElementById("zoom"),zi=z.querySelector("img");
function shut(){z.hidden=true;zi.removeAttribute("src");}
document.addEventListener("click",function(ev){
  var p=ev.target.closest&&ev.target.closest(".pic");
  if(p){var i=p.querySelector("img");zi.src=i.src;zi.alt=i.alt;z.hidden=false;z.scrollTop=0;z.scrollLeft=0;return;}
  if(!z.hidden&&ev.target.closest("#zoom"))shut();
});
document.addEventListener("keydown",function(ev){if(ev.key==="Escape"&&!z.hidden)shut();});
})();
</script>"""
B, E = "<!--PICS-->", "<!--/PICS-->"


def data_uri(path):
    im = Image.open(path).convert("RGB")
    im = im.quantize(64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode(), im.size


def files():
    out = {}
    for p in sorted(glob.glob(os.path.join(IMG, "q*_s*_*.png"))):
        q, s, l = re.match(r"q(\d+)_s(\d+)_([A-D])\.png", os.path.basename(p)).groups()
        out.setdefault("Q" + q, {}).setdefault(l, []).append((s, p))
    return out


def html(pics):
    h = open(HTML, encoding="utf-8").read()
    h = re.sub(re.escape(B) + ".*?" + re.escape(E), "", h, flags=re.S)  # 前に入れた分を外す
    n = 0
    for q, by in pics.items():
        for l, lst in by.items():
            m = re.search(r'<button type=button class=ch data-q="%s" data-l="%s".*?</button>' % (q, l), h, flags=re.S)
            label = re.search(r"<span>(.*?)</span>", m.group(0), flags=re.S).group(1)
            block = B + "<div class=pics>"
            for s, p in lst:
                uri, (w, hh) = data_uri(p)
                block += ('<button type=button class=pic aria-label="%s %s %s の図を大きくする">'
                          '<img loading=lazy decoding=async width=%d height=%d alt="%s %s「%s」の図(%s)" src="%s"></button>'
                          % (q, l, ALT[s], w, hh, q, l, label, ALT[s], uri))
                n += 1
            block += "</div>" + E
            h = h[:m.end()] + block + h[m.end():]
        m = re.search(r'<div class=chs><button type=button class=ch data-q="%s"' % q, h)
        note = B + "<p class=picnote>%s%s</p>" % (NOTE[q], COMMON) + E
        h = h[:m.start()] + note + h[m.start():]
    h = h.replace("</style>", B + CSS + E + "</style>", 1)
    h = h.replace("<script>", B + ZOOM + JS + E + "<script>", 1) if ZOOM not in h else h
    open(HTML, "w", encoding="utf-8").write(h)
    return n, len(h.encode())


def md(pics):
    t = open(MD, encoding="utf-8").read()
    t = re.sub(r"\n図\(選択肢ごと.*?\n(?=\n### |\n## )", "\n", t, flags=re.S)
    for q, by in pics.items():
        m = re.search(r"### %s\. .*?(?=\n### |\n## )" % q, t, flags=re.S)
        lines = ["", "図(選択肢ごと。フォルダ `docs/research/owner_questions_img/`。成績は出していない。図の「仮の決め方」はルールではない):", ""]
        for l, lst in by.items():
            lines.append("- %s: %s" % (l, " / ".join("`%s`" % os.path.basename(p) for _, p in lst)))
        lines.append("- 一言: " + NOTE[q])
        sec = m.group(0).rstrip("\n") + "\n" + "\n".join(lines) + "\n"
        t = t[:m.start()] + sec + t[m.end():]
    open(MD, "w", encoding="utf-8").write(t)


if __name__ == "__main__":
    pics = files()
    n, size = html(pics)
    md(pics)
    print("pictures", n, "html bytes", size)
