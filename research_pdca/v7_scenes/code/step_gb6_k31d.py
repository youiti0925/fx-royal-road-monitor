"""実験。観測専用 / READY通知不可 / 売買未使用。K31 の内訳(端・始点・帯下・帯上・深さ・61.8超・78.6超)を、手順GB6 の K31 と同じ波(決め92・93)で作り直す。
作り方は code/step_gb_k31.py の answer() と one() の列の作り。波の読みだけが step_gb6.py の差し替え。前の値は 前の_…(tables/step_gb_k31.csv.gz)。勝ち負けは読まない。
使い方: part 型 秒(型 = both 本の表 / off 差し替え無し=前の表と同じになる事を見る) / write / check / cut 始め 終わり"""
import gzip, hashlib, importlib.util, pickle, sys, time
from pathlib import Path
T0 = time.time(); sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
s = importlib.util.spec_from_file_location("gb6main", H / "code/step_gb6.py"); g = importlib.util.module_from_spec(s); s.loader.exec_module(g)
np, pd, read = g.np, g.pd, g.read
OK, NG, NA = "○", "×", "対象外"
COLS = ["K31_端", "K31_始点", "K31_始点_t", "K31_端の値段", "K31_端_t", "K31_帯下", "K31_帯上", "K31_深さ_入る時刻", "K31_61_8超", "K31_78_6超", "K31_61_8超_入る時刻", "K31_78_6超_入る時刻"]
WORK = g.ROOT / "k31d"


def gk(var):
    g.NOW["on92"], g.NOW["on93"] = var == "both", var == "both"
    m = g.load("gb6gk_" + var, "step_gb_k31.py"); return m


def rows(): return g.G5.rd0("step_dw7_main.csv.gz").to_dict("records")


def one(G, d, r):
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1
    a = G.answer(d, T, sg, float(r["入る値段"])); w = a["w"]
    o = dict.fromkeys(COLS, ""); o.update(id=r["id"], K31_端=a["edge"], K31_61_8超=NA, K31_78_6超=NA)
    if a["ok"]:
        o.update(K31_始点=str(round(w["start_px"], 3)), K31_始点_t=w["start_t"] + " UTC", K31_端の値段=str(round(w["end_px"], 3)), K31_端_t=w["end_t"] + " UTC",
                 K31_帯下=str(round(w["band_lo_px"], 3)), K31_帯上=str(round(w["band_hi_px"], 3)))
    if a["ok"] and w["dir"] == sg:
        o.update(K31_深さ_入る時刻=f"{w['depth']:.3f}", K31_61_8超=OK if w["depth"] > .618 + 1e-9 else NG, K31_78_6超=OK if w["depth"] > .786 + 1e-9 else NG)
    o["K31_61_8超_入る時刻"], o["K31_78_6超_入る時刻"] = o["K31_61_8超"], o["K31_78_6超"]
    return o


def part(var, sec):
    WORK.mkdir(exist_ok=True); p = WORK / f"{var}.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    G = gk(var); d = G.data()
    for r in rows():
        if r["id"] in got: continue
        if time.time() - T0 > float(sec): break
        got[r["id"]] = one(G, d, r)
    p.write_bytes(pickle.dumps(got)); print(var, len(got), "/ 2892", f"{time.time() - T0:.0f}秒")


def tab(n): return g.G5.rd0(n).set_index("id", drop=False)


def write():
    old = tab("step_gb_k31.csv.gz"); new = pickle.loads((WORK / "both.pkl").read_bytes()); off = pickle.loads((WORK / "off.pkl").read_bytes())
    ids = [r["id"] for r in rows()]; assert len(new) == len(off) == len(ids) == 2892
    bad = {c: sum(off[i][c] != old.at[i, c] for i in ids) for c in COLS}
    print("差し替え無しの作り直しと前の表の違い", {c: n for c, n in bad.items() if n} or 0)
    X = pd.DataFrame([dict(id=i, **{c: new[i][c] for c in COLS}, **{"前の_" + c: old.at[i, c] for c in COLS}) for i in ids])
    head = ("# 実験・観測専用。勝ち負けは読んでいない。K31 の内訳を手順GB6 の波(決め92・93)で作り直した物。前の_ = step_gb_k31。作り方 code/step_gb6_k31d.py。指紋 "
            + " ".join(f"{f}={hashlib.sha256((H / 'code' / f).read_bytes()).hexdigest()[:12]}" for f in ("step_gb6_k31d.py", "step_gb6.py", "step_gb_k31.py", "pivots_tie_by_designer.py")))
    q = TAB / "step_gb6_k31d.csv.gz"; q.write_bytes(gzip.compress((head + "\n" + X.to_csv(index=False)).encode(), mtime=0))
    print(q.name, len(X), "行", hashlib.sha256(q.read_bytes()).hexdigest()[:16])


def check():
    X = tab("step_gb6_k31d.csv.gz"); A = tab("step_gb6_cols.csv.gz").loc[X.id]; B = tab("step_gb5_cols.csv.gz").loc[X.id]
    pairs = (("K31_始点", "K31_波の始まりの値段"), ("K31_端の値段", "K31_波の終わりの値段"), ("K31_帯下", "K31_帯の下端"), ("K31_帯上", "K31_帯の上端"), ("K31_始点_t", "K31_波の始まりの時刻"), ("K31_端_t", "K31_波の終わりの時刻"))
    have = A.K31_帯の下端 != ""
    def same(a, b): return a[:16].replace("T", " ") == b[:16].replace("T", " ") if "-" in b[:10] else abs(float(a or "nan") - float(b)) < 5e-4
    bad = [(i, c) for i in X.id[have.values] for c, k in pairs if not same(X.at[i, c], A.at[i, k])]
    print("gb6 に波がある行", int(have.sum()), "内訳と違う", len(bad), bad[:4])
    na = A.K31_新 == NA
    print("対象外なのに内訳の端か深さがある", int((na & ((X.K31_端 != "") | (X.K31_深さ_入る時刻 != ""))).sum()), "| 対象外でないのに端が無い", int((~na & (X.K31_端 == "")).sum()))
    G = gk("both"); d = G.data(); M = {r["id"]: r for r in rows()}; e = d.end["M15"]; _, h, l, c = d.arr["M15"]; bad = []; n = 0
    for i in X.id[(A.K31_新 == OK).values]:
        r = M[i]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1; px = float(r["入る値段"]); lo, hi = float(X.at[i, "K31_帯下"]), float(X.at[i, "K31_帯上"])
        t1 = np.datetime64(X.at[i, "K31_端_t"][:16], "ns"); k = (e <= T) & (e > t1) & (l <= hi + 1e-9) & (h >= lo - 1e-9)
        n += 1
        if not (lo - 1e-9 <= px <= hi + 1e-9 or (k.any() and (px > hi if sg > 0 else px < lo))): bad.append(i)
    print("○ の行", n, "帯の中でも触れて返したでもない", len(bad), bad[:5])
    ch = X.id[[any(X.at[i, c] != X.at[i, "前の_" + c] for c in COLS) for i in X.id]]
    moved = set(X.id[(A.K31_新 != B.K31_新).values]); ex = [i for i in ch if i not in moved]
    V = pickle.loads((g.ROOT / "cmp_both.pkl").read_bytes())
    why = pd.Series(["保つ向きが入る向きと逆で途中の流れが入る向き(K31 は前から対象外)" if V[i]["view"] == -V[i]["sg"] and V[i]["raw"] != V[i]["view"] else
                     "山谷を足した(92)" if V[i]["view"] in (0, V[i]["raw"]) else "その他" for i in ex], dtype=object)
    print("内訳が変わる行", len(ch), "うち K31 の答えが変わった行", len(set(ch) & moved), "/", len(moved), "それ以外", len(ex), why.value_counts().to_dict())


def cut(n0, n1):
    G = gk("both"); m1, _c = G.S.load(G.FA.CACHE); assert str(m1.t.max()) < "2024-02-01"
    X = tab("step_gb6_k31d.csv.gz"); M = {r["id"]: r for r in rows()}
    order = sorted(X.id, key=lambda i: hashlib.sha256(i.encode()).hexdigest()); ch = [i for i in order if X.at[i, "K31_帯下"] != X.at[i, "前の_K31_帯下"]]
    sel = ch[:20] + [i for i in order if i not in ch][:20]; bad = []; n = 0
    for i in sel[int(n0):int(n1)]:
        if time.time() - T0 > 50: break
        Ts = pd.Timestamp(M[i]["入る時刻_utc"][:16]); d2 = read.prep(read.v5.C(m1[m1.t < Ts].reset_index(drop=True), Ts)); o = one(G, d2, M[i]); n += 1
        if any(o[c] != X.at[i, c] for c in COLS): bad.append(i)
    print("後の足を消す試し", n, "行(始め", n0, ") 違い", len(bad), bad[:5])


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
