"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。線の行の K40_s2(反転の足 = K24 の印の足 step_cz_k24t.one の _signs、帯 = step_bs_k40 と同じ)。
対象 = step_dw5_main の 形=e2 で 組_合わせ か 組_合わせ_K23数え が 主・重ね の行。今の K40 = step_ck_items の K40。今の表は書き換えない。
python -B code/step_cx3_k40s2.py run i n(途中を保存・続きから) / merge n / cut 行数"""
import gzip
import hashlib
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/trirows")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


R5 = _load("c3r5", "step_cx2_trirows5.py"); R3, rd, np, pd, BK, K24, S, K = R5.R3, R5.rd, R5.np, R5.pd, R5.BK, R5.K24, R5.R3.S, R5.K
OK, NG, DK = R5.OK, R5.NG, R5.DK
OUT = TAB / "step_cx3_k40s2.csv.gz"


def targets():
    M = rd("step_dw5_main.csv.gz"); m = M[(M.形 == "e2") & (M.組_合わせ.isin(["主", "重ね"]) | M.組_合わせ_K23数え.isin(["主", "重ね"]))]
    assert len(m) == 2532, len(m)
    now = rd("step_ck_items.csv.gz").set_index("id").K40; k24 = rd("step_cz_k24t.csv.gz").set_index("id")
    return [dict(x, K40_今=now[x["id"]], K24=k24.at[x["id"], "K24_sign2"], 時刻=x["入る時刻_utc"]) for x in m.to_dict("records")]


def one(C, x):
    J = C.J; b = J.b5; sg = 1 if x["向き"] == "買い" else -1
    r = K24.one(J, x["id"], x["時刻"][:16]); assert r["K24_sign2"] == x["K24"], (x["id"], r["K24_sign2"], x["K24"])
    Z = R5.zones(C, x); eps = BK.EPS; signs = {}
    for j, k in r["_signs"]:
        signs.setdefault(j, []).append(K24.KIND[k])
    hits = [(b["end"][j], "5分足", dict(l=b["l"][j], h=b["h"][j], j=j), z) for j in signs for z in Z if b["l"][j] <= z[1] + eps and b["h"][j] >= z[0] - eps]
    o = dict(id=x["id"], 時刻=x["時刻"], 向き=x["向き"], 組_合わせ=x["組_合わせ"], 組_合わせ_K23数え=x["組_合わせ_K23数え"], K24=x["K24"], K40_今=x["K40_今"],
             K40_s2=DK if not Z else OK if hits else NG, 足の時刻="", 印の種類="", 足の名前="", 帯="", 帯_下="", 帯_上="", 重なる印の種類="", 名前の付く反転の足がある="", 印の足の本数=len(signs))
    if hits and Z:
        def named(j):
            c = J.candle(j); return bool(BK.I.rev_candle(c, sg) or ("はらみ足" in c["names"] and c["colour"] == sg))
        _e, _t, k, z = R5.pick_zone(hits, None, sg); j = k["j"]; hj = sorted({h[2]["j"] for h in hits})
        o.update(足の時刻=str(b["end"][j])[:16], 印の種類="・".join(signs[j]), 足の名前="・".join(J.candle(j)["names"]), 帯=z[2], 帯_下=f"{z[0]:.3f}", 帯_上=f"{z[1]:.3f}",
                 重なる印の種類="・".join(sorted({n for q in hj for n in signs[q]})), 名前の付く反転の足がある=OK if any(named(q) for q in hj) else NG)
    return o


class Ctx:
    def __init__(self):
        self.J = S.Judge(); self.m1, _c, self.d = R3.D.A.load(); assert str(self.m1.t.max()) < "2024-02-01"


def run(i, n):
    p = WORK / f"line_{i}of{n}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    C = Ctx(); t0 = last = time.time()
    for x in targets()[int(i)::int(n)]:
        if x["id"] in done: continue
        done[x["id"]] = one(C, x)
        if time.time() - last > 60:
            p.write_bytes(pickle.dumps(done)); print(len(done), f"{time.time() - t0:.0f}秒", flush=True); last = time.time()
    p.write_bytes(pickle.dumps(done)); print("済", len(done), f"{time.time() - t0:.0f}秒")


def merge(n):
    got = {}
    for i in range(int(n)):
        got.update(pickle.loads((WORK / f"line_{i}of{n}.pkl").read_bytes()))
    X = pd.DataFrame([got[x["id"]] for x in targets()]); assert len(X) == 2532
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。線の行の K40_s2(比べる列)。作り方 code/step_cx3_k40s2.py。勝ち負けは計算していない。\n"
    OUT.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    for nm, m in (("全部", X), ("主(合わせ)", X[X.組_合わせ == "主"]), ("主(K23数え)", X[X.組_合わせ_K23数え == "主"])):
        a = m[(m.K24 == OK) & (m.K40_今 == NG)]; c = m[(m.K40_今 == NG) & (m.K40_s2 == OK)]
        print(nm, len(m), "今", m.K40_今.value_counts().to_dict(), "s2", m.K40_s2.value_counts().to_dict(), "K24○&今×", len(a), "うち s2", a.K40_s2.value_counts().to_dict())
        print("  今×→s2○", len(c), "選んだ足の印", c.印の種類.value_counts().to_dict())
        print("  印ごと(重なる印・1行に複数あり)", {k: int(c.重なる印の種類.str.contains(k).sum()) for k in K24.KIND.values()}, "名前の付く反転の足", c.名前の付く反転の足がある.value_counts().to_dict())


def cut(i):
    """入る時刻より後の分足を消して i 行(id の sha256 の順)。1 本で走らせる。"""
    X = rd("step_cx3_k40s2.csv.gz"); C = R3.Ctx(); bad = []; T = {x["id"]: x for x in targets()}
    done = {"R0603", "R2015", "R1141", "X1951", "R1840", "X2603"}                  # 先に見た 6 行(違い 0)
    Y = X.set_index("id", drop=False).loc[sorted((q for q in X.id if q not in done), key=lambda q: hashlib.sha256(q.encode()).hexdigest())[:int(i)]]
    for q in Y.to_dict("records"):
        x = T[q["id"]]; t5 = np.datetime64(x["時刻"][:16], "m"); t5 = t5 - np.timedelta64(int(x["時刻"][14:16]) % 5, "m")   # 5分の区切りまでさかのぼって消す(途中の足を作らない)
        o_ = C.cut(str(t5)); J0 = C.J
        o_.J.R = {x["id"]: J0.R[x["id"]]}; o_.J.one = type(J0).one.__get__(o_.J)
        o = one(o_, x); d = [k for k in o if str(o[k]) != q[k]]
        if d: bad.append((q["id"], d))
        print(q["id"], d, flush=True)
    print("済 違い", len(bad), bad)


if __name__ == "__main__":
    dict(run=run, merge=merge, cut=cut)[sys.argv[1]](*sys.argv[2:])
