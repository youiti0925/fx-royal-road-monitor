"""実験。観測専用 / 売買未使用。step_ix_l(L1〜L14)の絵 2 枚(1 枚 4 場面)。入る時刻より前の足だけを描く。入った後・勝ち負けは描かない。
主の 1,693 場面から種 20270102 で 8 場面。python3 -B step_ix_l_pics.py [_v2]        (種の 8 場面)
python3 -B step_ix_l_pics.py fix 名前      (直した列の例 4 場面: L13 の夏の日曜の開き・L3・L8・年末の休み。IX_l_名前.png)"""
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image

CODE = Path(__file__).resolve().parent; ROOT = CODE.parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(CODE))
from picture_gate import headline, IF_WORDS, NOTICE      # noqa: E402
import step_ix_l as S                                     # noqa: E402
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False, "font.size": 8.5})
OUT = ROOT / "docs/research/v7_scenes/step_ix"
JST = np.timedelta64(9, "h")
UP, DN = "#1a8f3c", "#d0342c"
NAMES = ["どの足まで見えるか(0〜3)", "首の線の傾き(首の2点)", "斜めの線の触れた数", "線が実体を切った割合", "抜けが節目も抜いた", "抜ける前の横ばい本数",
         "戻りの速さ/行きの速さ", "戻りの段の数", "前の日の高安との位置(0〜2)", "利確の手前に前日/前週の高安", "損切りの先5pipsに注文の所", "利確の手前に5円の大台",
         "今日/今週の始値の有利側(0〜2)", "損切り幅÷1時間足ATR"]


def jst(t, f="%m-%d %H:%M"):
    return pd.Timestamp(t + JST).strftime(f)


def candles(ax, b, a, z):
    for x, k in enumerate(range(a, z)):
        o, h, l, c = (b[q][k] for q in "ohlc"); col = UP if c >= o else DN
        ax.vlines(x, l, h, color=col, lw=.7)
        ax.add_patch(plt.Rectangle((x - .32, min(o, c)), .64, max(abs(c - o), .001), color=col))


def frame(ax, b, a, z, lows, highs, step):
    lo = min(min(b["l"][a:z]), lows); hi = max(max(b["h"][a:z]), highs); pad = (hi - lo) * .05
    ax.set_ylim(lo - pad, hi + pad); n = z - a; ax.set_xlim(-1, n * 1.16)
    tick = list(range(0, n, step)); ax.set_xticks(tick); ax.set_xticklabels([jst(b["end"][a + i]) for i in tick], fontsize=7)
    ax.grid(alpha=.2)
    return lo - pad, hi + pad


def level(ax, n, y, ylim, text, col, ls, used, lw=1.0):
    if not ylim[0] <= y <= ylim[1]:
        top = y > ylim[1]
        used.append((text, y, top)); return
    ax.axhline(y, color=col, ls=ls, lw=lw, alpha=.85)
    ax.text(n * 1.005, y, f"{text} {y:.3f}", color=col, fontsize=6.6, va="center")


def scene(fig, cell, B, q, row):
    sg = 1 if q["向き"] == "買い" else -1; T = S.NS(q["入る時刻_utc"])
    E, SL, TP = float(q["入る値段"]), float(q["損切り"]), float(q["利確"])
    g = cell.subgridspec(1, 3, width_ratios=[2.1, 1.05, 1.0], wspace=.22)
    ax, ah, tx = fig.add_subplot(g[0]), fig.add_subplot(g[1]), fig.add_subplot(g[2]); tx.axis("off")
    at_k, at_j, ia, sl = S.line_fns(B, q)
    m5 = B["M5"]; n5 = S.nclosed(m5, T); e5 = m5["end"]
    brk = int(np.searchsorted(e5, S.NS(q["brk"]), "left")); conf = int(np.searchsorted(e5, S.NS(q["conf"]), "left"))
    astart = int(np.searchsorted(e5, S.NS(q["a_t"]), "left"))
    six = int(row["L6"] or 0); st = B[q["stf"]]; n6 = S.nclosed(st, e5[brk] - S.MIN5)
    flat_a = st["end"][max(n6 - six, 0)] if six else None
    a = min(brk - 40, astart - 5 if astart > brk - 250 else brk - 110)
    if flat_a is not None: a = min(a, int(np.searchsorted(e5, flat_a, "left")) - 4)
    a = max(0, a, n5 - 330); n = n5 - a
    sp = S.prev_of(B, "D", S.keys(q["入る時刻_utc"])[0]); wp = S.prev_of(B, "W", S.keys(q["入る時刻_utc"])[1])
    near = [E, SL, TP]; span = max(max(near) - min(near), max(m5["h"][a:n5]) - min(m5["l"][a:n5]))
    ylim = frame(ax, m5, a, n5, min(near), max(near), max(1, n // 5))
    # 近い節目は枠に入れる
    extra = [y for y in (sp[0], sp[1], wp[0], wp[1]) if ylim[0] - .35 * span <= y <= ylim[1] + .35 * span]
    if extra: ylim = frame(ax, m5, a, n5, min(near + extra), max(near + extra), max(1, n // 5))
    candles(ax, m5, a, n5)
    off = []
    level(ax, n, TP, ylim, IF_WORDS["利確"], "#0b6e2d", "--", off, 1.2)
    level(ax, n, E, ylim, IF_WORDS["入る"], "black", "-", off)
    level(ax, n, SL, ylim, IF_WORDS["損切り"], "#a00000", "--", off, 1.2)
    for name, y, col in (("前日高", sp[0], "#7a3db8"), ("前日安", sp[1], "#7a3db8"), ("前週高", wp[0], "#b87a00"), ("前週安", wp[1], "#b87a00")):
        level(ax, n, y, ylim, name, col, "-.", off)
    if row["L13_日の始値"]:
        level(ax, n, float(row["L13_日の始値"]), ylim, "日の始値", "#0077aa", ":", off)
        level(ax, n, float(row["L13_週の始値"]), ylim, "週の始値", "#006666", ":", off)
    for big in range(100, 200, 5):
        if ylim[0] < big < ylim[1]: level(ax, n, big, ylim, "5円の大台", "#888800", "-", off, 2.0)
    for i, (t, y, top) in enumerate(off):
        ax.text(.01 + .25 * (i % 4), (.965 if top else .02) + (-.055 if top else .055) * (i // 4), f"{'↑' if top else '↓'}{t} {y:.3f}", transform=ax.transAxes, fontsize=6.5)
    ks = [j for j in range(max(a, astart), n5)]
    ax.plot([j - a for j in ks], [at_j(j) for j in ks], color="#1f4fd1", lw=1.6)
    for j, t, col in ((brk, "抜け始め", "#1f4fd1"), (conf, "確かめ", "#555555")):
        if j >= a: ax.axvline(j - a, color=col, lw=.8, alpha=.5); ax.text(j - a, ylim[0] + (ylim[1] - ylim[0]) * (.13 if t == "確かめ" else .19), t, fontsize=6.5, color=col, rotation=90, ha="right")
    if flat_a is not None:
        x0 = int(np.searchsorted(e5, flat_a, "left")) - a
        ax.axvspan(max(x0, 0), brk - a - 1, color="#999999", alpha=.13); ax.text(max(x0, 0), ylim[1] - (ylim[1] - ylim[0]) * .12, f"横ばい {six} 本", fontsize=6.5, color="#444444")
    if q["ret"] and row.get("L7_進んだ時刻"):
        p = int(np.searchsorted(e5, S.NS(row["L7_進んだ時刻"]), "left")); r = int(np.searchsorted(e5, S.NS(row["L7_戻った時刻"]), "left"))
        pv = float(row["L7_進んだ値段"])
        ax.plot([brk - a, p - a, r - a], [at_j(brk), pv, at_j(r)], color="#ff7f0e", lw=1.1, marker="o", ms=3)
        ax.text(p - a, pv, "一番進んだ", fontsize=6.5, color="#b35900"); ax.text(r - a, at_j(r), " 線に戻った", fontsize=6.5, color="#b35900", va="top" if sg > 0 else "bottom")
    ax.set_title(f"5分足(日本時間。入る {jst(T, '%Y-%m-%d %H:%M')} まで)  {q['id']} {q['向き']}  {q['name']}  青=線", fontsize=8.5)
    # 1時間足(L1 の山谷と線の値段)
    h1 = B["H1"]; n1 = S.nclosed(h1, T); a1 = max(0, n1 - 120)
    yl = frame(ah, h1, a1, n1, min(E, SL, TP), max(E, SL, TP), 40)
    candles(ah, h1, a1, n1)
    ln = float(row["線の値段_入る時"])
    ah.axhline(ln, color="#1f4fd1", lw=1.2); ah.text((n1 - a1) * 1.005, ln, f"線 {ln:.3f}", color="#1f4fd1", fontsize=6.6, va="center")
    for tf, col, mk in (("H1", "#e377c2", "o"), ("H4", "#ff7f0e", "s"), ("D", "#000000", "D")):
        v = row[f"L1_{tf}の山谷"]
        if not v: continue
        v = float(v); b = B[tf]; nn = S.nclosed(b, T); H, L = S.pivots(b, 5, nn)
        js = [(int(j), "h") for j in H if abs(b["h"][j] - v) < .0006 and j >= nn - 250] + [(int(j), "l") for j in L if abs(b["l"][j] - v) < .0006 and j >= nn - 250]
        j = max(js)[0]; x = int(np.searchsorted(h1["end"], b["end"][j], "right")) - 1 - a1
        lab = {"H1": "1時間", "H4": "4時間", "D": "日足"}[tf]
        if x >= 0:
            ah.plot(x, v, mk, color=col, ms=5, mfc="none", mew=1.4); ah.text(x, v, f" {lab}の山谷", fontsize=6.5, color=col)
        else:
            ah.plot(0, v, "<", color=col, ms=6); ah.text(1, v, f"{lab}の山谷 {v:.3f}({jst(b['end'][j], '%y-%m-%d')})", fontsize=6.5, color=col, va="bottom" if tf != "H4" else "top")
    ah.set_title("1時間足 120本。線の値段と、近い山谷(L1)", fontsize=8.5)
    for a_ in (ax, ah): a_.tick_params(labelsize=7)
    # 値
    mat = {1: f"1h {row['L1_H1の山谷'] or '-'} / 4h {row['L1_H4の山谷'] or '-'} / 日 {row['L1_Dの山谷'] or '-'}(日足 {row['L1_Dの足の本数']}本)",
           2: f"首 {row['L2_首1']} {row['L2_首2']}" if row["L2_首1"] else "", 3: f"まとめると {row['L3_まとめ']} / 最後の触れから {row['L3_最後の触れから本数']} 本" if row["L3"] else "",
           4: f"{row['L4_切った本数']}/{row['L4_全部の本数']} 本({q['ltf']})", 5: f"越えた: {row['L5_越えた'] or 'なし'}",
           6: f"幅 {row['L6_幅pips']} pips 内({q['stf']})", 7: f"行き {row['L7_行きpips_本']} / 戻り {row['L7_戻りpips_本']} pips/本" if row["L7"] else "",
           8: row.get("L8_点", ""), 9: f"前日 {row['L9_前日高']} / {row['L9_前日安']}  前の週なら {row['L9_前の週']}", 10: row["L10_間の線"], 11: row["L11_近い物"], 12: row["L12_大台"],
           13: f"日 {row['L13_日の始値']} 週 {row['L13_週の始値']}", 14: f"損切り {row['L14_損切り幅pips']} / ATR {row['L14_ATR1h_pips']} pips"}
    y = .99
    tx.text(0, 1.05, headline(sg, E, SL, TP), fontsize=7.5, transform=tx.transAxes)
    for i in range(1, 15):
        k = f"L{i}"; v = row[k]
        if v == "": v = row[k + "_理由"]
        tx.text(0, y, f"{k} {NAMES[i - 1]}: {v}", fontsize=7.6, transform=tx.transAxes, va="top", fontweight="bold")
        y -= .037
        if mat[i]:
            tx.text(.04, y, str(mat[i])[:70], fontsize=6.6, transform=tx.transAxes, va="top", color="#444444"); y -= .031


def main():
    suf = sys.argv[1] if len(sys.argv) > 1 else ""
    X = pd.read_csv(S.TAB / "step_ix_l.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    Q = S.materials(); B = S.build_bars(S.load_m1())
    pick = np.random.default_rng(20270102).choice(len(Q), 8, replace=False)
    pages = [(f"IX_l_{page + 1:02d}{suf}", [Q[int(i)] for i in pick[page * 4: page * 4 + 4]], f"{page + 1}/2") for page in (0, 1)]
    if suf == "fix":
        by = {q["id"]: q for q in Q}
        pages = [(f"IX_l_{sys.argv[2]}", [by[i] for i in ("X2798", "R0007", "R0485", "X6362")], "直した列の例")]
    for title_name, scenes, label in pages:
        name = OUT / f"{title_name}.png"
        assert not name.exists(), f"上書きしない: {name}"
        fig = plt.figure(figsize=(17, 20)); grid = fig.add_gridspec(4, 1, hspace=.2, left=.035, right=.995, top=.962, bottom=.02)
        fig.suptitle(f"L1〜L14 の材料 {label}  {NOTICE}。緑=上げ 赤=下げ。入る前の足だけ。勝ち負けは無い(実験)", fontsize=11, y=.988)
        for k in range(4):
            q = scenes[k]
            scene(fig, grid[k], B, q, X.loc[q["id"]])
        buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=90); plt.close(fig)
        im = Image.open(buf).convert("RGB")
        for colors in (96, 64, 32):
            out = io.BytesIO(); im.quantize(colors=colors, dither=Image.Dither.NONE).save(out, "PNG", optimize=True)
            if out.tell() <= 300_000: break
        while out.tell() > 300_000:
            im = im.resize((int(im.width * .93), int(im.height * .93)), Image.LANCZOS)
            out = io.BytesIO(); im.quantize(colors=48, dither=Image.Dither.NONE).save(out, "PNG", optimize=True)
        name.write_bytes(out.getvalue()); print(name, out.tell(), im.size)


if __name__ == "__main__":
    main()
