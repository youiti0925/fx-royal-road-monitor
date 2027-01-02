"""実験。観測専用 / READY通知不可 / 売買未使用。手順HA: 入った後の表し方 A1 A2 A4 A5 A6(HINT_PLAN.md 直し3。数字は全部 AI の仮)。
1行 = 主の場面 × 時点(P1・P2)。勝ち負けは作らない。時点に着かない物は「時点なし」だけを書く。
全部、時点までに閉じた1分足(始まり+1分 <= 時点)だけを使う。1分足は 2024-02-01 より前だけ。
決まりに無くて仮に決めた所(AI の仮):
 ・端の更新の終値は決済する側(買い=Bid、売り=Ask)。P1 と同じ側。A5・A6 は H5・H6 と同じ Bid。
 ・更新の間隔には「入る時刻→1回目の更新」も入れる(H4 と同じ)。
 ・データの穴 = 1分足が60分を超えて無い所。週末もここで切れる。
 ・A1 は H1 と同じ4通り(両方・ドルだけ・円だけ・どちらも逆)。A2 は入った後に更新が1回も無ければ分からない。
 ・A4 は入ってから時点まで5分未満(2027-01-02 設計者の決め)、10分を超える足の欠けがある時は分からない。
 ・A5 の始まりの値段は入る直前に閉じた足の終値(H5 と同じ窓の作り)。30分より長い時は H5 と同じ30分の窓。
python3 -B step_ha_build.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
sp = importlib.util.spec_from_file_location("hnb", CODE / "step_hn_build.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_ha")
OUT = TAB / "step_ha_after.csv.gz"
UNK = "分からない"
END = pd.Timestamp("2024-02-01")
HOLE = 60
COLS = ["BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow", "AskClose"]
KEYS = ["o", "h", "l", "c", "ao", "ah", "al", "a"]
MINS, STAMP = B.MINS, B.STAMP
BASE = ["id", "形", "向き", "入る時刻_utc", "時点の種類", "時点_utc", "時点なし", "A1", "A2", "A4", "A5", "A6"]
EXTRA = ["A1_ドルの分pips", "A1_円の分pips", "A2_最後の更新_utc", "A2_付いてきた組", "一番長い足踏み分", "今の足踏み分", "A5_見た本数", "A5_見た分の長さ",
         "A6_進む本数", "A6_戻す本数", "記録_時点までの分", "記録_もうけ割る損切り幅", "記録_更新の回数", "分からない理由"]


def load_pair(p):
    f = WORK / f"{p}.npz"
    if not f.exists():
        parts = []
        for y in (2022, 2023, 2024):
            for ch in pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/{p}_m1_{y}.csv.gz", usecols=["DateTime"] + COLS, chunksize=20000):
                t = pd.to_datetime(ch.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); keep = (t < END).values
                x = ch.loc[keep, COLS].copy(); x["t"] = t[keep].values; parts.append(x)
                if not keep.all(): break
        x = pd.concat(parts).sort_values("t").drop_duplicates("t"); assert x.t.max() < END
        WORK.mkdir(parents=True, exist_ok=True)
        np.savez(f, t=x.t.values.astype("datetime64[m]").astype(np.int64), **{k: x[c].values for k, c in zip(KEYS, COLS)})
    return dict(np.load(f))


def load_raw():
    return {p: load_pair(p) for p in B.RAW}


def scenes():
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return M[M["組_合わせ"] == "主"].reset_index(drop=True)


def points(x, T, sg, E, stop, target):
    """-> {P1: (時点, 足の番号, その時までの更新の時刻) か 無し, P2: 同じ}"""
    t = x["t"]; k0 = int(np.searchsorted(t, T)); assert k0 < len(t) and t[k0] == T, "入る時刻の足が無い"
    assert abs((x["ao"] if sg > 0 else x["o"])[k0] - E) < 5e-4, "入る値段が始値と違う"
    fav = x["h"] if sg > 0 else x["al"]            # 決済する側の得の先
    bad = x["l"] if sg > 0 else x["ah"]            # 決済する側の損の先
    close = x["c"] if sg > 0 else x["a"]
    R = sg * (E - stop); assert R > 0 and sg * (target - E) > 0
    edge = sg * E; ups = []; got = {}
    for i in range(k0, len(t)):
        if i > k0 and t[i] - t[i - 1] > HOLE: break
        if sg * (bad[i] - stop) <= 1e-9 or sg * (fav[i] - target) >= -1e-9: break
        now = int(t[i]) + 1
        up = sg * close[i] > edge + 1e-9
        if up: edge = sg * close[i]; ups.append(now)
        if "P1" not in got and sg * (fav[i] - E) >= R / 2 - 1e-9: got["P1"] = (now, i, list(ups))
        if "P2" not in got and not up and len(ups) >= 3:
            stall = now - ups[-1]
            if stall >= 5 and stall >= 3 * float(np.median(np.diff([T] + ups))) - 1e-9: got["P2"] = (now, i, list(ups))
        if len(got) == 2: break
    return got


def values(bk, T, sg, E, R, tau, i, ups, o, why):
    x = bk.S["USDJPY"]
    # A1
    v, e = B.parts(bk, tau, 15)
    if v is None: o["A1"] = UNK; why.append("A1:" + e)
    else:
        usd, yen, move = v; a, b = sg * usd > 1e-12, sg * yen > 1e-12
        o["A1"] = "両方" if a and b else "ドルだけ" if a else "円だけ" if b else "どちらも逆"
        o["A1_ドルの分pips"], o["A1_円の分pips"] = round(sg * E * 100 * usd, 4), round(sg * E * 100 * yen, 4)
    # A2
    o["A2"] = UNK
    if not ups: why.append("A2:入った後の端の更新が無い")
    else:
        tb = ups[-1] - 1; o["A2_最後の更新_utc"] = STAMP(ups[-1]); hi = min(tb + 15, tau - 1); got = []; ok = True
        for p in B.YEN:
            y = bk.S[p]; a, b = np.searchsorted(y["t"], [tb - 15, hi + 1])
            rs = [B.new_ext(y, q, sg) for q in range(a, b)]
            if len(rs) < 0.8 * (hi - (tb - 15) + 1) or None in rs: why.append(f"A2:{p}の足が足りない"); ok = False; break
            if any(rs): got.append(p)
        if ok: o["A2"] = len(got); o["A2_付いてきた組"] = "・".join(got) or "なし"
    # A4
    o["A4"] = UNK
    g = np.diff([T] + ups + [tau]); o["一番長い足踏み分"] = int(g.max()); o["今の足踏み分"] = int(g[-1])
    k0 = int(np.searchsorted(x["t"], T))
    if tau - T < 5: why.append("A4:入ってから5分未満")
    elif (tau - T) - (i - k0 + 1) > 10: why.append("A4:10分を超える足の欠け")
    else: o["A4"] = round(float(g.max()) / (tau - T), 3)
    # A5 A6
    o["A5"] = o["A6"] = UNK
    if tau - T > 30:
        s = bk.span("USDJPY", tau, 30)
        if s is None: why.append("A5:直前30分の足が足りない"); return
        j, k = s
    else:
        j, k = k0 - 1, i
        if k - j < 5: why.append("A5:5本に足りない"); o["A5_見た本数"] = int(k - j); return
        if x["t"][k0] - x["t"][j] > 3: why.append("A5:入る直前の足が無い"); return
    o["A5_見た本数"] = int(k - j); o["A5_見た分の長さ"] = int(min(tau - T, 30))
    c = x["c"][j:k + 1]; path = float(np.abs(np.diff(c)).sum())
    if path > 1e-9: o["A5"] = round(float(sg * (c[-1] - c[0]) / path), 3)
    else: why.append("A5:動きが0")
    body = sg * (x["c"][j + 1:k + 1] - x["o"][j + 1:k + 1]); up, dn = body[body > 1e-9], -body[body < -1e-9]
    o["A6_進む本数"], o["A6_戻す本数"] = len(up), len(dn)
    if len(up) >= 2 and len(dn) >= 2: o["A6"] = round(float(up.mean() / dn.mean()), 3)
    else: why.append("A6:進む足か戻す足が2本に足りない")


def one(bk, r):
    """-> 2行(P1・P2)"""
    T = MINS(r["入る時刻_utc"]); sg = {"買い": 1, "売り": -1}[r["向き"]]
    E, stop, target = float(r["入る値段"]), float(r["損切り"]), float(r["利確"])
    x = bk.S["USDJPY"]; got = points(x, T, sg, E, stop, target); R = sg * (E - stop); out = []
    for name in ("P1", "P2"):
        o = {k: r[k] for k in ("id", "形", "向き", "入る時刻_utc")}; o["時点の種類"] = name
        if name not in got: o["時点なし"] = "時点なし"; out.append(o); continue
        tau, i, ups = got[name]; o["時点_utc"] = STAMP(tau); why = []
        values(bk, T, sg, E, R, tau, i, ups, o, why)
        close = x["c"] if sg > 0 else x["a"]
        o["記録_時点までの分"] = tau - T; o["記録_もうけ割る損切り幅"] = round(float(sg * (close[i] - E) / R), 3); o["記録_更新の回数"] = len(ups)
        o["分からない理由"] = " / ".join(why); out.append(o)
    return out


def main():
    assert not OUT.exists(), f"もうある {OUT}"
    bk = B.Book(load_raw())
    rows = [o for r in scenes().to_dict("records") for o in one(bk, r)]
    X = pd.DataFrame(rows, columns=BASE + EXTRA)
    for c in X.columns: X[c] = X[c].map(lambda v: "" if v is None or (isinstance(v, float) and np.isnan(v)) else str(int(v)) if isinstance(v, float) and c not in ("A4", "A5", "A6", "記録_もうけ割る損切り幅", "A1_ドルの分pips", "A1_円の分pips") else str(v))
    X.to_csv(OUT, index=False, compression="gzip")
    print("行", len(X), "場面", X.id.nunique())
    for n, g in X.groupby("時点の種類"):
        have = g[g["時点なし"] == ""]
        print(n, "時点なし", int((g["時点なし"] != "").sum()), "分からない", {a: int((have[a] == UNK).sum()) for a in ("A1", "A2", "A4", "A5", "A6")})


if __name__ == "__main__":
    main()
