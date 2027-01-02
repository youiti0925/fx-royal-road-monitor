"""15分→1分・5分→1分の一覧を、時間で区切って作る。scan.py は読むだけ。
neck="now" は今の決まり、"afterR" は「首より先の足は右の底の後だけ許す」(読み込んだ文字をその場で入れ替えた別物。ファイルは書き換えない)。
使い方: python m1scan.py prep / python m1scan.py run 秒(何度も呼ぶ。"left 0" まで) 担当 担当の数"""
import sys
import time
import types

from base import *
import numpy as np

SRC = (HERE.parent / "deck_wave/code/scan.py").read_text(encoding="utf-8")
M1 = (("M15", "M1"), ("M5", "M1"))
CHUNKS = 8
AFTERR = [("L.h[A + 1:t].max() > level", "L.h[A + 1:R + 1].max() > level"),
          ("L.h[Hd:t].max() > L.h[N2]", "L.h[Hd:R + 1].max() > L.h[N2]")]


def module(neck):
    if neck == "now":
        return S
    text = SRC
    for a, b in AFTERR:
        assert text.count(a) == 1, a
        text = text.replace(a, b)
    m = types.ModuleType("scan_afterR")
    m.__file__ = S.__file__
    exec(compile(text, "scan_afterR", "exec"), m.__dict__)
    return m


def market_m1():
    """足と向きは一度だけ作って置く。"""
    p = CACHE / "m1_state.pkl"
    mk = market()
    if p.exists():
        mk._bars, mk._st = pd.read_pickle(p)
        return mk
    for tf in ("M1", "M5", "M15", "H1", "H4", "D", "W"):
        mk.bars(tf)
    for tf in ("M1", "M5", "M15", "H1", "H4", "D", "W"):
        mk.state(tf, S.P["kd"])
    pd.to_pickle((mk._bars, mk._st), p)
    return mk


def chunk_run(mod, sh, method, a, b):
    """scan.py の Shapes.run と同じで、抜けの足を [a, b) だけ見る。戻りはその抜けから先を見る。"""
    L, p = sh.L, sh.p
    first = int(np.searchsorted(L.t, np.datetime64(D.COUNT_FROM)))
    step = 1 if p["nextbar"] else 0
    rows, breaks = [], []
    finders = (sh.inverse_hs, sh.double_bottoms) if method == "reversal" else (sh.continuation,)
    for t in range(max(first, 1, a), min(len(L.c) - step, b)):
        top, low = int(sh.top[t]), int(sh.low[t])
        e = t + step
        if top < 0 or low < 0 or not sh.ok[sh.j[e]] or not L.a[t] > 0:
            continue
        if step and not sh.cont(t):
            continue
        for find in finders:
            hit = find(t, top, low)
            if hit:
                r = sh.shape_row(method, "break", e, hit, top, low, t)
                if r:
                    rows.append(r)
                    breaks.append((t, e, hit, top, low))
                break
    return rows + sh.returns(method, breaks)


def jobs():
    for lad in M1:
        for s in (1, -1):
            yield lad, s, "line", "now", 0
            for method, neck in (("reversal", "now"), ("reversal", "afterR"), ("cont", "now")):
                for c in range(CHUNKS):
                    yield lad, s, method, neck, c


def path(lad, s, method, neck, c):
    return CACHE / f"m1_{lad[0]}_{s}_{method}_{neck}_{c}.pkl"


def run(budget, me, n):
    start, left, mk, cache = time.time(), 0, None, {}
    longest = 0.0
    for i, job in enumerate(jobs()):
        lad, s, method, neck, c = job
        if i % n != me or path(*job).exists():
            continue
        if time.time() - start + longest > budget:
            left += 1
            continue
        t0 = time.time()
        mk = mk or market_m1()
        news = F.News("USDJPY")
        mod = module(neck)
        if method == "line":
            rows = mod.Lines(mk, *lad, s, dict(mod.P), news, "htf").run()
        else:
            key = (lad, s, neck)
            if key not in cache:
                cache.clear()
                sh = mod.Shapes(mk, *lad, s, dict(mod.P), news)
                # 上の足の線(記録の列 g_line にだけ使う。数には関係しない)
                lines = path(lad, s, "line", "now", 0)
                if lines.exists():
                    sh.lives = pd.read_pickle(lines)["lives"]
                cache[key] = sh
            sh = cache[key]
            size = len(sh.L.c) // CHUNKS + 1
            rows = chunk_run(mod, sh, method, c * size, (c + 1) * size)
        out = dict(rows=rows)
        if method == "line":
            obj = mod.Lines(mk, *lad, s, dict(mod.P), news, "htf")
            obj.run()
            out["lives"] = obj.found
        pd.to_pickle(out, path(*job))
        longest = max(longest, time.time() - t0)
        print(job, len(rows), round(time.time() - t0, 1), flush=True)
    print("left", left)


def collect(lad, neck):
    """find() と同じ並びと重なりの除き方。"""
    rows = []
    for s in (1, -1):
        rows += pd.read_pickle(path(lad, s, "line", "now", 0))["rows"]
        for method, nk in (("reversal", neck), ("cont", "now")):
            for c in range(CHUNKS):
                rows += pd.read_pickle(path(lad, s, method, nk, c))["rows"]
    d = pd.DataFrame(rows)
    return d.sort_values(["time", "ladder", "method", "etype"], kind="stable") \
        .drop_duplicates(["ladder", "method", "side", "etype", "time"]).reset_index(drop=True)


if __name__ == "__main__":
    if sys.argv[1] == "prep":
        t = time.time()
        market_m1()
        print("prep", time.time() - t)
    else:
        run(float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
