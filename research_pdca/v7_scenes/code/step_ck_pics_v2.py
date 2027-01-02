"""実験。観測専用 / 売買未使用。手順CK: 無作為の6行の絵。入る時刻より後の足は描かない(結果を描かない)。
python -B step_ck_pics_v2.py(描き直し。出る名前は _v3。抜けた線・抜けた足・戻った足つき。_v2 の名前)"""
import importlib.util
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager as fm, pyplot as plt
HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from picture_gate import entry_label, headline
sp = importlib.util.spec_from_file_location("br", HERE / "code/step_br_check.py"); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
np, pd = R.np, R.pd
SEED = 20270117
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_ck"; OUT.mkdir(parents=True, exist_ok=True)
F = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"; fm.fontManager.addfont(F); plt.rcParams["font.family"] = fm.FontProperties(fname=F).get_name()
rd = lambda f: pd.read_csv(HERE / "tables" / f, comment="#", dtype=str, keep_default_na=False)
X = rd("step_ck_items.csv.gz").set_index("id"); cy = rd("step_cy_trades.csv.gz").set_index("id"); why = rd("step_ck_reasons.csv.gz").set_index(["id", "item"]).numbers.to_dict()
sc = pd.concat([rd(f"items45_{p}.csv.gz")[["id", "time_utc"]] for p in ("halfyear", "2y_extra")] + [rd("step_bm3_items_tri.csv.gz")[["id", "time_utc"]]]).set_index("id").time_utc
ban = set(__import__("re").findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l)))
assert len(ban) == 20
cand = [i for i in X.index if i not in ban]
pick = [cand[j] for j in np.random.RandomState(SEED).choice(len(cand), 6, replace=False)]
m = R.minutes()
BS = rd("step_bs_line.csv.gz").set_index("id"); K24 = rd("step_cz_k24t.csv.gz").set_index("id")
TFW = dict(M5=("5min", "5分足"), M15=("15min", "15分足"))


def candles(a, b):
    for x, q in enumerate(b.itertuples()):
        col = "#c0392b" if q.c >= q.o else "#1f618d"
        a.vlines(x, q.l, q.h, color=col, lw=.9); a.add_patch(plt.Rectangle((x - .32, min(q.o, q.c)), .64, max(abs(q.c - q.o), .002), color=col))


def agg(mm, w):
    return mm.groupby(mm.t.dt.floor(w)).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))


for n, i in enumerate(pick, 1):
    r = X.loc[i]; T = pd.Timestamp(r["入る時刻_utc"][:16]); S = pd.Timestamp(sc[i][:16]); sg = 1 if cy.at[i, "向き"] == "買い" else -1
    e, s, t = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
    L, K = BS.loc[i], K24.loc[i]
    bt = pd.Timestamp(L.break_t); p0, p1 = float(L.line_px_break), float(L.line_at_entry); w, tfj = TFW[L.line_tf]; W = pd.Timedelta(w)
    st = pd.Timestamp(K.sign2_t) if K.sign2_t else None
    mm = m[(m.t < T) & (m.t >= min(bt, T) - pd.Timedelta("7D"))]
    b1 = agg(mm, w); k0 = int(b1.index.searchsorted(bt.floor(w))); b1 = b1.iloc[max(0, min(k0 - 40, len(b1) - 100)):]
    b2 = agg(mm, "5min").tail(60)
    fig = plt.figure(figsize=(18, 13), dpi=80); gs = fig.add_gridspec(2, 2, height_ratios=[1.6, 1], left=.04, right=.91, top=.87, bottom=.02, wspace=.22, hspace=.12)
    for k, (b, name, step) in enumerate(((b1, f"{tfj}(線の足)", W), (b2, "5分足(入る前 60 本)", pd.Timedelta("5min")))):
        a = fig.add_subplot(gs[0, k]); candles(a, b)
        tl = b.index + step                                    # 足の終わり
        def pos(tm):                                           # tm = 5分足の終わりの時刻(break_t・sign2_t)。目盛り(足の始まり)に直して当てる
            t0 = tm - pd.Timedelta("5min"); j = int(b.index.searchsorted(t0.floor(step), "right")) - 1
            five = m[(m.t >= t0) & (m.t < tm)]
            assert t0 == t0.floor("5min") and len(five) and b.index[j] <= t0 and b.index[j] + step >= tm, (i, tm, b.index[j])
            if step == pd.Timedelta("5min"): assert b.index[j] + step == tm, (i, tm, b.index[j])
            return j
        # 抜けた線: 抜けた足の値段と、入る時の線の値段を通る直線(足の本数で傾きを出す)
        xb, xe = pos(bt) if bt >= b.index[0] else 0, len(b) - 1
        sl = (p1 - p0) / max(1, xe - pos(bt)) if bt >= b.index[0] and p1 != p0 else 0.0
        a.plot([0, xe + 1], [p1 - sl * (xe + 1), p1 + sl], color="#8e44ad", lw=2)
        marks = []
        if bt >= b.index[0]: marks.append((pos(bt), "抜けた足", "#8e44ad"))
        if st is not None and st >= b.index[0]: marks.append((pos(st), "戻った足(K24)", "#e67e22"))
        for j, (x, lab, col) in enumerate(marks):
            a.axvspan(x - .5, x + .5, color=col, alpha=.18, lw=0)
            a.annotate(lab, (x, 1.0), xycoords=("data", "axes fraction"), xytext=(x, 1.035 + .04 * j), textcoords=("data", "axes fraction"),
                       ha="center", color=col, fontsize=12, arrowprops=dict(arrowstyle="-", color=col, lw=.8), annotation_clip=False)
        # 値段の字は右の外。重なる時は上下にずらす(足に重ねない)
        labs = sorted([(e, entry_label(sg, e, s, t), "#000"), (s, "損切り", "#c0392b"), (t, "利確", "#117a3d"), (p1, "線", "#8e44ad")])
        lo, hi = a.get_ylim(); gap = (hi - lo) * .04; last = None
        for px, lab, col in labs:
            if lab != "線": a.axhline(px, color=col, lw=1, ls="--")
            y = px if last is None else max(px, last + gap); last = y
            a.annotate(f"{lab} {px:.3f}", (len(b), px), xytext=(1.012, y), textcoords=("axes fraction", "data"), va="center", ha="left",
                       color=col, fontsize=11, annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=.6))
        a.set_xlim(-2, len(b) + 1); tk = range(0, len(b), max(1, len(b) // 5)); a.set_xticks(list(tk), [b.index[q].strftime("%m/%d %H:%M") for q in tk], fontsize=10)
        a.set_title(name + "。入る時刻より前だけ。UTC。目盛りは足の始まり", fontsize=12, loc="left", pad=48)
    ch = [k for k in X.columns if k.startswith("K") and len(k) == 3 and f"{k}_scene" in X.columns and r[k] != r[f"{k}_scene"]]
    ax = fig.add_subplot(gs[1, :]); ax.axis("off")
    head = (f"抜けた線: {L.line_name}({L.line_tf})。抜けの足(表の break_t) {bt:%m/%d %H:%M}。戻った足(K24_sign2) " + (f"{st:%m/%d %H:%M}" if st is not None else "無し")
            + f"。入る {T:%H:%M}。K24={r['K24']} K36={r['K36']} K57={r['K57']} K48={r['K48']}")
    lines = [head, f"答えが変わった項目 {len(ch)} 個(前の表 → 今):"]
    items = [textwrap.shorten(f"{k}: {r[k + '_scene']} → {r[k]}  {why.get((i, k), '')}", 88, placeholder="…") for k in ch[:24]]
    ax.text(0, 1, "\n".join(lines), va="top", fontsize=12.5, linespacing=1.6)
    half = (len(items) + 1) // 2
    for c, part in enumerate((items[:half], items[half:])): ax.text(c * .52, .84, "\n".join(part), va="top", fontsize=10.5, linespacing=1.6)
    fig.suptitle(f"{headline(sg, e, s, t)}\n{n}/6  {i}  {cy.at[i, '向き']}  形={r['形']}  {r['数える組']}  入る {T:%Y-%m-%d %H:%M}(場面 {S:%H:%M})", fontsize=15, color="#000" if "合格" in headline(sg, e, s, t) else "#c0392b")
    p = OUT / f"ck_{n}_{i}_v4.png"; assert not p.exists(), p
    fig.savefig(p); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(128).save(p)
    print(p, p.stat().st_size, i, r["形"], len(ch))
