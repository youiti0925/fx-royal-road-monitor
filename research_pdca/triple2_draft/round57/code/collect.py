"""57回目: 1つの通貨・1つの条件の入りの行を pickle に書く。成績は計算しない。判断の足より後は読まない。
切り替えは 56回目の effects.py をそのまま使う(値の差し替えと、読み込んだ後の関数の差し替え)。
    python collect.py small|big <base|deep786|per_low|both> <通貨> <出力.pkl>
円でない通貨はキリ番を見ない(55回目と同じ)。キャッシュは環境変数 SW_CACHE / TRIPLE2_CACHE。"""
import os
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True
assert not os.environ.get("SW_CUT")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "round56/code"))
import effects as E

kind, name, pair, out = sys.argv[1:5]
jpy = pair.endswith("JPY")
if kind == "small":
    os.environ["SW_PAIR"] = pair
    E.SMALL["both"] = (E.SMALL["deep786"][0], E.SMALL["per_low"][1])
    if not jpy:
        E.SMALL[name] = (dict(E.SMALL[name][0], A50="0"), E.SMALL[name][1])
    got = E.small(name)[0]
else:
    os.environ["BW_PAIR"] = pair
    E.BIG["both"] = E.BIG["per_low"]          # 大きい波の帯はもう 78.6%(Q1 で変わる物が無い)
    E.BIG["deep786"] = E.BIG["base"]
    if not jpy:
        E.BIG[name] = (dict(E.BIG[name][0], N44="0円ごと"), E.BIG[name][1])
    got = E.big(name)[0]
Path(out).write_bytes(pickle.dumps(got))
for k, d in got.items():
    print(kind, name, pair, k, len(d), flush=True)
