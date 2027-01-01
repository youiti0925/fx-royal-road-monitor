"""実験。観測専用 / READY通知不可 / 売買未使用。手順BZ: 違いの絵 6 枚。場面(入る時刻)より後の足は描かない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bz"
sys.path.insert(0, str(HERE / "code")); sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import step_bz_check as Z
import picture_gate
import importlib.util
sp = importlib.util.spec_from_file_location("v7bzf", HERE / "code/step_bf_check.py"); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F); F.setup(); plt = F.plt
br, np, pd = Z.br, Z.np, Z.pd
ctx = Z.context(); LN = Z.lines()
R = br.read_csv(TAB / "step_bz_check.csv.gz").set_index("id"); X = br.read_csv(TAB / "step_bm_items.csv.gz").set_index("id")
bd = br.read_csv(TAB / "step_bd_table.csv.gz").set_index("id")
K = br.read_csv(TAB / "step_bz_k56.csv")
HEAD = "実験・観測専用・入ってよいではない"


def candles(ax, tf, T, count):
    b = ctx["B"][tf]; n = br.n_at(b, T); a = max(0, n - count); o, h, l, c = (b[k][a:n] for k in "ohlc"); t = np.arange(len(c))
    assert b["end"][n - 1] <= T
    col = np.where(c >= o, "#d62728", "#1f77b4"); ax.vlines(t, l, h, color=col, lw=.7); ax.vlines(t, np.minimum(o, c), np.maximum(o, c) + 1e-4, color=col, lw=2.4)
    ticks = list(range(0, len(c), max(1, len(c) // 6))); ax.set_xticks(ticks); ax.set_xticklabels([str(b["end"][a + i])[5:16].replace("T", " ") for i in ticks], fontsize=8)
    ax.set_title(f"{tf} の足(時刻は足の終わり、UTC)", fontsize=10); ax.set_xlim(-2, len(c) + 8)
    return a, n, l.min(), h.max()


def hline(ax, y, text, color, ls="-"):
    ax.axhline(y, color=color, lw=1.1, ls=ls); ax.text(ax.get_xlim()[1], y, f"{text} {y:.3f}", color=color, fontsize=8, ha="right", va="bottom")


def fig(title, lines, n=1):
    f, axes = plt.subplots(1, n, figsize=(13, 7)); f.subplots_adjust(top=.80, left=.06, right=.98, bottom=.07)
    f.text(.01, .965, f"{HEAD}  {title}", fontsize=13)
    for i, s in enumerate(lines): f.text(.01, .925 - .032 * i, s, fontsize=10.5)
    return f, axes


def save(f, name):
    p = OUT / f"{name}.png"; f.savefig(p, dpi=80); plt.close(f)
    from PIL import Image
    Image.open(p).convert("RGB").quantize(96).save(p, optimize=True); print(name, p.stat().st_size)


def row(i):
    r = R.loc[i]; return r, np.datetime64(r.time_utc, "ns"), 1 if r.side == "買い" else -1


OUT.mkdir(parents=True, exist_ok=True)
# 1 K10
i = "X3195"; r, T, sg = row(i); b = ctx["B"]["D"]; n = br.n_at(b, T); px = ctx["B"]["M5"]["c"][br.n_at(ctx["B"]["M5"], T) - 1]
atr = ctx["B"][r.tf]["atr"][br.n_at(ctx["B"][r.tf], T) - 1]
f, ax = fig(f"BZ1 K10 {i} {r.side}", [f"作り直し(日足250本・週足150本)={r.K10_bz_tf} / 今の表(800本・200本)={X.K10[i]}  違いの原因: {r.K10_cause}", f"入る向きの先の一番近い壁まで 作り直し {r.K10_bz_wall_pips} pips。ATR×3={300 * atr:.1f} pips({r.tf}の足)"])
candles(ax, "D", T, 420); hline(ax, px, "今", "black", ":"); hline(ax, px + sg * float(r.K10_bz_wall_pips) / 100, "作り直しの一番近い壁", "#2ca02c")
hline(ax, px + sg * 3 * atr, "ATR×3の端", "#ff7f0e", "--")
ax.axvline(max(0, 420 - 250), color="gray", ls=":"); ax.text(max(0, 420 - 250), ax.get_ylim()[0], "←作り直しは右の250本だけ", fontsize=9)
save(f, "BZ_01_K10")
# 2,3 K29
for no, i, what in ((2, "X2304", "Aを今の主のK31にするだけだと○(帯は今の値段から遠い)"), (3, "X1104", "作り直し○(3軸)・今の表×")):
    r, T, sg = row(i); d = bd.loc[i]; ln = next((g for g in LN[i] if g.after_back_t == r.time_utc), LN[i][0])
    f, ax = fig(f"BZ{no} K29 {i} {r.side}  {what}", [
        f"作り直し A(今の主のK31)={r.K29_A} B(反転型+首抜け)={r.K29_B} C(役割が変わった線)={r.K29_C} → K29={r.K29_bz} / 同じ帯にCがあるか={r.K29_C_in_A or '分からない'}",
        f"今の表 K29={X.K29[i]}(使っているA=前の4時間の波の答え={d.K31}) 直した列 K29_fix(帯が近い条件つき)={r.K29_fix} / 近さ条件なし={r.K29_fix_nonear}",
        f"今の主のK31の帯={r.K29_A_lo}〜{r.K29_A_hi}(今の値段が1ATR以内={r.K29_A_near or "—"})  B の首={r.K33_bz_neck}({r.K33_bz_tf} {r.K33_bz_name})  C の線={r.K36_bz_line}"])
    px = ctx["B"]["M5"]["c"][br.n_at(ctx["B"]["M5"], T) - 1]
    a, n_, lo, hi = candles(ax, "M15", T, 220); hline(ax, px, "今", "black", ":")
    if r.K29_A_lo:
        ax.axhspan(float(r.K29_A_lo), float(r.K29_A_hi), color="#9467bd", alpha=.18); ax.text(0, float(r.K29_A_hi), f"今の主のK31の帯 {r.K29_A_lo}〜{r.K29_A_hi}", fontsize=8, color="#9467bd")
        lo, hi = min(lo, float(r.K29_A_lo)), max(hi, float(r.K29_A_hi))
    if r.K33_bz_neck: hline(ax, float(r.K33_bz_neck), "B 首", "#2ca02c"); lo, hi = min(lo, float(r.K33_bz_neck)), max(hi, float(r.K33_bz_neck))
    if r.K36_bz_line: hline(ax, float(r.K36_bz_line), "C 線", "#ff7f0e", "--"); lo, hi = min(lo, float(r.K36_bz_line)), max(hi, float(r.K36_bz_line))
    ax.set_ylim(lo - .1, hi + .1); save(f, f"BZ_0{no}_K29")
# 4 K33
i = "R0053"; r, T, sg = row(i); v, info, _ = Z.k33(ctx, T, sg, ("M5", "M15")); tf = info[0]
f, ax = fig(f"BZ4 K33 {i} {r.side}", [f"作り直し={r.K33_bz}({tf} {r.K33_bz_name} 首{r.K33_bz_neck}) / 今の表={X.K33[i]}  原因: {r.K33_cause}", f"行の足={r.tf}。緑の点=作り直しが型に使った2点(山か谷)"])
b = ctx["B"][tf]; n = br.n_at(b, T); a = n - min(230, n - info[1] + 30); candles(ax, tf, T, n - a)
for q in (info[1], info[2]): ax.plot(q - a, (b["l"] if sg > 0 else b["h"])[q], "o", color="#2ca02c", ms=9)
hline(ax, info[3], "首", "#2ca02c"); save(f, "BZ_04_K33")
# 5 K36
i = "R0127"; r, T, sg = row(i); ln = next((g for g in LN[i] if g.after_back_t == r.time_utc), LN[i][0]); au = br.read_csv(TAB / "step_au_halfyear.csv.gz").set_index("id").loc[i]
f, ax = fig(f"BZ5 K36 {i} {r.side}", [f"作り直し={r.K36_bz}(段: {r.K36_bz_stage}) / 今の表={X.K36[i]}  原因: {r.K36_cause}",
            f"場面の線={r.K36_bz_line}({ln.tf}、抜け {ln.time_utc[5:]})  今の表の帯={au.k36v7_lo}〜{au.k36v7_hi}({au.k36v7_tf})"])
b = ctx["B"][ln.tf]; n = br.n_at(b, T); ib = br.n_at(b, Z.dt(ln.time_utc)); count = max(120, n - ib + 100); a, n_, lo, hi = candles(ax, ln.tf, T, count)
hline(ax, float(r.K36_bz_line), "場面の線", "#ff7f0e", "--")
if au.k36v7_lo: ax.axhspan(float(au.k36v7_lo), float(au.k36v7_hi), color="#9467bd", alpha=.2); ax.text(0, float(au.k36v7_hi), "今の表の帯", fontsize=9, color="#9467bd")
ax.axvline(ib - 1 - a, color="gray", ls=":"); ax.text(ib - 1 - a, lo, "抜けの時刻", fontsize=9)
save(f, "BZ_05_K36")
# 6 K56
q = K[(K.id == "R0081") & (K["形"] == "e2")].iloc[0]; T = np.datetime64(q["入る時刻_utc"], "ns"); sg = 1 if q.side == "買い" else -1
e, s, t, spv = (float(q[c]) for c in ("入る値段", "損切り", "利確", "スプレッド"))
f, ax = fig(f"BZ6 K56 {q.id} {q.side}", [picture_gate.headline(sg, e, s, t) + "(スプレッドを入れない)",
            f"スプレッド {spv} pips を入れると (利確{float(q.bz_利確pips)}-{spv})÷(損切り{float(q.bz_損切りpips)}+{spv})={float(q.bz_倍率_スプレッド込み):.2f}倍 → 2倍に足りない(見送り扱いの列。行は残す)"])
candles(ax, "M5", T, 120)
hline(ax, e, picture_gate.entry_label(sg, e, s, t) if hasattr(picture_gate, "entry_label") else "入る値段", "black"); hline(ax, s, "損切り", "#1f77b4", "--"); hline(ax, t, "利確", "#d62728", "--")
save(f, "BZ_06_K56")
