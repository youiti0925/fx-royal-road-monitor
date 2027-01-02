"""実験。観測専用 / READY通知不可 / 売買未使用。v6b の絵。すべて判断の足まで(後の足は描かない)。
python -B draw_b.py sheets A B    entries_b.csv の時刻順 A..B-1 行目(最大150)
python -B draw_b.py items A B     45項目の絵 item_K##.png の A..B-1 個目
python -B draw_b.py contact"""
import sys, textwrap, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6b                                                 # noqa: E402
from v6b import v6, v5, v4, np, pd, JST, Z, DTF            # noqa: E402

_s = importlib.util.spec_from_file_location("v6draw", HERE / "code/draw.py")
d6 = importlib.util.module_from_spec(_s); _s.loader.exec_module(d6)
plt, P, TFJ = d6.plt, d6.P, d6.TFJ
BLUE, RED, GOLD, PUR, GRN, GRAY, ORG = d6.BLUE, d6.RED, d6.GOLD, d6.PUR, d6.GRN, d6.GRAY, d6.ORG
OUT = d6.OUT
NOTE = "実験。観測専用 / READY通知不可 / 売買未使用"
items = v6.items
MAX = 150
SHORT = dict(K01="金利差の向き", K02="危険日の予定(要人発言)", K03="指標60分以内でない", K05="介入の水準/口先でない", K06="急落中の買いでない",
             K07="週足が逆でない", K08="日足・4時間に逆らわない", K09="戻りが帯か線に届いた", K10="壁・1円キリ番が近くない", K13="ダウの山谷が同じ向き",
             K14="押し安値を実体で割らない", K15="波の向き(61.8%まで)と同じ", K17="斜め線が引ける", K18="傾きの急な線を1本", K20="持ち主の線を消さない",
             K22="利確の手前に逆の斜め線なし", K23="線: 2回以上止まる・抜け3回未満", K24="線でなく帯で待つ", K25="収束の中でない", K27="抜けの3つの印",
             K28="実体0.3ATR抜け+次の足", K29="3根拠が全部(本命)", K30="根拠が2つ以上", K31="軸A 50-61.8%", K33="軸B 型の首抜け", K34="二つの山の差0.5ATR以内",
             K36="軸C 役割が変わった線", K38="旗・三角などの認識", K39="波形(前のアプリ)", K40="帯の中の反転の足", K41="反転の足の名前が出る",
             K42="確認足(実体ATR×1)", K43="線まで戻って反発", K44="指標だけで入らない", K45="状態に合う指標が逆でない", K47="8項目を記録",
             K48="逆サインが1個以下", K49="5軸が3以上", K50="6つの質問が全部yes", K52="損切り利確を先に決め動かさない",
             K53="根拠が壊れる所に損切り", K54="ATR倍・固定幅でない", K56="利確が損切りの2倍以上", K57="利確が実際の山谷", K59="後の振り返り")
IDS = list(SHORT)


def csv(n):
    return pd.read_csv(HERE / f"tables/{n}.csv", comment="#", dtype={"cid": str})


def get(c, row):
    q = dict(row, strategy=row["entry_strategy"])
    r, s, ql, st, km, f, v = v6b.redo(c, q)
    assert abs(v["entry"] - float(row["entry"])) < 1e-6, (row["name"], v["entry"], row["entry"])
    k = int(row["k"])
    return dict(r=r, s=s, q=ql, st=st, f=f, v=v, k=k, size=row["size"], sg=r["sg"], T=c.d.end["M5"][k], row=row, tf=DTF[row["size"]],
                ans=v6.answers(f, v, r, row["size"], s))


def title(m):
    row, v, r = m["row"], m["v"], m["r"]
    return (f"{'大きい波' if m['size'] == 'BIG' else '小さい波'}・{'買い' if m['sg'] > 0 else '売り'}・"
            f"{dict(retest='戻り', breakout='ブレイク', turn='折り返し(turn)')[v['strategy']]}{'(線)' if r['type'] == 'flip' else ''}  {row['time_jst']}(日本時間)")


# ---------------- 入りの絵 ----------------
def sheet(c, row):
    m = get(c, row); r, s, v, f, q = m["r"], m["s"], m["v"], m["f"], m["q"]
    fig = plt.figure(figsize=(30, 20))
    fig.text(.008, .972, f"{row['name']}  {title(m)}  {NOTE}", fontsize=27, fontweight="bold")
    axl = fig.add_axes([.035, .065, .45, .875]); d6.left_panel(axl, c, m)
    lo_, hi_ = axl.get_ylim()
    tf = "M5" if v["strategy"] == "turn" else r["ptf"]
    x = int(np.searchsorted(c.ends[tf], c.d.end["M5"][v["stop_bar"]], "left"))
    z = int(np.searchsorted(c.ends[tf], m["T"], "right"))
    n_ = len([p for p in axl.patches if isinstance(p, plt.Rectangle) and abs(p.get_width() - .7) < 1e-6])
    xx = n_ - (z - x); price = float(c.d.l[v["stop_bar"]] if m["sg"] > 0 else c.d.h[v["stop_bar"]])
    if 0 <= xx < n_:
        axl.plot(xx, price, "o", ms=13, mfc="none", mec=RED, mew=2.5, zorder=13)
    axr = fig.add_axes([.605, .60, .30, .34]); right(axr, c, m)
    stop = v["stop_pips"]; far = "近い" if stop <= 10 else "やや遠い" if stop <= 18 else "遠い"
    none = lambda x_: "なし" if x_ is None else f"{x_}"
    head = [(f"損切りは{far}: {stop}pips(直前の5分足の{'安値' if m['sg'] > 0 else '高値'}の外。赤丸) / 線・首から {v['chase']}pips", GRN if stop <= 10 else RED),
            (f"利確 {none(v['t_pips'])}pips({v['tname']}) = {v['rr']}倍   型の端の損切りなら " + ("型が無い" if v["edge_stop_pips"] is None else f"{v['edge_stop_pips']}pips"), "black"),
            (f"戻りの深さ {100 * s['depth']:.0f}%  根拠の数 {v['k30']['n']}  波 {s['S']:.2f}→{s['F']:.2f}  型 {'なし(線)' if r['type'] == 'flip' else v6.KINDJ[r['kind']]}"
             + ("" if r["type"] == "flip" else f"(高さ{q['height']}pips)"), "black"),
            ("止める項目は全部通過: 5pips以内・K03・K05・K06・K08・K56。下は全45項目(★=止める項目。他は記録だけ)", "black")]
    y = .545
    for t, col in head:
        fig.text(.565, y, t, fontsize=17, color=col); y -= .021
    for i, key in enumerate(IDS):
        a = m["ans"][key]; col = {"○": GRN, "×": RED, "？": GRAY, "-": GRAY}[a]
        fig.text(.565 + .145 * (i // 15), y - .008 - .0275 * (i % 15), f"{a} {key}{'★' if key in v6b.STOPS else ''} {SHORT[key]}", fontsize=14.5, color=col)
    fig.text(.008, .012, "絵は判断の足で終わり(後の値動きは描いていません)・ 所有者は未確認 ・ " + NOTE, fontsize=16)
    fig.savefig(OUT / f"{row['name']}.png", dpi=60); plt.close(fig)


def right(ax, c, m):
    r, s, v, k = m["r"], m["s"], m["v"], m["k"]
    sg = m["sg"]; tf = m["tf"]
    z = int(np.searchsorted(c.ends[tf], m["T"], "right"))
    n = min(900, max(90, z - s["legS"] + 30))
    p = P(ax, c, tf, m["T"], n=n, pad=max(5, n // 25), title=f"{TFJ[tf]}(波の足) 黒線=流れの始点 {s['S']:.2f} → 端 {s['F']:.2f}({100 * sg * (s['F'] - s['S']):.0f}pips)")
    xs, xe = s["legS"] - p.a, s["legE"] - p.a
    if xs >= 0:
        ax.plot([xs, xe], [s["S"], s["F"]], color="black", lw=2.4, alpha=.6); ax.plot(xs, s["S"], "o", ms=11, color="black")
        ax.annotate("流れの始点", (xs, s["S"]), xytext=(8, -4), textcoords="offset points", fontsize=14)
    ax.plot(xe, s["F"], "o", ms=11, color="black"); ax.annotate("端", (xe, s["F"]), xytext=(-18, 4 if sg > 0 else -16), textcoords="offset points", fontsize=14)
    p.y(s["S"], s["F"])
    for kind, j, val in v6b.zig(c, tf, z):
        if j >= p.a: ax.plot(j - p.a, val, "v" if kind > 0 else "^", ms=5, color=GRAY)
    bl, bh = s["band"]
    ax.axhspan(bl, bh, color=GRN, alpha=.18); p.labels.append(((bl + bh) / 2, f"帯50〜61.8%\n{bl:.2f}〜{bh:.2f}", GRN)); p.y(bl, bh)
    fl = s["flip"]
    if fl:
        col = BLUE if fl["ok"] else GRAY
        p.hline(fl["line"], col, f"線 {fl['line']:.3f}({TFJ[fl['tf']]}の{'山' if sg > 0 else '谷'})", ls="-" if fl["ok"] else ":")
    p.labels.append((v["entry"], f"★入る {v['entry']:.3f}", "black")); ax.plot(p.n + 1, v["entry"], "*", ms=18, color="black"); p.y(v["entry"])
    if v["target"] is not None:
        p.hline(v["target"], GOLD, f"利確={v['tname']}\n{v['target']:.3f}", ls="-.", lw=2.2)
        if v["tj"] >= 0 and v["tj"] >= p.a: ax.plot(v["tj"] - p.a, v["target"], "D", ms=11, mfc="none", mec=GOLD, mew=2.5)
    p.done()


# ---------------- 項目の絵 ----------------
class Half:
    def __init__(self, fig, x0): self.fig, self.x0, self.lines = fig, x0, []

    def ax(self, i=0, n=1, frac=(.34, .87)):
        lo, hi = frac; h = (hi - lo - .07 * (n - 1)) / n
        return self.fig.add_axes([self.x0, hi - (i + 1) * h - i * .07, .37, h])


def chart(c, m, h, tf, n=90, i=0, k=1, title_=None, frac=(.34, .87)):
    ax = h.ax(i, k, frac)
    p = P(ax, c, tf, m["T"], n=n, pad=max(5, n // 15), title=title_ or f"{TFJ[tf]}(右端=判断の時刻までに閉じた足)")
    return ax, p


def entry_lines(p, m, stop=True, target=True):
    v = m["v"]
    p.hline(v["entry"], "black", f"★入る {v['entry']:.3f}", lw=1.4, ls=":")
    if stop: p.hline(v["stop"], RED, f"損切り {v['stop']:.3f}", ls="--")
    if target and v["target"] is not None: p.hline(v["target"], GOLD, f"利確 {v['target']:.3f}", ls="-.")


def line_of(p, m, text="線/首"):
    p.hline(m["r"]["line"], PUR, f"{text} {m['r']['line']:.3f}")


def at(c, p, j):
    """5分足 j を含む足の横の位置。"""
    return int(np.searchsorted(c.ends[p.tf], c.d.end["M5"][j], "left")) - p.a


def mark(p, x, y, text, col=BLUE, dy=14):
    if 0 <= x < p.n:
        p.ax.plot(x, y, "o", ms=12, mfc="none", mec=col, mew=2.5, zorder=9)
        if text: p.ax.annotate(text, (x, y), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=13, color=col, bbox=dict(fc="white", ec="none", alpha=.75, pad=.5))


def band_of(p, m):
    bl, bh = m["s"]["band"]; p.ax.axhspan(bl, bh, color=GRN, alpha=.18); p.labels.append(((bl + bh) / 2, f"帯50〜61.8% {bl:.2f}〜{bh:.2f}", GRN)); p.y(bl, bh)


def leg_of(c, m, p):
    s = m["s"]; x0, x1 = s["legS"] - p.a, s["legE"] - p.a
    p.ax.plot([max(x0, 0), x1], [s["S"], s["F"]], color="black", lw=2, alpha=.5); p.y(s["S"], s["F"])
    mark(p, x0, s["S"], "始点", "black", -18); mark(p, x1, s["F"], "端", "black")


def legn(c, m):
    return min(900, max(90, c.n_at(m["tf"], m["T"]) - m["s"]["legS"] + 20))


def zigs(c, m, p, tf, labels=False):
    n = c.n_at(tf, m["T"]); z = v6b.zig(c, tf, n); last = {}
    for kind, j, val in z:
        lab = "" if kind not in last else ("HH" if kind > 0 and val > last[kind] else "LH" if kind > 0 else "HL" if val > last[kind] else "LL")
        last[kind] = val
        if j >= p.a: mark(p, j - p.a, val, lab if labels else "", GRAY, 10 if kind > 0 else -18)


def struct_chart(c, m, h, tf, i=0, k=1, frac=(.34, .87), n=80, extra=""):
    st = c.struct(tf, m["T"])
    ax, p = chart(c, m, h, tf, n=n, i=i, k=k, frac=frac, title_=f"{TFJ[tf]}  形={st['word']}{extra}")
    for kind, t_, val in st["swings"]:
        x = p.pos_time(t_); mark(p, x, val, "山" if kind > 0 else "谷", BLUE, 10 if kind > 0 else -18)
    return ax, p, st


def table_ax(h, rows, frac=(.30, .52)):
    ax = h.fig.add_axes([h.x0, frac[0], .37, frac[1] - frac[0]]); ax.axis("off")
    for i, (t, col) in enumerate(rows):
        ax.text(0, 1 - (i + .5) / max(len(rows), 1), t, fontsize=16, color=col, va="center", transform=ax.transAxes)


def mcol(x):
    return GRN if x == "○" else RED if x == "×" else GRAY


def line_chart(c, m, h, tf="M5", n=None, lines=True, stop=True, target=True, **kw):
    n = n or max(60, min(200, m["k"] - m["r"]["brk"] + 30 if m["r"]["type"] != "flip" else 90))
    ax, p = chart(c, m, h, tf, n=n, **kw)
    if lines: line_of(p, m)
    entry_lines(p, m, stop, target)
    return ax, p


def d_item(key, c, m, h):
    """項目 key の絵を片側 h に描く。-> 下に書く行のリスト"""
    r, s, f, v, q, st, sg, T, size = (m[x] for x in ("r", "s", "f", "v", "q", "st", "sg", "T", "size"))
    tf = m["tf"]; k = m["k"]; Tt = pd.Timestamp(T); L = []
    if key == "K01":
        us = c.macro["us10"]; us = us[us.index < Tt.normalize()].iloc[-60:]; jp = c.macro["jp10"]
        gap = [float(u - jp[jp.index <= (d_.to_period("M") - 1).to_timestamp()].iat[-1]) for d_, u in us.items()]
        ax = h.ax(); ax.plot(range(len(gap)), gap, lw=2); ax.axvline(len(gap) - 21, color=GRAY, ls=":"); ax.set_title("米10年−日10年の金利差(日足60日。点線=20日前)", fontsize=16, loc="left"); ax.grid(alpha=.25)
        x = v["k01"]; L = [f"金利差 {x['gap']}  20日の変化 {x['ch']}  向き={'買い' if sg > 0 else '売り'}", "変化が向きと同じなら○、逆なら×、0かデータなしは？",
                           "中銀の姿勢・通貨の強さは字の記録だけ(絵なし)"]
    elif key == "K02":
        ax, p = chart(c, m, h, "H1", n=72)
        ev = c.events[(c.events.utc > Tt - pd.Timedelta("3D")) & (c.events.utc <= Tt) & c.events.high]
        for t_, ty in zip(ev.utc, ev.type):
            x = p.pos_time(t_ + JST); mark(p, x, float(p.x.h.iat[x]) if 0 <= x < p.n else 0, ty, ORG)
        p.done()
        L = ["要人発言は時刻のデータが無いので判定できない(いつも？)", f"直前1日の発言の件数 {v['k01']['speeches']}", "BOJ/ECB/BOE・ISM の公式日程もそろっていない"]
    elif key == "K03":
        ax, p = chart(c, m, h, "M5", n=60)
        ev = [(t_, ty) for t_, ty in zip(c.events.utc, c.events.type)] + [(t_, ty) for t_, ty in c.funda["events"]]
        near = [(t_, ty) for t_, ty in ev if abs(t_ - Tt) <= pd.Timedelta("5h")]
        for t_, ty in near[:6]:
            x = (t_ + JST - p.x.t.iat[-1]) / pd.Timedelta("5min") + p.n - 1
            if -1 <= x <= p.n + 12:
                ax.axvline(x, color=ORG, lw=2); ax.annotate(ty, (x, .93), xycoords=("data", "axes fraction"), fontsize=13, color=ORG)
        ax.axvspan(p.n - 13, p.n + 11, color=ORG, alpha=.12); ax.set_xlim(-1.5, p.n + 13); p.done()
        L = [f"判断 {Tt + JST:%m/%d %H:%M}。オレンジの帯=前後60分", f"帯の中の高インパクト指標: {v['k03']['names'] or 'なし'}"]
    elif key == "K05":
        ax, p = chart(c, m, h, "D", n=120); p.hline(158.0, RED, "158.00"); entry_lines(p, m, False, False); p.done()
        L = [f"買いで入る値段 {v['entry']} が158以上なら×(2022-24年は最高151.9なので×の例は無い)", "口先介入の発言データは無い(見ていない)"]
    elif key == "K06":
        ax, p = chart(c, m, h, "H1", n=48)
        ax.axvspan(p.n - 24.5, p.n - .5, color=GRAY, alpha=.12)
        cr = c.crisis(T); w = p.x.iloc[-24:]; A = cr["atr"]
        ax.plot([], []); p.done()
        L = [f"灰色=直近24時間。一番の下げ {100 * cr['fall']:.0f}pips = 4時間足ATR×{cr['fall_atr']:.2f}", f"上げ {100 * cr['rise']:.0f}pips = ×{cr['rise_atr']:.2f}   3以上の大きい方が下げなら急落",
             f"状態: {cr['crisis']}  → 急落で買いは×(資料の文は買いだけ)"]
    elif key == "K07":
        ax, p, st_ = struct_chart(c, m, h, "W", n=70); p.done()
        L = [f"週足の形={st_['word']}  向き={'買い' if sg > 0 else '売り'}", "形が同じ向き○ / 逆×/ どちらでもない？(記録だけ)"]
    elif key in ("K08", "K15") and key == "K08":
        for i, t_ in enumerate(("D", "H4")):
            side = c.side(t_, k)[0]
            ax, p, st_ = struct_chart(c, m, h, t_, i=i, k=2, n=80, extra=f"  波の向き={ {1: '上', -1: '下', 0: '決めない'}[side] }"); p.done()
        L = [f"日足か4時間足の『波の向き』か『形』が{'下' if sg > 0 else '上'}なら×", "(波の向き=upper_fix の波。61.8%超の戻りは決めない)"]
    elif key in ("K09", "K31", "K24", "K29", "K30", "K36"):
        ax, p = chart(c, m, h, tf, n=legn(c, m)); leg_of(c, m, p); band_of(p, m)
        fl = s["flip"]
        if fl: p.hline(fl["line"], BLUE if fl["ok"] else GRAY, f"役割が変わった線 {fl['line']:.3f}" + ("" if fl["ok"] else "(資格なし)"))
        entry_lines(p, m, False, False)
        lo = v6b.mir(c.d, sg)[0]; pbm = float(lo[s["fbar"] + 1:k + 1].min()) if s["fbar"] < k else float(sg * s["F"])
        p.hline(sg * pbm, ORG, f"戻りの一番深い所 {sg * pbm:.3f}", ls=":"); p.done()
        x = v["k30"]
        L = [f"戻りの深さ {100 * s['depth']:.1f}%   帯(余白は波の足ATR×0.25){s['band'][0]}〜{s['band'][1]}",
             f"軸A帯={'○' if x['A'] else '×'}(入りの底/型の底が帯の中)  軸B型={'○' if x['B'] else '×'}  軸C線={'○' if x['C'] else '×'}  → {x['n']}つ"]
        if key == "K24": L.append(f"帯・線は幅を持たせる: 線は±3pips。入り方は {v['strategy']}(戻り・turn は合図の足の後。抜けは対象外)")
        if key == "K36" and fl: L.append(f"線: 抜け前に反対の役で止まった {fl['role']}回、強い抜け {'あり' if fl['strong'] else 'なし'}、24時間の行き来 {fl['cross']}回")
    elif key == "K10":
        t_ = v["k10"]["tf"]; ax, p = chart(c, m, h, t_, n=100); entry_lines(p, m, False, False)
        e = v["entry"]; A = v["k10"]["atr"] / 100
        ax.axhspan(min(e, e + sg * 3 * A), max(e, e + sg * 3 * A), color=RED, alpha=.08); p.y(e + sg * 3 * A)
        yen = v["k10"]["round"]; p.y(yen) if abs(yen - e) < 6 * A else None
        p.hline(yen, ORG, f"1円キリ番 {yen:.2f}", ls=":", see=abs(yen - e) < 6 * A)
        lv = v["k10"]["level"]
        if lv: p.hline(lv[0], RED, f"壁 {lv[0]:.2f}({lv[1]})", ls=":", see=abs(lv[0] - e) < 6 * A)
        p.done()
        L = [f"赤い帯=入る値段から先 ATR×3={3 * v['k10']['atr']:.0f}pips({TFJ[t_]})", f"キリ番まで {v['k10']['rn_pips']}pips  壁まで {v['k10']['lvl_pips']}pips  帯の中にあれば×"]
    elif key == "K13":
        ax, p = chart(c, m, h, tf, n=120); zigs(c, m, p, tf, labels=True); p.done()
        ls = c.struct(tf, T)
        L = [f"形={ls['word']}: {ls['why']}", f"向き={'買い' if sg > 0 else '売り'}。同じ○ / 逆× / そろわない？"]
    elif key == "K14":
        ax, p, st_ = struct_chart(c, m, h, tf); H = [x for x in st_["swings"] if x[0] == 1]; Lw = [x for x in st_["swings"] if x[0] == -1]
        base = (Lw if sg > 0 else H)
        if base: p.hline(base[-1][2], RED, f"最後の{'谷' if sg > 0 else '山'} {base[-1][2]:.3f}", ls="--")
        p.hline(s["S"], "black", f"流れの始点 {s['S']:.3f}", ls=":", see=False); p.done()
        L = [f"終値が最後の押し安値(戻り高値)か流れの始点を割ったら×", f"形={st_['word']}  割れた側={ {1: '上の流れ', -1: '下の流れ', 0: 'なし'}[st_['broke']] }"]
    elif key == "K15":
        n_ = c.n_at(tf, T); g = c.legof(tf, n_); side, ret, up = c.side(tf, k)
        ax, p = chart(c, m, h, tf, n=min(900, max(90, n_ - g["s"] + 20)))
        ax.plot([g["s"] - p.a, g["e"] - p.a], [g["S"], g["E"]], color=PUR, lw=2.5); mark(p, g["s"] - p.a, g["S"], "500本の波の始め", PUR, -18); mark(p, g["e"] - p.a, g["E"], "端", PUR); p.done()
        L = [f"向きの決まり2(v5 の波)の向き={ {1: '上', -1: '下'}[up] }  戻り {ret}  (0.618超は決めない)", f"形={c.struct(tf, T)['word']}。向きが同じで形が逆でなく、レンジでなければ○",
             "注意: 利確・帯に使う波(流れの始点)とは別の計算"]
    elif key in ("K17", "K18", "K20", "K22"):
        for i, t_ in enumerate(dict.fromkeys((tf, "H4")) if key == "K22" else (tf,)):
            res = c.tlines(t_, T)
            ax, p = chart(c, m, h, t_, n=215, i=i, k=len(dict.fromkeys((tf, "H4"))) if key == "K22" else 1)
            for side in (1, -1):
                ln = res[side]["line"]
                if not ln: continue
                col = BLUE if side == sg else RED
                x0 = ln["s0"] - p.a; xs = np.array([max(x0, 0), p.n - 1])
                ax.plot(xs, ln["p0"] + ln["slope"] * (xs - x0), color=col, lw=2.2); p.y(ln["now"])
                for j in ln["touches"]: mark(p, j - p.a, ln["p0"] + ln["slope"] * (j - ln["s0"]), "", col)
                if key == "K18":
                    for s0, e_, sl in ln["others"]:
                        px = float(c.arr[t_][2 if side > 0 else 1][s0]); a_ = max(s0 - p.a, 0)
                        ax.plot([a_, p.n - 1], [px + sl * (a_ - (s0 - p.a)), px + sl * (p.n - 1 - (s0 - p.a))], color=col, lw=.8, ls=":")
            if key == "K22": entry_lines(p, m, False, True)
            p.done()
        res = c.tlines(tf, T)
        L = [f"青=向き側の線、赤=逆側の線、丸=触れた所({TFJ[tf]})",
             dict(K17=f"線が1本でも引ければ○。下側{'あり' if res[1]['line'] else 'なし'} / 上側{'あり' if res[-1]['line'] else 'なし'}",
                  K18="同じ期間の候補(点線)の中で傾きが一番急な1本(実線)を使う",
                  K20=f"持ち主の条件(20本以上離れ、間に2回)だけで引き、足した条件で消さない。間を実体が割る線も残す(向き側{res[sg]['crossed_between']}本)",
                  K22=f"入る値段と利確の間に逆側の斜め線があれば×: {v['opp_tl']}")[key]]
    elif key == "K23":
        o = v["k23_on"]; t_ = o["tf"]; marks = o["marks"]
        ax, p = chart(c, m, h, t_, n=min(1100, max(100, c.n_at(t_, T) - min(marks) + 15) if marks else 150))
        p.hline(o["line"], PUR, f"線 {o['line']:.3f}")
        for j in marks: mark(p, j - p.a, o["line"], "", BLUE)
        p.done()
        L = [f"丸=触れて止まった所 {o['touches']}回(うち反対の役 {o['role']}回)  抜け(行き来) {o['breaks']}回", "止まり2回以上 かつ 抜け3回未満なら○。抜けの前 約10日を数える"]
    elif key == "K25":
        cv = c.converge(tf, T); ax, p = chart(c, m, h, tf, n=90)
        if cv["pts"]:
            for nm_, col in (("upper", RED), ("lower", BLUE)):
                t0, v0, t1, v1 = cv["pts"][nm_]; x0, x1 = p.pos_time(t0), p.pos_time(t1)
                if x1 != x0:
                    y_end = v0 + (v1 - v0) / (x1 - x0) * (p.n - 1 - x0); ax.plot([x0, p.n - 1], [v0, y_end], color=col, lw=2); p.y(y_end)
                mark(p, x0, v0, "", col); mark(p, x1, v1, "", col)
        p.done(); n_ = cv["n"]
        L = [f"直近2つの山を結ぶ線と2つの谷を結ぶ線。収束={n_.get('収束している')} 線の中={n_.get('線の中')} どちらか抜けた={n_.get('どちらか抜けた')}", "収束していて中にいて抜けていなければ×"]
    elif key in ("K27", "K28", "K33", "K34"):
        flip = r["type"] == "flip"
        t_ = "M5" if flip else r["ptf"]; i_ = r["brk"] if flip else r["tbrk"]
        first = i_ - 30 if flip else min(b for _, b, _ in r["tpts"])
        z = int(np.searchsorted(c.ends[t_], T, "right"))
        ax, p = chart(c, m, h, t_, n=max(60, min(400, z - min(first, i_ - 30) + 12)))
        line_of(p, m, "首" if not flip else "線")
        x = i_ - p.a
        if 0 <= x < p.n: ax.axvspan(x - .5, x + .5, color=PUR, alpha=.25)
        if 0 <= x + 1 < p.n: ax.axvspan(x + .5, x + 1.5, color=GOLD, alpha=.25)
        if not flip:
            for nm_, b, val in r["tpts"]: mark(p, b - p.a, val, (d6.LAB if sg > 0 else d6.LABS)[nm_], BLUE, -18 if (nm_ in v6.BOTTOMS) == (sg > 0) else 10)
        a5 = float(c.X["atr"][t_][i_]) if not flip else float(c.d.a[i_])
        p.hline(r["line"] + sg * .3 * a5, ORG, "首+0.3ATR", ls=":", lw=1.4)
        if key == "K27": ax.axvspan(x - 12.5, x - .5, color=GRN, alpha=.12)
        p.done()
        cl = c.arr[t_][3]
        base = f"紫=抜けた足 終値 {cl[i_]:.3f}(線から {100 * sg * (cl[i_] - r['line']):.1f}pips、ATR×{sg * (cl[i_] - r['line']) / a5:.2f}) 黄=次の足 {cl[i_ + 1]:.3f}"
        if key == "K27":
            x_ = v["k27"]; L = ["緑=抜けの前12本(ためこみを見る所)", f"印1ためこみ={x_['build']} 印2上の足={x_['htf']} 印3先の損切り(推定)={x_['stops']}", "3つそろえば○(抜けの入りだけ)"]
        elif key == "K28": L = [base, "実体の終値が0.3ATR以上先 + 次の足が同じ向き。抜けていない型は入る瞬間にならないので×の例は無い"]
        elif key == "K33": L = [f"型: {v6.KINDJ.get(r['kind'], '-')}。点と首を抜けた足", base, "首を実体で抜けた型だけを型と数える。×の例は作りの上で無い"]
        else:
            vals = [val for nm_, _, val in r["tpts"] if nm_ in v6.BOTTOMS]
            L = [f"二つの{'底' if sg > 0 else '天井'} {', '.join(f'{x_:.3f}' for x_ in vals)}  差 {100 * (max(vals) - min(vals)):.1f}pips", f"型の足ATR比 {r['diff']:.2f} → 0.5以内なら○"]
    elif key in ("K38", "K39"):
        ax, p = chart(c, m, h, "M15" if size == "BIG" else "M5", n=80)
        if r["type"] != "flip":
            for nm_, b, val in r["pts"]: mark(p, at(c, p, b), val, (d6.LAB if sg > 0 else d6.LABS)[nm_])
        entry_lines(p, m, False, False); p.done()
        L = ["認識できる: 二つ底/天井・三つ底/天井・逆三尊/三尊", "できない: 旗・三角・ウェッジ・第2波" if key == "K38" else "前のアプリの方法は未確認", "いつも？(判定していない)"]
    elif key in ("K40", "K41"):
        ax, p = chart(c, m, h, "M5", n=50); tol = .25 * float(c.X["atr"]["H4"][c.n_at("H4", T) - 1])
        if key == "K40":
            band_of(p, m)
            fl = s["flip"]
            if fl and fl["ok"]:
                ax.axhspan(fl["line"] - Z - tol, fl["line"] + Z + tol, color=BLUE, alpha=.12); p.hline(fl["line"], BLUE, f"線 {fl['line']:.3f}±余白")
            for h_ in v["k40"]["hits"]:
                t__ = c.d.end["M5"][h_[3]] if h_[0] == "5分足" else c.ends["M15"][h_[3]]
                x = int(np.searchsorted(c.ends["M5"], t__, "left")) - p.a
                if 0 <= x < p.n: mark(p, x, float(p.x.l.iat[x] if sg > 0 else p.x.h.iat[x]), f"{h_[0]} {h_[1]}", GRN, -18)
            entry_lines(p, m, False, False); p.done()
            L = [f"帯か線(余白 4時間足ATR×0.25={100 * tol:.0f}pips)に重なる反転の足があれば○", f"見つかった足: {[h_[:3] for h_ in v['k40']['hits']] or 'なし'}"]
        else:
            x = p.n - 1; mark(p, x, float(p.x.l.iat[x]), "最後の5分足", GRN, -18); entry_lines(p, m, False, False); p.done()
            L = [f"最後の5分足の名前: {v['k40']['c5'] or 'なし'}", "ピンバー/包み足/はらみ足/大陽線などの名前が付けば○(定義は items.candle)"]
    elif key == "K42":
        start = v["iL"] if r["type"] == "flip" else r["brk"]
        ax, p = chart(c, m, h, "M5", n=max(40, min(200, k - start + 20))); line_of(p, m)
        for j in range(start, k + 1):
            body = sg * (c.d.c[j] - c.d.o[j])
            if body >= c.d.a[j] - 1e-9: mark(p, j - p.a, float(c.d.c[j]), f"{body / c.d.a[j]:.1f}", ORG)
        x = start - p.a
        if 0 <= x < p.n: ax.axvline(x, color=GRAY, ls=":")
        entry_lines(p, m, False, False); p.done()
        L = [f"点線({'折り返しの安値' if r['type'] == 'flip' else '抜けた足'})から判断の足までで、向きの実体がATR×1以上の足(丸=倍率)", f"逆の長いヒゲが無い足が1本でもあれば○  一番大きい {v['k42']['best']}倍"]
    elif key == "K43":
        ax, p = line_chart(c, m, h, "M5"); ax.axhspan(r["line"] - Z, r["line"] + Z, color=PUR, alpha=.15)
        if v.get("iL") is not None: mark(p, v["iL"] - p.a, float(c.d.l[v["iL"]] if sg > 0 else c.d.h[v["iL"]]), "戻りの先", "black", -18)
        p.done()
        L = ["戻り/turn の入りだけ: 線の帯(±3pips)まで戻って反発したか", f"入り方 {v['strategy']}。抜けの入りは対象外(-)。×は作りの上で出ない"]
    elif key == "K44":
        ax, p = line_chart(c, m, h, "M5"); p.done()
        L = ["入る理由は線/首の値段の動き。指標は理由に入れていない", "作りの上でいつも○(指標を消して同じ入りになるかは試していない)"]
    elif key == "K45":
        t_ = v["k45"]["tf"]; ax, p = chart(c, m, h, t_, n=90, frac=(.52, .87))
        x = c.bars_(t_, c.n_at(t_, T), 600); I = items.indicators(x)
        for nm_, col in (("s20", BLUE), ("up1", GRAY), ("dn1", GRAY), ("s75", PUR)): ax.plot(range(p.n), I[nm_].iloc[-p.n:].values, color=col, lw=1.2)
        p.done()
        a2 = h.fig.add_axes([h.x0, .33, .37, .13]); a2.plot(I["mac"].iloc[-90:].values, color=BLUE); a2.plot(I["sig"].iloc[-90:].values, color=RED); a2.bar(range(90), I["his"].iloc[-90:].values, color=GRAY)
        a2.set_title("MACD(青)・シグナル(赤)", fontsize=14, loc="left")
        L = [f"状態={v['k45']['state']}  RSI={v['k45']['rsi']}  MACD={v['k45']['macd']}/{v['k45']['sig']}  {v['k45']['bb']}", "状態がスクイーズなら×(待つ)。それ以外は○"]
    elif key in ("K47", "K48", "K49", "K50"):
        ax, p = line_chart(c, m, h, "M15" if size == "BIG" else "M5", n=80, frac=(.56, .87)); p.done()
        if key == "K47":
            table_ax(h, [(f"{v['k47'][a]}  {a}", mcol(v['k47'][a])) for a in v["k47"]]); L = ["8項目を○×？で記録できていれば○(中身の一覧)"]
        elif key == "K48":
            table_ax(h, [(f"{x}  {a}", mcol(x)) for a, x in v["k48"]["signs"].items()]); L = [f"逆(×)が {v['k48']['against']}個。2個以上なら×(割れている)"]
        elif key == "K49":
            table_ax(h, [(f"{x}  {a}", mcol(x)) for a, x in v["k49"]["axes"].items()]); L = [f"○が {v['k49']['n']}/5。3以上で○"]
        else:
            lab = dict(q1="①ダウの向きが明確", q2="②支える線(点数2以上)", q3="③上の足と同じ", q4="④指標(記録)", q5="⑤反転の値動き", q6="⑥損切りが明確")
            table_ax(h, [(f"{v['k50'][a]}  {lab[a]}", mcol(v['k50'][a])) for a in lab]); L = ["①②③⑤⑥が全部○なら○"]
    else:   # K52 K53 K54 K56 K57 K59
        ax, p = chart(c, m, h, "M5", n=max(60, min(150, k - v["stop_bar"] + 40)))
        line_of(p, m); entry_lines(p, m, True, True)
        mark(p, v["stop_bar"] - p.a, float(c.d.l[v["stop_bar"]] if sg > 0 else c.d.h[v["stop_bar"]]), "直前の押し安値" if sg > 0 else "直前の戻り高値", RED, -20 if sg > 0 else 12)
        if key == "K54" and v["edge_stop_pips"] is not None:
            p.hline(v["entry"] - sg * v["edge_stop_pips"] / 100, GRAY, "型の端の損切り(比較)", ls=":")
        p.done()
        L = {"K52": [f"判断の足で 入る{v['entry']} 損切り{v['stop']} 利確{v['target']} を決めて表に残す", "入った後は計算していないので、動かす処理は無い(○は作りの上)"],
             "K53": [f"損切り=直前の5分足の{'安値' if sg > 0 else '高値'}(左右2本)から1pip+スプレッド外 = {v['stop_pips']}pips", "いつも○(作りの上)"],
             "K54": [f"損切り幅はチャートの安値で決まる {v['stop_pips']}pips(ATRの倍や固定pipsではない)", "いつも○(作りの上)"],
             "K56": [f"利確 {v['t_pips']}pips ÷ 損切り {v['stop_pips']}pips = {v['rr']}倍。2以上で○"],
             "K57": [f"利確={v['tname']} {v['target']}(波の足の確定した山谷か波の端で、一番近い物)", "先に山谷が無い時だけ×"],
             "K59": ["後の振り返り。結果を見ていないので書けない(いつも？)"]}[key]
    return L


def items_one(c, key, E, M):
    fig = plt.figure(figsize=(30, 17))
    fig.text(.008, .965, f"項目 {key}  {SHORT[key]}  ({'★入りを止める項目' if key in v6b.STOPS else '記録だけ'})  左=○の例 / 右=×の例   {NOTE}", fontsize=26, fontweight="bold")
    wants = [("○", "×")]
    a, b = wants[0]
    rows = []
    for want in (a, b):
        hit = None
        for tab, nm in ((E, "入った回"), (M, "見送った瞬間")):
            x = tab[tab[key] == want]
            if len(x):
                pick = x.iloc[0]
                if want == "○" and key in ("K20", "K25"):          # 絵に見える物がある例を選ぶ
                    for q in x.head(120).to_dict("records"):
                        m_ = get(c, q)
                        shown = (c.converge(m_["tf"], m_["T"])["pts"] if key == "K25"
                                 else c.tlines(m_["tf"], m_["T"])[m_["sg"]]["crossed_between"])
                        if shown: pick = pd.Series(q); break
                hit = (pick.to_dict(), nm); break
        rows.append((want, hit))
    others = [x for x in ("？", "-") if (M[key] == x).any()]
    for idx, (want, hit) in enumerate(rows):
        x0 = .03 + .5 * idx
        if hit is None and others:
            x = M[M[key] == others[0]]; hit = (x.iloc[0].to_dict(), "瞬間"); note = f"{want}の例は無い。代わりに {others.pop(0)} の例"
        elif hit is None:
            fig.text(x0 + .05, .55, f"「{want}」の例は {len(M)} の瞬間の中に無い", fontsize=28, color=GRAY); continue
        else:
            note = f"{want}の例({hit[1]})"
        row = hit[0]
        if not isinstance(row.get("name"), str): row["name"] = ""
        m = get(c, row)
        fig.text(x0, .915, f"{note}: {row['name']} {title(m)}  判定={m['ans'][key]}", fontsize=19, color=mcol(m["ans"][key]))
        h = Half(fig, x0)
        lines = d_item(key, c, m, h)
        y = .245
        for t in lines:
            for part in textwrap.wrap(t, 62):
                fig.text(x0, y, part, fontsize=18); y -= .03
    fig.savefig(OUT / f"item_{key}.png", dpi=60); plt.close(fig)


def contact(names, prefix):
    from PIL import Image
    for n in range(0, len(names), 6):
        ims = [Image.open(OUT / f"{nm}.png").convert("RGB") for nm in names[n:n + 6]]
        w, h = 900, int(900 * ims[0].height / ims[0].width)
        page = Image.new("RGB", (2 * w, 3 * h), "white")
        for j, im in enumerate(ims): page.paste(im.resize((w, h), Image.LANCZOS), ((j % 2) * w, (j // 2) * h))
        page.save(OUT / f"{prefix}_{n // 6 + 1:02d}.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    mode = sys.argv[1]
    E = csv("entries_b")
    if mode == "contact":
        contact([x for x in E.name.head(MAX)], "contact_b")
        contact([f"item_{k}" for k in IDS], "contact_item")
    else:
        m1, c = v6.load_all()
        a, b = int(sys.argv[2]), int(sys.argv[3])
        if mode == "sheets":
            for row in E.head(MAX).iloc[a:b].to_dict("records"):
                sheet(c, row); print(row["name"], flush=True)
        else:
            M = csv("all_moments_b")
            for key in (sys.argv[4:] or IDS[a:b]):
                items_one(c, key, E, M); print(key, flush=True)
