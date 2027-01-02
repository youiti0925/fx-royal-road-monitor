"""round7: 型の足(5分/15分) x 転換の線(要る/要らない) x 入り方(A/B) の場面の「数」を数える。
大きい波だけ。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python run.py        (cand.csv, scenes.csv, counts.json, counts.md)
        python run.py cut    (判断の足でデータを切っても同じ行になるかの確かめ)
"""
import json
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
from common import CACHE, DATA, OUT, Params, atr, load_bars
from find_scenes import find, prepare
from rules_off import AI_OFF

TFS = {"P5": 5, "P15": 15}
# 土台 = 「AIが足した決まりを外す」+ 直前の安値(高値)を割っても探す(買い・売り)
BASE = {**AI_OFF, "keep_sides": ("long", "short"),
        # 変更3: 戻りの深さはネックから ATR0.3〜1.0、戻りは2回目まで、待つ本数は全部の決まりの時と同じ(24本)
        "depth_from_neck": True, "depth_either": False, "retest_wait": 24, "retest_max": 2,
        # 変更4: 一番手前の山(谷)。飛ばさない
        "target_mode": "nearest"}


def make(tf, over=None):
    P = Params()
    for k, v in {**BASE, **(over or {})}.items():
        assert hasattr(P, k), k
        setattr(P, k, v)
    P.tf_min, P.line_tol = TFS[tf], 0.5
    assert (P.start, P.end) == ("2022-01-01", "2025-07-01")
    return P


def m15_bars(P):
    cache = CACHE / "bars_m15.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    m5 = load_bars(P)["M5"]
    g = m5.groupby(m5.t.dt.floor("15min"), sort=True)
    d = pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last()})
    t = d.index
    d = d.reset_index(drop=True)
    d.insert(0, "t", t.values)
    d["end"] = (t + pd.Timedelta("15min")).values
    d["atr"] = atr(d, P.atr_n, P.atr_simple)
    pd.to_pickle(d, cache)
    return d


def load(tf, P, until=None):
    """型の足を bars["M5"] の場所に入れる(find_scenes はこの足で型・ATR・入る足を見る)。"""
    import find_scenes as fs
    orig = fs.load_bars
    if tf == "P15":
        def swapped(p):
            b = orig(p)
            b["M5"] = m15_bars(p)
            return b
        fs.load_bars = swapped
    try:
        return fs.prepare(P, until)
    finally:
        fs.load_bars = orig


def candidates(tf, over=None, until=None):
    P = make(tf, over)
    df, _ = find(P, *load(tf, P, until), streams=("big",))
    mins = TFS[tf]
    close = pd.to_datetime(df.decision_open_utc) + pd.Timedelta(minutes=mins)
    df["decision_close_utc"] = close.astype(str)
    df.insert(0, "ptf", tf)
    df["pat_hours"] = (df.pat_bars * mins / 60).round(2)
    df["stop_pips"] = ((df.entry - df.stop).abs() * 100).round(1)
    df["ratio"] = ((df.target - df.entry) / (df.entry - df.stop)).round(2)
    return df.sort_values(["decision_i", "side", "entry_kind", "pattern_id"]).reset_index(drop=True)


def once(d):
    """変更5: 同じ時刻・同じ向きは1回(AとBが重なれば A を残す)。"""
    return d.sort_values(["decision_i", "side", "entry_kind"]).drop_duplicates(["decision_i", "side"])


def pick(c, line, col="line_ok"):
    d = c[(c.other == "") & c.band_ok & c.rr_ok]
    if line:
        d = d[d[col]]
    return once(d)


def stats(d):
    y = d.decision_close_utc.str[:4]
    med = lambda s: None if not len(s) else round(float(s.median()), 2)
    return dict(total=len(d), A=int((d.entry_kind == "A").sum()), B=int((d.entry_kind == "B").sum()),
                year={k: int((y == k).sum()) for k in ("2022", "2023", "2024", "2025")},
                buy=int((d.side == "long").sum()), sell=int((d.side == "short").sum()),
                hours=med(d.pat_hours), height=med(d.height_pips), stop=med(d.stop_pips), ratio=med(d.ratio),
                pullbacks=int(len(d.drop_duplicates(["side", "fib_end_utc"]))))


def flags(c, line):
    """落とす理由ごとの「通る」の列。"""
    f = {"勢いの足の決まり": ~c.other.str.contains("確認足"), "日足・週足の壁の決まり": ~c.other.str.contains("壁"),
         "急な動き・158円の決まり": ~c.other.str.contains("急変|158"), "型が押しの底を含む(帯の中)": c.band_ok.astype(bool),
         "利確まで2倍以上": c.rr_ok.astype(bool)}
    if line:
        f["転換の線がある"] = c.line_ok.astype(bool)
    return f


def without(c, line):
    """決まりを1つだけ外した時の数(どれが落としているかを見る)。"""
    f = flags(c, line)
    out = {}
    for drop in f:
        m = np.ones(len(c), bool)
        for n, v in f.items():
            if n != drop:
                m &= v.values
        d = once(c[m])
        out[drop] = [int((d.entry_kind == "A").sum()), int((d.entry_kind == "B").sum())]
    return out


def funnel(c, kind, line):
    d = c[c.entry_kind == kind] if kind else c
    steps = [("首を抜けて入る形になった(向きも合う)", len(d))]
    d = d[d.other == ""]
    steps.append(("前からの決まり(勢いの足・急な動き・158円・日足週足の壁)", len(d)))
    base = d
    d = d[d.in_band]
    steps.append(("変更1a 押しの底が帯の中(50%〜78.6%)", len(d)))
    d = d[d.band_ok]
    steps.append(("変更1b 型がその底を含む", len(d)))
    if line:
        d = d[d.line_ok]
        steps.append(("変更6 線がある", len(d)))
    d = d[d.rr_ok]
    steps.append(("変更4 利確までが損切りの2倍以上", len(d)))
    d = once(d)
    steps.append(("変更5 同じ時刻は1回", len(d)))
    alone = dict(change1_alone=int((~base.band_ok).sum()), change4_alone=int((~base.rr_ok).sum()), base=len(base))
    return steps, alone


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m15_bars(make("P15"))
    with Pool(2) as pool:
        res = dict(zip(TFS, pool.map(candidates, list(TFS))))
    allc = pd.concat(res.values(), ignore_index=True)
    allc.to_csv(OUT / "cand.csv", index=False, encoding="utf-8-sig")
    out, scenes = {}, []
    for tf, c in res.items():
        for line in (True, False):
            name = f"{tf}_line{'on' if line else 'off'}"
            d = pick(c, line)
            s = stats(d)
            s["by_kind"] = {k: stats(d[d.entry_kind == k]) for k in ("A", "B")}
            s["funnel"] = {k or "all": funnel(c, k, line) for k in ("", "A", "B")}
            s["without_one"] = without(c, line)
            for col in ("rr_raw", "rr_unbroken"):
                alt_c = c.assign(rr_ok=c[col].astype(float) >= 2.0)
                s["target_" + col] = stats(pick(alt_c, line))
            if line:
                s["strict_line"] = stats(pick(c, True, "line_strict"))
            out[name] = s
            d = d.copy()
            d.insert(0, "combo_name", name)
            scenes.append(d)
    pd.concat(scenes).to_csv(OUT / "scenes.csv", index=False, encoding="utf-8-sig")
    # 読み方の違いで数がどう変わるか(参考。選ばない)
    with Pool(2) as pool:
        alt = pool.starmap(candidates, [(tf, {"depth_from_neck": False}) for tf in TFS])
    for tf, c in zip(TFS, alt):
        for line in (True, False):
            name = f"{tf}_line{'on' if line else 'off'}"
            out[name]["depth_from_high"] = stats(pick(c, line))
    (OUT / "counts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for n, s in out.items():
        print(n, {k: v for k, v in s.items() if k not in ("funnel", "by_kind", "strict_line", "depth_from_high")})
        for k in ("A", "B"):
            print("  ", k, s["by_kind"][k])
        print("   funnel", s["funnel"]["all"])
        print("   without", s["without_one"])
        print("   target raw/unbroken", s["target_rr_raw"]["total"], s["target_rr_unbroken"]["total"])
        print("   strict", s.get("strict_line", {}).get("total"), "depth_from_high", s["depth_from_high"]["total"], s["depth_from_high"]["B"])


def cut():
    df = pd.read_csv(OUT / "cand.csv")        # 通る場面がほぼ無いので、表の全部の行から選ぶ
    for tf in TFS:
        d = df[(df.ptf == tf) & df.band_ok].reset_index(drop=True)
        full = candidates(tf)
        cols = [c for c in full.columns if c != "scene_id"]
        for i in sorted({0, len(d) // 3, 2 * len(d) // 3, len(d) - 1}):
            r = d.iloc[i]
            part = candidates(tf, until=r.decision_close_utc)
            want = full[full.decision_i <= r.decision_i][cols].reset_index(drop=True)
            norm = lambda x: x.apply(lambda v: v.astype(float) if v.dtype.kind in "iu" else v).astype(str)
            same = norm(want).equals(norm(part[cols].reset_index(drop=True)))
            print(tf, r.decision_close_utc, r.side, len(want), len(part), "同じ" if same else "違う")


if __name__ == "__main__":
    cut() if sys.argv[1:] == ["cut"] else main()
