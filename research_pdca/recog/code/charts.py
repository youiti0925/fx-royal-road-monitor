"""40 sample charts (8 per trigger, 4 win / 4 loss by the 1R result) and the Japanese README."""
import pickle
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

from run import OUT, PAIRS, data

DST = data.ROOT / "docs" / "research" / "visual_check_v2"
(DST / "img").mkdir(parents=True, exist_ok=True)
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
RES = {p: pickle.load(open(OUT / f"res_{p}.pkl", "rb")) for p in PAIRS}
TR = pd.concat([RES[p]["trades"] for p in PAIRS], ignore_index=True)
TR = TR[(TR.group == 0) & (TR.tg == "1R")].reset_index(drop=True)
SEED = 20261223
NAME = {"LEVEL_REJECT": "水平線で跳ね返り（逆張り）", "LEVEL_BREAK_RETEST": "水平線を抜けて戻り試し（順張り）",
        "LINE_TOUCH": "斜め線にタッチして反発（順張り）", "LINE_BREAK_RETEST": "斜め線を抜けて戻り試し（抜けた方向）",
        "PATTERN_NECK": "ダブルトップ／三尊などのネックライン抜け"}
SRC = {"respected": "何度も反転した水平帯", "prev_day_high": "前日の高値", "prev_day_low": "前日の安値",
       "prev_week_high": "前週の高値", "prev_week_low": "前週の安値"}
PAT = {"double top": "ダブルトップ", "double bottom": "ダブルボトム", "H&S": "三尊", "inverse H&S": "逆三尊"}
REASON = {"stop": "損切り", "target": "利確", "time": "時間切れ(48h)", "week_end": "週末決済", "data_end": "データ終端"}


def draw(t, path):
    h1 = RES[t.pair]["h1"]
    g, b = t.geo, int(t.bar)
    pts = list(g.get("members", [])) + ([g["x1"]] if "x1" in g else []) + [i for i, _ in g.get("points", [])]
    a = max(0, min([b - 150] + [i - 5 for i in pts]))
    z = min(len(h1), b + 41)
    d = h1.iloc[a:z]
    x = np.arange(a, z)
    fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
    up = d.bc >= d.bo
    col = np.where(up, "#1a9850", "#d73027")
    ax.vlines(x, d.bl, d.bh, color=col, linewidth=.8)
    ax.bar(x, np.maximum((d.bc - d.bo).abs(), 1e-7 * d.bc), bottom=np.minimum(d.bo, d.bc), color=col, width=.7)
    ax.axvspan(b + .5, z, color="0.5", alpha=.18)
    ax.axvline(b, color="k", linestyle=":", linewidth=1)
    desc = ""
    if t.trigger.startswith("LEVEL"):
        first = min(g["members"]) if g["members"] else g["born"]
        first = min(first, g["born"])
        ax.fill_between([first, b], g["lo"], g["hi"], color="#4575b4", alpha=.25, label="水平帯（±0.25ATR）")
        ax.hlines([g["lo"], g["hi"]], first, b, color="#4575b4", linewidth=1)
        for i in g["members"]:
            y = h1.bl.iat[i] if g["sup"] else h1.bh.iat[i]
            ax.plot(i, y, "o", ms=11, mfc="none", mec="#4575b4", mew=2)
        desc = f"{SRC[g['src']]}・過去の反転点 {g['touches']}個（青丸）"
        if g["break_bar"] is not None:
            ax.plot(g["break_bar"], h1.bc.iat[g["break_bar"]], "D", ms=9, color="#762a83", label="終値で抜けた足")
    elif t.trigger.startswith("LINE"):
        xs = np.array([g["x1"], b])
        ax.plot(xs, g["p1"] + g["s"] * (xs - g["x1"]), color="#4575b4", linewidth=1.8, label="斜め線（判断時点まで）")
        xs = np.array([b, z - 1])
        ax.plot(xs, g["p1"] + g["s"] * (xs - g["x1"]), color="#4575b4", linewidth=1, linestyle="--")
        ax.plot([g["x1"], g["x2"]], [g["p1"], g["p2"]], "s", ms=12, mfc="none", mec="k", mew=2, label="起点・2点目")
        for i in g["touches_bars"]:
            ax.plot(i, h1.bl.iat[i] if g["d"] > 0 else h1.bh.iat[i], "o", ms=9, mfc="none", mec="#e08214", mew=2)
        ax.plot([], [], "o", mfc="none", mec="#e08214", mew=2, label="追加のタッチ")
        ax.axvline(g["det"], color="#4575b4", linewidth=.6, alpha=.6)
        ax.text(g["det"], ax.get_ylim()[0], " 線が成立", color="#4575b4", va="bottom")
        if g["break_bar"] is not None:
            ax.plot(g["break_bar"], h1.bc.iat[g["break_bar"]], "D", ms=9, color="#762a83", label="終値で抜けた足")
        desc = f"{'上昇' if g['d'] > 0 else '下降'}の線・タッチ {g['touches']}点・起点から{g['age']}本・傾き {g['slope_atr']:.3f}ATR/本"
    else:
        px = [i for i, _ in g["points"]]
        py = [p for _, p in g["points"]]
        ax.plot(px, py, "-o", color="#4575b4", linewidth=1.5, ms=8, label="形の山と谷")
        names = ["山1", "谷", "山2"] if len(px) == 3 else ["左肩", "谷1", "頭", "谷2", "右肩"]
        top = g["pattern"] in ("double top", "H&S")
        if not top:
            names = [n.replace("山", "底").replace("谷", "戻り高値").replace("頭", "頭（底）") for n in names]
        for k, (i, p, nm) in enumerate(zip(px, py, names)):
            above = (k % 2 == 0) == top
            ax.annotate(nm, (i, p), textcoords="offset points", xytext=(0, 12 if above else -20), ha="center")
        ax.hlines(g["neck"], px[1], b, color="#762a83", linewidth=1.8, label="ネックライン")
        ax.axvline(g["conf"], color="#4575b4", linewidth=.6, alpha=.6)
        ax.text(g["conf"], g["neck"], " 形が確定", color="#4575b4", va="bottom")
        desc = (f"{PAT[g['pattern']]}・高さ {g['height_atr']:.1f}ATR・横幅 {g['width']}本・"
                f"直前の値動きは高さの{g['trend_multiple']:.1f}倍")
    ie = h1.index.searchsorted(t.entry_time, "right") - 1
    ix = h1.index.searchsorted(t.exit_time, "right") - 1
    for y, c, lab in ((t.entry, "k", "エントリー"), (t.stop, "#d73027", "損切り"), (t.target, "#1a9850", "利確(1R)")):
        ax.hlines(y, ie - .5, max(ix, ie) + .5, color=c, linewidth=1.6, linestyle="--")
        ax.text(max(ix, ie) + 1, y, lab, color=c, va="center")
    ax.plot(ix, t.exit_price, "X", ms=12, color="#ff00ff", label="決済")
    yb = h1.bl.iat[b] if t.side > 0 else h1.bh.iat[b]
    ax.annotate("合図の足", (b, yb), textcoords="offset points", xytext=(0, -38 if t.side > 0 else 34),
                ha="center", arrowprops={"arrowstyle": "->"})
    ax.text(b + 1, .985, "ここから右は判断時点では分からなかった部分", transform=ax.get_xaxis_transform(), va="top", color="0.25")
    ticks = np.linspace(a, z - 1, 9).astype(int)
    ax.set_xticks(ticks, [h1.index[i].strftime("%y-%m-%d\n%H:%M") for i in ticks])
    ax.set_xlim(a - 1, z + 6)
    res = "勝ち" if t.pips > 0 else "負け"
    ax.set_title(f"{t.pair} 1時間足（BID）  {NAME[t.trigger]}  {'買い' if t.side > 0 else '売り'}  "
                 f"合図 {t.signal_close:%Y-%m-%d %H:%M} UTC  →  {res} {t.R:+.2f}R（{REASON[t.exit_reason]}）\n{desc}")
    ax.legend(loc="upper left", fontsize=10)
    ax.grid(alpha=.25)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def pick():
    rng = np.random.default_rng(SEED)
    out = {}
    for trig in NAME:
        sel = []
        for win in (True, False):
            pool = TR[(TR.trigger == trig) & ((TR.pips > 0) == win)]
            order = list(rng.permutation(PAIRS))
            used = set()
            for k in range(4):  # one per pair, then the fifth pair is left out for this outcome
                cand = pool[(pool.pair == order[k]) & ~pool.index.isin(used)]
                if not len(cand):
                    cand = pool[~pool.index.isin(used)]
                j = int(rng.choice(cand.index.values))
                used.add(j)
                sel.append(j)
        out[trig] = sel
    return out


INTRO = """# 目で見て確認（第2版）: 新しい認識コードの「線・形」はあなたの認識と同じか

前の版は、数字の点検で「実体が突き抜けた斜め線」「天井ではない所のダブルトップ」「計算だけの水平線」が多いと分かりました。そこで認識の規則を書き直しました。**これが目で見て正しいかは、まだ誰も確認していません。** AIは図を目で判断できないので、あなたの答えだけが確認手段です。

## 図の選び方と見方

- 合図の種類ごとに、勝ち4件・負け4件を乱数（seed 20261223）で抽出し、5通貨ペアにばらけさせました。見栄えでは選んでいません。勝ち負けを同数にしているので、この図の勝率は実際の勝率ではありません。
- 1時間足（BID価格）。緑は陽線、赤は陰線。横軸は週末を詰めています。日時はUTC。
- **灰色の右側は、判断した時点では分からなかった未来です。** 右側を手で隠して見ると判断しやすいです。
- 合図の足の前150本（形や線の起点がもっと前にある場合はそこまで）と後40本を描いています。
- 線・帯・点は、コードが記録した座標そのものを描いています。
- 黒の点線がエントリー、赤が損切り、緑が利確(1R)、×が決済。約定は1分足の実際の買値・売値なので、BIDの足の上ではスプレッド分ずれることがあります。

## 言葉の定義（やさしい説明）

- **ATR**: 最近14本の1本あたりの平均的な値幅。近い・遠いはこれで測ります。
- **山と谷**: 直近の高値（安値）から ATRの2倍以上逆に動いたら、そこを山（谷）と確定します。確定する前の山谷は使いません。
- **水平線（帯）**: 幅が上下0.25ATRの帯。過去300本の中で、10本以上離れた2回以上、同じ帯で山（または谷）ができ、その間に終値が帯を向こう側へ抜けていないもの。これに加えて前日・前週の高値と安値（この場合、過去の反転点は「その高値・安値そのもの」1個だけのことがあります）。ピボット・フィボナッチ・きりのいい数字は線として使いません。
- **斜め線**: 過去200本の一番安い点（下降線なら一番高い点）を起点に、20本以上離れた別の谷（山）へ引く。起点と2点目のほかに、5本以上離れたタッチ（0.25ATR以内）が2回以上ある。成立時点で実体が線を0.1ATRより大きく越えていない。傾きは1本あたり ATRの0.01〜0.2。条件を満たすうち傾きが急なものから上下それぞれ2本まで。終値が0.25ATRより大きく抜けたら、その線は二度と使いません。
- **ダブルトップ／三尊（底は逆）**: 直前100本の最高値にできた形で、そこまでの上げ幅が形の高さの3倍以上。横幅12本以上、高さ3ATR以上、山（三尊は両肩）の高さの差は形の高さの25%以内（三尊の頭は肩より高さの15%以上高い）。ネックラインは間の谷（底の形なら間の戻り高値）の水平線で、三尊で2つある場合は頭から遠い方（天井型は低い方の谷、底型は高い方の戻り高値）。形が確定した後、終値が初めて抜けた足が合図。
- **合図の共通条件**: 合図の足の終値が、線・帯・ネックラインから1ATRより離れていたら見送ります。

## 答え方

各図の下の「はい / いいえ / 微妙」のどれかを残してください。勝ち負けは気にせず、「その線・帯・形を、自分でも同じように引く（認める）か」だけで判断してください。「いいえ」「微妙」の理由（起点が違う、帯が太すぎる、など）が一言あると、次に直せます。
"""


def main():
    md = [INTRO]
    for trig, idx in pick().items():
        md.append(f"## {NAME[trig]}（{trig}）\n")
        for n, j in enumerate(idx, 1):
            t = TR.loc[j]
            name = f"{trig}_{n}_{t.pair}"
            draw(t, DST / "img" / f"{name}.png")
            md.append(f"### {trig} {n}: {t.pair} {t.signal_close:%Y-%m-%d %H:%M}（{'勝ち' if t.pips > 0 else '負け'}）\n\n"
                      f"![{name}](img/{name}.png)\n\n`{name}` 自分でも同じものと認めるか: はい / いいえ / 微妙\n")
    (DST / "README.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
