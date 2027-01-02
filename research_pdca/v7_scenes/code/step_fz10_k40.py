"""実験。観測専用。FZ10: K40 を notes/step_k09_k40_rule.md の文だけから作り直して step_gb3_cols の K40 と照らす。勝ち負けは読まない。
借りる入力: step_fr6_cols の「戻りの始まり」、step_gb3_cols の K31 の帯(4時間足の戻りの帯。波の決まりが文に無いため)。日足の戻りの帯は作れないので入れない。
使い方: run i n / join n(先に step_fz10_k36.py run / join)"""
import pickle, sys
sys.dont_write_bytecode = True
from step_fz10_k36 import *

A15 = atr(B["M15"], "2022-02-11"); A5 = AT["M5"]
WD = {}


def wide_d():
    if not WD:
        h = pd.Series(B["D"]["h"]); l = pd.Series(B["D"]["l"])
        WD["h"] = np.flatnonzero(B["D"]["h"] >= h.rolling(11, center=True).max().values); WD["l"] = np.flatnonzero(B["D"]["l"] <= l.rolling(11, center=True).min().values)
    return WD["h"], WD["l"]


def h4_lines(T):
    x = B["H4"]; n = n_at(x, T); out = {}
    for P, v, s in zip(SW["H4"], (x["h"], x["l"]), (1, -1)):
        for q in P[(P >= n - 600) & (P <= n - 6)]:
            if np.any(s * (x["c"][q + 1:n] - v[q]) >= 0.01 - EPS): continue
            out[round(float(v[q]), 3)] = float(v[q])
    return list(out.values())


def d_lines(T):
    x = B["D"]; n = n_at(x, T); ph, pl = wide_d(); cand = {}; dead = set()
    for P, v, s in ((ph, x["h"], 1), (pl, x["l"], -1)):
        for q in P[(P >= 5) & (P <= n - 6)]:
            px = round(float(v[q]), 3)
            if np.any(s * (x["c"][q + 1:n] - v[q]) >= 0.01 - EPS): dead.add(px)
            if q >= n - 800 + 5: cand[px] = float(v[q])
    return [v for k, v in cand.items() if k not in dead]


def d_roles(T, s):
    now = s * B["M5"]["c"][n_at(B["M5"], T) - 1]; out = []
    for lo, hi, q in make_bands("D", T, 800):
        L, U = (lo, hi) if s > 0 else (-hi, -lo)
        if judge("D", "D", s, L, U, q, "D", T, 800, now, False)[0] == "○": out.append((lo, hi))
    return out


def kind_ok(k, x, A, j, s):
    o, h, l, c = (int(round(x[q][j] * 10000)) for q in "ohlc"); po, ph, pl, pc = (int(round(x[q][j - 1] * 10000)) for q in "ohlc")
    a = A[j] * 10000; body = abs(c - o); up = h - max(o, c); dn = min(o, c) - l
    wick, other = (dn, up) if s > 0 else (up, dn); colour = s * (c - o) > 0
    if h - l >= .5 * a and wick >= .5 * a and wick >= 2 * body and wick >= 2 * other: return "ピンバー"
    if colour and s * (pc - po) < 0 and max(o, c) >= max(po, pc) and min(o, c) <= min(po, pc) and body > abs(pc - po) and body >= .5 * a: return "包み足"
    if colour and h <= max(po, pc) and l >= min(po, pc): return "はらみ足"
    if colour and body >= 2 * a: return "大陽線"
    if wick > body and wick >= .5 * a and not (other > body and other >= .5 * a): return "片側のひげ"
    return ""


def main(i0, n):
    M = rd("step_dw7_main"); t = rd("step_gb3_cols").set_index("id"); start = rd("step_fr6_cols").set_index("id")["戻りの始まり"]
    roles36 = pd.read_pickle(W / "k36.pkl").roles; out = []
    for r in M.iloc[i0::n].itertuples():
        i = r.id
        if not used(i): continue
        T = np.datetime64(r.入る時刻_utc[:16], "ns"); s = 1 if r.向き == "買い" else -1
        if not start.get(i, ""):
            out.append(dict(id=i, 形=r.形, 組=r.組_合わせ, K40="まだ" if r.形 in ("c", "c_cf") else "×", name="", t="")); continue
        zones = []                                    # (下, 上, 名前, 支える側の端)
        def add(lo, hi, name, line=None): zones.append((lo, hi, name, line if line is not None else (lo if s > 0 else hi)))
        why = t.at[i, "K31_理由"]
        if t.at[i, "K31_帯の下端"] and not any(w in why for w in ("向きが逆", "失効", "短い")): add(float(t.at[i, "K31_帯の下端"]), float(t.at[i, "K31_帯の上端"]), "4時間足の戻りの帯")
        for v in h4_lines(T): add(v - Z, v + Z, "4時間足の線", v)
        for lo, hi in roles36.get(i, []): add(lo - Z, hi + Z, "役割が変わった4時間足の帯")
        for v in d_lines(T): add(v - Z, v + Z, "日足の山谷", v)
        for lo, hi in d_roles(T, s): add(lo, hi, "日足の役割が変わった帯")
        now = B["M5"]["c"][n_at(B["M5"], T) - 1]
        t0 = np.datetime64(start[i][:16], "ns"); m5 = B["M5"]; m15 = B["M15"]
        a = int(np.searchsorted(m5["end"], t0, "left")); b = n_at(m5, T)
        bars_ = [("M5", j) for j in range(a, b)]
        if a < len(m5["end"]):
            a2 = int(np.searchsorted(m15["end"], m5["end"][a], "left")); bars_ += [("M15", j) for j in range(a2, n_at(m15, T))]
        hit = []
        zl = np.array([z[0] for z in zones]); zh = np.array([z[1] for z in zones]); ze = np.array([z[3] for z in zones])
        for tf, j in bars_:
            x = B[tf]
            if not len(zones): break
            m = (x["l"][j] <= zh + EPS) & (x["h"][j] >= zl - EPS) & (s * (now - ze) >= -EPS) & (s * (x["c"][j] - ze) >= -EPS)
            if not m.any() or not kind_ok(0, x, A5 if tf == "M5" else A15, j, s): continue
            tip = x["l"][j] if s > 0 else x["h"][j]
            for z in np.flatnonzero(m): hit.append((x["end"][j], -abs(tip - (zl[z] + zh[z]) / 2), zones[z][2], tf))
        best = max(hit, key=lambda h: (h[0], h[1])) if hit else None
        out.append(dict(id=i, 形=r.形, 組=r.組_合わせ, K40="○" if best else "×" if zones else "分からない", name=best[2] if best else "", t=str(best[0])[:16] if best else ""))
    (W / f"k40_{i0}.pkl").write_bytes(pickle.dumps(out))


def join(n):
    X = pd.DataFrame(sum((pickle.loads((W / f"k40_{i}.pkl").read_bytes()) for i in range(n)), [])).set_index("id")
    t = rd("step_gb3_cols").set_index("id").loc[X.index]; d = X.K40 != t.K40_新; m = X.組 == "主"
    print("行", len(X), "一致", int((~d).sum()), "違い", int(d.sum()), "主", int((d & m).sum()))
    print(pd.crosstab(X.K40, t.K40_新).to_string())
    print("表だけ○の帯の名前", t.K40_帯の名前[d & (t.K40_新 == "○")].value_counts().to_dict())
    print("文だけ○の名前", X.name[d & (X.K40 == "○")].value_counts().to_dict())
    for k in ((X.K40 == "○") & d, (t.K40_新 == "○") & d):
        for i in X.index[k][:5]: print(i, X.at[i, "K40"], X.at[i, "name"], X.at[i, "t"], "| 表", t.at[i, "K40_新"], t.at[i, "K40_足の時刻"], t.at[i, "K40_帯の名前"], t.at[i, "K40_帯_下"], t.at[i, "K40_帯_上"], t.at[i, "K40_足の種類"])
    X.to_csv(W / "k40.csv")


if __name__ == "__main__":
    if sys.argv[1] == "run": main(int(sys.argv[2]), int(sys.argv[3]))
    else: join(int(sys.argv[2]))
