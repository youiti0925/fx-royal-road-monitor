"""点検(52回目): 調査のコードの描き方のまま、種52で小さい波6件・大きい波6件を round52 に描く。判断の時まで。"""
import sys, random
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; OUT = HERE.parent / "charts"; OUT.mkdir(exist_ok=True)
which = sys.argv[1]
sys.path.insert(0, str(HERE.parents[2] / f"{which}_wave/code"))
import charts
if which == "small":
    charts.CHARTS = OUT / "small"; charts.CHARTS.mkdir(exist_ok=True); charts.SEED = 52
    sys.argv = ["charts.py", "--n", "6"]
    charts.main()
else:
    import rules as Q
    n = len(Q.load().choose(False)); pick = sorted(random.Random(52).sample(range(1, n + 1), 6)); print(pick)
    charts.CHARTS = OUT / "big"; charts.CHARTS.mkdir(exist_ok=True)
    sys.argv = ["charts.py", *map(str, pick)]
    charts.main()
