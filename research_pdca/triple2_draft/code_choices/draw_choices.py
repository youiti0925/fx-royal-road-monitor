"""3つの決めごとの候補を切り替えて、絵と件数を出す(THREE_CHOICES.md)。

研究のコード(research_pdca/triple2/code)は読み込むだけで、変えない。どれを選ぶかはここでは決めない。
判断の足より後は読まない・描かない。成績・その後の値動きは計算しない。

使い方:
  python draw_choices.py pics            絵を choices/ に出す
  python draw_choices.py check           見本1枚目の線が変わるかを確かめる
  python draw_choices.py counts KEY...   期間全体で残る判断の足・型の数(KEY: base 1A 1B 1C 2A 2B 2C 3A 3B 3C)
案の記号: A=イ、B=ロ、C=ハ。
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "choices"
sys.path.insert(0, str(HERE.parents[1] / "triple2" / "code"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd

from common import Params, dow_states, pivot_flags, push_pivot
from find_scenes import Side, Walker, prepare

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
plt.rcParams["axes.unicode_minus"] = False

P = Params()
BARS, STATES, IX = prepare(P)
SCENES = pd.read_csv(HERE.parent / "scenes.csv").set_index("scene_id", drop=False)
LETTER = {"A": "イ", "B": "ロ", "C": "ハ"}
JA = {"up": "上昇", "down": "下降", "range": "レンジ", "unknown": "不明"}


# ---------------------------------------------------------------- 点2: 4時間足の向き
def push_states(d, k):
    """2-イ(k=5)・2-ロ(k=10): 押し安値・戻り高値を終値で割るまで続く。割れた足の位置も返す。
    押し安値 = 今の向きの一番高い値を付けた足より前の、直近の谷。
    山と谷は研究の並べ方(S05: 交互にする。同じ種類が続いたら端だけ残す)を使う。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    snaps = dow_states(d, k)[1]
    st, flips, out = "unknown", [], []
    ext = None              # 今の向きの端の足
    last_h = last_l = None
    for i in range(len(d)):
        highs = [p[1] for p in snaps[i] if p[0] == "H"]
        lows = [p[1] for p in snaps[i] if p[0] == "L"]
        if st == "unknown":
            up = highs and c[i] > h[highs[-1]]
            dn = lows and c[i] < l[lows[-1]]
            if up or dn:
                st = "up" if up else "down"
                ext = i
        elif st == "up":
            if h[i] > h[ext]:
                ext = i
            p = next((x for x in reversed(lows) if x < ext), None)
            if p is not None and c[i] < l[p]:
                st = "down"
                ext = ext + int(np.argmin(l[ext:i + 1]))
                flips.append((i, l[p], "down"))
        else:
            if l[i] < l[ext]:
                ext = i
            p = next((x for x in reversed(highs) if x < ext), None)
            if p is not None and c[i] > h[p]:
                st = "up"
                ext = ext + int(np.argmax(h[ext:i + 1]))
                flips.append((i, h[p], "up"))
        out.append(st)
    return np.array(out), flips


def step_states(d, k):
    """2-ハ: 直近の山2つと谷2つの切り上げ・切り下げだけ(割れの上書きなし)。"""
    _, snaps = dow_states(d, k)
    out = []
    for s in snaps:
        hs = [p[2] for p in s[-6:] if p[0] == "H"][-2:]
        ls = [p[2] for p in s[-6:] if p[0] == "L"][-2:]
        if len(hs) < 2 or len(ls) < 2:
            out.append("unknown")
        elif hs[1] > hs[0] and ls[1] > ls[0]:
            out.append("up")
        elif hs[1] < hs[0] and ls[1] < ls[0]:
            out.append("down")
        else:
            out.append("range")
    return np.array(out)


H4 = BARS["H4"]
DIR = {"base": (STATES["H4"][0], [], P.k_htf)}
for key, k in (("2A", P.k_htf), ("2B", 10)):
    s, f = push_states(H4, k)
    DIR[key] = (s, f, k)
DIR["2C"] = (step_states(H4, P.k_htf), [], P.k_htf)


# ---------------------------------------------------------------- 点1: 始点
SNAP10 = {}


def snap10(S):
    if S.sign not in SNAP10:
        d = S.b["H4"]
        SNAP10[S.sign] = dow_states(d, 10)[1]
    return SNAP10[S.sign]


def start_index(S, j, rule):
    """4時間足の j まで見て、始点の4時間足の位置(反対側は符号を反対にした値で同じ決まり)。"""
    low = S.H4_l
    if rule == "1C":
        a = max(0, j - P.bars_h4 + 1)
        return a + int(np.argmin(low[a:j + 1]))
    if rule in ("base", "1B"):
        snap = S.snap["H4"][j] if rule == "base" else snap10(S)[j]
        lows = [p for p in snap if p[0] == "L"]
        if not lows:
            return None
        x = len(lows) - 1
        while x > 0 and lows[x - 1][2] < lows[x][2]:
            x -= 1
        return lows[x][1]
    # 1A: 今の向きに変わる前、反対の向きだった所から、今の向きになった足まで
    st = S.state["H4"]          # mirror 済み: 今の向き = "up"、反対 = "down"
    k = j
    while k >= 0 and st[k] != "down":
        k -= 1
    if k < 0:
        return None
    a = k
    while a > 0 and st[a - 1] == "down":
        a -= 1
    e = k + 1
    while e < j and st[e] != "up":
        e += 1
    e = min(e, j)
    return a + int(np.argmin(low[a:e + 1]))


def wave_from(S, t, j, i0):
    """find_scenes.Walker.wave の「端」の計算と同じ(始点の決め方だけ外から渡す)。"""
    if i0 is None:
        return None
    start = S.H4_l[i0]
    x0, x1 = IX["lo5"][S.side][i0], IX["last5_of_h4"][i0] + 1
    if x1 > x0 + 1:
        end5 = x0 + 1 + int(np.argmax(S.M5_h[x0 + 1:x1]))
        end, e4 = S.M5_h[end5], i0
    else:
        end5, end, e4 = x0, start, i0
    if j > i0:
        n4 = i0 + 1 + int(np.argmax(S.H4_h[i0 + 1:j + 1]))
        if S.H4_h[n4] > end:
            end, e4, end5 = S.H4_h[n4], n4, IX["hi5"][S.side][n4]
    a = IX["last5_of_h4"][j] + 1
    if a <= t:
        seg = S.M5_h[a:t + 1]
        if seg.max() > end:
            end5 = a + int(np.argmax(seg))
            end, e4 = S.M5_h[end5], j + 1
    if end <= start:
        return None
    rng = end - start
    return dict(start4=int(i0), end4=int(e4), end5=int(end5), start=start, end=end,
                l382=end - .382 * rng, l50=end - P.fib_lo * rng, l618=end - P.fib_hi * rng,
                l786=end - P.fib_end * rng)


# ---------------------------------------------------------------- 点3: 型の最低条件
def shape_measure(line, kind, pts, lows, neck_mean, pre_high, atr4):
    """買いの向きにそろえた値で型を測る。line=(x0,y0,傾き)、pts=谷の足、lows=谷の値段、pre_high=(足,値段)か None。"""
    x0, y0, sl = line
    neck = lambda x: y0 + sl * (x - x0)
    # 高さ: 三尊は頭の所のネックの線から頭まで。ダブル・トリプルはネックの点の平均から一番低い谷まで
    # (線を型の外へのばすと、斜めの時に高さが0に近くなって比が壊れるため)
    m = 1 if kind == "hs" else int(np.argmin(lows))
    height = (neck(pts[m]) if kind == "hs" else neck_mean) - lows[m]
    out = dict(height=height, h_atr4=height / atr4, neck=None, sym=None, three=None, rising=False,
               pre=None, pre_ok=False)
    if kind == "hs":
        out["sym"] = abs(lows[0] - lows[2]) / height
    if kind == "triple":
        out["three"] = (max(lows) - min(lows)) / height
        out["rising"] = lows[0] < lows[1] < lows[2]
    if pre_high is not None:
        out["pre"] = (pre_high[1], neck(pts[0]))
        out["pre_ok"] = pre_high[1] > neck(pts[0])
    return out


def judge(m, rule):
    """戻り値: 認めない理由の一覧(空なら認める)。"""
    why = []
    if not m["h_atr4"] >= 0.5:
        why.append("高さが足りない")
    if rule == "3C":
        return why
    lim = 0.25 if rule == "3A" else 0.5
    if m["neck"] is not None and m["neck"] > lim:
        why.append("ネックが斜め")
    if m["sym"] is not None and m["sym"] > lim:
        why.append("両肩の差")
    if rule == "3A" and m["three"] is not None and m["three"] > lim:
        why.append("3つの谷の差")
    if rule == "3B" and m["rising"]:
        why.append("谷が順に切り上がる")
    if rule == "3B" and m["three"] is not None and m["three"] > lim:
        why.append("3つの谷の差")
    if not m["pre_ok"]:
        why.append("型の前がネックの下")
    return why


def measure_pat(S, seq, pat, atr4):
    pts, necks = pat["pts"], pat["necks"]
    lows = [S.M5_l[i] for i in pts]
    pre = None
    for n in range(len(seq) - 1, -1, -1):
        if seq[n][1] == pts[0]:
            if n > 0 and seq[n - 1][0] == "H":
                pre = (seq[n - 1][1], seq[n - 1][2])
            break
    m = shape_measure(pat["line"], pat["kind"], pts, lows, np.mean([S.M5_h[i] for i in necks]), pre, atr4)
    if len(necks) == 2:
        m["neck"] = abs(S.M5_h[necks[1]] - S.M5_h[necks[0]]) / m["height"]
    return m, pre


class ChoiceWalker(Walker):
    rule1 = None
    rule3 = None

    def wave(self, t, j, dead_start):
        if self.rule1 is None:
            return super().wave(t, j, dead_start)
        S = self.S
        i0 = start_index(S, j, self.rule1)
        w = wave_from(S, t, j, i0)
        if w is None or i0 == dead_start:
            return None, dead_start
        if (S.H4_c[w["end4"] + 1:j + 1] < w["l786"]).any():
            return None, i0
        return w, dead_start

    def make_pattern(self, seq, t, a, start_from):
        pat = super().make_pattern(seq, t, a, start_from)
        if pat is None or self.rule3 is None:
            return pat
        m, _ = measure_pat(self.S, seq, pat, self.S.H4_atr[IX["H4"][t]])
        return None if judge(m, self.rule3) else pat


# ---------------------------------------------------------------- 件数(結果は見ない)
def counts(key):
    states = dict(STATES)
    if key in ("2A", "2B", "2C"):
        states["H4"] = (DIR[key][0], STATES["H4"][1])
    rows = []
    for sign in (1, -1):
        S = Side(BARS, sign, P, states)
        for stream in ("main", "q2"):
            w = ChoiceWalker(S, IX, Counter(), rows, stream)
            w.rule1 = key if key in ("1A", "1B", "1C") else None
            w.rule3 = key if key in ("3A", "3B", "3C") else None
            w.run()
    df = pd.DataFrame(rows).drop_duplicates(["stream", "decision_i", "side", "entry_kind"], keep="last")
    m = df[df.stream == "main"]
    out = dict(key=key, decision_bars=len(m),
               decision_bars_2reasons=int((~m.skip.str.contains("根拠が足りない")).sum()),
               shapes_in_place=int(m.pattern_id.nunique()),
               shapes_anywhere=int(df[df.stream == "q2"].pattern_id.nunique()))
    if key == "base" or key.startswith("2"):
        s = DIR[key][0]
        n = Counter(s)
        out["h4_bars"] = {JA[k]: int(v) for k, v in n.items()}
        out["h4_changes"] = int((s[1:] != s[:-1]).sum())
    print(json.dumps(out, ensure_ascii=False), flush=True)


# ---------------------------------------------------------------- 絵の共通
W_IN, DPI = 5.5, 200          # 横 1100 ピクセル
SIDES = {s: Side(BARS, s, P, STATES) for s in (1, -1)}


def jst(s, fmt="%y/%m/%d"):
    return (pd.Timestamp(s) + pd.Timedelta("9h")).strftime(fmt)


def candles(ax, d, up_c="#ffffff", dn_c="#333333"):
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    ax.vlines(x, d.l.values, d.h.values, color="#333", lw=0.6)
    ax.bar(x, np.maximum(abs(d.c - d.o).values, 0.002), bottom=np.minimum(d.o, d.c).values, width=0.75,
           color=np.where(up, up_c, dn_c), edgecolor="#333", lw=0.4)


def frame(title, note, top=0.85):
    fig = plt.figure(figsize=(W_IN, 6.2), dpi=DPI)
    fig.text(0.02, 0.985, title, fontsize=14, va="top", linespacing=1.3)
    fig.text(0.02, 0.012, "\n".join(note[:3]), fontsize=11.5, va="bottom", linespacing=1.45)
    ax = fig.add_axes([0.02, 0.18, 0.83, top - 0.18])
    ax.yaxis.tick_right()
    ax.tick_params(labelsize=10)
    return fig, ax


def xticks(ax, t, fmt):
    pos = np.linspace(len(t) * 0.08, len(t) * 0.92, 4).astype(int)
    ax.set_xticks(pos, [jst(t.iloc[i], fmt) for i in pos])


def tag(ax, x, y, text, color, dx, dy, fs=12):
    ax.plot([x], [y], "o", mfc="none", mec=color, ms=9, mew=2, zorder=6)
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", color=color, fontsize=fs, ha="center",
                va="center", zorder=9, annotation_clip=False,
                bbox=dict(fc="white", ec=color, alpha=0.93, pad=2),
                arrowprops=dict(arrowstyle="->", color=color, lw=1.2))


MANIFEST = []          # 絵の一覧(ページを作る時に読む): 点、場面、案、ファイル、ひとこと


def save(fig, name, q=None, scene_no=None, sid=None, labels=None, text=""):
    fig.savefig(OUT / name)
    plt.close(fig)
    if q:
        MANIFEST.append(dict(q=q, scene=scene_no, scene_id=sid, name=scene_name(sid), labels=labels, file=name, text=text))


def no_picture(q, scene_no, sid, labels, text):
    MANIFEST.append(dict(q=q, scene=scene_no, scene_id=sid, name=scene_name(sid), labels=labels, file=None, text=text))


def scene(sid):
    r = SCENES.loc[sid]
    sign = 1 if r.side == "long" else -1
    return r, sign, SIDES[sign], int(r.decision_i), int(r.h4_j)


def scene_name(sid):
    r = SCENES.loc[sid]
    return f"{jst(r.decision_close_utc)} {'買い' if r.side == 'long' else '売り'}の場面"


# ---------------------------------------------------------------- 点1の絵
T1 = {"1A": "4時間足の向きが変わる前の\n反対向きの間の一番端から", "1B": "大きい山谷(左右10本)の\n切り上げ(切り下げ)の最初から",
      "1C": "4時間足250本の中の\n一番端(最安値・最高値)から"}
ORDER_SAMPLES = ["S00017", "S00002", "S00032"]


def fourth_p1():
    idx = pd.read_csv(HERE.parent / "charts" / "index_samples.csv")
    rest = idx[~idx.scene_id.isin(ORDER_SAMPLES)].scene_id
    return max(rest, key=lambda s: SCENES.loc[s].decision_i)        # 日付が一番新しい見本(機械的)


def p1_scenes():
    return ORDER_SAMPLES + [fourth_p1()]


def side_with(sign, key):
    st = dict(STATES)
    st["H4"] = (DIR[key][0], STATES["H4"][1])
    return Side(BARS, sign, P, st)


def start_1a(sign, j, key):
    """1-イ の始点を、点2の案 key の向きで決める。その向きが場面の向きと違えば None(引けない)。"""
    S2 = side_with(sign, key)
    return start_index(S2, j, "1A") if S2.state["H4"][j] == "up" else None


def pics1():
    """1-イ は4時間足の向きで決まるので、点2の案イの向きで描く(点検役の直し。今の仮の向きは候補にないため)。
    同じ線になる案は1枚にまとめる。"""
    for n, sid in enumerate(p1_scenes(), 1):
        r, sign, S, t, j = scene(sid)
        waves = {"1A": wave_from(S, t, j, start_1a(sign, j, "2A")),
                 "1B": wave_from(S, t, j, start_index(S, j, "1B")),
                 "1C": wave_from(S, t, j, start_index(S, j, "1C"))}
        first = max(0, min([j - P.bars_h4 + 1] + [w["start4"] - 8 for w in waves.values() if w]))
        d = H4.iloc[first:j + 1]
        price = float(BARS["M5"].c.iloc[t])
        vals = [d.l.min(), d.h.max()] + [sign * w[k] for w in waves.values() if w for k in ("start", "end")]
        ylo, yhi = min(vals), max(vals)
        pad = (yhi - ylo) * 0.13
        if waves["1A"] is None:
            no_picture(1, n, sid, ["イ"], f"案イ: 点2の案イの向きでは、この場面の4時間足は{JA[DIR['2A'][0][j]]}。"
                       f"{'買い' if sign > 0 else '売り'}の向きの始点が決まらず、線は引けない(絵なし)。")
        groups = []
        for key, w in waves.items():
            if w is None:
                continue
            g = next((g for g in groups if waves[g[0]]["start4"] == w["start4"] and waves[g[0]]["end5"] == w["end5"]), None)
            groups.append([key]) if g is None else g.append(key)
        for g in groups:
            w = waves[g[0]]
            names = "・".join(LETTER[k[1]] for k in g)
            a, b = sign * w["start"], sign * w["end"]
            lo, hi = sorted((sign * w["l50"], sign * w["l618"]))
            where = "帯の中" if lo <= price <= hi else ("帯より上" if price > hi else "帯より下")
            dead = (S.H4_c[w["end4"] + 1:j + 1] < w["l786"]).any()
            head = T1[g[0]] if len(g) == 1 else "この場面ではどの案も同じ線\n(決まりは違うが、始点が同じ足になる)"
            title = f"点1 案{names}: {head}\n場面{n}/4  {scene_name(sid)}(4時間足)"
            note = [f"始点 {a:.3f}({jst(H4.t.iloc[w['start4']])}) → 端 {b:.3f}",
                    f"帯 {lo:.3f}〜{hi:.3f} / 今の値段 {price:.3f}({where})",
                    "78.6%を終値で越えた後(この波は終わり扱い)" if dead else "黄=50〜61.8% 紫の点線=フィボを引いた波"]
            text = ""
            if "1A" in g:
                note[2] = "案イの向きは点2の案イで決めた" + ("(78.6%を越えた後)" if dead else "")
                alt = wave_from(S, t, j, start_1a(sign, j, "2B"))
                text = "案イは点2の答えで変わる。絵は点2の案イの向き。点2が案ロなら" + (
                    "線は引けない。" if alt is None else f"始点は {sign * alt['start']:.3f}。")
            fig, ax = frame(title, note)
            candles(ax, d)
            right = len(d) + 2
            ax.set_xlim(-2, right)
            ax.set_ylim(ylo - pad, yhi + pad)
            sx, ex = w["start4"] - first, min(w["end4"] - first, len(d) - 0.3)
            ax.axhspan(lo, hi, color="#f5b800", alpha=0.35, lw=0)
            ax.plot([sx, ex], [a, b], "--", color="#7a2fb5", lw=2.2)
            for v, name in ((sign * w["l50"], "50"), (sign * w["l618"], "61.8"), (sign * w["l786"], "78.6")):
                ax.hlines(v, sx, right, color="#c00000" if name == "78.6" else "#8a6a00", lw=1.2)
                ax.text(0.01, v, name + "%", transform=ax.get_yaxis_transform(), fontsize=10, va="center",
                        color="#c00000" if name == "78.6" else "#6d5200",
                        bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.5), zorder=8)
            off = -24 if sign > 0 else 24
            tag(ax, sx, a, "①始点", "#7a2fb5", 24 if sx < len(d) * 0.2 else -24, off)
            tag(ax, ex, b, "②端", "#7a2fb5", -36, -off)
            ax.plot(len(d) - 0.3, price, "<", color="#1457c8", ms=10, zorder=8)
            xticks(ax, d.t, "%y/%m/%d")
            save(fig, f"q1_s{n}_{''.join(k[1] for k in g)}.png", 1, n, sid, [LETTER[k[1]] for k in g], text)


# ---------------------------------------------------------------- 点2の絵
T2 = {"2A": "押し安値(戻り高値)を終値で\n割るまで同じ向き(左右5本の山谷)",
      "2B": "押し安値(戻り高値)を終値で\n割るまで同じ向き(左右10本の山谷)",
      "2C": "山と谷の切り上げ・切り下げだけ\n(左右5本の山谷)"}
P2_SCENES = ["S00017", "S00027", "S00044", "S00059"]
BG = {"up": "#8fd19e", "down": "#f4a6a0", "range": "#d0d0d0", "unknown": "#ffffff"}


def pics2():
    for n, sid in enumerate(P2_SCENES, 1):
        r, sign, S, t, j = scene(sid)
        first = max(0, j - P.bars_h4 + 1)
        d = H4.iloc[first:j + 1]
        pad = (d.h.max() - d.l.min()) * 0.07
        for key in ("2A", "2B", "2C"):
            st, flips, k = DIR[key]
            L = key[1]
            now = JA[st[j]]
            mark_flip = key != "2C"
            note = [f"背景と下の帯: 緑=上昇 赤=下降 灰=レンジ",
                    f"青い●と線=山と谷(左右{k}本)" + (" 黒の縦点線×=割った足" if mark_flip else ""),
                    f"右端(判断の時)の向き: 【{now}】"]
            fig, ax = frame(f"点2 案{LETTER[L]}: {T2[key]}\n場面{n}/4  {scene_name(sid)}(4時間足)", note)
            ylo, yhi = d.l.min() - pad * 2.2, d.h.max() + pad * 3
            ax.set_ylim(ylo, yhi)
            ax.set_xlim(-1, len(d))
            seg = st[first:j + 1]
            a = 0
            for i in range(1, len(seg) + 1):
                if i == len(seg) or seg[i] != seg[a]:
                    ax.axvspan(a - 0.5, i - 0.5, color=BG[seg[a]], alpha=0.38, lw=0)
                    ax.axvspan(a - 0.5, i - 0.5, 0, 0.075, color=BG[seg[a]], lw=0)
                    if i - a >= 26:
                        ax.text((a + i) / 2, 0.037, JA[seg[a]], transform=ax.get_xaxis_transform(), fontsize=11,
                                ha="center", va="center", zorder=8)
                    a = i
            candles(ax, d)
            sw = [p for p in dow_states(H4.iloc[:j + 1], k)[1][-1] if p[1] >= first]
            ax.plot([p[1] - first for p in sw], [p[2] for p in sw], "o-", color="#1457c8", ms=4.5, lw=0.8, zorder=6)
            if mark_flip:
                for i, level, to in flips:
                    if first <= i <= j:
                        ax.axvline(i - first, color="#111", lw=1, ls="--", zorder=4)
                        ax.plot(i - first, H4.c.iloc[i], "X", color="#111", ms=8, zorder=7)
            ax.annotate("判断\n" + now, (len(d) - 1, d.c.iloc[-1]), xytext=(len(d) - 1, yhi - pad * 0.4),
                        fontsize=12, ha="right", va="top", zorder=9,
                        bbox=dict(fc="white", ec="#111", pad=2), arrowprops=dict(arrowstyle="->", lw=1))
            xticks(ax, d.t, "%y/%m/%d")
            save(fig, f"q2_s{n}_{L}.png", 2, n, sid, [LETTER[L]], f"判断の時の向き: {now}")


# ---------------------------------------------------------------- 点3の絵
T3 = {"3A": "高さ+斜め・そろい方を4分の1まで\n+型の前がネックの外",
      "3B": "高さ+斜め・そろい方を半分まで\n+型の前がネックの外・切り上がり除く",
      "3C": "高さだけ\n(4時間足ATRの半分以上)"}
P3_SCENES = ["S00017", "S00022", "S00180", "S00258", "S00059", "S00087", "S00257"]


def scene_shape(sid):
    """場面の型を、買いの向きにそろえて測る。型の前の値段 = 最初の谷の前の、確定した直近の5分足の山。"""
    r, sign, S, t, j = scene(sid)
    pts = [i for i, _ in json.loads(r.points)]
    necks = [i for i, _ in json.loads(r.neck_points)]
    pat = dict(kind=r.pattern_kind, pts=pts, necks=necks,
               line=(int(r.neck_x0), sign * r.neck_y0, sign * r.neck_slope))
    k = P.k_m5
    a = max(0, pts[0] - 1500)
    hi, lo = pivot_flags(S.M5_h[a:t + 1], S.M5_l[a:t + 1], k)
    seq = []                # 件数を数える時と同じ並べ方(S05: 交互)
    for i in range(a, pts[0]):
        if hi[i - a]:
            push_pivot(seq, "H", i, S.M5_h[i])
        if lo[i - a]:
            push_pivot(seq, "L", i, S.M5_l[i])
    if seq and seq[-1][0] == "L":
        seq.pop()
    seq.append(("L", pts[0], S.M5_l[pts[0]]))
    m, pre = measure_pat(S, seq, pat, S.H4_atr[j])
    return pat, m, pre


def pics3():
    for n, sid in enumerate(P3_SCENES, 1):
        r, sign, S, t, j = scene(sid)
        pat, m, pre = scene_shape(sid)
        pts = pat["pts"]
        first = max(0, min(t - 80, (pre[0] if pre else pts[0]) - 12))
        d = BARS["M5"].iloc[first:t + 1]
        neck = lambda i: r.neck_y0 + r.neck_slope * (i - r.neck_x0)
        vals = [d.l.min(), d.h.max()]
        pad = (vals[1] - vals[0]) * 0.13
        names3 = {"double": ["1", "2"], "triple": ["1", "2", "3"], "hs": ["左肩", "頭", "右肩"]}[r.pattern_kind]
        mi = 1 if r.pattern_kind == "hs" else int(np.argmin([S.M5_l[i] for i in pts]))
        whys = {key: judge(m, key) for key in ("3A", "3B", "3C")}
        # 3案とも「認めない」形は1枚にまとめる(理由だけが違うので)
        todo = [("3A", "3B", "3C")] if all(whys.values()) else [("3A",), ("3B",), ("3C",)]
        edge = "上" if sign > 0 else "下"
        for g in todo:
            key = g[0]
            L = "".join(k[1] for k in g)
            names = "・".join(LETTER[k[1]] for k in g)
            why = whys[key]
            lim = 0.25 if key == "3A" else 0.5
            note = [f"高さ {m['height'] / P.pip:.0f}pips = 4時間足ATRの{m['h_atr4']:.2f}倍(下限0.5)"]
            parts = []
            if m["neck"] is not None:
                parts.append(f"ネックの差 {m['neck']:.2f}")
            if m["sym"] is not None:
                parts.append(f"肩の差 {m['sym']:.2f}")
            if m["three"] is not None:
                parts.append(f"3つの谷の差 {m['three']:.2f}" if sign > 0 else f"3つの山の差 {m['three']:.2f}")
            if len(g) == 3:
                note.append((" / ".join(parts) + "(上限 イ0.25 ロ0.5)") if parts else "ダブル(ネックは水平)")
                note.append(f"型の前の値段はネックより{edge}か: " + ("はい" if m["pre_ok"] else "いいえ"))
                title = f"点3 案イ・ロ・ハ: 3案とも「認めない」\n(理由は右の赤い字)"
            else:
                if key != "3C":
                    note.append((" / ".join(parts) + f"(高さの何倍。上限{lim})") if parts else "ダブル(ネックは水平)")
                    note.append(f"型の前の値段はネックより{edge}か: " + ("はい" if m["pre_ok"] else "いいえ"))
                title = f"点3 案{names}: {T3[key]}"
            fig, ax = frame(f"{title}\n形{n}/7  {scene_name(sid)} {r.pattern}(5分足)", note, top=0.74)
            candles(ax, d)
            ax.set_xlim(-2, len(d) + 9)
            ax.set_ylim(vals[0] - pad, vals[1] + pad)
            x = np.array([pts[0] - first, len(d) - 0.5])
            ax.plot(x, neck(x + first), color="#0a8f08", lw=2.4, zorder=5)
            ax.text(x[1] + 1.5, neck(x[1] + first), "ネック", color="#0a8f08", fontsize=11, va="bottom", ha="right",
                    zorder=8, bbox=dict(fc="white", ec="none", alpha=0.8, pad=0.5))
            for i, name in zip(pts, names3):
                price = d.l.iloc[i - first] if sign > 0 else d.h.iloc[i - first]
                tag(ax, i - first, price, name, "#1457c8", 0, -24 if sign > 0 else 24, fs=11)
            # 赤い矢印 = 測った「高さ」そのもの(三尊: 頭の所のネックの線まで。ダブル・トリプル: ネックの点の平均まで)
            xm = pts[mi] - first
            low = d.l.iloc[xm] if sign > 0 else d.h.iloc[xm]
            top_y = low + sign * m["height"]
            ax.annotate("", (xm, top_y), (xm, low),
                        arrowprops=dict(arrowstyle="<->", color="#c00000", lw=1.6, shrinkA=0, shrinkB=0), zorder=7)
            if r.pattern_kind != "hs":
                ax.hlines(top_y, xm - 4, xm + 4, color="#c00000", lw=1.2, ls=":", zorder=7)
            if pre and key != "3C":
                tag(ax, pre[0] - first, sign * pre[1], "型の前", "#7a2fb5", 8, 22 if sign > 0 else -22, fs=10)
            ok = not why
            col = "#0a7a20" if ok else "#c00000"
            box = dict(fc="white", ec=col, lw=3, pad=5)
            fig.text(0.045, 0.801, "型と認める" if ok else "認めない", fontsize=22, color=col, va="center", bbox=box)
            if len(g) == 3:
                lines = [f"{LETTER[k[1]]}: " + "・".join(whys[k]) for k in g]
                fig.text(0.34, 0.801, "\n".join(lines), fontsize=10.5, color=col, va="center", linespacing=1.35)
            elif why:
                lines = ["・".join(why[i:i + 2]) for i in range(0, len(why), 2)]
                fig.text(0.34, 0.801, "\n".join(lines), fontsize=12.5, color=col, va="center", linespacing=1.4)
            xticks(ax, d.t, "%m/%d %H:%M")
            text = "型と認める" if ok else "認めない(" + "・".join(why) + ")"
            if len(g) == 3:
                text = "3案とも認めない。" + " ".join(f"{LETTER[k[1]]}: " + "・".join(whys[k]) + "。" for k in g)
            save(fig, f"q3_s{n}_{L}.png", 3, n, sid, [LETTER[k[1]] for k in g], text)


# ---------------------------------------------------------------- 始点が同じになる割合(場面の数だけ)
def same_start():
    """scenes.csv の本線の場面(判断の足)ごとに、始点の4時間足が案どうしで同じかを数える。"""
    m = SCENES[SCENES.stream == "main"]
    n = Counter()
    for _, r in m.iterrows():
        S, j = SIDES[1 if r.side == "long" else -1], int(r.h4_j)
        x = {k: start_index(S, j, k) for k in ("base", "1A", "1B", "1C")}
        for a, b in (("1A", "1B"), ("1A", "1C"), ("1B", "1C"), ("1A", "base"), ("1B", "base"), ("1C", "base")):
            n[a + "=" + b] += x[a] == x[b]
    print("本線の場面", len(m), dict(n))


# ---------------------------------------------------------------- 見本1枚目の確かめ
def check():
    r, sign, S, t, j = scene("S00017")
    want = (r.fib_start, r.fib_end, r.fib_50, r.fib_618)
    print("見本1枚目(記録)", [round(float(v), 3) for v in want], "4時間足", r.dow_h4)
    for key in ("base", "1A", "1B", "1C"):
        w = wave_from(S, t, j, start_index(S, j, key))
        got = [round(float(sign * w[k]), 3) for k in ("start", "end", "l50", "l618")]
        print(key, got, "同じ" if np.allclose(got, want, atol=0.0015) else "変わる")
    for key in ("base", "2A", "2B", "2C"):
        print(key, "向き", JA[DIR[key][0][j]])
    _, m, pre = scene_shape("S00017")
    print("型", {k: (round(float(v), 3) if isinstance(v, (float, np.floating)) else v) for k, v in m.items() if k != "pre"},
          "型の前", None if pre is None else round(float(pre[1]), 3), {k: judge(m, k) for k in ("3A", "3B", "3C")})
    print("点1の場面", [(s, jst(SCENES.loc[s].decision_close_utc), SCENES.loc[s].side) for s in p1_scenes()])
    print("点1: 向きの決め方を変えた時の 1A の始点")
    for sid in p1_scenes():
        r, sign, _, t, j = scene(sid)
        for key in ("base", "2A", "2B", "2C"):
            st = dict(STATES)
            st["H4"] = (DIR[key][0], STATES["H4"][1])
            S2 = Side(BARS, sign, P, st)
            i0 = start_index(S2, j, "1A") if S2.state["H4"][j] == "up" else None
            print(" ", sid, key, "向き", JA[DIR[key][0][j]], "始点",
                  "決まらない(この向きの決め方では場面の向きと違う)" if i0 is None else round(float(sign * S2.H4_l[i0]), 3))
        for key in ("base", "1B", "1C"):
            i0 = start_index(S, j, key) if sign == S.sign else start_index(SIDES[sign], j, key)
            print(" ", sid, key, "始点", round(float(sign * SIDES[sign].H4_l[i0]), 3))
    print("点2の場面の向き(判断の時)")
    for sid in P2_SCENES:
        jj = int(SCENES.loc[sid].h4_j)
        print(" ", sid, {key: JA[DIR[key][0][jj]] for key in DIR})
    print("点3の形")
    for sid in P3_SCENES:
        _, m, _ = scene_shape(sid)
        print(" ", sid, SCENES.loc[sid].pattern, {k: judge(m, k) or "認める" for k in ("3A", "3B", "3C")})


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "pics"
    if what == "counts":
        for key in sys.argv[2:]:
            counts(key)
    elif what == "check":
        check()
    elif what == "same":
        same_start()
    else:
        OUT.mkdir(exist_ok=True)
        for old in OUT.glob("q?_s*.png"):
            old.unlink()
        pics1()
        pics2()
        pics3()
        (OUT / "manifest.json").write_text(json.dumps(MANIFEST, ensure_ascii=False, indent=1), encoding="utf-8")
