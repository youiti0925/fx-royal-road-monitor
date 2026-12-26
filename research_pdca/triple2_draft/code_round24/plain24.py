"""round24 の絵と所有者のページ(round23 の絵の作り方のまま、通貨を切り替え)。どの絵も判断の足まで(plain17 の save が1分足と突き合わせる)。
PAIR=EURJPY python plain24.py draw     その通貨の絵(6場面)
PAIR=EURJPY python plain24.py verify   描き直して同じ絵か・判断の足より後の足が無いか
python plain24.py page                 ページ
"""
import sys
from types import SimpleNamespace
from pathlib import Path

sys.dont_write_bytecode = True
import pair as PR            # 先に読む
import entry22                  # この中で code_round17 などが読み込み先の先頭に入る
sys.path.insert(0, str(Path(__file__).resolve().parent))
import plain17                  # 通貨を切り替えられる写しを先に読む(元の物は胴の最小の高さが 0.001 で、円以外の足が太く描かれる)
assert Path(plain17.__file__).parent == Path(__file__).resolve().parent
import plain22 as R22
D, R21 = R22.D, R22.R21

import pandas as pd

PNG = PR.OUT / "pictures"
PAGE = D.REPO / "docs/research/round24/index.html"
SCR = Path(PR.SCRATCH)
DRAWN_PAIRS = PR.PAIRS[1:]          # ドル円は23回目で見せた
N_EACH = 6
VAR = {"C3": "C3", "C2": "C2_6"}


def plan(pair):
    s = pd.read_csv(PR.OUT / f"scenes_{pair}.csv", encoding="utf-8-sig")
    base = DRAWN_PAIRS.index(pair) * N_EACH
    for k, idx in enumerate(R21.every_kth(len(s), N_EACH)):
        yield base + k + 1, next(s.iloc[[idx]].itertuples())


def files_of(folder, pair, number):
    return [folder / f"{pair}_{number:02d}_{x}.webp" for x in D.KINDS]


def one(number, r, files):
    D.CHECKS.append(dict(pair=PR.PAIR, number=number, ladder=r.ladder, form=r.form, decision_utc=r.time))
    head = f"{number}番 {PR.JA[PR.PAIR]} {D.side_words(r)[0]}"
    R21.big_picture(head, r.ladder, r, files[0])
    R21.middle_picture(head, r.ladder, r, files[1])
    R22.entry_picture(head, r.ladder, R22.DRAW_V[VAR[r.form]], r, files[2])
    return D.CHECKS[-1]


def draw():
    PNG.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob(f"{PR.PAIR}_*.webp"):
        old.unlink()
    rows = []
    for number, r in plan(PR.PAIR):
        files = files_of(PNG, PR.PAIR, number)
        c = one(number, r, files)
        for k in D.KINDS:
            assert pd.Timestamp(c[k + "_last_minute_utc"]) < pd.Timestamp(r.time)
        rows.append(dict(**c, scene_in_pair=int(r.number), time_japan=D.jst(r.time).strftime("%Y-%m-%d %H:%M"), side=D.side_words(r)[0],
                         entry=r.entry, stop=r.stop, target=r.target, stop_pips=r.stop_pips, target_pips=r.target_pips,
                         zone_edge=r.zone_edge, **{x + "_picture": "pictures/" + f.name for x, f in zip(D.KINDS, files)}))
    pd.DataFrame(rows).to_csv(SCR / f"pictures24_{PR.PAIR}.csv", index=False, encoding="utf-8-sig")
    print(PR.PAIR, "scenes", len(rows), "pictures", len(rows) * 3)


def page():
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    pics = pd.concat([pd.read_csv(SCR / f"pictures24_{p}.csv", encoding="utf-8-sig") for p in DRAWN_PAIRS])
    out = pics.copy()
    out.insert(0, PR.LABEL, "")
    out.to_csv(PR.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    per = pd.read_csv(PR.OUT / "per_pair.csv", encoding="utf-8-sig")
    wk = pd.read_csv(PR.OUT / "weekly.csv", encoding="utf-8-sig")
    D.TAG = "観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません / 所有者に確認中"
    total = int(per.scenes.sum())
    rows = "".join(f"<tr><td>{r['name']}</td><td><b>{r.per_month:.1f}</b></td><td>{r.scenes}</td><td>{r.zero_months}</td></tr>"
                   for _, r in per.iterrows())
    rows += f"<tr><td>5つ合わせて</td><td><b>{total / 42:.1f}</b></td><td>{total}</td><td>0</td></tr>"
    body = (f"<h2>{PR.LABEL}</h2>"
            "<p>ドル円以外も見たら、入れる場面が何回になるかを数えました。2022年1月〜2025年6月。勝ち負けは見ていません。</p>"
            "<table><tr><th>通貨</th><th>月に何回</th><th>全部の回数</th><th>1回も無い月<br>(42か月中)</th></tr>" + rows + "</table>"
            f"<p>5つ合わせても、{len(wk)}週のうち{int((wk.all_pairs == 0).sum())}週は0回です(データが抜けている週も入ります)。</p>"
            "<p>下はドル円以外の絵です(各6場面)。絵は3枚: 大きい流れ → 一段細かい足 → 入る所。"
            "黄色が帯、赤が損切り、緑が利確。入ると決めた時より後の足は描いていません。</p>"
            "<p><b>聞きたいこと: ドル円以外の通貨も見ていいですか。</b><br>番号ごとに ○ か × ももらえると助かります。</p>")
    for p in DRAWN_PAIRS:
        body += f"<h2>{PR.JA[p]}</h2>"
        for r in pics[pics.pair == p].itertuples():
            files = [PR.OUT / getattr(r, x + "_picture") for x in D.KINDS]
            body += (f'<section><h3><b>{r.number}番</b> {PR.JA[p]} {D.day(SimpleNamespace(time=r.decision_utc))} <span>{r.side}</span></h3>'
                     f'<p>損切り {r.stop_pips:.0f}pips、利確 {r.target_pips:.0f}pips</p>'
                     + "".join(D.img(f, f"{r.number}番 {a}") for a, f in zip(D.ALTS, files)) + "</section>")
    html = D.html_page("ほかの通貨 24回目(確認中)", body,
                       "table{border-collapse:collapse;background:#fff;width:100%}td,th{border:1px solid #bbb;padding:4px;text-align:center;font-size:14px}")
    PAGE.write_text(html, encoding="utf-8")
    print("pictures", len(pics) * 3, "page MB", round(PAGE.stat().st_size / 1e6, 2))


def verify():
    tmp = SCR / "verify24"
    tmp.mkdir(parents=True, exist_ok=True)
    text = PAGE.read_text(encoding="utf-8")
    out = []
    for number, r in plan(PR.PAIR):
        files = files_of(tmp, PR.PAIR, number)
        c = one(number, r, files)
        for k, f in zip(D.KINDS, files):
            out.append(dict(picture=f.name, decision_utc=r.time, last_minute_utc=c[k + "_last_minute_utc"], candles=c[k + "_candles"],
                            bar_after_decision=pd.Timestamp(c[k + "_last_minute_utc"]) >= pd.Timestamp(r.time),
                            redraw_same=f.read_bytes() == (PNG / f.name).read_bytes(),
                            in_page=D.img(PNG / f.name, "x").split("src=")[1] in text))
    o = pd.DataFrame(out)
    o.to_csv(SCR / f"checkpic24_{PR.PAIR}.csv", index=False, encoding="utf-8-sig")
    print(PR.PAIR, len(o), "after", int(o.bar_after_decision.sum()), "same", int(o.redraw_same.sum()), "in_page", int(o.in_page.sum()))


if __name__ == "__main__":
    {"draw": draw, "verify": verify, "page": page}[sys.argv[1]]()
