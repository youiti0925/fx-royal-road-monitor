"""実験。観測専用 / READY通知不可 / 売買未使用。手順KB2: 並べ方を直して変わった場面(v1 の表に無い行)の絵 6 枚(種 41)。形式は step_kb_pics と同じ。勝ち負けは読まない。
python3 -B step_kb2_pics.py  -> docs/research/v7_scenes/step_kb/KB2_*.png(同じ名前は上書きしない)"""
import importlib.util
import os
import sys
from pathlib import Path
sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location("kbp", CODE / "step_kb_pics.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
np, pd, plt, Image, picture_gate = P.np, P.pd, P.plt, P.Image, P.picture_gate
SHEETS = dict(F1=2, F2=1, F3=2, F4=1)


def main():
    plt.rcParams["font.family"] = "IPAGothic"
    for k in ("text.antialiased", "lines.antialiased", "patch.antialiased"): plt.rcParams[k] = False
    new, old = (pd.read_csv(P.TAB / n, comment="#", dtype=str, keep_default_na=False) for n in ("step_kb_scenes.csv.gz", "step_kb_scenes_v1.csv.gz"))
    seen = {tuple(r) for r in old.values}
    X = new[[tuple(r) not in seen for r in new.values]]
    T = pd.to_datetime(X.入る時刻_utc); bad = np.zeros(len(X), bool)
    for r in P.reserved_times(): bad |= ((T >= r - pd.Timedelta("1h")) & (T <= r + pd.Timedelta("5D"))).values
    X = X[~bad]
    KB = P._load("kb2_build", "step_kb_build.py"); m1, _c, d = KB.A.load(); assert str(m1.t.max()) < "2024-02-01"
    for f, n in SHEETS.items():
        g = X[X.形 == f].sort_values("id"); g = g.iloc[np.random.RandomState(41).choice(len(g), 4 * n, replace=False)]
        for s in range(n):
            path = P.OUT / f"KB2_{f}_{s + 1:02d}.png"
            if path.exists(): continue
            fig = plt.figure(figsize=(24, 15), dpi=80)
            outer = fig.add_gridspec(2, 2, left=.022, right=.996, top=.925, bottom=.025, wspace=.07, hspace=.2)
            for slot, r in enumerate(g.iloc[s * 4:s * 4 + 4].itertuples()):
                inner = outer[slot].subgridspec(2, 2, wspace=.12, hspace=.17)
                axes = [fig.add_subplot(inner[k // 2, k % 2]) for k in range(4)]
                P.draw(axes, KB, d, m1, r)
                for ax in axes: ax.ticklabel_format(axis="y", useOffset=False, style="plain")
                sg = 1 if r.向き == "買い" else -1
                when = (pd.Timestamp(r.入る時刻_utc) + P.JST).strftime("%Y/%m/%d %H:%M")
                axes[0].set_title(f"{s * 4 + slot + 1}) {r.id}  {r.向き}  日本 {when}  {P.WORD[f]}\n線: {r.線}({r.線の足}) 同じ時刻の線 {r.線の数} 本  "
                                  f"{picture_gate.headline(sg, float(r.入る値段), float(r.損切り), float(r.利確))}", fontsize=10.5, loc="left")
            fig.suptitle(f"実験・観測専用。{picture_gate.NOTICE}  KB2(並べ直しで変わった場面) {f} {s + 1}/{n}   橙=線  黒=入るならここ  赤=損切り  緑=利確  紫=抜けた足  茶=戻った/触れた足  灰=もみ合い  "
                         f"日本時間・入る時刻までに閉じた足だけ・足は売値", fontsize=12, y=.988)
            fig.canvas.draw()
            img = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)
            tmp = P.OUT / f".tmp_{os.getpid()}.png"
            try:
                img.quantize(colors=64, dither=Image.Dither.NONE).save(tmp, optimize=True); assert tmp.stat().st_size <= 300_000
                os.link(tmp, path)
            finally:
                tmp.unlink(missing_ok=True)
            print(path.name, path.stat().st_size, flush=True)


if __name__ == "__main__":
    main()
