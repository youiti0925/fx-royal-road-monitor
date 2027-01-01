"""実験。観測専用 / READY通知不可 / 売買未使用。手順BR の絵 6 枚(違った行)。入る時刻までに閉じた足だけ。足は step_br_check が 1分足から作った物。
python -B step_br_pics.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7br", HERE / "code/step_br_check.py")
R = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(R)
np, pd = R.np, R.pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in font_manager.findSystemFonts():
    if any(k in f.lower() for k in ("ipag", "notosanscjk", "ipaex")):
        font_manager.fontManager.addfont(f); plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name(); break
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_br"
SEED = 20270118
jst = lambda t, f="%d %H:%M": (pd.Timestamp(t) + pd.Timedelta(hours=9)).strftime(f)

X = R.read_csv(R.TAB / "step_br_check.csv.gz")
m = R.minutes(); B = {tf: R.bars(m, tf) for tf in ("M5", "M15", "H1", "H4")}
B["H4"]["w"] = R.wilder(B["H4"]); B["M5"]["w"] = R.wilder(B["M5"])


def panel(ax, b, i0, i1, title, sg):
    for x, i in enumerate(range(i0, i1)):
        o, h, l, c = (b[k][i] for k in "ohlc"); col = "#0a8a3a" if c >= o else "#c22"
        ax.plot([x, x], [l, h], color=col, lw=.8); ax.add_patch(plt.Rectangle((x - .35, min(o, c)), .7, max(abs(c - o), .002), color=col))
    n = i1 - i0; ax.set_xlim(-1, n + 6); step = max(1, n // 9)
    ax.set_xticks(range(0, n, step)); ax.set_xticklabels([jst(b["end"][i0 + k]) for k in range(0, n, step)], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain"); ax.set_title(title, fontsize=11, loc="left")


def pick():
    rs = np.random.RandomState(SEED)
    one = lambda mask: X[mask].id.iloc[rs.randint(int(mask.sum()))]
    return [("K06", "イの候補", one((X.class_K06 == "イ"))), ("K06", "ウ", one((X.class_K06 == "ウ") & (X.cur_K06 == "×"))),
            ("K40", "今×・別○", one((X.cur_K40 == "×") & (X.br_K40 == "○"))), ("K40", "今○・別×", one((X.cur_K40 == "○") & (X.br_K40 == "×"))),
            ("K42", "今○・別×", one((X.cur_K42 == "○") & (X.br_K42 == "×"))), ("K44", "ア(別は分からない)", one(X.class_K44 == "ア"))]


OUT.mkdir(parents=True, exist_ok=True)
for no, (item, kind, rid) in enumerate(pick(), 1):
    r = X[X.id == rid].iloc[0]; T = np.datetime64(r.time_utc, "ns"); T0 = np.datetime64(r.br_scene_t, "ns"); sg = 1 if r.side == "買い" else -1
    b5, h1 = B["M5"], B["H1"]; n5, n1 = R.n_at(b5, T), R.n_at(h1, T); line = float(r.line_px) if r.line_px else None
    fig = plt.figure(figsize=(18, 11))
    fig.text(.01, .99, f"実験・観測専用・入ってよいではない   BR_{no:02d}  {rid}  {r.side}  {item}: {kind}   入る時刻 {jst(T, '%Y-%m-%d %H:%M')}(日本時間)", fontsize=13, va="top")
    a1 = fig.add_axes([.05, .54, .66, .37]); i0 = n1 - 72; panel(a1, h1, i0, n1, "1時間足 72本(灰=直近24時間)", sg)
    last = h1["end"][n1 - 1]; a = int(np.searchsorted(h1["end"], last - np.timedelta64(24, "h"), "right")); a1.axvspan(a - i0 - .5, n1 - i0 - .5, color="gray", alpha=.12)
    a2 = fig.add_axes([.05, .06, .66, .40]); j0 = min(n5 - 60, R.n_at(b5, T0) - 12); panel(a2, b5, j0, n5, "5分足(青の縦線=抜けの足、橙の横線=行の線)", sg)
    k0 = R.n_at(b5, T0) - 1; a2.axvline(k0 - j0, color="#15c", lw=1, ls=":")
    if line is not None:
        for ax in (a1, a2):
            lo, hi = ax.get_ylim()
            if lo <= line <= hi: ax.axhline(line, color="#e07000", lw=1.1); ax.text(0, line, f"線 {line:.3f}", color="#e07000", fontsize=10, va="bottom")
    got = []
    for i in range(k0, n5):
        o, h, l, c = (b5[k][i] for k in "ohlc"); body = sg * (c - o); against = h - max(o, c) if sg > 0 else min(o, c) - l
        if body > 0 and body >= b5["w"][i] - 1e-9 and not against > body + 1e-12:
            got.append(i); a2.plot(i - j0, l - .3 * b5["atr"][i] if sg > 0 else h + .3 * b5["atr"][i], "^" if sg > 0 else "v", color="#7a2fa0", ms=9)
    lines = [f"{item} 今の表 {r['cur_' + item]}   別の目 {r['br_' + item]}", ""]
    if item == "K06":
        A = B["H4"]["w"][R.n_at(B["H4"], last - np.timedelta64(24, "h")) - 1]
        lines += [f"直近24時間の一番大きい下げ {r.br_fall_atr}倍", f"一番大きい上げ {r.br_rise_atr}倍(4時間足ATR {100 * A:.1f}pips の何倍か)",
                  "今の表: 大きい方が下げで3倍以上なら急落", "別の目(主): 1時間足1本の下げが", "  1時間足ATRの3倍以上"]
    if item == "K40":
        lines += ["別の目が見つけた足と帯:", "  " + (r.br_K40_candle or "なし"), "今の表は足と帯を列に残していない", "今の帯: 4時間足の線・戻りの帯・日足の山谷±3pips",
                  "別の目の帯: 1時間・4時間・日足の山谷", "  ±0.25×15分足ATR"]
        if r.br_K40_candle:
            p = r.br_K40_candle.split(); tf = p[0]; t = np.datetime64(p[1], "ns"); lv = float(r.br_K40_candle.split("帯")[-1]); w = .25 * B["M15"]["atr"][R.n_at(B["M15"], T) - 1]
            a2.axhspan(lv - w, lv + w, color="#36c", alpha=.15); k = int(np.searchsorted(b5["end"], t, "left"))
            a2.axvspan(k - j0 - (2.5 if tf == "M15" else .5), k - j0 + .5, color="#fc0", alpha=.3)
    if item == "K42":
        lines += [f"紫の印=抜けの足から今までの確認の大きさの足 {len(got)}本", "今の表: その中に1本でもあれば○", "別の目: 最後に閉じた5分足だけを見る",
                  f"最後の足の実体は ATR の {r.br_K42_body_atr}倍"]
    if item == "K44":
        lines += [f"入る時刻の終値と線の差 {r.br_K44_dist_pips}pips(負=線の内側)", f"抜けの時刻では正しい側: {r.br_K44_at_break}", "今の表: 指標を外しても同じ場面が出る=○",
                  "別の目の決まりは「入る時刻に線の外」を", "求めた。これは読み違い(向きは抜けで決まる)"]
    fig.text(.73, .90, "\n".join(lines), fontsize=11.5, va="top", linespacing=1.8)
    p = OUT / f"BR_{no:02d}.png"; fig.savefig(p, dpi=72); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(64).save(p, optimize=True)
    assert p.stat().st_size <= 300_000; print(p.name, rid, item, kind, p.stat().st_size)
