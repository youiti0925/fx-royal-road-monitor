"""実験。観測専用 / READY通知不可 / 売買未使用。手順BF 4回目の絵(K34 の所を大きく1枚)。時刻より後の足は描かない。
python -B step_bf4_pics.py blind DIR 置き場 始め 終わり   (答えの数を描かない下書き)
python -B step_bf4_pics.py final DIR 始め 終わり"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bf4t", HERE / "code/step_bf4_table.py")
G = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(G)
F, read, np, pd, I = G.F, G.read, G.np, G.pd, G.I
SEED = 20270104


def data():
    return pd.read_csv(HERE / "tables/step_bf4_table.csv.gz", skiprows=3, dtype=str, keep_default_na=False)


def select(Y):
    keys = [pd.read_csv(HERE / f"tables/step_{k}_key.csv", comment="#") for k in ("bf", "bf2", "bf3")]
    seen = set().union(*[set(k.id) for k in keys]); b3 = keys[2].set_index("pic"); times = Y.time_utc.values.astype("datetime64[ns]")
    sel = [(n, b3.id[f"BF3_{p:02d}"], f"BF3_{p:02d}") for n, p in enumerate((1, 7, 8, 13, 15, 16, 17, 23), 1)]
    used = [times[Y.index[Y.id == i][0]] for _, i, _ in sel]; rng = np.random.default_rng(SEED); new = []
    for ans in ("○", "×"):
        got = 0
        for i in rng.permutation(Y.index[(Y.K34 == "○") & (Y.K34_close05 == ans)]):
            if Y.id[i] not in seen and all(abs(times[i] - t) >= np.timedelta64(24, "h") for t in used):
                used.append(times[i]); seen.add(Y.id[i]); new.append(Y.id[i]); got += 1
            if got == 6: break
        assert got == 6
    rng.shuffle(new)   # 並びから答えが分からないように混ぜる
    return sel + [(9 + k, i, "新しい行") for k, i in enumerate(new)]


def pic(d, no, y, note, out, blind):
    plt = F.plt; tf = y["tf"]; T = np.datetime64(y["time_utc"], "ns"); w = G.measure(d, y); neck, ia, ib, top = w["neck"], w["ia"], w["ib"], w["top"]
    n = d.n_at(tf, T); word = "山" if top else "底"
    fig = plt.figure(figsize=(16, 9))
    fig.text(.006, .985, f"実験・観測専用・入ってよいではない   BF4_{no:02d}  {F.jst(y['time_utc'], '%Y-%m-%d %H:%M')}(日本時間)「戻って返した」{y['side']}  {I.TFJ[tf]} {neck['name']}   この時刻までに閉じた足だけ" + ("" if blind else f"   {y['id']}  {note}"), fontsize=13, va="top")
    p = F.panel(fig, [.05, .07, .93 if blind else .66, .85], d, tf, T, min(max(36, n - ia + 14), 220), f"{word}1・{word}2 と首(灰=二つの{word}の足の間)")
    lo, hi = p.ax.get_ylim(); p.ax.set_ylim(min(lo, neck["neck_px"]) - .08 * (hi - lo), max(hi, neck["neck_px"]) + .08 * (hi - lo))
    p.ax.axvspan(ia - p.a + .5, ib - p.a - .5, color="gray", alpha=.12)
    F.point(p, ia, neck["a_px"], f"{word}1", "#00838f", top, "v" if top else "^", 11); F.point(p, ib, neck["b_px"], f"{word}2", "#00838f", top, "v" if top else "^", 11)
    F.level(p, neck["neck_px"], f"首 {neck['neck_px']:.3f}", "#00838f", "-.")
    if not blind:
        if w["far"] is not None:
            for v, c in ((w["near"], "#6a1b9a"), (w["far"], "#e65100")): p.ax.hlines(v, ia - p.a - .5, ib - p.a + .5, color=c, lw=1.4)
            p.ax.annotate("", ((ia + ib) / 2 - p.a, w["far"]), ((ia + ib) / 2 - p.a, w["near"]), arrowprops=dict(arrowstyle="->", lw=1.6, color="black"))
        lines = [f"紫の線: 二つの{word}の足の終値のうち首に近い方", f"橙の線: 間の足の終値の一番{'低い' if top else '高い'}所", "",
                 f"前 K34 = {y['K34']}", f"前 深さ(ひげ) = {y['k34_mid_atr']} ATR", f"前 K34_mid10 = {y['K34_mid10']}  mid15 = {y['K34_mid15']}", "",
                 f"新 k34_mid_close_atr = {y['k34_mid_close_atr'] or '-'}", f"新 間の本数 k34_mid_bars = {y['k34_mid_bars']}",
                 f"新 K34_close05 = {y['K34_close05']}", f"新 K34_close10 = {y['K34_close10']}", "", "0.5 と 1.0、測り方は AI の仮", f"ATR = {100 * w['atr']:.1f}pips"]
        for k, s in enumerate(lines): fig.text(.725, .89 - .036 * k, s, fontsize=12, va="top")
    path = out / f"BF4_{no:02d}{'' if blind else '_' + y['id']}.png"
    fig.savefig(path, dpi=75); plt.close(fig); F.dr.fixed(F.Image.open(path).convert("RGB"), path, 300_000)
    assert path.stat().st_size <= 300_000; print(path.name, path.stat().st_size, flush=True)


def main(mode, folder, rest):
    blind = mode == "blind"; out = Path(rest.pop(0)) if blind else F.OUT; out.mkdir(parents=True, exist_ok=True); a, b = map(int, rest)
    F.setup(); Y = data(); sel = select(Y); d = F.load(folder); Yi = Y.set_index("id", drop=False); rows = []
    for no, rid, note in sel:
        y = Yi.loc[rid].to_dict(); rows.append(dict(pic=f"BF4_{no:02d}", note=note, **{k: y[k] for k in ("id", "time_utc", "side", "tf", "K34", "k34_mid_atr", "K34_mid10", "K34_mid15", *G.NEW)}))
        if a <= no <= b: pic(d, no, y, note, out, blind)
    p = HERE / "tables/step_bf4_key.csv"; p.write_text(f"# 実験。観測専用 / READY通知不可 / 売買未使用。BF4 の絵の一覧。09〜20 を選び混ぜる乱数の種 {SEED}。\n"); pd.DataFrame(rows).to_csv(p, mode="a", index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
