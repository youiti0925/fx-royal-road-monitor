"""所有者のページ docs/research/round28/index.html と 作った本人の目の記録 eye_check.csv。python page28.py"""
import base64
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "round28"
PAGE = HERE.parents[2] / "docs/research/round28/index.html"
# 作った本人の目(入る所の絵を元の大きさで全部開いた)。番号: (判定, ひと言)
EYE = {1: ("まとも", ""), 2: ("あやしい", "線が短く、斜めの箱にも見える"), 3: ("まとも", ""), 4: ("あやしい", "ひげが大きく荒い。2点ずつ"),
       5: ("あやしい", "急な動きの後の横ばい"), 6: ("まとも", ""), 7: ("まとも", ""), 8: ("まとも", ""), 9: ("あやしい", "下げが急で大きい。小さい旗ではない"),
       10: ("あやしい", "上の線が急なひげから"), 11: ("あやしい", "くさびより斜めの箱に近い"), 12: ("あやしい", "幅が大きい"),
       13: ("あやしい", "下の線が近い2点だけ"), 14: ("あやしい", "底の横ばいに見える"), 15: ("あやしい", "下の線が急"), 16: ("あやしい", "荒くて抜けた足が大きい"),
       17: ("あやしい", "上の線が短い"), 18: ("あやしい", "下の線が小さい2点。斜めの線1本に見える"), 19: ("おかしい", "抜けてから時間がたって入っている"),
       20: ("おかしい", "抜けてから時間がたって入っている"), 21: ("あやしい", "抜けの少し後"), 22: ("あやしい", "抜けの少し後"), 23: ("まとも", ""),
       24: ("おかしい", "抜けてから18本後。線はもう古い"), 25: ("まとも", ""), 26: ("まとも", ""), 27: ("あやしい", "2回の下げに線を当てただけに見える"),
       28: ("まとも", ""), 29: ("まとも", ""), 30: ("あやしい", "下の線が小さい2点"), 31: ("まとも", "")}


def img(f, alt):
    return f'<img src="data:image/webp;base64,{base64.b64encode((OUT / "pictures" / f).read_bytes()).decode()}" alt="{alt}">'


def main():
    p = pd.read_csv(OUT / "pictures.csv", encoding="utf-8-sig")
    assert set(p.number) == set(EYE)
    p["eye"] = [EYE[n][0] for n in p.number]
    p["eye_note"] = [EYE[n][1] for n in p.number]
    p[["number", "version", "shape", "side", "japan", "order", "eye", "eye_note"]].to_csv(OUT / "eye_check.csv", index=False, encoding="utf-8-sig")
    c = pd.read_csv(OUT / "counts.csv", encoding="utf-8-sig").set_index("set")
    v = lambda k, col: c.loc[k, col]
    good = int((p.eye == "まとも").sum())
    n = p.eye.value_counts()
    row = lambda name, a, b, s: (f"<tr><td>{name}</td><td>{int(v(a, 'scenes'))}</td><td>+{int(v(b, 'scenes'))}</td>"
                                 f"<td>{int(v(s, 'scenes'))}</td><td>{v(a, 'per_month'):.2f} → {v(s, 'per_month'):.2f}</td></tr>")
    body = ["<p class=top>観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</p>",
            "<h1>旗・三角・くさびを入れた(28回目)</h1>",
            "<p>ドル円、2022年1月〜2025年6月。</p>",
            "<table><tr><th></th><th>今まで</th><th>増えた</th><th>合計</th><th>月に何回</th></tr>",
            row("大きい波", "big: 今まで", "big: 足した分", "big: 合計"),
            row("小さい波", "small: 今まで", "small: 足した分", "small: 合計"),
            row("全部の手法", "全部: 今まで", "全部: 形で増えた分", "全部: 合計"), "</table>",
            f"<p>ただし、増えた {len(p)} 場面のうち、作った私が見て<b>まとも {good}</b>、あやしい {int(n.get('あやしい', 0))}、おかしい {int(n.get('おかしい', 0))}。</p>",
            f"<p>まともだけ足すと、全部の手法で月 {v('全部: 今まで', 'per_month'):.2f} → 約 {(v('全部: 今まで', 'scenes') + good) / 42:.2f}。</p>",
            "<p>勝ち負けは見ていません。形の数え方の数字は、ほとんど AI が仮に決めた物です。あなたはまだ見ていません。</p>",
            "<p>絵は3枚ずつ。大きい流れ → 一段細かい足 → 入る所。紫の線を抜けたら入る。赤が損切り、緑が利確。</p>",
            "<p><b>番号ごとに ○ か × をください。</b>「自分ならこの線を引く」なら ○。</p>"]
    for ver, title in (("big", "大きい波(4時間足の波)"), ("small", "小さい波(1時間足の波)")):
        body.append(f"<h2>{title}</h2>")
        for r in p[p.version == ver].itertuples():
            d = pd.Timestamp(r.japan)
            note = f"({r.eye_note})" if isinstance(r.eye_note, str) and r.eye_note else ""
            body.append(f"<section><h3>{r.number}番 {d.year}年{d.month}月{d.day}日 {'買い' if r.side == 'long' else '売り'}</h3>"
                        f"<p>損切り {r.stop_pips:.0f}pips、利確 {r.target_pips:.0f}pips。私の見方: {r.eye}{note}</p>"
                        + img(r.entry_picture, f"{r.number}番 入る所") + img(r.big_picture, f"{r.number}番 大きい図")
                        + img(r.mid_picture, f"{r.number}番 中くらいの図") + "</section>")
    html = ('<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>旗・三角・くさび 28回目</title><style>body{font-family:sans-serif;margin:0 auto;max-width:640px;padding:8px;background:#f4f4f4;color:#111}'
            'img{width:100%;height:auto;display:block;margin:6px 0;background:#fff}section{margin:22px 0}.top{font-size:13px;border:2px solid #c00;padding:4px}'
            'table{border-collapse:collapse;width:100%;background:#fff}td,th{border:1px solid #bbb;padding:4px;text-align:center;font-size:13px}'
            'h1{font-size:20px}h2{font-size:18px}h3{font-size:16px;margin:4px 0}</style></head><body>' + "\n".join(body) + "</body></html>")
    PAGE.write_text(html, encoding="utf-8")
    print("page MB", round(PAGE.stat().st_size / 1e6, 2), "images", html.count("<img"), p.eye.value_counts().to_dict(),
          p.groupby(["version", "eye"]).size().to_dict(), p.groupby(["shape", "eye"]).size().to_dict())


if __name__ == "__main__":
    main()
