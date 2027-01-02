"""4回目の絵と切り落とし確認。入った後は調べない。
使い方: python3 run4.py pics / trunc 0 4 / trunc 4 8"""
import csv, json, sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import core as C
import count as N
import run as R

CHOSEN = dict(PROG_K=0.0)      # 場面の数が一番多い「1つだけゆるめた版」。成績は見ていない
N_MAX = 30
CHECKER = C.ROOT / "research_pdca/triple2_draft/round25/eye_check_checker.csv"


def judged():
    """前に誰かが絵を見て判定した MSA の場面(点検役の表と、3回目の本人の12枚)。(UTC, 向き)"""
    out = {}
    with open(CHECKER, encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            if len(row) > 8 and row[1].startswith("msa"):
                out[(pd.Timestamp(row[5]), 1 if row[6] == "買い" else -1)] = row[3]
    s = pd.read_csv(C.BUILD.parent / "msa_build3/scenes.csv", encoding="utf-8-sig")
    for i in R.every_kth(len(s), 12):
        out.setdefault((pd.Timestamp(s.utc.iat[i]).tz_localize(None), int(s.side.iat[i])), "本人のみ")
    return out


def build(raw):
    d0 = C.prepare(raw)
    rows0 = C.find(d0)
    s22 = C.select([dict(r, ext=r["h1_dow"]) for r in rows0])[0]
    N.setv(CHOSEN)
    d = C.prepare(raw)
    s = C.select(C.find(d))[0]
    N.setv({})
    return d, s, s22


def picks(s, s22):
    old = N.pairs(s22)
    new = [r for r in s if (r["time"], r["side"]) not in old]
    return new, [new[i] for i in R.every_kth(len(new), N_MAX)]


def main():
    raw = C.load_raw()
    assert raw.index.min() >= pd.Timestamp("2022-01-01") and raw.index.max() < pd.Timestamp("2025-07-01")
    d, s, s22 = build(raw)
    assert len(s22) == 22
    new, pick = picks(s, s22)
    if sys.argv[1] == "pics":
        seen = judged()
        t = pd.DataFrame(s)
        t["decided_jst"] = [R.jst(r["time"]) for r in s]
        t["in22"] = [(r["time"], r["side"]) in N.pairs(s22) for r in s]
        t["judged_before"] = [seen.get((R.jst(r["time"]).tz_convert("UTC").tz_localize(None), r["side"]), "") for r in s]
        nums = {(r["time"], r["side"]): n for n, r in enumerate(pick, 1)}
        t["pic"] = [nums.get((r["time"], r["side"]), "") for r in s]
        t.to_csv(C.BUILD / "scenes.csv", index=False, float_format="%.4f", encoding="utf-8-sig")
        for n, r in enumerate(pick, 1):
            png = R.draw(d, r, n)
            x = d["x"].copy()                      # 決めた足より後をでたらめにしても同じ絵になること
            x.iloc[r["i"] + 1:] = 999.0
            h1 = d["h1"]
            hx = h1.x.copy()
            hx.iloc[int(h1.at(np.datetime64(r["time"]))) + 1:] = 999.0
            keep, h1.x = h1.x, hx
            assert R.draw(dict(d, x=x), r, n) == png
            h1.x = keep
            (C.BUILD / "pics" / f"B{n:02d}.png").write_bytes(png)
        print("total", len(s), "kept22", int(t.in22.sum()), "new", len(new), "drawn", len(pick),
              "judged_before_in_drawn", int(((t.pic != "") & (t.judged_before != "")).sum()), "fake-future ok")
        print(t[t.pic != ""][["pic", "decided_jst", "side", "sd", "td", "judged_before"]].to_string(index=False))
    else:
        eight = R.every_kth(len(pick), 8)
        for q in eight[int(sys.argv[2]):int(sys.argv[3])]:
            r, n = pick[q], q + 1
            cut = raw[raw.index < C.to_utc(r["time"]).tz_localize(None)]
            d2, short, _ = build(cut)
            full = [R.key(a) for a in s if a["time"] <= r["time"]]
            last = [a for a in short if a["time"] == r["time"] and a["side"] == r["side"]]
            o = dict(pic=f"B{n:02d}", time=str(r["time"]), scenes=len(full), same_list=full == [R.key(a) for a in short],
                     same_pic=bool(last) and R.draw(d2, last[0], n) == (C.BUILD / "pics" / f"B{n:02d}.png").read_bytes(),
                     ends_at_decision=bool(d2["x"].index[-1] + pd.Timedelta("5min") == r["time"]),
                     minutes_removed=int(len(raw) - len(cut)))
            print(json.dumps(o), flush=True)
            with open(C.BUILD / "truncation.jsonl", "a") as f:
                f.write(json.dumps(o) + "\n")


if __name__ == "__main__":
    main()
