"""57回目: 旗・三角・くさびの入りで、入る足の時点で上下の2本の線がもう交わっている物を数える(記録だけ。落とさない)。
足は 56回目の点検コード check56.py が1分足から作り直す。判断の足より後は読まない。
    python crossed.py <collect.py の base の pickle のフォルダ>"""
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "round56/code"))
import check56 as K

m = K.raw()
B = {f"M{k}": K.frame(m, k) for k in (1, 5, 15)}
rows = []
for wave, keys in (("small", ("near", "far")), ("big", ("ver1", "ver2"))):
    got = pickle.loads((Path(sys.argv[1]) / f"{wave}_base_USDJPY.pkl").read_bytes())
    for key in keys:
        flags, crossed = 0, []
        for r in got[key].to_dict("records"):
            if not (r.get("form") == "SH" if wave == "small" else r["kind"] in ("S", "T")):
                continue
            flags += 1
            x = K.small_x(r, B[r["bar_tf"]]) if wave == "small" else K.big_x(r)
            tf = r["bar_tf"] if wave == "small" else "M5"
            if K.look(B[tf], int(tf[1:]), x)["lines_crossed"]:
                crossed.append((r["time"], r["side"], r["shape"]))
        print(wave, key, "入り", len(got[key]), "旗・三角・くさび", flags, "交わっている", len(crossed), crossed)
