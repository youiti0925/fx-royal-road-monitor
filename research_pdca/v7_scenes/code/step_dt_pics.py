"""実験。観測専用 / READY通知不可 / 売買未使用。手順DT の絵: K33 の首に K28 を当てた列(○→まだ 3、○のまま 1。主の線の行から種 20270105)。
入る時刻までに閉じた足だけ。勝ち負けは読まない。同じ名前の絵があれば _v2。倍率の見出しは scripts/picture_gate。
python -B code/step_dt_pics.py [何枚目 ..]"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("dtpics", HERE / "code/step_dp_pics.py")
gate = _load("dtpg", ROOT / "scripts/picture_gate.py")
np, pd, plt, rd = P.np, P.pd, P.plt, P.rd
OUT = ROOT / "docs/research/v7_scenes/step_dt"


def plan():
    X = rd("step_dt_k33.csv.gz"); m = X[(X["数える組"] == "主") & (X["形"] == "e2") & (X["型"] != "")]; rng = np.random.RandomState(P.SEED)
    a = m[(m.K33_old == "○") & (m.K33_k28 == "まだ")]; b = m[(m.K33_old == "○") & (m.K33_k28 == "○")]
    return list(rng.choice(a.id.values, 3, replace=False)) + list(rng.choice(b.id.values, 1))


def draw(X, Y, i):
    d = X.d; T, sg, side, px, sl, tp = X.row(i); y = Y.loc[i]; tf = y["型の足"]
    top = y["型"] in ("二つの山", "三尊"); q = X.read.necks(d, T, tf)["tops" if top else "bottoms"]; assert abs(q["neck_px"] - float(y["首"])) < .0015
    s = 1 if top else -1; n = d.n_at(tf, T); _o, h, l, c = d.arr[tf]; end = d.end[tf]
    at = lambda t: int(np.searchsorted(end, np.datetime64(t, "ns")))
    ia, ib = at(q["a_t"]), at(q["b_t"])
    fig = plt.figure(figsize=(16, 9))
    ch = P.Chart(fig, [.05, .06, .93, .81], d, tf, T, max(45, n - ia + 20), "山(底)・首・首を抜けた足と次の足")
    word = "山" if top else "底"; peaks = h if top else l
    if "三尊" in y["型"]:
        pts = [(ia, "肩1"), (ia + 1 + int(np.argmax(s * peaks[ia + 1:ib])), "頭"), (ib, "肩2")]
    else: pts = [(ia, word + "1"), (ib, word + "2")]
    for j, name in pts:
        ch.point(j - ch.a, float(peaks[j]), name, top, "#00695c"); ch.need(float(peaks[j]))
    neck = q["neck_px"]; atr = float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)])
    ch.level(neck, f"首 {neck:.3f}", "#00838f", "-.", 1.4)
    ch.level(neck - s * .3 * atr, f"首の{'下' if top else '上'} 0.3ATR({30 * atr:.1f}pips)", "#78909c", ":", 1.0)
    v = -1 if top else 1
    if y["抜けた足_決めた"]:
        j = at(y["抜けた足_決めた"]); k = at(y["抜けた足_外へ出た"])
        if k != j: ch.point(k - ch.a, float(c[k]), "外へ出た足", not top, "#455a64", (-75, -14 * v))
        ch.point(j - ch.a, float(c[j]), "抜けた足", not top, "#6a1b9a", (-62, 16 * v))
        if j + 1 < n: ch.point(j + 1 - ch.a, float(l[j + 1] if top else h[j + 1]), "次の足", not top, "#e65100", (-40, 40 * v))
    ch.ax.ticklabel_format(axis="y", useOffset=False); P.trade_lines(ch, px, sl, tp); ch.close()
    st, ans = y["状態"], y.K33_k28
    how = (f"抜けの幅 {y['抜け幅_pips']}pips = ATRの{y['抜け幅_ATR']}本、次の足は{y['次の足']}" if y["抜けた足_決めた"] else "首を終値で抜けた足が無い")
    why = {"次の足待ち": "0.3に届いたが次の足がまだ閉じていない", "終値で抜けた": "首の外だが、0.3に届いて次の足が同じ向き、がまだ無い", "抜け失敗": "一度外へ出たが首の内側へ戻った"}.get(st, st)
    judge = f"K33_k28 {ans}(今の K33 は {y.K33_old}): 「{y['型']}」{why}。{how}"
    sub = f"決まり(K28 を首に使う): {P.TFJ[tf]}の終値が首を ATR×0.3 以上抜け、次の足が同じ向き = ○。山(底)を作った足が首を抜けた: {y['山谷の足が首を抜けた']}"
    fig.text(.008, .985, judge, fontsize=13.5, fontweight="bold", va="top"); fig.text(.008, .952, sub, fontsize=10.5, va="top")
    fig.text(.008, .924, f"DT_K33 {i} 実験・観測専用・入ってよいではない。入った後は描かない。  {side} {P.jst(T)} {gate.headline(sg, px, sl, tp)}", fontsize=10, va="top", color="#444")
    OUT.mkdir(parents=True, exist_ok=True); path = OUT / f"DT_K33_{i}.png"; k = 1
    while path.exists():
        k += 1; path = OUT / f"DT_K33_{i}_v{k}.png"
    fig.savefig(path, dpi=90); plt.close(fig); P.Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    print(path.name, judge, flush=True)


if __name__ == "__main__":
    ids = plan(); nums = [int(a) for a in sys.argv[1:]] or [1, 2, 3, 4]; print(ids)
    X = P.Ctx(); Y = rd("step_dt_k33.csv.gz").set_index("id")
    for k in nums: draw(X, Y, ids[k - 1])
