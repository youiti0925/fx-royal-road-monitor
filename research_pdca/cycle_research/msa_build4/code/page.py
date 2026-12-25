"""作った本人の目の判定(eye.csv)と round4.html を作る。成績は無い。"""
import base64, json, sys
sys.dont_write_bytecode = True
import pandas as pd
import core as C

E = {  # 番号: (見立て, 理由)
 1: ("まとも", "下げの流れ。戻りの後に谷を割った"), 2: ("あやしい", "朝の薄い時間。向き直りが小さい"),
 3: ("あやしい", "上下の幅の中。流れが弱い"), 5: ("あやしい", "大発表の急落の後。大きな足1本で割った"),
 6: ("おかしい", "1時間足は横ばい。流れが無い"), 7: ("まとも", "上げの流れ。底で長く止まって抜けた"),
 8: ("あやしい", "底が足数本だけ"), 9: ("おかしい", "行ったり来たりの中。強い戻しの直後に売り"),
 11: ("あやしい", "向き直りが足数本。損切り10pips"), 12: ("まとも", "下げの流れ。戻りの上で止まって割った"),
 13: ("あやしい", "流れはあるが、戻りが急で向き直りが短い"), 14: ("おかしい", "大きく上下する横ばい"),
 15: ("あやしい", "急落の後の横ばい。週末の終わり近く"), 16: ("おかしい", "1時間足は横ばい"),
 17: ("あやしい", "3日前とほぼ同じ値段"), 18: ("あやしい", "急な下げの後、小さい底だけ"),
 19: ("まとも", "はっきりした下げ。戻って割った"), 20: ("あやしい", "3日ではほぼ横ばい。向き直りが短い"),
 21: ("あやしい", "5分足が行ったり来たり"), 22: ("あやしい", "向き直りが足数本だけ"),
 23: ("あやしい", "戻りが強すぎる。向き直りが短い"), 24: ("まとも", "下げの流れ。戻って割った"),
 25: ("おかしい", "横ばい。強い上げの直後に足1本で売り"), 26: ("あやしい", "向き直りが短い"),
 27: ("おかしい", "急落の途中で買い。まだ下げている"), 28: ("あやしい", "底が小さい。下げ止まりが弱い"),
 29: ("まとも", "下げの流れ。上で止まって割った"), 31: ("あやしい", "向き直りが短い"), 32: ("まとも", "下げの流れ。戻って割った")}
OTHER = {4: "あやしい", 10: "まとも", 30: "まとも"}   # 前に別の点検役が見た
ADDED_288 = {1, 3, 4, 5, 8, 10, 12, 13, 15, 19, 28, 29, 30, 31, 32}   # split.py の from288 と C31・C32
ORDER = ["まとも", "あやしい", "おかしい"]


def tally(name, ns, src):
    c = [sum(src[n] == v for n in ns) for v in ORDER]
    return [name, len(ns)] + c + [f"{round(100 * c[0] / len(ns))}%"]


def table(head, body):
    h = "".join(f"<th>{c}</th>" for c in head)
    t = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body)
    return f"<div class=w><table><tr>{h}</tr>{t}</table></div>"


def main():
    V = {n: v[0] for n, v in E.items()}
    eye = [tally("前に誰も見ていない場面(全部)", list(V), V),
           tally("うち「288本」で増えた分", [n for n in V if n in ADDED_288], V),
           tally("うち「3日の条件をゆるめて」増えた分", [n for n in V if n not in ADDED_288], V),
           tally("参考:前に別の目で見た3枚", list(OTHER), OTHER)]
    pd.DataFrame([dict(pic=n, mine=v[0], reason=v[1], judged_before="") for n, v in E.items()]
                 + [dict(pic=n, mine="", reason="", judged_before=v) for n, v in OTHER.items()]
                 ).sort_values("pic").to_csv(C.BUILD / "eye.csv", index=False, encoding="utf-8-sig")
    K = json.loads((C.BUILD / "counts.json").read_text())
    s = pd.read_csv(C.BUILD / "scenes.csv", encoding="utf-8-sig")
    row = lambda name, x: [name, x["n"], x["per_month"], x["zero"], x["sd"], x["td"], x["rr"]]
    head = ["版", "回数", "月平均", "0回の月", "損切りpips", "利確pips", "利確÷損切り"]
    chosen = next(x for x in K["loose"] if x["name"].startswith("3日でATR1本分 → 0本分"))
    vers = [row(x["name"], x) for x in K["ref"]] + [row("288本に替える", K["ext"][1]), row("(参考)144本", K["ext"][0]),
            row("(参考)576本", K["ext"][2]), row("今回の版:288本 + 3日は少しでも進めば可", chosen)]
    label = {"ext": "AIの仮定(点検役の案)", "rr2": "資料(K56)"}
    loss = [[x["name"], label.get(x["key"], "AIの仮定"), x["n"], f"+{x['plus']}"] for x in sorted(K["loss"], key=lambda x: -x["plus"])]
    loose = [[x["name"], x["n"], f"{x['plus']:+d}"] for x in K["loose"]]
    pics = ""
    for f in sorted((C.BUILD / "pics").glob("*.png"), key=lambda f: int(f.stem[1:])):
        n = int(f.stem[1:])
        note = f"{E[n][0]}:{E[n][1]}" if n in E else f"前に別の目で「{OTHER[n]}」"
        extra = "(288本の版の残り)" if n > 30 else ""
        pics += (f"<h3>{n}番 {note}{extra}</h3><img loading=lazy alt='{n}番' src='data:image/png;base64,"
                 f"{base64.b64encode(f.read_bytes()).decode()}'>")
    tr = [json.loads(x) for x in (C.BUILD / "truncation.jsonl").read_text().splitlines()]
    ok = sum(t["same_list"] and t["same_pic"] and t["ends_at_decision"] for t in tr)
    css = ("body{font-family:sans-serif;max-width:820px;margin:auto;padding:10px;line-height:1.7}"
           "img{width:100%;height:auto;border:1px solid #ddd}table{border-collapse:collapse;font-size:13px}"
           "td,th{border:1px solid #bbb;padding:3px 6px}.w{overflow-x:auto}"
           ".top{background:#111;color:#fff;padding:10px;font-weight:bold;text-align:center}")
    html = f"""<!doctype html><html lang=ja><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>MSA 4回目</title><style>{css}</style>
<div class=top>観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>
<p><b>MSA の意味は調べて決めた物で、所有者は未確認</b></p>
<p><b>回数は 22回 → {chosen['n']}回(月 {chosen['per_month']}回)に増えました。でも中身は悪くなりました。この版はおすすめしません。</b><br>
新しく見た29枚のうち、まとも {eye[0][2]}、あやしい {eye[0][3]}、おかしい {eye[0][4]}(作った本人の目)。</p>
<p>ドル円、2022年1月〜2025年6月。1pips = 0.01円。版は回数で選びました。勝ち負けは見ていません。</p>
<h2>版ごとの回数</h2>{table(head, vers)}
<h2>絵の見立て</h2>{table(["組", "枚", "まとも", "あやしい", "おかしい", "まともの割合"], eye)}
<p>「288本」の案は、前に見た場面を使って作りました。だから前に見ていない場面の数を分けています。</p>
<h2>条件を1つずつ外した数(288本の版 31回から)</h2>{table(["外した条件", "印", "回数", "増える数"], loss)}
<p>「利確は損切りの2倍以上」は外しません。数は参考です。</p>
<h2>AIの仮定の数字をゆるめた数(1つずつ)</h2>{table(["変えた所", "回数", "31回との差"], loose)}
<p>確かめ:後の値段を消して作り直し、{ok}/{len(tr)}枚が同じ。全部の絵は、決めた足より後をでたらめな値にしても同じ。</p>
<h2>絵(今回の版で新しい55回のうち、古い順に等間隔で30枚 + 2枚)</h2>{pics}</html>"""
    out = C.ROOT / "docs/research/msa/round4.html"
    out.write_text(html, encoding="utf-8")
    print(eye, "bytes", out.stat().st_size, "img", html.count("<img "), "trunc", ok, len(tr))


if __name__ == "__main__":
    main()
