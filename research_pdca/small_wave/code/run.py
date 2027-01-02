"""小さい波の入りを1分足から作る。成績は計算しない。
    python run.py [--jobs 4] [--out ../data] [--ladders S1,S2]
出力(--out): entries_by_ladder.csv(足の組ごと)、pool.csv(組をまたいで1時間あけ)、funnel.csv(落ちた決まりの数)、counts.csv(回数の表)。
利確の線は2つの版(列 target: near=近い線、far=波の端)。抜けと戻りは別々に数える(列 etype)。"""
import argparse
import hashlib
import os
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
import values as V

# 候補の作り方を変える数字(これが同じなら候補は使い回せる)
GEN = {"line": "A03 A06 A07 A08 A12 A14 A15 A16 A17 A18 A19 A20 A23 A24 A25 A26 A27 A28 A29 A30 A31 A33 A34 A36 A37 A38 A39 A97 A122 A123 A128 A133 A22 A134 A135 A136 A137 A138".split(),
       "hs": "A03 A06 A07 A08 A12 A14 A15 A16 A17 A18 A19 A21 A33 A34 A36 A37 A38 A39 A44 A45 A46 A97 A122 A123 A128 A133 A134 A135 A136 A137 A138".split()}
TARGETS = ("near", "far")
CODE = ("candidates.py", "structure.py", "shapes.py", "data.py")
COLS = ("target", "ladder", "side", "etype", "form", "shape_name", "time", "entry", "stop", "goal", "goal_name", "goal_time", "level", "wave_start",
        "wave_end", "retrace", "brk_retrace", "lastleg_start", "lastleg_retrace",
        "ret_no", "depth_atr", "i", "low_i", "ref_i", "axes", "axis_a", "axis_b", "axis_c", "five", "dow_wave", "ma", "osc",
        "confirm", "rev_i", "rev_kind", "rev_time", "dir_w", "dir_d", "dir_h4", "dir_h1", "h1_against", "week_name", "day_name", "wall_atr",
        "wall_before_goal", "goal_passed", "no_ind_ok", "ret_ideal", "build_lows", "build_squeeze", "rr", "stop_pips", "stop_pips_m5", "target_pips", "spread_pips",
        "stop_name", "entry_strategy", "zone_name", "fundamentals", "in_prime", "b_pattern", "triple_as_written", "day_range", "higher_split",
        "dow_w", "dow_d", "dow_h4", "dow_h1", "dow_wave_name", "dow_entry_name", "candle", "rev_candle", "lines_lost", "lines_count",
        "eight_higher", "eight_dow", "eight_level", "eight_shape", "eight_candle", "eight_indicator", "eight_fund", "eight_stop", "eight_against")
STATE = {"up": "上", "down": "下", "range": "レンジ", "unknown": "不明"}


def rule_id():
    """決まりのコードと値の印。打ち切り試験が今のコードの物かを report.py が確かめるため。"""
    files = [HERE / f for f in ("data.py", "structure.py", "shapes.py", "candidates.py", "rules.py", "choose.py", "run.py", "values.py")]
    return hashlib.sha1(b"".join(f.read_bytes() for f in files) + repr(sorted((k, v) for k, v in V.V.items() if k[0] == "A")).encode()).hexdigest()[:12]


def gen_key(name, family):
    code = "".join((HERE / f).read_text(encoding="utf-8") for f in CODE)
    val = "|".join(f"{k}={V.text(k)}" for k in GEN[family])
    return hashlib.sha1((name + family + val + code + data.PAIR).encode()).hexdigest()[:12]


def candidates_of(bars, name, pairs):
    """足の組の候補(次の足の行, 戻りの行)。キャッシュする。"""
    out = []
    for family in ("line", "hs"):
        f = data.cache_dir() / f"cand_{name}_{family}_{gen_key(name, family)}.pkl"
        if f.exists():
            out.append(pickle.loads(f.read_bytes()))
            continue
        if name not in pairs:
            pairs[name] = C.Pair(bars, name)
        got = C.generate(pairs[name], C.scan_times(pairs[name]), family)
        tmp = f.with_suffix(f".{os.getpid()}")
        tmp.write_bytes(pickle.dumps(got))
        tmp.replace(f)
        out.append(got)
    (n1, r1), (n2, r2) = out
    rows = n1 + r1 + n2 + r2
    rows.sort(key=lambda r: (r["time"], r["side"], r["form"], r["etype"]))
    return rows


def evaluate(bars, ctx, name, pairs=None):
    """({利確の版: 数える入りの行}, 落ちた決まりの数)。
    決まりは波の端(far)の利確で見る。近い線は波の端より必ず近いので、通った行の中から、近い線でも A87 倍以上の物を選べばよい。"""
    pairs = {} if pairs is None else pairs
    rows = candidates_of(bars, name, pairs)
    if name not in pairs:
        pairs[name] = C.Pair(bars, name)
    P = pairs[name]
    funnel, passed = {"candidates": len(rows)}, []
    for r in rows:
        why = rules.judge(ctx, P, r)
        if why:
            funnel[why] = funnel.get(why, 0) + 1
        else:
            passed.append(r)
    funnel["passed_rows"] = len(passed)
    out = {}
    for target in TARGETS:
        rows = []
        for r in passed:
            goal, name_, when = C.near_line(P, r) if target == "near" else (r["wave_end"], "波の端", str(pd.Timestamp(P.D[r["s"]].times[r["end_i"]])))
            x = dict(r, target=target, goal=goal, goal_name=name_, goal_time=when, _row=len(rows))
            if (goal - r["entry"]) * r["s"] >= (V.num("A87") - rules.EPS) * (r["entry"] - r["stop"]) * r["s"]:
                rows.append(x)
        funnel[f"{target}_rr_ok"] = len(rows)
        d = choose.select(pd.DataFrame(rows), bars[P.entry].t.values)
        out[target] = [rows[i] for i in d["_row"]] if len(d) else []
        for e in ("抜け", "戻り"):
            funnel[f"{target}_{e}"] = sum(r["etype"] == e for r in out[target])
    return out, funnel


def record(bars, ctx, name, rows, pairs, spread):
    """選んだ入りに、記録の列を足す(週足・日足・4時間足・1時間足の向きは全部の行に。0 = 不明)。"""  # K07
    if not rows:
        return pd.DataFrame(columns=list(COLS))
    if name not in pairs:
        pairs[name] = C.Pair(bars, name)
    P = pairs[name]
    h1 = rules.direction_table(bars, "H1")                  # 1時間足の向き(記録だけ。決まりには使わない)
    dow = {tf: ctx.dow_names(tf) for tf in ("H4", "H1", P.wave)}
    out = []
    for r in rows:
        why, info = rules.judge(ctx, P, r, explain=True)
        assert why is None
        x = dict(r, **info)
        s, t, T = x["s"], x["i"], pd.Timestamp(x["time"]).to_datetime64()
        n = int(h1[0].searchsorted(T, side="right"))
        x["dir_h1"] = int(h1[1][n - 1]) * s if n else 0                                           # K07
        D, wall = P.D[s], ctx.wall_price(s, T, P.D[s].c[t])
        x["wall_atr"] = float((wall - D.c[t]) / D.a[t])                 # 丸めるのは8項目の判定の後(K47)
        x["h1_against"] = x["dir_h1"] == -1                                                       # 列だけ。止めない
        for col, tf in (("week_name", "W"), ("day_name", "D")):                                    # 「レンジ」と「不明」を分ける
            k = ctx.closed(tf, T)
            x[col] = STATE[ctx.dow[tf][0][k - 1]] if k else "不明"
        x["wall_before_goal"] = bool(wall < s * x["goal"])
        k = int(D.times.searchsorted(pd.Timestamp(x["goal_time"]).to_datetime64()))
        x["goal_passed"] = bool(D.h[k:t + 1].max() > s * x["goal"] + 1e-9)                         # 近い線の山を、入る前に一度越えていたか
        x["no_ind_ok"] = x["five"] - int(x["ma"] == 1) - int(x["osc"] == 1) >= V.whole("A74")      # 指標を切っても5軸の下限に届くか(列だけ)
        no, lo, hi = V.nums("B14")
        x["ret_ideal"] = bool(x["ret_no"] <= no and lo <= x["depth_atr"] <= hi) if x["etype"] == "戻り" else None
        x["build_lows"], x["build_squeeze"] = rules.buildup(D, x["break_i"] if x["etype"] == "戻り" else t - 1)
        x["shape_name"] = rules.shape_name(D, x)
        x["rev_time"] = str(pd.Timestamp(D.tend[x["rev_i"]])) if x["rev_i"] is not None else ""
        x["lastleg_start"], x["lastleg_retrace"] = C.last_leg(P, x)
        m5 = bars["M5"].atr.values[ctx.closed("M5", T) - 1]
        # 構造の値段 = 損切り + ATR×A18。そこから M5 の ATR で置き直した時の幅
        base = x["s"] * x["stop"] + V.num("A18") * D.a[t] if x["stop_name"] == "反対側の線の外" else D.l[x["ref_i"]]
        x["stop_pips_m5"] = round(float(D.c[t] - base + V.num("A18") * m5) / data.PIP, 1)
        x.setdefault("brk_retrace", None)
        if x["brk_retrace"] is None:
            x["brk_retrace"] = x["retrace"]
        s = x["s"]
        x["rr"] = round((x["goal"] - x["entry"]) / (x["entry"] - x["stop"]), 4)
        x["stop_pips"] = round((x["entry"] - x["stop"]) * s / data.PIP, 1)
        x["target_pips"] = round((x["goal"] - x["entry"]) * s / data.PIP, 1)
        x["spread_pips"] = round(float(spread[1][spread[0].searchsorted(pd.Timestamp(x["time"]).to_datetime64()) - 1]), 2)
        lo, hi = V.nums("A33"), V.num("A34")
        x["entry_strategy"] = "retest" if x["etype"] == "戻り" else "breakout"                     # K43
        x["zone_name"] = f"{P.wave}足の波の戻り帯({100 * V.num('A33'):g}〜{100 * V.num('A34'):g}%)"   # K09
        x["fundamentals"] = "未収集"                                                              # K01: 元データが無い
        pl, ph = V.nums("A126")
        x["in_prime"] = bool(pl - rules.EPS <= x["retrace"] <= ph + rules.EPS)                    # K31: 資料の帯だけ(記録)
        x["b_pattern"] = bool(x["form"] != "SH" and x["axis_b"])                                  # K29: 資料の反転の形(二番底・三回・三尊)だけ
        x["triple_as_written"] = bool(x["in_prime"] and x["b_pattern"] and x["axis_c"])           # K29
        x["day_range"] = x["day_name"] == STATE["range"]                                          # K11: 日足がレンジの組
        dirs = [x["dir_w"], x["dir_d"], x["dir_h4"], x["dir_h1"]]
        x["higher_split"] = 1 in dirs and -1 in dirs                                              # K12: 上の足どうしが食い違う組
        x["dow_w"], x["dow_d"] = x["week_name"], x["day_name"]
        for col, tf in (("dow_h4", "H4"), ("dow_h1", "H1"), ("dow_wave_name", P.wave)):           # K13: HH/HL式の分類(記録)
            k = ctx.closed(tf, T)
            x[col] = STATE[dow[tf][k - 1]] if k else "不明"
        k = ctx.closed(P.entry, T)                                                                # K13: 入る足の分類(直近3000本)
        x["dow_entry_name"] = STATE[rules.S.dow_states(ctx.bars[P.entry].iloc[max(0, k - 3000):k], V.whole("A12"))[0][-1]] if k else "不明"
        x["candle"] = rules.candle_names(D, t, s)                                                 # K41
        x["rev_candle"] = rules.candle_names(D, x["rev_i"], s) if x["rev_i"] is not None else ""  # K41
        x["lines_count"], x["lines_lost"] = rules.line_counts(ctx, s, T)                          # K20
        x.update(rules.eight_items(x, D, t))                                                      # K47
        x["wall_atr"] = round(x["wall_atr"], 2)
        out.append(x)
    return pd.DataFrame(out).reindex(columns=list(COLS))


def one(name):
    t0 = time.time()
    bars = data.load_bars()
    ctx, pairs = rules.Ctx(bars), {}
    d, funnel = evaluate(bars, ctx, name, pairs)
    spread = data.spread_table()
    d = {k: record(bars, ctx, name, rows, pairs, spread) for k, rows in d.items()}
    print(name, funnel, f"{time.time() - t0:.0f}s", flush=True)
    return name, d, funnel


def build(names, jobs=4):
    """{利確の版: {組: 入りの表}}, {組: 落ちた数}。長い組から先に回す。"""
    data.load_bars()
    slow = {"P05": 0, "S3": 1, "S4": 2, "P15": 3, "S2": 4, "S1": 5, "S6": 6}
    todo = sorted(names, key=lambda n: slow.get(n, 9))
    if jobs > 1:
        with get_context("fork").Pool(jobs) as p:
            got = p.map(one, todo, chunksize=1)
    else:
        got = [one(n) for n in todo]
    return {k: {n: d[k] for n, d, _ in got} for k in TARGETS}, {n: f for n, _, f in got}


def counts(per, pooled):
    """回数の表(利確の版 × 入り方 × 足の組)。"""
    rows = []
    for k in per:
        for e in ("抜け", "戻り"):
            row = dict(target=k, etype=e, **{n: int((d.etype == e).sum()) if len(d) else 0 for n, d in per[k].items()})
            p = pooled[k]
            rows.append(dict(row, 組の合計=sum(v for a, v in row.items() if a in per[k]), まとめ=int((p.etype == e).sum()) if len(p) else 0))
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out", default=str(data.STUDY / "data"))
    ap.add_argument("--ladders", default=",".join(C.ladders()))
    a = ap.parse_args(argv)
    per, funnels = build(a.ladders.split(","), a.jobs)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    order = [n for n in V.words("A83") if n in funnels]
    parts = [per[k][n] for k in TARGETS for n in order if len(per[k][n])]
    pd.concat(parts, ignore_index=True).to_csv(out / "entries_by_ladder.csv", index=False, encoding="utf-8-sig")
    pooled = {k: choose.pool(per[k]) for k in TARGETS}
    pd.concat(pooled.values(), ignore_index=True).to_csv(out / "pool.csv", index=False, encoding="utf-8-sig")
    t = counts({k: {n: per[k][n] for n in order} for k in TARGETS}, pooled)
    t.to_csv(out / "counts.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([dict(ladder=n, **funnels[n]) for n in order]).fillna(0).to_csv(out / "funnel.csv", index=False, encoding="utf-8-sig")
    print(t.to_string(index=False))


if __name__ == "__main__":
    main()
