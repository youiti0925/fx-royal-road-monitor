"""lines_small.py の結果を表にする。"""
import sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; OUT = HERE.parent
sys.path.insert(0, str(HERE.parents[2] / "small_wave/code"))
import pandas as pd
import choose
from lines_small import MODES
got = pickle.load(open(sys.argv[1], "rb"))
rows = pd.DataFrame([x for _, _, r, _ in got for x in r])
K = ["ladder", "time", "side", "etype", "form"]
key = lambda d: set(map(tuple, d[K].values))
res, flat = [], []
for tg in ("far", "near"):
    base = choose.pool({n: b[tg] for n, b, _, _ in got})
    d = base[K].merge(rows[rows.target == tg], on=K); assert len(d) == len(base)
    add = lambda what, n: res.append(dict(target=tg, what=what, entries=int(n), all=len(d)))
    add("一覧の入り", len(d))
    z = d.z
    cs = z.map(lambda q: [x for x in q["slant"] if x["counted"]]); st = z.map(lambda q: q["strong"]); fl = z.map(lambda q: q["flip"])
    draw = z.map(lambda q: q["slant"])
    any_ = lambda col, f: col.map(lambda q: any(f(x) for x in q)).sum()
    add("斜めの線が引けた(どれかの足)", (draw.map(len) > 0).sum())
    add("斜めの線が値段の逆側にある(どれかの足。コードは根拠に数えていない)", any_(draw, lambda x: x["wrong_side"]))
    add("引けた斜めの線が全部、逆側", draw.map(lambda q: len(q) > 0 and all(x["wrong_side"] for x in q)).sum())
    add("斜めの線を根拠に数えた", (cs.map(len) > 0).sum())
    add(" うち 端の2点の間で実体を横切る線あり", any_(cs, lambda x: x["bodies_between"] > 0))
    add(" うち 端の2点の間で終値がATR×0.3以上割れた線あり", any_(cs, lambda x: x["closed_under_between"] > 0))
    add(" うち 2点目の後に終値でATR×0.3以上割れた線あり", any_(cs, lambda x: x["closed_under_after"] > 0))
    add(" うち 上と同じで次の足も続いた(K28の全部)", any_(cs, lambda x: x["k28_break_after"] > 0))
    add(" うち 割れたまま(戻していない)線あり", any_(cs, lambda x: x["still_broken"]))
    add(" うち 3回以上割れた線あり", any_(cs, lambda x: x["worn"] >= 3))
    add(" うち 所有者のタッチ2回に足りない線あり", any_(cs, lambda x: x["inner"] < 2))
    add(" うち 押しの底から ATR×0.5 より離れた線だけ", cs.map(lambda q: len(q) > 0 and all(abs(x["dist_low_atr"]) > .5 for x in q)).sum())
    add(" うち 押しの底から ATR×3 より離れた線だけ", cs.map(lambda q: len(q) > 0 and all(abs(x["dist_low_atr"]) > 3 for x in q)).sum())
    add("3回以上止まった値段(損切りの所)を根拠に数えた", (st.map(len) > 0).sum())
    add(" うち 止まった値段の真ん中が入る値段の逆側", any_(st, lambda x: x["wrong_side"]))
    add(" うち 割れたまま", any_(st, lambda x: x["still_broken"]))
    add(" うち 3回以上割れた(ATR×0.3で数える)", any_(st, lambda x: x["breaks"] >= 3))
    add(" うち どの足で見ても3回以上割れた", st.map(lambda q: len(q) > 0 and all(x["breaks"] >= 3 for x in q)).sum())
    add("役目が逆の線を根拠に数えた", (fl.map(len) > 0).sum())
    add(" うち 値段の逆側(入る値段が帯の下)あり", any_(fl, lambda x: x["wrong_side"]))
    add(" うち 値段が帯の中の線あり", any_(fl, lambda x: x["inside"]))
    add(" うち 割れたままあり", any_(fl, lambda x: x["still_broken"]))
    add(" うち 良い線(逆側でも割れたままでもない)が1本も無い", fl.map(lambda q: len(q) > 0 and not any(not x["wrong_side"] and not x["still_broken"] for x in q)).sum())
    add(" うち どれも3回以上割れた", fl.map(lambda q: len(q) > 0 and all(x["breaks"] >= 3 for x in q)).sum())
    only = lambda a, b, c: sum(bool(x) and not y and not w for x, y, w in zip(a, b, c))
    sh = d.form == "SH"
    add("根拠の線が 斜めの線だけ(旗・三角を除く)", (pd.Series([bool(x) and not y and not w for x, y, w in zip(cs, st, fl)]) & ~sh).sum())
    add("根拠の線が 止まった値段だけ(旗・三角を除く)", (pd.Series([bool(y) and not x and not w for x, y, w in zip(cs, st, fl)]) & ~sh).sum())
    add("旗・三角で、抜けた自分の線だけが根拠の線(A100)", (pd.Series([not x and not y and not w for x, y, w in zip(cs, st, fl)]) & sh).sum())
    hs = d[d.form == "HS"]
    add("三尊", len(hs)); add(" うち 首の線を右の肩より前に終値でATR×0.3以上抜けていた", (hs.neck_broken_early > 0).sum())
    add(" うち 首の線が2点の間で実体を横切る", (hs.neck_bodies > 0).sum())
    for m in MODES:
        k = d[f"keep_{m}"]
        add(f"数え直し[{m}] 同じ入りのうち残る", (k == "ok").sum())
        p = choose.pool({n: a[m][tg] for n, _, _, a in got}); add(f"数え直し[{m}] 一覧を選び直した数", len(p))
        res[-1]["note"] = str(p.etype.value_counts().to_dict()); res[-2]["note"] = str(k[k != "ok"].value_counts().to_dict())
    for r in d.itertuples():
        b = dict(target=tg, **{c: getattr(r, c) for c in K}, axes=r.axes, five=r.five, neck_broken_early=getattr(r, "neck_broken_early", None), **{f"keep_{m}": getattr(r, f"keep_{m}") for m in MODES})
        for kind in ("slant", "strong", "flip"):
            for x in r.z[kind]:
                flat.append(dict(b, line=kind, **x))
        if not any(r.z.values()):
            flat.append(dict(b, line="none"))
t = pd.DataFrame(res); t.to_csv(OUT / "lines_small_counts.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(flat).to_csv(OUT / "lines_small_detail.csv", index=False, encoding="utf-8-sig", float_format="%.4f")
print(t.pivot_table(index="what", columns="target", values="entries", sort=False).to_string()); print(t[t.note.notna()][["target", "what", "note"]].to_string())
