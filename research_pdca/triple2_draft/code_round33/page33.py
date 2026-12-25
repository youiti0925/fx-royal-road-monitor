"""round33 のページ(docs/research/round33/index.html。絵を中に埋め込む)。成績は計算しない。"""
import base64

import lib33 as B
from lib33 import pd

PAGE = B.REPO / "docs/research/round33/index.html"
TAG = "観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません"
CSS = ("body{margin:0 auto;max-width:600px;padding:8px;font-family:sans-serif;background:#eee;color:#111;line-height:1.6}"
       ".tag{background:#111;color:#fff;padding:8px;font-weight:bold;text-align:center;font-size:14px}"
       "section{background:#fff;margin:16px 0;padding:10px}h1{font-size:22px;margin:4px 0}h2{font-size:20px;margin:4px 0}"
       "table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid #ddd;padding:5px 3px;text-align:left;font-size:15px}"
       "td.n,th.n{text-align:right;white-space:nowrap}p,li{font-size:15px;margin:4px 0}.why{color:#a40000}"
       "img{width:100%;height:auto;aspect-ratio:1/1;display:block;margin:8px 0;border:1px solid #ccc}")
STEP = {"0": "前の版", "1": "大きい波の端を直した", "3a": "抜けは上の足と同じ向きの時だけ", "3b": "横の線は4つの条件を全部満たす物だけ",
        "3c": "反対のサインが1つでもあれば入らない", "3d": "上の足と下の足が同じ向きの時だけ", "3e": "指標(移動平均など)の票では通さない",
        "4": "戻り2回までは外さず点にする"}

if __name__ == "__main__":
    e = pd.read_csv(B.OUT / "entries.csv", encoding="utf-8-sig")
    steps = pd.read_csv(B.OUT / "steps.csv", encoding="utf-8-sig", dtype={"step": str})
    g = pd.read_csv(B.OUT / "readings.csv", encoding="utf-8-sig")
    g = g[g.base.str.startswith("端の直しだけ")]
    pick = lambda **kw: g[(g.sell == kw.get("sell", "買いと同じ")) & (g.target == kw.get("target", "波の端")) &
                          (g.zone == kw.get("zone", "38.2-78.6")) & (g.line == kw.get("line", "3点"))].iloc[0]
    cnt = lambda r: f"{r.scenes}場面・{r.entries}回"
    srows = "".join(f"<tr><td>{STEP[r.step.split()[0]]}</td><td class=n>{r.scenes}場面</td><td class=n>{r.entries}回</td></tr>" for r in steps.itertuples())
    rrows = "".join(f"<tr><td>{n}</td><td class=n>{cnt(r)}</td></tr>" for n, r in (
        ("下の絵の元(端を直しただけ)", pick()),
        ("売りは4時間足も下向きの時だけ", pick(sell="4時間足に合わせる")),
        ("利確を手前の山や谷にする", pick(target="手前の山谷")),
        ("戻りは50〜61.8%だけ", pick(zone="50-61.8")),
        ("三角などの線を、前に言われた引き方にする", pick(line="所有者の線"))))
    head = f"""<div class="tag">{TAG}</div>
<section><h1>資料の決まりを言葉どおり全部守ると、3年半で0回です</h1>
<p>ドル円、2022年1月〜2025年6月。勝ち負けは見ていません。</p>
<table><tr><th>決まりを1つずつ足す</th><th class=n>場面</th><th class=n>入る回数</th></tr>{srows}</table></section>
<section><h2>読み方を変えた時(端を直しただけの版)</h2><table>{rrows}</table>
<p>どの読み方でも、言葉どおり全部守る版は0回です。</p></section>
<section><h2>聞きたいこと</h2><ol>
<li>0回では使えません。上の表のどの決まりを「外さず、点にする」にしますか。</li>
<li>三角などの線は「3点以上」と、前に言われた「20本以上離れて、両端のほかに2回タッチ」の、どちらですか。</li>
<li>横ばいの箱の抜けも数えますか。資料に名前が無いので、今は数えていません。</li>
<li>19番の大きい波は、前に「違う」と言われた波です。どこが違いますか。</li></ol></section>
<section><h2>下の絵について</h2><p>端を直しただけの版の22回と、途中で入れ替わった1回の、全部で{len(e)}回です。選んでいません。
どれも、言葉どおり全部の版では外れます。赤い字が外れる理由です。</p></section>"""
    secs = []
    for r in e.itertuples():
        day = pd.Timestamp(r.time) + pd.Timedelta("9h")
        word = "買い" if r.side == "long" else "売り"
        near = lambda v: f"{v:.3f}" if v == v else "無し"
        notes = [f"手前の4時間足の 山 {near(r.near_high)} / 谷 {near(r.near_low)}",
                 f"売値と買値の差 {r.spread_pips:.1f}銭(損切り幅の{r.spread_pct_of_stop:.1f}%)",
                 f"押し・戻りの端から入るまで {r.wait_bars}本(15分足)"]
        if isinstance(r.hole_wave, str) or isinstance(r.hole_shape, str):
            notes.append("大きい波の途中に、値段の記録が抜けた期間があります")
        if r.kind == "S" and not r.in_owner and str(r.steps).startswith("1"):
            notes.append("前に言われた線の引き方だと、この回は入りません")
        if not str(r.steps).startswith("1"):
            notes.append("横の線の条件を足した時にだけ出る回です")
        imgs = "".join(f'<img loading="lazy" alt="{a}" src="data:image/webp;base64,{base64.b64encode((B.OUT / "pictures" / f"e{r.entry_no:02d}_{k}.webp").read_bytes()).decode()}">'
                       for a, k in (("大きい波", "wave"), ("形と線", "shape"), ("入る所", "entry")))
        secs.append(f'<section class="e"><h2>{r.entry_no}番　{day.year}/{day.month}/{day.day} {day:%H:%M}　{word}</h2>'
                    f'<p class="why">外れる理由: {r.fails}</p>{imgs}<p>' + "<br>".join(notes) + "</p></section>")
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    PAGE.write_text('<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
                    f"<title>大きい波の絵(直し後)</title><style>{CSS}</style></head><body>\n" + head + "\n" + "\n".join(secs) + "\n</body></html>\n", encoding="utf-8")
    print("page MB", round(PAGE.stat().st_size / 1e6, 2), "entries", len(secs))
