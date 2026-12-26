"""AI の仮定を1つずつ別の値にして、入りの回数(利確=波の端)を数える。成績は計算しない。
    python vary.py run [--jobs 4]   # 足の組ごとに並列(時間がかかる。途中から続けられる)
    python vary.py table            # data/vary.csv と、ASSUMPTIONS.csv の回数の列を書く"""
import argparse
import csv
import hashlib
import pickle
import sys
import time
from multiprocessing import get_context
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pandas as pd

import candidates as C
import choose
import data
import rules
import run
import shapes
import values as V

# id: 試す値(小さい側/1つ目, 大きい側/2つ目)
GRID = {
    "A05": ["utc"], "A06": ["2022-01-01", "2022-04-01"], "A08": ["simple"], "A12": ["3", "7"], "A14": ["120", "500"],
    "A15": ["0.7", "1.0"], "A16": ["0.382,0.618", "0.382,1.0"], "A19": ["2", "5"], "A20": ["2", "5"], "A21": ["0.3", "0.7"],
    "A23": ["0.3", "0.7"], "A24": ["0.3", "0.7"], "A25": ["0.8,1.2", "0.6,1.4"], "A26": ["0.5", "1.5"], "A27": ["0.33", "0.75"],
    "A28": ["4", "10"], "A29": ["4", "12"], "A30": ["96", "200"], "A31": ["2", "4"], "A33": ["0.3", "0.5"], "A34": ["0.786"],
    "A35": ["off", "0.786"], "A36": ["0.0", "0.5"], "A37": ["0.1", "0.5"], "A38": ["0.1", "0.5"], "A39": ["high"],
    "A40": ["FOMC,CPI,PCE,NFP,GDP,BOJ"], "A41": ["30", "120"], "A43": ["2", "4"], "A44": ["4", "10"], "A45": ["8", "24"],
    "A46": ["96", "200"], "A47": ["not_opposite", "off"], "A48": ["3", "7"], "A50": ["1", "5"], "A52": ["2,3,2", "8,12,6"],
    "A53": ["H1", "H1,M15,H4"], "A54": ["120", "500"], "A55": ["2", "5"], "A58": ["0.1", "0.5"], "A59": ["0.25", "1.0"],
    "A60": ["0.5", "1.5"], "A61": ["0.25", "1.0"], "A63": ["0.25", "1.0"], "A64": ["H1", "H1,H4,M15,D"], "A65": ["1.5", "3"],
    "A68": ["off"], "A69": ["60", "240"], "A70": ["1", "3"], "A71": ["10", "50"], "A72": ["8,17,9", "24,52,18"], "A73": ["off"],
    "A77": ["-1", "4"], "A79": ["SH,C3,C2,HS", "HS,C3,C2,SH"], "A80": ["off"], "A81": ["off"],
    "A82": ["0", "4"], "A84": ["2,0.3,1.0"], "A86": ["off"], "A89": ["off"], "A90": ["off"], "A91": ["off"], "A92": ["auto", "off"], "A96": ["H1", "D"],
    "A97": ["color"], "A100": ["off"],
}
BARS_KEYS = {"A05", "A08"}
LINE_KEYS = {"A05", "A08", "A54", "A55", "A56", "A57", "A58", "A59", "A60", "A61"}
CTX_KEYS = LINE_KEYS | {"A12", "A40", "A48", "A71", "A72", "A96"}


def variants():
    return [("base", None)] + [(k, v) for k, vals in GRID.items() for v in vals if k != "A82"]


def out_dir():
    d = data.cache_dir("vary", (HERE / "rules.py").read_text(encoding="utf-8"), (HERE / "choose.py").read_text(encoding="utf-8"),
                       V.PATH.read_text(encoding="utf-8-sig").split("\n", 1)[0],
                       "|".join(f"{k}={v}" for k, v in sorted(V.V.items())), str(sorted(GRID.items())),
                       *((HERE / f).read_text(encoding="utf-8") for f in run.CODE))
    return d


def remember_shapes():
    """速くするためだけ: 旗・三角の見分けは入力が同じなら答えも同じなので、覚えておく(元の値の時の設定の分だけ)。結果は変わらない。"""
    real = shapes.Detector.__call__
    memo, keep, first = {}, {}, []

    def cached(self, h, l, c, a, sh, sl, t, e5, wave_height):
        setting = (self.k, self.brk, self.tol, self.minw, self.maxw, self.gap, self.minlen, self.maxlen, self.npts,
                   V.text("A24"), V.text("A25"))
        if not first:
            first.append(setting)
        if setting != first[0]:
            return real(self, h, l, c, a, sh, sl, t, e5, wave_height)
        ident = []
        for x in (h, l, c, a):                                   # 配列の中身ごとの番号(作り直しても同じ中身なら同じ)
            at = x.__array_interface__["data"][0]
            if at not in keep:
                keep[at] = (x, hashlib.sha1(x.tobytes()).digest())
            ident.append(keep[at][1])
        key = (*ident, int(t), int(e5), float(wave_height))
        if key not in memo:
            memo[key] = real(self, h, l, c, a, sh, sl, t, e5, wave_height)
        got = memo[key]
        return None if got is None else dict(got)

    shapes.Detector.__call__ = cached


def ladder_job(name):
    remember_shapes()
    base = dict(V.V)
    folder = out_dir()
    bars, ctx, pairs, t0 = None, None, {}, time.time()
    bars_key = ctx_key = None
    for n, (key, value) in enumerate(variants()):
        f = folder / f"{name}_{n}.pkl"
        V.V.clear()
        V.V.update(base)
        if key != "base":
            V.V[key] = value
        if f.exists():
            continue
        bk = tuple(V.V[k] for k in sorted(BARS_KEYS))
        if bk != bars_key:
            bars, bars_key, ctx_key, pairs = data.load_bars(), bk, None, {}
        ck = tuple(V.V[k] for k in sorted(CTX_KEYS))
        if ck != ctx_key:
            ctx, ctx_key = rules.Ctx(bars), ck
        pk = tuple(V.V[k] for k in ("A05", "A08", "A12", "A14", "A15", "A16", "A19"))
        if pk not in pairs:
            pairs = {k: v for k, v in pairs.items() if k == base_pk(base)}
            pairs[pk] = C.Pair(bars, name)
        holder = {name: pairs[pk]}
        got, _ = run.evaluate(bars, ctx, name, holder)
        rows = got["far"]                                  # 数えるのは波の端の版(近い線の版は、この中から2倍以上の物を選ぶだけ)
        tmp = f.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(pd.DataFrame([{k: r[k] for k in ("ladder", "side", "etype", "time")} for r in rows])))
        tmp.replace(f)
    print(name, "done", f"{time.time() - t0:.0f}s", flush=True)


def base_pk(base):
    return tuple(base[k] for k in ("A05", "A08", "A12", "A14", "A15", "A16", "A19"))


def table():
    folder = out_dir()
    names = list(C.ladders())
    result = {}
    base_values = dict(V.V)
    all_variants = variants() + [("A82", v) for v in GRID["A82"]]
    for n, (key, value) in enumerate(all_variants):
        m = 0 if key == "A82" else n                       # A82 は一覧の作り方だけ
        per = {name: pickle.loads((folder / f"{name}_{m}.pkl").read_bytes()) for name in names}
        V.V.clear()
        V.V.update(base_values)
        if key == "A82":
            V.V[key] = value
        result[key, value] = (len(choose.pool(per)), {k: len(v) for k, v in per.items()})
    V.V.clear()
    V.V.update(base_values)
    base_pool, base_per = result["base", None]
    rows = []
    for (key, value), (total, per) in result.items():
        rows.append(dict(id=key, value=value or "", pool=total, diff=total - base_pool, by_ladder_sum=sum(per.values()), **per))
    pd.DataFrame(rows).to_csv(data.STUDY / "data/vary.csv", index=False, encoding="utf-8-sig")
    with open(V.PATH, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cols, items = reader.fieldnames, list(reader)
    for r in items:
        key = r["item"].split()[0]
        got = [(v, result[key, v][0]) for v in GRID.get(key, [])]
        r["n_low"], r["low"] = (got[0] if got else ("", ""))
        r["n_high"], r["high"] = (got[1] if len(got) > 1 else ("", ""))
        r["max_change"] = max((abs(c - base_pool) for _, c in got), default="")
    with open(V.PATH, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(items)
    print("base pool", base_pool, "per", sum(base_per.values()), "variants", len(rows) - 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("run", "table"))
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    if a.mode == "table":
        return table()
    data.load_bars()
    order = [n for n in ("P05", "S3", "S4", "P15", "S2", "S1", "S6") if n in C.ladders()]
    with get_context("fork").Pool(a.jobs, maxtasksperchild=1) as p:
        p.map(ladder_job, order, chunksize=1)


if __name__ == "__main__":
    main()
