"""python -B draw.py [始め 終わり]   12場面×5枚を docs/research/missing_items/ に描く。実験・点検用。判断の時刻より後の値段は描かない。"""
import sys, unicodedata, re
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
import items as I
import scenes as S

OUT = ROOT / "docs/research/missing_items"
JST = pd.Timedelta("9h")
FOOT = "【実験・点検用】結果は描いていません 観測専用 / READY通知不可 / 売買未使用（時刻は日本時間。判断の時刻より後の値段は描いていません）"
NAME = dict(D="日足", H4="4時間足", H1="1時間足", M15="15分足", M5="5分足")
VAL = dict(yes="はい", no="いいえ", unknown="不明")
NUM = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑㉒㉓㉔"
plt.rcParams.update({"font.family": "WenQuanYi Zen Hei", "font.size": 16, "axes.unicode_minus": False})


def width(ch):
    return 2 if unicodedata.east_asian_width(ch) in "WFA" else 1


def wrap(s, n):
    out, cur, w = [], "", 0
    for ch in s:
        if ch == "\n":
            out.append(cur); cur, w = "", 0; continue
        if w + width(ch) > n and ch not in "。、）":
            m = re.search(r"[A-Za-z0-9._%-]+$", cur) if ch.isascii() and ch.isalnum() else None
            tail = m.group(0) if m and len(m.group(0)) < n // 2 else ""
            out.append(cur[:len(cur) - len(tail)]); cur, w = "　" + tail, 2 + len(tail)
        cur += ch; w += width(ch)
    out.append(cur)
    return out


def panel(fig, rect, blocks, fs=16, chars=56):
    """blocks = [(text, color, size or None)] を上から順に。はみ出したら止める(エラー)。"""
    ax = fig.add_axes(rect); ax.axis("off")
    hpt = rect[3] * fig.get_figheight() * 72; y = 0.0
    for text, col, size in blocks:
        f = size or fs
        for line in wrap(text, int(chars * fs / f)):
            y += f * 1.38
            ax.text(0, 1 - y / hpt, line, fontsize=f, color=col, va="baseline", ha="left")
        y += f * .25
    assert y <= hpt + 4, f"text overflow {y:.0f} > {hpt:.0f}: {blocks[0][0]}"


def new(title, size=(18, 13)):
    fig = plt.figure(figsize=size, dpi=100)
    fig.text(.012, .982, title, fontsize=23, va="top")
    fig.text(.012, .008, FOOT, fontsize=14, color="#a00")
    return fig


def save(fig, name):
    fig.savefig(OUT / f"{name}.png"); plt.close(fig)


def candles(ax, x, a, b, lw=.7):
    s = x.iloc[a:b]; k = np.arange(a, a + len(s)); o, h, l, c = (s[q].values for q in "ohlc"); up = c >= o
    ax.vlines(k, l, h, color="#555", lw=1.1, zorder=3)
    mn = (h.max() - l.min()) * .002
    ax.bar(k[up], np.maximum(c - o, mn)[up], lw, o[up], color="white", edgecolor="#222", lw=.9, zorder=4)
    ax.bar(k[~up], np.maximum(o - c, mn)[~up], lw, c[~up], color="#555", edgecolor="#222", lw=.9, zorder=4)
    ax.set_xlim(a - 1, b + 1); ax.grid(axis="y", alpha=.25)


def ticks(ax, x, a, b, n=6):
    idx = list(range(a, b, max(1, (b - a) // n)))
    ax.set_xticks(idx, [(x.end.iat[i] + JST).strftime("%m/%d %H:%M") if x is not None else "" for i in idx], fontsize=13)


def head(name, p, what):
    return f"{name} {what}　{'買い' if p['sg'] > 0 else '売り'}を検討　判断の時刻 {(p['T'] + JST):%Y-%m-%d %H:%M}（{'大きい波' if p['size'] == 'BIG' else '小さい波'}）"


# ---------------- 1 ろうそく足 ----------------
def pic_candle(name, X, p, V):
    B = I.cut({k: X[k] for k in ("M5", "M15")}, p["T"]); sg = p["sg"]
    fig = new(head(name, p, "ろうそく足の型"))
    for row, tf in enumerate(("M15", "M5")):
        x = B[tf]; a_ = I.atr(x); n = 20; a, b = len(x) - n, len(x)
        y0 = .53 if row == 0 else .075
        ax = fig.add_axes([.055, y0, .50, .375]); candles(ax, x, a, b); ticks(ax, x, a, b, 5)
        ax.set_title(f"{NAME[tf]}（直近{n}本。右端の青い帯の足が判断に使う足）", fontsize=17)
        lo, hi = x.l.iloc[a:b].min(), x.h.iloc[a:b].max(); r = hi - lo
        ax.set_ylim(lo - .08 * r, hi + .16 * r)
        ax.axvspan(b - 1.5, b - .5, color="#cde", zorder=0)
        shown = []
        for z in p["zones"]:
            if z["hi"] >= lo and z["lo"] <= hi:
                ax.axhspan(z["lo"], z["hi"], color="#fd8", alpha=.35, zorder=1)
                shown.append(z["name"])
        if shown:
            ax.set_title(f"{NAME[tf]}（直近{n}本。青=判断の足。黄=根拠の帯: {'、'.join(shown)}）", fontsize=16)
        found = [I.candle(x, i, a_) for i in range(a, b)]
        found = [k for k in found if k["names"]][-13:]      # 表に入る数まで(新しい方)
        for q, k in enumerate(found):
            ax.text(k["i"], k["h"] + .02 * r + (.055 * r if q and found[q - 1]["i"] == k["i"] - 1 and q % 2 else 0), NUM[q], fontsize=15, ha="center", va="bottom", color="#06c", zorder=7)
        rows = [(f"{NAME[tf]}で名前の付いた足（新しい13本まで。数字はATRの何倍か）", "#000", 16)]
        for q, k in enumerate(found):
            rows.append((f"{NUM[q]} {(k['time']):%H:%M} {'・'.join(k['names'])}｜実体{k['body']:.1f} 上ヒゲ{k['uw']:.1f} 下{k['lw']:.1f}", "#000" if k["i"] < b - 1 else "#06c", 13))
        k = I.candle(x, b - 1, a_)
        rows.append((f"判断の足: {'・'.join(k['names']) or '名前なし'}｜{'陽線' if k['colour'] > 0 else '陰線' if k['colour'] < 0 else '同値'} 実体{k['body']:.2f} 上ヒゲ{k['uw']:.2f} 下ヒゲ{k['lw']:.2f}（ATR={k['atr_pips']:.1f}pips）→ 確認足: {'○' if I.confirm(k, sg) else '×'}", "#06c", 14))
        panel(fig, [.57, y0 - .02, .42, .41], rows, fs=14, chars=66)
    k40 = V["K40"]
    fig.text(.57, .945, f"K41 型あり: {VAL[V['K41']['value']]}　K42 確認足: {VAL[V['K42']['value']]}　K40 帯の中の反転: {VAL[k40['value']]}" +
             ("（帯なし）" if not p["zones"] else ""), fontsize=17, color="#000", va="top")
    fig.text(.012, .945, "確認足=向きの色で実体 ATR×1.0以上・逆の長いヒゲなし（資料）。大陽線/大陰線=実体 ATR×2以上（資料）", fontsize=14, va="top")
    save(fig, f"{name}_candle")


# ---------------- 2 帯・線・抜け・戻り ----------------
def hline(ax, y, col, text, ls="-", x=None):
    ax.axhline(y, color=col, ls=ls, lw=1.6, zorder=2)


def rlabels(ax, items_, fs=13):
    lo, hi = ax.get_ylim(); gap = (hi - lo) * .075
    items_ = sorted(items_); pos = [min(max(v, lo), hi) for v, *_ in items_]
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i - 1] + gap)
    if pos and pos[-1] > hi:
        pos[-1] = hi
        for i in range(len(pos) - 2, -1, -1):
            pos[i] = min(pos[i], pos[i + 1] - gap)
    for (v, s, col), y in zip(items_, pos):
        note = s + ("（図の上）" if v > hi else "（図の下）" if v < lo else "")
        ax.annotate(note, xy=(1.0, min(max(v, lo), hi)), xytext=(1.015, y), xycoords=ax.get_yaxis_transform(), textcoords=ax.get_yaxis_transform(),
                    fontsize=fs, color=col, va="center", arrowprops=dict(arrowstyle="-", color=col, lw=.8), annotation_clip=False)


def pic_break(name, X, p, V):
    B = I.cut({k: X[k] for k in ("M15", "H1", "H4")}, p["T"]); sg = p["sg"]
    fig = new(head(name, p, "帯・線・抜け・戻り"), (19, 14))
    # 上: 上位足
    d = B[p["dtf"]]; w = p["win"]; off = len(d) - len(w); a, b = max(0, len(d) - 150), len(d)
    ax = fig.add_axes([.05, .545, .44, .36]); candles(ax, d, a, b); ticks(ax, d, a, b, 5)
    ax.set_title(f"{NAME[p['dtf']]}：帯(K09)・持ち主の線(K20)・損切りと利確(K52/54)", fontsize=16)
    lo, hi = d.l.iloc[a:b].min(), d.h.iloc[a:b].max(); r = hi - lo; ax.set_ylim(lo - .08 * r, hi + .08 * r)
    lab = []
    for z in p["zones"]:
        ax.axhspan(z["lo"], z["hi"], color="#fd8", alpha=.45, zorder=1); lab.append(((z["lo"] + z["hi"]) / 2, "帯:" + z["name"], "#850"))
    owner = I.owner_lines(w, sg, p["A"])
    low = (w.l if sg > 0 else w.h).values
    if len(w) > 20:
        s0 = int(np.argmin(sg * low))
        def draw(e, col, lw, ls="-", z=2.5):
            sl = (low[e] - low[s0]) / (e - s0); j = np.array([s0, len(w) - 1])
            ax.plot(j + off, low[s0] + sl * (j - s0), color=col, lw=lw, ls=ls, zorder=z)
        for c in owner[::max(1, len(owner) // 40)]:
            draw(c["e"], "#bbb", .8, z=1.5)
        if owner:
            best = max(owner, key=lambda c: (c["sl"], c["e"])); draw(best["e"], "#06c", 2.2, "--", 5)
        if p["trend"]:
            draw(p["trend"]["e"], "#c00", 2.0, z=5.5)
    hline(ax, p["structure"], "#080", "", ":"); lab.append((p["structure"], f"戻りの先 {p['structure']:.3f}", "#080"))
    hline(ax, p["price"], "#000", "", ":"); lab.append((p["price"], f"今 {p['price']:.3f}", "#000"))
    hline(ax, p["stop"], "#c00", ""); lab.append((p["stop"], f"損切り {p['stop']:.3f}", "#c00"))
    if p["target"] is not None:
        hline(ax, p["target"], "#06c", ""); lab.append((p["target"], f"利確 {p['target']:.3f}", "#06c"))
    else:
        lab.append((hi + r, "利確の値なし", "#06c"))
    rlabels(ax, lab)
    fig.text(.05, .512, "灰=持ち主の規則だけで引ける線（最大40本を表示）　青点線=その中の一番急な線　赤=今のコードの線", fontsize=13)
    # 下: 抜けと戻り
    x = B[p["ttf"]]; n = len(x); br = V["K28"]["n"].get("抜けた番号")
    start = n - 70
    if br is not None:
        start = min(start, br - 25)
    if p["line_i"] is not None:
        start = min(start, p["line_i"] - 6)
    start = max(0, max(start, n - 150))
    ax = fig.add_axes([.05, .075, .44, .37]); candles(ax, x, start, n); ticks(ax, x, start, n, 5)
    ax.set_title(f"{NAME[p['ttf']]}：抜け(K27/28)・戻り(K43)・収束(K25)　薄紫=ためこみを見る12本", fontsize=16)
    lo, hi = x.l.iloc[start:n].min(), x.h.iloc[start:n].max(); r = hi - lo; ax.set_ylim(lo - .16 * r, hi + .14 * r)
    lab = []
    if p["line"] is not None:
        hline(ax, p["line"], "#000", ""); lab.append((p["line"], f"抜けを見る線 {p['line']:.3f}", "#000"))
        if p["line_i"] >= start:
            ax.plot(p["line_i"], p["line"], "o", ms=10, mfc="none", mec="#000", zorder=6)
    for line, col, s in ((p["upper"], "#80a", "収束の上の線"), (p["lower"], "#a60", "収束の下の線")):
        if line is None:
            continue
        j = np.array([max(line[0], start), n - 1]); ax.plot(j, [I.line_at(line, v) for v in j], color=col, lw=1.8, ls="--", zorder=5)
        lab.append((I.line_at(line, n - 1), s, col))
    pre = V["K27"]["n"].get("前12本の始め番号")
    if pre is not None and pre >= start:
        ax.axvspan(pre - .5, pre + 11.5, color="#dde", alpha=.6, zorder=0)
    if br is not None and br >= start:
        ax.annotate("抜けた足", xy=(br, x.h.iat[br] if sg > 0 else x.l.iat[br]), xytext=(br - 1, hi + .07 * r), fontsize=14, ha="right", color="#c00",
                    arrowprops=dict(arrowstyle="->", color="#c00"), zorder=8)
        if br + 1 < n:
            ax.annotate("次の足", xy=(br + 1, x.h.iat[br + 1] if sg > 0 else x.l.iat[br + 1]), xytext=(br + 3, hi + .07 * r), fontsize=14, color="#06c",
                        arrowprops=dict(arrowstyle="->", color="#06c"), zorder=8)
    rlabels(ax, lab)
    ax.axvline(n - .5, color="#888", lw=1)
    # 右: 数字
    k9, k20, k25, k27, k28, k43 = (V[q] for q in ("K09", "K20", "K25", "K27", "K28", "K43"))
    m = lambda b: "？" if b is None else "○" if b else "×"
    rows = [(f"K09 根拠の帯に届いたか → {VAL[k9['value']]}", "#000", 17),
            (f"戻りの先 {k9['n']['戻りの先']}。帯の外へ: " + ("、".join(f"{k} {v}pips" for k, v in k9['n']['帯の外へpips'].items()) or "帯の入力なし"), "#333", 14),
            (f"K20 持ち主の線が消えていないか → {VAL[k20['value']]}", "#000", 17),
            (f"持ち主の規則だけ {k20['n']['持ち主の規則だけの本数']}本 → 今の条件 {k20['n']['追加条件の後の本数']}本（{k20['n'].get('理由', '')}）", "#333", 14),
            (f"K25 収束の中か（中なら入らない）→ {VAL[k25['value']]}", "#000", 17)]
    q = k25["n"]
    rows.append((f"収束している{m(q.get('収束している'))}　2本の線の中{m(q.get('線の中'))}　どちらか抜けた{m(q.get('どちらか抜けた'))}　幅 {q.get('幅pips_始め')}→{q.get('幅pips_今')}pips", "#333", 14))
    q = k27["n"]
    if "印1_ためこみ" in q:
        rows += [(f"K27 抜けの3つの印 → {VAL[k27['value']]}" + ("" if q.get("抜けた後か") else "（まだ抜けていない。今の形を見た）"), "#000", 17),
                 (f"印1 ためこみ{m(q.get('印1_ためこみ'))}（切り上げ/下げ{m(q.get('切り上げ下げ'))} 幅が広がらない{m(q.get('値幅が広がらない'))} 線まで{q.get('線までATR')}ATR 12本の一番遠い所{q.get('線から一番離れたATR')}ATR・3以内）", "#333", 14),
                 (f"印2 上位足と同じ向き{m(q.get('印2_上位足と同じ'))}　印3 線の近くに山谷（損切りの推定）{m(q.get('印3_先に損切り_推定'))}", "#333", 14)]
    else:
        rows.append((f"K27 抜けの3つの印 → {VAL[k27['value']]}（{q.get('理由')}）", "#000", 17))
    rows += [
             (f"K28 実体で ATR×0.3 以上抜け＋次の足も → {VAL[k28['value']]}", "#000", 17)]
    q = k28["n"]
    if q.get("抜けた足") == "48本より前":
        rows.append(("線はもっと前（48本より前）に抜けていた。今の抜けとしては読まない", "#333", 14))
    elif q.get("抜けた番号") is not None:
        rows.append((f"抜けた足 {q['抜けた足']}　抜け幅 {q['抜け幅ATR']}ATR　次の足の終値が先へ{m(q.get('次の足が先へ'))}" + ("　今は線の内側へ戻った" if q.get("今は線の内側へ戻った") else ""), "#333", 14))
    else:
        rows.append((f"抜けた足なし。今の終値は線の先へ {q.get('今の終値の先ATR')}ATR（マイナス=まだ手前）", "#333", 14))
    q = k43["n"]
    rows.append((f"K43 戻り（第2波）の条件 → {VAL[k43['value']]}　入り方: {q.get('entry_strategy')}", "#000", 17))
    if "深さATR" in q:
        rows.append((f"戻り{q['戻り回数']}回　深さ{q['深さATR']}ATR（資料0.3〜1.0）　反発{m(q['反発した'])}", "#333", 14))
    elif "ネックまで残りATR" in q:
        rows.append((f"ネックまで戻っていない（残り {q['ネックまで残りATR']}ATR）", "#333", 14))
    rows += [(f"K52 入る前に損切りと利確を記録 → {VAL[V['K52']['value']]}" + ("（利確の値がない）" if p["target"] is None else ""), "#000", 17),
             (f"K54 損切りは形の値段が基準 → {VAL[V['K54']['value']]}（戻りの先の{V['K54']['n']['基準の先pips']}pips先）", "#000", 17),
             ("抜けを見る線と収束の2本は見本の入力（AIの仮定 A31）。向き・帯・損切り・利確は別の作業の値をそのまま使用。", "#a50", 14)]
    panel(fig, [.645, .06, .345, .87], rows, fs=15, chars=50)
    save(fig, f"{name}_break")


# ---------------- 3 指標 ----------------
def pic_ind(name, X, p, V):
    x = I.cut({p["dtf"]: X[p["dtf"]]}, p["T"])[p["dtf"]]; Ind = I.indicators(x); n = len(x); a = n - 110
    fig = new(head(name, p, "インジケーター(補助)"))
    j = np.arange(a, n)
    ax = fig.add_axes([.055, .48, .55, .43]); candles(ax, x, a, n); ticks(ax, x, a, n, 6)
    ax.set_title(f"{NAME[p['dtf']]}：青=SMA20　橙=SMA75　灰の帯=ボリンジャー±2σ　点線=±1σ", fontsize=16)
    ax.plot(j, Ind["s20"].iloc[a:], color="#06c", lw=2, zorder=5); ax.plot(j, Ind["s75"].iloc[a:], color="#e80", lw=2, zorder=5)
    ax.fill_between(j, Ind["dn"].iloc[a:], Ind["up"].iloc[a:], color="#999", alpha=.18, zorder=1)
    for k in ("up1", "dn1"):
        ax.plot(j, Ind[k].iloc[a:], color="#777", lw=.9, ls=":", zorder=2)
    ax2 = fig.add_axes([.055, .275, .55, .15]); ax2.set_title("MACD（黒）・シグナル（赤）・ヒストグラム（灰）", fontsize=15)
    ax2.bar(j, Ind["his"].iloc[a:], color="#aaa"); ax2.plot(j, Ind["mac"].iloc[a:], color="#000"); ax2.plot(j, Ind["sig"].iloc[a:], color="#c00")
    ax2.axhline(0, color="#555", lw=.8); ax2.set_xlim(a - 1, n + 1); ax2.set_xticks([])
    ax3 = fig.add_axes([.055, .075, .55, .15]); ax3.set_title("RSI（70と30の線）", fontsize=15)
    ax3.plot(j, Ind["rsi"].iloc[a:], color="#000"); ax3.set_ylim(0, 100); ax3.set_yticks([30, 50, 70]); ax3.set_xlim(a - 1, n + 1)
    for v in (30, 70):
        ax3.axhline(v, color="#c00", lw=.9, ls="--")
    ticks(ax3, x, a, n, 6)
    q = V["K45"]["n"]; m = lambda b: "？" if b is None else "○" if b else "×"
    v = V["K45"]["value"]; s = V["K44"]["n"]
    rows = [(f"相場の状態: {q['状態']}", "#000", 22),
            (f"ボリンジャー幅の順位 {q.get('幅の順位')}%（20%以下=スクイーズ）。平均線の並び: {q.get('平均線の並び')}（そろえばトレンド）。48本の進み具合 {q.get('進み具合')}（0.20以下=レンジ）。この分け方はAIの仮定 A22。", "#a50", 14),
            (f"読み方: {q['読み方']}", "#000", 17),
            (f"RSI {q['RSI']}　MACD {q['MACD']}　シグナル {q['シグナル']}　ヒスト {q['ヒスト']}", "#333", 15),
            (f"MACDが向きの側: ゼロ線{m(q['MACDの3点']['ゼロ線の側'])}　クロス{m(q['MACDの3点']['クロスの側'])}　ヒストグラムの変化{m(q['MACDの3点']['ヒストグラム変化'])}", "#333", 15),
            (f"ボリンジャー: {q['ボリンジャー']}", "#333", 15),
            (f"平均線が向き（終値がSMA20の側＋傾き）: {m(q['平均線が向き'])}", "#333", 15),
            (f"K45 {'買い' if p['sg'] > 0 else '売り'}に味方か → {'味方' if v == 'yes' else '逆' if v == 'no' else '不明（使わない）'}", "#000", 20),
            (f"K44 指標だけが理由になっていないか → {VAL[V['K44']['value']]}", "#000", 20),
            (f"指標以外の賛成: {'、'.join(s['指標以外の賛成']) or 'なし'}", "#333", 15),
            (f"5軸の数: 指標あり {s['五軸の数_指標あり']} / 指標なし {s['五軸の数_指標なし']}（指標で見送り・候補が変わる: {'はい' if s['指標で区分が変わる'] else 'いいえ'}）", "#333", 15)]
    panel(fig, [.64, .08, .35, .84], rows, fs=15, chars=48)
    save(fig, f"{name}_ind")


# ---------------- 4 指標発表・ファンダ ----------------
def pic_event(name, X, p, V, events):
    T = p["T"]; x = I.cut({"M15": X["M15"]}, T)["M15"]
    fig = new(head(name, p, "指標発表とファンダ"), (18, 12))
    t0, t1 = T - pd.Timedelta("24h"), T + pd.Timedelta("24h")
    ax = fig.add_axes([.06, .47, .91, .40])
    y = x[(x.end >= t0)]
    hrs = lambda t: (t - T).total_seconds() / 3600
    xs = [hrs(t) for t in y.end]
    ax.plot(xs, y.c, color="#000", lw=1.4)
    ax.set_xlim(-24, 24); ax.axvspan(0, 24, color="#eee", zorder=0); ax.axvline(0, color="#c00", lw=2)
    ax.set_title("前後24時間（黒=15分足の終値。右の灰色は判断の後なので値段は描かない。予定の時刻だけ）", fontsize=16)
    ax.set_xticks(range(-24, 25, 6), [(T + JST + pd.Timedelta(hours=h)).strftime("%m/%d %H:%M") for h in range(-24, 25, 6)], fontsize=14)
    if len(y):
        lo, hi = y.c.min(), y.c.max(); r = max(hi - lo, .2); ax.set_ylim(lo - .1 * r, hi + .75 * r)
    else:
        lo, r = 0, 1; ax.set_ylim(0, 1)
    ev = events[(events.utc >= t0) & (events.utc <= t1)]
    groups = {}
    for e in ev.itertuples():
        groups.setdefault(e.utc, []).append(e.type + ("" if e.high else "(参考)"))
    for i, (t, names) in enumerate(sorted(groups.items())):
        h = hrs(t)
        ax.axvspan(h - 1, h + 1, color="#f99", alpha=.4, zorder=1); ax.axvline(h, color="#900", lw=1)
        ax.text(min(max(h, -21), 21), ax.get_ylim()[1] - (ax.get_ylim()[1] - ax.get_ylim()[0]) * (.07 + .11 * (i % 3)), "・".join(names) + f" {(t + JST):%H:%M}",
                fontsize=14, ha="center", color="#900", bbox=dict(fc="white", ec="#900"), zorder=6)
    ax.text(.25, ax.get_ylim()[0] + .03 * (ax.get_ylim()[1] - ax.get_ylim()[0]), "判断の時刻", color="#c00", fontsize=14)
    if not groups:
        ax.text(12, sum(ax.get_ylim()) / 2, "この48時間に表の発表なし\n（表に無い種類は分からない）", ha="center", fontsize=17, color="#900")
    fig.text(.06, .425, "赤い帯=発表の前後60分（資料: この中は新しく入らない）", fontsize=15, color="#900")
    k1, k2, k3, k5 = (V[q] for q in ("K01", "K02", "K03", "K05"))
    n = k1["n"]
    left = [(f"K01 ファンダの大きな向きは味方か → {VAL[k1['value']]}（金利だけで判定 A01）", "#000", 17),
            (f"米10年-日10年の差 {n.get('金利差')}　20営業日で {n.get('金利差20日変化')}", "#000", 15),
            (f"米2年 {n.get('米2年')}（20日 {n.get('米2年20日変化')}）　米中銀 直近FOMC: {n.get('米中銀_直近FOMC')} ({n.get('FOMC日', '')})", "#333", 15),
            (f"S&P500の20日変化 {n.get('SP500の20日変化%')}%（表示だけ）", "#333", 15),
            ("データなし: 日銀の姿勢・要人発言・通貨の強さ・DXY・VIX", "#a00", 15)]
    panel(fig, [.04, .045, .46, .355], left, fs=15, chars=66)
    q = k3["n"]
    right = [(f"K02 予定表はもれなくそろっているか → {VAL[k2['value']]}", "#000", 17),
             ("ある: FOMC・日銀(会合終了時刻)・ECB・英中銀・米CPI・雇用統計・ISM・小売", "#333", 14),
             ("データなし: PCE・GDP・要人発言・日本の経済指標", "#a00", 14),
             (f"K03 前後60分に高インパクト指標 → {'ある（入らない）' if k3['value'] == 'yes' else '不明（表の中にはない）'}", "#000", 17),
             ("24時間以内の直前の発表: " + ("なし" if q['直前の発表は何分前'] is None else f"{q['直前の発表は何分前']}分前") + " / 次: " + ("なし" if q['次の発表は何分後'] is None else f"{q['次の発表は何分後']}分後"), "#333", 14),
             (f"K05 円を売る向き(買い)は禁止か → {VAL[k5['value']]}", "#000", 17),
             (f"値段 {k5['n']['値段']}　介入警戒帯 158〜162まで {k5['n']['帯までpips']}pips。{k5['n']['理由']}。要人発言データなし", "#333", 14)]
    panel(fig, [.53, .045, .45, .355], right, fs=15, chars=64)
    save(fig, f"{name}_event")


# ---------------- 5 チェック表 ----------------
def pic_check(name, X, p, V):
    fig = new(head(name, p, "チェック表"), (18, 13))
    col = {"○": "#060", "×": "#c00", "？": "#777"}

    def table(y, title, rows, x0, xm, xn, fs=16, step=.0335):
        fig.text(x0, y, title, fontsize=19, va="top"); y -= .045
        for label, mk, note in rows:
            fig.text(x0, y, label, fontsize=fs, va="top"); fig.text(xm, y, mk, fontsize=fs + 5, va="top", color=col[mk])
            if note:
                fig.text(xn, y, note, fontsize=fs - 2, va="top", color="#333")
            y -= step
        return y
    it = V["K47"]["n"]
    y = table(.93, f"コンフルエンス8項目(K47)　○{it['賛成']} ×{it['反対']} ？{it['不明']}", [(k, m, t) for k, (m, t) in it["項目"].items()], .015, .19, .22)
    h = V["K48"]["value"] == "yes"
    fig.text(.015, y - .008, "K48 → " + (f"見送り（反対あり: {'、'.join(V['K48']['n']['反対の項目'])}）" if h else "反対なし（割れていない）"), fontsize=17, va="top", color="#c00" if h else "#000")
    q = V["K50"]["n"]
    notes = dict(zip(q["質問"], [f"ダウ {['下', '不明', '上'][p['dow_dir'] + 1]}", "戻りの先が帯に届いた" if V["K09"]["value"] == "yes" else "帯に届いていない(K09)",
                                f"上位{['下', '不明', '上'][p['htf_dir'] + 1]} / 下位{['下', '不明', '上'][p['ltf_dir'] + 1]}", V["K45"]["n"]["ボリンジャー"],
                                ("役割が変わった帯あり" if p["flip"] else "") or ("反転の足あり" if V["K47"]["n"]["項目"]["ローソク足の反応"][0] == "○" else "どちらもなし"),
                                f"損切り {p['stop']:.3f}"]))
    y2 = table(.93, f"入る前の6つの質問(K50) → {q['判定']}", [(k, m, notes[k]) for k, m in q["質問"].items()], .50, .79, .82)
    a = V["K49"]["n"]
    an = {"ダウ理論": "K47のダウと同じ", "ライン分析": "帯に届いたか(K09)", "移動平均線": "終値がSMA20の側＋傾き", "オシレーター": f"状態={V['K45']['n']['状態']}", "プライスアクション": "直前の5分/15分の反転の足"}
    y = table(.53, f"5軸(K49)　○{a['数']}個（？も入れると最大{a['不明を足すと']}）→ {a['区分']}", [(k, m, an[k]) for k, m in a["軸"].items()], .015, .19, .22)
    fig.text(.015, y - .008, "2以下=見送り　3〜4=採用候補　5=本命（資料）", fontsize=15, va="top")
    k38 = V["K38"]["n"]
    rows = [(f"K38 この場面で見つかった形: {'、'.join(k38['見つかった形']) or 'なし'}（認識できるのは {k38['認識できる種類']}）", "#000", 17)]
    rows += [(f"{'・' if s != '未作成' else '×'}{a_}: {s}", "#000" if s != "未作成" else "#a00", 14) for a_, s, _ in I.SETUPS]
    rows += [(f"K59 振り返り表: 欄は用意（{len(I.REVIEW)}項目）。結果を見ないので中身は空。", "#000", 15),
             (f"K44 指標だけが理由でないか: {VAL[V['K44']['value']]}　K52 損切り利確を先に記録: {VAL[V['K52']['value']]}　K54 形の値段の損切り: {VAL[V['K54']['value']]}", "#000", 15)]
    panel(fig, [.50, .05, .49, .50], rows, fs=15, chars=72)
    fig.text(.015, .07, "○=賛成/はい　×=反対/いいえ　？=不明（データや入力がなく決められない）", fontsize=15)
    fig.text(.015, .04, "上位足の向き・ダウ・帯・型・損切りは別の作業の値（正しさはこの表では確かめていない）", fontsize=14, color="#a50")
    save(fig, f"{name}_check")


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    out, events, macro = S.all_scenes()
    a, b = (int(argv[0]), int(argv[1])) if argv else (0, len(out))
    for name, size, k, X, p, V in out[a:b]:
        pic_candle(name, X, p, V); pic_break(name, X, p, V); pic_ind(name, X, p, V); pic_event(name, X, p, V, events); pic_check(name, X, p, V)
        print(name, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
