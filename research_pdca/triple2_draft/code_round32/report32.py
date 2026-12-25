"""round32 の数の表。勝ち負け・その後の値動きは計算しない。  python report32.py"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import s32 as Z
import rules32 as R

P, bars = Z.load()
K = Z.Book(P, bars)
C = R.Ctx(K)

# ---- 気配値の差(判断の足の最後の1分)
parts = []
for y in (2022, 2023, 2024, 2025):
    d = pd.read_csv(Z.REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidClose", "AskClose"])
    d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    parts.append(d[(d.t >= "2022-01-01") & (d.t < "2025-07-01")])
ask = pd.concat(parts).sort_values("t")
AT, SPR = ask.t.values, ((ask.AskClose - ask.BidClose) * 100).values


def spread(times):
    return SPR[np.searchsorted(AT, pd.to_datetime(times).values) - 1]


MON = pd.period_range("2022-01", "2025-06", freq="M")


def stat(step, d):
    if not len(d):
        return dict(step=step, scenes=0, pullbacks=0, per_month=0, per_year=0, zero_months=42, buy=0, sell=0)
    sp = spread(d.time)
    return dict(step=step, scenes=len(d), pullbacks=len(set(zip(d.side, d.start_p, d.pull_end))), per_month=round(len(d) / 42, 2),
                per_year=round(len(d) / 3.5, 1), zero_months=42 - pd.to_datetime(d.time).dt.to_period("M").nunique(),
                buy=int((d.side == "long").sum()), sell=int((d.side == "short").sum()),
                stop_med=round(float(d.stop_pips.median()), 1), target_med=round(float(d.target_pips.median()), 1),
                stop_under10_pct=round(100 * float((d.stop_pips < 10).mean())), spread_med_pips=round(float(np.median(sp)), 1),
                spread_over_stop_pct=round(100 * float(np.median(sp / d.stop_pips))), data_hole=int(d.data_hole.sum()))


def same(a, b):
    return len(set(zip(a.time, a.side)) & set(zip(b.time, b.side))) if len(a) and len(b) else 0


# ---- 1. 25回目の作り直し
base25_rows = K.rows(Z.BASE25)
base25 = Z.choose(base25_rows)
old = pd.read_csv(Z.ROOT / "round25/scenes_BASE25.csv", encoding="utf-8-sig")
assert len(base25) == len(old) == 20 and list(base25.time) == list(old.time) and np.allclose(base25.entry, old.entry) \
    and np.allclose(base25.stop, old.stop) and np.allclose(base25.target, old.target)
print("25回目の20場面を作り直し: 時刻・入る値・損切り・利確が同じ")
base25.to_csv(Z.OUT / "scenes_BASE25_repro.csv", index=False, encoding="utf-8-sig")

# ---- 条件を1つだけ外す
def one(label, cfg, ref, frm):
    d = Z.choose(K.rows(cfg))
    return dict(base=frm, dropped=label, scenes=len(d), gained=len(d) - len(ref), new_scenes=len(d) - same(d, ref),
                lost_scenes=len(ref) - same(d, ref))


drops = [("脚の高さが1時間足ATRの3倍以上", dict(tall=False)), ("脚の中の1本が半分超なら使わない", dict(onebar=False)),
         ("脚が6本以上", dict(wbars=False)), ("データの抜けをまたぐ脚は使わない", dict(hole=False)),
         ("抜けの隣の足は使わない", dict(adj=False)), ("週の始まり6時間は入らない", dict(r3=False)),
         ("3日前より日足ATR×1以上進んでいる", dict(t1=False)), ("15分足3本の向き直りを待つ", dict(t2=False)),
         ("C3: 戻りがATR×1以上", dict(bounce=False)), ("C2: 底から6本以上", dict(c2six=False)),
         ("帯の深い側61.8%→78.6%まで", dict(zone_hi=0.786)), ("帯を使わない(38.2〜78.6%)", dict(zone=False)),
         ("1時間足のダウが同じ向き", dict(wave=False)), ("4時間足のダウが逆でない", dict(upper=False)),
         ("利確が損切りの2倍以上", dict(rr=0))]
tab = [one(n, dict(Z.BASE25, **c), base25, "25回目(20)") for n, c in drops]
base32 = Z.choose(K.rows(Z.BASE32))
for n, c in [("帯の深い側61.8%→78.6%まで", dict(zone_hi=0.786)), ("帯を使わない(38.2〜78.6%)", dict(zone=False)),
             ("1時間足のダウが同じ向き", dict(wave=False)), ("4時間足のダウが逆でない", dict(upper=False)),
             ("利確が損切りの2倍以上", dict(rr=0)), ("抜けの幅ATR×0.3", dict(margin=0.0))]:
    tab.append(one(n, dict(Z.BASE32, **c), base32, f"BASE32({len(base32)})"))
pd.DataFrame(tab).to_csv(Z.OUT / "drop_one.csv", index=False, encoding="utf-8-sig")
print(pd.DataFrame(tab).to_string(index=False))

# ---- 死んだ組み立て(手順3)
dead = sum(r["dead"] for r in base25_rows)
alive = Z.choose([r for r in base25_rows if not r["dead"]])
print("dead rows in BASE25:", dead, "scenes after fix:", len(alive))
ev = pd.read_csv(Z.ROOT / "round28/small_events.csv", encoding="utf-8-sig")
ev = ev[ev.status == "ok"]
d28 = []
for r in ev.itertuples():
    s = 1 if r.side == "long" else -1
    D = K.lad[r.ladder].X.D[s]
    assert str(pd.Timestamp(D.tend[r.i])) == r.time
    d28.append(bool((D.l[r.low_bar + 1:r.i + 1] <= s * r.stop).any()))
print("round28 small shapes: ok", len(ev), "dead", sum(d28))

# ---- 段の表
steps = [stat("25回目そのまま", base25), stat("25回目 + 死んだ組み立てを消す", alive)]
nom = Z.choose(K.rows(Z.NOMARGIN))
steps += [stat("AIの仮定を外す(抜けの幅0)", nom), stat("BASE32(抜けの幅ATR×0.3)", base32)]
rows3 = K.rows(Z.BASE32, 3)
rows2 = K.rows(Z.BASE32, 2)
assert not any(r["dead"] for r in rows3 + rows2)
sh3 = Z.choose([r for r in rows3 if r["form"] == "SH"])
sh2 = Z.choose([r for r in rows2 if r["form"] == "SH"])
full = Z.choose(rows3)
steps += [stat("旗・三角・くさびだけ(線3点)", sh3), stat("BASE32 + 形(3点) ←主", full),
          stat("参考: 形だけ(線2点)", sh2), stat("参考: BASE32 + 形(2点)", Z.choose(rows2))]
for k, (name, _) in R.REQUIRED.items():
    steps.append(stat(f"主 + {k} {name}", Z.choose(R.apply(C, rows3, [k]))))
ALL = list(R.REQUIRED)
req = Z.choose(R.apply(C, rows3, ALL))
steps.append(stat("主 + 必須を全部", req))
steps.append(stat("主 + 必須を全部(K27・K28を除く)", Z.choose(R.apply(C, rows3, [k for k in ALL if k not in ("K27", "K28")]))))
for k in ALL:
    steps.append(stat(f"全部から {k} だけ外す", Z.choose(R.apply(C, rows3, [x for x in ALL if x != k]))))
feats = [C.features(r) for r in rows3]
h4same = [r for r, f in zip(rows3, feats) if f["h4"] == 1 and f["wk"] != -1 and f["dy"] != -1]
steps.append(stat("参考: 資料だけの向き(4時間足も同じ向き)", Z.choose(h4same)))
steps.append(stat("参考: 資料だけの向き + 必須を全部", Z.choose(R.apply(C, h4same, ALL))))
wall1 = Z.choose([r for r, f in zip(rows3, feats) if not f["wall_h1"]])
steps.append(stat("参考: K10 を1時間足ATRで測る", wall1))
st = pd.DataFrame(steps)
st.to_csv(Z.OUT / "steps.csv", index=False, encoding="utf-8-sig")
print(st.to_string(index=False))


def score(d):
    out = []
    for r in d.to_dict("records"):
        f = C.features(r)
        out.append(dict(score_triple=f["axes"] == 3, score_fib50=f["axis_a"], score_confirm=f["confirm"],
                        score_no_against=f["against"] == 0, axes=f["axes"], five=f["five"]))
    s = pd.DataFrame(out)
    d = pd.concat([d.reset_index(drop=True), s], axis=1)
    d["score"] = d[["score_triple", "score_fib50", "score_confirm", "score_no_against"]].sum(axis=1)
    return d


for name, d in (("scenes_BASE32", base32), ("scenes_MAIN", full), ("scenes_REQUIRED", req), ("scenes_SHAPES2", sh2)):
    if len(d):
        score(d).to_csv(Z.OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
    else:
        pd.DataFrame(columns=["number", "time", "side"]).to_csv(Z.OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
sc = score(full)
print("score (MAIN):", sc[["score_triple", "score_fib50", "score_confirm", "score_no_against"]].sum().to_dict(), sc.score.value_counts().sort_index().to_dict())

# ---- 利確の置き場所(2倍の決まりは同じ)
all_rows = K.rows(dict(Z.BASE32, rr=0), 3)
tg = [C.targets(r) for r in all_rows]
rowsT, check = [], None
for name in tg[0]:
    cand = []
    for r, t in zip(all_rows, tg):
        s = 1 if r["side"] == "long" else -1
        entry, stop, tgt = s * r["entry"], s * r["stop"], t[name]
        if np.isfinite(tgt) and (tgt - entry) / (entry - stop) >= 2 - 1e-3:
            cand.append(dict(r, target=round(float(s * tgt), 3), target_pips=round(float((tgt - entry) * 100), 1)))
    d = Z.choose(cand)
    if check is None:
        check = len(d)
    rowsT.append(stat(name, d))
rowsT.append(stat("どれか1つでも2倍(参考)", Z.choose([r for r, t in zip(all_rows, tg) if any(
    np.isfinite(v) and ((v - (1 if r["side"] == "long" else -1) * r["entry"]) / ((1 if r["side"] == "long" else -1) * (r["entry"] - r["stop"]))) >= 2 - 1e-3
    for v in t.values())])))
assert check == len(full), (check, len(full))
pd.DataFrame(rowsT).to_csv(Z.OUT / "targets.csv", index=False, encoding="utf-8-sig")
print(pd.DataFrame(rowsT).to_string(index=False))
# 月ごと
m = pd.DataFrame({n: pd.to_datetime(d.time).dt.to_period("M").value_counts().reindex(MON, fill_value=0) if len(d) else 0
                  for n, d in (("25回目", base25), ("BASE32", base32), ("主", full), ("必須全部", req))}, index=MON)
m.to_csv(Z.OUT / "monthly.csv", encoding="utf-8-sig")
