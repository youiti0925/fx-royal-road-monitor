"""作り物のでたらめな値動きで、決まり全部(候補→決まり→選ぶ→成績の計算→比べる相手)を通す試験。本物の値段は読まない。
    python noise_test.py run --seeds 40 --out <フォルダ>     # 種ごとに1年ぶん。途中から続けられる
    python noise_test.py table --out <フォルダ>              # まとめ
見る事: (1) 力の無い値動きでは、本物の決まり・にせの線・偶然の入りの平均が誤差の中で同じ。(2) 「本物が上」と間違って言う割合が線の通り。
(3) 入りの後に、入る向きの力を植えると、見つける。
値段は data._read を差し替えて渡すので、本物のファイルは開かれない(開こうとしたら止まる)。使う本物の物は指標の予定表(日付)だけ。"""
import argparse
import json
import os
import sys
from multiprocessing import get_context
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import arith
import candidates as C
import choose
import data
import report
import rules
import run
import values as V

START, END = "2022-01-01", "2023-01-01"
SIGMA, SPREAD = 0.02, 0.008                  # 1分の動き(円)と、売値と買値の差
PLANT = 1.5                                  # 植える力: 損切り幅の何倍を、PLANT_MIN 分かけて足すか
PLANT_MIN = 240
KEYS, NAMES = ("chance", "h4", "fake"), ("偶然", "偶然4h", "にせ")


def refuse(*a, **k):
    raise AssertionError("作り物の試験で本物の値段を読もうとした")


def walk(seed):
    """日曜22時から金曜21時まで(世界標準時)の、でたらめな1分足。荒さは日ごとに変わる。週末に飛ぶ。"""
    rng = np.random.default_rng(seed)
    t = pd.date_range(START, END, freq="1min", inclusive="left")
    m = t.dayofweek.values * 1440 + t.hour.values * 60 + t.minute.values
    t = t[(m >= 6 * 1440 + 22 * 60) | (m < 4 * 1440 + 21 * 60)]
    n = len(t)
    day = (t.values.astype("datetime64[D]").astype(int)) - 18000
    rough = np.exp(rng.normal(0, 0.35, day.max() - day.min() + 1))[day - day.min()]
    move = rng.normal(0, SIGMA, n) * rough
    jump = np.where(np.r_[False, np.diff(t.values) > np.timedelta64(60, "m")], rng.normal(0, 0.15, n), 0.0)
    total = np.cumsum(move + jump)
    base = 130 + np.r_[0, total[:-1]] + jump                                  # 始値
    o, c = base, base + move
    reach = lambda: np.sqrt(move ** 2 - 2 * (SIGMA * rough) ** 2 * np.log(rng.random(n)))          # 始値と終値が決まった時の、1分の中の一番高い所(ブラウン橋の式)
    h, l = (o + c + reach()) / 2, (o + c - reach()) / 2
    d = dict(BidOpen=o, BidHigh=h, BidLow=l, BidClose=c)
    d.update({k.replace("Bid", "Ask"): v + SPREAD for k, v in list(d.items())})
    return pd.DataFrame(dict(t=t, **d))


def plant(q, bars, rows):
    """入りの後に、入る向きの力を足した値段と入り。値段の表も入りも同じだけずらす(入る所は変えない)。"""
    t, drift = q["t"], np.zeros(len(q["t"]))
    pos = [int(np.searchsorted(t, r["time"])) for r in rows]
    for r, k in zip(rows, pos):
        drift[k:k + PLANT_MIN] += r["sign"] * PLANT * abs(r["entry"] - r["stop"]) / PLANT_MIN
    end = np.cumsum(drift)
    begin = np.r_[0, end[:-1]]
    p = {k: v if k == "t" else v + (begin if k[1] == "o" else end if k[1] == "c" else (begin + end) / 2) for k, v in q.items()}
    for s in "ba":
        p[s + "h"], p[s + "l"] = np.max([p[s + x] for x in "ohc"], axis=0), np.min([p[s + x] for x in "olc"], axis=0)
    moved = {}
    for tf in ("M1", "M5", "M15"):
        d = bars[tf].copy()
        k = np.searchsorted(t, d.end.values) - 1
        j = np.searchsorted(t, d.t.values)
        d["o"], d["c"] = d.o + begin[j], d.c + end[k]
        d["h"], d["l"] = d.h + np.maximum(begin[j], end[k]), d.l + np.minimum(begin[j], end[k])
        moved[tf] = d
    out = []
    for r, k in zip(rows, pos):
        out.append({**r, **{x: r[x] + begin[k] for x in ("entry", "stop", "goal", "level")}})
    return p, moved, out


def measure(rng, market, rows, draws):
    """1回ずつの損益(費用込み)と、比べる相手の合計と数。report.py と同じ部品で計算する。"""
    waves = arith.wave_ids(rows)
    real = arith.settle_all(market.q, rows)
    sets = arith.controls(rng, market, rows, waves, draws)
    out = dict(r=arith.cost_r(real, 0).tolist(), wave=waves.tolist(), week=arith.week_of([r["time"] for r in rows]).tolist())
    for name, key in zip(arith.CONTROLS, KEYS):
        m = np.array([arith.cost_r(s, 0) for s in sets[name]])
        out[key] = (np.nansum(m, axis=0) / draws).tolist()                       # 1組あたりの損益の合計と、入った数
        out[f"{key}_n"] = np.isfinite(m).mean(0).tolist()
    return out


def one(job):
    seed, folder, draws, names = job
    f = Path(folder) / f"seed_{seed}.json"
    if f.exists():
        return
    V.V["A02"] = f"{START},{END}"
    d = walk(seed)
    data._read = lambda cols: d[["t", *cols]].copy()
    data.pd = type("NoPrices", (), {"__getattr__": lambda s, k: getattr(pd, k), "read_csv": staticmethod(lambda p, *a, **k: pd.read_csv(p, *a, **k) if Path(p).name == "calendar.csv" else refuse())})()
    folder_ = Path(folder) / f"cache_{seed}"
    folder_.mkdir(parents=True, exist_ok=True)
    data.cache_dir = lambda *a: folder_
    bars = data.build_bars()
    ctx = rules.Ctx(bars)
    per = {k: {} for k in run.TARGETS}
    for n in names:
        pairs = {}
        got, _ = run.evaluate(bars, ctx, n, pairs)
        for k in run.TARGETS:
            per[k][n] = pd.DataFrame(got[k])
    q = dict(t=d.t.values, **{k: d[c].values for k, c in report.QUOTES.items()})
    rng = np.random.default_rng(seed + 10 ** 6)
    out = []
    for k in run.TARGETS:
        pooled = choose.pool(per[k])
        for way in report.WAYS:
            t = pooled[pooled.etype == way] if len(pooled) else pooled
            if len(t) < 5:
                continue
            rows = report.to_rows(t)
            tag = dict(seed=seed, target=k, way=way)
            out.append(dict(tag, kind="力なし", **measure(rng, report.Market(q, bars, ctx), rows, draws)))
            zero = {a: (q["b" + a[1]] if a[0] == "a" else v) for a, v in q.items()}
            out.append(dict(tag, kind="力なし・差ゼロ", **measure(rng, report.Market(zero, bars, ctx), rows, 4)))
            p, moved, shifted = plant(q, bars, rows)
            out.append(dict(tag, kind="力あり", **measure(rng, report.Market(p, moved, ctx), shifted, draws)))
    f.write_text(json.dumps(out, ensure_ascii=False, default=float))
    for x in folder_.iterdir():
        x.unlink()
    folder_.rmdir()
    print(seed, len(out), flush=True)


def table(folder, group):
    """種を group 個ずつ合わせて1つの調査とみなす(1年 × group。本物の 3.5年に近い長さ)。"""
    d = [x for f in sorted(Path(folder).glob("seed_*.json"), key=lambda f: int(f.stem[5:])) for x in json.loads(f.read_text())]
    rng, rows = np.random.default_rng(1), []
    for kind in ("力なし", "力なし・差ゼロ", "力あり"):
        for cell in [(k, w) for k in run.TARGETS for w in report.WAYS] + ["全部"]:
            got = [x for x in d if x["kind"] == kind and (cell == "全部" or (x["target"], x["way"]) == cell)]
            seeds = sorted({x["seed"] for x in got})
            col = lambda x, k: np.array(x[k], float)
            row = dict(値動き=kind, 表="全部" if cell == "全部" else f"{cell[0]} {cell[1]}", 種=len(seeds), 入り=sum(int(np.isfinite(col(x, "r")).sum()) for x in got))
            every = np.concatenate([col(x, "r") for x in got])
            row["本物の平均"] = round(np.nanmean(every), 3)
            for key, name in zip(KEYS, NAMES):
                both = np.isfinite(every)
                gap, control = arith.gap_values(every[both], *(np.concatenate([col(x, k) for x in got])[both] for k in (key, f"{key}_n")))
                who = np.concatenate([np.full(len(x["r"]), x["seed"]) for x in got])[both]
                total, n = arith._sums(gap, who)                                  # 誤差は種ごとのばらつきから
                err = np.sqrt(((total - gap.mean() * n) ** 2).sum()) / n.sum()
                row[f"{name}の平均"], row[f"差÷誤差_{name}"] = round(control, 3), round(gap.mean() / err, 1)
            tests = {k: [] for k in ("平均", *NAMES)}
            low, inside = [], []
            for a in range(0, len(seeds) - group + 1, group) if cell != "全部" else ():
                part = [x for x in got if x["seed"] in seeds[a:a + group]]
                shift = lambda k: np.concatenate([np.array(x[k], int) + 100000 * x["seed"] for x in part])
                r, wave, week = np.concatenate([col(x, "r") for x in part]), shift("wave"), shift("week")
                ok = np.isfinite(r)
                for name, key in [("平均", None), *zip(NAMES, KEYS)]:
                    x = r[ok]
                    if key:
                        x = arith.gap_values(x, *(np.concatenate([col(y, k) for y in part])[ok] for k in (key, f"{key}_n")))[0]
                    m = arith.mean_safe(x, wave[ok], week[ok], rng, boot=4000)
                    tests[name].append(m["p"] <= 0.025)
                    if name == "平均":
                        inside.append(m["lo"] <= 0 <= m["hi"])
            if cell != "全部":
                row["調査の数"] = len(inside)
                row["幅がゼロを含む%"] = round(100 * np.mean(inside), 1)
                for name, v in tests.items():
                    row[f"上と言った_{name}%"] = round(100 * np.mean(v), 1)
                row["全部で上と言った%"] = round(100 * np.mean(np.all(list(tests.values()), axis=0)), 1)
            rows.append(row)
    t = pd.DataFrame(rows)
    t.to_csv(Path(folder) / "noise_table.csv", index=False, encoding="utf-8-sig")
    print(t.set_index(["値動き", "表"]).T.to_string())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("run", "table"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--draws", type=int, default=20)
    ap.add_argument("--group", type=int, default=4)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--ladders", default=",".join(C.ladders()))
    a = ap.parse_args()
    if a.mode == "table":
        return table(a.out, a.group)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    assert not os.environ.get("SW_CUT")
    jobs = [(s, a.out, a.draws, a.ladders.split(",")) for s in range(a.seeds)]
    if a.jobs == 1:
        return [one(j) for j in jobs]
    with get_context("fork").Pool(a.jobs, maxtasksperchild=1) as p:
        p.map(one, jobs, chunksize=1)


if __name__ == "__main__":
    main()
