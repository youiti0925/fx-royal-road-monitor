"""実験。観測専用 / READY通知不可 / 売買未使用。手順BN 2回目の絵6枚(利確が損切りの2倍以上の行から乱数で)。入る時刻までに終わった足だけ。
python -B step_bn_pics2.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bnp1", HERE / "code/step_bn_pics.py")
P = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(P)
plt, np, pd, TAB, M, E = P.plt, P.np, P.pd, P.TAB, P.M, P.E
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bn2"
USED = TAB / "step_bn_used_for_pics2.csv"
SEED = 20270116

x = P.Ctx(); X = E.read_tab("step_bn_items2.csv.gz").set_index("id", drop=False); X.index.name = None
pool = X[X.K56 == "○"].id.sort_values().values
ids = pool[np.random.RandomState(SEED).choice(len(pool), 6, replace=False)]
USED.write_text(f"# 手順BN 2回目の絵。K56 ○ の {len(pool)} 行から乱数の種 {SEED} で6行。\n"); pd.DataFrame(dict(no=[f"BN2_{i:02d}" for i in range(1, 7)], id=ids)).to_csv(USED, mode="a", index=False)
OUT.mkdir(parents=True, exist_ok=True)
for k, i in enumerate(ids, 1):
    no = f"BN2_{k:02d}"; r = X.loc[i]; n = x.N.loc[i]; y = x.R.loc[i]
    fig = plt.figure(figsize=(21, 12.5))
    fig.text(.006, .993, f"{P.TITLE}   {no}  {i}  {n.tf} の{n.name_b}(今の名前 {n['name']})  抜けた足の終わり {P.jst(y.c_break_t, '%Y-%m-%d %H:%M')}(日本時間)の45項目(記録だけ)", fontsize=13, va="top")
    ax = fig.add_axes([.045, .385, .465, .53]); o, tf = P.triangle_panel(x, ax, i, None)
    h, col, _ = P.verdict(o); assert h == P.picture_gate.headline(1 if o["sg"] > 0 else -1, o["E"], o["stop"], o["tp"]); fig.text(.006, .967, f"終値で抜けた次の足・損切り s6・利確 t10: {h}", fontsize=12, color=col, va="top")
    ax.text(0, 1.006, f"{'15分足' if tf == 'M15' else '5分足'}(入る時刻までに終わった足)", transform=ax.transAxes, fontsize=10)
    a2 = fig.add_axes([.045, .045, .465, .29]); d = x.d
    a, b, lo, hi = P.axes_bars(a2, d, "H1", o["t"], o["t"] - np.timedelta64(96, "h"), most=80)
    ylo, yhi = P.limits(lo, hi, o["stop"], o["tp"], [o["E"]]); a2.set_ylim(ylo, yhi)
    P.hline(a2, o["stop"], "損切り", "#d00", "--", ylo, yhi); P.hline(a2, o["tp"], "利確", "#086", ":", ylo, yhi)
    a2.plot(b - a, o["E"], "^" if o["sg"] > 0 else "v", color="#1a4fd0", ms=9, mfc="none", mew=1.7)
    a2.text(0, 1.01, f"上の足: 1時間足(入る時刻までに終わった足)。青の印=入る値段 {o['E']:.3f}({'買い' if o['sg'] > 0 else '売り'})", transform=a2.transAxes, fontsize=10)
    count = {}
    for j, key in enumerate(M.ORDER):
        v = r[key]; count[v] = count.get(v, 0) + 1
        c_ = {"○": "#0a6", "×": "#c00"}.get(v, "#666")
        fig.text(.535 + .235 * (j // 23), .925 - .0378 * (j % 23), f"{key} {v}  {M.NAMES[key]}", fontsize=10.5, color=c_, va="top")
    fig.text(.535, .958, "  ".join(f"{a_} {b_}個" for a_, b_ in count.items()) + f"   合わせて {sum(count.values())}", fontsize=12, va="top")
    fig.text(.535, .06, "まだの意味: K24=帯にまだ戻っていない(抜けがまだ確かめられていない)  K28=次の足がまだ閉じていない\nK33=首をまだ抜けていない  K36=役割が変わった線の判定がまだ  K52=数える時に封をする  K59=数えた後に書く\n対象外・付けられないの理由は tables/step_bn_items2.csv.gz の _why の列", fontsize=10.5, va="top")
    p = OUT / f"{no}.png"; fig.savefig(p, dpi=72); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(64).save(p, optimize=True)
    assert p.stat().st_size <= 300_000; print(no, i, p.stat().st_size)
