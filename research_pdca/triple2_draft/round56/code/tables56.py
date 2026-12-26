"""56回目: 回数の表と、線に触れていない抜けの足の一覧。成績は計算しない。 python tables56.py <pickle のフォルダ>"""
import pickle, sys
from pathlib import Path
import pandas as pd
R, O = Path(sys.argv[1]), Path(__file__).resolve().parents[1]
rows = []
base = {w: pickle.loads((R / f"{w}_base.pkl").read_bytes())[0] for w in ("small", "big")}
key = dict(small=["ladder", "time", "side", "etype", "form"], big=["time", "side", "kind", "form"])
for f in sorted(R.glob("*_*.pkl")):
    w, n = f.stem.split("_", 1)
    if w not in base: continue
    for li, d in pickle.loads(f.read_bytes())[0].items():
        b = base[w][li]; ks = lambda z: set(map(tuple, z[key[w]].astype(str).values)); ps = lambda z: set(zip(z.side, z.bottom))
        back = d.etype.eq("戻り") if w == "small" else d.kind.isin(("B", "T"))
        rows.append(dict(wave=w, change=n, list=li, breakout=int((~back).sum()), retest=int(back.sum()), entries=len(d), pushes=len(ps(d)), entries_diff=len(d) - len(b), pushes_diff=len(ps(d)) - len(ps(b)),
                         lost_from_base=len(ks(b) - ks(d)), new_vs_base=len(ks(d) - ks(b))))
pd.DataFrame(rows).to_csv(O / "effects.csv", index=False, encoding="utf-8-sig")
print(pd.DataFrame(rows).query("list in ('far','near','ver1','ver2')").sort_values(["wave", "list", "pushes"]).to_string())
t = pd.read_csv(O / "checks.csv", encoding="utf-8-sig")
z = t[~t.cross_prev_close_inside.astype(bool)]
z[["wave", "list", "no", "ladder", "side", "type", "form", "time", "neck_time", "break_time", "prev_close_beyond_atr", "cross_open_inside", "cross_range", "entry", "stop"]].to_csv(O / "break_candle_not_from_inside.csv", index=False, encoding="utf-8-sig")
print(z.groupby(["wave", "list"]).size().to_dict(), z[~z.cross_range.astype(bool)].groupby(["wave", "list"]).size().to_dict(), z.prev_close_beyond_atr.max())
print(t[t.wave.eq("small")].groupby("list").size().to_dict(), t.form.groupby([t.wave, t.list, t.form]).size().to_dict())
w = pickle.loads((R / "small_wall_k28.pkl").read_bytes())[0]["far"]; b = base["small"]["far"]
m = b.merge(w[key["small"]], how="left", on=key["small"], indicator=True); print(m[m._merge == "left_only"][key["small"] + ["entry", "stop"]].to_string())
