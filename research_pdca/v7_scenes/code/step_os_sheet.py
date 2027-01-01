"""実験。観測専用 / READY通知不可 / 売買未使用。手順OS: 所有者に見せる見本の紙(1 場面 1 枚)。勝ち負けは読まない。入った後の足は描かない。
場面の選び方(良い所取りをしない): 主の行の id を sha256 の順に並べ、隠しの場面(FINAL32.md と最後の確かめ用)を除いた最初の 6 つ。
その中に三角(形 c_cf)が無ければ、同じ順で最初の三角を 1 つ足す。
python -B step_os_sheet.py --draft 下書き置き場 [--cache 答えの控え] [--first id ...]
python -B step_os_sheet.py put 番号=id ... --draft 下書き置き場   (docs へ OS_DRAFT_番号.png。同じ名前は描き替えない)
答えは step_ck_items3 があればそこから。無い間は、つなぐ前の元の列(同じ設定の表)から。"""
import argparse
import hashlib
import importlib.util
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(H.parents[1] / "scripts"))
import picture_gate as gate
import step_fb_common as C
import step_fj_pics as P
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
MARK = {"○": ("○", "#11803c"), "×": ("×", "#c81e1e"), "分からない": ("分からない", "#777777"), "まだ": ("まだ", "#777777"), "対象外": ("－", "#999999"), "": ("分からない", "#777777")}


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def pick(M, hid):
    order = sorted((i for i in M.index if M.at[i, "組_合わせ"] == "主" and i not in hid), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    sel = order[:6]
    if not any(M.at[i, "形"] == "c_cf" for i in sel): sel.append(next(i for i in order if M.at[i, "形"] == "c_cf"))
    return sel


def words():
    w = pd.read_csv(H / "tables/step_os_words.csv", comment="#", dtype=str)
    core = pd.read_csv(H.parents[1] / "research_pdca/materials/CORE.csv", comment="#", dtype=str)
    must = core[core.kind.isin(["must", "forbid", "threshold"]) & (core.id < "K60")]
    assert list(w["項目"]) == list(must.id) and len(w) == 45, "言葉の一覧が必須の45項目と違う"
    return [(k, int(s), t) for k, s, t in zip(w["項目"], must.step, w["絵に書く言葉"])]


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
            self.linename = str(info["name"]).split("(")[0]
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
            self.lines, _ = F3.tri_lines(B, i); self.linename = str(q["name"])
            brk = t(q.c_break_t); self.level = float(q.c_line_px); close = float(q.c_break_close)
            o, h, l, c = X.d.arr["M5"]; end = X.d.end["M5"].astype("datetime64[ns]"); n = int(np.searchsorted(end, self.Te))
            assert end[n] == self.Te and -.001 <= sg * (E - c[n]) <= .03 and end[n - 1] == brk and sg * (c[n] - c[n - 1]) > 0, ("確かめの足が表と違う", i)
            self.marks = [(1, brk, close), (2, self.Te, float(c[n])), (3, self.Te, E)]
            self.why = [f"① {jst(brk, True)}  {self.linename}の{up}の線 {px(self.level)} を、5 分足の終わりで{up}に抜けた",
                        f"② {jst(self.Te)}  次の 5 分足もさらに{up}で終わった(だましでない確かめ)",
                        f"③ その終わりの値段 {px(E)}({'買値' if sg > 0 else '売値'})で{buy}"]
            self.stopword = f"直前の{'谷' if sg > 0 else '山'} {jst(q.c_stop_swing_t)} の少し{where}" if abs(float(q.c_stop_px) - st) < 1e-6 else ""
            self.first = min(t(x[1]) for x in self.lines)

    def chart(self, ax, tf, F3, n_bars, title, marks):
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
        N = len(o); ax.set_xlim(-1, N * 1.34)
        for ln in self.lines:
            sel = ends >= np.datetime64(ln[1], "ns")
            if abs(float(ln[2]) - float(ln[4])) < 1e-9: sel = np.ones(N, bool)
            if sel.any(): ax.plot(np.arange(N)[sel], F3.line_at(d, ln, ends[sel]), color=LINE, lw=2.6, zorder=3)
        labels = [(self.tp, f"利確 {px(self.tp)}", "#11803c"), (self.E, f"{gate.entry_label(self.sg, self.E, self.st, self.tp)} {px(self.E)}", "#111111"), (self.st, f"損切り {px(self.st)}", "#c81e1e")]
        for v, word, col in labels: ax.axhline(v, color=col, lw=1.8, ls="-" if col == "#111111" else "--", zorder=1.5)
        gap = (hi - lo + 2 * pad) * .085; ys = [v for v, _, _ in labels]
        order = sorted(range(3), key=lambda k: ys[k]); pos = dict(enumerate(ys))
        for a_, b_ in zip(order, order[1:]): pos[b_] = max(pos[b_], pos[a_] + gap)
        for k, (v, word, col) in enumerate(labels):
            ax.annotate(word, (N + .5, v), (N * 1.33, pos[k]), ha="right", va="center", fontsize=17, color=col, bbox=dict(fc="white", ec=col, pad=.25), arrowprops=dict(arrowstyle="-", color=col, lw=1), zorder=6)
        for k, ln in enumerate(self.lines):
            flat = abs(float(ln[2]) - float(ln[4])) < 1e-9
            j = 0 if flat else int(np.searchsorted(ends, np.datetime64(ln[1], "ns")))
            if j >= N - 3: continue
            word = f"{self.linename} {px(float(ln[2]))}" if len(self.lines) == 1 else f"{self.linename}の{'上下'[k]}の線"
            v0 = float(F3.line_at(d, ln, ends[j:j + 1])[0])
            ax.text(j, v0, word, fontsize=16, color=LINE, va="bottom" if k == 0 else "top", bbox=dict(fc="white", ec="none", alpha=.85, pad=1), zorder=6)
        if marks:
            rng = hi - lo + 2 * pad
            for no, t, v in self.marks:
                j = int(np.searchsorted(ends, t))                      # t を含む足
                assert 0 <= j < N
                low = (no == 2 and self.r["形"] == "e2") == (self.sg > 0)   # 戻りの底は下、抜け・越えは上に番号
                ax.annotate("①②③"[no - 1], (j, v), (j + (N * .06 if no == 3 else -(3 - no) * N * .04), v + (-1 if low else 1) * rng * .17), fontsize=27, ha="center", va="center", color="#000000",
                            arrowprops=dict(arrowstyle="->", color="#000000", lw=1.8), zorder=7)
        tk = list(range(0, N, max(1, N // 5))); ax.set_xticks(tk); ax.set_xticklabels([jst(ends[k], True) for k in tk], fontsize=14)
        ax.tick_params(axis="y", labelsize=14); ax.ticklabel_format(axis="y", useOffset=False); ax.grid(alpha=.18)
        ax.set_title(title, loc="left", fontsize=20)


def note(k, v, answers, i):
    """× の中身が絵の上の ①②③ と食い違って見える所だけ、理由を短く足す(理由の列から)。"""
    if v != "×": return ""
    why = str(answers.get(k + "_理由", {}).get(i, ""))
    if k == "K43" and "戻って返した=○" in why and "深さ=×" in why: return "(戻りはしたが、深さが合わない)"
    if k == "K24" and "K24_bar_name= " in why and "戻って返した" in why: return "(戻ったが、決まった形の反発の足が無い)"
    return ""


def sheet(S, F3, answers, src, W):
    got = {k: str(answers.get(k, {}).get(S.i, "") or "") for k, _, _ in W}
    count = {k: sum(v == k for v in got.values()) for k in ("○", "×", "まだ", "分からない", "対象外", "")}
    assert sum(count.values()) == 45, ("知らない答え", set(got.values()))
    rows = sum(len([1 for _, s, _ in W if s == n]) for n in range(1, 11))
    why_h, chart_h, cond_h = 300, 1560, rows * 44 + 10 * 58 + 190
    head_h = 270; HH = head_h + why_h + chart_h + cond_h; WW = 1600
    fig = plt.figure(figsize=(WW / 100, HH / 100), dpi=100)
    Y = lambda y: 1 - y / HH
    def T(x, y, s, size, **kw): return fig.text(x / WW, Y(y), s, fontsize=size, va="top", **kw)
    T(800, 16, "実験・観測専用・入ってよいではない", 27, ha="center", color="#c81e1e", bbox=dict(fc="#fff1f1", ec="#c81e1e"))
    d = str(S.Te.astype("datetime64[m]") + H9)
    T(40, 78, f"ドル円  {d[:4]}年{int(d[5:7])}月{int(d[8:10])}日 {jst(S.Te)}(日本時間)  {'買い' if S.sg > 0 else '売り'}の場面", 31)
    T(40, 136, f"損 {S.risk} pips、もうけ {S.gain} pips(もうけは損の {S.rr:.1f} 倍{'' if S.ok else '。2 倍に足りないので見送り'})", 28, color="#111111" if S.ok else "#c81e1e")
    other = count["まだ"] + count["分からない"] + count[""]
    T(40, 198, f"条件 45 個: ○ が {count['○']} 個、× が {count['×']} 個(まだ・分からない {other} 個、当てはまらない {count['対象外']} 個)", 25)
    y = head_h
    T(40, y, "なぜここで入るのか", 27, color="#000000")
    for k, line in enumerate(S.why): T(60, y + 58 + k * 52, line, 22)
    hill = "山" if S.sg > 0 else "谷"
    kind = "と".join(dict.fromkeys("きりのいい数字(1 円ごと)" if k == "1円のキリ番" else k.replace("の小さい山谷", "の前の" + hill).replace("の山谷", "の前の" + hill) for k in S.r["利確の種類"].split("・")))
    extra = (f"損切り {px(S.st)} = {S.stopword}。" if S.stopword else f"損切り {px(S.st)}。") + f"利確 {px(S.tp)} = {kind}。"
    T(60, y + 58 + 3 * 52 + 4, extra, 20, color="#333333")
    y += why_h
    def axes(top, h): return fig.add_axes([90 / WW, Y(top + h), (WW - 120) / WW, h / HH])
    S.chart(axes(y + 50, 640), "H1", F3, 90, "1 時間足(流れ)。入る時刻までに出来上がった足だけ。紫の線 = 見ている線", False)
    n = int(np.searchsorted(S.X.d.end["M5"].astype("datetime64[ns]"), S.Te, "right")); n1 = int(np.searchsorted(S.X.d.end["M5"].astype("datetime64[ns]"), S.marks[0][1]))
    S.chart(axes(y + 790, 690), "M5", F3, max(80, n - n1 + 24), "5 分足(入る所)。右の端が入る時刻。その後は描いていない", True)
    y += chart_h
    T(40, y, f"資料の条件(手順の順)  ○ 満たす  × 満たさない  まだ 決められない  － 当てはまらない", 22)
    y += 70
    for n_, name in enumerate(STEPS, 1):
        T(40, y, f"{n_}. {name}", 25, color="#0b3a75", bbox=dict(fc="#e8f0fb", ec="none", pad=.2)); y += 58
        for k, s, word in W:
            if s != n_: continue
            m, col = MARK[got[k]]
            T(170, y, m, 22 if len(m) > 1 else 27, color=col, ha="center"); T(270, y + 3, word + note(k, got[k], answers, S.i), 22, color="#111111" if m in "○×" else "#666666"); y += 44
    T(40, y + 20, f"場面 {S.i}。答えは{'表をつないだ後のもの' if src == 'step_ck_items3' else '表をつなぐ前の試し(変わる事がある)'}。勝ち負けは見ていない。", 18, color="#555555")
    assert y + 60 <= HH, (y, HH)
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=100); plt.close(fig); b.seek(0)
    im = Image.open(b).convert("RGB")
    rgb = [tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) for c in BASE]
    pal = [255, 255, 255] + [int(round(v * f + 255 * (1 - f))) for c in rgb for f in (1, .75, .5, .25) for v in c]
    P_ = Image.new("P", (1, 1)); P_.putpalette(pal + [255] * (768 - len(pal)))
    o = io.BytesIO(); im.quantize(palette=P_, dither=Image.Dither.NONE).save(o, "PNG", optimize=True)
    assert o.tell() <= 300_000 and im.width <= 1600, (o.tell(), im.size)
    return o.getvalue(), count


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", nargs="*"); ap.add_argument("--draft", required=True); ap.add_argument("--cache"); ap.add_argument("--first", nargs="*")
    A = ap.parse_args(); draft = Path(A.draft); draft.mkdir(parents=True, exist_ok=True)
    F = load("os_fh", H / "code/step_fh_sheets.py"); M, hid = F.main_rows(), F.hidden(); sel = pick(M, hid)
    if A.cmd and A.cmd[0] == "put":
        OUT.mkdir(parents=True, exist_ok=True)
        for x in A.cmd[1:]:
            no, i = x.split("="); assert i in sel
            with open(OUT / f"OS_DRAFT_{int(no):02d}.png", "xb") as f: f.write((draft / f"{i}.png").read_bytes())
            print("置いた", no, i)
        return
    F3 = load("os_fj3", H / "code/step_fj3_pics.py"); answers, src = F3.answers(A.cache); W = words(); X = P.Env()
    plt.rcParams["font.family"] = ["IPAGothic"]
    class B: pass
    B.d, B._sl = X.d, None; B.rec = lambda n, i: C.tab(n).set_index("id").loc[i].to_dict()
    print("選んだ場面", sel)
    for i in (A.first or sel[:1]):
        assert i in sel
        data, count = sheet(Scene(X, B, F3, i), F3, answers, src, W); (draft / f"{i}.png").write_bytes(data)
        print(i, len(data), count)


if __name__ == "__main__":
    main()
