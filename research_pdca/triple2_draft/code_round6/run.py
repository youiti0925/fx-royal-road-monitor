"""round6: 大きい波だけ、場面の「数」を数える。勝ち負け・判断の足より後の値動きは計算しない。
使い方: python run.py        (全部の設定を走らせて scenes.csv と counts.json を作る)
        python run.py cut    (判断の足でデータを切っても同じ行になるかの確かめ)
"""
import json
import sys
from multiprocessing import Pool

import pandas as pd

sys.dont_write_bytecode = True
from common import OUT, REPO, Params
from find_scenes import find, prepare
from rules_off import AI_OFF, SOFT

A, B = ("long",), ("long", "short")
MODES = {"old": {}, "A": {"keep_sides": A}, "B": {"keep_sides": B},
         "Ar": {"keep_sides": A, "keep_redraw": True}, "Br": {"keep_sides": B, "keep_redraw": True}}
KINDS = {"main": {}, "nodaily": {"d_opposite_ok": True}, "soft": SOFT, "soft_nodaily": {**SOFT, "d_opposite_ok": True}}


def make(over):
    P = Params()
    for k, v in over.items():
        assert hasattr(P, k), k
        setattr(P, k, v)
    return P


def run(job):
    m, k = job
    P = make({**AI_OFF, **MODES[m], **KINDS[k]})
    df, _ = find(P, *prepare(P), streams=("big",))
    return job, df


def key(d):
    return set(zip(d.side, d.decision_i, d.entry_kind, d.pattern_id))


def main():
    with Pool(4) as pool:
        res = dict(pool.map(run, [(m, k) for m in MODES for k in KINDS], chunksize=1))
    old9 = pd.read_csv(REPO / "research_pdca/triple2_draft/round4/ai_off_scenes.csv")
    old9 = old9[(old9.stream == "big") & old9.enter]
    ent = {j: d[d.enter] for j, d in res.items()}
    assert key(ent["old", "main"]) == key(old9) and len(old9) == 9, "写しが前と違う"
    assert len(ent["old", "soft"]) == 29
    out = {}
    for m in MODES:
        for k in ("main", "soft"):
            e = ent[m, k]
            y = e.decision_close_utc.str[:4]
            nd = ent[m, "nodaily" if k == "main" else "soft_nodaily"]
            after = e.dow_h4 != e.side.map({"long": "上昇", "short": "下降"})
            out[f"{m}_{k}"] = dict(
                total=len(e), year={x: int((y == x).sum()) for x in ("2022", "2023", "2024", "2025")},
                buy=int((e.side == "long").sum()), sell=int((e.side == "short").sum()),
                year_side={x: [int(((y == x) & (e.side == s)).sum()) for s in ("long", "short")] for x in ("2022", "2023", "2024", "2025")},
                three=int((e.reason_count == 3).sum()), two=int((e.reason_count == 2).sum()),
                next_bar=int((e.entry_kind == "A").sum()), retest=int((e.entry_kind == "B").sum()),
                combo=e.combo.value_counts().to_dict(), patterns=int(e.pattern_id.nunique()),
                distinct_days=int(e.decision_close_utc.str[:10].nunique()),
                same_as_old9=len(key(e) & key(old9)), old9_lost=len(key(old9) - key(e)),
                against_h4=int(after.sum()), against_h4_buy=int((after & (e.side == "long")).sum()),
                daily_removed=len(key(nd) - key(e)), daily_added=len(key(e) - key(nd)), without_daily=len(nd),
                decisions=len(res[m, k]))
    (OUT / "counts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = []
    for m in ("A", "B"):
        d = ent[m, "main"].copy()
        d.insert(0, "variant", m)
        d.insert(1, "same_as_old9", [x in key(old9) for x in zip(d.side, d.decision_i, d.entry_kind, d.pattern_id)])
        rows.append(d)
    pd.concat(rows).to_csv(OUT / "scenes.csv", index=False, encoding="utf-8-sig")
    for n, c in out.items():
        print(n, json.dumps(c, ensure_ascii=False))


def cut():
    df = pd.read_csv(OUT / "scenes.csv")
    d = df[(df.variant == "B") & ~df.same_as_old9].reset_index(drop=True)
    picks = d.iloc[[int(i * (len(d) - 1) / 7) for i in range(8)]]
    P = make({**AI_OFF, "keep_sides": B})
    full, _ = find(P, *prepare(P), streams=("big",))
    cols = [c for c in full.columns if c != "scene_id"]
    for r in picks.itertuples():
        part, _ = find(P, *prepare(P, r.decision_close_utc), streams=("big",))
        want = full[full.decision_i <= r.decision_i][cols].reset_index(drop=True)
        same = want.astype(str).equals(part[cols].reset_index(drop=True).astype(str))
        print(r.decision_close_utc, r.side, len(want), len(part), "同じ" if same else "違う")


if __name__ == "__main__":
    cut() if sys.argv[1:] == ["cut"] else main()
