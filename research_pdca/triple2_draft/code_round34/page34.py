"""ページと目の点検の表。  python page34.py"""
import base64, sys
from pathlib import Path
sys.dont_write_bytecode = True
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE.parent / "round34"
PAGE = REPO / "docs/research/round34/index.html"

# 作った人の目(全部の絵を原寸で開いて付けた)
EYE = {"a": {"おかしい": [5], "あやしい": [3, 6, 8, 11, 12, 15, 19, 21, 22, 25, 26]},
       "b": {"おかしい": [2, 13], "あやしい": [4, 6, 7, 8, 9, 10, 12, 15]}}
WHY = {("a", 5): "何日も前の線まで戻っている", ("a", 3): "抜けた直後で、戻ったと言いにくい", ("a", 6): "線は前にも越えていた",
       ("a", 8): "抜けた直後で、戻ったと言いにくい", ("a", 11): "大きい上げの後の小さい形", ("a", 12): "大きい上げの後の小さい形",
       ("a", 15): "線のまわりの小さい往復", ("a", 19): "三角の先の細い所で抜けが弱い", ("a", 21): "返した足が小さくひげが長い",
       ("a", 22): "値動きが荒く形に見えにくい", ("a", 25): "線は急な足で前にも越えていた", ("a", 26): "線は急な足で前にも越えていた",
       ("b", 2): "何日も前の線まで戻っている", ("b", 13): "損切り3pipsで小さすぎる", ("b", 4): "抜けた直後で、戻ったと言いにくい",
       ("b", 6): "抜けが小さい", ("b", 7): "戻りが線に届ききらない", ("b", 8): "戻りが線に届ききらない", ("b", 9): "値段の飛びがある所",
       ("b", 10): "抜けた直後で、戻ったと言いにくい", ("b", 12): "動きの止まった所の線", ("b", 15): "抜けた直後で、戻ったと言いにくい"}
pics = pd.read_csv(OUT / "pictures.csv", encoding="utf-8-sig")
eye = []
for r in pics.itertuples():
    v = next((k for k, ns in EYE[r.set].items() if r.n in ns), "まとも")
    eye.append(dict(picture=r.picture, decision_utc=r.decision_utc, side=r.side, etype=r.etype, verdict=v, reason=WHY.get((r.set, r.n), "")))
eye = pd.DataFrame(eye)
eye.to_csv(OUT / "eye_check.csv", index=False, encoding="utf-8-sig")
print(eye.groupby([eye.picture.str[0], "verdict"]).size().to_dict())
print(eye.groupby([eye.picture.str[0], "etype", "verdict"]).size().to_dict())


def cnt(s):
    d = eye[eye.picture.str[0] == s].verdict.value_counts()
    return d.get("まとも", 0), d.get("あやしい", 0), d.get("おかしい", 0)


st = {n: pd.read_csv(OUT / f"{n}.csv", encoding="utf-8-sig") for n in ("steps_main", "steps_m1", "steps_m30m5")}


def get(n, step, up="4時間足も同じ向き", tg="波の端"):
    d = st[n]
    return d[(d.step == step) & (d.upper == up) & (d.target == tg)].iloc[0]


ALL = "必須: 全部(線+戻り+損切り済みは消す) (次の足を待つ)"
table = ""
for label, n, step, up in (("前回の形(決まりを掛ける前)", "steps_main", "前: 抜けだけ(32回目の形)", "逆でない"),
                           ("決まりを全部(前回まで)", "steps_main", "必須: 抜けだけ・線は1時間足 (次の足を待つ)", "4時間足も同じ向き"),
                           ("+4時間足・15分足の線", "steps_main", "必須: 4時間足・15分足の線も足す (次の足を待つ)", "4時間足も同じ向き"),
                           ("+戻ってから入る(今回の版)", "steps_main", ALL, "4時間足も同じ向き"),
                           ("今回の版で、4時間足は逆でなければよい", "steps_main", ALL, "逆でない"),
                           ("別: 1分足で入る", "steps_m1", ALL, "4時間足も同じ向き"),
                           ("別: 30分足の波を5分足で入る", "steps_m30m5", ALL, "4時間足も同じ向き")):
    r = get(n, step, up)
    table += (f"<tr><td>{label}</td><td>{int(r.scenes)}</td><td>{r.per_month:.1f}</td><td>{int(r.zero_months)}</td>"
              f"<td>{r.stop_med:.0f}</td><td>{int(r.spread_over10pct)}</td></tr>")
a, b = cnt("a"), cnt("b")
body = (f"<p><b>今回の版は27回(42か月)。</b>月0.6回です。まだ少ないです。</p>"
        "<p>ドル円、2022年1月〜2025年6月。数えただけで、勝ったか負けたかは見ていません。</p>"
        "<table><tr><th></th><th>回数</th><th>月に</th><th>0回の月</th><th>損切りの真ん中(pips)</th><th>売値と買値の差が大きい回</th></tr>"
        + table + "</table><p>差が大きい回 = 差が損切りの10%を超える回。</p>"
        f"<p>作った私の目では、下のAは まとも{a[0]}・あやしい{a[1]}・おかしい{a[2]}。Bは まとも{b[0]}・あやしい{b[1]}・おかしい{b[2]}。"
        "あなたの目ではまだ見ていません。</p>"
        "<p>絵は3段です。① 大きい波 ② 形 ③ 入る所。番号ごとに ○ か × をください。</p>")
for s, title in (("a", "A. 今回の版の全部"), ("b", "B. 戻って入る形(決まりを掛ける前)から、くじで15")):
    sub = pics[pics.set == s]
    body += f"<h2>{title}({len(sub)})</h2>"
    for r in sub.itertuples():
        t = pd.Timestamp(r.decision_utc) + pd.Timedelta("9h")
        data = base64.b64encode((OUT / "pictures" / r.picture).read_bytes()).decode()
        kind = "戻って入る" if r.etype == "戻り" else "抜けて入る"
        body += (f'<section><p><b>{s.upper()}{r.n}番</b> {"買い" if r.side == "long" else "売り"}・{kind} {t:%Y-%m-%d %H:%M}</p>'
                 f'<img loading="lazy" alt="{s.upper()}{r.n}番" src="data:image/webp;base64,{data}"></section>')
css = ("body{margin:0 auto;max-width:640px;padding:8px;font-family:sans-serif;font-size:16px;line-height:1.6;background:#f2f2f2;color:#111}"
       ".tag{background:#111;color:#fff;padding:8px;font-weight:bold;text-align:center}section{background:#fff;margin:14px 0;padding:6px}"
       "img{width:100%;height:auto;aspect-ratio:1/3;display:block}table{border-collapse:collapse;width:100%;background:#fff;table-layout:fixed}"
       "td,th{border:1px solid #bbb;padding:3px;text-align:center;font-size:12px;overflow-wrap:anywhere}th:first-child{width:34%}td:first-child{text-align:left}h2{font-size:18px}p{margin:6px 4px}")
PAGE.parent.mkdir(parents=True, exist_ok=True)
PAGE.write_text('<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f"<title>小さい版 34回目</title><style>{css}</style></head><body>\n"
                '<div class="tag">観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>\n' + body + "\n</body></html>\n",
                encoding="utf-8")
print("page MB", round(PAGE.stat().st_size / 1e6, 2))
