"""3 回目の数え上げ、絵、切り落とし確認、ページ。入った後は調べない。
使い方: python3 run.py counts / pics / trunc 0 3 / trunc 3 6 / page"""
import base64, io, json, sys
sys.dont_write_bytecode = True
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
MONTHS = pd.period_range("2022-01", "2025-06", freq="M").astype(str)
N_PIC = 12
VARIANTS = [("3回目(本体)", ()), ("1時間足のダウを外す(3日で進んだかだけ)", ("h1_dow",)), ("4時間足の条件を外す", ("h4_ok",)),
            ("3日で進んだかを外す", ("prog",)), ("直近の谷の条件を外す", ("above_swing",)), ("損切り10pipsの条件を外す", ("stop10",)),
            ("利確2倍を外す", ("rr2",)), ("1回だけ・2時間に1回を外す", ("per",))]


def jst(t):
    return C.to_utc(t).tz_convert("Asia/Tokyo")


def scenes(raw):
    d = C.prepare(raw)
    return d, C.find(d)


def every_kth(n, k):
    return list(range(n)) if n <= k else [int((i + .5) * n / k) for i in range(k)]


def md(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def stats(name, s):
    n = len(s)
    mon = pd.Series([r["time"].strftime("%Y-%m") for r in s], dtype=str).value_counts().reindex(MONTHS, fill_value=0)
    med = lambda v: round(float(np.median(v)), 1) if len(v) else None
    return [name, n, round(n / 42, 2), f"{mon.median():g}({mon.min()}〜{mon.max()})", int((mon == 0).sum()),
            sum(r["side"] == 1 for r in s), sum(r["side"] == -1 for r in s)] + [
            sum(r["time"].year == y for r in s) for y in (2022, 2023, 2024, 2025)] + [
            med([r["sd"] for r in s]), med([r["td"] for r in s]), med([r["td"] / r["sd"] for r in s]),
            med([(r["i"] - r["low_i"]) * 5 for r in s])]


HEAD = ["版", "場面", "月平均", "月の真ん中(最少〜最多)", "0回の月", "買い", "売り", "2022", "2023", "2024", "25前半",
        "損切りpips", "利確pips", "利確÷損切り", "底から分"]


def candles(ax, w, lw):
    o, h, l, c = (w[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    j = np.arange(len(w))
    ax.vlines(j, l, h, color="#999999", lw=0.8)
    ax.vlines(j, np.minimum(o, c), np.maximum(o, c) + 1e-4, color=np.where(c >= o, "#c4c4c4", "#555555"), lw=lw)
    ax.set_xticks([])
    ax.spines[["top", "right"]].set_visible(False)


def mark(ax, x, y, word, above):
    ax.plot(x, y, "o", ms=10, mfc="none", mec="#000000", mew=1.8)
    ax.annotate(word, (x, y), xytext=(0, 9 if above else -9), textcoords="offset points", ha="center",
                va="bottom" if above else "top", fontsize=12, bbox=dict(fc="white", ec="none", alpha=0.75, pad=1))


def picture(x, hx, r, number):
    """x は決めた足で終わる5分足、hx は決めた時までに閉じた1時間足。"""
    assert len(x) == r["i"] + 1 and x.index[-1] + pd.Timedelta("5min") == r["time"], "picture must end at the decision bar"
    assert hx.index[-1] + pd.Timedelta("1h") <= r["time"], "1h bar after the decision"
    i, up, top, low, m = r["i"], r["side"] == 1, r["top_i"], r["low_i"], r["peak_i"]
    fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(9, 12.6), dpi=85, gridspec_kw=dict(height_ratios=[1, 1, 1.25]))
    w = hx.iloc[-140:]
    candles(a1, w, 2.8)
    n1 = len(w)
    a1.plot([n1 - 73, n1 - 1], [w.Close.iat[n1 - 73], w.Close.iat[-1]], color="#1457c8", lw=1.6, ls="--")
    mark(a1, n1 - 73, w.Close.iat[n1 - 73], "3日前", not up)
    mark(a1, n1 - 1, w.Close.iat[-1], "今", up)
    a1.set_title("① 1時間足(大きな流れ)", fontsize=13, loc="left")
    first = max(0, min(i - 287, top - 60))
    s = x.iloc[first:]
    candles(a2, s, max(0.8, min(3, 560 / len(s))))
    mark(a2, top - first, (x.High if up else x.Low).iat[top], "波の山" if up else "波の谷", up)
    mark(a2, low - first, (x.Low if up else x.High).iat[low], "押しの底" if up else "戻りの天井", not up)
    a2.hlines(r["target"], 0, len(s) - 1, color="#158a3a", lw=1.2, ls="--")
    a2.set_title("② 5分足(広く)。緑の点線 = 利確", fontsize=13, loc="left")
    a2.margins(y=0.1)
    first = max(0, min(i - 59, m - 8))
    s = x.iloc[first:]
    n = len(s)
    candles(a3, s, max(2, min(6, 360 / n)))
    mark(a3, m - first, (x.High if up else x.Low).iat[m], "小さい山" if up else "小さい谷", up)
    mark(a3, low - first, (x.Low if up else x.High).iat[low], "押しの底" if up else "戻りの天井", not up)
    a3.hlines(r["level"], m - first, n - 1, color="#7b1fa2", lw=1.8, ls="--")
    right = n + n * 0.55
    x0 = n + n * 0.2                        # 損切り・利確は右の空いた所に書く(丸や字に重ねない)
    for val, color, word in ((r["target"], "#158a3a", f"利確 {r['target']:.3f}(+{r['td']:.0f}pips)"),
                             (r["stop"], "#c62828", f"損切り {r['stop']:.3f}(-{r['sd']:.0f}pips)")):
        a3.hlines(val, x0, right, color=color, lw=2.2)
        over = (val == r["target"]) == up
        a3.annotate(word, (x0, val), xytext=(0, 5 if over else -5), textcoords="offset points", color=color, fontsize=12,
                    ha="left", va="bottom" if over else "top")
    a3.plot(n - 1, r["entry"], "o", color="black", ms=8)
    a3.text(n + 0.8, r["entry"], f"{'買い' if up else '売り'} {r['entry']:.3f}", fontsize=13, va="center")
    a3.set_xlim(-1, right + 1)
    a3.margins(y=0.1)
    a3.set_title("③ 入る所(5分足)。右の端が決めた足。この後は描いていません", fontsize=13, loc="left")
    fig.suptitle(f"{number}番  {jst(r['time']):%Y-%m-%d %H:%M}(日本時間)  {'買い' if up else '売り'}", fontsize=15)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", metadata={"Software": None})
    plt.close(fig)
    return buf.getvalue()


def draw(d, r, number):
    h1 = d["h1"]
    p = int(h1.at(np.datetime64(r["time"])))
    return picture(d["x"].iloc[:r["i"] + 1], h1.x.iloc[:p + 1], r, number)


def chosen(rows):
    s, _ = C.select(rows)
    idx = every_kth(len(s), N_PIC)
    return s, idx, [s[i] for i in idx]


def key(q):
    return (str(q["time"]), q["side"], q["i"], q["top_i"], q["low_i"], q["peak_i"], round(float(q["entry"]), 5),
            round(float(q["stop"]), 5), round(float(q["target"]), 5))


def main():
    step = sys.argv[1]
    if step == "page":
        return page()
    raw = C.load_raw()
    assert raw.index.min() >= pd.Timestamp("2022-01-01") and raw.index.max() < pd.Timestamp("2025-07-01")
    d, rows = scenes(raw)
    if step == "counts":
        s, drop = C.select(rows)
        res = dict(head=HEAD, table=[stats(name, C.select(rows, off)[0]) for name, off in VARIANTS],
                   shape=len(rows), drop=[[word, drop[k]] for k, word in C.STEPS],
                   months=[[y] + [sum(r["time"].strftime("%Y-%m") == f"{y}-{m:02d}" for r in s) if f"{y}-{m:02d}" in MONTHS else ""
                                  for m in range(1, 13)] for y in (2022, 2023, 2024, 2025)],
                   hours=np.bincount([jst(r["time"]).hour for r in s], minlength=24).tolist())
        (C.BUILD / "counts.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=lambda o: o.item()))
        t = pd.DataFrame(s)
        t["decided_jst"] = [jst(r["time"]) for r in s]
        t.to_csv(C.BUILD / "scenes.csv", index=False, float_format="%.4f", encoding="utf-8-sig")
        print(md(HEAD, res["table"]))
        print(len(rows), res["drop"], res["hours"])
    elif step == "pics":
        s, idx, pick = chosen(rows)
        for n, r in enumerate(pick, 1):
            png = draw(d, r, n)
            x = d["x"].copy()                  # 後の5分足をでたらめにしても同じ絵になること
            x.iloc[r["i"] + 1:] = 999.0
            assert draw(dict(d, x=x), r, n) == png
            (C.BUILD / "pics" / f"A{n:02d}.png").write_bytes(png)
        print("total", len(s), "pictures", len(pick), [i + 1 for i in idx])
    elif step == "trunc":
        s, idx, pick = chosen(rows)
        for q in [0, 2, 4, 6, 8, 11][int(sys.argv[2]):int(sys.argv[3])]:
            r, n = pick[q], q + 1
            cut = raw[raw.index < C.to_utc(r["time"]).tz_localize(None)]
            d2, rows2 = scenes(cut)
            full = [key(a) for a in s if a["time"] <= r["time"]]
            short = C.select(rows2)[0]
            last = [a for a in short if a["time"] == r["time"] and a["side"] == r["side"]]
            same_pic = bool(last) and draw(d2, last[0], n) == (C.BUILD / "pics" / f"A{n:02d}.png").read_bytes()
            o = dict(pic=f"A{n:02d}", time=str(r["time"]), scenes=len(full), same_list=full == [key(a) for a in short],
                     same_pic=same_pic, ends_at_decision=bool(d2["x"].index[-1] + pd.Timedelta("5min") == r["time"]),
                     minutes_removed=int(len(raw) - len(cut)))
            print(json.dumps(o), flush=True)


def table(head, body):
    h = "".join(f"<th>{c}</th>" for c in head)
    t = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body)
    return f"<div class=w><table><tr>{h}</tr>{t}</table></div>"


def page():
    res = json.loads((C.BUILD / "counts.json").read_text())
    s = pd.read_csv(C.BUILD / "scenes.csv", encoding="utf-8-sig")
    m = res["table"][0]
    css = ("body{font-family:sans-serif;max-width:820px;margin:auto;padding:10px;line-height:1.7}"
           "img{width:100%;height:auto;border:1px solid #ddd;margin:8px 0}table{border-collapse:collapse;font-size:13px;white-space:nowrap}"
           "td,th{border:1px solid #bbb;padding:3px 6px}.w{overflow-x:auto}"
           ".top{background:#111;color:#fff;padding:10px;font-weight:bold;text-align:center}")
    body = ""
    for n, i in enumerate(every_kth(len(s), N_PIC), 1):
        r = s.iloc[i]
        b = base64.b64encode((C.BUILD / "pics" / f"A{n:02d}.png").read_bytes()).decode()
        t = pd.Timestamp(r.decided_jst)
        body += (f"<h3>{n}番 {t:%Y年%-m月%-d日 %H:%M} {'買い' if r.side == 1 else '売り'}</h3>"
                 f'<img loading="lazy" alt="{n}番" src="data:image/png;base64,{b}">')
    eye = (C.BUILD / "eye.md").read_text(encoding="utf-8") if (C.BUILD / "eye.md").exists() else ""
    eye_rows = [ln.strip("| ").split("|") for ln in eye.splitlines() if ln.startswith("|") and "---" not in ln]
    html = f"""<!doctype html><html lang=ja><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>周期の案 3回目</title><style>{css}</style>
<div class=top>観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>
<p><b>MSA の意味は調べて決めた物で、所有者は未確認</b></p>
<p><b>42か月で {m[1]}回(月 {m[2]}回)。0回の月 {m[4]}。損切り {m[11]}pips、利確 {m[12]}pips(真ん中の値)。</b></p>
<p>流れの中で下げた(上げた)後、底ができるのを待ち、下げの途中の小さい山を越えて閉じたら入ります。<br>
損切りは底の少し外(10pips より近い時は入らない)。利確は波の先。利確が損切りの2倍より小さい時は入りません。</p>
<p>1pips = 0.01円。ドル円、2022年1月〜2025年6月。</p>
{"<h2>絵の見立て(作った本人の目。成績ではありません)</h2>" + table(eye_rows[0], eye_rows[1:]) if eye_rows else ""}
<h2>絵({len(s)}回のうち {min(len(s), N_PIC)}枚。古い順に一定の間隔で、選んでいません)</h2>{body}
<h2>数</h2>{table(res['head'], res['table'])}</html>"""
    out = C.ROOT / "docs/research/msa/round3.html"
    out.write_text(html, encoding="utf-8")
    print("bytes", out.stat().st_size, "img", html.count("<img "))


if __name__ == "__main__":
    main()
