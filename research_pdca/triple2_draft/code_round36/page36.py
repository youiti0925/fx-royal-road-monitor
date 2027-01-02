"""ページを作る(絵は中に埋め込む)。  python page36.py"""
import base64
import html
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "round36"
PAGE = ROOT.parents[1] / "docs/research/round36/index.html"
rd = lambda n: pd.read_csv(OUT / n, encoding="utf-8-sig")
t, pics, eye, m5, m1 = rd("table.csv"), rd("pictures.csv"), rd("eye_check.csv"), rd("scenes_main_m5_4hsame.csv"), rd("scenes_main_m1_4hsame.csv")

ZN = {"z38": "38〜62%", "z50": "50〜62%", "z786": "38〜79%"}


def table(version, entry):
    d = t[(t.version == version) & (t.entry == entry) & (t.upper != "問わない")]
    out = ["<div class=sc><table><tr><th>4時間足・戻り幅</th><th>件数</th><th>別の機会</th><th>月に</th><th>0回の月<br>(42のうち)</th><th>大きい足も<br>条件にした件数</th></tr>"]
    for up, un in (("4時間足も同じ向き", "同じ向き"), ("4時間足が逆でない", "逆でない")):
        for z in ("z38", "z50", "z786"):
            a = d[(d.upper == up) & (d.zone == z) & (d.stage == "必須の後")].iloc[0]
            b = d[(d.upper == up) & (d.zone == z) & (d.stage == "必須+大きい確認の足(K42)")].iloc[0]
            out.append(f"<tr{' class=base' if z == 'z38' else ''}><td>{un}・{ZN[z]}</td><td><b>{a.scenes}</b></td><td>{a.independent}</td>"
                       f"<td>{a.per_month:.2f}</td><td>{int(a.zero_months)}</td><td>{b.scenes}</td></tr>")
    return "".join(out) + "</table></div>"


def detail(version, entry):
    d = t[(t.version == version) & (t.entry == entry) & (t.stage == "必須の後") & (t.zone == "z38")]
    out = ["<div class=sc><table><tr><th>4時間足</th><th>買い</th><th>売り</th><th>抜け</th><th>戻り</th><th>損切り<br>真ん中</th><th>利確<br>真ん中</th><th>1年に</th></tr>"]
    for a in d.itertuples():
        out.append(f"<tr><td>{a.upper.replace('4時間足', '').lstrip('もが')}</td><td>{int(a.buy)}</td><td>{int(a.sell)}</td><td>{int(a.breaks)}</td>"
                   f"<td>{int(a.returns)}</td><td>{a.stop_med}</td><td>{a.target_med}</td><td>{a.per_year}</td></tr>")
    return "".join(out) + "</table></div>"


def before(version, entry):
    return int(t[(t.version == version) & (t.entry == entry) & (t.upper == "問わない")].scenes.iloc[0])


MAIN, LEG = "主: 底からの上げ全部", "別: 最後の上げだけ"


def shallow(d):
    return int((((d.wave_end - d.entry) / (d.wave_end - d.wave_start)) < 0.382).sum())


def figs(s, scenes):
    e = eye[eye.set == s].set_index("picture")
    out = []
    for judge in ("まとも", "あやしい", "おかしい"):
        names = [p for p in pics[pics.set == s].picture if e.judge[p] == judge]
        if not names:
            continue
        out.append(f"<details{' open' if judge == 'まとも' and s == 'a' else ''}><summary>{judge} {len(names)}枚</summary>")
        for p in names:
            r = pics[pics.picture == p].iloc[0]
            b64 = base64.b64encode((OUT / "pictures" / p).read_bytes()).decode()
            cap = f"{int(r.n)}番 {str(r.decision_utc)[:10]} {'買い' if r.side == 'long' else '売り'} ／ {judge}: {html.escape(e.reason[p])}"
            out.append(f"<figure><figcaption>{cap}</figcaption><img loading=lazy width=600 height=1800 alt='{cap}' src='data:image/webp;base64,{b64}'></figure>")
        out.append("</details>")
    return "".join(out)


def count(s):
    c = eye[eye.set == s].judge.value_counts()
    return f"まとも <b>{c.get('まとも', 0)}</b>／あやしい <b>{c.get('あやしい', 0)}</b>／おかしい <b>{c.get('おかしい', 0)}</b>"


body = f"""<!doctype html><html lang=ja><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>小さい版の直し(36回目)</title><style>
body{{margin:0;font:16px/1.6 system-ui,sans-serif;color:#111;background:#fff}}
.top{{background:#111;color:#fff;padding:8px 12px;font-size:13px;font-weight:700}}
main{{max-width:640px;margin:0 auto;padding:12px}}
h1{{font-size:20px}}h2{{font-size:18px;margin-top:28px;border-bottom:2px solid #111}}h3{{font-size:16px}}
.sc{{overflow-x:auto}}table{{border-collapse:collapse;font-size:13px;width:100%}}
th,td{{border:1px solid #bbb;padding:3px 5px;text-align:right}}td:first-child{{text-align:left}}th{{background:#f2f2f2}}tr.base{{background:#fff8dc}}
img{{max-width:100%;height:auto;border:1px solid #999}}figure{{margin:12px 0 24px}}figcaption{{font-size:14px;font-weight:700}}
summary{{font-size:17px;font-weight:700;padding:10px 0;cursor:pointer}}
</style></head><body>
<div class=top>観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div><main>
<h1>小さい版: 波を「底からの上げ全部」に直した</h1>
<p>ドル円 2022年1月〜2025年6月(42か月)。4時間足が同じ向き・戻り幅38〜62%の時:</p>
<ul>
<li>5分・15分足で入る: <b>{len(m5)}件</b>(前回の形は27件)</li>
<li>1分足で入る: <b>{len(m1)}件</b>(前回の形は74件)</li>
<li>私の目: 5分・15分足の絵40枚は {count('a')}</li>
<li>私の目: 1分足の絵30枚は {count('b')}</li>
</ul>
<p>入ったら勝つか負けるかは、見ていません。</p>

<h2>直したこと</h2>
<ul>
<li>波は、底から端までの上げ全部(売りは天井からの下げ全部)。あなたの決めた通り。</li>
<li>「戻り」は、線から一度はっきり離れてから戻った時だけ。離れた幅の数字は資料に無いので、AIの仮定です。</li>
<li>同じ足の「抜け」と「戻り」は1回。</li>
<li>古い線を止める決まりは、資料に無いので入れていません(資料にあるのは「3回以上抜けた線は弱い」)。</li>
</ul>

<h2>主の版: 底からの上げ全部</h2>
<p>黄色の行が基本。「大きい足」は、抜けた向きの大きいローソク足。資料では条件ですが、掛けると大きく減ります。</p>
<h3>5分・15分足で入る</h3>{table(MAIN, "5分・15分足")}{detail(MAIN, "5分・15分足")}
<p>決まりを掛ける前は {before(MAIN, "5分・15分足")}件。</p>
<h3>1分足で入る</h3>{table(MAIN, "1分足")}{detail(MAIN, "1分足")}
<p>決まりを掛ける前は {before(MAIN, "1分足")}件。買値と売値の差を引いても、利確が損切りの2倍あるのは {int(m1.still_2x_after_spread.sum())}件({len(m1)}件のうち)。</p>

<h2>別の版: 最後の上げだけ(混ぜない)</h2>
<h3>5分・15分足で入る</h3>{table(LEG, "5分・15分足")}{detail(LEG, "5分・15分足")}
<h3>1分足で入る</h3>{table(LEG, "1分足")}{detail(LEG, "1分足")}

<h2>気になる所</h2>
<ul>
<li>入る値が、戻りの浅い所まで行っていることが多い: {len(m5)}件のうち{shallow(m5)}件、1分足は{len(m1)}件のうち{shallow(m1)}件が、38%より浅い位置で入る。帯は「一番深く戻った所」で見ているからです(AIの読み)。</li>
<li>波全体で見ると、大きな横ばいになっている場面があります。</li>
<li>同じ波の場面が何枚もあります。</li>
<li>損切りがとても小さい場面があります(1分足で5pips以下が{int((m1.stop_pips <= 5).sum())}件)。</li>
</ul>

<h2>まだAIの仮定のもの(主なもの)</h2>
<ul>
<li>1時間足の波の決め方は、4時間足で聞いた答えを持ってきた。</li>
<li>売りも買いと同じにした(売りは答えをもらっていない)。</li>
<li>始まりの底は250本さかのぼって探す。</li>
<li>「4時間足が逆でない」の行。資料は「同じ向き」。</li>
<li>戻り幅38%から(資料の本命は50〜62%。38%は枚数を3分の1にする場合)。</li>
</ul>

<h2>絵: 5分・15分足(42件から40枚、くじで選んだ)</h2>
<p>絵はどれも、入る時より後の足を描いていません。判定は作った本人(AI)の目だけです。</p>
{figs('a', m5)}
<h2>絵: 1分足(57件から30枚、くじで選んだ)</h2>
{figs('b', m1)}
</main></body></html>"""
PAGE.parent.mkdir(parents=True, exist_ok=True)
PAGE.write_text(body, encoding="utf-8")
print(PAGE, round(PAGE.stat().st_size / 1e6, 2), "MB", body.count("<img "), "images")
