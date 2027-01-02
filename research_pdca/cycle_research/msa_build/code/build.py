"""数え上げ、絵 24 枚、切り落とし確認、ページ。入った後は調べない。再実行: python3 build.py"""
import base64, html, io
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import finder as F

FP = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FP)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FP).get_name()
MAXW = 400     # 絵に入れる足の上限


def rsi3m3(close):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / 3, adjust=False).mean()
    dn = (-d).clip(lower=0).ewm(alpha=1 / 3, adjust=False).mean()
    return (100 * up / (up + dn)).rolling(3).mean()


def png(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", metadata={"Software": None})
    plt.close(fig)
    return b.getvalue()


def picture(x, r, number, name):
    i = int(r.i)
    buy = r.side == "買い"
    lows = [p for p in r.prev_i if i - p <= MAXW] + [int(r.low_i)]
    a = max(min(lows + [int(r.swing_i)]) - 8, i - MAXW, 0)
    s = x.iloc[a:i + 1]                       # 決める足まで。後の足は渡さない
    assert s.index[-1] == x.index[i] and len(s) == i - a + 1
    fig, ax = plt.subplots(figsize=(12, 6.6), dpi=90)
    j = np.arange(len(s))
    ax.vlines(j, s.Low, s.High, color="#999999", lw=0.8)
    ax.vlines(j, np.minimum(s.Open, s.Close), np.maximum(s.Open, s.Close), color="#777777",
              lw=max(1.2, min(6, 560 / len(s))))
    lo, hi = min(s.Low.min(), r.stop, r.target), max(s.High.max(), r.stop, r.target)
    h = hi - lo
    ax.set_ylim(lo - (0.2 if buy else 0.08) * h, hi + (0.08 if buy else 0.2) * h)
    wick = s.Low.to_numpy() if buy else s.High.to_numpy()
    off = -0.025 * h if buy else 0.025 * h
    at = [p - a for p in lows]
    ax.plot(at, [wick[q] + off for q in at], "o", ms=13, color="#1f5fd0", zorder=5)
    y = lo - 0.11 * h if buy else hi + 0.07 * h
    for p, q in zip(at[:-1], at[1:]):
        ax.annotate("", (q, y), (p, y), arrowprops=dict(arrowstyle="<->", color="#1f5fd0"))
        ax.text((p + q) / 2, y + 0.012 * h, f"{q - p}本", ha="center", va="bottom", fontsize=24)
    right = len(s) - 1 + max(24, len(s) * 0.24)
    from_ = max(int(r.swing_i) - a, 0)
    for val, color, label in ((r.target, "#1a8a3a", f"目標 {r.target:.3f}"),
                              (r.stop, "#c62828", f"損切り {r.stop:.3f}")):
        ax.hlines(val, from_, right, color=color, lw=2)
        ax.text(right, val, label, color=color, fontsize=15, ha="right", va="bottom")
    last = len(s) - 1
    ax.annotate("", (last + 1, r.entry), (last + 1 + len(s) * 0.07, r.entry),
                arrowprops=dict(arrowstyle="-|>", color="#000000", lw=2.5, mutation_scale=24))
    ax.text(last + 2 + len(s) * 0.07, r.entry, f"{r.side} {r.entry:.3f}", fontsize=15, va="center")
    ax.set_xlim(-2, right + 1)
    gone = [p for p in r.prev_i if i - p > MAXW]
    note = f"（左の外にも前の{'底' if buy else '天井'}あり）" if gone else ""
    cyc = "―" if pd.isna(r.cycle_bars) else f"{int(r.cycle_bars)}本"
    ax.set_title(f"{number}. {name}　{r.time:%Y-%m-%d %H:%M}　{r.side}　前の{'底' if buy else '天井'}から {cyc}{note}",
                 fontsize=17)
    ax.set_xticks([])
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    return png(fig)


def hist(s, name):
    fig, axs = plt.subplots(2, 1, figsize=(11, 6.4), dpi=90, sharex=True)
    top = float(s.cycle_bars.quantile(0.97))
    bins = np.linspace(0, top, 41)
    for ax, side, word, color in zip(axs, ("買い", "売り"), ("上向きの時（買い：底から底）", "下向きの時（売り：天井から天井）"),
                                     ("#1f5fd0", "#c62828")):
        v = s[s.side == side].cycle_bars.dropna()
        ax.hist(v[v <= top], bins=bins, color=color)
        ax.axvline(v.median(), color="#000000", ls="--")
        ax.set_title(f"{word}　{len(v)}回　真ん中 {v.median():.0f}本　（右の外に {int((v > top).sum())}回）", fontsize=15)
        ax.set_ylabel("回数")
    axs[1].set_xlabel("前の底（天井）からの本数")
    fig.suptitle(name, fontsize=17)
    fig.tight_layout()
    return png(fig)


def img(b):
    return f'<img src="data:image/png;base64,{base64.b64encode(b).decode()}">'


def table(head, rows):
    out = "<tr>" + "".join(f"<th>{c}</th>" for c in head) + "</tr>"
    out += "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<div class=w><table>{out}</table></div>"


def md_table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def main():
    m = F.load_minutes()
    res, summary, months, years, hists = {}, [], [], [], []
    for key, mins, n, name in F.VARIANTS:
        x, s, passed, against = F.find(m, mins, n)
        v = rsi3m3(x.Close).to_numpy()
        step = v[s.i.to_numpy()] - v[s.i.to_numpy() - 1]
        s["rsi_turned"] = np.where(s.side == "買い", step > 0, step < 0)
        res[key] = (x, s, mins, n, name)
        c = s.cycle_bars.dropna()
        mid = c.median()
        summary.append([name, len(s), int((s.side == "買い").sum()), int((s.side == "売り").sum()),
                        f"{mid:.0f}", f"{c.quantile(.25):.0f}〜{c.quantile(.75):.0f}",
                        f"{((c >= mid * .75) & (c <= mid * 1.25)).mean():.0%}",
                        f"{s.stop_dist100.median():.1f}", f"{s.target_dist100.median():.1f}",
                        int((s.target_dist100 >= 2 * s.stop_dist100).sum()),
                        f"{s.rsi_turned.mean():.0%}", passed, against])
        g = s.assign(month=s.time.dt.strftime("%Y-%m")).groupby(["month", "side"]).size().unstack(fill_value=0)
        g = g.reindex(pd.period_range("2022-01", "2025-06", freq="M").astype(str), fill_value=0)
        for mo, row in g.iterrows():
            months.append(dict(variant=name, month=mo, buy=int(row.get("買い", 0)), sell=int(row.get("売り", 0))))
        for y in (2022, 2023, 2024, 2025):
            t = s[s.time.dt.year == y]
            years.append([name, f"{y}" + ("（6月まで）" if y == 2025 else ""), len(t),
                          int((t.side == "買い").sum()), int((t.side == "売り").sum())])
        hists.append(hist(s, name))
    months = pd.DataFrame(months)
    months["total"] = months.buy + months.sell
    months.to_csv(F.BUILD / "cycle_counts.csv", index=False)

    x, s, mins, n, name = res[F.BASE]
    s.drop(columns=["i", "low_i", "swing_i", "prev_i"]).to_csv(F.BUILD / "scenes_base.csv", index=False)
    step = len(s) // 24
    chosen = s.iloc[::step].head(24)
    pics = []
    for num, (_, r) in enumerate(chosen.iterrows(), 1):
        b = picture(x, r, num, name)
        (F.BUILD / "pics" / f"{num:02d}.png").write_bytes(b)
        pics.append(b)

    # 切り落とし確認: 決める足より後の 1 分足を消して作り直し、同じ結果と同じ絵になるか
    trunc = []
    cols = ["time", "side", "i", "low_i", "swing_i", "prev_i", "cycle_bars", "entry", "stop", "target"]
    for num in (1, 5, 9, 13, 17, 21):
        r = chosen.iloc[num - 1]
        cut = m[m.index < r.time]
        x2, s2, _, _ = F.find(cut, mins, n)
        full = s[s.time <= r.time][cols].reset_index(drop=True)
        short = s2[cols].reset_index(drop=True)
        same_list = full.astype(str).equals(short.astype(str))
        r2 = s2[(s2.time == r.time) & (s2.side == r.side)].iloc[0]
        same_pic = picture(x2, r2, num, name) == pics[num - 1]
        assert x2.index[-1] == x.index[int(r.i)]
        trunc.append([num, f"{r.time:%Y-%m-%d %H:%M}", len(full), "同じ" if same_list else "違う",
                      "同じ" if same_pic else "違う"])
    assert all(t[3] == "同じ" and t[4] == "同じ" for t in trunc), trunc

    head = ["版", "場面", "買い", "売り", "底から底 真ん中(本)", "中半分", "真ん中±25%内", "損切りまで(円x100)",
            "目標まで(円x100)", "目標が損切り幅の2倍以上(場面)", "RSIが折り返していた", "目標がもう後ろで外した",
            "向きが合わず外した"]
    yh = ["版", "年", "場面", "買い", "売り"]
    th = ["絵の番号", "決めた時", "そこまでの場面数", "一覧", "絵"]
    base_m = months[months.variant == name]
    mh = ["月", "買い", "売り", "計"]
    mrows = base_m[["month", "buy", "sell", "total"]].values.tolist()

    O, K, A = "所有者", "教材", "AIの仮定"
    labels = [
        ["向き", "上の足の向きの時だけ入る（逆らわない）", O, "「トレンドの逆にならなければね」"],
        ["短さ", "小さい波で入って早く出る", O, "「俺は小さな波でもすぐ入ってすぐ抜けるみたいな作戦でいい」"],
        ["自動化", "数える・合図・位置の計算は機械がする", O, "「周期的なやつは理論上できても人が張り付かないとできないから、そこを自動化」"],
        ["周期の数え方", "安値から次の安値までを 1 周期", K, "「この周期を「サイクル」と呼びます」 matsui.co.jp cl-cycle-theory（今回開いて確認）"],
        ["通貨", "ドル円だけ", A, ""],
        ["向きを見る足", "1時間足（閉じた足だけ）", A, ""],
        ["向きの決め方", "直近2つの山も谷も切り上げ＝上、両方切り下げ＝下、それ以外は入らない。山谷は左右3本", A, ""],
        ["入る足", "5分足（比べる版：15分足）", A, ""],
        ["山の大きさ N", "左右16本（比べる版：4本・8本。15分足は16本）。N本後に初めて分かる", A, ""],
        ["下げの長さ K", "直近の山から底まで N 本以上", A, "売りは上下を逆"],
        ["底の決め方", "直近の山の後の一番安い足。入る形が出た時に底として数える（案の表の「前後N本で一番安い」は、その時点では分からないので使わない）", A, ""],
        ["入る", "底の足の高値を抜いたら買う", K, "\"A buy stop one tick above that bar's high is the entry\" TradingView ARm00iF4（今回開いて確認）／a-kufx「安値をつけた足の高値を、その後の足が上抜いたら反転候補」"],
        ["抜けの確かめ方", "後の足の終値が抜けたら、その終値で入る（教材は抜けた瞬間の予約注文。ここは違う）", A, ""],
        ["損切り", "底の少し下", K, "\"the protective stop goes one tick below the cycle low\" 同上"],
        ["少しの幅", "0.001円（データの最小きざみ）", A, ""],
        ["目標", "直近の山の高値（もう後ろなら見送り）", A, "教材はばらばら"],
        ["本数の条件", "入る条件にしない。記録だけ", A, "案1の表"],
        ["RSI3M3", "折り返しを記録するだけ（入る理由にしない）", K, "Bressert 1998。記録だけにするのは所有者の資料の決まり K44。折り返し＝1本前より上（売りは下）は AIの仮定"],
        ["その他", "山1つにつき1回。買値と売値の中値。時刻はUTCとみなしNY17時で1日を区切る", A, ""],
    ]

    css = ("body{font-family:sans-serif;max-width:1100px;margin:auto;padding:12px;line-height:1.6}"
           "img{max-width:100%;border:1px solid #ddd;margin:6px 0}table{border-collapse:collapse;font-size:13px}"
           "td,th{border:1px solid #bbb;padding:3px 6px}.w{overflow-x:auto}"
           ".top{background:#fff3cd;border:2px solid #c99700;padding:10px;font-weight:bold;font-size:18px}")
    b = summary[0]
    page = f"""<!doctype html><html lang=ja><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>周期型 案1 場面さがし</title><style>{css}</style>
<div class=top>観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>
<h2>周期型（安値から安値、流れの向きだけ）の場面</h2>
<p>基本の版（5分足・大きさ16）：<b>場面 {b[1]} 回（買い {b[2]}・売り {b[3]}）</b>、2022年1月〜2025年6月。
底から底は真ん中 <b>{b[4]}本</b>、中半分 {b[5]}本。真ん中±25%に入るのは {b[6]} だけです。</p>
<p><b>MSA について：</b>何を指すかは確認できていません。このページは候補の1つ「サイクル理論」で作ったものです。
日本の「MASA さんの MSA」は形が非公開で、公開の文章に周期の話はありませんでした。</p>
<p>王道の手法とは別のものです。所有者の資料の決まりのうち、ニュース前後は入らない・根拠の価格帯で待つ・利益は損の2倍以上・週足や日足の向き、は<b>入れていません</b>。</p>
<h3>数（版ごと）</h3>{table(head, summary)}
<h3>底から底の本数</h3>
<p>決まった本数で次の底が来るなら、細く高い山が1本立ちます。下の図は横に広がっています。
左の端が空くのは、決まり（山から N 本以上下げる）のせいです。版の大きさ N を変えると真ん中の本数も変わります。
つまり本数は決め方で動きます。前の測定（偽の値段との比べ）でも、決まった本数の周期は見えていません。今回は偽データとの比べはしていません。</p>
{''.join(img(h) for h in hists)}
<h3>年ごと</h3>{table(yh, years)}
<h3>月ごと（基本の版）</h3><details><summary>開く</summary>{table(mh, mrows)}</details>
<h3>絵 24 枚（基本の版、時間の順に {step} 回ごと。選んでいません）</h3>
<p>灰色＝ローソク足。青い点＝底（売りは天井）。大きい数字＝その間の本数。黒い横向きの矢印＝入る値段。赤＝損切り。緑＝目標。右側は空白で、決めた足より後は描いていません。</p>
{''.join(img(p) for p in pics)}
<h3>決まりと出どころ</h3>{table(["部品", "中身", "札", "根拠"], labels)}
<h3>後の足を見ていない確認（6場面）</h3>
<p>決めた時より後の1分足を消して作り直し、そこまでの場面の一覧と絵が同じかを比べました。</p>{table(th, trunc)}
<h3>決めてほしいこと</h3>
<ol><li>この絵の入り方は、言っていた「周期を狙う」と合っていますか。</li><li>MSA は何のことですか（知っていれば）。</li></ol>
</html>"""
    out = F.ROOT / "docs/research/msa/cycle.html"
    out.write_text(page, encoding="utf-8")

    (F.BUILD / "cycle_counts.md").write_text(
        "# 周期型 案1 の場面の数(観測専用。成績は計算していません)\n\n"
        "ドル円 2022-01〜2025-06。距離は円の差 x 100(真ん中の値)。決め方は docs/research/msa/cycle.html の表。\n\n"
        "## 版ごと\n" + md_table(head, summary) + "\n\n## 年ごと\n" + md_table(yh, years)
        + "\n\n## 月ごと(基本の版。ほかの版は cycle_counts.csv)\n" + md_table(mh, mrows)
        + "\n\n## 切り落とし確認\n" + md_table(th, trunc) + "\n", encoding="utf-8")
    print(md_table(head, summary)); print(md_table(yh, years)); print(md_table(th, trunc))
    print("months", base_m.total.min(), base_m.total.median(), base_m.total.max(), "page bytes", out.stat().st_size, "step", step)


if __name__ == "__main__":
    main()
