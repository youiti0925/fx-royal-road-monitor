"""数え上げ、絵、切り落とし確認、ページ。入った後は調べない。
使い方: python3 run.py counts / pics / trunc 0 4 / trunc 4 8 / page
"""
import base64, hashlib, io, json, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import core as C

FP = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FP)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FP).get_name()

ALL_A, ALL_B = ("A1", "A2", "A3", "A4"), ("B1", "B2", "B3")
PIC = {"A": ALL_A, "B": ("B1", "B3")}   # B は全部入りが 1 場面だけなので、絵は B2 を外した物
SETS = {"A": [("直し無し(1回目)", ()), ("A1だけ", ("A1",)), ("A2だけ", ("A2",)), ("A3だけ", ("A3",)),
              ("A4だけ", ("A4",)), ("A 全部", ALL_A)],
        "B": [("直し無し(1回目)", ()), ("B1だけ", ("B1",)), ("B2だけ", ("B2",)), ("B3だけ", ("B3",)),
              ("B1+B3(絵はこれ)", ("B1", "B3")), ("B 全部", ALL_B)]}
MONTHS = pd.period_range("2022-01", "2025-06", freq="M").astype(str)


def jst(t):
    return C.to_utc(t).tz_convert("Asia/Tokyo")


def scenes(raw):
    d = C.prepare(raw)
    return d, {"A": C.find_a(d["A"]), "B": C.find_b(d["B"])}


def select(kind, rows, on):
    return (C.select_a if kind == "A" else C.select_b)(rows, on)


def stats(kind, name, s, drop):
    n = len(s)
    mon = pd.Series([r["time"].strftime("%Y-%m") for r in s], dtype=str).value_counts().reindex(MONTHS, fill_value=0)
    med = lambda v: round(float(np.median(v)), 1) if len(v) else None
    pct = lambda v: round(100 * float(np.mean(v))) if len(v) else None
    hours = np.bincount([r["utc"].hour for r in s], minlength=24).tolist()
    out = dict(kind=kind, name=name, n=n, month_median=float(mon.median()), month_min=int(mon.min()),
               month_max=int(mon.max()), zero_months=int((mon == 0).sum()),
               buy=sum(r["side"] == 1 for r in s), sell=sum(r["side"] == -1 for r in s),
               years={y: sum(r["time"].year == y for r in s) for y in (2022, 2023, 2024, 2025)},
               stop=med([r["sd"] for r in s]), target=med([r["td"] for r in s]),
               ratio=med([r["td"] / r["sd"] for r in s]),
               stop_lt5=pct([r["sd"] < 5 for r in s]), stop_lt10=pct([r["sd"] < 10 for r in s]),
               target_lt_stop=sum(r["td"] < r["sd"] for r in s),
               lowest3h=pct([r["lowest3h"] for r in s]), big=sum(r["big"] for r in s),
               hours=hours, drop=drop)
    if kind == "A":
        out["below_prev_dip"] = sum(r["below_prev_dip"] for r in s)
        out["below_h1"] = sum(r["below_h1"] for r in s)
        out["h1_not_alive"] = sum(not r["alive_h1"] for r in s)
        out["h4_opposite"] = sum(not r["h4_ok"] for r in s)
    else:
        out["nth"] = {k: sum((min(r["nth"], 3) == v) for r in s) for k, v in (("1", 1), ("2", 2), ("3+", 3), ("?", 0))}
        out["narrow"] = sum(not r["wide"] for r in s)
        out["h4_opposite"] = sum(not r["h4_ok"] for r in s)
    return out


def md(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def tables(res):
    """(見出し, 表の頭, 行) の一覧。md とページで同じ物を使う。"""
    out = []
    for kind, word in (("A", "A 底から戻る所(流れに沿う)"), ("B", "B 平均の線まで戻る所")):
        v = [r for r in res if r["kind"] == kind]
        out.append((f"{word}: 回数", ["版", "場面", "月の真ん中(最少〜最多)", "0回の月", "買い", "売り", "2022", "2023", "2024", "2025(6月まで)"],
                    [[r["name"], r["n"], f"{r['month_median']:g}({r['month_min']}〜{r['month_max']})", r["zero_months"],
                      r["buy"], r["sell"]] + [r["years"][y] for y in (2022, 2023, 2024, 2025)] for r in v]))
        out.append((f"{word}: 幅(銭。真ん中の値)", ["版", "損切りまで", "利確まで", "利確÷損切り", "損切り5銭未満", "損切り10銭未満",
                    "利確の方が近い(場面)", "戻りの端が3時間で一番先(下げ中の目安)", "直前3本に大きな足(場面)"],
                    [[r["name"], r["stop"], r["target"], r["ratio"], f"{r['stop_lt5']}%", f"{r['stop_lt10']}%",
                      r["target_lt_stop"], f"{r['lowest3h']}%", r["big"]] for r in v]))
    a = [r for r in res if r["kind"] == "A"]
    out.append(("A: 中身の点検と外した数", ["版", "前の底より安い底で買い(売りは逆)", "1時間の直近の谷を割った底(参考)",
                "4時間が逆", "利確がもう後ろ", "2倍未満で外した", "うち1.5〜2倍", "A1で外した", "A2で外した", "A4で外した"],
                [[r["name"], r["below_prev_dip"], r["below_h1"], r["h4_opposite"]] +
                 [r["drop"][k] for k in ("passed", "ratio", "ratio_15_20", "a1", "a2", "a4")] for r in a]))
    b = [r for r in res if r["kind"] == "B"]
    out.append(("B: 中身の点検と外した数", ["版", "1回目", "2回目", "3回目以上", "数えられない(傾きが逆など)", "損切りが狭い(残り)",
                "4時間が逆(残り)", "B1で外した(2回目/3回目以上/不明)", "B2で外した", "B3で外した"],
                [[r["name"]] + [r["nth"][k] for k in ("1", "2", "3+", "?")] + [r["narrow"], r["h4_opposite"],
                 f"{r['drop']['b1_second']}/{r['drop']['b1_third']}/{r['drop']['b1_none']}", r["drop"]["b2"], r["drop"]["b3"]]
                 for r in b]))
    out.append(("時刻ごとの回数(世界標準時。日本時間は+9)", ["版"] + [f"{h}時" for h in range(24)],
                [[r["name"] if r["name"] != "直し無し(1回目)" else r["kind"] + " " + r["name"]] + r["hours"] for r in res]))
    return out


# ---------- 絵 ----------
def candles(ax, w, lw):
    o, h, l, c = (w[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    j = np.arange(len(w))
    ax.vlines(j, l, h, color="#999999", lw=0.8)
    ax.vlines(j, np.minimum(o, c), np.maximum(o, c) + 1e-4, color=np.where(c >= o, "#b5b5b5", "#555555"), lw=lw)
    ax.set_xticks([])
    ax.spines[["top", "right"]].set_visible(False)


def picture(kind, x, h1, r, number):
    """x は決めた足で終わる表、h1 は (決めた時までに閉じた 1時間足, 直近の山, 直近の谷)。"""
    assert len(x) == r["i"] + 1 and x.index[-1] + pd.Timedelta("5min") == r["time"], "picture must end at the decision bar"
    hx, state = h1
    assert hx.index[-1] + pd.Timedelta("1h") <= r["time"], "1h bar after the decision"
    i, up = r["i"], r["side"] == 1
    fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(9, 12.6), dpi=85, gridspec_kw=dict(height_ratios=[1, 1, 1.25]))
    hs, ls = state
    first = max(min([len(hx) - 120] + list(hs) + list(ls)) - 3, 0)
    w = hx.iloc[first:]
    candles(a1, w, max(1.2, min(4, 420 / len(w))))
    for idx, col, color, mark, word in ((hs, "High", "#d35400", "v", "山"), (ls, "Low", "#1f5fd0", "^", "谷")):
        pts = [(k - first, hx[col].iat[k]) for k in idx]
        a1.plot(*zip(*pts), color=color, lw=1.6, ls="--")
        a1.plot(*zip(*pts), mark, color=color, ms=11, ls="none", label=f"直近2つの{word}")
    a1.legend(fontsize=11, loc="best", frameon=False)
    a1.set_title("① 1時間足(閉じた足だけ)。点線 = 流れを見た山と谷", fontsize=13, loc="left")

    def close_view(ax, n, lw):
        a = i + 1 - n if i + 1 > n else 0
        w = x.iloc[a:]
        candles(ax, w, lw)
        if kind == "B":
            ax.plot(range(len(w)), w.ma.to_numpy(), color="#1f4fd1", lw=2.4)
        return a, len(w)

    wide = 288
    if kind == "A":
        wide = max(wide, i - min(r["swing_i"], r["prev_low_i"] or r["swing_i"]) + 12)
        wide = min(wide, 600)
    a, n = close_view(a2, wide, max(0.8, min(3, 560 / wide)))
    if kind == "A":
        for k, val, word in ((r["prev_low_i"], None, "前の谷"), (r["low_i"], None, "今回の底" if up else "今回の天井"),
                             (r["swing_i"], None, "波の山" if up else "波の谷")):
            if k is None or k < a:
                continue
            top = word == ("波の山" if up else "波の谷")
            y = x.High.iat[k] if (top == up) else x.Low.iat[k]
            if word == "前の谷" and not up:
                word = "前の山"
            a2.plot(k - a, y, "o", ms=10, mfc="none", mec="#000000", mew=1.8)
            a2.annotate(word, (k - a, y), xytext=(0, 9 if (top == up) else -9), textcoords="offset points",
                        ha="center", va="bottom" if (top == up) else "top", fontsize=11)
    a2.hlines(r["target"], 0, n - 1, color="#158a3a", lw=1.2, ls="--")
    a2.set_title(f"② 5分足を広く(約{n * 5 / 60:.0f}時間)。緑の点線 = 利確", fontsize=13, loc="left")
    a2.margins(y=0.1)

    a, n = close_view(a3, 60, 6)
    right = n + 13
    for val, color, word in ((r["target"], "#158a3a", f"利確 {r['target']:.3f}(+{r['td']:.0f}銭)"),
                             (r["stop"], "#c62828", f"損切り {r['stop']:.3f}(-{r['sd']:.0f}銭)")):
        a3.hlines(val, n - 22, right, color=color, lw=2.2)
        over = (val == r["target"]) == up          # 文字は線の外側、左の端に置く
        a3.text(n - 22, val, word, color=color, fontsize=12, ha="left", va="bottom" if over else "top",
                bbox=dict(fc="white", ec="none", alpha=0.8, pad=1))
    a3.annotate("", (n - 0.2, r["entry"]), (n + 4, r["entry"]), arrowprops=dict(arrowstyle="-|>", color="black", lw=2.4,
                mutation_scale=22))
    a3.text(n + 4.4, r["entry"], f"{'買い' if up else '売り'} {r['entry']:.3f}", fontsize=12, va="center")
    a3.set_xlim(-1, right + 1)
    a3.margins(y=0.1)
    a3.set_title("③ 5分足を近くで(5時間)。右の端が決めた足。この後は描いていません", fontsize=13, loc="left")
    fig.suptitle(f"{kind}-{number}  ドル円  {jst(r['time']):%Y-%m-%d %H:%M}(日本時間)に決定  "
                 f"{'買い' if up else '売り'}  利確は損切りの{r['td'] / r['sd']:.1f}倍"
                 + ("  ※直前に大きな足" if r["big"] else ""), fontsize=14)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", metadata={"Software": None})
    plt.close(fig)
    return buf.getvalue()


def h1_cut(d, r):
    """決めた時までに閉じた 1時間足と、その時点の山と谷。"""
    h1 = d["h1"]
    p = int(h1.at(np.datetime64(r["time"])))
    return h1.x.iloc[:p + 1].copy(), h1.state[p]


def draw(kind, d, r, number):
    x = d[kind]["x"]
    return picture(kind, x.iloc[:r["i"] + 1], h1_cut(d[kind], r), r, number)


def chosen(kind, rows):
    s, _ = select(kind, rows, PIC[kind])
    k = max(len(s) // 12, 1)
    return s, k, s[::k][:12]


def main():
    step = sys.argv[1]
    if step == "page":
        return page()
    if step == "md":
        return notes()
    raw = C.load_raw()
    d, rows = scenes(raw)
    if step == "counts":
        res = [stats(k, name, *select(k, rows[k], on)) for k in "AB" for name, on in SETS[k]]
        assert res[0]["n"] == 1952 and res[6]["n"] == 93, (res[0]["n"], res[6]["n"])   # 1回目と同じになること
        (C.BUILD / "counts.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=lambda o: o.item()))
        for k in "AB":
            s, _ = select(k, rows[k], ALL_A if k == "A" else ALL_B)
            cols = ["time", "utc", "side", "entry", "stop", "target", "sd", "td", "lowest3h", "big"]
            t = pd.DataFrame([{c: r[c] for c in cols} for r in s])
            t["decided_jst"] = [jst(r["time"]) for r in s]
            t.to_csv(C.BUILD / f"scenes_{k}_all.csv", index=False, float_format="%.4f")
        for title, head, body in tables(res):
            print("\n## " + title + "\n" + md(head, body))
    elif step == "pics":
        for k in "AB":
            s, every, pick = chosen(k, rows[k])
            junkd = scenes_junk = None
            for n, r in enumerate(pick, 1):
                png = draw(k, d, r, n)
                # 後の 5分足をでたらめにしても同じ絵になること
                x = d[k]["x"].copy()
                x.iloc[r["i"] + 1:] = 999.0
                assert picture(k, x.iloc[:r["i"] + 1], h1_cut(d[k], r), r, n) == png
                (C.BUILD / "pics" / f"{k}{n:02d}.png").write_bytes(png)
            print(k, "total", len(s), "every", every, "pictures", len(pick))
        for n, r in enumerate(select("B", rows["B"], ALL_B)[0][:3], 1):
            (C.BUILD / "pics" / f"Ball{n:02d}.png").write_bytes(draw("B", d, r, f"全部{n}"))
            print("B all", r["time"])
    elif step == "trunc":
        lo, hi = int(sys.argv[2]), int(sys.argv[3])
        test = []
        for k in "AB":
            _, _, pick = chosen(k, rows[k])
            test += [(k, q + 1, pick[q]) for q in (1, 4, 7, 10)]
        for k, n, r in test[lo:hi]:
            cut = raw[raw.index < C.to_utc(r["time"]).tz_localize(None)]
            d2, rows2 = scenes(cut)
            on = PIC[k]
            full = [q for q in select(k, rows[k], on)[0] if q["time"] <= r["time"]]
            short = select(k, rows2[k], on)[0]
            key = lambda q: (str(q["time"]), q["side"], q["i"], round(float(q["entry"]), 5),
                             round(float(q["stop"]), 5), round(float(q["target"]), 5), q["lowest3h"], q["big"])
            same_list = [key(q) for q in full] == [key(q) for q in short]
            same_pic = draw(k, d2, short[-1], n) == (C.BUILD / "pics" / f"{k}{n:02d}.png").read_bytes()
            last = d2[k]["x"].index[-1] + pd.Timedelta("5min")
            print(json.dumps(dict(pic=f"{k}{n:02d}", time=str(r["time"]), scenes=len(full), same_list=same_list,
                                  same_pic=same_pic, ends_at_decision=bool(last == r["time"]),
                                  minutes_removed=int(len(raw) - len(cut)))), flush=True)


def img(name):
    b = base64.b64encode((C.BUILD / "pics" / name).read_bytes()).decode()
    return f'<img alt="{name}" src="data:image/png;base64,{b}">'


def table(head, body):
    h = "".join(f"<th>{c}</th>" for c in head)
    t = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body)
    return f"<div class=w><table><tr>{h}</tr>{t}</table></div>"


def page():
    res = json.loads((C.BUILD / "counts.json").read_text())
    for r in res:
        r["years"] = {int(k): v for k, v in r["years"].items()}
    by = {(r["kind"], r["name"]): r for r in res}
    a0, a1 = by["A", "直し無し(1回目)"], by["A", "A 全部"]
    b0, b1, bp = by["B", "直し無し(1回目)"], by["B", "B 全部"], by["B", "B1+B3(絵はこれ)"]
    eye = (C.BUILD / "eye.md").read_text() if (C.BUILD / "eye.md").exists() else ""
    eye_rows = [ln.strip("| ").split("|") for ln in eye.splitlines() if ln.startswith("|") and "---" not in ln]
    tabs = "".join(f"<h3>{t}</h3>" + table(h, b) for t, h, b in tables(res))
    css = ("body{font-family:sans-serif;max-width:820px;margin:auto;padding:10px;line-height:1.7}"
           "img{width:100%;height:auto;border:1px solid #ddd;margin:8px 0}table{border-collapse:collapse;font-size:13px;white-space:nowrap}"
           "td,th{border:1px solid #bbb;padding:3px 6px}.w{overflow-x:auto}"
           ".top{background:#fff3cd;border:2px solid #c99700;padding:10px;font-weight:bold}")
    html = f"""<!doctype html><html lang=ja><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>周期の 2 案 2回目</title><style>{css}</style>
<div class=top>観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>
<p><b>MSA の意味は調べて決めた物で、所有者は未確認</b></p>
<h2>周期の 2 案を直した 2 回目(ドル円 2022年1月〜2025年6月)</h2>
<p><b>A: {a0['n']}回 → {a1['n']}回</b>(月の真ん中 {a1['month_median']:g}回)。<br>
<b>B: {b0['n']}回 → 直しを全部入れると {b1['n']}回</b>。「損切りを広く」を外すと {bp['n']}回。</p>
<h3>直した所</h3>
<ul>
<li>A1 流れがまだ生きている時だけ(5分足の底が、前の谷より上。1時間足は1回目から入っていた)</li>
<li>A2 4時間足が逆の向きの時は入らない</li>
<li>A3 損切りを底の少し外へ、利確は今の波の一番先。利確が損切りの2倍未満は入らない</li>
<li>A4 同じ底で1回、同じ向きは2時間に1回まで</li>
<li>B1 平均の線の向きが変わってから、最初の戻りだけ</li>
<li>B2 損切りが、5分足1本の平均の値幅より狭い時は入らない</li>
<li>B3 4時間足が逆の向きの時は入らない</li>
</ul>
<p>ニュースの予定表は無いので、ニュースの時間は避けていません。直前3本に大きな足があった場面は数えるだけで、外していません。</p>
<h2>数</h2>{tabs}
{"<h2>絵を見た結果(AI 1人の目。成績ではありません)</h2>" + table(eye_rows[0], eye_rows[1:]) if eye_rows else ""}
<h2>絵の見方</h2>
<p>上: 1時間足(流れを見た山と谷)。中: 5分足を広く。下: 近く。黒い矢印=入る値段、赤=損切り、緑=利確。右端が決めた足で、その後は描いていません。銭 = 0.01円。</p>
<h2>A の絵(直し全部。古い順に一定の間隔で 12枚。選んでいません)</h2>
{''.join(img(f"A{n:02d}.png") for n in range(1, 13))}
<h2>B の絵: 直しを全部入れて残った場面</h2>
{''.join(img(p.name) for p in sorted((C.BUILD / "pics").glob("Ball*.png")))}
<h2>B の絵(B1 と B3 だけ。損切りの幅の直しは<b>入っていません</b>。一定の間隔で 12枚)</h2>
{''.join(img(f"B{n:02d}.png") for n in range(1, 13))}
</html>"""
    out = C.ROOT / "docs/research/msa/round2.html"
    out.write_text(html, encoding="utf-8")
    print("bytes", out.stat().st_size, "img", html.count("<img "))


NOTES = """# 周期・MSA の 2 案、2回目の数え上げ(観測専用。成績は計算していません)

ドル円 2022-01-01〜2025-06-30、FXCM の 1 分足(買値と売値の中値)。5分足で決める。距離は銭(0.01円)。
決めた足より後の足は使っていない。勝ち負け・損切りや利確への到達は見ていない。MSA の意味は調べて決めた物で、所有者は未確認。

## 数字の札(資料 / 所有者 / 調べて決めた / AIの仮定)
「資料」= 所有者の資料(research_pdca/materials/CORE.csv)。「調べて決めた」= 公開ページの文。

| 数字・決まり | 値 | 札 | 根拠・注 |
|---|---|---|---|
| 流れに逆らわない | 上の足の向き | 所有者 | 「トレンドの逆にならなければね」 |
| 利確÷損切り(A3、B) | 2.0 未満は入らない | 資料 | CORE.csv K56「below 2.0 there is no trade」 |
| 利確は実際の形の所(A3) | 今の波の一番先 | 資料 | CORE.csv K57(近くの主な抵抗・支持か値幅)。下の区切り方は AIの仮定 |
| 「今の波」の区切り | 直近の確定した 1時間の谷(売りは山)から決めた足まで。直近の5分の山より近くはしない | AIの仮定 | |
| 1.5〜2 の数え | 1.5 | AIの仮定 | 報告用だけ |
| 損切りの外側の幅(A3) | 0.5 × ATR | AIの仮定 | 作業の指示の値。資料の文は無い |
| 損切り(直し無し A) | 底の 0.001 円外 | 調べて決めた / 幅は AIの仮定 | TradingView ARm00iF4 |
| ATR | 14本の単純平均 | AIの仮定 | |
| 5分の波の大きさ | 左右 16 本 | AIの仮定 | |
| 1時間・4時間の山谷 | 左右 3 本 | AIの仮定 | |
| 向き | 直近2つの山も谷も切り上げ=上 | AIの仮定 | 4時間の「逆」は山も谷も逆向きの時だけ |
| A1「前の谷」 | 今の波の山より前の、直近の確定した5分の谷 | AIの仮定 | 1時間の谷の切り上げは1回目から条件に入っていた |
| A4 | 同じ底で1回、同じ向き2時間に1回 | AIの仮定 | 作業の指示の値 |
| 5分の平均(B) | 15本 | 調べて決めた | fx-works.jp/syuhou/6432。単純平均は AIの仮定 |
| B の向き | 1時間と4時間の15本平均が同じ向き | 調べて決めた(本数は AIの仮定) | |
| B の3条件 | 利確15銭以上・損切り20銭以内・2倍以上 | 調べて決めた(2倍は資料 K56 とも同じ) | |
| B の離れた・待つ | ATR×1.0、3本 | AIの仮定 | |
| B の利確・損切り | 離れた後の一番先 / 平均の線 | 調べて決めた(区切り方は AIの仮定) | |
| B1 | 5分の15本平均の向きが変わってから1回目の戻り | 調べて決めた(「一度目」)/ 数え方は AIの仮定 | 戻り=ATR×1.0離れた後に線に触れる |
| B2 | 損切り 1.0 × ATR 以上 | AIの仮定 | 作業の指示の値 |
| B3 | 4時間の山谷が逆でない | AIの仮定 | |
| 大きな足の印 | 直前3本(決めた足は含まない)に値幅 > 3 × ATR | AIの仮定 | 外していない。ニュースの予定表は使っていない |
| 下げ中の目安 | 戻りの端が直近36本(3時間)で一番先 | AIの仮定 | |
| 時刻 | データを UTC とみなし、1日の区切りは NY17時 | AIの仮定 | |
| 絵 | 古い順に k 番目ごとに 12 枚 | AIの仮定 | A は36ごと、B は3ごと |

「場面」などの回数・真ん中の値は、上の決まりで数えた結果(札なし)。
"""


def notes():
    res = json.loads((C.BUILD / "counts.json").read_text())
    for r in res:
        r["years"] = {int(k): v for k, v in r["years"].items()}
    t = "".join(f"\n## {a}\n{md(h, b)}\n" for a, h, b in tables(res))
    tr = (C.BUILD / "truncation.jsonl").read_text()
    (C.BUILD / "counts.md").write_text(NOTES + t + "\n## 切り落とし確認(決めた時より後の1分足を消して作り直し)\n```\n" + tr + "```\n"
                                       + "\n## 絵を見た結果(AI 1人の目)\n" + (C.BUILD / "eye.md").read_text())


if __name__ == "__main__":
    main()
