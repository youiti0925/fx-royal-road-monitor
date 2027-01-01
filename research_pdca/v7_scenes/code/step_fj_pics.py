"""実験・観測専用。手順FJ2: 足りないマス(項目×○/××場面)を 1 マス 1 枚の小さい絵にする。入る時刻までに閉じた足だけ。勝ち負けは読まない。
python -B code/step_fj_pics.py            … tables/step_fj_need.csv のマスを描く(1 枚に 4 マス 2×2、FJ2_G番号.png)
python -B code/step_fj_pics.py after      … 先に step_fj_cover.py を回し直して、足りないマスを選び直してから描く(表をつないだ後に使う)
python -B code/step_fj_pics.py only K57   … need の中の指定の項目だけ
描き方がある項目: K05 K20 K39 K40 K43 K45 K53 K57。ほかは「描き方が無い」と出して飛ばす。python -B code/step_fj_pics.py redo FJ2_02:K39:R1073 … 1 マスずつ描き直す(名前に _v2, _v3)
置き場所 docs/research/v7_scenes/step_fj/(上書きしない)。"""
import subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]; T = H / "tables"; OUT = ROOT / "docs/research/v7_scenes/step_fj"
sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as gate
import step_fb_common as C
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
np, pd, read = C.np, C.pd, C.read
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
rd = lambda n: C.tab(n).set_index("id", drop=False)
TFJ = dict(M5="5分足", M15="15分足", H1="1時間足", H4="4時間足", D="日足", W="週足")
DRAW = ("K05", "K20", "K39", "K40", "K43", "K45", "K53", "K57")


def bars(ax, d, tf, a, n, Te):
    o, h, l, c = (v[a:n] for v in d.arr[tf]); end = d.end[tf][a:n]; assert end[-1] <= Te, "入る後の足"
    for j in range(len(o)):
        col = "#e0524a" if c[j] >= o[j] else "#3b6fd1"; ax.plot([j, j], [l[j], h[j]], color=col, lw=.7, zorder=2)
        ax.add_patch(plt.Rectangle((j - .32, min(o[j], c[j])), .64, max(abs(c[j] - o[j]), .002), color=col, zorder=2))
    tk = list(range(0, len(o), max(1, len(o) // 6))); ax.set_xticks(tk); ax.set_xticklabels([str(end[i])[5:16].replace("T", " ") for i in tk], fontsize=8)
    ax.set_xlim(-1, len(o) * 1.2 + 2); ax.ticklabel_format(axis="y", useOffset=False); ax.grid(alpha=.15)
    return end, o, h, l, c


def hline(ax, v, word, col, ls="--", va=""):
    lo, hi = ax.get_ylim(); inside = lo <= v <= hi; x = ax.get_xlim()[1]
    if inside: ax.axhline(v, color=col, ls=ls, lw=.9, zorder=1.5)
    ax.text(x, min(max(v, lo), hi), f"{word} {v:.3f}" + ("" if inside else "(枠の上)" if v > hi else "(枠の下)"), color=col, fontsize=8.5, ha="right", va=va or ("bottom" if v < hi else "top"),
            bbox=dict(fc="white", ec="none", alpha=.75, pad=.5), zorder=6)


def fit(ax, vals, pad=.1):
    lo, hi = min(vals), max(vals); p = (hi - lo) * pad; ax.set_ylim(lo - p, hi + p)


def one_panel(h=.62, y=.12):
    fig = plt.figure(figsize=(12, 6.6), dpi=85); return fig, fig.add_axes([.06, y, .9, h])


class Env:
    def __init__(self):
        self.d = C.DN.load()[0]; self.M = rd("step_dw7_main")
        assert self.M["入る時刻_utc"].max() < "2024-02-01"

    def line_kind(self, i): return rd("step_cy_trades").at[i, "線の種類"]

    def row(self, i):
        r = self.M.loc[i].to_dict(); Te, sg = C.when(r); E, st, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        return r, Te, sg, E, st, tp


# ---- 項目ごと: -> (fig, 理由の 1 行, 今の表の答え) ----
def k05(X, i):
    r, Te, sg, E, st, tp = X.row(i); d = X.d
    bg = C.load("fj_bg", "step_bg2_table.py"); ann = bg.new_data()[4]; Tp = pd.Timestamp(str(Te))
    ans, why, ev = bg.announced_at(Tp, r["向き"], "○", "", ann)
    tab = rd("step_cx2_trirows5" if r["形"] == "c_cf" else "step_ck_items").at[i, "K05"]; assert tab == ans, ("K05 表と違う", tab, ans)
    n = d.n_at("M5", Te); a = n - 12 * 30
    fig, ax = one_panel(); end, o, h, l, c = bars(ax, d, "M5", a, n, Te); fit(ax, list(h) + list(l))
    lines = []
    for x in ann.itertuples():
        if pd.notna(x.stop) and Tp - pd.Timedelta("24h") <= x.stop <= Tp:
            s, e = (int(np.searchsorted(end, np.datetime64(t, "ns"))) for t in (x.start, x.stop))
            ax.axvspan(s, e, color="#f59e0b", alpha=.35); ax.text(s, ax.get_ylim()[1], f"大臣の会見 {str(x.start)[11:16]}〜{str(x.stop)[11:16]}UTC", va="top", ha="right", fontsize=10)
            lines.append(f"{x.event_id}「{x.sentence}」")
    ax.axvline(len(o) - 1, color="black", lw=1); ax.text(len(o), ax.get_ylim()[0], f"入る {str(Te)[11:16]}", fontsize=10, va="bottom")
    hline(ax, E, gate.entry_label(sg, E, st, tp), "black")
    fig.text(.06, .03, "\n".join(lines)[:150] or "直近 24 時間に、集めた発言で当たる物は無い", fontsize=9)
    reason = (f"入る前 24 時間の会見 {len(lines)} 件で介入の実施を発言。{r['向き']}(円売り)。158 円まで {100 * (158 - E):.0f} pips" if ans == "×"
              else f"入る前 24 時間に実施の発言なし。{r['向き']}。158 円まで {100 * (158 - E):.0f} pips")
    return fig, reason, ans


def k20(X, i):
    r, Te, sg, E, st, tp = X.row(i)
    Q = C.load("fj_dq2", "step_dq2_k20.py"); B = Q.C(); assert B.main.at[i, "入る時刻_utc"][:16] == str(Te)[:16], "入る時刻が違う"
    q, m = B.cands(i); tf, n, y, sign, atr = m["tf"], m["n"], m["y"], m["sign"], m["atr"]; d = B.d
    lost = [z for z in q if z["why_tf"]]; keep = [z for z in q if not z["why_tf"] and z["depth_tf"] < .3 and z["after_tf"] < .3]
    near = [z for z in lost if z["near"]]; ans = "×" if near else "○"; tab = rd("step_dq2_k20").at[i, "K20_need"]; assert tab == ans, ("K20", tab, ans)
    a = max(0, min([z["a"] for z in lost + keep] + [n - 60]) - 5); a = max(a, n - 220)
    fig, ax = one_panel(); end, o, h, l, c = bars(ax, d, tf, a, n, Te)
    band = 2 * atr; fit(ax, list(h) + list(l) + [E - band, E + band], .06)
    for z, col, ls in [(z, "#1d4ed8", "-") for z in keep] + [(z, "#ea580c", "--") for z in lost]:
        k = np.arange(max(z["a"], a), n + 1); ax.plot(k - a, sign * (y[z["a"]] + z["slope"] * (k - z["a"])), color=col, ls=ls, lw=1.5, zorder=3)
    N = n - a; ax.plot([N, N], [E - band, E + band], color="#16a34a", lw=7, alpha=.45); ax.text(N + 2, E - band, "そば\n(入る値段±5分足の幅2本)", color="#15803d", fontsize=9, va="bottom")
    hline(ax, E, gate.entry_label(sg, E, st, tp), "black")
    fig.text(.06, .03, f"青の実線=残った線 {len(keep)} 本  橙の点線=浅い抜け・触れの間で消えた線 {len(lost)} 本  足={TFJ[tf]}(枠より左から始まる線は途中から)", fontsize=10)
    return fig, f"消えた線 {len(lost)} 本のうち、入る値段のそば(±{100 * band:.1f}pips)にある物 {len(near)} 本", ans


def k39(X, i):
    r, Te, sg, E, st, tp = X.row(i); d = X.d
    F5 = C.load("fj_f5", "step_fb5.py"); DR = C.load("fbdr", "step_dr_cols.py"); tf, pts = F5.rows_pts(d)[i]; n = d.n_at(tf, Te); first = min(q[0] for q in pts)
    new, _old, _sw, atr = F5.skel(DR, d, tf, n, first, 2); ok = F5.flags(new, pts, atr)
    row = rd("step_fb5_k39").loc[i]; ans = row["K39_左右2本_山谷"]; assert row["K39_左右2本_山谷_合った点"] == f"{sum(ok)}/{len(pts)}"
    name = rd("step_dl2d_k38").loc[i]
    a = max(0, min(first - 20, n - 60)); fig, ax = one_panel(); end, o, h, l, c = bars(ax, d, tf, a, n, Te); fit(ax, list(h) + list(l), .14)
    ax.plot([j - a for j, _p, _k in new if j >= a], [p for j, p, _k in new if j >= a], color="#0b3fd6", lw=1.6, zorder=3)
    for (p, px, kd), good in zip(pts, ok):
        ax.plot([p - a], [px], "o", mfc="none", mec="black", ms=13, mew=1.8, zorder=4)
        ax.annotate("合う" if good else "合わない", (p - a, px), xytext=(0, 18 if kd == "H" else -18), textcoords="offset points", ha="center", va="center", fontsize=10, fontweight="bold")
    hline(ax, E, gate.entry_label(sg, E, st, tp), "black")
    neck = X.line_kind(i); shape = "".join("山" if kd == "H" else "谷" for _p, _px, kd in sorted(pts))
    fig.text(.06, .055, f"黒丸=型の点(並び {shape}。場面の線は「{neck}」、{TFJ[tf]})  青=山谷を左右 2 本で決めた骨組み", fontsize=10)
    fig.text(.06, .022, f"K38 の表の型の名前は「{name['K38_name']}」({r['向き']}に対して {name['K38_side']})  表の理由: {row['理由'][:40]}", fontsize=10)
    return fig, (f"表の型の名前「{name['K38_name']}」が{r['向き']}と逆で K38={name['K38']} → K39 ×\n"
                 f"(点そのものは {shape} の並び。骨組みに合う点 {sum(ok)}/{len(pts)}。4 分の 3 以上が要る)" if name["K38_side"] == "逆"
                 else f"型の点 {len(pts)} のうち骨組みに合う点 {sum(ok)}(4 分の 3 以上が要る)。K38={name['K38']}"), ans


def k40(X, i):
    r, Te, sg, E, st, tp = X.row(i); d = X.d; row = rd("step_fg_k40").loc[i]; ans = row["K40_side"]
    n = d.n_at("M5", Te); a = n - 45; fig, ax = one_panel(); end, o, h, l, c = bars(ax, d, "M5", a, n, Te)
    if row["足の時刻"]:
        tf = {"5分足": "M5", "15分足": "M15"}[row["足の分足"]]; k = int(np.searchsorted(d.end[tf], np.datetime64(row["足の時刻"], "ns"))); assert str(d.end[tf][k])[:16] == row["足の時刻"]
        vals = [float(row["帯_下"]), float(row["帯_上"])]; fit(ax, list(h) + list(l) + vals, .12)
        ax.axhspan(*vals, color="#a855f7", alpha=.22); s = int(np.searchsorted(end, np.datetime64(row["足の時刻"], "ns"))); hi = d.arr[tf][1][k]; lo = d.arr[tf][2][k]
        ax.add_patch(plt.Rectangle((s - (.8 if tf == "M5" else 2.8), lo), 1.6 if tf == "M5" else 3.6, hi - lo, fill=False, ec="black", lw=2, zorder=5))
        ax.annotate(f"{row['足の種類']}\n終値 {float(row['足の終値']):.3f}", (s, hi if sg < 0 else lo), xytext=(-60, 30 if sg < 0 else -34), textcoords="offset points", fontsize=10, fontweight="bold",
                    arrowprops=dict(arrowstyle="->"), bbox=dict(fc="white", ec="black"))
        if row["線の値段"]: hline(ax, float(row["線の値段"]), row["帯の名前"] + "の線", "#7e22ce", "-")
        side = "下(支える)" if sg > 0 else "上(頭を押さえる)"
        reason = f"{row['足の分足']}の{row['足の種類']}が {row['帯の名前']} {float(row['帯_下']):.3f}〜{float(row['帯_上']):.3f} に当たり、終値 {float(row['足の終値']):.3f} は支える側。{r['向き']}"
    else:
        fit(ax, list(h) + list(l)); reason = f"支える側の線・帯に当たった反転の足が無い(見た足 {row['見た足の数']}、反転の足 {row['反転の足の数']})"
    hline(ax, E, gate.entry_label(sg, E, st, tp), "black")
    fig.text(.06, .03, "紫=支える側の帯(線の前後 3pips)  黒枠=数えた反転の足  足=5分足", fontsize=10)
    return fig, reason, ans


def k43(X, i):
    r, Te, sg, E, st, tp = X.row(i); d = X.d
    B = C.load("fj_bb2", "step_bb2_table.py"); R, ev = B.load(); br = R[R.id == i].iloc[0]; x, e = B.moment(d, ev[(br.lk, br.side, br.brk_t)], str(Te)[:19])
    assert e["state"] == "戻って返した"
    det = rd("step_dl2_detail").loc[i]; assert det["入る時刻_utc"][:16] == str(Te)[:16]
    ans = rd("step_ck_items").at[i, "K43"]; _i, n5, line = B.I._after_break(x, e); b0 = _i
    _o, hh, ll, _c = d.arr["M5"]; far, near = (hh, ll) if sg > 0 else (ll, hh)
    t0 = int(np.searchsorted(d.end["M5"], np.datetime64(e["touch_t"], "ns"))); back = int(np.searchsorted(d.end["M5"], np.datetime64(e["back_t"], "ns")))
    peak = b0 + int(np.argmax(sg * far[b0:t0])); deep = t0 + int(np.argmin(sg * near[t0:back + 1]))
    a = max(0, b0 - 20); n = d.n_at("M5", Te); fig, ax = one_panel(); end, o, h, l, c = bars(ax, d, "M5", a, n, Te)
    lv = [float(line(j)) for j in range(a, n)]; fit(ax, list(h) + list(l) + lv[b0 - a:], .14); ax.plot(range(n - a), lv, color="#ea580c", lw=1.6)
    for k, word, up in ((b0, "抜けた足", sg), (peak, "一番離れた所", sg), (deep, "戻りの一番深い所", -sg), (back, "返した足", sg)):
        ax.annotate(word, (k - a, hh[k] if up > 0 else ll[k]), xytext=(0, 34 * up if k != back else 16 * up), textcoords="offset points", ha="center", fontsize=10, arrowprops=dict(arrowstyle="->"))
    ax.annotate("", (deep - a, near[deep]), xytext=(deep - a, far[peak]), arrowprops=dict(arrowstyle="<->", color="#16a34a", lw=2))
    hline(ax, E, gate.entry_label(sg, E, st, tp), "black")
    fig.text(.06, .03, f"橙=抜けた線  緑の矢印=戻った幅 {100 * sg * (far[peak] - near[deep]):.1f}pips  足=5分足  入り方(表)={det['K43_入り方']}", fontsize=10)
    return fig, f"戻り {det['K43_回数']} 回(1〜2 回)・深さ {det['K43_深さ_ATR']} 本分(場面の足の普段の幅の 0.3〜1.0)", ans


def k45(X, i):
    r, Te, sg, E, st, tp = X.row(i); d = X.d; BI = C.load("fj_bi", "step_bi_table.py"); MI = BI.MI
    if r["形"] == "c_cf":
        t = C.tab("step_cx2_trireasons"); why = t[(t.id == i) & (t["項目"] == "K45")]["理由"].iloc[0]; ans = rd("step_cx2_trirows5").at[i, "K45"]
        import re
        state = re.search(r"状態=(\S+)", why)[1]; want = float(re.search(r"RSI([\d.]+)", why)[1]); verdict = re.search(r"指標は(\S+?)。", why)[1]
    else:
        q = rd("step_dl_detail").loc[i]; assert q["入る時刻_utc"][:16] == str(Te)[:16]
        state, want, verdict = q["K45_相場の状態"], float(q["K45_RSI"]), q["K45_指標の答え"]; ans = rd("step_ck_items").at[i, "K45"]
    for tf in ("M5", "M15", "H1", "H4"):
        b = BI.C.bars(d, tf, Te); I = MI.indicators(b)
        if abs(float(I["rsi"].iloc[-1]) - want) <= .051: break
    else: raise AssertionError(("K45 の足が分からない", i, want))
    n = d.n_at(tf, Te); N = 90; a = n - N
    fig = plt.figure(figsize=(12, 8), dpi=85); ax = fig.add_axes([.06, .50, .9, .36]); end, o, h, l, c = bars(ax, d, tf, a, n, Te)
    up, dn, s20, s75 = (I[k].values[-N:] for k in ("up", "dn", "s20", "s75")); fit(ax, list(h) + list(l) + list(up) + list(dn), .04)
    for v, col, nm in ((up, "#9ca3af", "BB+2"), (dn, "#9ca3af", "BB−2"), (s20, "#16a34a", "平均20"), (s75, "#a855f7", "平均75")):
        ax.plot(range(N), v, color=col, lw=1, label=nm)
    ax.legend(loc="upper left", fontsize=8, ncol=4); hline(ax, E, gate.entry_label(sg, E, st, tp), "black")
    x2 = fig.add_axes([.06, .29, .9, .15]); x2.plot(range(N), I["rsi"].values[-N:], color="black", lw=1.1); x2.set_xlim(ax.get_xlim()); x2.set_ylim(0, 100)
    for v in (30, 50, 70): x2.axhline(v, color="#aaa", lw=.7, ls=":")
    x2.text(N + 1, want, f"RSI {want:.1f}", fontsize=10, va="center"); x2.set_xticks([])
    x3 = fig.add_axes([.06, .10, .9, .15]); mac, sig, his = (I[k].values[-N:] for k in ("mac", "sig", "his"))
    x3.bar(range(N), his, color="#cbd5e1"); x3.plot(range(N), mac, color="#1d4ed8", lw=1.1, label="MACD"); x3.plot(range(N), sig, color="#ea580c", lw=1.1, label="シグナル")
    x3.set_xlim(ax.get_xlim()); x3.axhline(0, color="#777", lw=.7); x3.legend(loc="upper left", fontsize=8, ncol=2); x3.set_xticks([])
    fig.text(.06, .03, f"足={TFJ[tf]}  MACD {mac[-1]:+.3f} / シグナル {sig[-1]:+.3f} / ヒスト {his[-1]:+.3f}(1 本前 {his[-2]:+.3f})  読み方: レンジは RSI、トレンドは平均線+MACD+帯", fontsize=10)
    got = MI.k45(b, sg); m3 = got["n"]["MACDの3点"]; assert got["n"]["状態"] == state and {"yes": "○", "no": "×"}.get(got["value"]) == ans, ("K45", got["value"], ans)
    if state == "レンジ":
        how = (f"RSI {want:.1f} は {'70 以上' if want >= 70 else '30 以下'} → 逆張り" if want >= 70 or want <= 30 else
               f"RSI {want:.1f} は 30〜70 の間なので使わない。MACD がシグナルの{'下' if mac[-1] < sig[-1] else '上'}")
    else:
        how = f"平均線は{r['向き']}の向き{'' if MI.ma_side(b, sg) else 'でない'}。MACD の 3 点のうち味方 {sum(m3.values())} 点(2 点以上で味方)。RSI は使わない"
    return fig, f"{state}: {how}\n→ {r['向き']}の{'味方' if ans == '○' else '逆'}", ans


def k53(X, i):
    r, Te, sg, E, st, tp = X.row(i); d = X.d; row = rd("step_fc2_cols").loc[i]; ans = row["K53"]; line = float(row["K53_線"])
    n = d.n_at("M5", Te); a = n - 50; fig, ax = one_panel(); end, o, h, l, c = bars(ax, d, "M5", a, n, Te); fit(ax, list(h) + list(l) + [st, line], .12)
    above, below = ("bottom", "top") if sg < 0 else ("top", "bottom")        # 損切りは線の外側。字は線をはさんで反対に置く
    hline(ax, st, "損切り", "#c62828", va=above); hline(ax, line, row["K53_線の種類"] + "(根拠の線)", "#7e22ce", "-", va=below); hline(ax, E, gate.entry_label(sg, E, st, tp), "black")
    far = h if sg < 0 else l; hit = [j for j in range(len(far)) if abs(far[j] - line) < .0015]
    if hit:
        k = hit[-1]
        ax.annotate(f"この足の{'高値' if sg < 0 else '安値'} = 根拠の線 {far[k]:.3f}", (k, far[k]), xytext=(k + 3, far[k] - sg * (ax.get_ylim()[1] - ax.get_ylim()[0]) * .22), fontsize=10,
                    arrowprops=dict(arrowstyle="->"), bbox=dict(fc="white", ec="black"), zorder=7)
    fig.text(.06, .03, f"赤=損切り {st:.3f}  紫=根拠の線 {line:.3f}  差 {100 * sg * (line - st):.2f}pips(損切りは線の外)  足=5分足", fontsize=10)
    return fig, f"損切りが根拠の線の外へ {row['K53_外へpips']}pips(要る {row['K53_要るpips']}pips)。線ちょうど・内側なら ×", ans


def k57(X, i):
    r, Te, sg, E, st, tp = X.row(i); d = X.d
    if r["形"] == "c_cf":
        row = rd("step_dw6b_tri").loc[i]; ans = row["K57"]; kind = row["利確の種類"]; conf = row["参考_利確の壁が確定した時刻"]; assert abs(float(row["利確"]) - tp) < 1e-9
    else:
        row = rd("step_dw6_cols").loc[i]; ans = row["K57"]; kind = row["DC_利確の壁の種類"]; conf = row["DC_利確の壁が確定した時刻"]; assert abs(float(row["利確"]) - tp) < 1e-9
    fig = plt.figure(figsize=(12, 8), dpi=85); ax = fig.add_axes([.06, .53, .9, .33])
    n = d.n_at("H1", Te); a = n - 72; end, o, h, l, c = bars(ax, d, "H1", a, n, Te); fit(ax, list(h) + list(l) + [tp, E], .08)
    hline(ax, tp, "利確", "#2e7d32"); hline(ax, E, gate.entry_label(sg, E, st, tp), "black")
    s = int(np.searchsorted(end, np.datetime64(conf, "ns"))) if conf else -1
    if 0 < s < len(o): ax.axvline(s, color="#999", lw=.8, ls=":"); ax.text(s, ax.get_ylim()[1], f"壁の山谷が確定 {conf[5:16].replace('T', ' ')}", fontsize=9, va="top", ha="right")
    ax.set_title("1時間足(直近 3 日)", loc="left", fontsize=10)
    x2 = fig.add_axes([.06, .11, .9, .33]); m = d.n_at("D", Te); b = m - 150; _e, o2, h2, l2, c2 = bars(x2, d, "D", b, m, Te); fit(x2, list(h2) + list(l2) + [tp], .06)
    x2.set_xticklabels([str(d.end["D"][b + j])[:10] for j in range(0, len(o2), max(1, len(o2) // 6))], fontsize=8)
    sw = [float(v) for v in read.upper_swings(d, Te, "H4")[0]]; lo, hi = x2.get_ylim()
    for v in sw:
        if lo < v < hi: x2.axhline(v, color="#7e22ce", lw=.6, alpha=.6)
    hline(x2, tp, "利確", "#2e7d32"); x2.set_title("日足(紫の線=日足の山谷)", loc="left", fontsize=10)
    near = min(sw, key=lambda v: abs(v - tp)) if sw else None
    fig.text(.06, .03, f"利確 {tp:.3f} に一番近い日足の山谷 {near:.3f}(差 {100 * abs(near - tp):.1f}pips)  1円の節目まで {100 * abs(tp - round(tp)):.1f}pips  型の値幅測定: {row.get('DC_利確と値幅測定', '')}", fontsize=10)
    return fig, f"利確 {tp:.3f} の壁=「{kind}」。\n主要線(日足・週足・キリ番)か型の値幅測定なら ○、1時間足の小さい山谷だけなら ×", ans


FN = dict(K05=k05, K20=k20, K39=k39, K40=k40, K43=k43, K45=k45, K53=k53, K57=k57)


def save(fig, item, want, i, X, reason, p):
    r, Te, sg, E, st, tp = X.row(i); two = "\n" in reason; H_ = fig.get_figheight()
    fig.text(.06, .99, f"{item} {want}  理由: {reason}", fontsize=12.5, fontweight="bold", va="top")
    fig.text(.06, .99 - (.62 if two else .36) / H_, f"実験・観測専用・入ってよいではない  {i} {r['向き']} 入る {str(Te)[:16].replace('T', ' ')}UTC(後の足は描かない)  {gate.headline(sg, E, st, tp)}", fontsize=9.5, va="top")
    assert not p.exists(), p
    p.parent.mkdir(parents=True, exist_ok=True); fig.savefig(p); plt.close(fig); Image.open(p).convert("RGB").quantize(128).save(p, optimize=True)
    assert p.stat().st_size <= 300_000, p
    print(p.name, item, want, i, p.stat().st_size // 1000, "KB", flush=True)


def grid(parts):
    """小さい絵を 4 枚ずつ 2×2 に並べる。"""
    for s in range(0, len(parts), 4):
        ims = [Image.open(q).convert("RGB") for q in parts[s:s + 4]]; W = max(m.width for m in ims); Hs = max(m.height for m in ims)
        page = Image.new("RGB", (W * 2, Hs * ((len(ims) + 1) // 2)), "white")
        for j, m in enumerate(ims): page.paste(m, ((j % 2) * W, (j // 2) * Hs))
        k = 1
        while (OUT / f"FJ2_G{k:02d}.png").exists(): k += 1
        p = OUT / f"FJ2_G{k:02d}.png"; OUT.mkdir(parents=True, exist_ok=True); page.quantize(64).save(p, optimize=True); assert p.stat().st_size <= 300_000, (p, p.stat().st_size)
        print(p.name, len(ims), "マス", p.stat().st_size // 1000, "KB")


def main(args):
    redo = args[:1] == ["redo"]
    if args[:1] == ["after"]: subprocess.run([sys.executable, "-B", str(H / "code/step_fj_cover.py")], check=True)
    if redo:
        cells = []
        for a in args[1:]:
            name, k, i = a.split(":"); tab = None; cells.append((name, k, i))
    else:
        need = pd.read_csv(T / "step_fj_need.csv", comment="#", dtype=str)
        if args[:1] == ["only"]: need = need[need["項目"].isin(args[1:])]
        cells = [(q["答え"], q["項目"], q["id"]) for q in need.to_dict("records")]
    final = next(x for x in (H / "FINAL32.md").read_text(encoding="utf-8").split("\n") if "最後の 20(" in x)
    assert not [i for _n, _k, i in cells if i.split("_")[0] in final], "最後の20の場面は描かない"
    X = Env(); parts = []; done = 0
    with tempfile.TemporaryDirectory() as tmp:
        for first, k, i in cells:
            if k not in FN: print("描き方が無い", k, i); continue
            fig, reason, ans = FN[k](X, i)
            if not redo and ans != first: print("今の表の答えが違うので描かない", k, i, "need", first, "表", ans); plt.close(fig); continue
            if redo:
                v = 2
                while (OUT / f"{first}_v{v}.png").exists(): v += 1
                p = OUT / f"{first}_v{v}.png"
            else:
                p = Path(tmp) / f"{len(parts):03d}.png"; parts.append(p)
            save(fig, k, ans, i, X, reason, p); done += 1
        grid(parts)
    print("描いた", done, "/", len(cells))


if __name__ == "__main__":
    main(sys.argv[1:])
