"""実験。観測専用 / 売買未使用。手順CK: 無作為の6行の絵。入る時刻より後の足は描かない(結果を描かない)。
python -B step_ck_pics.py"""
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
for n, i in enumerate(pick, 1):
    r = X.loc[i]; T = pd.Timestamp(r["入る時刻_utc"][:16]); S = pd.Timestamp(sc[i][:16]); sg = 1 if cy.at[i, "向き"] == "買い" else -1
    e, s, t = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
    mm = m[(m.t < T) & (m.t >= T - pd.Timedelta("5D"))]
    m5 = mm.groupby(mm.t.dt.floor("5min")).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).tail(120)
    m1 = mm.set_index("t")[["o", "h", "l", "c"]].tail(90)
    fig = plt.figure(figsize=(14, 9), dpi=90); gs = fig.add_gridspec(2, 2, height_ratios=[1.35, 1])
    for k, (b, name, step) in enumerate(((m5, "5分足", pd.Timedelta("5min")), (m1, "1分足", pd.Timedelta("1min")))):
        a = fig.add_subplot(gs[0, k])
        for x, q in enumerate(b.itertuples()):
            col = "#c0392b" if q.c >= q.o else "#1f618d"
            a.vlines(x, q.l, q.h, color=col, lw=.8); a.add_patch(plt.Rectangle((x - .32, min(q.o, q.c)), .64, max(abs(q.c - q.o), .002), color=col))
        for px, col, lab in ((e, "#000", entry_label(sg, e, s, t)), (s, "#c0392b", "損切り"), (t, "#117a3d", "利確")):
            a.axhline(px, color=col, lw=1, ls="--"); a.text(.005, px, f"{lab} {px:.3f}", transform=a.get_yaxis_transform(), color=col, fontsize=9, va="bottom")
        xe = len(b) - .5; a.axvline(xe, color="#000", lw=1); a.text(xe, .98, "入る時刻 ", transform=a.get_xaxis_transform(), ha="right", va="top", fontsize=9)
        xs = int((b.index + step <= S).sum()) - .5
        if S != T: a.axvline(xs, color="#e67e22", lw=1); a.text(xs, .90, "場面の時刻 ", transform=a.get_xaxis_transform(), ha="right", va="top", fontsize=9, color="#e67e22")
        a.set_xlim(-2, len(b) + 2); tk = range(0, len(b), max(1, len(b) // 6)); a.set_xticks(list(tk), [b.index[j].strftime("%m/%d %H:%M") for j in tk], fontsize=8)
        a.set_title(f"{name}(入る時刻より前だけ。UTC)", fontsize=11, loc="left")
    ch = [k for k in X.columns if k.startswith("K") and len(k) == 3 and f"{k}_scene" in X.columns and r[k] != r[f"{k}_scene"]]
    ax = fig.add_subplot(gs[1, :]); ax.axis("off")
    lines = [f"答えが変わった項目 {len(ch)} 個(前の表 → 今)。下は最大 8 個。"]
    for k in ch[:8]: lines.append(textwrap.shorten(f"{k}: {r[k + '_scene']} → {r[k]}  理由: {why.get((i, k), '')}", 118, placeholder="…"))
    if not ch: lines.append("変わった項目は無い。")
    ax.text(0, 1, "\n".join(lines), va="top", fontsize=10.5, linespacing=1.6)
    fig.suptitle(f"{headline(sg, e, s, t)}\n{n}/6  {i}  {cy.at[i, '向き']}  形={r['形']}  {r['数える組']}  入る {T:%Y-%m-%d %H:%M}(場面 {S:%H:%M})", fontsize=13, color="#000" if "合格" in headline(sg, e, s, t) else "#c0392b")
    fig.tight_layout(); p = OUT / f"ck_{n}_{i}.png"; fig.savefig(p); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(128).save(p)
    print(p, p.stat().st_size, i, r["形"], len(ch))
