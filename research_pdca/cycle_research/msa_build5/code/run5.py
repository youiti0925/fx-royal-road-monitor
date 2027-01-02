"""python run5.py <通貨>  → table_<通貨>.csv / scenes_<通貨>.csv(ドル円は条件の表も)。回数だけ。"""
import sys
sys.dont_write_bytecode = True
import pandas as pd
import m5 as M
C = M.C

pair = sys.argv[1]
raw = M.load(pair)
d = M.prepare(raw, pair)
cache = {}
V = lambda on, **kw: M.version(d, on, cache=cache, **kw)


def swap(on, a, b=None):
    return tuple((b if k == a else k) for k in on if not (k == a and b is None))


f1 = swap(M.BASE, "h4_old", "h4_m166")
f2 = f1 + ("d_ok",)
f3 = swap(f2, "swing_wick", "swing_close")
f4 = f3 + ("k28",)
STEPS = [("0 残した版(4回目288本)", M.BASE), ("1 4時間足をM166の式に", f1), ("2 +日足が逆でない(K08, M166の式)", f2),
         ("3 +1時間の谷は終値で割れたか(K14)", f3), ("4 +抜けはATR0.3と次の足(K28) = 直した版", f4)]
AI = ("ext", "prog", "swing_close", "stop10", "per_top", "gap")
MAT = tuple(k for k in f4 if k not in AI)
OFF = dict(PUSH_MIN=1, FIRST_ONLY=False)
if pair == "USDJPY":
    # 再現: 元の core と同じ一覧になること
    orig = C.select(C.find(C.prepare(C.load_raw())))[0]
    mine = V(M.BASE)
    k = lambda s: [(r["time"], r["side"], round(float(r["entry"]), 5), round(float(r["stop"]), 5)) for r in s]
    assert len(orig) == 31 and k(orig) == k(mine), (len(orig), len(mine))
    print("再現 31 一致")
tab = [M.stats(n, V(on)) for n, on in STEPS]
ret = V(f4, retest=True)
both = sorted(V(f4) + ret, key=lambda r: r["time"])
tab += [M.stats("別記録: 戻りの入り(M162 Q5)", ret), M.stats("直した版+戻り(合わせた数)", both),
        M.stats("AIだけの絞りを全部外す(資料の決まりは残す)", V(MAT, **OFF)),
        M.stats("AIだけ全部外す+戻り", sorted(V(MAT, **OFF) + V(MAT, retest=True, **OFF), key=lambda r: r["time"])),
        M.stats("AIだけ全部外す(最初の抜けだけは残す)", V(MAT, PUSH_MIN=1)),
        M.stats("参考: 直した版+週足も逆でない(K08、大きい版と同じ)", V(f4 + ("w_ok",)))]
if pair == "USDJPY":
    tab += [M.stats("感度: K28 の 0.3ATR だけ(次の足なし)", V(f4, NEXT=False)),
            M.stats("感度: K28 の次の足だけ(0.3ATRなし)", V(f4, MARG=False)),
            M.stats("感度: 直した版で、抜け直しも認める(最初の抜けだけを外す)", V(f4, FIRST_ONLY=False))]
t = pd.DataFrame(tab)
t.insert(1, "pair", pair)
t["note"] = "" if pair == "USDJPY" else M.NOTE
t.to_csv(M.OUT / f"table_{pair}.csv", index=False, encoding="utf-8-sig")
print(t.drop(columns=["note"]).to_string(index=False))

if pair == "USDJPY":
    sc = []
    for name, rows in (("残した版31", V(M.BASE)), ("直した版", V(f4)), ("戻り", ret), ("AI絞りなし", V(MAT, **OFF))):
        sc += [dict(version=name, side="long" if r["side"] == 1 else "short", etype=r["etype"], time=str(M.utc(r)),
                    entry=abs(round(float(r["entry"]), 3)), stop=abs(round(float(r["stop"]), 3)), target=abs(round(float(r["target"]), 3)),
                    stop_pips=round(float(r["sd"]), 1), target_pips=round(float(r["td"]), 1)) for r in rows]
    pd.DataFrame(sc).to_csv(M.OUT / "scenes.csv", index=False, encoding="utf-8-sig")
    # 条件を1つだけ外す/ゆるめる
    CONDS = [("4時間足の向き = M166の式", "資料(K15)+所有者(M166)", "h4_m166", None),
             ("日足がはっきり逆でない", "資料(K08)+所有者(M162 Q9)。式の持ち込みはAI", "d_ok", None),
             ("抜けは ATR×0.3 以上 + 次の足", "資料(K28)", "k28", None),
             ("利確÷損切り 2以上", "資料(K56)", "rr2", None),
             ("波の先が直近288本で一番", "AIの仮定", "ext", None),
             ("3日で日足ATR1本分進んでいる", "AIの仮定", "prog", None),
             ("押しの底の後も1時間の谷を終値で割っていない", "AIの仮定(割れの見方は資料K14)", "swing_close", None),
             ("損切り10pips以上", "AIの仮定", "stop10", None),
             ("同じ波の山で1回", "AIの仮定", "per_top", None),
             ("同じ向き2時間に1回", "AIの仮定", "gap", None),
             ("押しの長さ16本以上 → 外す", "AIの仮定", None, dict(PUSH_MIN=1)),
             ("最初の抜けだけ → 外す", "AIの仮定", None, dict(FIRST_ONLY=False)),
             ("(形の定義・外せない)波の山 左右16本 → 8本(押し16本のまま)", "AIの仮定", None, dict(N5=8, PUSH_MIN=16)),
             ("(形の定義)押しの底 左右3本 → 1本", "AIの仮定", None, dict(LOW_K=1)),
             ("(形の定義)小さい山 左右2本 → 1本", "AIの仮定", None, dict(PEAK_K=1)),
             ("(参考・足した場合)週足が逆でない", "資料(K08)", "+w_ok", None)]
    out = []
    full, old = M.stats("f", V(f4)), M.stats("b", V(M.BASE))
    for name, label, key, prm in CONDS:
        def run(on, key=key):
            if key is None:
                return M.stats("", V(on, **prm))
            if key.startswith("+"):
                return M.stats("", V(on + (key[1:],)))
            return M.stats("", V(swap(on, key)))
        a = run(f4)
        row = dict(condition=name, label=label, fixed_scenes=full["scenes"], fixed_without=a["scenes"],
                   delta_scenes=a["scenes"] - full["scenes"], fixed_opp4h=full["opp4h"], without_opp4h=a["opp4h"])
        k0 = {"h4_m166": "h4_old", "swing_close": "swing_wick"}.get(key, key)
        if not (k0 in ("d_ok", "k28")):
            b = run(M.BASE, k0)
            row.update(kept31_without=b["scenes"])
        out.append(row)
    c = pd.DataFrame(out).sort_values("delta_scenes", ascending=False, kind="stable")
    c["kept31_without"] = c["kept31_without"].astype("Int64")
    c.to_csv(M.OUT / "conditions_effect.csv", index=False, encoding="utf-8-sig")
    print(c.to_string(index=False))
