"""ページを作る(絵は中に埋め込む)。  python page39.py"""
import base64
import html
import sys
sys.dont_write_bytecode = True
import pandas as pd
import lib39

OUT = lib39.OUT
PAGE = lib39.REPO / "docs/research/round39/index.html"
rd = lambda n: pd.read_csv(OUT / n, encoding="utf-8-sig")
steps, sells, out, size, pics = rd("steps.csv"), rd("sells.csv"), rd("outside_zone.csv"), rd("wave_size.csv"), rd("pictures.csv")
PAIRS = [("S1", "1時間足の波→5分足"), ("S6", "1時間足の波→15分足"), ("S4", "1時間足の波→1分足"), ("S2", "30分足の波→5分足"), ("S3", "15分足の波→1分足")]
MERGED = "5分と15分(36回目と同じまとめ方)"


def table(head, rows):
    h = "".join(f"<th>{x}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows)
    return f"<div class=sc><table><tr>{h}</tr>{b}</table></div>"


def best(band):
    step = "3 +始まりは250本まで" if band == "z38" else "3厳 +始まりは250本まで"
    r1, r2 = [], []
    for _, n in PAIRS:
        a = steps[(steps.pair == n) & (steps.step == step)].iloc[0]
        s = sells[(sells.pair == n) & (sells.band == band)].iloc[0]
        r1.append([n, int(a.scenes), int(a.independent), f"{a.indep_per_month:.2f}", int(a.zero_months), int(a.buy), int(a.sell), int(s.independent)])
        r2.append([n, int(a.breaks), int(a.returns), f"{a.wave_med_yen:.1f}円", f"{a.stop_med:.0f}", f"{a.target_med:.0f}", f"{a.spread_of_stop_med_pct:.1f}%", int(a.three_of_three)])
    return (table(["組", "場面", "別の機会", "月に(機会)", "0回の月<br>(42のうち)", "買い", "売り", "売りだけの<br>機会"], r1)
            + table(["組", "抜け", "戻り", "波の高さ<br>(真ん中)", "損切り<br>pips", "利確<br>pips", "売値と買値の差<br>(損切りに対して)", "根拠3つ<br>そろい"], r2))


def step_table(n):
    d = steps[steps.pair == n]
    names = {"0": "前の作りのまま", "1": "形も帯の中", "2": "利確を直近の線に", "3": "波の始まりを広げない"}
    rows = [[names[s[0]] + ("(50〜62%)" if "厳" in s else ""), int(a), int(b), f"{c:.2f}"] for s, a, b, c in zip(d.step, d.scenes, d.independent, d.indep_per_month)]
    return table(["直した順", "場面", "機会", "月に"], rows)


def outside():
    rows = []
    d = out[(out.band == "z38") & (out.source == "36回目のまま")]
    d = pd.concat([d, out[(out.band == "z38") & (out.source == "250本まで") & out.pair.isin(["30分足の波→5分足", "15分足の波→1分足"])]])
    for r in d[d.pair != MERGED].itertuples(index=False):
        r = r._asdict() if hasattr(r, "_asdict") else r
        v = list(r.values())
        rows.append([v[0], v[3], v[4]] + v[6:12])
    return table(["組", "全部", "帯の中", "外 5pipsまで", "5〜10", "10〜20", "20〜40", "40〜80", "80より上"], rows)


def pictures():
    parts = []
    for key, n in PAIRS:
        p = pics[pics.pair == key].sort_values("number")
        total = int(p.total_in_pair.iloc[0])
        note = f"全部 {total} 枚" if total == len(p) else f"{total} 件からくじで {len(p)} 枚"
        body = []
        for r in p.itertuples():
            t = pd.Timestamp(r.decision_utc) + pd.Timedelta(hours=9)
            src = "data:image/webp;base64," + base64.b64encode((OUT / "pictures" / r.picture).read_bytes()).decode()
            body.append(f"<figure><figcaption><b>{r.number}番</b> {t:%Y-%m-%d %H:%M}(日本時間) {'買い' if r.side == 'long' else '売り'}</figcaption>"
                        f"<img loading=lazy src='{src}' width=450 height=1350 alt='{html.escape(n)} {r.number}番'></figure>")
        parts.append(f"<details><summary>{n}({note})</summary>{''.join(body)}</details>")
    return "".join(parts)


size_rows = []
for r in size[(size.source == "250本まで") & (size.pair != MERGED)].itertuples():
    size_rows.append([r.pair, f"{r.yen_min:.1f}", f"{r.yen_med:.1f}", f"{r.yen_max:.1f}", f"{r.hours_med / 24:.0f}日"])

page = f"""<!doctype html><html lang=ja><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>小さい版の直し</title><style>
body{{margin:0;padding:10px;font-family:system-ui,sans-serif;line-height:1.55;color:#111;background:#fff;max-width:640px;margin:auto}}
.top{{background:#111;color:#fff;padding:8px;font-weight:bold;font-size:14px}}
h2{{font-size:17px;margin:20px 0 6px}} p,li{{font-size:14px}}
.sc{{overflow-x:auto;margin:6px 0}} table{{border-collapse:collapse;font-size:12px;width:100%}}
th,td{{border:1px solid #bbb;padding:3px 4px;text-align:right}} td:first-child,th:first-child{{text-align:left}}
summary{{font-size:15px;font-weight:bold;padding:10px 4px;border-bottom:1px solid #bbb}}
figure{{margin:14px 0 26px}} figcaption{{font-size:13px}} img{{width:100%;height:auto;border:1px solid #999}}
</style></head><body>
<div class=top>観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>
<h2>直したこと</h2>
<ul>
<li>形も黄色の帯の中にある場面だけにした。</li>
<li>利確は、一番近い「まだ抜けていない1時間足の山(谷)」にした。</li>
<li>波の始まりは、250本より昔にさかのぼらない。</li>
<li>小さくするため、30分足の波と15分足の波も別に作った(資料に無い組です)。</li>
</ul>
<p>ドル円の42か月(2022年1月〜2025年6月)。「機会」は、同じ押しや4時間以内を1回と数えた数です。</p>
<h2>数(帯 38〜62%)</h2>{best("z38")}
<h2>数(帯 50〜62%・厳しい方)</h2>{best("z50")}
<h2>直した順の数</h2>{''.join(f"<p><b>{n}</b></p>{step_table(n)}" for _, n in PAIRS)}
<h2>形が帯の外だった距離(帯 38〜62%)</h2>
<p>どこまで外でも入るかは、まだ決まっていません。上の数は「外は入れない」で数えています。</p>{outside()}
<h2>波の大きさ(円)</h2>{table(["組", "一番小さい", "真ん中", "一番大きい", "長さ(真ん中・土日込み)"], size_rows)}
<h2>絵</h2>
<p>上から ①波 ②形 ③入る所。黄色が帯。緑が利確、赤が損切り。緑の矢印は「利確はもっと先」です。判断した時より後は描いていません。</p>
{pictures()}
</body></html>"""
PAGE.parent.mkdir(parents=True, exist_ok=True)
PAGE.write_text(page, encoding="utf-8")
print(PAGE, round(PAGE.stat().st_size / 1e6, 2), "MB", page.count("<img"))
