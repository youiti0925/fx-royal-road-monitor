"""python -B scenes.py          12場面の値を tables/scenes.csv, tables/values.csv, tables/review_table.csv に書く
python -B scenes.py --cut    20場面を「後のデータを消して」計算し直し、同じかを tables/cutoff.csv に書く
実験・点検用。勝ち負け・結果は計算しない。向き・帯・損切り・利確は scenes_v2/broad.py の値を入力として使う(直していない)。"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
sys.path.insert(0, str(ROOT / "research_pdca/scenes_v2/code"))
import numpy as np
import pandas as pd
import items as I
import broad                                              # noqa: E402 (read only)

H = pd.Timedelta
SEED = 20270101
OLD = [("BIG1", "BIG", 53), ("BIG2", "BIG", 287), ("BIG3", "BIG", 354), ("SMALL1", "SMALL", 221), ("SMALL2", "SMALL", 1189), ("SMALL3", "SMALL", 1467)]
ORDER = "K01 K02 K03 K05 K09 K20 K25 K27 K28 K38 K40 K41 K42 K43 K44 K45 K47 K48 K49 K50 K52 K54 K59".split()


def setup(m1, asof):
    broad.CAL = broad.gen.calendar()[["utc", "Event"]]; broad.CAL = broad.CAL[broad.CAL.utc <= asof + H("60min")]
    broad.YL = tuple(y[y.index < asof] for y in broad.gen.yields()); broad.CAL_END = pd.Timestamp("2024-01-31 23:59")


def build(m1, asof, size):
    X, _, sc = broad.build(m1, asof, size)
    return X, sc, broad.Ctx(X, size)


def pick_new(counts):
    rng = np.random.default_rng(SEED); out = []
    for size, tag in (("BIG", "BIG"), ("SMALL", "SMALL")):
        used = {k for _, s, k in OLD if s == size}
        pool = [k for k in range(counts[size]) if k not in used]
        for n, k in enumerate(rng.choice(pool, 3, replace=False)):
            out.append((f"{tag}{n + 4}", size, int(k)))
    return out


def ddir(X, tf, T):
    x = X[tf]; n = int(np.searchsorted(x.end.values, np.datetime64(T), "right"))
    return int(X["dir"][tf]["state"][n - 1]) if n else 0


def inputs(X, C, size, s, T):
    """担当外の値(向き・帯・損切り・利確)を、既存の broad.facts から入力として作る。"""
    r = broad.facts(C, s); sg = s["sg"]
    dtf = broad.SIZES[size]["dtf"]; ttf = broad.SIZES[size]["ttf"]
    B = I.cut({k: X[k] for k in ("M5", "M15", "H1", "H4", "D")}, T)
    d = B[dtf]; A = float(I.atr(d)[-1]); x = B[ttf]
    pb = float(r["pullback_extreme"])
    zones = []
    if r.get("whole_leg_start") not in ("", None):
        S, E = float(r["whole_leg_start"]), float(r["whole_leg_end"])
        a, b = E - .5 * (E - S), E - .618 * (E - S)
        zones.append(dict(lo=min(a, b), hi=max(a, b), name="半値〜61.8%"))
    if r.get("flip_lo") not in ("", None):
        zones.append(dict(lo=float(r["flip_lo"]), hi=float(r["flip_hi"]), name="役割が変わった帯"))
    # trendline: the same window as broad.facts
    NOW = T + broad.JST
    if dtf == "H4":
        w = d[d.t >= (NOW - H("35D")).normalize()].reset_index(drop=True)
    else:
        w = d.iloc[max(0, len(d) - 150):].reset_index(drop=True)
    L = broad.gen.trendline(w, sg, A) if len(w) > 25 else None
    if L and L["broke"] is None:
        j = len(w) - 1; v = L["v0"] + L["sl"] * (j - L["s0"])
        zones.append(dict(lo=float(v - .25 * A), hi=float(v + .25 * A), name="斜め線の今の値"))
    # sample line for breakout: last confirmed swing against the side before the pullback extreme [A31]
    m1 = X["m1"]; pbt = pd.Timestamp(r["pullback_extreme_time_jst"]) - broad.JST
    T_, L_ = I.swings(x, 2)
    cand = [i for i in (T_ if sg > 0 else L_) if x.end.iat[i] <= pbt]
    line_i = cand[-1] if cand else None
    line = float((x.h if sg > 0 else x.l).iat[line_i]) if cand else None
    upper, lower = I.swing_pair(x)
    ltf = {"H4": "H1", "H1": "M15"}[dtf]
    htf = {"H4": "D", "H1": "H4"}[dtf]
    target = float(r["target1"]) if r.get("target1") not in ("", None) else None
    wall_tf = {"H4": "h4", "H1": "h1"}[dtf]
    w3 = r.get(f"K10_wall_any_within3_{wall_tf}", "")
    risk = dict(value={"yes": "no", "no": "yes", "": "unknown"}[w3],
                note=f"壁まで {r.get(f'K10_wall_any_atr_{wall_tf}', '?')} ATR" if w3 else "壁の値なし")
    found = ["ダブルボトム" if sg > 0 else "ダブルトップ"] if r.get("K34_double_at_pullback") == "yes" else []
    return dict(T=T, sg=sg, size=size, dtf=dtf, ttf=ttf, ltf=ltf, htf=htf, A=A, price=float(r["price"]), stop=float(r["stop"]),
                target=target, structure=pb, zones=zones, line=line, line_i=line_i, upper=upper, lower=lower,
                dow_dir=ddir(X, dtf, T), htf_dir=ddir(X, htf, T), ltf_dir=ddir(X, ltf, T) if ltf in X["dir"] else 0,
                found=found, risk=risk, trend=L, win=w, flip=r.get("K36_flip_at_pullback") == "yes")


def evaluate(X, p, events, macro, scene=""):
    T, sg = p["T"], p["sg"]
    B = I.cut({k: X[k] for k in ("M5", "M15", "H1", "H4", "D")}, T)
    x15, d = B["M15"], B[p["dtf"]]
    xl = B[p["ttf"]]                       # K27/28/43/25 の足
    V = {}
    V["K01"] = I.k01(T, sg, macro); V["K02"] = I.k02(T, events); V["K03"] = I.k03(T, events); V["K05"] = I.k05(B, T, sg)
    V["K09"] = I.k09(sg, p["zones"], p["structure"], p["A"])
    V["K20"] = I.k20(I.owner_lines(p["win"], sg, p["A"]), p["trend"])
    V["K25"] = I.k25(xl, p["upper"], p["lower"])
    V["K27"] = I.k27(xl, sg, p["line"], p["htf_dir"]); V["K28"] = I.k28(xl, sg, p["line"]); V["K43"] = I.k43(xl, sg, p["line"])
    V["K38"] = I.k38(p["found"])
    V["K40"] = I.k40(B, T, sg, p["zones"]); V["K41"] = I.k41(B, T); V["K42"] = I.k42(B, T, sg)
    V["K45"] = I.k45(d, sg)
    K = I.last_candles(B, T)
    cand = "agree" if any(I.reversal_candle(k, sg) for k in K.values()) else "against" if any(I.confirm(k, -sg) for k in K.values()) else "none"
    reached = V["K09"]["value"]
    pattern = 1 if p["found"] else 0        # 見つかる型は向きに味方の型だけ
    V["K47"] = I.k47(sg, p["htf_dir"], p["dow_dir"], reached, pattern, cand, V["K45"], V["K01"], p["risk"])
    V["K48"] = I.k48(V["K47"])
    ma = I.ma_side(d, sg); osc = V["K45"]["n"]["オシレーターの軸"]; pa = True if cand == "agree" else False if cand == "against" else None
    V["K49"] = I.k49(sg, p["dow_dir"], reached, ma, osc, pa)
    V["K50"] = I.k50(sg, p["dow_dir"], reached, p["htf_dir"], p["ltf_dir"], ma, V["K45"]["n"]["ボリンジャー"], p["flip"], cand == "agree", p["stop"], p["structure"])
    V["K44"] = I.k44(V["K47"], p["dow_dir"], reached, sg, ma, osc, pa)
    V["K52"] = I.k52(sg, T, p["price"], p["stop"], p["target"], T)
    V["K54"] = I.k54(sg, p["stop"], p["structure"], p["A"])
    V["K59"] = I.k59(scene, V["K47"])
    return V


def dumps(o):
    return json.dumps(o, ensure_ascii=False, sort_keys=True, default=lambda v: v.item() if hasattr(v, "item") else str(v))


def all_scenes():
    """-> [(name, size, row, X, inputs, values)], events, macro"""
    m1 = broad.gen.load_m1(); asof = m1.t.iloc[-1] + H("1min"); setup(m1, asof)
    events, macro = I.load_events(), I.load_macro(); built = {}
    for size in ("BIG", "SMALL"):
        built[size] = build(m1, asof, size)
    out = []
    for name, size, k in OLD + pick_new({s: len(built[s][1]) for s in built}):
        X, sc, C = built[size]; s = sc[k]
        T = pd.Timestamp(X[broad.SIZES[size]["ttf"]].end.iloc[s["i"]])
        p = inputs(X, C, size, s, T)
        out.append((name, size, k, X, p, evaluate(X, p, events, macro, name)))
    return out, events, macro


def main(argv):
    if "--cut" in argv:
        return cutcheck()
    out, _, _ = all_scenes(); (HERE / "tables").mkdir(exist_ok=True)
    pd.DataFrame([dict(scene=n, set="item_check" if i < 6 else f"seed {SEED}", size=s, row=k, decision_utc=str(p["T"]), decision_jst=str(p["T"] + broad.JST),
                       side="買い" if p["sg"] > 0 else "売り", price=p["price"], **{q: V[q]["value"] for q in ORDER})
                  for i, (n, s, k, X, p, V) in enumerate(out)]).to_csv(HERE / "tables/scenes.csv", index=False)
    pd.DataFrame([dict(scene=n, item=q, question=V[q]["q"], value=V[q]["value"], numbers=dumps(V[q]["n"])) for n, s, k, X, p, V in out for q in ORDER]
                 ).to_csv(HERE / "tables/values.csv", index=False)
    pd.DataFrame([V["K59"]["n"]["行"] for *_, V in out]).to_csv(HERE / "tables/review_table.csv", index=False)
    pd.DataFrame(I.ASSUME, columns=["id", "AIの仮定", "他の決め方"]).to_csv(HERE / "tables/assumptions.csv", index=False)
    for n, s, k, X, p, V in out:
        print(n, p["T"], p["sg"], " ".join(f"{q}={V[q]['value'][0]}" for q in ORDER))


def cutcheck():
    m1 = broad.gen.load_m1(); asof = m1.t.iloc[-1] + H("1min")
    events, macro = I.load_events(), I.load_macro()
    setup(m1, asof); full = {s: build(m1, asof, s) for s in ("BIG", "SMALL")}
    rng = np.random.default_rng(SEED + 1); rows = []
    picks = [(s, int(k)) for s in ("BIG", "SMALL") for k in np.sort(rng.choice(len(full[s][1]), 10, replace=False))]
    for size, k in picks:
        X, sc, C = full[size]; s = sc[k]; T = pd.Timestamp(X[broad.SIZES[size]["ttf"]].end.iloc[s["i"]])
        setup(m1, asof); p = inputs(X, C, size, s, T); a = evaluate(X, p, events, macro)
        setup(m1, T); X2, sc2, C2 = build(m1[m1.t < T].reset_index(drop=True), T, size)
        # calendar: scheduled rows are known ahead (kept up to +24h); macro rows are cut at T
        ev2 = events[events.utc <= T + H("24h")].reset_index(drop=True)
        mc2 = {q: (v[v.index < T] if q != "fomc" else v[v.utc <= T]) for q, v in macro.items()}
        p2 = inputs(X2, C2, size, sc2[-1], T); b = evaluate(X2, p2, ev2, mc2)
        # K02 の「種類ごとの範囲」は表そのものの説明なので比べない
        for V in (a, b):
            V["K02"]["n"].pop("種類ごとの範囲", None); V["K03"]["n"].pop("次の発表は何分後", None) if V["K03"]["n"].get("次の発表は何分後", 0) and V["K03"]["n"]["次の発表は何分後"] > 1440 else None
        diff = [q for q in ORDER if dumps(a[q]) != dumps(b[q])]
        rows.append(dict(size=size, row=k, decision_utc=str(T), items_compared=len(ORDER), different=len(diff), which=" ".join(diff)))
        print(size, k, T, len(diff), diff, flush=True)
    pd.DataFrame(rows).to_csv(HERE / "tables/cutoff.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1:])
