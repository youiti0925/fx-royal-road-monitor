"""実験。観測専用 / READY通知不可 / 売買未使用。手順FP5 の絵:D48(決め 85 で K24 が × になった 2 場面)と、D15 で足りない 5 条件(K29○・K30○・K45○・K49×・K50○)を 2 場面ずつ。
色は王道の 緑=上げ・赤=下げ、時刻は日本時間、入る時刻より後の足と勝ち負けは描かない。FINAL32 の番号は使わない。picture_gate を見出しに使う。
描いた場面の答えと理由の文の指紋を tables/step_fp5_drawn.csv に残す。同じ名前の絵は上書きしない。
python3 -B code/step_fp5_pics.py つないだ表(step_ck_items3.csv.gz の道)[出すフォルダ]"""
import hashlib, importlib.util, re, sys, textwrap
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(H.parents[1] / "scripts"))
import step_fr5_pics as P
import step_fr7_cols as R
import picture_gate as PG
np, pd, plt, ns = P.np, R.pd, P.plt, P.ns
rd = lambda n: pd.read_csv(H / "tables" / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
s = importlib.util.spec_from_file_location("sw", H / "code/step_ck_swap.py"); SW = importlib.util.module_from_spec(s); s.loader.exec_module(SW)
UP, DOWN = "#1a9850", "#d73027"
utc = lambda t: pd.Timestamp(str(t)[:16])
jst = lambda t: (utc(t) + pd.Timedelta(hours=9)).strftime("%m-%d %H:%M")


class Chart:
    """1 場面の足の絵。tf の足を、入る時刻までに閉じた物だけ後ろから n 本。"""
    def __init__(self, ax, d, i, M, n=90, tf="M5", since=None):
        self.ax, self.d, self.tf = ax, d, tf; r = M.loc[i]; self.r = r; self.T = ns(r["入る時刻_utc"][:16]); self.sg = 1 if r["向き"] == "買い" else -1
        self.z = int((d.end[tf] <= self.T).sum()); self.a = max(self.z - n, 0)
        if since is not None: self.a = max(min(self.a, since), 0)
        o, h, l, c = (x[self.a:self.z] for x in d.arr[tf]); self.lo, self.hi, self.c = float(l.min()), float(h.max()), d.arr[tf][3]
        for k in range(len(c)):
            col = UP if c[k] >= o[k] else DOWN
            ax.plot([k, k], [l[k], h[k]], color=col, lw=.8); ax.add_patch(plt.Rectangle((k - .35, min(o[k], c[k])), .7, max(abs(c[k] - o[k]), .001), color=col))
        t = [jst(d.end[tf][self.a + k]) for k in range(len(c))]; step = max(len(c) // 6, 1)
        ax.set_xticks(range(0, len(c), step)); ax.set_xticklabels(t[::step], fontsize=7.5); ax.tick_params(axis="y", labelsize=8); ax.set_xlim(-1, len(c) + 8)
        self.E = float(r["入る値段"]); self.level(self.E, "black", PG.entry_label(self.sg, self.E, float(r["損切り"]), float(r["利確"])), ls="--")
        ax.axvline(len(c) - .4, color="#555", lw=.8)

    def ylim(self):
        m = (self.hi - self.lo) * .1; self.ax.set_ylim(self.lo - m, self.hi + m)

    def see(self, *v):
        self.lo, self.hi = min(self.lo, *v), max(self.hi, *v)

    def level(self, v, col, word, ls="-", lw=1.1):
        self.see(v); self.ax.axhline(v, color=col, ls=ls, lw=lw); self.ax.text(self.z - self.a + .3, v, word, color=col, fontsize=7.5, va="bottom")

    def band(self, lo, hi, col, word):
        self.see(lo, hi); self.ax.axhspan(lo, max(hi, lo + .003), color=col, alpha=.16); self.ax.text(1, hi, word, color=col, fontsize=7.5, va="bottom")

    def idx(self, t):
        return int(np.searchsorted(self.d.end[self.tf], ns(str(t)[:16]), "left")) - self.a

    def box(self, t, col, word, bars=1, up=True):
        k = self.idx(t)
        if k < 0: return False
        h = float(self.d.arr[self.tf][1][self.a + k - bars + 1:self.a + k + 1].max()); l = float(self.d.arr[self.tf][2][self.a + k - bars + 1:self.a + k + 1].min())
        self.ax.add_patch(plt.Rectangle((k - bars + .4, l), bars + .2, h - l, fill=False, ec=col, lw=2, zorder=5))
        self.ax.annotate(word, (k - (bars - 1) / 2, h if up else l), xytext=(-110 if k > self.z - self.a - 12 else -46, 24 if up else -30), textcoords="offset points", color=col, fontsize=8,
                         arrowprops=dict(arrowstyle="->", color=col))
        return True


def side(ax, blocks):
    ax.axis("off"); y = 1.0
    for head, body in blocks:
        t = head + "\n" + "\n".join(textwrap.wrap(body, 40))
        ax.text(0, y, t, va="top", fontsize=8, transform=ax.transAxes); y -= .036 * (t.count("\n") + 1) + .025


def title(c, i, word):
    r = c.r
    c.ax.set_title(f"{i}({r['組_合わせ']}・{r['向き']}){word}  入る {jst(r['入る時刻_utc'])} 日本時間  実験・観測専用\n"
                   + PG.headline(c.sg, c.E, float(r["損切り"]), float(r["利確"])), fontsize=9, loc="left")


def scene_line(c, C, i):
    f = P.B.line_of(C, i)[2]; ys = [f(k) for k in range(c.a, c.z)]
    c.ax.plot(range(len(ys)), ys, color="#7c3aed", lw=1.5); c.ax.text(len(ys) + .3, ys[-1], "場面の線", color="#7c3aed", fontsize=7.5, va="top"); c.see(min(ys), max(ys))


def d48(E, M, X, i, ax, tx):
    C, d = E["C"], E["C"]["d"]; p = R.core(E, i); b = E["J"].b5; e5 = d.end["M5"]
    now, old = rd(SW.WK).loc[i], rd("step_wk2_cols_no85").loc[i]
    jd = lambda j: int(np.searchsorted(e5, b["end"][j]))
    c = Chart(ax, d, i, M, n=60, since=jd(p["brk"]) - 12)
    js = [j for j in range(p["brk"], p["n"]) if c.a <= jd(j) < c.z]; lv = [p["line"](j) for j in js]; xs = [jd(j) - c.a for j in js]
    ax.plot(xs, lv, color="#7c3aed", lw=1.4); ax.fill_between(xs, [v - p["w"] for v in lv], [v + p["w"] for v in lv], color="#7c3aed", alpha=.18)
    ax.text(xs[-1] + 1, lv[-1], "場面の線と帯", color="#7c3aed", fontsize=7.5, va="top")
    for s0, s1 in p["runs"]: ax.axvspan(jd(s0) - c.a - .5, jd(s1) - c.a + .5, color="#f59e0b", alpha=.25)
    c.ylim()
    t = old["K24_時刻"][:16]; k = c.idx(t) + c.a; v = p["line"](int(np.searchsorted(b["end"], e5[k]))); close = float(d.arr["M5"][3][k])
    assert c.sg * (close - v) < 0, (i, "前の返した足が線の向こう側で閉じていない", close, v)
    c.box(t, "#1d4ed8", f"線の向こう側で閉じた足\n終値 {close:.3f} / 線 {v:.3f}", up=c.sg < 0)
    for m in re.finditer(r"(\d{4}-\d\d-\d\dT\d\d:\d\d) ([\d.]+)pips ([\d.]+)", now["K24_ひげで落とした足"]):
        c.box(m[1], "#6b7280", f"ひげが短い({m[3]} 本分)", up=c.sg > 0)
    title(c, i, "  帯へ戻って反転(K24)= " + X.at[i, "K24"])
    side(tx, [("K24 の理由(今)", X.at[i, "K24_理由"]), ("前(決め 85 の前)", f"○。{jst(t)} の{old['K24_足']}で返した"), ("印", "橙の帯=戻りの足。青の枠=前に返した足に数えた足")])


def axis_marks(c, g, i):
    """K29・K30:根拠の値段(gb の列)と、入る値段から 1 時間足の値幅 1 本分。"""
    names = g.at[i, "K29K30_根拠"].split("、"); vals = g.at[i, "K29K30_根拠の値段"].split("、"); assert len(names) == len(vals), (i, names, vals)
    for k, (n, v) in enumerate(zip(names, vals)):
        col = ("#2563eb", "#9333ea", "#b45309")[k % 3]; q = [float(x) for x in v.split("〜")]
        if len(q) == 2: c.band(q[0], q[1], col, f"根拠{k + 1} {n} {v}")
        else: c.level(q[0], col, f"根拠{k + 1} {n} {v}")


def k2930(E, M, X, g, k, i, ax, tx):
    d = E["C"]["d"]; c = Chart(ax, d, i, M, n=130)
    axis_marks(c, g, i); atr = float(X.at[i, "軸_ATRpips"]) / 100
    c.see(c.E - atr, c.E + atr); ax.axhspan(c.E - atr, c.E + atr, color="#999", alpha=.07); ax.text(1, c.E - atr, "灰=入る値段から 1 時間足の値幅 1 本分", fontsize=7, color="#555", va="bottom")
    c.ylim(); title(c, i, f"  {k} = {X.at[i, k]}")
    side(tx, [(f"{k} の理由", X.at[i, k + "_理由"]), ("根拠と値段", "／".join(f"{n} {v}" for n, v in zip(g.at[i, "K29K30_根拠"].split("、"), g.at[i, "K29K30_根拠の値段"].split("、")))),
              ("1 時間足の値幅", f"{X.at[i, '軸_ATRpips']} pips")])


def k45(E, M, X, it, i, ax, low, tx):
    d = E["C"]["d"]; tf = it.at[i, "K45_足"]; c = Chart(ax, d, i, M, n=100, tf=tf)
    cl = pd.Series(d.arr[tf][3][:c.z]); s20 = cl.rolling(20).mean(); mac = cl.ewm(span=12, adjust=False).mean() - cl.ewm(span=26, adjust=False).mean(); sig = mac.ewm(span=9, adjust=False).mean()
    n = c.z - c.a; ax.plot(range(n), s20.values[c.a:c.z], color="#2563eb", lw=1.4); ax.text(n + .3, s20.values[-1], "20本平均", color="#2563eb", fontsize=7.5); c.ylim()
    assert abs(mac.values[-1] - float(it.at[i, "K45_MACD"])) < .002 and abs(sig.values[-1] - float(it.at[i, "K45_シグナル"])) < .002, (i, "MACD が表と違う", mac.values[-1], it.at[i, "K45_MACD"])
    h = (mac - sig).values[c.a:c.z]; low.bar(range(n), h, color=np.where(h >= 0, UP, DOWN), alpha=.5, width=.7)
    low.plot(range(n), mac.values[c.a:c.z], color="black", lw=1.1, label="MACD"); low.plot(range(n), sig.values[c.a:c.z], color="#f59e0b", lw=1.1, label="シグナル")
    low.axhline(0, color="#777", lw=.6); low.set_xlim(ax.get_xlim()); low.set_xticks([]); low.tick_params(labelsize=7); low.legend(fontsize=7, loc="upper left")
    title(c, i, f"  K45 = {X.at[i, 'K45']}  足={tf}")
    side(tx, [("K45 の理由", X.at[i, "K45_理由"]), ("使った数", f"状態={it.at[i, 'K45_状態']} RSI={it.at[i, 'K45_RSI']} MACD={it.at[i, 'K45_MACD']} シグナル={it.at[i, 'K45_シグナル']} ヒスト={it.at[i, 'K45_ヒスト']}")])


def k4950(E, M, X, it, g, w, k, i, ax, tx):
    C, d = E["C"], E["C"]["d"]; c = Chart(ax, d, i, M, n=96); scene_line(c, C, i)
    ma_tf = "M15" if "15分足" in it.at[i, "平均線_理由"] else "M5"
    cl = pd.Series(d.arr[ma_tf][3]); s20 = cl.rolling(20).mean().values; ends = d.end[ma_tf]
    ys = [s20[int(np.searchsorted(ends, d.end["M5"][j], "right")) - 1] for j in range(c.a, c.z)]
    ax.plot(range(len(ys)), ys, color="#2563eb", lw=1.3); ax.text(len(ys) + .3, ys[-1], f"20本平均({'15分' if ma_tf == 'M15' else '5分'}足)", color="#2563eb", fontsize=7.5); c.see(min(ys), max(ys))
    if k == "K50":
        c.level(float(c.r["損切り"]), "#b91c1c", "損切り " + c.r["損切り"], ls=":"); c.level(float(c.r["利確"]), "#047857", "利確 " + c.r["利確"], ls=":")
    m = re.match(r"[HM]\d+の帯 ([\d.]+)〜([\d.]+)", X.at[i, "K36_理由"])
    if m: c.band(float(m[1]), float(m[2]), "#b45309", "K36 の帯")
    c.ylim()
    t40 = g.at[i, "K40_足の時刻"]
    if t40: c.box(t40, "#1d4ed8", "反転の足(K40)", bars=3 if g.at[i, "K40_足の分足"] == "15分足" else 1, up=c.sg < 0)
    m = re.search(r"(\d{4}-\d\d-\d\dT\d\d:\d\d)\(UTC\)", w.at[i, "逆向きの足_理由"])
    if m: c.box(m[1], "#6b7280", f"入る直前の足(逆向きの足={w.at[i, '逆向きの足_新']})", up=c.sg > 0)
    m = re.search(r"(\d+)/(\d+) (\d\d:\d\d)の足が確認の足", X.at[i, "K42_理由"])
    if m:                                  # 値動き・問5 のローソク足は K40 と K42(確認足)の両方で決まる
        t = pd.Timestamp(f"{c.r['入る時刻_utc'][:4]}-{int(m[1]):02d}-{int(m[2]):02d} {m[3]}") - pd.Timedelta(hours=9)
        c.box(str(t).replace(" ", "T"), "#0e7490", "確認足(K42)", up=c.sg > 0)
    title(c, i, f"  {k} = {X.at[i, k]}")
    if k == "K49":
        why = [("K49 の理由", X.at[i, "K49_理由"].split("。型の抜け")[0]), ("ダウ(K15)", X.at[i, "K15"] + " " + X.at[i, "K15_理由"].split(" 15分")[0]),
               ("上の足(K08)", X.at[i, "K08"] + " " + X.at[i, "K08_理由"]), ("平均線", it.at[i, "平均線_新"] + " " + it.at[i, "平均線_理由"]),
               ("オシレーター(K45)", X.at[i, "K45"] + " " + X.at[i, "K45_理由"]), ("値動き(K40 と K42)", f"K40 {X.at[i, 'K40']} {X.at[i, 'K40_理由']}／K42 {X.at[i, 'K42']} {X.at[i, 'K42_理由']}")]
    else:
        why = [("K50 の理由", X.at[i, "K50_理由"].split("。型の抜け")[0]), ("問2 支え・抵抗と戻り(K43)", X.at[i, "K43"] + " " + X.at[i, "K43_理由"]),
               ("問3 上の足(K08)と入る足(K15)", f"{X.at[i, 'K08']} {X.at[i, 'K08_理由']}／K15 {X.at[i, 'K15']}"), ("問1 場面の足の流れと形", f"問1={X.at[i, '問1']}"), ("問4 平均線とボリンジャー(数えない)", it.at[i, "問4_新"] + " " + it.at[i, "問4_理由"]),
               ("問5 K36 か、ローソク足(K40・K42)", f"K36 {X.at[i, 'K36']}・K40 {X.at[i, 'K40']}・K42 {X.at[i, 'K42']} {X.at[i, 'K42_理由']}"),
               ("問6 損切り(K53)", X.at[i, "K53"] + " " + X.at[i, "K53_理由"])]
    side(tx, why)


def main(items, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    X = pd.read_csv(items, comment="#", dtype=str, keep_default_na=False).set_index("id")
    E = R.env(); M = rd("step_dw7_main"); g, w, it = rd(SW.GB), rd(SW.WK), rd(SW.K45T)
    ban = set(re.findall(r"\b(?:X\d{4}|R\d{4}|BL\d{4})\b", (H / "FINAL32.md").read_text(encoding="utf-8")))
    def pick(k, a, key=None):
        u = [i for i in X.index if X.at[i, k] == a and M.at[i, "組_合わせ"] == "主" and M.at[i, "形"] == "e2" and i not in ban and M.at[i, "損切り"]]
        if key is None: return u[:2]
        first = u[:1]; return first + [i for i in u if key(i) != key(first[0])][:1]      # 2 つ目は違う種類の場面
    todo = [("D48", "K24", ["R2581", "X3064"]), ("D15_K29", "K29", pick("K29", "○")), ("D15_K30", "K30", pick("K30", "○", lambda i: g.at[i, "K29K30_根拠"])),
            ("D15_K45", "K45", pick("K45", "○", lambda i: it.at[i, "K45_状態"])), ("D15_K49", "K49", pick("K49", "×", lambda i: X.at[i, "K49_理由"][:16])), ("D15_K50", "K50", pick("K50", "○", lambda i: M.at[i, "向き"]))]
    rows = []
    for num, (word, k, ids) in enumerate(todo, 1):
        only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
        if only and word not in only: continue
        name = out / f"FP5_{num:02d}_{word}{'_v2' if only else ''}.png"; assert not name.exists(), f"上書きしない: {name}"; assert not set(ids) & ban
        fig = plt.figure(figsize=(16, 11)); gs = fig.add_gridspec(4, 2, width_ratios=[2.7, 1], height_ratios=[3, 1, 3, 1], hspace=.55, wspace=.04)
        for row, i in enumerate(ids):
            tx = fig.add_subplot(gs[2 * row:2 * row + 2, 1])
            if k == "K45":
                k45(E, M, X, it, i, fig.add_subplot(gs[2 * row, 0]), fig.add_subplot(gs[2 * row + 1, 0]), tx)
            else:
                ax = fig.add_subplot(gs[2 * row:2 * row + 2, 0])
                if k == "K24": d48(E, M, X, i, ax, tx)
                elif k in ("K29", "K30"): k2930(E, M, X, g, k, i, ax, tx)
                else: k4950(E, M, X, it, g, w, k, i, ax, tx)
            why = X.at[i, k + "_理由"]
            rows.append(dict(picture=f"{name.parent.name}/{name.name}", id=i, 項目=k, 答え=X.at[i, k], 理由の指紋=hashlib.sha256(why.encode()).hexdigest()[:16]))
        if len(ids) < 2:
            ax = fig.add_subplot(gs[2:4, 0]); ax.axis("off"); ax.text(.5, .6, f"{k} が {X.at[ids[0], k]} の主の場面は、表にこの 1 つだけ", ha="center", fontsize=13)
        fig.subplots_adjust(left=.04, right=.995, top=.95, bottom=.04); fig.savefig(name, dpi=80); plt.close(fig); print(name.name, ids, name.stat().st_size // 1000, "KB")
    f = H / "tables/step_fp5_drawn.csv"
    old = pd.read_csv(f, dtype=str, keep_default_na=False) if f.exists() else pd.DataFrame()
    new = pd.DataFrame(rows)
    if len(old): old = old[~old.id.isin(new.id) | ~old.項目.isin(new.項目)]
    pd.concat([old, new], ignore_index=True).to_csv(f, index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else H.parents[1] / "docs/research/v7_scenes/step_fp5")
