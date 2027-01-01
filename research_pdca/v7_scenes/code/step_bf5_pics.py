"""実験。観測専用 / READY通知不可 / 売買未使用。手順BF 5回目の絵。時刻より後の足は描かない。
python -B step_bf5_pics.py blind DIR 置き場 始め 終わり   (答えの数も id も描かない下書き)
python -B step_bf5_pics.py final DIR 始め 終わり"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bf5t", HERE / "code/step_bf5_table.py")
G = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(G)
F, read, np, pd, I = G.F, G.read, G.np, G.pd, G.H.I
SEED = 20270105


def data():
    return pd.read_csv(HERE / "tables/step_bf5_table.csv.gz", skiprows=3, dtype=str, keep_default_na=False)


def used_ids():
    """絵の名前と、BF の絵の一覧に出た id(1度でも使った行)。BF5 自身は数えない。"""
    seen = set()
    for p in (HERE.parents[1] / "docs/research").rglob("*.png"):
        if not p.name.startswith("BF5_"): seen |= set(re.findall(r"(?<![A-Za-z0-9])[RX]\d{4}(?!\d)", p.name))
    for k in ("bf", "bf2", "bf3", "bf4"): seen |= set(pd.read_csv(HERE / f"tables/step_{k}_key.csv", comment="#").id)
    return seen


def select(Y):
    seen = used_ids(); times = Y.time_utc.values.astype("datetime64[ns]"); rng = np.random.default_rng(SEED)
    used = [times[i] for i in Y.index[Y.id.isin(seen)]]; new = []
    groups = ((Y.K34_body10 == "○", 7), ((Y.K34_body05 == "○") & (Y.K34_body10 == "×"), 6), (Y.K34_body05 == "×", 7))
    for cond, want in groups:
        got = 0
        for i in rng.permutation(Y.index[(Y.K34 == "○") & cond]):
            if Y.id[i] not in seen and all(abs(times[i] - t) >= np.timedelta64(24, "h") for t in used):
                used.append(times[i]); seen.add(Y.id[i]); new.append(Y.id[i]); got += 1
            if got == want: break
        assert got == want, (want, got)
    rng.shuffle(new)
    return list(enumerate(new, 1))


def pic(d, no, y, out, blind):
    plt = F.plt; tf = y["tf"]; T = np.datetime64(y["time_utc"], "ns"); w = G.measure(d, y); neck, ia, ib, top = w["neck"], w["ia"], w["ib"], w["top"]
    n = d.n_at(tf, T); word = "山" if top else "底"
    fig = plt.figure(figsize=(16, 9))
    fig.text(.006, .985, f"実験・観測専用・入ってよいではない   BF5_{no:02d}  {F.jst(y['time_utc'], '%Y-%m-%d %H:%M')}(日本時間)「戻って返した」{y['side']}  {I.TFJ[tf]} {neck['name']}   この時刻までに閉じた足だけ" + ("" if blind else f"   {y['id']}"), fontsize=13, va="top")
    p = F.panel(fig, [.05, .07, .93 if blind else .66, .85], d, tf, T, min(max(36, n - ia + 14), 220), f"{word}1・{word}2 と首(灰=二つの{word}の足の間)")
    lo, hi = p.ax.get_ylim(); p.ax.set_ylim(min(lo, neck["neck_px"]) - .08 * (hi - lo), max(hi, neck["neck_px"]) + .08 * (hi - lo))
    p.ax.axvspan(ia - p.a + .5, ib - p.a - .5, color="gray", alpha=.12)
    F.point(p, ia, neck["a_px"], f"{word}1", "#00838f", top, "v" if top else "^", 11); F.point(p, ib, neck["b_px"], f"{word}2", "#00838f", top, "v" if top else "^", 11)
    F.level(p, neck["neck_px"], f"首 {neck['neck_px']:.3f}", "#00838f", "-.")
    if not blind:
        if w["far"] is not None:
            for v, c in ((w["near"], "#6a1b9a"), (w["far"], "#e65100")): p.ax.hlines(v, ia - p.a - .5, ib - p.a + .5, color=c, lw=1.4)
            p.ax.annotate("", ((ia + ib) / 2 - p.a, w["far"]), ((ia + ib) / 2 - p.a, w["near"]), arrowprops=dict(arrowstyle="->", lw=1.6, color="black"))
        lines = [f"紫の線: 二つの{word}の足の実体の{'上端' if top else '下端'}のうち首に近い方", f"橙の線: 間の足の終値の一番{'低い' if top else '高い'}所", "",
                 f"前 K34 = {y['K34']}", f"前 終値で測る = {y['k34_mid_close_atr']}  close05 = {y['K34_close05']}", "",
                 f"新 k34_mid_body_atr = {y['k34_mid_body_atr'] or '-'}", f"新 K34_body05 = {y['K34_body05']}", f"新 K34_body10 = {y['K34_body10']}", "",
                 f"新 ひげの長さ k34_wick_atr = {y['k34_wick_atr']}", f"新 ひげだけの{word} k34_wick_only = {y['k34_wick_only']}", "(止める条件ではない)", "",
                 f"間の本数 = {y['k34_mid_bars']}   ATR = {100 * w['atr']:.1f}pips", "0.5・1.0・測り方は AI の仮"]
        for k, s in enumerate(lines): fig.text(.725, .89 - .036 * k, s, fontsize=12, va="top")
    path = out / f"BF5_{no:02d}{'' if blind else '_' + y['id']}.png"
    fig.savefig(path, dpi=75); plt.close(fig); F.dr.fixed(F.Image.open(path).convert("RGB"), path, 300_000)
    assert path.stat().st_size <= 300_000; print(path.name if not blind else f"BF5_{no:02d}", path.stat().st_size, flush=True)


def main(mode, folder, rest):
    blind = mode == "blind"; out = Path(rest.pop(0)) if blind else F.OUT; out.mkdir(parents=True, exist_ok=True); a, b = map(int, rest)
    F.setup(); Y = data(); sel = select(Y); d = F.load(folder); Yi = Y.set_index("id", drop=False); rows = []
    for no, rid in sel:
        y = Yi.loc[rid].to_dict(); rows.append(dict(pic=f"BF5_{no:02d}", **{k: y[k] for k in ("id", "time_utc", "side", "tf", "K34", "K34_close05", *G.NEW)}))
        if a <= no <= b: pic(d, no, y, out, blind)
    p = HERE / "tables/step_bf5_key.csv"; p.write_text(f"# 実験。観測専用 / READY通知不可 / 売買未使用。BF5 の絵の一覧。選び混ぜる乱数の種 {SEED}。\n"); pd.DataFrame(rows).to_csv(p, mode="a", index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
