"""実験。観測専用 / READY通知不可 / 売買未使用。手順OS: 所有者に見せる見本の紙(1 場面 1 枚)。勝ち負けは読まない。入った後の足は描かない。
場面の選び方(良い所取りをしない): 主の行の id を sha256 の順に並べ、隠しの場面(FINAL32.md と最後の確かめ用)を除いた最初の 6 つ。
その中に三角(形 c_cf)が無ければ、同じ順で最初の三角を 1 つ足す。
python -B step_os_sheet.py --draft 下書き置き場 [--cache 答えの控え] [--first id ...]
python -B step_os_sheet.py put 番号=id ... --draft 下書き置き場   (docs へ OS2_DRAFT_番号_A.png・_B.png。同じ名前は描き替えない)
紙は 2 枚: A=題・損ともうけ・なぜここで入るのか・2 つのチャート、B=条件の一覧(付いた答えの文だけを出す)。
答えは step_ck_items3 があればそこから。無い間は、つなぐ前の元の列(同じ設定の表)から。"""
import argparse
import hashlib
import importlib.util
import io
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(H.parents[1] / "scripts"))
import picture_gate as gate
import step_fb_common as C
import step_fj_pics as P
import step_fs9_read as NR
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

OUT = H.parents[1] / "docs/research/v7_scenes/step_os"
STEPS = ["大きな材料・危ない時間", "上の足の向き", "高値と安値の並び", "線と形", "三つの根拠と形", "入る合図", "指標は助けだけ", "そろい具合", "損切りと利確", "後で振り返る"]
H9 = np.timedelta64(9, "h")
LINE = "#8b2fc9"
BASE = ("#000000", "#e0524a", "#3b6fd1", "#11803c", "#c81e1e", LINE, "#0b3a75", "#e8f0fb", "#fff1f1", "#777777")
MARK = {"○": ("○", "#11803c"), "×": ("×", "#c81e1e"), "分からない": ("？", "#777777"), "まだ": ("…", "#777777"), "対象外": ("－", "#999999"), "": ("？", "#777777")}
COL = {"○": "○の文", "×": "×の文", "まだ": "まだの文", "分からない": "分からないの文", "対象外": "当てはまらないの文", "": "分からないの文"}


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def pick(M, hid):
    order = sorted((i for i in M.index if M.at[i, "組_合わせ"] == "主" and i not in hid), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    sel = order[:6]
    if not any(M.at[i, "形"] == "c_cf" for i in sel): sel.append(next(i for i in order if M.at[i, "形"] == "c_cf"))
    return sel


def words():
    w = pd.read_csv(H / "tables/step_os_words.csv", comment="#", dtype=str, keep_default_na=False)
    core = pd.read_csv(H.parents[1] / "research_pdca/materials/CORE.csv", comment="#", dtype=str)
    must = core[core.kind.isin(["must", "forbid", "threshold"]) & (core.id < "K60")]
    assert list(w["項目"]) == list(must.id) and len(w) == 45, "言葉の一覧が必須の45項目と違う"
    return [(r["項目"], int(s), r) for r, s in zip(w.to_dict("records"), must.step)]


def sentence(k, v, row, S, answers):
    """付いた答えの文。言葉が用意していない答えが出たら止まる。"""
    why = lambda n: str(answers.get(n + "_理由", {}).get(S.i, ""))
    word = row[COL[v]]
    assert word, ("この答えの言葉が無い", S.i, k, v)
    if k == "K43" and v == "×":
        word = "抜けた線まで戻っていない" if "戻って返した=×" in why(k) else "戻りの深さが合わない" if "深さ=×" in why(k) else word
    buy = S.sg > 0
    fill = dict(b="買い" if buy else "売り", u="上げ" if buy else "下げ", push="押し安値" if buy else "戻り高値", brk="割った" if buy else "越えた",
                from_="天井" if buy else "床", to="床" if buy else "天井")
    if "{name}" in word:
        m = re.search(r"(?:名前=|場面の型=|見る型=)([^)( ]+)", why("K38")) or re.match(r"(.+?)の入る向き", why(k))
        assert m and m[1] != "無し", ("形の名前が分からない", S.i, k, why(k), why("K38"))
        name = NR.seen(S.i, m[1])                              # 三角・ウェッジは FS8 の新しい名前
        fill["name"] = name + ("の線" if re.search("三角|ウェッジ|旗", name) and k == "K33" else "の首の線" if k == "K33" else "")
    if "{mt}" in word:
        m = re.search("二つの(山|底)", why(k)); fill["mt"] = m[0] if m else "二つの山・底"
    return word.format(**fill)


def jst(t, day=False):
    s = str(np.datetime64(t, "m") + H9)
    return (f"{int(s[5:7])}/{int(s[8:10])} " if day else "") + f"{int(s[11:13])}:{s[14:16]}"


def px(v): return f"{v:.3f}"


class Scene:
    def __init__(self, X, B, F3, i):
        self.X, self.i = X, i
        r, Te, sg, E, st, tp = X.row(i); self.r, self.Te, self.sg, self.E, self.st, self.tp = r, np.datetime64(Te, "ns"), sg, E, st, tp
        self.ok, self.risk, self.gain, self.rr = gate.check(sg, E, st, tp)
        t = lambda s: np.datetime64(str(s)[:16], "ns"); up = "上" if sg > 0 else "下"; buy = "買う" if sg > 0 else "売る"
        where = "下" if sg > 0 else "上"
        if r["形"] == "e2":
            e, v = C.tab("step_bj_e2").set_index("id").loc[i], C.tab("step_bn_events").set_index("id").loc[i]
            assert str(e.e2_t)[:16] == r["入る時刻_utc"][:16] and abs(float(e.e2_px) - E) < 1e-6, ("入る所が表と違う", i)
            self.level = float(v.line_px); self.line, info = F3.scene_line(B, i); self.lines = [self.line]
            self.linename = NR.scene(i, str(info["name"]).split("(")[0])
            bt, bp = t(e.e2_bottom_t), float(e.e2_bottom_px); kt, kp = t(e.e2_peak_t), float(e.e2_peak_px); ct = t(e.e2_break_t)
            assert t(v.brk_t) <= bt <= kt <= ct <= self.Te, ("順番が違う", i)
            self.marks = [(1, t(v.brk_t), self.level), (2, bt, bp), (3, ct, kp)]
            hill, dip = ("山", "底") if sg > 0 else ("谷", "天井")
            self.why = [f"① {jst(v.brk_t, True)}  {self.linename} {px(self.level)} を{up}に抜けた",
                        f"② {jst(bt)}  抜けた線の方へ戻り、{px(bp)} で止まった",
                        f"③ {jst(ct)}  戻りの後の 1 分足の{hill} {px(kp)}({jst(kt)})を越えた → {jst(self.Te)} に {px(E)} で{buy}"]
            self.stopword = f"②の{dip}の少し{where}" if abs(st - bp) <= .03 and sg * (bp - st) > 0 else ""
            self.first = t(v.brk_t)
        else:
            q = C.tab("step_bl_tri").set_index("id").loc[i[:-3]]
            self.lines, _ = F3.tri_lines(B, i); self.linename = NR.tri(i)
            # 三角の確かめ後: 足は step_cx2_tri_confirmed(0.3ATR に届いた足 → 次の足 → 入る)。step_bl_tri の c_break_t は最初に外で終わった足で、直前の足とは限らない
            b = C.tab("step_cx2_tri_confirmed").set_index("id").loc[i[:-3]]
            brk = t(b["届いた足_終わり"]); assert t(b["次の足_終わり"]) == self.Te and (b["確かめ_向き"] == up), ("確かめの表と入る時刻・向きが違う", i)
            o, h, l, c = X.d.arr["M5"]; end = X.d.end["M5"].astype("datetime64[ns]"); n = int(np.searchsorted(end, self.Te))
            assert end[n] == self.Te and -.001 <= sg * (E - c[n]) <= .03 and end[n - 1] == brk and sg * (c[n] - c[n - 1]) > 0, ("確かめの足が表と違う", i)
            close = float(c[n - 1]); L = self.lines[0 if sg > 0 else 1]; te = X.d.end[L[0]].astype("datetime64[ns]")
            # 線の値段は、1 本前の 5 分足が閉じる時までに閉じた三角の足の本数の番号(= その 5 分足が入っている三角の足)で読む(read.state_of と同じ)
            k = int(np.searchsorted(te, end[n - 2], "right")); self.level = float(F3.line_at(X.d, L, X.d.end[L[0]][k:k + 1])[0])
            assert sg * (close - self.level) > 0, ("届いた足の終値が線の外でない", i, close, self.level)
            self.marks = [(1, brk, close), (2, self.Te, float(c[n])), (3, self.Te, E)]
            self.why = [f"① {jst(brk, True)}  5 分足の終わりが、{self.linename}の{up}の線 {px(self.level)} より{up}へ普段の幅の3割以上出た",
                        f"② {jst(self.Te)}  次の 5 分足もさらに{up}で終わった(だましでない確かめ)",
                        f"③ その終わりの値段 {px(E)}({'買値' if sg > 0 else '売値'})で{buy}"]
            self.stopword = f"直前の{'谷' if sg > 0 else '山'} {jst(q.c_stop_swing_t)} の少し{where}" if abs(float(q.c_stop_px) - st) < 1e-6 else ""
            self.first = min(t(x[1]) for x in self.lines)

    def chart(self, ax, tf, F3, n_bars, marks):
        d = self.X.d; end = d.end[tf].astype("datetime64[ns]"); n = int(np.searchsorted(end, self.Te, "right")); a = max(0, n - n_bars)
        o, h, l, c = (v[a:n] for v in d.arr[tf]); ends = end[a:n]; assert ends[-1] <= self.Te, "入る後の足"
        if tf == "M5" and ends[-1] < self.Te:                   # 入る時刻が 5 分の途中: 入る時刻までの 1 分足だけで作りかけの足を足す
            e1 = d.end["M1"].astype("datetime64[ns]"); p, q = int(np.searchsorted(e1, ends[-1], "right")), int(np.searchsorted(e1, self.Te, "right"))
            m = [v[p:q] for v in d.arr["M1"]]; assert q > p and e1[q - 1] <= self.Te
            o, h, l, c = (np.append(v, w) for v, w in zip((o, h, l, c), (m[0][0], m[1].max(), m[2].min(), m[3][-1]))); ends = np.append(ends, self.Te)
        for j in range(len(o)):
            col = "#e0524a" if c[j] >= o[j] else "#3b6fd1"; ax.plot([j, j], [l[j], h[j]], color=col, lw=1.2, zorder=2)
            ax.add_patch(plt.Rectangle((j - .34, min(o[j], c[j])), .68, max(abs(c[j] - o[j]), .003), color=col, zorder=2))
        vals = [l.min(), h.max(), self.E, self.st, self.tp]; lo, hi = min(vals), max(vals); pad = (hi - lo) * .09; ax.set_ylim(lo - pad, hi + pad)
        N = len(o); ax.set_xlim(-1, N * 1.42)
        for ln in self.lines:
            sel = ends >= np.datetime64(ln[1], "ns")
            if abs(float(ln[2]) - float(ln[4])) < 1e-9: sel = np.ones(N, bool)
            if sel.any(): ax.plot(np.arange(N)[sel], F3.line_at(d, ln, ends[sel]), color=LINE, lw=2.6, zorder=3)
        labels = [(self.tp, f"利確 {px(self.tp)}", "#11803c"), (self.E, f"{gate.entry_label(self.sg, self.E, self.st, self.tp)} {px(self.E)}", "#111111"), (self.st, f"損切り {px(self.st)}", "#c81e1e")]
        for v, word, col in labels: ax.axhline(v, color=col, lw=1.8, ls="-" if col == "#111111" else "--", zorder=1.5)
        gap = (hi - lo + 2 * pad) * (.105 if tf == "M5" else .145); ys = [v for v, _, _ in labels]
        order = sorted(range(3), key=lambda k: ys[k]); pos = dict(enumerate(ys))
        for a_, b_ in zip(order, order[1:]): pos[b_] = max(pos[b_], pos[a_] + gap)
        for k, (v, word, col) in enumerate(labels):
            ax.annotate(word, (N + .5, v), (N * 1.41, pos[k]), ha="right", va="center", fontsize=21, color=col, bbox=dict(fc="white", ec=col, pad=.25), arrowprops=dict(arrowstyle="-", color=col, lw=1), zorder=6)
        for k, ln in enumerate(self.lines):
            flat = abs(float(ln[2]) - float(ln[4])) < 1e-9
            j = 0 if flat else int(np.searchsorted(ends, np.datetime64(ln[1], "ns")))
            if j >= N - 3: continue
            word = f"{self.linename} {px(float(ln[2]))}" if len(self.lines) == 1 else f"{self.linename}の{'上下'[k]}の線"
            v0 = float(F3.line_at(d, ln, ends[j:j + 1])[0])
            ax.text(j, v0, word, fontsize=20, color=LINE, va="bottom" if k == 0 else "top", bbox=dict(fc="white", ec="none", alpha=.85, pad=1), zorder=6)
        if marks:
            rng = hi - lo + 2 * pad
            for no, t, v in self.marks:
                j = int(np.searchsorted(ends, t))                      # t を含む足
                assert 0 <= j < N
                low = (no == 2 and self.r["形"] == "e2") == (self.sg > 0)   # 戻りの底は下、抜け・越えは上に番号
                ax.annotate("①②③"[no - 1], (j, v), (j + (N * .06 if no == 3 else -(3 - no) * N * .04), v + (-1 if low else 1) * rng * .17), fontsize=32, ha="center", va="center", color="#000000",
                            arrowprops=dict(arrowstyle="->", color="#000000", lw=1.8), zorder=7)
        tk = [int(N * f) for f in (.06, .52, .98)]; tk[-1] = N - 1; ax.set_xticks(tk); ax.set_xticklabels([jst(ends[k], True) for k in tk], fontsize=20)
        ax.tick_params(axis="y", labelsize=19); ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5)); ax.ticklabel_format(axis="y", useOffset=False); ax.grid(alpha=.18)


WW = 1200


def width(t):                                   # IPAGothic: 半角は全角の半分
    return sum(.5 if ord(ch) < 0x2E80 and ch not in "○×①②③－…→" else 1 for ch in t)


def wrap(t, px_, size):
    em = size * 100 / 72; out, cur = [], ""
    for tok in re.findall(r"[0-9A-Za-z./:()%-]+\s*|.", t):
        if cur and tok.strip() not in ("、", "。", ")", "」", ")、") and width(cur + tok) * em > px_: out.append(cur.rstrip()); cur = ""
        cur += tok
    return out + [cur.rstrip()]


def page(HH):
    fig = plt.figure(figsize=(WW / 100, HH / 100), dpi=100)
    T = lambda x, y, t, size, **kw: fig.text(x / WW, 1 - y / HH, t, fontsize=size, va="top", **kw)
    return fig, T


def save(fig):
    fig.canvas.draw(); r = fig.canvas.get_renderer()
    for t in fig.texts:
        b = t.get_window_extent(r); assert b.x0 >= 0 and b.x1 <= WW, ("字が紙からはみ出る", t.get_text(), b.x1)
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=100); plt.close(fig); b.seek(0)
    im = Image.open(b).convert("RGB")
    rgb = [tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) for c in BASE]
    pal = [255, 255, 255] + [int(round(v * f + 255 * (1 - f))) for c in rgb for f in (1, .75, .5, .25) for v in c]
    P_ = Image.new("P", (1, 1)); P_.putpalette(pal + [255] * (768 - len(pal)))
    o = io.BytesIO(); im.quantize(palette=P_, dither=Image.Dither.NONE).save(o, "PNG", optimize=True)
    assert o.tell() <= 300_000 and im.width <= 1600, (o.tell(), im.size)
    return o.getvalue()


def sheet_a(S, F3):
    d = str(S.Te.astype("datetime64[m]") + H9)
    head = [(f"ドル円 {'買い' if S.sg > 0 else '売り'}の場面", 36, "#000000", 70), (f"{d[:4]}年{int(d[5:7])}月{int(d[8:10])}日 {jst(S.Te)}(日本時間)", 28, "#000000", 58),
            (f"損 {S.risk} pips、もうけ {S.gain} pips", 36, "#000000", 70), (f"もうけは損の {S.rr:.1f} 倍" + ("" if S.ok else "。2倍に足りないので見送り"), 28, "#000000" if S.ok else "#c81e1e", 60)]
    why = [wrap(t, WW - 60, 27) for t in S.why]
    hill = "山" if S.sg > 0 else "谷"
    kind = "と".join(dict.fromkeys("きりのいい数字(1円ごと)" if k == "1円のキリ番" else k.replace("の小さい山谷", "の前の" + hill).replace("の山谷", "の前の" + hill) for k in S.r["利確の種類"].split("・")))
    extra = wrap(f"損切り {px(S.st)}" + (f" = {S.stopword}" if S.stopword else ""), WW - 60, 24) + wrap(f"利確 {px(S.tp)} = {kind}", WW - 60, 24)
    why_h = 70 + sum(len(x) * 52 + 10 for x in why) + len(extra) * 46 + 20
    h1, h5 = 330, 500
    HH = 90 + sum(h for *_, h in head) + why_h + (60 + h1 + 60) + (60 + h5 + 60)
    assert HH <= 1900, ("A が長すぎる", HH)
    fig, T = page(HH)
    T(WW / 2, 14, "実験・観測専用・入ってよいではない", 30, ha="center", color="#c81e1e", bbox=dict(fc="#fff1f1", ec="#c81e1e"))
    y = 90
    for t, size, col, h in head: T(30, y, t, size, color=col); y += h
    T(30, y, "なぜここで入るのか", 32, color="#0b3a75", bbox=dict(fc="#e8f0fb", ec="none", pad=.2)); y += 70
    for lines in why:
        for k, t in enumerate(lines): T(30 if k == 0 else 70, y, t, 27); y += 52
        y += 10
    for t in extra: T(30, y, t, 24); y += 46
    y += 20
    axes = lambda top, h: fig.add_axes([110 / WW, 1 - (top + h) / HH, (WW - 130) / WW, h / HH])
    T(30, y, "1時間足(流れ)  紫 = 見ている線", 26)
    S.chart(axes(y + 60, h1), "H1", F3, 72, False); y += 60 + h1 + 60
    T(30, y, "5分足(入る所)  右の端 = 入る時刻", 26)
    n = int(np.searchsorted(S.X.d.end["M5"].astype("datetime64[ns]"), S.Te, "right")); n1 = int(np.searchsorted(S.X.d.end["M5"].astype("datetime64[ns]"), S.marks[0][1]))
    S.chart(axes(y + 60, h5), "M5", F3, max(60, n - n1 + 20), True)
    return save(fig)


def sheet_b(S, answers, src, W):
    got = {k: str(answers.get(k, {}).get(S.i, "") or "") for k, _, _ in W}
    assert set(got.values()) <= set(COL), ("知らない答え", set(got.values()))
    judge, rec = [x for x in W if x[2]["区分"] != "記録"], [x for x in W if x[2]["区分"] == "記録"]
    for k, _, _ in rec: assert got[k] == ("まだ" if k == "K59" else "○") or (k == "K56" and got[k] == "×" and not S.ok), ("記録の項目が○でない", S.i, k, got[k])   # 2倍に足りない行は K56 が × で正しい
    count = {k: sum(got[x[0]] == k for x in judge) for k in COL}
    blocks = []
    for n, name in enumerate(STEPS, 1):
        rows = [(MARK[got[k]], sentence(k, got[k], row, S, answers)) for k, s, row in judge if s == n]
        if rows: blocks.append((f"{n}. {name}", rows))
    SIZE, LH, HD = 24, 47, 58
    hs = [HD + LH * sum(len(wrap(t, 500, SIZE)) for _, t in rows) + 8 for _, rows in blocks]
    cut = min(range(1, len(blocks)), key=lambda c: max(sum(hs[:c]), sum(hs[c:])))      # 手順の順のまま 2 列
    body = max(sum(hs[:cut]), sum(hs[cut:]))
    rec_words = [sentence(k, got[k], row, S, answers) for k, _, row in rec]
    rec_lines = wrap("、".join(rec_words), WW - 60, 22)
    top = 320; HH = top + body + 70 + 42 * len(rec_lines) + 90
    assert HH <= 1900, ("B が長すぎる", HH)
    fig, T = page(HH)
    T(WW / 2, 14, "実験・観測専用・入ってよいではない", 30, ha="center", color="#c81e1e", bbox=dict(fc="#fff1f1", ec="#c81e1e"))
    T(30, 88, f"条件の答え({'買い' if S.sg > 0 else '売り'}の場面)", 36)
    other = count["まだ"] + count["分からない"] + count[""]
    T(30, 160, f"○ {count['○']}個  × {count['×']}個  ほか {other + count['対象外']}個", 34)
    T(30, 232, "○よい  ×よくない  ？分からない", 24); T(30, 274, "…まだ決められない  －当てはまらない", 24)
    for col, part in enumerate((blocks[:cut], blocks[cut:])):
        x, y = 20 + col * 600, top + 16
        for name, rows in part:
            T(x + 10, y, name, 26, color="#0b3a75", bbox=dict(fc="#e8f0fb", ec="none", pad=.2)); y += HD
            for (m, mc), t in rows:
                T(x + 30, y - 2, m, 28, color=mc, ha="center")
                for line in wrap(t, 500, SIZE): T(x + 62, y, line, SIZE, color="#000000" if m in "○×" else "#777777"); y += LH
            y += 8
    y = top + 16 + body + 14
    T(30, y, f"記録だけ(どの場面も同じ){len(rec)}個 ─ 上の数に入れていない", 22, color="#777777"); y += 48
    for t in rec_lines: T(30, y, t, 22, color="#777777"); y += 42
    T(30, y + 8, f"場面 {S.i}・" + ("" if src == "step_ck_items3" else "答えは表をつなぐ前の試し・") + "勝ち負けは見ていない", 20, color="#777777")
    return save(fig), count


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", nargs="*"); ap.add_argument("--draft", required=True); ap.add_argument("--cache"); ap.add_argument("--first", nargs="*")
    A = ap.parse_args(); draft = Path(A.draft); draft.mkdir(parents=True, exist_ok=True)
    F = load("os_fh", H / "code/step_fh_sheets.py"); M, hid = F.main_rows(), F.hidden(); sel = pick(M, hid)
    if A.cmd and A.cmd[0] == "put":
        OUT.mkdir(parents=True, exist_ok=True)
        for x in A.cmd[1:]:
            no, i = x.split("="); assert i in sel
            names = [(OUT / f"OS2_DRAFT_{int(no):02d}_{p}.png", draft / f"{i}_{p}.png") for p in "AB"]
            assert not any(a.exists() for a, _ in names), ("同じ名前がある。描き替えない", no)
            for a, b in names:
                with open(a, "xb") as f: f.write(b.read_bytes())
            print("置いた", no, i)
        return
    F3 = load("os_fj3", H / "code/step_fj3_pics.py"); answers, src = F3.answers(A.cache); W = words(); X = P.Env()
    plt.rcParams["font.family"] = ["IPAGothic"]
    class B: pass
    B.d, B._sl = X.d, None; B.rec = lambda n, i: C.tab(n).set_index("id").loc[i].to_dict()
    print("選んだ場面", sel)
    for i in (A.first or sel[:1]):
        assert i in sel
        S = Scene(X, B, F3, i); a = sheet_a(S, F3); b, count = sheet_b(S, answers, src, W)
        (draft / f"{i}_A.png").write_bytes(a); (draft / f"{i}_B.png").write_bytes(b)
        for p in "AB": im = Image.open(draft / f"{i}_{p}.png").convert("RGB"); im.resize((390, round(im.height * 390 / im.width)), Image.LANCZOS).save(draft / f"{i}_{p}_phone.png")
        print(i, len(a), len(b), Image.open(draft / f"{i}_A.png").size, Image.open(draft / f"{i}_B.png").size, count)


if __name__ == "__main__":
    main()
