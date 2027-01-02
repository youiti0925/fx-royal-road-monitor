"""bundle.pkl から PNG・README.md・samples.csv を作る。"""
import pickle, io
from datetime import datetime, timezone, timedelta
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Rectangle
from PIL import Image
from build import OUT, SCR, ORDER, LEVEL, LINE, DATASETS

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
plt.rcParams["axes.unicode_minus"] = False
JST = timezone(timedelta(hours=9))
SEC = {"M5": 300, "M15": 900, "H1": 3600}
TFJ = {"M5": "5分足", "M15": "15分足", "H1": "1時間足"}
DSJ = {"c2_p_h1": "第2周・1時間足データ", "c2_p_m5": "第2周・5分足データ", "c1": "第1周"}
NAME = {"B1_TOUCH": "水平線にタッチして反発ねらい",
        "T3_REJECTION": "水平線で跳ね返されたのを足の形で確認",
        "B2_BREAK": "水平線を終値で抜けた（抜けた方向へ）",
        "T2_BREAK_CONFIRM": "水平線抜け＋次の足も伸びた",
        "T1_BREAK_RETEST": "水平線を抜けて、戻ってきて、また跳ね返された",
        "LB1_TOUCH": "斜め線にタッチして反発ねらい",
        "LT3_REJECTION": "斜め線で跳ね返されたのを足の形で確認",
        "LB2_BREAK": "斜め線を終値で抜けた（抜けた方向へ）",
        "LT2_BREAK_CONFIRM": "斜め線抜け＋次の足も伸びた",
        "LT1_BREAK_RETEST": "斜め線を抜けて、戻ってきて、また跳ね返された",
        "CV_BREAK": "だんだん狭くなる2本の線（三角持ち合い）を抜けた",
        "PN_BREAK": "天井・底の形（ダブル/トリプル/三尊）のネックライン抜け",
        "LEGACY_VOTE": "4つの指標の多数決（旧アプリ方式）"}
PNJ = {"DOUBLE_TOP": "ダブルトップ", "DOUBLE_BOTTOM": "ダブルボトム", "TRIPLE_TOP": "トリプルトップ",
       "TRIPLE_BOTTOM": "トリプルボトム", "HS": "三尊（ヘッド&ショルダー）", "IHS": "逆三尊"}
REASON = {"TARGET": "利確に到達", "STOP": "損切りに到達", "TIMEOUT": "時間切れで決済", "WEEKEND": "週末前に決済"}

def level_name(t):
    t = t.replace("tl_", "")
    if t.startswith("round_"): return "キリのいい価格（00 / 50）"
    if t == "prev_day_high": return "前日の高値"
    if t == "prev_day_low": return "前日の安値"
    if t == "prev_week_high": return "前週の高値"
    if t == "prev_week_low": return "前週の安値"
    if t.startswith("pp_"):
        _, k, n = t.split("_")
        return f"ピボット（{ {'trad':'通常型','fib':'フィボ型','cam':'カマリリャ型'}[k]} {n}、前日の値から計算）"
    if t.startswith("fibr_"): return f"フィボナッチ戻し {int(t[5:])/10:.1f}%"
    if t.startswith("fibe_"): return f"フィボナッチ拡張 {int(t[5:])/10:.1f}%"
    if t.startswith("sw_"):
        _, tf, size, hl = t.split("_")
        return f"{TFJ[tf.upper()]}の{'大きめ' if size=='l' else '中くらい'}の波の{'高値' if hl=='high' else '安値'}"
    return t

def jst(t): return datetime.fromtimestamp(int(t), JST)

def draw(r, g, bars, path):
    t, o, h, l, c = bars
    tf = r["tf"]; k = int(r["k"]); n = len(t)
    a, b = max(0, k - 120), min(n - 1, k + 40)
    fig, ax = plt.subplots(figsize=(1600/110, 900/110), dpi=110)
    x = np.arange(a, b + 1)
    up = c[a:b+1] >= o[a:b+1]
    col = np.where(up, "#d9534f", "#3b6fb6")
    ax.add_collection(LineCollection([[(i, l[i]), (i, h[i])] for i in x], colors=col, linewidths=0.9))
    tiny = 0.03e-3
    ax.add_collection(PatchCollection(
        [Rectangle((i - .33, min(o[i], c[i])), .66, max(abs(c[i]-o[i]), tiny)) for i in x],
        facecolors=col, edgecolors=col))
    ax.set_xlim(k - 120.5, k + 40.5)
    ax.axvspan(k + .5, k + 40.5, color="#999999", alpha=.16, zorder=0)
    ax.axvline(k, color="#444", ls="--", lw=1.2)

    ei = int(np.searchsorted(t, r["entry_t"], side="right") - 1)
    # 足の始値で決済した取引 (金曜の手じまい・窓を開けて損切りを越えた) は exit_t がその足の始まりの時刻
    slip = (-.5e-4 if r["side"] == "LONG" else .5e-4)
    at_open = r["reason"] == "FRIDAY" or (r["outcome"] == "STOP" and abs(r["exit"] - (r["exit_stop"] + slip)) > 1e-9)
    xi = int(np.searchsorted(t, r["exit_t"] - (0 if at_open else 1), side="right") - 1)
    lo, hi = l[a:b+1].min(), h[a:b+1].max()
    for p in (r["entry"], r["exit_stop"], r["target"]):
        lo, hi = min(lo, p), max(hi, p)
    if g["type"] == "level": lo, hi = min(lo, g["price"]), max(hi, g["price"])
    if g["type"] == "pattern":
        for _, p in g["peaks"] + g["valleys"]: lo, hi = min(lo, p), max(hi, p)
    pad = (hi - lo) * .09
    ax.set_ylim(lo - pad, hi + pad)
    span = hi - lo
    buy = r["side"] == "LONG"

    def mark(i, text, above, dx=0, lift=.07):
        if i is None or not a <= i <= b: return
        y = h[i] if above else l[i]
        ax.annotate(text, (i, y), xytext=(i + dx, y + (1 if above else -1) * span * lift), ha="center",
                    va="bottom" if above else "top", fontsize=11,
                    arrowprops=dict(arrowstyle="->", lw=1), zorder=8)

    info = []
    OBJ = "#e8820c"
    if g["type"] == "level":
        p = g["price"]; s0 = max(a, g["created_k"])
        ax.hlines(p, a - .5, s0, colors=OBJ, ls=":", lw=1.6)
        ax.hlines(p, s0, k, colors=OBJ, lw=2.2)
        ax.text(a, p, f" 水平線 {p:.5f}", color="#a85a00", va="bottom", fontsize=11)
        info.append("線の種類: " + level_name(g["level_type"]))
        info.append("点線=コードがこの線を持ち始める前 / 実線=持ち始めた後")
        anc = g["anchor"].split(":")
        if g["level_type"].startswith("sw_"):
            ai = int(np.searchsorted(t, int(anc[1]), side="right") - 1)
            if a <= ai <= b and int(anc[1]) >= t[a]:
                mark(ai, "線の元になった山/谷", anc[2] == "H")
            else:
                info.append(f"線の元になった山/谷: {jst(int(anc[1])):%m-%d %H:%M}（グラフの外）")
        if g["cluster"] > 1:
            info.append(f"同じ足で、ほかの水平線でも同じ合図（計{g['cluster']}本）。図は代表の1本だけ")
    elif g["type"] == "line":
        price = lambda j: g["p_ref"] + g["slope"] * (np.asarray(j) - g["i_ref"])
        def seg(i0, i1, p_ref_fn, **kw):
            xs = np.array([max(i0, a - .5), i1]); ax.plot(xs, p_ref_fn(xs), **kw)
        if "channel" in g:
            ch = g["channel"]
            for (ir, pr, sl, i0, i1) in ch["lines"]:
                f = lambda j, ir=ir, pr=pr, sl=sl: pr + sl * (j - ir)
                seg(ch["a"], k, f, color="#8e44ad", lw=1.8)
                for i in (i0, i1):
                    if a <= i <= b: ax.plot(i, f(i), "o", mfc="none", mec="#8e44ad", ms=10)
            info.append(f"紫=狭くなっていく2本の線（幅は最初の{ch['ratio']*100:.0f}%）")
        seg(g["i0"], k, price, color=OBJ, lw=2.2)
        for i in (g["i0"], g["i1"]):
            if a <= i <= b: ax.plot(i, price(i), "o", color=OBJ, ms=8, zorder=6)
        info.append(("オレンジ=抜けた線" if "channel" in g else "オレンジ=合図を出した斜め線") +
                    "（丸=線を引いた2点" + ("）" if g["i0"] >= a else "。左の点はグラフの外）"))
        info.append(("線の引き方: 直近60本の一番高い/安い点を起点" if g["gen"] == "OWNER" else
                     "線の引き方: 確定した山同士/谷同士を結ぶ") + f"（{'上値' if g['kind']=='HIGH' else '下値'}の線）")
        info.append(f"合図の足での線の値段 {g['price']:.5f}")
        if g["body_viol"]:
            info.append(f"注: 線を引いた時点で、ローソクの実体が線を超えた足が{g['body_viol']}本あった")
    elif g["type"] == "pattern":
        pts = sorted(g["peaks"] + g["valleys"])
        ax.plot([i for i, _ in pts], [p for _, p in pts], "-o", color="#8e44ad", lw=1.6, ms=7, zorder=6)
        top = r["side"] == "SHORT"
        for num, (i, p) in enumerate(g["peaks"], 1):
            if a <= i <= b:
                ax.annotate(f"{'山' if top else '谷'}{num}", (i, p), xytext=(0, 10 if top else -18),
                            textcoords="offset points", ha="center", fontsize=12, color="#6c2d82")
        ax.hlines(g["neck"], max(a - .5, pts[0][0]), k, colors=OBJ, lw=2.2)
        ax.text(max(a, pts[0][0]) - 1, g["neck"], f"ネックライン {g['neck']:.5f} ", ha="right",
                va="top" if top else "bottom", color="#a85a00", fontsize=11)
        info.append("コードの判定した形: " + PNJ[g["pn_type"]])
        if pts[0][0] < a: info.append("形の左側の一部はグラフの外")
        if g["late"]: info.append("注: コードが形に気づく前に、すでに一度ネックラインを抜けていた")
    else:
        cs = pd.Series(c)
        s20, s50, sd = cs.rolling(20).mean(), cs.rolling(50).mean(), cs.rolling(20).std()
        for s, colr, lab in ((s20, "#e8820c", "平均線20"), (s50, "#2e8b57", "平均線50"),
                             (s20 + 2*sd, "#888888", "ボリンジャー±2σ"), (s20 - 2*sd, "#888888", None)):
            ax.plot(np.arange(a, k + 1), s[a:k+1], color=colr, lw=1.2, label=lab)
        ax.legend(loc="lower left", fontsize=10)
        v, q = g["vals"], g["votes"]
        info.append(f"多数決: 買い {q['lv_buy']}票 / 売り {q['lv_sell']}票（4票中3票以上で合図）")
        info.append(f"RSI {v['rsi']:.1f}（30未満=買い、70超=売り）")
        info.append(f"MACD {'シグナルより上=買い' if v['macd'] > v['signal'] else 'シグナルより下=売り'}")
        info.append(f"平均線20は平均線50より{'上=買い' if v['sma20'] > v['sma50'] else '下=売り'}")
        info.append(f"バンド内の位置 {v['bb_pos']:.2f}（0.2未満=買い、0.8超=売り）")

    if g["type"] in ("level", "line"):
        above = g["side_sr"] == "SUP"
        kind = r["kind"].lstrip("L")
        if kind == "T3_REJECTION" and g["b1_k"] != k: mark(g["b1_k"], "線に触れた足", not above, dx=-9, lift=.11)
        if kind in ("T2_BREAK_CONFIRM", "T1_BREAK_RETEST"): mark(g["break_k"], "抜けた足", above, dx=-10, lift=.13)
        if kind == "T1_BREAK_RETEST" and g["retest_k"] != k: mark(g["retest_k"], "戻ってきた足", not above, dx=-11, lift=.14)
    mark(k, "合図の足", r["side"] == "SHORT", dx=8, lift=.10)

    # 売買
    end = min(max(xi, ei + 3), k + 40)
    ax.plot(ei, r["entry"], marker="^" if buy else "v", color="black", ms=12, zorder=9, ls="none",
            label="_")
    for p, colr, lab in ((r["exit_stop"], "#c0158a", "損切り"), (r["target"], "#138a36", "利確")):
        ax.hlines(p, ei - .5, end, colors=colr, lw=2.4, zorder=7)
        ax.text(end + .4, p, f"{lab} {p:.5f}", color=colr, va="center", fontsize=11,
                ha="left" if end < k + 30 else "right")
    ax.annotate(f"エントリー {r['entry']:.5f}", (ei, r["entry"]), xytext=(34, 16 if buy else -16),
                textcoords="offset points", ha="left", arrowprops=dict(arrowstyle="-", lw=.6), va="center", fontsize=11,
                bbox=dict(fc="white", ec="none", alpha=.75), zorder=9)
    if xi <= b:
        ax.plot(xi, r["exit"], "X", color="black", ms=11, zorder=9)
        ax.annotate("終了", (xi, r["exit"]), xytext=(6, 8), textcoords="offset points", fontsize=11)
    else:
        info.append(f"取引の終了はグラフの外: {jst(r['exit_t']):%m-%d %H:%M} に {r['exit']:.5f}")
    info.append(f"結果: {REASON[r['outcome']]}、{r['pips']:+.1f} pips（コスト込み）")

    ax.text(.005, .99, "\n".join(info), transform=ax.transAxes, va="top", fontsize=11, zorder=10,
            bbox=dict(fc="white", ec="#bbb", alpha=.85))
    ax.text(k + 20.5, .015, "ここから右は未来（判断の時点では分からない）",
            transform=ax.get_xaxis_transform(), ha="center", fontsize=11, color="#444")
    if b < k + 40:
        ax.text(b + .8, .5, "ここで\nデータ区切り", transform=ax.get_xaxis_transform(), fontsize=11)
    ticks = list(range(k - 120, k + 41, 20))
    ticks = [i for i in ticks if 0 <= i < n and i <= b]
    ax.set_xticks(ticks, [f"{jst(t[i]):%m-%d}\n{jst(t[i]):%H:%M}" for i in ticks])
    ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.4f"))
    ax.grid(alpha=.25)
    ax.set_xlabel("日本時間（足の始まりの時刻。週末など値動きのない時間は詰めています）")
    ax.set_title(f"{NAME[r['kind']]} ｜ {TFJ[tf]} ｜ {jst(r['t_close_k']):%Y-%m-%d %H:%M} 日本時間に判断 ｜ "
                 f"{'買い' if buy else '売り'} ｜ {'勝ち' if r['win'] else '負け'}\n（{DSJ[r['dataset']]}）", fontsize=14)
    fig.subplots_adjust(left=.05, right=.99, top=.92, bottom=.1)
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    buf.seek(0)
    Image.open(buf).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(path, optimize=True)

RULE = {
 "B1_TOUCH": "コードが持っている水平線（前日・前週の高安、ピボット、00/50の価格、フィボナッチ、波の山谷）に、ヒゲの先が近い距離（ATR＝最近の平均的な値幅の0.3倍か0.6pipsの大きい方）まで来て、実体はその手前に残った足です。線を上から触れたら買い、下からなら売りです（上下どちら側の線かは、線を持ち始めた時の終値で決まります）。前のタッチから3本以内の触れ直しは数えません。足の形や流れの向きは見ていません。",
 "T3_REJECTION": "上の「タッチ」の足から3本以内（その足も含む）に、跳ね返る向きの足の形が出たら合図です。足の形は次のどれか1つです: 実体が平均的な値幅（ATR）以上の大きい足、長いヒゲのピンバー（ヒゲが実体の2倍以上かつ1.2pips以上で、終値が反対側の3分の1）、前の足を包む包み足。",
 "B2_BREAK": "終値が水平線の向こう側へ、ATRの0.3倍（またはタッチと同じ近さの幅の大きい方）より大きく出た最初の足です。抜けた方向へエントリーします。実体の大きさや、抜ける前に何回触れたかは条件にしていません。",
 "T2_BREAK_CONFIRM": "上の「抜け」の次の1本が、抜けた足の終値よりさらに抜けた方向で引け、線からも十分離れていれば合図です。",
 "T1_BREAK_RETEST": "線を抜けた後、値段が線の近くまで戻り（36本以内）、そこから12本以内に、抜けた側で終値が残る形で上と同じ足の形（大きい足・ピンバー・包み足）が出たら合図です。反対側へATRの1倍より大きく戻ったら取り消し、戻りが3回目になっても取り消しです。",
 "CV_BREAK": "上側の線と下側の線が少なくとも20本重なり、終値の85%以上がその間にあり、幅が最初の80%未満に狭くなっている組を「持ち合い」とみなします（先端までの距離などの条件もあります）。前の足まで持ち合いだった片方の線を、終値で抜けたら合図です。上下どちらに抜けても合図になります。線の引き方は斜め線と同じです。",
 "PN_BREAK": "値段がATRの1.5倍以上反対に動いて確定した山と谷を使います。直近の山2つの高さの差がATRの0.6倍以内ならダブルトップ、直近3つの差が0.8倍以内ならトリプル、真ん中がATRの0.3倍より高く両肩の差が0.8倍以内なら三尊です（底はその逆）。ネックラインは水平で、ダブルは間の谷、トリプルと三尊は間の谷のうち低い方です。確定から48本以内に終値で抜けたら合図です。その前の上昇・下降の有無、形の大きさや横幅の最低限は見ていません。",
 "LEGACY_VOTE": "線や形は使いません。RSI(14)、MACD、平均線20と50の上下、ボリンジャーバンド内の位置の4つがそれぞれ買いか売りに1票を入れ、3票以上そろった最初の足で合図です。",
}
LINE_RULE = "斜め線は2通りで引きます: (1) 直近60本の一番高い（安い）山（谷）を起点に、20本以上離れた点と結んで他の点も触れている中の一番急な線、(2) 確定した山同士（谷同士）を10本以上離して結び、3点以上が乗る線。線を引いた時点で実体が線を超えた足があっても、その線は捨てていません。"
for kl, base in zip(LINE, LEVEL):
    RULE[kl] = LINE_RULE + " 合図の条件は水平線の場合と同じで、線の値段が1本ごとに傾きの分だけ動きます。" + RULE[base].replace("水平線", "斜め線").replace("コードが持っている斜め線（前日・前週の高安、ピボット、00/50の価格、フィボナッチ、波の山谷）に", "斜め線に")

def main():
    B = pickle.load(open(SCR / "bundle.pkl", "rb"))
    s = B["samples"]
    (OUT / "img").mkdir(parents=True, exist_ok=True)
    paths, num = [], {}
    for r in s.to_dict("records"):
        key = (r["dataset"], r["kind"], r["tf"]); num[key] = num.get(key, 0) + 1
        g = B["geo"][(r["dataset"], r["id"])]
        if g["type"] == "level":
            assert abs(g["price"] - r["level_price"]) < 1e-7 and abs(g["stop_struct"] - r["stop"]) < 1e-7, r["id"]
        p = f"img/{r['dataset']}_{r['kind']}_{r['tf']}_{num[key]}.png"
        draw(r, g, B["bars"][(r["dataset"], r["tf"])], OUT / p)
        paths.append(p)
    s["image"] = paths
    s["time_jst"] = [f"{jst(x):%Y-%m-%d %H:%M}" for x in s.t_close_k]
    s["result"] = np.where(s.win, "勝ち", "負け")
    s[["image", "dataset", "kind", "tf", "side", "time_jst", "result", "r", "pips", "outcome",
       "exit_id", "id"]].rename(columns={"id": "trigger_id"}).to_csv(OUT / "samples.csv", index=False)

    md = ["# 目で見て確認: コードの「線・形・合図」はあなたの認識と同じか", "",
      "「どの手法も勝てなかった」という結論は、**コードが線や形を人と同じように認識できている**ことが前提です。そこはまだ誰も目で確認していません。この資料はその確認用です。", "",
      "## 図の選び方", "",
      "- 合図の種類 × 時間足 × データごとに、**勝ち3件と負け3件を乱数で抽出**しました（numpy RandomState(20261223)）。見栄えで選んでいません。",
      "- 勝ち負けを同数にしているので、この図の勝率は実際の勝率ではありません。",
      "- 本物の線の合図だけです（比較用のにせ物の線は除外）。同じ足に重なった合図は代表の1件だけです。",
      "- 勝ち負けがつかなかった合図（週の端や値が飛んでエントリーできなかったもの等）は抽出の対象外です。それ以外の絞り込みはしていません。",
      "- **灰色の右側の部分は、判断した時点では分からなかった未来**です。縦の点線が合図の足です。右側を手で隠して見ると判断しやすいです。勝ち負けは気にせず、「線・形・合図として認めるか」だけ答えてください。", "",
      "## 図の見方", "",
      "- 赤=陽線、青=陰線。時刻は日本時間。オレンジ=合図を出した線。黒の三角=エントリー（次の足の始値にコストを反映）、黒の×=終了。",
      "- 利確と損切りは、成績の集計に使った主なルールの固定幅です（5分足・15分足は10pipsずつ、1時間足は20pipsずつ）。線や形から決めた位置ではありません。",
      "- 価格データは yfinance の EURUSD です。お使いの業者のチャートとは細部が違うことがあります。", "",
      "## 答える量について", "",
      f"全部で {len(s)} 枚あります。全部でなくてかまいません。まず各項目の最初の1〜2枚を見て、「いいえ」「微妙」が出た種類を詳しく見るのがおすすめです。",
      "「第1周」の図は、第2周の5分足データと**同じ規則・同じ価格**で別に抽出したものなので、後回しでかまいません。", "",
      "## 数値の照合（検査の記録）", "",
      "- 294件すべてで、図に描いた数値（線の値段、斜め線の2点、型の山と谷、エントリー＝次の足の始値、利確、損切り、終了の時刻）を、記録された表と価格ファイルに照らして一致を確認しました。斜め線の2点と型の山・谷は、その足の高値・安値とぴったり一致します。",
      "- 合図の種類ごとに3件ずつ（計93件）、**合図の足でデータを切り捨てて**線や形を作り直し、図に使った数値と同じになることを確認しました。合図より右の値動きは、線や形を描くのに使っていません。",
      "- 抽出は同じ乱数の種でやり直して、同じ294件になることを確認しました。", "",
      (SCR / "concerns_ja.md").read_text(encoding="utf-8").rstrip(), "",
      "## 目次", ""]
    kinds = [k for k in ORDER if (s.kind == k).any()]
    md += [f"{i}. [{NAME[k]}](#t{i})" for i, k in enumerate(kinds, 1)]
    for i, k in enumerate(kinds, 1):
        md += ["", f'<a id="t{i}"></a>', f"## {i}. {NAME[k]}", "", "**コードの判定ルール:** " + RULE[k], ""]
        for ds, _, _, tfs in DATASETS:
            for tf in tfs:
                g = s[(s.dataset == ds) & (s.tf == tf) & (s.kind == k)]
                if not len(g): continue
                md += [f"### {DSJ[ds]} / {TFJ[tf]}", ""]
                for r in g.to_dict("records"):
                    md += [f"![{r['time_jst']} {r['result']}]({r['image']})", "",
                           f"`{r['image'][4:-4]}` これは自分でも同じものと認めるか: はい / いいえ / 微妙", ""]
    (OUT / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(len(s), sum((OUT / p).stat().st_size for p in paths) / 1e6, "MB")

main()
