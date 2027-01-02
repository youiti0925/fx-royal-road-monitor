"""実験。観測専用 / READY通知不可 / 売買未使用。手順BN 3回目の絵6枚。入る時刻までに終わった足だけ。見出しは scripts/picture_gate.py。
python -B step_bn3_pics.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bnp1", HERE / "code/step_bn_pics.py")
P = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(P)
_so = importlib.util.spec_from_file_location("v7bn3o", HERE / "code/step_bn3_own.py")
O = importlib.util.module_from_spec(_so); _so.loader.exec_module(O)
plt, np, pd, TAB, E = P.plt, P.np, P.pd, P.TAB, P.E
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bn3"
SEED = 20270117

x = P.Ctx(); X = E.read_tab("step_bn3_own.csv.gz").set_index("id", drop=False); X.index.name = None
fixed = ["BL0329", "BL0129", "BL0015"]
pool = np.array(sorted(set(X.id) - set(fixed)))
ids = fixed + list(pool[np.random.RandomState(SEED).choice(len(pool), 3, replace=False)])
OUT.mkdir(parents=True, exist_ok=True); d = x.d
for k, i in enumerate(ids, 1):
    no = f"BN3_{k:02d}"; r = X.loc[i]; n = x.N.loc[i]; y = x.R.loc[i]
    fig = plt.figure(figsize=(21, 12.5))
    fig.text(.006, .993, f"{P.TITLE}   {no}  {i}  {n.tf} の{n.name_b}  抜けた足の終わり {P.jst(y.c_break_t, '%Y-%m-%d %H:%M')}(日本時間)", fontsize=13, va="top")
    ax = fig.add_axes([.045, .43, .54, .485]); o, tf = P.triangle_panel(x, ax, i, None)
    h, col, _ = P.verdict(o); assert h == P.picture_gate.headline(1 if o["sg"] > 0 else -1, o["E"], o["stop"], o["tp"])
    fig.text(.006, .967, f"終値で抜けた次の足・損切り s6・利確 t10: {h}", fontsize=12, color=col, va="top")
    ax.text(0, 1.006, f"三角の足({'15分足' if tf == 'M15' else '5分足'})", transform=ax.transAxes, fontsize=10)
    sg = o["sg"]; T = np.datetime64(y.c_break_t, "ns")
    for sub, box, key in (("M5", [.045, .05, .45, .31], "m5"), ("M15", [.535, .05, .45, .31], "m15")):
        a2 = fig.add_axes(box); a, b, lo, hi = P.axes_bars(a2, d, sub, o["t"], d.end[sub][0], most=O.BARS)
        ylo, yhi = P.limits(lo, hi, o["stop"], o["tp"], [o["E"]]); a2.set_ylim(ylo, yhi)
        P.hline(a2, o["stop"], "損切り", "#d00", "--", ylo, yhi); P.hline(a2, o["tp"], "利確", "#086", ":", ylo, yhi)
        a2.plot(b - a, o["E"], "^" if sg > 0 else "v", color="#1a4fd0", ms=9, mfc="none", mew=1.7)
        _, H, L, C = d.arr[sub]; nn = d.n_at(sub, T); cnt = [0, 0]
        for up, arr in ((True, H), (False, L)):
            for q in O.I.confirmed(d, sub, up, nn):
                px = float(arr[q])
                if q < nn - O.BARS or not (o["tp"] is not None and sg * (px - o["E"]) > 5e-4 and sg * (o["tp"] - px) > 5e-4): continue
                dead = bool((sg * (C[q + 1:nn] - px) > .01).any()); cnt[0] += 1; cnt[1] += not dead
                a2.plot(q - a, px, "x" if dead else "D", color="#888" if dead else "#e07000", ms=5 if dead else 6)
        assert cnt == [int(float(r[f"t10_skipped_{key}"])), int(float(r[f"t10_skipped_{key}_alive"]))], (i, sub, cnt)
        a2.text(0, 1.012, f"{'5分足' if sub == 'M5' else '15分足'} {O.BARS}本。入る値段と利確の間の確定した山谷 {cnt[0]}個(橙の◆=終値で一度も越えていない {cnt[1]}個、灰の×=越えた後)", transform=a2.transAxes, fontsize=10)
    lines = [f"K25_own {r.K25_own}(今の K25 {r.K25_items})  線の外へ {r.K25_own_pips}pips = 5分ATRの{r.K25_own_atr5}倍"]
    if r.K25_read_pattern: lines += ["  今の K25 の関数が読んだ型:", "  " + r.K25_read_pattern]
    lines += ["", f"K33_own {r.K33_own}   首の型だけ K33_neck {r.K33_neck}", f"  終値で抜けた {r.K33_own_broke}   次の足が閉じた {r.K33_own_next_closed}   続いた {r.K33_own_held}",
              "", f"K36_own {r.K36_own}(三角の線に戻って返したか)", "",
              f"K29_own {r.K29_own}(今の K29 {r.K29_items})   K30_own {r.K30_own}(今の K30 {r.K30_items})", f"  数えた根拠 {r.K30_own_n}個: {r.K30_own_who or 'なし'}(A=戻りの帯 B=首か型の抜け C=役割の線)",
              "", f"利確まで {r.t10_pips}pips", f"  飛び越える山谷 5分足 {r.t10_skipped_m5}個(越えていない {r.t10_skipped_m5_alive}) 一番近い {r.t10_skipped_m5_near_pips}pips",
              f"  15分足 {r.t10_skipped_m15}個(越えていない {r.t10_skipped_m15_alive}) 一番近い {r.t10_skipped_m15_near_pips}pips"]
    fig.text(.61, .925, "\n".join(lines), fontsize=11.5, va="top", linespacing=1.7)
    p = OUT / f"{no}.png"; fig.savefig(p, dpi=72); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(64).save(p, optimize=True)
    assert p.stat().st_size <= 300_000; print(no, i, p.stat().st_size)
