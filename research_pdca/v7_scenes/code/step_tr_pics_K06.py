"""実験。観測専用 / READY通知不可 / 売買未使用。K06 を「取引のある24本の1時間足」に直して○×が替わった主の場面を絵にする。
勝ち負けは読まない。足は入る時刻より前の物だけ(作りかけは1分足から)。軸と字は日本時間。
場面: 主で替わった行を id の順に並べ、random.Random(20270112) で ○→× を 4、続けて ×→○ を 4(外す20の番号と、その_cfは除く)。
python3 -B step_tr_pics_K06.py 下書きのフォルダ"""
import io
import random
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(HERE / "code"))
import picture_gate as PG
import step_tr_k06k01 as K
np, pd = K.np, K.pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image
for _f in fm.findSystemFonts():
    if "gothic" in _f.lower() or "cjk" in _f.lower():
        fm.fontManager.addfont(_f); plt.rcParams["font.family"] = fm.FontProperties(fname=_f).get_name(); break

SEED = 20270112
BAN = set("X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split())
H1h = np.timedelta64(1, "h"); J = np.timedelta64(9, "h")
jst = lambda t: str(np.datetime64(t, "m") + J)[5:16].replace("T", " ")
youbi = lambda t: "月火水木金土日"[pd.Timestamp(t).weekday()]
rd = lambda n: pd.read_csv(TAB / n, comment="#", dtype=str, keep_default_na=False)


def wrap_ja(s, w=34):
    s = re.sub(r"(\d) (本|pips|回)", r"\1\2", s); out, line, used = [], "", 0.0
    for t in re.findall(r"\d\d-\d\d \d\d:\d\d|\d+(?:\.\d+)?(?:本分|本|pips|回|倍)?|[A-Za-z]+|\n|.", s):
        wd = sum(1.0 if ord(c) > 255 else .6 for c in t)
        if t == "\n" or (used + wd > w and line and t not in "。、)】→"):
            out.append(line); line, used = "", 0.0
            if t == "\n": continue
        line += t; used += wd
    return "\n".join(out + [line])


def pick(X):
    base = X.id.str.replace("_cf", "", regex=False)
    d = X[(X["組"] == "主") & (X.K06_新 != X.K06_前) & ~base.isin(BAN)].sort_values("id")
    rng = random.Random(SEED); out = []
    for was, new in (("○", "×"), ("×", "○")):
        pool = list(d[(d.K06_前 == was) & (d.K06_新 == new)].id)
        out.append((was, new, len(pool), rng.sample(pool, 4)))
    return out


def moves(h, l):
    """測り方の式が選んだ 2 点 -> (下げの高い足, 下げの安い足), (上げの安い足, 上げの高い足)"""
    df = np.maximum.accumulate(h) - l; ri = h - np.minimum.accumulate(l)
    jf, jr = int(df.argmax()), int(ri.argmax())
    return (int(h[:jf + 1].argmax()), jf), (int(l[:jr + 1].argmin()), jr)


def scene(m, t, mm, H1, H4, M, r):
    i = r.id; buy = r["向き"] == "買い"; sg = 1 if buy else -1
    T = np.datetime64(r["入る時刻_utc"], "ns"); assert T < np.datetime64(K.LIMIT)
    new, was = K.traded24(mm, t, H1, H4, T), K.clock24(H1, H4, T)
    for got, col in ((new["state"], "K06_印"), (was["state"], "K06_前_印"), (K.k06_answer(new, buy), "K06_新"), (K.k06_answer(was, buy), "K06_前")):
        assert got == r[col], (i, col, got, r[col])
    for got, col in ((new["fall"], "K06_下げATR"), (new["rise"], "K06_上げATR"), (was["fall"], "K06_前_下げATR"), (was["rise"], "K06_前_上げATR"), (new["pips"], "K06_ATRpips")):
        assert abs(got - float(r[col])) < .006, (i, col, got, r[col])
    n = K.n_at(H1, T); forming = new["forming"]
    a0 = n - (60 - forming)
    bars = [tuple(H1[k][j] for k in "ohlc") for j in range(a0, n)]
    starts = [H1["end"][j] - H1h for j in range(a0, n)]
    if forming:
        hour = T.astype("datetime64[h]").astype("datetime64[ns]"); p, q = int(np.searchsorted(t, hour)), int(np.searchsorted(t, T))
        bars.append((mm["o"][p], mm["h"][p:q].max(), mm["l"][p:q].min(), mm["c"][q - 1])); starts.append(hour)
    assert len(bars) == 60 and starts[-1] < T
    o, h, l, c = (np.array(x, float) for x in zip(*bars))
    new_a = 60 - 24
    old_n = was["closed"]; old_b = 60 - forming; old_a = old_b - old_n
    assert old_a >= 0 and starts[old_a] == was["first"] and starts[new_a] == new["first"]
    return dict(i=i, side=r["向き"], sg=sg, buy=buy, T=T, new=new, was=was, o=o, h=h, l=l, c=c, starts=starts, forming=forming,
                new_a=new_a, old_a=old_a, old_b=old_b, E=float(M.at[i, "入る値段"]), st=float(M.at[i, "損切り"]), tp=float(M.at[i, "利確"]))


def chart(ax, s):
    o, h, l, c = s["o"], s["h"], s["l"], s["c"]; E = s["E"]; na, oa, ob = s["new_a"], s["old_a"], s["old_b"]
    lo, hi = min(l.min(), E), max(h.max(), E); span = hi - lo; lo, hi = lo - .24 * span, hi + .34 * span
    ax.axvspan(na - .5, 59.5, color="#43a047", alpha=.13, lw=0)
    for p in range(60):
        pale = s["forming"] and p == 59
        col = ("#ef9a9a" if c[p] >= o[p] else "#90caf9") if pale else ("#d32f2f" if c[p] >= o[p] else "#1565c0")
        ax.plot([p, p], [l[p], h[p]], color=col, lw=1 if pale else .7)
        ax.add_patch(Rectangle((p - .35, min(o[p], c[p])), .7, max(abs(c[p] - o[p]), span / 600), color=col))
    ob_lo, ob_hi = l[oa:ob].min(), h[oa:ob].max(); pad = .025 * span
    ax.add_patch(Rectangle((oa - .5, ob_lo - pad), ob - oa, ob_hi - ob_lo + 2 * pad, fill=False, ec="#212121", lw=1.3, ls=":", zorder=4))
    for px, f, word, dy in ((h, np.argmax, "一番高い", 9), (l, np.argmin, "一番安い", -15)):
        j = na + int(f(px[na:])); v = float(px[j])
        ax.plot([j], [v], "o", ms=11, mfc="none", mec="#e65100", mew=1.8, zorder=5)
        ax.annotate(f"{word} {v:.3f}", (min(max(j, 4), 55), v), (0, dy), textcoords="offset points", fontsize=8, color="#e65100", ha="center",
                    bbox=dict(fc="white", ec="none", pad=.1), zorder=6)
    # 足の無い時間
    for p in range(1, 60):
        gap = (s["starts"][p] - s["starts"][p - 1]) / H1h
        if gap > 1.5:
            ax.axvline(p - .5, color="#616161", lw=1.4, ls="--")
            word = "足のデータが無い(週末だけではない)" if gap > 72 else "週末の休み" if gap > 24 else "足の無い時間"
            ax.text(p - .5, .02, f" {word} {gap - 1:.0f}時間", transform=ax.get_xaxis_transform(), fontsize=7.5, color="#424242", va="bottom",
                    ha="left" if p < 45 else "right", bbox=dict(fc="white", ec="none", pad=.5))
    ax.axhline(E, color="black", lw=.9, ls="--")
    ax.annotate(f"{PG.entry_label(s['sg'], E, s['st'], s['tp'])} {E:.3f}", (59.8, E), (1.015, (E - lo) / (hi - lo)), xycoords="data", textcoords="axes fraction",
                fontsize=7.5, va="center", annotation_clip=False, arrowprops=dict(arrowstyle="-", lw=.6, shrinkA=0, shrinkB=0))
    # 窓の名前(上の空き)
    ax.text((na + 59.5) / 2, .975, "今の測り方: 取引のある24本(薄い緑)", transform=ax.get_xaxis_transform(), fontsize=8, color="#1b5e20", ha="center", va="top", zorder=6, bbox=dict(fc="white", ec="none", pad=.5))
    mid = (oa + ob - 1) / 2
    ax.text(min(max(mid, 12), 47), .905, f"点線の枠=前の測り方: 時計の24時間({ob - oa}本)", transform=ax.get_xaxis_transform(), fontsize=8, color="#212121", ha="center", va="top", zorder=6, bbox=dict(fc="white", ec="none", pad=.5))
    ax.set_xlim(-1, 60.5); ax.set_ylim(lo, hi)
    # 日付の目盛り(日本時間でその日の最初の足)
    ticks, labs, last = [], [], None
    for p in range(60):
        d = pd.Timestamp(s["starts"][p] + J)
        if d.date() != last:
            if ticks and p - ticks[-1] < 5: ticks.pop(); labs.pop()
            ticks.append(p); labs.append(f"{d:%m-%d}({youbi(d)}) {d:%H}時"); last = d.date()
    ax.set_xticks(ticks); ax.set_xticklabels(labs, fontsize=7.5); ax.tick_params(axis="y", labelsize=8)
    fb = "   右端の薄い足=作りかけ" if s["forming"] else ""
    ax.set_title(f"{s['i']}  {s['side']}  入る {jst(s['T'])}(日本時間)  1時間足   {PG.headline(s['sg'], E, s['st'], s['tp'])}{fb}", fontsize=9, loc="left")


def text(tx, s, a_was, a_new):
    new, was, na = s["new"], s["was"], s["new_a"]
    h, l = s["h"], s["l"]
    (fh, fl), (rl, rh) = moves(h[na:], l[na:])
    A = new["pips"]
    P = lambda j: jst(s["starts"][na + j])
    fall_p, rise_p = 100 * (h[na + fh] - l[na + fl]), 100 * (h[na + rh] - l[na + rl])
    for p_, v in ((fall_p, new["fall"]), (rise_p, new["rise"])): assert abs(p_ / A - v) < .02, (s["i"], p_, A, v)
    if new["state"] == "急落": why = "3本分以上の下げがあり、下げの方が大きいので「急落の最中」。買いも売りも ×。"
    elif new["state"] == "急騰" and a_new == "×": why = "急騰の後に3本分以上の下げがあるので、買いは ×。"
    elif new["state"] == "急騰": why = ("3本分以上の上げがあるので「急騰」。その後の急落ではないので ○。" if s["buy"] else "3本分以上の上げがあるので「急騰」。急落ではないので ○。")
    else: why = "下げも上げも3本分より小さいので、急な動きは無い。○。"
    if max(np.diff(s["starts"][na:]) / H1h) > 72: why += "ただし今の24本は、足のデータが無い約9日をまたいでいる。"
    wd = was
    if wd["state"] == "急落": old = "下げが3本分以上で下げの方が大きく「急落」→ ×"
    elif wd["state"] == "急騰": old = f"「急騰」→ {a_was}"
    else: old = "どちらも3本分より小さく、急な動き無し → ○"
    same = (fh, fl) == (int(h[na:].argmax()), int(l[na:].argmin()))
    body = [(f"答え {a_new}(前は {a_was})", 15, "#1b5e20" if a_new == "○" else "#b71c1c"),
            ("急落・急騰の最中に入っていないか。時刻は日本時間(足の始まり)。", 8, "gray"),
            (wrap_ja(why), 9, "black"),
            (wrap_ja(f"今の測り方(24本。{P(0)} から)") + "\n" +
             f"下げ {new['fall']:.2f}本分 = {fall_p:.1f}pips\n  {h[na + fh]:.3f}({P(fh)}) → {l[na + fl]:.3f}({P(fl)})\n"
             f"上げ {new['rise']:.2f}本分 = {rise_p:.1f}pips\n  {l[na + rl]:.3f}({P(rl)}) → {h[na + rh]:.3f}({P(rh)})\n"
             f"1本分(4時間足の普段の値幅) {A:.1f}pips\n3本分 = {3 * A:.1f}pips 以上で急", 8.5, "#263238"),
            (wrap_ja(f"前の測り方(時計の24時間。{jst(s['starts'][s['old_a']])} から{wd['closed']}本、作りかけは入れない)") + "\n" +
             f"下げ {wd['fall']:.2f}本分・上げ {wd['rise']:.2f}本分\n1本分 {wd['pips']:.1f}pips(3本分 = {3 * wd['pips']:.1f}pips)\n" + wrap_ja(old), 8.5, "#4a148c")]
    tx.axis("off"); y = 1.04
    hpt = tx.get_position().height * tx.figure.get_figheight() * 72
    total = sum((q.count("\n") + 1) * z * 1.35 + 5 for q, z, _c in body); scale = min(1.0, hpt * 1.12 / total)
    for q, z, col in body:
        tx.text(0, y, q, transform=tx.transAxes, fontsize=z * scale, va="top", color=col, linespacing=1.25); y -= ((q.count("\n") + 1) * z * 1.35 + 5) * scale / hpt


def draw(scenes, was, new, path):
    H = 4.1 * len(scenes) + 1.2
    fig = plt.figure(figsize=(15, H), dpi=88); g = fig.add_gridspec(len(scenes), 3, width_ratios=[2.0, .32, 1], left=.045, right=.985, top=1 - 1.0 / H, bottom=.4 / H, hspace=.28, wspace=.02)
    for r, s in enumerate(scenes):
        chart(fig.add_subplot(g[r, 0]), s); text(fig.add_subplot(g[r, 2]), s, was, new)
    fig.text(.045, 1 - .22 / H, f"K06  実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。測り方を直して答えが {was}→{new} に替わった場面", fontsize=12, va="top")
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); data = buf.getvalue(); q = 256
    while len(data) > 300000 and q >= 8:
        b = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(b, "PNG", optimize=True); data = b.getvalue(); q //= 2
    assert len(data) <= 300000
    path.write_bytes(data); print(path, len(data))


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    X = rd("step_tr_k06k01.csv.gz"); M = rd("step_dw7_main.csv.gz").set_index("id")
    got = pick(X)
    BR = K.load("tr_br", HERE / "code/step_br_check.py")
    m = BR.minutes(); m = m[m.t < K.LIMIT]
    H1, H4 = BR.bars(m, "H1"), BR.bars(m, "H4"); H4["w"] = BR.wilder(H4)
    t = m.t.values.astype("datetime64[ns]"); mm = {k: m[k].values for k in "ohlc"}
    rows = []
    for q, (was, new, total, ids) in enumerate(got):
        S = [scene(m, t, mm, H1, H4, M, X.set_index("id", drop=False).loc[i]) for i in ids]
        draw(S, was, new, out / f"TR_K06_{q + 1}_{'maru_batsu' if was == '○' else 'batsu_maru'}.png")
        for k, i in enumerate(ids):
            rows.append(dict(id=i, 項目="K06", 前=was, 新=new, 絵=q + 1, 上から=k + 1, 替わった主の行の数=total))
            s = S[k]; print(i, was, new, s["side"], jst(s["T"]), "下げ", s["new"]["fall"], "上げ", s["new"]["rise"], "ATR", s["new"]["pips"], "前", s["was"]["fall"], s["was"]["rise"], s["was"]["pips"], s["was"]["closed"], "本", s["new"]["state"], s["was"]["state"])
    head = (f"# 実験。観測専用 / 売買未使用。K06 の絵の場面。選び方: step_tr_k06k01.csv.gz の組=主で K06_新≠K06_前の行を id の順に並べ、"
            f"random.Random({SEED}).sample で ○→× を 4、続けて ×→○ を 4。指定の 20 番号(と_cf)は除く。勝ち負けは読んでいない。作り方 code/step_tr_pics_K06.py\n")
    (TAB / "step_tr_pic_scenes_K06.csv").write_text(head + pd.DataFrame(rows).to_csv(index=False), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
