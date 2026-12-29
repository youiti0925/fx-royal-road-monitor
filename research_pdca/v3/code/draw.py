"""python -B draw.py : sample sheets, chosen by fixed seed AFTER all rules. Every chart ends at the sign bar; the entry is a star after it.
Nothing after the entry is read or drawn. 実験."""
import csv, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import v3                                                  # noqa: E402  (runs the conditions gate first)
from v3 import np, pd, JST, SEED, Z, upper, items          # noqa: E402
import matplotlib; matplotlib.use("Agg")                   # noqa: E402,E702
import matplotlib.pyplot as plt                            # noqa: E402
from matplotlib import font_manager as fm                  # noqa: E402
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/v3"
C_LINE, C_STOP, C_TGT, C_T2, C_WALL = "#0044dd", "#c00000", "#8a6d00", "#666666", "#7a00cc"
ARROW = {1: "上", -1: "下", 0: "決めない"}


def candles(ax, w, lw=1.0):
    for k, (o, h, l, c) in enumerate(zip(w.o, w.h, w.l, w.c)):
        col = "#1a9b8a" if c >= o else "#e04848"
        ax.vlines(k, l, h, color=col, lw=lw)
        ax.add_patch(plt.Rectangle((k - .35, min(o, c)), .7, max(abs(c - o), .002), color=col))


def spread_labels(ys, gap, lo, hi):
    idx = np.argsort(ys); pos = np.clip(np.array(ys, float)[idx], lo, hi)
    for _ in range(400):
        for q in range(1, len(pos)):
            x = gap - (pos[q] - pos[q - 1])
            if x > 0: pos[q - 1] -= x / 2; pos[q] += x / 2
        pos = np.clip(pos, lo, hi)
    out = np.empty(len(pos)); out[idx] = pos
    return out


def side_labels(ax, lab, right, ylo, yhi, size=14.5, gap=.125):
    ys = spread_labels([v for v, _, _ in lab], gap * (yhi - ylo), ylo + .055 * (yhi - ylo), yhi - .055 * (yhi - ylo))
    tx = right + .04 * (right + 2)
    for (v, txt, col), y in zip(lab, ys):
        ax.plot([right, tx - .15], [min(max(v, ylo), yhi), y], color=col, lw=1, clip_on=False)
        ax.text(tx, y, txt, fontsize=size, color=col, va="center", clip_on=False, bbox=dict(fc="white", ec="none", pad=1))


def ticks(ax, w, count=8):
    n = len(w); step = max(1, n // count)
    ax.set_xticks(range(0, n - step // 3, step))
    ax.set_xticklabels([f"{t.month}/{t.day}\n{t.hour:02d}:{t.minute:02d}" for t in w.t.iloc[:n - step // 3:step]], fontsize=13)
    ax.tick_params(axis="y", labelsize=13); ax.grid(alpha=.25)


def cond_counts():
    rows = list(csv.DictReader(open(HERE / "CONDITIONS_USED.csv", encoding="utf-8")))
    n = {k: sum(r["in_reading"] == k for r in rows) for k in ("in", "part", "no")}
    return f"【条件の点検】資料の必須45項目のうち 入っている {n['in']}(うち絵で確かめた {n['in']})・半分 {n['part']}・入っていない {n['no']}。全部の条件での評価ではない。"


def names(k):
    return "・".join(k["names"]) if k["names"] else "名前なし"


def shape(r):
    if r["type"] == "flip": return "レジサポ転換"
    buy = r["sg"] > 0
    return ("逆三尊" if buy else "三尊") if r["kind"] == "hs" else ("二つ底" if buy else "二つ天井")


def panel_m5(ax, c, r, rec, reject):
    d, sg = c.d, r["sg"]; buy = sg > 0; k = r["sign_bar"]; L = r["line"]; pat = r["type"] == "pattern"
    first = r["q"] if pat else r["brk"]
    a = max(0, first - (20 if pat else 30))
    if k - a < 70: a = max(0, k - 70)
    w = c.X["M5"].iloc[a:k + 1].reset_index(drop=True); n = len(w)
    right = n + max(6, n // 12)
    candles(ax, w)
    lv = [w.l.min(), w.h.max(), r["stop"], r["entry"], L]
    lo, hi = min(lv), max(lv); span = hi - lo
    on1 = lo - .6 * span <= r["target1"] <= hi + .6 * span
    if on1: lo, hi = min(lo, r["target1"]), max(hi, r["target1"])
    on2 = lo - .25 * (hi - lo) <= r["flow"] <= hi + .25 * (hi - lo)
    if on2: lo, hi = min(lo, r["flow"]), max(hi, r["flow"])
    span = hi - lo; ylo, yhi = lo - .12 * span, hi + .12 * span
    ax.set_ylim(ylo, yhi); ax.set_xlim(-1.5, right)
    ax.axhspan(L - Z, L + Z, color=C_LINE, alpha=.11)
    ax.hlines(L, -1.5, right, color=C_LINE, lw=2)
    bx = r["brk"] - a
    ax.axvspan(bx - .5, bx + .5, color=C_WALL, alpha=.22)
    ax.annotate("首を抜けた足" if pat else "線を抜けた足", (bx, .985 if buy else .015), xycoords=("data", "axes fraction"), ha="right",
                va="top" if buy else "bottom", fontsize=14, color=C_WALL)
    ax.axvspan(n - 1.6, n - .4, color="#ffb000", alpha=.35)
    k41 = rec["cand"]
    ax.annotate(f"{'反転の足' if not reject.startswith('F2') else '反転の足ではない'}:{names(k41)}\n実体 {k41['body']:.1f}×ATR", (n - 1.5, .015 if buy else .985),
                xycoords=("data", "axes fraction"), ha="right", va="bottom" if buy else "top", fontsize=14, color="#8a5000",
                bbox=dict(fc="white", ec="none", alpha=.8, pad=1))
    pk = r["peak_bar"] - a
    ax.plot(pk, r["recent"] + sg * .02 * span, "v" if buy else "^", ms=12, color=C_TGT)
    ax.annotate("抜けた後の" + ("高値" if buy else "安値"), (pk, r["recent"] + sg * .04 * span), ha="center", va="bottom" if buy else "top", fontsize=13, color=C_TGT)
    if pat:
        nm = (dict(L1="底1", L2="底2", neck="首の山", LS="左肩", N1="首a", head="頭", N2="首b", RS="右肩") if buy else
              dict(L1="天井1", L2="天井2", neck="首の谷", LS="左肩", N1="首a", head="頭", N2="首b", RS="右肩"))
        for key, b, v in r["pts"]:
            up = (key in ("neck", "N1", "N2")) == buy
            ax.plot(b - a, v, "o", ms=14, mfc="none", mec=C_LINE, mew=2.2)
            ax.annotate(nm[key], (b - a, v), xytext=(0, 11 if up else -11), textcoords="offset points", ha="center", va="bottom" if up else "top",
                        fontsize=14, color=C_LINE, fontweight="bold")
    ax.hlines(r["stop"], max(pk, 0), right, color=C_STOP, lw=2.6, ls=(0, (7, 3)))
    if on1: ax.hlines(r["target1"], n - 12, right, color=C_TGT, lw=2.4, ls="-.")
    if on2: ax.hlines(r["flow"], n - 12, right, color=C_T2, lw=2, ls=":")
    ax.plot(n, r["entry"], "*", ms=24, color=C_STOP if reject else "black", mfc="none" if reject else "black", mew=2, zorder=6)
    out = lambda on, v: "" if on else f"(図の{'上' if v > hi else '下'}の外)"
    clip = lambda v: min(max(v, ylo), yhi)
    lname = ("首の線" if pat else f"{'1時間足' if r['line_tf'] == 'H1' else '15分足'}の{'山' if buy else '谷'}の線")
    lab = [(L, f"{lname} {L:.3f}\n青い帯 = ±3pips", C_LINE),
           (r["entry"], f"{'☆入らない値段' if reject else '★入る値段'} {r['entry']:.3f}\n線から {r['dist_line_pips']}pips", "black"),
           (r["stop"], f"損切り {r['stop']:.3f}\n入る所から {r['stop_pips']}pips", C_STOP),
           (clip(r["target1"]), f"利確1 {r['target1']:.3f}{out(on1, r['target1'])}\n{r['t1_pips']}pips  RR {r['rr']}\n({'型の高さぶん' if pat else '抜けた後の' + ('高値' if buy else '安値')})", C_TGT),
           (clip(r["flow"]), f"利確2(参考) {r['flow']:.3f}\n{r['t2_pips']}pips 流れの{'高値' if buy else '安値'}{out(on2, r['flow'])}", C_T2)]
    side_labels(ax, lab, right, ylo, yhi)
    ticks(ax, w, 9)
    ax.set_title("5分足(反転の足で切ってあります。★は次の足の始値。その先は描いていません)", fontsize=16, loc="left")


def panel_leg(ax, c, r, rec):
    d, sg = c.d, r["sg"]; buy = sg > 0; k = r["sign_bar"]; size = r["size"]
    dtf = v3.DTF[size]; X = c.X[dtf]; g = r["leg"]
    T = d.end["M5"][k]
    ts = X.t.iat[g["s"]]
    pbar = r["fbar"] + 1 + int(np.argmin(sg * (d.l if buy else d.h)[r["fbar"] + 1:k + 1]))
    pb = float((d.l if buy else d.h)[pbar])
    for tf in ("H1", "H4"):
        x = c.X[tf]; end = d.end[tf]
        z = int(np.searchsorted(end, T, "right"))
        s0 = int((x.t < ts).sum())
        a = max(0, min(s0 - 12, z - 90))
        if z - a <= 420 or tf == "H4": break
    w = x.iloc[a:z].reset_index(drop=True); n = len(w); right = n + max(3, n // 25)
    candles(ax, w)
    pos = lambda jst: min(int((w.end.values <= (jst - JST).to_datetime64()).sum()), n - 1) if jst >= w.t.iat[0] else 0
    X_M5t = c.X["M5"].t
    xF, xP = pos(X_M5t.iat[r["fbar"]]), pos(X_M5t.iat[pbar])
    xS = pos(ts)
    vals = [w.l.min(), w.h.max(), r["S"], r["F"]]
    lo, hi = min(vals), max(vals); span = hi - lo
    ylo, yhi = lo - .10 * span, hi + .10 * span
    ax.set_ylim(ylo, yhi); ax.set_xlim(-1, right)
    ax.plot([xS, xF], [r["S"], r["F"]], color="black", lw=2.2)
    ax.plot([xF, xP], [r["F"], pb], color="black", lw=2.2, ls="--")
    ax.annotate("波の始まり", (xS, r["S"]), xytext=(0, -6 if buy else 6), textcoords="offset points", ha="left" if xS < n * .5 else "right", va="top" if buy else "bottom", fontsize=14)
    ax.annotate("波の端", (xF, r["F"]), xytext=(0, 6 if buy else -6), textcoords="offset points", ha="center", va="bottom" if buy else "top", fontsize=14)
    ax.plot(xP, pb, "o", ms=13, mfc="none", mec="black", mew=2.2)
    depth = 100 * sg * (r["F"] - pb) / (sg * (r["F"] - r["S"]))
    ax.annotate(f"戻りの先 深さ {depth:.0f}%", (xP, pb), xytext=(-6, -9 if buy else 9), textcoords="offset points", ha="right", va="top" if buy else "bottom",
                fontsize=14, fontweight="bold", bbox=dict(fc="white", ec="none", alpha=.8, pad=1))
    lab = []
    for frac, txt in ((.5, "50%"), (.618, "61.8%")):
        v = r["F"] - (r["F"] - r["S"]) * frac
        ax.hlines(v, xF, right, color="#999999", lw=1, ls=":")
        lab.append((v, f"戻り{txt} {v:.2f}", "#666666"))
    xq = pos(X_M5t.iat[r["q"]]) if r["type"] == "pattern" else pos(c.X[r["line_tf"]].t.iat[r["q"]])
    ax.hlines(r["line"], xq, right, color=C_LINE, lw=1.8)
    lab.append((r["line"], f"入る線 {r['line']:.2f}", C_LINE))
    W = rec["walls"]
    for v, txt in (((W["level"][0], f"壁: {W['level'][1]}") if W["level"] else (None, "")), (W["round"], "壁: キリ番")):
        if v is None: continue
        on = ylo <= v <= yhi
        if on: ax.hlines(v, xP, right, color=C_WALL, lw=1.6, ls=(0, (2, 2)))
        lab.append((min(max(v, ylo), yhi), f"{txt} {v:.2f}" + ("" if on else "(図の外)"), C_WALL))
    bad = title_reject[0]
    ax.plot(n, r["entry"], "*", ms=17, color=C_STOP if bad else "black", mfc="none" if bad else "black", mew=1.6, zorder=6)
    side_labels(ax, lab, right, ylo, yhi, 13.5, .115)
    ticks(ax, w, 9)
    ax.set_title(f"{'1時間足' if tf == 'H1' else '4時間足(波が長いので1時間足の代わり)'}で見た波と戻り(波は{'4時間足' if size == 'BIG' else '1時間足'}で測る)", fontsize=16, loc="left")


def table(fig, c, r, rec, x0=.750):
    sg, size = r["sg"], r["size"]; buy = sg > 0
    y = [.915]

    def put(text, col="black", fs=15, dy=.0225, bold=False, x=x0):
        fig.text(x, y[0], text, fontsize=fs, color=col, va="top", fontweight="bold" if bold else "normal"); y[0] -= dy

    def cells(vals, fs=14.5, bold=False):
        for px, v in zip((x0, x0 + .052, x0 + .140, x0 + .210), vals):
            fig.text(px, y[0], v, fontsize=fs, va="top", fontweight="bold" if bold else "normal")
        y[0] -= .0215
    m = lambda s: "？" if not s else "○" if s == sg else "×"
    put(f"向き(○={'買い' if buy else '売り'}と同じ ×=逆 ？=決めない)", bold=True)
    cells(("足", "今回使う波", "前の決まり", "ダウの形"), 13.5, True)
    for q, nm in (("W", "週足"), ("D", "日足"), ("H4", "4時間"), ("H1", "1時間")):
        wave = "-(記録なし)" if q == "W" else f"{m(rec['sides'][q][0])} {ARROW[rec['sides'][q][0]]}"
        o = rec["dirs"][q]
        cells((nm, wave, f"{m(o)} {ARROW[o] if o else '不明'}", rec["k13"][q].replace("(そろわない)", "")))
    y[0] -= .008
    htf = v3.HTF[size]
    k = rec["cand"]; n47, n49, n50 = rec["k47"]["n"], rec["k49"]["n"], rec["k50"]["n"]
    W = rec["walls"]
    put(f"K08 上の足({'日足' if htf == 'D' else '4時間足'}の波)が逆: {'ある ×' if rec['sides'][htf][0] == -sg else 'ない ○'}")
    put(f"K06 24時間の急な動き: {r['k06']}(最大 4H ATR×{r['k06_atr']})")
    put(f"K03 指標 前後60分: {'ある ' + r['k03_names'] if r['k03'] == 'yes' else '不明(表に無い指標あり)'}")
    if W["level"]:
        put(f"K10 先の節目: {W['level'][0]:.2f} まで {W['level_pips']}pips(1H ATR×{W['level_atr_H1']})")
    else:
        put("K10 先の節目: データ内にない")
    put(f"      次のキリ番 {W['round']:.0f} まで {W['round_pips']}pips")
    put(f"K09 4時間足の帯まで戻った: {'ある' if rec['k09']['value'] == 'yes' else 'ない'}")
    put(f"K31 戻りの深さ {rec['depth']:.0f}%(50〜61.8%: {'ある' if 50 <= rec['depth'] <= 61.8 else 'ない'})")
    put(f"K40/41 5分足: {names(k)}")
    put(f"      実体 {k['body']:.1f}×ATR 上ヒゲ {k['uw']:.1f} 下ヒゲ {k['lw']:.1f}")
    put(f"      15分足: {names(rec['cand15'])}")
    put(f"K42 確認足(実体ATR×1以上): {'ある ○' if rec['k42'] else 'ない'}")
    k45 = rec["k45"]
    put(f"K45 指標({'1時間' if size == 'BIG' else '15分'}足): {dict(yes='○', no='×', unknown='？')[k45['value']]} 状態={k45['n']['状態']} RSI {k45['n']['RSI']:.0f}")
    put(f"K47 8項目: ○{n47['賛成']} ×{n47['反対']} ？{n47['不明']}(8個中○{n47['賛成']})")
    items_ = list(n47["項目"].items())
    short = {"上位足の向き": "上の足", "ダウ構造": "ダウ", "サポート/レジスタンス": "帯", "チャートの型": "型", "ローソク足の反応": "足",
             "インジケーター": "指標", "ファンダメンタルズ": "金利", "リスク位置": "壁"}
    put("      " + " ".join(short[a] + b[0] for a, b in items_[:4]), fs=14)
    put("      " + " ".join(short[a] + b[0] for a, b in items_[4:]), fs=14)
    put(f"K49 5軸: ○{n49['数']}/5({n49['区分'].replace('(不明しだい)', '')})")
    put(f"K50 6問: ○{sum(v == '○' for v in n50['質問'].values())}/6({n50['判定']})")
    y[0] -= .008
    bk = sg * (c.d.c[r["brk"]] - r["line"]) / c.d.a[r["brk"]]
    put(f"K28 抜け: 終値が線の先 {bk:.1f}×ATR、次の足も先 ○")
    inz = abs(r["entry"] - r["line"]) <= Z + 1e-9
    put(f"K24 入る値段が帯の中: {'○' if inz else '×'}({r['dist_line_pips']}pips)")
    put(f"K56 RR {r['rr']}(2以上: {'○' if r['rr'] >= 2 else '×'})")
    put("K52 損切り・利確は入る前に決定 ○")
    put("(入る/見送りを決めるのは K08・K06・K03・K24・K56。他は記録)", "#555555", 13)


title_reject = [""]


def draw(c, r, path, title, reject=""):
    title_reject[0] = reject
    rec = v3.records(c, r); buy = r["sg"] > 0
    fig = plt.figure(figsize=(25, 16.5))
    ax = fig.add_axes([.035, .465, .555, .400 if reject else .425]); ax2 = fig.add_axes([.035, .085, .555, .315])
    panel_m5(ax, c, r, rec, reject)
    panel_leg(ax2, c, r, rec)
    table(fig, c, r, rec)
    when = str(r["time_utc"] + JST)[:16]
    fig.text(.015, .975, f"{title}  {'大きい波' if r['size'] == 'BIG' else '小さい波'}・{'買い' if buy else '売り'}・{shape(r)}   "
             f"{'入らなかった時' if reject else '入った時'} {when}(日本時間)   スプレッド {r['spread_pips']}pips", fontsize=22, fontweight="bold")
    fig.text(.015, .945, f"損切り {r['stop_pips']}pips / 利確1 {r['t1_pips']}pips / RR {r['rr']}"
             + (f" / 型の高さ {100 * r['height']:.1f}pips(損切りは {r['stop_pips'] / (100 * r['height']):.2f}倍)。右肩・2つ目の外なら {100 * r['sg'] * (r['entry'] - r['shoulder']) + r['spread_pips'] + 1:.1f}pips"
                if r["type"] == "pattern" else ""), fontsize=16)
    if reject:
        fig.text(.015, .915, f"【見送り】{reject}", fontsize=20, color=C_STOP, fontweight="bold")
    fig.text(.015, .030, "【実験・見本】結果は描いていません 観測専用 / READY通知不可 / 売買未使用", fontsize=15)
    fig.text(.015, .008, cond_counts(), fontsize=15)
    fig.savefig(path, dpi=80); plt.close(fig)


def at_bar(c, r, k):
    """numbers of a line at bar k for a 見送り sheet where no entry was made."""
    km, e, spread = v3.entry_at(c, r, k)
    v3.levels_for(c, r, k, km, e, spread)
    return v3.gates(c, r)


def main():
    m1 = v3.v2.load()
    c, res = v3.run(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"): f.unlink()
    index = []
    E = v3.twenty(res)
    for n, r in enumerate(E, 1):
        name = f"sample_{n:02d}_{r['size']}_{r['type']}.png"
        draw(c, r, OUT / name, f"見本{n}")
        index.append(dict(file=name, **v3.row(r)))
    flips = [r for s in ("BIG", "SMALL") for r in res[(s, "flip")][0]]
    rng = np.random.default_rng([SEED, 7])

    def pick(f):
        P = sorted([r for r in flips if f(r)], key=lambda r: (r["brk"], r["size"], r["sg"]))
        return dict(P[int(rng.integers(len(P)))]), len(P)
    def against(c, r):
        """the touch bar still runs against the side (not a sign), and the next open would be at the line."""
        k = r["touch_bar"]; got = v3.entry_at(c, r, k)
        return got is not None and r["sg"] * (c.d.c[k] - c.d.o[k]) < 0 and r["sg"] * (c.d.c[k] - r["line"]) > 0 and abs(got[1] - r["line"]) <= Z
    todo = [
        ("F1", lambda r: r["drop"] == "outzone", lambda r: r["f1"], "F1 反転の足は出たが、次の足の始値が帯(線±3pips)の外。追いかけない(K24)"),
        ("F2", lambda r: r["drop"] in ("nosign_touch", "failed") and r["touch_bar"] is not None and against(c, r), lambda r: r["touch_bar"], "F2 線の帯に触れたが、足はまだ線へ向かう色(反転の足ではない)。ここでは入らない"),
        ("F3", lambda r: r["drop"] == "rr" and r["rr_oldstop"] >= 2, None, "F3 損切りを線の帯の外まで離すと RR 2.0 未満(前の置き方=戻りの先の少し外では帯の中だった)"),
        ("F4", lambda r: r["drop"] == "rr" and r["rr_flow"] >= 4 and r["rr_oldstop"] < 2, None, "F4 近い利確1(抜けた後の先端)まででは RR 2.0 未満。遠い流れの端は使わない"),
        ("F5a", lambda r: r["drop"] == "K08", None, "F5 上の足の波が逆(K08)"),
        ("F5b", lambda r: r["drop"] == "K03", None, "F5 高インパクト指標が60分以内(K03)"),
    ]
    for n, (tag, f, bar, why) in enumerate(todo, 1):
        r, pool = pick(f)
        if bar: at_bar(c, r, bar(r))
        name = f"reject_{n:02d}_{tag}_{r['size']}.png"
        extra = f"  RR {r['rr']}" if tag in ("F3", "F4") else f"  {r['k03_names']}" if tag == "F5b" else ""
        draw(c, r, OUT / name, f"見送り{n}", why + extra)
        index.append(dict(file=name, **{**v3.row(r), "drop": tag}))
        print(name, "pool", pool)
    with open(HERE / "tables/pictures.csv", "w", encoding="utf-8") as f:
        f.write(f"# {v3.BANNER}\n# 実験。結果なし。\n"); pd.DataFrame(index).to_csv(f, index=False)
    print(pd.DataFrame(index).to_string(index=False))


if __name__ == "__main__":
    main()
