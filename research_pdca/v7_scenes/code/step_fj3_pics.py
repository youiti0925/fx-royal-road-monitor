"""実験・観測専用。手順FJ3: 残りの 36 項目の描き方(1 マス = チャートか表 1 つ + 項目・答え・理由の文そのまま + 見た物の印)。勝ち負けは読まない。
python -B code/step_fj3_pics.py --draft 下書きの場所 … 見本(項目ごとに 1 マス、1 枚 4 マス)を下書きに描く
python -B code/step_fj3_pics.py --draft 場所 put 1 3 … 下書きの 1・3 枚目を docs/research/v7_scenes/step_fj/ に置く(_v3 から。上書きしない)
python -B code/step_fj3_pics.py only K14 K23     … 指定の項目だけ
python -B code/step_fj3_pics.py cell K14:R0522   … 行を指定
印の時刻と値段は、答えを決めた表の列(理由の文の中の時刻と値段を含む)から取る。ここで計算し直さない。列に無い物は描かず、マスの下に「列が無い」と書く。
答え: tables/step_ck_items3.csv.gz があればそれ。無ければ step_ck_join3.build をメモリで(試し。--cache パス で使い回す)。
行: 主の線の場面と三角のうち、最後の確かめ用に伏せた行(step_fh_sheets.hidden)を除く。"""
import ast, importlib.util, pickle, re, sys, tempfile, textwrap
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]
sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as gate
import step_fj_pics as P
C, np, pd, plt, Image, T, OUT = P.C, P.np, P.pd, P.plt, P.Image, P.T, P.OUT
ITEMS = ("K01 K02 K03 K06 K07 K08 K09 K10 K13 K14 K15 K17 K18 K22 K23 K24 K25 K27 K28 K29 K30 K31 K33 K34 K36 K38 K40 K41 K42 K44 "
         "K47 K48 K49 K50 K52 K54 K56").split()


DRAFT = Path(tempfile.gettempdir()) / "fj3_draft"


def answers(cache=None):
    """-> (答えの辞書 {列: {id: 値}}, 出所の言葉)"""
    p = T / "step_ck_items3.csv.gz"
    if p.exists():
        X = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False).set_index("id")
        return {c: X[c].to_dict() for c in X.columns}, "step_ck_items3"
    if cache and Path(cache).exists(): return pickle.loads(Path(cache).read_bytes())[1], "つなぐ前の試し"
    src = (H / "code/step_fj_cover.py").read_text(); src = src[src.index('src = (H / "code/step_ck_join3.py")'):src.index("P = J.plan(T)")]
    G = {"H": H, "T": T, "importlib": importlib}; exec(src, G); _p, ids, got, _m, bad = G["J"].build(T)
    if cache: Path(cache).write_bytes(pickle.dumps((ids, got, bad)))
    return got, "つなぐ前の試し"


def hidden():
    s = importlib.util.spec_from_file_location("fj3_fh", H / "code/step_fh_sheets.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m.main_rows(), m.hidden()


class Book:
    def __init__(self, cache=None):
        self.X = P.Env(); self.d = self.X.d; self.got, self.src = answers(cache); self.main, self.hid = hidden(); self._t = {}; self._r = {}; self._w = None; self._sl = None
        ch = T / "step_fj_changed.csv"
        self.moved = set()
        if ch.exists():
            q = pd.read_csv(ch, comment="#", dtype=str)
            if {"項目", "id"} <= set(q.columns): self.moved = set(zip(q["項目"], q["id"]))
        self.ids = [i for i in self.main.index if self.main.at[i, "組_合わせ"] == "主" and i not in self.hid]
        self.old = C.tab("step_ck_items").set_index("id")

    def tab(self, n):
        if n not in self._t:
            if not list(T.glob(n + ".csv*")): self._t[n] = None
            else:
                t = pd.read_csv(next(T.glob(n + ".csv*")), comment="#", dtype=str, keep_default_na=False)
                self._t[n] = t
        return self._t[n]

    def rec(self, n, i):
        t = self.tab(n)
        if t is None: return None
        if n not in self._r: self._r[n] = {r["id"]: r for r in t.to_dict("records")[::-1]}
        return self._r[n].get(i)

    def ans(self, k, i): return str(self.got.get(k, {}).get(i, "") or "")

    def why(self, k, i):
        w = str(self.got.get(k + "_理由", {}).get(i, "") or "")
        if w and w != "nan": return w
        if self._w is None:
            t = self.tab("step_ck_reasons"); self._w = dict(zip(zip(t.id, t["item"]), t.numbers))
        return self._w.get((i, k), "(理由の文の列が無い)")


# ---- 線(場面の線・三角の2本)。点は表から ----
def _mod(name, f):
    s = importlib.util.spec_from_file_location(name, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def _ix(d, tf, t):
    end = d.end[tf]; t64 = np.datetime64(t[:16], "ns"); k = int(np.searchsorted(end, t64)); assert end[k] == t64, ("足が無い", tf, t); return k


def line_at(d, ln, ends):
    """ln = (tf, a_t, a_px, b_t, b_px)。ends(足の終わり)の所の値段。傾きは線の足の本数あたり。"""
    tf, at, ap, bt, bp = ln; e = d.end[tf].astype("datetime64[s]").astype("int64")
    k = np.interp(ends.astype("datetime64[s]").astype("int64"), e, np.arange(len(e)))
    ka, kb = _ix(d, tf, at), _ix(d, tf, bt)
    return np.full(len(ends), float(ap)) if ka == kb else float(ap) + (float(bp) - float(ap)) * (k - ka) / (kb - ka)


def scene_line(B, i):
    """-> (線, 行) : items45 の (time_utc, side, rep_line_id) = scene_lines の (after_back_t, side, line_id)。"""
    if B._sl is None:
        it = pd.concat([C.tab("items45_halfyear"), C.tab("items45_2y_extra")]).drop_duplicates("id").set_index("id")
        sl = pd.concat([C.tab("scene_lines_halfyear"), C.tab("scene_lines_2y_extra")])
        sl = sl[sl.after_back_t.astype(str) < "2024-02-01"].drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"]).sort_index()
        B._sl = (it, sl)
    it, sl = B._sl; x = it.loc[i]; q = sl.loc[(x.time_utc, x.side, x.rep_line_id)]
    neck = str(q["type"]) in ("2", "3")      # 首の線は水平(a_t・b_t は二つの山・底の時刻で、線の値段は line_px)
    ln = (q["tf"], str(q.a_t)[:16], float(q.line_px if neck else q.a_px), str(q.b_t)[:16], float(q.line_px if neck else q.b_px))
    got = line_at(B.d, ln, np.array([np.datetime64(str(q.time_utc)[:16], "ns")]))[0]
    assert abs(got - float(q.line_px)) < .003, ("線の式が表の line_px と違う", i, got, q.line_px)
    return ln, dict(name=q["name"], back=x.time_utc[:16], side=x.side)


def tri_lines(B, i):
    q = B.rec("step_bl_tri", i[:-3] if i.endswith("_cf") else i)
    return [(q["tf"], q[f"{k}_a_t"][:16], q[f"{k}_a_px"], q[f"{k}_b_t"][:16], q[f"{k}_b_px"]) for k in ("upper", "lower")], q


# ---- 印を置く道具 ----
class Cell:
    def __init__(self, B, k, i):
        self.B, self.k, self.i = B, k, i; self.notes = []; self.missing = []; self.title_add = ""
        self.r, self.Te, self.sg, self.E, self.st, self.tp = B.X.row(i)
        self.ans = B.ans(k, i); self.why = B.why(k, i); assert self.ans, (k, i, "答えが無い")
        dl2 = B.rec("step_dl2_detail", i) or {}; self.tf = dl2.get("足_場") or "M5"
        self.fig = plt.figure(figsize=(12, 7.2), dpi=85); self.ax = None

    def top(self):
        """理由の文の下の端。理由は finish で書くので、先に文を決めてから図を置く。"""
        return .945 - .028 * max(3, min(len(textwrap.wrap("理由: " + self.why, 74)), 7)) - .03

    def chart(self, tf=None, times=(), vals=(), keep=70, cap=600, box=None, lines=()):
        d = self.B.d; tf = tf or self.tf; self.tf = tf; n = d.n_at(tf, self.Te); end = d.end[tf]
        pos = [int(np.searchsorted(end, np.datetime64(t[:16], "ns"))) for t in list(times) + [ln[0][1] for ln in lines] if t]
        a = max(min([n - keep] + [p - 5 for p in pos]), n - cap, 0)
        if box is None: t = self.top(); box = [.065, .11, .90, t - .11]
        self.ax = self.fig.add_axes(box); self.a, self.n = a, n
        self.end, o, hi, lo, c = P.bars(self.ax, d, tf, a, n, self.Te); self.o, self.h, self.l, self.c = o, hi, lo, c
        vv = [float(v) for v in vals]; ys = [line_at(d, ln[0], self.end) for ln in lines]
        for (ln, word, col), y in zip(lines, ys):
            ka = _ix(d, ln[0], ln[1]); x0 = max(0, int(np.searchsorted(end, d.end[ln[0]][ka])) - a)
            self.ax.plot(range(x0, n - a), y[x0:], color=col, lw=1.7, zorder=3)
            self.ax.text(n - a + .5, y[-1], f"{word} {y[-1]:.3f}", color=col, fontsize=9, va="center", bbox=dict(fc="white", ec="none", alpha=.8, pad=.5), zorder=6)
            for t, v in ((ln[1], ln[2]), (ln[3], ln[4])):
                j = int(np.searchsorted(end, np.datetime64(t, "ns"))) - a
                if 0 <= j < n - a: self.ax.plot([j], [float(v)], "o", color=col, ms=5, zorder=4)
        P.fit(self.ax, list(hi) + list(lo) + [v for v in vv if abs(v - self.E) < 4 * (hi.max() - lo.min())], .10)
        self.ax.set_xlim(-1, len(o) * 1.17 + 2)
        self.ax.axvline(len(o) - 1, color="black", lw=.8, alpha=.6)
        self.ax.text(len(o), self.ax.get_ylim()[0], f"入る {str(self.Te)[5:16].replace('T', ' ')}", fontsize=10, va="bottom")
        self.ax.text(0, 1.008, f"{P.TFJ[tf]}(時刻は UTC)", transform=self.ax.transAxes, fontsize=10)
        return self.ax

    def pos(self, t):
        t64 = np.datetime64(t[:16], "ns"); assert t64 <= self.Te, ("入る後の時刻", self.k, self.i, t)
        j = int(np.searchsorted(self.B.d.end[self.tf], t64)) - self.a
        return min(j, len(self.o) - 1)      # 入る時刻そのもの(足の途中)は入る線の所に

    def mark(self, t, price, word, col="#111", up=True):
        j = self.pos(t)
        if j < 0: self.notes.append(f"{word} {t[5:16]} は枠より左"); return
        v = float(price); self.ax.plot([j], [v], "o", mfc="none", mec=col, ms=12, mew=1.8, zorder=5)
        self.ax.annotate(f"{word} {v:.3f}", (j, v), xytext=(0, 16 if up else -16), textcoords="offset points", ha="center", va="center", fontsize=10, color=col, fontweight="bold")
        if abs(v - self.h[j]) > .0015 and abs(v - self.l[j]) > .0015: self.notes.append(f"{word}の値段は {t[11:16]} の足の高値・安値と違う")

    def vline(self, t, word, col="#7c3aed", lv=0):
        j = self.pos(t)
        if j < 0: self.notes.append(f"{word} {t[5:16]} は枠より左"); return
        self.ax.axvline(j, color=col, lw=1.2, alpha=.5, ls="-.")
        lo, hi = self.ax.get_ylim(); self.ax.text(j, hi - (hi - lo) * (.05 + .08 * lv), f"{word} {t[11:16]}", color=col, fontsize=9.5, ha="right", bbox=dict(fc="white", ec="none", alpha=.85, pad=.5), zorder=6)

    def box(self, t, word="", col="black", off=(-30, 26)):
        j = self.pos(t)
        if j < 0: self.notes.append(f"{word} {t[5:16]} は枠より左"); return
        lo, hi = self.ax.get_ylim(); pad = (hi - lo) * .012
        self.ax.add_patch(plt.Rectangle((j - .5, self.l[j] - pad), 1.0, self.h[j] - self.l[j] + 2 * pad, fill=False, ec=col, lw=1.8, zorder=5))
        if word: self.ax.annotate(word, (j, self.h[j] + pad), xytext=off, textcoords="offset points", ha="center", fontsize=10, color=col, fontweight="bold", arrowprops=dict(arrowstyle="->", color=col))

    def hl(self, v, word, col, ls="--", va=""): P.hline(self.ax, float(v), word, col, ls, va)

    def entry(self):
        self.ax.axhline(self.E, color="black", ls="--", lw=.9, zorder=1.5)
        self.ax.text(-.5, self.E, f"入る値段 {self.E:.3f}", fontsize=9, va="bottom", ha="left", bbox=dict(fc="white", ec="none", alpha=.8, pad=.5), zorder=6)

    def table(self, rows, y=.74, x=.05, fs=12.5, step=.058, widths=(.34,)):
        for n, row in enumerate(rows):
            xx = x
            for m, v in enumerate(row):
                self.fig.text(xx, y - n * step, str(v), fontsize=fs, fontweight="bold" if m == 0 else "normal"); xx += widths[min(m, len(widths) - 1)]

    def finish(self):
        f = self.fig
        f.text(.012, .972, f"{self.k} = {self.ans}   {self.i}({'三角' if self.r['形'] == 'c_cf' else '線'}・{self.r['向き']}){self.title_add}   実験・観測専用・入ってよいではない", fontsize=14.5, fontweight="bold", va="center")
        lines = textwrap.wrap("理由: " + self.why, 74)
        fs = 11.5
        if len(lines) > 4: lines = textwrap.wrap("理由: " + self.why, 82); fs = 10.5
        f.text(.012, .945, "\n".join(lines[:7]) + ("…(続きは表の列)" if len(lines) > 7 else ""), fontsize=fs, va="top", linespacing=1.25)
        foot = self.notes + (["無い: " + "、".join(self.missing)] if self.missing else [])
        f.text(.012, .008, "\n".join(textwrap.wrap(" / ".join(foot), 84)[:3]), fontsize=10, va="bottom", color="#b91c1c" if self.missing else "#333")
        return f


def times_in(text, year):
    """理由の文の「10-04 03:05 144.893」を (時刻, 値段) にする。"""
    return [(f"{year}-{a}T{b}", float(v)) for a, b, v in re.findall(r"(\d\d-\d\d) (\d\d:\d\d) (\d+\.\d+)", text)]


# ---- 項目ごと ----
def k01(c):
    q = c.B.rec("step_dl_detail", c.i) or {}
    c.table([("金利", q.get("K01_金利", "")), ("中銀", q.get("K01_中銀", "")), ("通貨の強さ", q.get("K01_通貨の強さ", "")), ("リスク", q.get("K01_リスク", ""))], y=.62, fs=15, step=.09)
    if not q: c.missing.append("内訳(step_dl_detail K01_*)")
    c.notes.append("チャートで見る物ではないので軸の表")


def band60(c, event=None):
    ax = c.fig.add_axes([.07, .30, .86, .22]); ax.set_xlim(-90, 90); ax.set_ylim(0, 1); ax.set_yticks([])
    ax.axvspan(-60, 60, color="#f59e0b", alpha=.2); ax.axvline(0, color="black", lw=2); ax.text(2, .85, f"入る {str(c.Te)[5:16].replace('T', ' ')} UTC", fontsize=12)
    ax.set_xticks(range(-90, 91, 30)); ax.set_xticklabels([f"{m:+d}分" if m else "0" for m in range(-90, 91, 30)], fontsize=11); ax.text(-58, .08, "見る幅(前後 60 分)", fontsize=11)
    return ax


def k02(c):
    ax = band60(c)
    m = re.search(r"前後60分: (.*?)。", c.why)
    if m: ax.text(-58, .5, m.group(1), fontsize=13)
    else: c.missing.append("近い指標・発言の時刻と名前")


def k03(c):
    ax = band60(c); q = c.B.rec("step_dw6_k03", c.i) or {}
    ev = re.findall(r"(\d{4}-\d\d-\d\d \d\d:\d\d) UTC", c.why)
    for t in ev:
        m = (np.datetime64(t.replace(" ", "T")) - c.Te.astype("datetime64[m]")) / np.timedelta64(1, "m")
        ax.axvline(float(m), color="#b91c1c", lw=3); ax.text(float(m) + 2, .45, c.why.split(" 20")[0] + f"\n{t[11:]} UTC", color="#b91c1c", fontsize=12)
    if not ev and c.ans == "×": c.missing.append("発表の時刻")


def k06(c):
    q = c.B.rec("step_fa_cols", c.i); d = c.B.d; n = d.n_at("H1", c.Te); end = d.end["H1"]
    last = end[n - 1]; a = int(np.searchsorted(end, last - np.timedelta64(24, "h"), "right")); hh, ll = d.arr["H1"][1][a:n], d.arr["H1"][2][a:n]
    df = np.maximum.accumulate(hh) - ll; ri = hh - np.minimum.accumulate(ll)        # step_fa_cols.k06_state と同じ式
    jf, jr = int(df.argmax()), int(ri.argmax()); i_f, i_r = int(hh[:jf + 1].argmax()), int(ll[:jr + 1].argmin())
    ratio = float(q["K06_下げATR"]) / float(q["K06_上げATR"]); assert abs(df.max() / ri.max() - ratio) < .02 * ratio, ("K06 の区間が列と違う", df.max() / ri.max(), ratio)
    c.chart("H1", keep=max(72, n - a + 12)); c.entry()
    c.ax.axvspan(a + 0 - c.a - .5, n - c.a - .5, color="#fde68a", alpha=.25)
    t = lambda j: str(end[a + j])[:16]
    for x0, y0, x1, y1, w, col in ((i_f, hh[i_f], jf, ll[jf], f"下げ {q['K06_下げATR']} ATR", "#1d4ed8"), (i_r, ll[i_r], jr, hh[jr], f"上げ {q['K06_上げATR']} ATR", "#b91c1c")):
        j0, j1 = c.pos(t(x0)), c.pos(t(x1))
        c.ax.plot([j0, j1], [y0, y1], color=col, lw=2.2, marker="o", zorder=5); c.ax.annotate(w, ((j0 + j1) / 2, (y0 + y1) / 2), color=col, fontsize=11, fontweight="bold", xytext=(6, 0), textcoords="offset points")
    c.why = (f"直近 24 時間(黄色)の一番大きい下げは 4時間足の普段の幅の {q['K06_下げATR']} 本分、上げは {q['K06_上げATR']} 本分。"
             + (f"3 本分以上で、下げが大きいので急落の印 → {c.ans}" if q["K06_印"] == "急落" else f"急な向きの印={q['K06_印']} → {c.ans}"))


def panels(c, tfs, title):
    text = c.B.why("K15", c.i); d = c.B.d; y = int(str(c.Te)[:4])
    got = {m[0]: (m[1], [float(x) for x in m[2:]]) for m in re.findall(r"(週|日|4時間|1時間|15分|5分)=(\S+?)\(山([\d.]+)→([\d.]+) 谷([\d.]+)→([\d.]+)\)", text)}
    name = dict(W="週", D="日", H4="4時間", H1="1時間", M15="15分", M5="5分"); top = c.top()
    ncol = 2 if len(tfs) == 4 else 3; ch = (top - .07) / 2
    for m, tf in enumerate(tfs):
        w = .93 / ncol; box = [.04 + w * (m % ncol), .07 + ch * (1 - m // ncol) + .035, w - .045, ch - .065]
        n = d.n_at(tf, c.Te); word, v = got.get(name[tf], ("", []))
        high, low = d.arr[tf][1], d.arr[tf][2]; piv = C.read.pivots(d, tf); found = []
        for x, side in zip(v, (0, 0, 1, 1)):       # 入る時刻より前に確定した山谷の中の同じ値段(新しい順)
            arr = (high, low)[side]; hit = [j for j in piv[side] if j + C.read.WING[tf] <= n - 1 and abs(arr[j] - x) < .0006]
            found.append(max(hit) if hit else None)
        ts = [str(d.end[tf][j])[:16] for j in found if j is not None]
        c.chart(tf, times=ts, keep=40, cap=10 ** 6 if tf in ("W", "D") else 500, box=box)
        c.ax.tick_params(labelsize=7); c.ax.set_xticks(c.ax.get_xticks()[::2]); c.ax.set_xticklabels([str(c.end[int(j)])[2:10 if tf in ("W", "D", "H4") else 16][-11:] for j in c.ax.get_xticks()], fontsize=7)
        for t_ in c.ax.texts: t_.set_visible(False)
        lost = []
        for x, side, j, lab in zip(v, (0, 0, 1, 1), found, ("山1", "山2", "谷1", "谷2")):
            if j is None or j - c.a < 0: lost.append(f"{lab} {x:.3f}"); continue
            c.ax.plot([j - c.a], [x], "o", mfc="none", mec="#b91c1c" if side == 0 else "#1d4ed8", ms=10, mew=1.6, zorder=5)
            c.ax.annotate(f"{lab} {x:.3f}", (j - c.a, x), xytext=(22 if j - c.a < 7 else -16 if lab.endswith("1") else 16, 11 if side == 0 else -11), textcoords="offset points", ha="center", va="center", fontsize=8.5, color="#b91c1c" if side == 0 else "#1d4ed8",
                          bbox=dict(fc="white", ec="none", alpha=.7, pad=.3))
        lo, hi = c.ax.get_ylim(); c.ax.set_ylim(lo - (hi - lo) * .08, hi + (hi - lo) * .08)
        c.ax.set_title(f"{P.TFJ[tf]}: {title(name[tf], word)}", fontsize=10.5, pad=2)
        if not v: c.ax.text(.02, .94, "理由の文に山谷の値段が無い", transform=c.ax.transAxes, color="#b91c1c", fontsize=9)
        elif lost: c.ax.text(.02, .94, "無い: " + "・".join(lost), transform=c.ax.transAxes, color="#b91c1c", fontsize=9)
    c.notes.append("丸=K15 の理由の文の山(赤)と谷(青)。1 が前、2 が後")


def flows4(c, src): return dict((n, f"流れ {q[0]}" + (f"・形 {q[1]}" if q[1] else "")) for n, q in src.items())


def k07(c):
    q = c.B.rec("step_dl_detail", c.i); m = dict(週=q["K07_週"], 日=q["K07_日"]); m["4時間"] = q["K07_4時間"]; m["1時間"] = q["K07_1時間"]
    panels(c, ("W", "D", "H4", "H1"), lambda n, w: f"流れ {m[n]}")


def k08(c):
    m = {n: f"流れ {a}・形 {b}" for n, a, b in re.findall(r"(週|日|4時間|1時間)([^ /(]+)\(形(.+?)\)(?= /|$)", c.why)}
    panels(c, ("W", "D", "H4", "H1"), lambda n, w: m.get(n, "(理由の文に無い)"))


def k13(c):
    q = c.B.rec("step_dl_detail", c.i); m = {n: q.get("K13_" + k, "") for n, k in (("週", "W"), ("日", "D"), ("4時間", "H4"), ("1時間", "H1"), ("15分", "M15"), ("5分", "M5"))}
    panels(c, ("W", "D", "H4", "H1", "M15", "M5"), lambda n, w: m[n])


def k15(c): panels(c, ("W", "D", "H4", "H1", "M15", "M5"), lambda n, w: w or "(値段が無い)")


def k09(c):
    q = c.B.rec("step_dl2_detail", c.i)
    v = [(w, q[k], col) for w, k, col in (("4時間足の線", "K09_4時間の線", "#7c3aed"), ("日足の線", "K09_日足の線", "#b45309")) if q.get(k)]
    c.chart(vals=[x for _w, x, _c in v], keep=96); c.entry()
    for w, x, col in v: c.hl(x, w, col, "-", "top" if col == "#b45309" else "bottom")
    for k in ("K09_戻りの帯", "K09_日足の戻りの帯"):
        if q.get(k): c.notes.append(f"{k}={q[k]}(帯の上下の値段の列は無い)")
    c.notes.append("届いた物=" + (q.get("K09_届いた物の名前") or "無し"))


def k10(c):
    q = c.B.rec("step_dw6_k10", c.i); w = q["K10_壁"]
    c.chart(vals=[w] if w else [], keep=96); c.entry()
    if w: c.hl(w, "先の一番近い壁=" + q["K10_壁の種類"], "#b45309", "-"); c.notes.append(f"壁まで {q['K10_距離pips']}pips = {P.TFJ.get(q['K10_足'], q['K10_足'])}の ATR の {q['K10_距離ATR']} 倍")
    else: c.missing.append("壁の値段")


def k14(c):
    q = c.B.rec("step_fa2_cols", c.i); t = q["K14_main_山谷の足"]
    c.chart(q["K14_足"], times=[t], vals=[q["K14_main_値段"]] if q["K14_main_値段"] else [], keep=60); c.entry()
    word = "割った" if c.sg > 0 else "越えた"      # 買い=押し安値を割る、売り=戻り高値を越える
    if t:
        c.mark(t, q["K14_main_値段"], "見た山谷", "#b91c1c", c.sg < 0); c.hl(q["K14_main_値段"], f"この値段を終値で{word}か", "#b91c1c", ":")
        if q["K14_main_割った足"]: c.vline(q["K14_main_割った足"][:16], word + "足")
    else: c.missing.append("見た山谷の時刻")


def owner_lines_fn():
    src = (H.parent / "v7_items/code/items.py").read_text(); node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "owner_lines")
    G = dict(np=np, read=C.read); exec(compile(ast.Module([node], []), "owner_lines", "exec"), G); return G["owner_lines"]


def slant_ends(c):
    """K17 の理由の文の両端の時刻。値段はその足の高値(買い)・安値(売り)。足は K18 の文の傾きと合う物。"""
    w17, w18 = c.B.why("K17", c.i), c.B.why("K18", c.i)
    m = re.search(r"型の線 (\S{16})〜(\S{16})", w17); sm = re.search(r"場面 ([\d.]+)pips/本", w18)
    if not m: return None
    for tf in ("M5", "M15", "H1"):
        try: a, b = (_ix(c.B.d, tf, t) for t in m.groups())
        except (AssertionError, IndexError): continue
        arr = c.B.d.arr[tf][1 if c.sg > 0 else 2]; slope = abs(arr[b] - arr[a]) / (b - a) * 100
        if sm is None or abs(slope - float(sm.group(1))) < .006:
            return (tf, m.group(1), float(arr[a]), m.group(2), float(arr[b])), a, b, sm is not None
    return None


def k17(c, k="K17"):
    if c.ans == "対象外":
        ln, info = scene_line(c.B, c.i); c.chart(ln[0], lines=[(ln, "場面の線", "#7c3aed")]); c.entry(); c.notes.append("対象外(斜めの線の決まりを当てない)"); return
    e = slant_ends(c)
    if e is None: c.chart(); c.entry(); c.missing.append("斜めの線の両端(理由の文の時刻と傾きに合う足)"); return
    ln, a, b, checked = e
    extra = []
    if k == "K18":
        m = re.search(r"同じ(\d+)本の窓で引ける線は(\d+)本.*?一番急な候補 ([\d.]+)", c.why); N, cnt, top = int(m.group(1)), int(m.group(2)), float(m.group(3))
        fn = owner_lines_fn(); d = c.B.d; tf = ln[0]
        for born in range(b + 3, d.n_at(tf, c.Te) + 1):
            _s, lines = fn(d, tf, c.sg > 0, born, N)
            if len(lines) == cnt and abs(max(abs(q["slope"]) for q in lines) * 100 - top) < .006:
                q = max(lines, key=lambda q: abs(q["slope"])); arr = d.arr[tf][1 if c.sg > 0 else 2]
                extra = [((tf, str(d.end[tf][q["a"]])[:16], float(arr[q["a"]]), str(d.end[tf][q["b"]])[:16], float(arr[q["b"]])), f"一番急な候補({top}pips/本)", "#dc2626")]
                break
        if not extra: c.missing.append("一番急な候補の線(文の本数と傾きに合う窓が見つからない)")
    c.chart(ln[0], lines=[(ln, "場面の線", "#7c3aed")] + extra); c.entry()
    c.notes.append("線の両端の時刻は理由の文(K17)、値段はその足の" + ("高値" if c.sg > 0 else "安値") + ("。傾きは K18 の文と合う" if checked else ""))


def k18(c): k17(c, "K18")


def k22(c):
    q = c.B.rec("step_dl2_detail", c.i); ln, info = scene_line(c.B, c.i)
    c.chart(ln[0], lines=[(ln, "場面の線", "#7c3aed")]); c.entry()
    c.notes.append("場面の線=" + info["name"]); c.notes.append("線まで(5分足の ATR の何倍): " + "・".join(f"{n} {q.get(f'K22_{n}_距離_5分ATR', '') or '-'} 倍({q.get(f'K22_{n}_近い', '')})" for n in ("斜めの線", "水平の線", "首の線")))
    if q.get("K22_斜めの線_近い") == "×":      # × の理由の線: step_bi2_table.k22 と同じ部品(読みの斜めの線)で一番近い物
        d = c.B.d; read = C.read; stf = c.tf; drawn = False; want = float(q["K22_斜めの線_距離_5分ATR"])
        for T_s in (str(c.Te)[:16], scene_items(c.B, c.i)["time_utc"][:16]):
            T = np.datetime64(T_s, "ns"); pq = read.pattern(d, T, stf); L = read.slants(d, T, stf); read.add_pattern_lines(d, T, stf, L, pq)
            n = d.n_at(stf, T); n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1]); A = float(d.X["atr"]["M5"][n5 - 1])
            es = [(abs(read.v6h.at(e["ln"], n) - now) / A, e["ln"]) for e in L["upper"] + L["lower"]]
            if es and abs(min(es, key=lambda z: z[0])[0] - want) < .006:
                a, ap, b, slope = min(es, key=lambda z: z[0])[1][:4]; end = d.end[stf]
                j = np.arange(max(a, c.a), c.n); c.ax.plot(j - c.a, ap + slope * (j - a), color="#dc2626", lw=1.1, alpha=.55, ls="--", zorder=3)
                y = ap + slope * (c.n - a); lo, hi = c.ax.get_ylim(); c.ax.set_ylim(min(lo, y - .02), max(hi, y + .02))
                c.ax.text(len(c.o) + .5, y, f"一番近い斜めの線 {want} 倍", color="#dc2626", fontsize=9, va="center", bbox=dict(fc="white", ec="none", alpha=.8, pad=.5)); drawn = True
                c.notes.append(f"赤の点線=一番近い斜めの線({P.TFJ[stf]})。左端より前の点は枠の外" if a < c.a else f"赤の点線=一番近い斜めの線({P.TFJ[stf]}・{str(end[a])[5:16]} と {str(end[b])[5:16]} の点)"); break
        if not drawn: c.missing.append("一番近い斜めの線の端の点(表に無い)")
    c.missing.append("水平の線・首の線の点")
    c.why = "斜め・水平・首の 3 種類の線のうち、" + "・".join(f"{n}は{'近い' if q.get(f'K22_{n}_近い') == '○' else '近くに無い'}({q.get(f'K22_{n}_距離_5分ATR') or '-'} 倍)" for n in ("斜めの線", "水平の線", "首の線")) + f" → {c.ans}"


def k23(c):
    if c.r["形"] == "e2":
        q = c.B.rec("step_cz_k23", c.i) or c.B.rec("step_cz_k23_add", c.i); u = c.B.rec("step_dl2_detail", c.i); ln, info = scene_line(c.B, c.i)
        d_ = q["d_px"]; c.chart(ln[0], vals=[d_] if d_ else [], lines=[(ln, f"場面の線(4 つのうち {q['a_n']})", "#7c3aed")]); c.entry()
        if d_: c.hl(d_, f"役割の線(4 つのうち {q['d_n']})", "#b45309", "-")
        words = []
        for n, w, k in (("場面の線", "場面の線", "a_n"), ("役割の帯", "役割の線", "d_n")):
            lack = [t for t, col in (("上の足でも引ける", "上の足で引ける"), ("3 回以上止められた", "止め3回以上"), ("きりのいい値段", "キリ番"), ("抜けられたのは 3 回未満", "抜け3回未満")) if u.get(f"K23_{n}_{col}") != "○"]
            words.append(f"{w}は 4 つのうち {q[k]} つ" + (f"(足りない物: {'・'.join(lack)})" if lack else ""))
        c.why = "、".join(words) + f" → {c.ans}"
    else:
        q = c.B.rec("step_fb_cols", c.i); x = re.search(r"\d+\.\d+", q["K23_役割の線"] or ""); ls, _q = tri_lines(c.B, c.i)
        c.chart(ls[0][0], vals=[x.group()] if x else [], lines=[(ls[0], "三角の上の線", "#7c3aed"), (ls[1], "三角の下の線", "#7c3aed")]); c.entry()
        if x: c.hl(x.group(), f"役割の線(4 つのうち {q['K23_役割の線の条件数']})", "#b45309", "-")
        else: c.missing.append("役割の線の値段")
        c.why = f"役割の線は 4 つのうち {q['K23_役割の線の条件数'] or 0} つ → {c.ans}"


def back_words(q, sg):
    t = lambda s: s[5:16].replace("T", " ")
    return f"抜けを決めた足 {t(q['K24_dec_t'])}、戻り始め {t(q['K24_start_t']) or '無し'}、線から一番離れた所 {q['K24_away_pips']}pips"


def k24(c):
    q = c.B.rec("step_fd_cols", c.i); ln, info = scene_line(c.B, c.i)
    ts = [q.get(k, "")[:16] for k in ("K24_dec_t", "K24_start_t", "K24_bar_t")]
    c.chart("M5", times=ts, keep=40, lines=[(ln, "場面の線", "#7c3aed")]); c.entry()
    for t, w, col, lv in zip(ts[:2], ("抜けを決めた足", "戻り始め"), ("#6b7280", "#0d9488"), (0, 1)):
        if t: c.vline(t, w, col, lv)
    if ts[2]: c.box(ts[2], "返した足", "#b91c1c")
    if q.get("K24_理由"): c.notes.append("理由の文の時刻は日本時間(絵は UTC。日本時間=UTC+9時間)")
    c.why = q.get("K24_理由") or (back_words(q, c.sg) + (f"、そこから戻って {ts[2][11:16]} の{q['K24_bar_name']}で返した → {c.ans}" if ts[2] else f"。返した足が無い → {c.ans}"))


def k25(c):
    if c.r["形"] == "c_cf":
        ls, q = tri_lines(c.B, c.i); name = q["name"]
    else:
        q = c.B.rec("step_cx2b_cols", c.i); it = scene_items(c.B, c.i); d = c.B.d; read = C.read
        T = np.datetime64(it["time_utc"][:16], "ns"); tf = it["tf"]; kind = (c.B.rec("step_bi2_table", c.i) or {}).get("k38_lines", ""); name = (c.B.rec("step_bm3_items", c.i) or {}).get("pattern_name", "")
        pq = read.pattern(d, T, tf); L = dict(upper=[], lower=[]) if kind.startswith("型の2本") else read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, pq)
        ls = []
        for side in ("upper", "lower"):
            a, ap, b, slope = L[side][0]["ln"][:4]; ls.append((tf, str(d.end[tf][a])[:16], ap, str(d.end[tf][b])[:16], ap + slope * (b - a)))
    want = c.B.rec("step_cx2b_cols", c.i) or {}
    for ln, k, w in zip(ls, ("K25_upper_at_entry", "K25_lower_at_entry"), ("上", "下")):
        v = line_at(c.B.d, ln, np.array([c.B.d.end[ln[0]][c.B.d.n_at(ln[0], c.Te) - 1]]))[0]
        if want.get(k): c.notes.append(f"{w}の線(点から引いた今の値段 {v:.3f}・表 {want[k]})"); assert abs(v - float(want[k])) < .02, ("K25 の線が表と違う", v, want[k])
    c.chart(ls[0][0], lines=[(ls[0], "上の線", "#7c3aed"), (ls[1], "下の線", "#b45309")]); c.entry()
    inside = want and float(want.get("K25_lower_at_entry") or 0) < c.E < float(want.get("K25_upper_at_entry") or 0)
    c.why = f"形の名前は「{name}」。上の線と下の線の{'間で入っている(まだ抜けていない)' if inside else '外で入っている'} → {c.ans}"


def scene_items(B, i):
    scene_line(B, i); return B._sl[0].loc[i].to_dict()


def k27(c):
    q = c.B.rec("step_fo_cols", c.i); assert q is not None, "step_fo_cols に行が無い"
    t = q["K27_抜けた足"][:16]
    if c.r["形"] == "e2": ln, _ = scene_line(c.B, c.i); ls = [(ln, "抜けた線", "#7c3aed")]
    else: tl, _q = tri_lines(c.B, c.i); ls = [(tl[0], "上の線", "#7c3aed"), (tl[1], "下の線", "#b45309")]
    c.chart(q["K27_足"] or ls[0][0][0], times=[t], keep=50, lines=ls); c.entry()
    if t: c.box(t, "抜けた足", "#b91c1c")
    w = (("抜けの確かめ", q["K27_step10"]), ("抜ける前に値幅が縮んだ", q["K27_値幅が縮んだ"]), ("線の向こうに注文がある", q["K27_線の向こうに注文"]), ("上の足も同じ向き", q["K27_上の足と同じ向き"]))
    c.why = "4 つとも ○ の時だけ ○。" + "、".join(f"{a}={b}" for a, b in w) + f" → {c.ans}(値幅の比 {q['K27_値幅の比']})"


def k28(c):
    q = c.B.rec("step_fd_cols", c.i); ln, _ = scene_line(c.B, c.i)
    ts = [q.get(k, "")[:16] for k in ("k28_out_t", "k28_dec_t")]
    c.chart("M5", times=ts, keep=45, lines=[(ln, "場面の線", "#7c3aed")]); c.entry()
    if ts[1]: c.box(ts[1], "抜けを決めた足", "#b91c1c")
    if ts[0] and ts[0] != ts[1]: c.box(ts[0], "線の外へ出た足", "#0d9488", (-62, -34))
    c.notes.append(f"抜け幅 {q['k28_dec_gap_pips']}pips = 5分ATR の {q['k28_dec_gap_atr']} 倍")


def axes(c):
    q = c.B.rec("step_fa_cols", c.i) or {}; ea = c.B.rec("step_ea_k36", c.i) or {}; ls = []
    if c.r["形"] == "c_cf": tl, _q = tri_lines(c.B, c.i); ls = [(tl[0], "型の線(上)", "#16a34a"), (tl[1], "型の線(下)", "#16a34a")]
    else: ln, _ = scene_line(c.B, c.i); ls = [(ln, "型の線(場面の線)", "#16a34a")]
    band = [q.get("K31_帯下"), q.get("K31_帯上")]; role = [ea.get("band_lo"), ea.get("band_hi")]
    c.chart(ls[0][0][0], vals=[v for v in band + role if v], keep=96, lines=ls); c.entry()
    for b, w, col in ((band, "戻りの帯", "#a855f7"), (role, "役割の線の帯", "#f59e0b")):
        if not all(b): c.missing.append(w + "の値段"); continue
        lo, hi = c.ax.get_ylim(); v0, v1 = sorted(map(float, b))
        if v1 < lo or v0 > hi: c.notes.append(f"{w} {v0:.3f}〜{v1:.3f} は枠の{'下' if v1 < lo else '上'}"); continue
        c.ax.axhspan(v0, v1, color=col, alpha=.25); c.ax.text(len(c.o) * .3, min(max((v0 + v1) / 2, lo), hi), f"{w} {v0:.3f}〜{v1:.3f}", fontsize=10, color="#333", va="center", bbox=dict(fc="white", ec=col, alpha=.85, pad=1), zorder=6)
    c.notes.append("軸: " + "・".join(f"{n}{c.B.ans(k, c.i)}" for n, k in (("戻りの帯", "ax_fib"), ("型", "ax_pat_m162"), ("役割の線", "ax_flip"))) + f"(○の数 {c.B.ans('axis_n', c.i)})")


k29 = k30 = axes


def k31(c):
    q = c.B.rec("step_fa_cols", c.i); ts = [q.get(k, "")[:16] for k in ("K31_波の始点t", "K31_波の終点t")]; band = [q.get("K31_帯下"), q.get("K31_帯上")]
    vals = [v for v in [q.get("K31_波の始点"), q.get("K31_波の終点")] + band if v]
    sp = (c.Te - np.datetime64(ts[0], "ns")) / np.timedelta64(1, "m") if ts[0] else 0
    tf = "M5" if sp < 5 * 300 else "M15" if sp < 15 * 300 else "H1" if sp < 60 * 300 else "H4"
    c.chart(tf, times=ts, vals=vals, keep=60); c.entry()
    if all(band): c.ax.axhspan(float(band[0]), float(band[1]), color="#a855f7", alpha=.2); c.notes.append(f"紫の帯=戻りの帯 {float(band[0]):.3f}〜{float(band[1]):.3f}・帯まで {q['K31_帯からの距離pips']}pips")
    if all(ts):
        v0, v1 = float(q["K31_波の始点"]), float(q["K31_波の終点"]); j0, j1 = c.pos(ts[0]), c.pos(ts[1])
        c.ax.plot([j0, j1], [v0, v1], color="#111", lw=1.2, ls=":")
        for j, v, w in ((j0, v0, "波の始点"), (j1, v1, "波の終点")):
            if j >= 0: c.ax.plot([j], [v], "o", mfc="none", mec="black", ms=12, mew=1.8); c.ax.annotate(f"{w} {v:.3f}", (j, v), xytext=(34, 6), textcoords="offset points", fontsize=10, fontweight="bold")
            else: c.notes.append(w + "は枠より左")
    else: c.missing.append("波の始点と終点の時刻")


def neck(c):
    pts = times_in(c.why.split("首")[0], str(c.Te)[:4]); nk = re.search(r"首(\d+\.\d+)", c.why)
    br = re.search(r"首を抜けた足(\d\d-\d\d) (\d\d:\d\d)", c.why); m = re.search(r"\((M\d+|H\d)足\)", c.why)
    ts = [t for t, _v in pts] + ([f"{str(c.Te)[:4]}-{br.group(1)}T{br.group(2)}"] if br else [])
    c.chart(m.group(1) if m else None, times=ts, vals=[v for _t, v in pts] + ([nk.group(1)] if nk else []), keep=50); c.entry()
    top = "二つの山" in c.why or "三つの山" in c.why
    for n, (t, v) in enumerate(pts): c.mark(t, v, ("山" if top else "谷") + str(n + 1), "#111", top)
    if nk: c.hl(nk.group(1), "首", "#7c3aed", "-")
    if br: c.vline(ts[-1], "首を抜けた足")
    if not pts: c.missing.append("型の点の時刻と値段")


k33 = k34 = k38 = neck


def k36(c):
    q = c.B.rec("step_ea_k36", c.i); ts = [t[:16] for t in re.findall(r"\d{4}-\d\d-\d\dT\d\d:\d\d", q.get("数えた回の足の終わり", ""))]
    band = [q.get("band_lo"), q.get("band_hi")]
    m = re.search(r"([\d.]{7})〜([\d.]{7})", (c.B.rec("step_fr2_words", c.i) or {}).get("理由", ""))
    extra = list(m.groups()) if m else []
    c.why = (c.B.rec("step_fr2_words", c.i) or {}).get("理由") or f"帯 {q['band_lo']}〜{q['band_hi']}({P.TFJ.get(q['band_tf'], '')})へ出入り {q['出入り_全部']} 回、そのうち止められて返した回 {q['回_数えた']} 回 → {c.ans}"
    c.chart(q.get("band_tf") or None, times=ts, vals=[v for v in band if v] + extra, keep=96); c.entry()
    if all(band): c.ax.axhspan(float(band[0]), float(band[1]), color="#a855f7", alpha=.25); c.notes.append(f"紫の帯 {band[0]}〜{band[1]}")
    else:
        m = re.search(r"([\d.]{7})〜([\d.]{7})", c.why)      # 表に帯が無い行: 理由の文の一番近い帯
        if m: c.ax.axhspan(float(m.group(1)), float(m.group(2)), color="#9ca3af", alpha=.3); c.notes.append(f"灰色の帯=理由の文の一番近い帯 {m.group(1)}〜{m.group(2)}(反対側なので数えない)")
        else: c.notes.append("帯が無い")
    for n, t in enumerate(ts): c.box(t, f"数えた回{n + 1}", "#b91c1c")
    if q.get("出入り_全部"): c.notes.append(f"出入り全部 {q['出入り_全部']}・数えた回 {q['回_数えた']}")


def k40(c):
    q = c.B.rec("step_fg_k40", c.i); t = q["足の時刻"][:16]; tf = {"5分足": "M5", "15分足": "M15"}.get(q["足の分足"], "M5")
    band = [q.get("帯_下"), q.get("帯_上")]
    c.chart(tf, times=[t], vals=[v for v in band if v], keep=36); c.entry()
    if all(band): c.ax.axhspan(float(band[0]), float(band[1]), color="#a855f7", alpha=.22); c.notes.append(f"紫の帯={q.get('帯の名前', '')} {float(band[0]):.3f}〜{float(band[1]):.3f}")
    if t: c.box(t, q.get("足の種類", "反転の足"), "#b91c1c")
    c.why = (f"帯の中で、{t[5:16].replace('T', ' ')} の{q['足の分足']}が{q['足の種類']} → {c.ans}" if t else f"帯の中の反転の足が無い → {c.ans}")


def k41(c):
    q = c.B.rec("step_fd_cols", c.i); t = q.get("K41_bar_t", "")[:16]; src = q.get("K41_source", "")
    tf = "M5"
    if src == "K40の足": tf = {"5分足": "M5", "15分足": "M15"}.get((c.B.rec("step_fg_k40", c.i) or {}).get("足の分足"), "M5")
    c.chart(tf, times=[t], keep=30); c.entry()
    if t: c.box(t, q["K41_name"] or "数えた足", "#b91c1c")
    who = {"K24の戻りの足": "線へ戻って返した足", "K40の足": "帯の中の反転の足", "今の足": "入る直前の足"}.get(src, src)
    c.why = (f"数えた足は{who}({P.TFJ[tf]} {t[5:16].replace('T', ' ')})。形は「{q['K41_name']}」 → {c.ans}" if t else f"{who}に、数える形の足が無い → {c.ans}")


def k42(c):
    f = c.B.rec("step_fo_cols", c.i) or {}; u = c.B.rec("step_dl2_detail", c.i) or {}; body = u.get("K42_実体_ATR", "")
    start = f.get("K42_数え始めの足", "")[:16]; got = f.get("K42_確認の足の時刻", "")[:16]
    ls = [(scene_line(c.B, c.i)[0], "場面の線", "#7c3aed")] if c.r["形"] == "e2" else []
    c.chart("M5", times=[start], keep=40, lines=ls); c.entry()
    if not got and start:      # step_bi_table.k42_since と同じ範囲: 抜けた足から今まで、入る向きの色で一番大きい実体
        o, cl = c.o, c.c; J = [j for j in range(max(c.pos(start), 0), len(o)) if c.sg * (cl[j] - o[j]) > 0]
        if J: got = str(c.end[max(J, key=lambda j: abs(cl[j] - o[j]))])[:16]
    if start: c.vline(start, "抜けた足", "#6b7280")
    if got: c.box(got, f"見た足 実体 {body} 倍", "#b91c1c")
    else: c.notes.append("抜けた足の後に、入る向きの色の足が無い")
    if body:
        enough = float(body) >= 1.0
        c.why = f"抜けた足から入る時刻まで、入る向きの色で実体が一番大きい足は、普段の幅(ATR)の {body} 倍。{'1 倍以上' if enough else '1 倍に足りない'} → {c.ans}"
        if enough != (c.ans == "○"): c.notes.append("数と答えが合わない(実体だけでは決まっていない)")


def k44(c):
    ln, info = scene_line(c.B, c.i); back = info["back"]
    c.chart("M5", times=[back], keep=60, lines=[(ln, "場面の線", "#7c3aed")]); c.entry(); c.box(back, "返した足", "#b91c1c")
    if c.ans == "○": c.title_add = " 指標を使わずに見つかった"
    c.why = f"指標(RSI・MACD・平均線・ボリンジャー)の足し引きを止めて探し直しても、同じ線と同じ返した足が{'見つかる' if c.ans == '○' else '見つからない'} → {c.ans}"


Q47 = (("上の足の向き", "上の足の向きは入る向きと同じか"), ("ダウの形", "山と谷の並び(ダウ)は入る向きか"), ("支え・抵抗", "支え・抵抗の線が味方か"), ("型", "チャートの型が入る向きか"),
       ("ローソク足", "ローソク足が入る向きに反応したか"), ("指標", "指標(平均線など)は味方か"), ("ファンダ", "金利などの大きな流れは味方か"), ("損切りの位置", "損切りを置く所がはっきりしているか"))


def words_table(c, rows, head):
    c.table([(head, "答え")] + rows, y=c.top() - .02, fs=14, step=min(.078, (c.top() - .14) / (len(rows) + 1)), widths=(.62,))


def k47(c): words_table(c, [(w, c.B.ans("K47_" + n, c.i) or "(空)") for n, w in Q47], "8 つの項目"); c.notes.append("○=味方・×=逆・分からない。8 つ全部に記録があれば ○(中身が逆でも記録はされる)")


def k48(c):
    m = re.search(r"割れている: (.*?)。", c.why); names = m.group(1).split("、") if m else []
    rows = [(w, (c.B.ans("K47_" + n, c.i) or "(空)") + ("  ← 割れている" if n in names else "")) for n, w in Q47]
    words_table(c, rows, "8 つの項目(逆の物があれば割れている)")
    c.why = (f"割れている物: {'・'.join(names)}。迷うなら入らない → {c.ans}" if names else c.why)


def k49(c):
    got = {n: re.search(n + r"(○|×|分からない)", c.why) for n in ("ダウ", "線", "平均線", "オシレーター", "値動き")}
    W = (("ダウ", "ダウ: 山と谷の並びは入る向きか"), ("線", "線の分析: 引いた線が味方か"), ("平均線", "移動平均線は味方か"), ("オシレーター", "RSI・MACD は味方か"), ("値動き", "値動き: ローソク足の反応が出たか"))
    words_table(c, [(w, got[n].group(1) if got[n] else "(理由の文に無い)") for n, w in W], "5 つの軸")
    n_ok = sum(bool(m) and m.group(1) == "○" for m in got.values())
    c.why = f"5 つの軸のうち ○ は {n_ok} 個。2 個以下は見送り、3〜4 個は候補、5 個は本命 → {c.ans}"


Q50 = ("問1 今のダウの向き(目線)ははっきりしているか", "問2 根拠になる支えの線が引けるか", "問3 上の足と下の足の向きは合っているか", "問4 移動平均線・ボリンジャーは向きの側を支えるか(記録だけ)",
       "問5 はっきりした値動き(反応)が出たか", "問6 はっきりした損切りの所があるか")


def k50(c):
    got = dict(re.findall(r"問([1-6])=(○|×|分からない)", c.why))
    words_table(c, [(w, got.get(str(n), "(理由の文に無い)")) for n, w in enumerate(Q50, 1)], "6 つの問い")
    bad = [n for n in "12356" if got.get(n) == "×"]
    c.why = f"問4 を除く問いに × があれば待つ。× は 問{'・'.join(bad) or 'なし'} → {c.ans}"


def wall(c):
    q = c.B.rec("step_dw6_cols", c.i) if c.r["形"] == "e2" else c.B.rec("step_dw6b_tri", c.i)
    t = (q.get("DC_利確の壁が確定した時刻") or q.get("参考_利確の壁が確定した時刻") or "")[:16]; kind = q.get("DC_利確の壁の種類") or q.get("利確の種類") or ""
    c.chart("H1", times=[t], vals=[c.tp, c.st], keep=72); c.entry(); c.hl(c.st, "損切り", "#1d4ed8"); c.hl(c.tp, "利確(壁=" + kind + ")", "#15803d", "-")
    if t and np.datetime64(t, "ns") >= c.Te - np.timedelta64(5, "m") and "足" not in kind: c.notes.append("この壁は入る時刻より前から有る(キリのいい値段)")
    elif t: c.vline(t, "壁が確定した時刻")
    else: c.missing.append("利確の壁の時刻")
    c.why = f"利確 {c.tp:.3f} は {kind}。利確と損切りの両方が置ける → {c.ans}"


k52 = wall


def stop_swing(B, i):
    """損切りの 1pip 内側と同じ値段の、確定した 5分足の山(売り)・谷(買い)。-> (足の終わりの時刻, 値段) か None"""
    r, Te, sg, _E, st, _tp = B.X.row(i); d = B.d; x = round(st + sg * .01, 3); n = d.n_at("M5", Te); side = 1 if sg > 0 else 0; arr = d.arr["M5"][2 if sg > 0 else 1]
    hit = [j for j in C.read.pivots(d, "M5")[side] if n - 600 <= j and j + C.read.WING["M5"] <= n - 1 and abs(arr[j] - x) < .0015]
    return (str(d.end["M5"][max(hit)])[:16], float(arr[max(hit)])) if hit else None


def k54(c):
    s = stop_swing(c.B, c.i); word = "谷" if c.sg > 0 else "山"
    c.chart("M5", times=[s[0]] if s else [], vals=[c.st, c.tp], keep=60); c.entry(); c.hl(c.st, "損切り", "#1d4ed8"); c.hl(c.tp, "利確", "#15803d", "-")
    if s:
        j = c.pos(s[0]); c.ax.plot([j], [s[1]], "o", mfc="none", mec="#b91c1c", ms=15, mew=2.2, zorder=6)
        c.ax.annotate(f"この{word}の 1 pip 外", (j, s[1]), xytext=(-40, -34 if c.sg > 0 else 34), textcoords="offset points", ha="center", fontsize=11, color="#b91c1c", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#b91c1c"))
        c.why = f"損切り {c.st:.3f} は {s[0][11:16]} の{word} {s[1]:.3f} の 1 pip 外 → {c.ans}"
    else: c.missing.append(f"損切りの 1 pip 内側と同じ値段の確定した{word}")


def k56(c):
    c.chart(keep=72, vals=[c.st, c.tp]); c.hl(c.E, gate.entry_label(c.sg, c.E, c.st, c.tp), "black"); c.hl(c.st, "損切り", "#1d4ed8"); c.hl(c.tp, "利確", "#15803d")
    c.ax.axhspan(*sorted((c.E, c.st)), color="#3b82f6", alpha=.12); c.ax.axhspan(*sorted((c.E, c.tp)), color="#22c55e", alpha=.12)
    c.why = f"入る {c.E:.3f}・損切り {c.st:.3f}・利確 {c.tp:.3f}。利確の幅は損切りの幅の {abs(c.tp - c.E) / abs(c.E - c.st):.2f} 倍 → {c.ans}"


FN = {k: globals()[k.lower()] for k in ITEMS}
NEED = dict(K27="step_fo_cols", K33="step_fs_cols", K34="step_fs_cols", K38="step_fs_cols")
# FJ3 の 1 回目の絵と同じ行(直した前後を比べられるように)
SAME = dict(K36="R0016", K52="R0006", K01="R0007", K06="R0120", K07="R0006", K08="R0007", K13="R0006", K15="R0006", K17="R0007", K22="R0009", K23="R0014", K24="R0006", K25="R0018", K28="R0006", K41="R0009", K42="R0014", K44="R0006", K47="BL0001_cf", K48="BL0001_cf", K49="BL0045_cf", K50="BL0001_cf")


def pick(B, k):
    """-> (id, None) か (None, 描けないわけ)。答えが前の表から動いていない行を先に、× を先に。"""
    if k in NEED and B.tab(NEED[k]) is None: return None, f"表 {NEED[k]} がまだ無い"
    if k in SAME and SAME[k] in B.ids and B.ans(k, SAME[k]): return SAME[k], None
    ok = [i for i in B.ids if B.ans(k, i) in ("○", "×") and (k, i) not in B.moved]
    if not ok: return None, "○か×の行が無い"
    def score(i):
        w = B.why(k, i); old = B.old.at[i, k] if k in B.old.columns and i in B.old.index else ""
        good = {"K02": "前後60分" in w, "K03": " UTC(" in w, "K15": "1時間=" in w, "K17": "型の線" in w, "K18": "型の線" in w, "K33": "場面の型=" in w,
                "K34": "場面の型=" in w, "K38": "場面の型=" in w, "K27": B.main.at[i, "形"] == "e2", "K25": B.ans(k, i) == "×" and "線 上" in w}.get(k, True)
        if k in ("K24", "K41", "K28"):
            q = B.rec("step_fd_cols", i) or {}; good = bool(q.get(dict(K24="K24_bar_t", K41="K41_bar_t", K28="k28_dec_t")[k]))
        if k in ("K33", "K34", "K38"): good = "場面の型=" in w and not any(x in w for x in ("では○にしない", "今の答え", "型の答え="))
        if k == "K18": good = "型の線" in B.why("K17", i) and "一番急=×" in w
        if k == "K54": good = B.main.at[i, "形"] == "e2" and stop_swing(B, i) is not None
        if k == "K40": q = B.rec("step_fg_k40", i) or {}; good = bool(q.get("足の時刻")) and q.get("足の分足") == "5分足"
        if k == "K52":
            q = B.rec("step_dw6_cols", i) or {}; good = "足" in q.get("DC_利確の壁の種類", "") and q.get("DC_利確の壁が確定した時刻", "")[:16] < B.main.at[i, "入る時刻_utc"][:16]
        if k == "K23": q = B.rec("step_cz_k23", i) or {}; good = bool(q.get("a_px") and q.get("d_px"))
        if k == "K36": q = B.rec("step_ea_k36", i) or {}; good = bool(q.get("band_lo")) and q.get("回_数えた") not in ("", "0")
        if k == "K31": good = "帯" in w
        if k == "K10": good = bool((B.rec("step_dw6_k10", i) or {}).get("K10_壁"))
        if k == "K09": good = B.ans(k, i) == "○" and "線" in w
        return (not good, old != B.ans(k, i), B.ans(k, i) != "×", B.main.at[i, "形"] != "e2", i)
    return min(ok, key=score), None


def put(nos):
    """下書きを docs へ置く。名前は一度も上書きしない(_v3 から)。"""
    for no in nos:
        v = 3
        while (OUT / f"FJ3_{no:02d}_v{v}.png").exists(): v += 1
        with open(OUT / f"FJ3_{no:02d}_v{v}.png", "xb") as f: f.write((DRAFT / f"FJ3_{no:02d}.png").read_bytes())
        print("置いた", f"FJ3_{no:02d}_v{v}.png")


def save_page(cells, no):
    with tempfile.TemporaryDirectory() as td:
        ims = []
        for n, f in enumerate(cells):
            p = Path(td) / f"{n}.png"; f.savefig(p); ims.append(Image.open(p).convert("RGB")); plt.close(f)
        w, h = ims[0].size; page = Image.new("RGB", (w * 2 + 6, h * ((len(ims) + 1) // 2) + 6), "#555")
        for n, im in enumerate(ims): page.paste(im, ((w + 6) * (n % 2), (h + 6) * (n // 2)))
    path = DRAFT / f"FJ3_{no:02d}.png"      # 下書き(scratchpad)。docs へは put で置く
    for colors in (96, 48, 32, 16):
        page.quantize(colors).save(path, optimize=True)
        if path.stat().st_size <= 300_000: break
    assert path.stat().st_size <= 300_000, (path, path.stat().st_size)
    return path


def main():
    global DRAFT
    av = sys.argv[1:]; cache = None
    if "--draft" in av: j = av.index("--draft"); DRAFT = Path(av[j + 1]); del av[j:j + 2]
    DRAFT.mkdir(parents=True, exist_ok=True)
    if av[:1] == ["put"]: return put([int(x) for x in av[1:]])
    if "--cache" in av: j = av.index("--cache"); cache = av[j + 1]; del av[j:j + 2]
    B = Book(cache); page = None
    if "--page" in av: j = av.index("--page"); page = int(av[j + 1]); del av[j:j + 2]
    if av[:1] == ["cell"]: want = [tuple(x.split(":")) for x in av[1:]]
    else: want = [(k, None) for k in (av[1:] if av[:1] == ["only"] else ITEMS)]
    cells = []; log = []
    for k, i in want:
        if i is None:
            i, no = pick(B, k)
            if i is None: print(k, "描かない:", no); continue
        assert i not in B.hid, ("伏せの行", i)
        try:
            c = Cell(B, k, i); FN[k](c); cells.append(c.finish()); log.append((k, i, c.ans, "、".join(c.missing)))
        except Exception as e:  # 1 マスの失敗で他を止めない。何が起きたかを出す
            plt.close("all") if not cells else None; print(k, i, "描けない:", type(e).__name__, e)
    for n in range(0, len(cells), 4):
        path = save_page(cells[n:n + 4], (page or 1) + n // 4)
        print(path.name, path.stat().st_size // 1000, "KB", [x[:3] for x in log[n:n + 4]])
    for x in log:
        if x[3]: print("  不足", x[0], x[3])
    print("答えの出所", B.src, "| マス", len(cells))


if __name__ == "__main__":
    main()
