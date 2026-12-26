"""入る所の一覧を作る(回数の元)。勝ち負けは計算しない。
使い方: python run.py main|m1|pairs|vary [作業フォルダ]  。同時に3プロセスまで。出来た分は作り直さない。"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import data as D
import scan as S

BIG = (("H4", "M15"), ("H1", "M15"))
SMALL = (("H1", "M5"), ("M15", "M5"))
M1 = (("M15", "M1"), ("M5", "M1"))
SHAPE, LINE = ("reversal", "cont"), ("line_htf", "line_ltf")
OLD = dict(atlow=1, rswing=1)

# 数字を変えて数える物(AI の仮定の幅)
VARY = dict(kp=[2, 5], tol=[0.3, 1.0], head=[0.0, 1.0], margin=[0.0, 0.5], nextbar=[0], gap=[0, 3], ext=[0.5, 2.0],
            heads=[3, 12], buf=[0.0, 1.0], buf_atr=["htf"], away=[0.0, 0.5], touch=[0.0, 1.0], near=[50, 250], kd=[3, 10],
            lk=[2, 3], ltouch=[2, 4], ltol=[0.25, 1.0], look=[50, 250], depart=[0.25, 0.5, 2.0], back=[0.0, 1.0],
            wait=[12, 96], bounce=[1, 6], confirm=["color"], lboth=[1])
ONLY_SHAPE = ("kp", "tol", "head", "gap", "ext", "heads", "buf_atr", "away", "near")
ONLY_LINE = ("lk", "ltouch", "ltol", "look", "depart", "back", "wait", "bounce", "confirm", "lboth")


def job(a):
    out, pair, ladder, name, params, methods = a
    path = Path(out) / f"{pair}_{ladder[0]}-{ladder[1]}_{name}.pkl"
    if not path.exists():
        S.find(D.Market(pair), *ladder, params, methods).to_pickle(path)
    return path.name


def jobs(kind, out):
    every = S.METHODS
    if kind == "main":
        for lad in BIG + SMALL:
            yield out, "USDJPY", lad, "base", {}, every
            yield out, "USDJPY", lad, "old", OLD, SHAPE
        for lad in BIG:
            yield out, "USDJPY", lad, "m176", dict(m176=1), every
            yield out, "USDJPY", lad, "m176old", dict(m176=1, **OLD), SHAPE
    elif kind == "m1":
        for lad in M1:
            yield out, "USDJPY", lad, "base", {}, every
    elif kind == "pairs":
        for pair in D.OTHERS:
            for lad in BIG + SMALL:
                yield out, pair, lad, "base", {}, every
    elif kind == "vary":
        for key, values in VARY.items():
            m = SHAPE if key in ONLY_SHAPE else LINE if key in ONLY_LINE else every
            for v in values:
                for lad in BIG + SMALL:
                    yield out, "USDJPY", lad, f"{key}={v}", {key: v}, m
        for v in (dict(wave_limit=0.618), dict(wave_limit=1.0), dict(wave=150), dict(wave=400)):
            (key, val), = v.items()
            for lad in BIG:
                yield out, "USDJPY", lad, f"m176+{key}={val}", dict(m176=1, **v), every


if __name__ == "__main__":
    kind, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(3) as ex:
        for name in ex.map(job, jobs(kind, str(out))):
            print(name, flush=True)
