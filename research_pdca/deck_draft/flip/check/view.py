"""自分の乱数(424242)で8枚。型と組の6つ + b大・c小をもう1枚。判断より後は描かない。"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
import numpy as np, data, find as F, charts as C
from run import LADDERS
bars = data.build("USDJPY", ["M5", "M15", "H1", "H4"]); Ls = {n: F.Ladder(bars, *v) for n, v in LADDERS.items()}
rng = np.random.default_rng(424242); O = Path(__file__).resolve().parent
for k, (t, n) in enumerate([("a","big"),("a","small"),("b","big"),("b","small"),("c","big"),("c","small"),("a","big"),("b","big")], 1):
    rows = Ls[n].run(t, F.P)[0]; r = rows[int(rng.integers(len(rows)))]
    C.draw(Ls[n], t, r, O / f"view{k}_{t}_{n}.png"); print(k, t, n, r["decision_time"], r["side"], r["price"], r["stop"], r["target"], r["rr"], r["signal"], flush=True)
