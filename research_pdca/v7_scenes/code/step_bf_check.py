"""実験。観測専用 / READY通知不可 / 売買未使用。手順BF: 「入っている」24項目の数と、17項目を人が確かめ直す絵。
項目の決まりは変えない(v7_items ほかを読むだけ)。勝ち負けは計算しない。T より後の足は描かない・使わない。
python -B step_bf_check.py counts
python -B step_bf_check.py pics DIR 枚数/組(2か6)   (DIR の c.pkl を読むだけ)
python -B step_bf_check.py gaps                      (資料の文とのずれを今の表で数える)
python -B step_bf_check.py k06 DIR                  (K06 を抜けた時刻と返した時刻で比べる)
python -B step_bf_check.py cut DIR 何本目 本数        (30行: 時刻より後の1分足を消して作り直し、24項目が同じか)"""
import importlib.util
import sys
import textwrap
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


M = _load("v7items45bf", HERE / "code/items45.py")
S, read, np, pd, I, C, G, v6h = M.S, M.read, M.np, M.pd, M.I, M.C, M.G, M.I.v6h
ITEMS24 = "K01 K02 K03 K05 K06 K07 K08 K10 K13 K14 K15 K17 K20 K22 K25 K33 K34 K38 K39 K42 K44 K45 K54 K56".split()
GROUPS = dict(A="K07 K08 K13 K14 K15".split(), B="K17 K20 K22 K25 K33 K34 K38".split(), C="K01 K03 K05 K06 K42".split())
GNAME = dict(A="流れと波", B="線と型", C="指標・発言・急落・足")
SEED = 20270101
OUT = ROOT / "docs/research/v7_scenes/step_bf"
NAMES = M.NAMES
HEAD = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順BF。勝ち負けは計算していない。\n"


def table(suffix):
    import gzip
    p = HERE / f"tables/items45_{suffix}.csv.gz"; skip = 0
    with gzip.open(p, "rt") as f:
        while f.readline().startswith("#"): skip += 1
    return pd.read_csv(p, skiprows=skip, dtype=str, keep_default_na=False)


def both():
    T = pd.concat([table("halfyear").assign(src="halfyear"), table("2y_extra").assign(src="2y_extra")], ignore_index=True)
    assert T.time_utc.max() < "2024-02-01"
    return T


def counts():
    rows = []
    for k in ITEMS24:
        o = dict(item=k, name=NAMES.get(k, k))
        for s, head in (("halfyear", "半年"), ("2y_extra", "追加2年")):
            v = table(s)[k]
            fixed = len(v) if k in M.FIXED else 0
            for a in ("○", "×", "まだ", "分からない", "対象外", "付けられない"): o[f"{head}_{a}"] = 0 if fixed else int((v == a).sum())
            o[f"{head}_置いただけ"] = fixed
            assert sum(o[f"{head}_{a}"] for a in ("○", "×", "まだ", "分からない", "対象外", "付けられない", "置いただけ")) == len(v)
        rows.append(o)
    out = HERE / "tables/step_bf_counts.csv"; out.write_text(HEAD); pd.DataFrame(rows).to_csv(out, mode="a", index=False)
    print(pd.DataFrame(rows).drop(columns="name").to_string(index=False))


# ---------------- 場面を選ぶ(勝ち負けもこの後の値段も見ない) ----------------
def select(T, per):
    rng = np.random.default_rng(SEED); order = rng.permutation(len(T)); times = T.time_utc.values.astype("datetime64[ns]")
    used, out = [], []
    for g, ks in GROUPS.items():
        need = {}
        for k in ks:
            for a, n in T[k].value_counts().items():
                if a != "対象外": need[(k, a)] = min(2, int(n))
        V = {key: (T[key[0]].values == key[1])[order] for key in need}
        picked = []
        for _ in range(6):
            score = sum((V[key].astype(int) for key, n in need.items() if n > 0), np.zeros(len(T), int))
            ok = np.ones(len(T), bool)
            for t in used: ok &= np.abs(times[order] - t) >= np.timedelta64(24, "h")
            score = np.where(ok, score, -1); j = int(np.argmax(score)); i = int(order[j])
            used.append(times[i]); picked.append(i)
            for k in ks:
                if (k, T[k].iat[i]) in need: need[(k, T[k].iat[i])] -= 1
        left = {f"{k}{a}": n for (k, a), n in need.items() if n > 0}
        if left: print("組", g, "足りない", left)
        out += [(g, n + 1, i) for n, i in enumerate(picked[:per])]
    return out


# ---------------- 1場面の読み(items45.one と同じ作り) ----------------
def context(d, r):
    Q = context.targets[r.src]
    g = Q[(r.time_utc, r.side)]
    t, side = r.time_utc, r.side
    T = np.datetime64(t, "ns"); sg = 1 if side == "買い" else -1; R = read.read_data(d, T)
    order = M.ranked(d, T, g, sg, M.RANK)
    now_row, now_e = M.slant_entry(R, order, sg)
    base_row = now_row if now_e is not None else M.ranked(d, T, g, sg, {"2": 0, "3": 0, "4": 1, "1": 2})[0]
    tf = base_row.tf if base_row.tf in ("M15", "M5") else "M15"
    x = dict(R=R, d=d, tf=tf, sg=sg); rep = order[0]
    e, word, line_tf = M.row_line(d, T, rep, sg)
    xl = dict(R=R, d=d, tf=line_tf, sg=sg, given=(e, word), flat=None if rep.type == "1" else M.CLS[rep.type])
    return dict(t=t, T=T, sg=sg, R=R, tf=tf, x=x, rep=rep, e=e, word=word, line_tf=line_tf, xl=xl, g=g, brk=rep.time_utc,
                got=M.one(d, t, side, g))


def targets_all():
    context.targets = {s: {(t, side): g for t, side, g in M.targets(s)} for s in ("halfyear", "2y_extra")}


def jst(t, fmt="%m/%d %H:%M"):
    return format(pd.Timestamp(t) + pd.Timedelta("9h"), fmt) if str(t) else "まだ"


# ---------------- 絵の部品 ----------------
def setup():
    global P, plt, dr, Image
    P = _load("v7picsbf", HERE.parent / "v7_reading/code/pics.py"); plt, dr = P.plt, P.dr
    from PIL import Image as Im
    Image = Im


def panel(fig, rect, d, tf, T, bars, title):
    n = d.n_at(tf, T); p = P.Panel(fig, rect, d, tf, T, n - bars)
    t = list(range(0, p.n - p.a, max(1, (p.n - p.a) // 4))); p.ax.set_xticks(t)
    p.ax.set_xticklabels([jst(d.end[tf][p.a + i], "%y/%m/%d" if tf in ("W", "D") else "%m/%d %H:%M") for i in t], fontsize=9)
    p.ax.tick_params(axis="y", labelsize=9); p.ax.set_title(title, fontsize=11, loc="left")
    return p


def point(p, i, px, text, color, up, marker="o", ms=8, dx=0, dy=7):
    j = int(i) - p.a; lo, hi = p.ax.get_ylim()
    if j < 0:
        p.ax.text(0, hi if up else lo, f"{text}(枠の左外)", color=color, fontsize=8, va="top" if up else "bottom"); return
    p.ax.plot(j, px, marker, ms=ms, mfc="none", mec=color, mew=1.8)
    p.ax.annotate(text, (j, px), textcoords="offset points", xytext=(dx, dy if up else -dy), ha="center", va="bottom" if up else "top", fontsize=8.5, color=color,
                  bbox=dict(fc="white", ec="none", alpha=.7, pad=.3), annotation_clip=True)


def level(p, px, text, color, ls="-", lw=1.2, frac=.01):
    lo, hi = p.ax.get_ylim()
    if not lo <= px <= hi:
        p.ax.text(frac, .97 if px > hi else .03, f"{text}(枠の{'上' if px > hi else '下'}の外)", transform=p.ax.transAxes, color=color, fontsize=9, va="top" if px > hi else "bottom"); return
    p.ax.axhline(px, color=color, ls=ls, lw=lw)
    p.ax.text(frac, px, text, transform=p.ax.get_yaxis_transform(), color=color, fontsize=9, va="bottom", bbox=dict(fc="white", ec="none", alpha=.7, pad=.3))


def blocks(fig, x0, items, width=46, fs=10.2):
    """右の文。items=[(見出し, 答え, 行のリスト)]"""
    y = .945; ac = {"○": "#1b7f3b", "×": "#c62828", "まだ": "#b26a00", "分からない": "#6a1b9a", "対象外": "#757575"}
    lh = fs * 1.38 / 72 / fig.get_size_inches()[1]
    for head, ans, lines in items:
        fig.text(x0, y, f"{head}  答え: {ans}", fontsize=fs + 2, color=ac.get(ans, "black"), va="top", weight="bold"); y -= lh * 1.45
        for line in lines:
            for part in textwrap.wrap(line, width, drop_whitespace=False) or [""]:
                fig.text(x0, y, part, fontsize=fs, va="top"); y -= lh
        y -= lh * .7
    return y


def finish(fig, name):
    out = OUT / name; fig.savefig(out, dpi=75); plt.close(fig)
    dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(out.name, out.stat().st_size, flush=True)
    assert out.stat().st_size <= 300_000


def new_fig(c, r, g, no):
    fig = plt.figure(figsize=(22, 13))
    fig.text(.006, .985, f"実験・観測専用・入ってよいではない   BF-{g}{no}  {r.id}  {jst(r.time_utc, '%Y-%m-%d %H:%M')}(日本時間)に「戻って返した」 {r.side}   組{g}: {GNAME[g]}"
                         f"   どの絵も、この時刻までに閉じた足だけ(横軸は日本時間)", fontsize=14, va="top")
    return fig


def answers(c, r, k):
    a, why = c["got"]["A"][k]; assert a == getattr(r, k), (r.id, k, a, getattr(r, k))        # 表と同じ答えか
    return a, why


# ---------------- 組A: 流れと波 ----------------
def swings2(p, d, tf, n):
    o = []
    for up, idx, nm, col in ((True, 1, "山", "#1565c0"), (False, 2, "谷", "#ad1457")):
        q = I.confirmed(d, tf, up, n)[-2:]
        for k, j in enumerate(q):
            px = float(d.arr[tf][idx][j]); point(p, j, px, f"{nm}{'前' if k == 0 and len(q) == 2 else '後'} {px:.3f}", col, up, "v" if up else "^")
        o.append((nm, [float(d.arr[tf][idx][j]) for j in q]))
        if len(q) == 2 and all(j >= p.a for j in q): p.ax.plot([j - p.a for j in q], [d.arr[tf][idx][j] for j in q], color=col, lw=.9, ls=":")
    return o


def pic_a(d, c, r, g, no):
    R, sg, tf, T = c["R"], c["sg"], c["tf"], c["T"]; fig = new_fig(c, r, g, no)
    bars = dict(W=70, D=90, H4=110, H1=130, M15=130, M5=150)
    for k, t in enumerate(read.TFS):
        col, row = k % 2, k // 2
        flow = I.ARROW[R["view"][t]]; shape = I.shape_word(R, t)
        use = "".join(s for s, on in (("[K07]", t in ("W", "D", "H4", "H1")), ("[K08]", t in ("D", "H4")), ("[K15 入る足]", t == tf), ("[K14 5分]", t == "M5"), ("[K13]", True)) if on)
        p = panel(fig, [.035 + .315 * col, .665 - .31 * row, .27, .265], d, t, T, bars[t], f"{I.TFJ[t]}  流れ={flow}  形={shape[:3]}  {use}")
        n = d.n_at(t, T); swings2(p, d, t, n)
        V = read.view_series(d, t, read.h4_held(d) if t == "H4" else read.flow_series(d, t))[0][:n]
        diff = np.flatnonzero(V != V[-1])
        if len(diff) and diff[-1] + 1 >= p.a:
            i = diff[-1] + 1; p.ax.axvline(i - p.a, color="#6d4c41", lw=.8, ls="--")
            p.ax.text(i - p.a, .02, f"計算の流れが{I.ARROW[int(V[-1])]}になった足", transform=p.ax.get_xaxis_transform(), fontsize=8, color="#6d4c41")
        if b := R["shape_broken"][t]: level(p, b["px"], f"形が崩れた: {b['px']:.3f} を終値で{'割った' if b['dir'] > 0 else '超えた'} {jst(b['t'])}", "#c62828", "--")
        if t == "M5":
            q = R["pull_low" if sg > 0 else "rally_high"]; nm = "押し安値" if sg > 0 else "戻り高値"
            if q["found"]:
                level(p, q["px"], f"K14 {nm} {q['px']:.3f}", "#e65100", "-", 1.6, .35)
                j = int(np.searchsorted(d.end["M5"], np.datetime64(q["t"], "ns"), "left")); point(p, j, q["px"], f"K14の{nm}を付けた足", "#e65100", sg < 0, "D")
                br = I.k14_break(c["x"])
                if br: point(p, int(np.searchsorted(d.end["M5"], np.datetime64(br[0], "ns"), "left")), br[1], "終値で割った/超えた足", "#c62828", sg < 0, "X", 10)
    names = dict(K07="週・日・4時間・1時間の向きを全部出したか", K08="上の足に逆らわないか", K13="ダウの形を足ごとに分類", K14="押し安値/戻り高値が終値で割れていないか", K15="入る足の流れ=入る向き")
    V, Sh = R["view"], R["shape"]
    extra = dict(K07=[f"元の数字: 流れ 週{I.ARROW[V['W']]} 日{I.ARROW[V['D']]} 4h{I.ARROW[V['H4']]} 1h{I.ARROW[V['H1']]}"],
                 K08=[f"元の数字: 入る向き={r.side} / 日足 流れ{I.ARROW[V['D']]}・形{I.SHAPE[Sh['D']]} / 4時間 流れ{I.ARROW[V['H4']]}・形{I.SHAPE[Sh['H4']]}"],
                 K13=[], K14=[], K15=[f"元の数字: 入る足={I.TFJ[tf]} 流れ{I.ARROW[V[tf]]}・形(山谷){I.SHAPE[Sh[tf]]}"])
    items = []
    for k in GROUPS["A"]:
        a, why = answers(c, r, k)
        items.append((f"{k} {names[k]}", a, extra[k] + [why]))
    blocks(fig, .66, items, 42)
    finish(fig, f"{g}{no}_{r.id}.png")


# ---------------- 組B: 線と型 ----------------
def seg(p, ln, a, z, **kw):
    xs = np.arange(max(int(a), p.a), int(z) + 1)
    if len(xs): p.ax.plot(xs - p.a, v6h.at(ln, xs), **kw)


def pic_b(d, c, r, g, no):
    R, sg, tf, T, e, lt = c["R"], c["sg"], c["tf"], c["T"], c["e"], c["line_tf"]; rep = c["rep"]; fig = new_fig(c, r, g, no)
    slant = rep.type == "1"; up = sg > 0
    n = d.n_at(lt, T); a0 = int(e["ln"][0]) if slant else n - 150
    born = e["born"]; N = e.get("N", 0)
    bars = max(150, n - a0 + 15, n - born + N + 5 if slant and N else 0); bars = min(bars, 300)
    p = panel(fig, [.035, .525, .60, .40], d, lt, T, bars, f"{I.TFJ[lt]}  場面の線({M.CLS[rep.type]}の線)  [K17 K20 K22 はこの線] 買い=上の線(山)、売り=下の線(谷)")
    o, h, l, cl = d.arr[lt]; px = h if up else l
    lo_, hi_ = p.ax.get_ylim(); p.ax.set_ylim(lo_ - .06 * (hi_ - lo_), hi_ + .14 * (hi_ - lo_))
    if slant:
        ln = e["ln"]; a, b, touches = int(ln[0]), int(ln[2]), list(ln[4])
        seg(p, ln, a, n, color="#6a1b9a", lw=2)
        for i, nm in ((a, "端1"), (b, "端2")): point(p, i, float(px[i]), f"{nm} {float(px[i]):.3f}", "#6a1b9a", up)
        for k, i in enumerate(touches, 1): point(p, i, float(px[i]), f"触{k}", "#6a1b9a", up, "s", 7)
        if N:
            s, L = I.owner_lines(d, lt, up, born, N, pairs=True)
            if born - N >= p.a: p.ax.axvline(born - N - p.a, color="gray", lw=.9, ls="--"); p.ax.text(born - N - p.a, .02, f"窓({N}本)の始まり", transform=p.ax.get_xaxis_transform(), fontsize=9, color="gray")
            if born - 1 - p.a < p.n - p.a: p.ax.axvline(born - 1 - p.a, color="gray", lw=.9, ls=":"); p.ax.text(born - 1 - p.a, .08, "線が引けた足", transform=p.ax.get_xaxis_transform(), fontsize=9, color="gray")
            if s is not None: point(p, s, float(px[s]), "窓の一番外の山" if up else "窓の一番外の谷", "#c62828", up, "*", 16, -55, 2)
            cnt = {}
            for q in L:
                why = "触れ不足(間4本)" if q["touches"] < 2 and q["within"] >= 2 else "終値が間を割る" if q["touches"] >= 2 and q["cross"] else "後で割れた" if q["touches"] >= 2 and q["dead"] else None
                if why is None: continue
                cnt[why] = cnt.get(why, 0) + 1
                col = {"触れ不足(間4本)": "#00838f", "終値が間を割る": "#9e9e9e", "後で割れた": "#8d6e00"}[why]
                xs = np.arange(max(q["a"], p.a), born); p.ax.plot(xs - p.a, px[q["a"]] + q["slope"] * (xs - q["a"]), color=col, lw=.8, ls=":")
            p.ax.text(.01, .97, "点線=K20が『足した条件で消えた』と数えた線: " + (" / ".join(f"{k} {v}本(色{dict(zip(('触れ不足(間4本)', '終値が間を割る', '後で割れた'), ('青緑', '灰', '黄土')))[k]})" for k, v in cnt.items()) or "無し"),
                      transform=p.ax.transAxes, fontsize=10, va="top", bbox=dict(fc="white", ec="none", alpha=.8))
    else:
        level(p, float(rep.line_px), f"場面の線({M.CLS[rep.type]}) {float(rep.line_px):.3f}", "#ef6c00", "-", 2)
    j = d.n_at(lt, np.datetime64(c["brk"], "ns") - np.timedelta64(5, "m"))
    if j - p.a >= 0: p.ax.axvline(min(j, n - 1) - p.a, color="black", lw=.6, ls="-."); p.ax.text(min(j, n - 1) - p.a, .15, "抜けた時刻", transform=p.ax.get_xaxis_transform(), fontsize=9)
    n2 = d.n_at(tf, T); pat = R["pattern"][tf]; neck = R["neck"][tf]
    a1 = [int(min(pat["U"][0], pat["Dn"][0]))] if pat["name"] != "なし" else []
    a1 += [int(np.searchsorted(d.end[tf], np.datetime64(x["a_t"], "ns"), "left")) for x in neck.values() if x["name"] != "なし"]
    bars2 = min(max(110, n2 - min(a1, default=n2) + 15), 260)
    p2 = panel(fig, [.035, .055, .33, .40], d, tf, T, bars2, f"{I.TFJ[tf]}  読みの型  [K25 K33 K38]  線の型={pat['name']}")
    _, h2, l2, _ = d.arr[tf]
    if pat["name"] != "なし":
        for key, nm, col in (("U", "型の上の線", "#1565c0"), ("Dn", "型の下の線", "#ad1457")):
            ln = pat[key]; seg(p2, ln, ln[0], n2, color=col, lw=1.6)
            for i in (int(ln[0]), int(ln[2])): point(p2, i, float((h2 if key == "U" else l2)[i]), nm[2:] + "の端", col, key == "U", "o", 7)
    found = [x for x in neck.values() if x["name"] != "なし"]
    first = min((int(np.searchsorted(d.end[tf], np.datetime64(x["a_t"], "ns"), "left")) for x in found), default=n2)
    p3 = panel(fig, [.40, .055, .225, .40], d, tf, T, min(max(45, n2 - first + 12), 230), f"{I.TFJ[tf]}  首の型(大きく)  [K33 K34 K38]" + ("" if found else "  首の型は無い"))
    for key, col in (("tops", "#00838f"), ("bottoms", "#e65100")):
        x = neck[key]
        if x["name"] == "なし": continue
        top = key == "tops"; arr = h2 if top else l2
        ia, ib = (int(np.searchsorted(d.end[tf], np.datetime64(x[k], "ns"), "left")) for k in ("a_t", "b_t"))
        nm = "山" if top else "底"
        point(p3, ia, x["a_px"], f"{nm}1 {x['a_px']:.3f}", col, top, "v" if top else "^", 10, -14, 8); point(p3, ib, x["b_px"], f"{nm}2 {x['b_px']:.3f}", col, top, "v" if top else "^", 10, 14, 18)
        if "三尊" in x["name"]:
            hi = ia + int(np.argmax(arr[ia + 1:ib]) if top else np.argmin(arr[ia + 1:ib])) + 1; point(p3, hi, float(arr[hi]), "真ん中", col, top)
        xs = [max(ia, p3.a) - p3.a, n2 - p3.a]; p3.ax.plot(xs, [x["neck_px"]] * 2, color=col, lw=1.5, ls="-.")
        level_text = f"{nm}の首 {x['neck_px']:.3f} {x['name']}・{x['kind']}"
        p3.ax.text(.02, x["neck_px"], level_text, transform=p3.ax.get_yaxis_transform(), fontsize=8.5, color=col, va="bottom" if not top else "top", bbox=dict(fc="white", ec="none", alpha=.75, pad=.3))
    names = dict(K17="斜めの線が所有者の引き方(一番外から/20本以上/間に2回)", K20="足した条件で要る線が消えていないか", K22="斜めの線を使っているか", K25="狭まる型の中ではないか",
                 K33="下の足の反転の型(首を終値で抜けた)", K34="二つの山(底)の高さがそろう(0.5ATR以内)", K38="どの型か認識した")
    A = I.scene_atr(c["x"])
    extra = dict(K34=[f"元の数字: {I.TFJ[tf]}足ATR={100 * A:.1f}pips(0.5倍={50 * A:.1f}pips)"],
                 K38=[f"元の数字: 線の型={pat['name']} / 首 山側={neck['tops']['name']} 底側={neck['bottoms']['name']}"])
    items = []
    for k in GROUPS["B"]:
        a, why = answers(c, r, k)
        items.append((f"{k} {names[k]}", a, extra.get(k, []) + [why]))
    blocks(fig, .645, items, 50, 9.6)
    finish(fig, f"{g}{no}_{r.id}.png")


# ---------------- 組C: 指標・発言・急落・足 ----------------
def moves(d, T):
    """upper_fix sharp_move と同じ(直近24時間の1時間足)。-> (始めの足, 下げ(幅, 高値の足, 安値の足), 上げ(幅, 安値の足, 高値の足))"""
    n = d.n_at("H1", T); _, h, l, _ = d.arr["H1"]; end = d.end["H1"]
    last = end[n - 1]; a = int(np.searchsorted(end, last - np.timedelta64(24, "h"), "right"))
    def move(up):
        best = (0., None, None)
        for j in range(a, n):
            s = (l if up else h)[a:j + 1]; i = a + int(np.argmin(s) if up else np.argmax(s))
            v = float(h[j] - l[i]) if up else float(h[i] - l[j])
            if v > best[0]: best = (v, i, j)
        return best
    return a, move(False), move(True)


def pic_c(d, c, r, g, no):
    R, sg, T = c["R"], c["sg"], c["T"]; fig = new_fig(c, r, g, no); ev = M.data()["events"]
    p = panel(fig, [.035, .525, .60, .40], d, "H1", T, 96, "1時間足  [K06] 薄い灰=直近24時間(急落・急騰を見る範囲)")
    a, fall, rise = moves(d, T); n = d.n_at("H1", T)
    p.ax.axvspan(a - p.a - .5, n - p.a - .5, color="gray", alpha=.1)
    _, h, l, _ = d.arr["H1"]
    for (v, i, j), nm, col, up0, up1 in ((fall, "下げ", "#c62828", True, False), (rise, "上げ", "#1565c0", False, True)):
        if i is None: continue
        y0, y1 = (h[i], l[j]) if nm == "下げ" else (l[i], h[j])
        p.ax.plot([i - p.a, j - p.a], [y0, y1], color=col, lw=1.5, ls="--"); point(p, j, float(y1), f"一番大きい{nm} {100 * v:.0f}pips", col, up1)
    level(p, 158.0, "K05 158円", "#6a1b9a", ":")
    p2 = panel(fig, [.035, .055, .60, .40], d, "M5", T, 48, "5分足  [K42] 黒い枠=今閉じた足。[K03] 縦の線=指標の予定(予定の時刻は前から分かる。値段は描かない)")
    o, h5, l5, c5 = d.arr["M5"]; i = d.n_at("M5", T) - 1; j = i - p2.a
    atr5 = float(d.X["atr"]["M5"][i]); body = float(c5[i] - o[i])
    p2.ax.add_patch(plt.Rectangle((j - .8, l5[i]), 1.6, h5[i] - l5[i], fill=False, ec="black", lw=1.5))
    p2.ax.text(.01, .97, f"今の足(黒い枠) 実体{100 * body:+.1f}pips / 5分ATR {100 * atr5:.1f}pips → {abs(body) / atr5:.2f}倍", transform=p2.ax.transAxes, fontsize=10.5, va="top", bbox=dict(fc="white", ec="black", alpha=.85))
    lo, hi = p2.ax.get_ylim(); p2.ax.set_ylim(lo, hi + .18 * (hi - lo))
    t0 = pd.Timestamp(d.end["M5"][i]); p2.ax.set_xlim(-2, j + 26)
    p2.ax.axvline(j + .5, color="gray", lw=.8, ls=":")
    near = ev[(ev.utc >= t0 - pd.Timedelta("150min")) & (ev.utc <= t0 + pd.Timedelta("125min")) & (ev.group != "ism")]
    for k, (u, typ, grp) in enumerate(near[["utc", "type", "group"]].itertuples(index=False)):
        x = j + (u - t0).total_seconds() / 300; col = "#c62828" if grp == "named_in_K02" else "#757575"
        p2.ax.axvline(x, color=col, lw=1.4); p2.ax.text(x, .85 - .07 * (k % 5), f"{typ} {jst(u, '%H:%M')}", transform=p2.ax.get_xaxis_transform(), fontsize=9, color=col, rotation=0)
    p2.ax.text(.99, .02, "縦の赤=K03の答えに使う指標 / 灰=記録だけ。±60分が答えの範囲", transform=p2.ax.transAxes, fontsize=9, ha="right")
    names = dict(K01="大きい向き(金利ほか)を記録", K03="前後60分に強い指標がない", K05="口先介入の言葉・介入帯(円売りの買い)", K06="急落・急騰の逆張りをしない", K42="今の足の実体がATR1倍以上で向きが合う")
    row = c["g"].iloc[0]
    now = S.crisis(context.c, T, sg)
    extra = dict(K06=[f"元の数字(抜けた時刻{jst(row.time_utc)}の物=答え): 状態={row.K06_state} 下げ{row.K06_fall_pips}pips(ATRの{row.K06_fall_atr}倍) 上げ{row.K06_rise_pips}pips({row.K06_rise_atr}倍) 基準3倍",
                      f"参考(返した時刻の計算=絵の点線): 状態={now['K06_state']} 下げ{now['K06_fall_pips']}pips({now['K06_fall_atr']}倍) 上げ{now['K06_rise_pips']}pips({now['K06_rise_atr']}倍)"],
                 K05=[f"元の数字: 今の終値 {R['close_px']:.3f} 158円まで{100 * (158 - R['close_px']):.0f}pips"],
                 K42=[f"元の数字: 始{o[i]:.3f} 高{h5[i]:.3f} 安{l5[i]:.3f} 終{c5[i]:.3f}"])
    items = []
    for k in GROUPS["C"]:
        a_, why = answers(c, r, k)
        if k == "K01": why = why.split("。集めていない")[0]
        items.append((f"{k} {names[k]}", a_, extra.get(k, []) + (why.split(" / ") if k == "K01" else [why])))
    blocks(fig, .645, items, 50, 9.8)
    finish(fig, f"{g}{no}_{r.id}.png")


def load(folder):
    _, c = S.load(folder); context.c = c
    return read.prep(c)


def pics(folder, per):
    setup(); OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"): f.unlink()
    T = both(); sel = select(T, per); d = load(folder); targets_all(); rows = []
    for g, no, i in sel:
        r = T.iloc[i]; r = type("R", (), r.to_dict())(); c = context(d, r)
        dict(A=pic_a, B=pic_b, C=pic_c)[g](d, c, r, g, no)
        rows.append(dict(pic=f"{g}{no}", file=f"{g}{no}_{r.id}.png", id=r.id, src=r.src, time_utc=r.time_utc, time_jst=r.time_jst, side=r.side, **{k: getattr(r, k) for k in GROUPS[g]}))
    K = pd.DataFrame(rows); out = HERE / "tables/step_bf_key.csv"; out.write_text(HEAD); K.to_csv(out, mode="a", index=False)
    ts = np.sort(K.time_utc.values.astype("datetime64[ns]")); print("一番近い2枚の間(時間)", np.diff(ts).min() / np.timedelta64(1, "h"))
    for gg, ks in GROUPS.items():
        q = K[K.pic.str[0] == gg]
        print(gg, {k: q[k].value_counts().to_dict() for k in ks})


def k06(folder):
    d = load(folder); T = both(); targets_all(); rows = []; start = time.time()
    memo = {}
    for r in T.itertuples():
        t = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1
        if (t, sg) not in memo: memo[(t, sg)] = S.crisis(context.c, t, sg)
        s = memo[(t, sg)]["K06_state"]; ans = "×" if (s == "急落" and sg > 0) or (s == "急騰" and sg < 0) else "○"
        rows.append((r.src, r.id, r.K06, ans))
    q = pd.DataFrame(rows, columns=["src", "id", "table", "at_back"])
    print(pd.crosstab([q.src, q.table], q.at_back)); print("違う行の例", q[q.table != q.at_back].id.head(5).tolist(), f"{time.time() - start:.0f}秒")


def gaps():
    """資料の文とコードのずれを、今の表の行で数える(答えは変えない)。"""
    import re
    T = both(); L = {s: pd.read_csv(HERE / f"tables/scene_lines_{s}.csv", comment="#", low_memory=False) for s in ("halfyear", "2y_extra")}
    num = lambda q: dict(q.src.value_counts())
    w = T.K08_why.str.extract(r"日足 流れ(上|下|様子見)・形(上|下|レンジ|崩れた).*?4時間 流れ(上|下|様子見)・形(上|下|レンジ|崩れた)")
    opp = np.where(T.side == "買い", "下", "上")
    ag = (w[0] == opp) | (w[1] == opp) | (w[2] == opp) | (w[3] == opp)
    print("K08 ○ なのに日足か4時間の流れか形が逆", num(T[(T.K08 == "○") & ag]), "うち日足の流れが逆", num(T[(T.K08 == "○") & (w[0] == opp)]))
    print("K08 ○ で日足も4時間も様子見", num(T[(T.K08 == "○") & (w[0] == "様子見") & (w[2] == "様子見")]))
    for tf, jp in (("M15", "15分"), ("M5", "5分")):
        sh = T.K13_why.str.extract(rf"(?<![0-9]){jp}=(上|下|レンジ|崩れた)")[0]; q = T[(T.tf == tf) & (T.K15 == "○")]
        print(f"K15 ○({jp})の形(山谷)", sh[q.index].value_counts().to_dict())
        print(f"K15 ○({jp})で形が入る向きと逆", num(q[sh[q.index] == np.where(q.side == "買い", "下", "上")]))
    v = T.K07_why.str.contains("様子見"); print("K07 ○ で様子見の足がある", num(T[v]))
    print("K06 急騰の売りで×", num(T[(T.K06 == "×") & (T.side == "売り")]), "急落の買いで×", num(T[(T.K06 == "×") & (T.side == "買い")]))
    for s, l in L.items():
        g = l[l.after_outcome == "戻って返した"].groupby(["after_back_t", "side"]).first()
        tie = (g.K06_state != "なし") & (g.K06_fall_pips == g.K06_rise_pips)
        print(s, "K06 下げ幅=上げ幅(1本の足)で急落扱い", int(tie.sum()), g[tie].K06_state.value_counts().to_dict())
    for k in ("K17",):
        q = T[T[k] == "×"]
        print("K17 × の内訳: 始まりが一番外でない", int(q.K17_why.str.contains(r"一番外=×").sum()), "うち一番外は線の終わり側", int(q.K17_why.str.contains("終わり側").sum()),
              "両端×", int(q.K17_why.str.contains(r"本=×").sum()), "触れ×", int(q.K17_why.str.contains(r"回=×").sum()), "全×", len(q))
    q = T[T.K25 == "○"]; st = q.K25_why.str.extract(r"上の線=([^ ]+) 下の線=([^ ]+) ")
    out = lambda c: ~c.isin(["抜けていない", "抜け失敗"])
    wrong = np.where(q.side == "買い", ~out(st[0]), ~out(st[1]))
    print("K25 ○ のうち、入る向きの線は抜けていない(逆の線だけ抜けた)", int(wrong.sum()), "/", len(q))
    q = T[(T.K33 == "○")]; print("K33 ○ の型", q.K33_why.str.extract(r"^(二つの山|二つの底|三尊|逆三尊)")[0].value_counts().to_dict())
    q = T[T.K34 == "○"]; r = q.K34_why.str.extract(r"の([0-9.]+)倍")[0].astype(float); print("K34 ○ 差/ATR 最大", r.max())
    q = T[T.K42 == "○"]; print("K42 ○ 実体2ATR以上", int(q.K42_why.str.contains("強い足").sum()), "/", len(q))
    for s in ("halfyear", "2y_extra"):
        q = T[(T.src == s)]; print(s, "K05 買い", q[q.side == "買い"].K05.value_counts().to_dict(), "売り", q[q.side == "売り"].K05.value_counts().to_dict())
    print("K03 ○ で記録だけの指標が60分以内", num(T[(T.K03 == "○") & T.K03_why.str.contains("記録だけ")]))
    print("K01 ○ の理由に『入る向きに逆』が2つ以上", num(T[(T.K01 == "○") & (T.K01_why.str.count("入る向きに逆") >= 2)]))
    print("K14 ○×: 価格", num(T[T.K14 == "×"]))


def cut(folder, k, n):
    d0 = None; T = both(); targets_all(); m1, _ = S.load(folder); bad = 0
    idx = [int((j + .5) * len(T) / 30) for j in range(30)][k::n]
    start = time.time()
    for i in idx:
        r = T.iloc[i]; t = pd.Timestamp(r.time_utc)
        c2 = read.v5.C(m1[m1.t < t].reset_index(drop=True), t)
        got = M.one(read.prep(c2), r.time_utc, r.side, context.targets[r.src][(r.time_utc, r.side)])
        diff = [(x, r[x], got["A"][x][0]) for x in ITEMS24 if got["A"][x][0] != r[x]]
        bad += bool(diff); print("cut", r.id, r.time_utc, r.side, "違い" if diff else "同じ", diff, flush=True)
        if time.time() - start > 540: break
    print(f"part{k} 違う行 {bad} / {len(idx)}", flush=True)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "counts": counts()
    elif mode == "gaps": gaps()
    elif mode == "pics": pics(sys.argv[2], int(sys.argv[3]))
    elif mode == "k06": k06(sys.argv[2])
    else: cut(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
