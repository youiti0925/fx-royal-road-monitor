"""実験。観測専用 / 売買未使用。手順CK: K24 の × で理由が空の線の行に、理由を数字で書く。答えは step_cz_k24t のまま(作り直して同じかを確かめる)。勝ち負けは読まない。
作り方(step_cz_k24t.one)で × になるのは「帯に届いたひとかたまりがあり、その最初の足〜入る時刻の5分足に 4 種類の足が 1 本も無い」時だけ(届いていなければ K24_fix のまま)。
python -B step_ck_k24why.py   -> tables/step_ck_k24_why.csv.gz。10 行は 5 分足を 1 分足から自分で作り直して数える。"""
import gzip
import hashlib
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
t0 = time.time()
H = Path(__file__).resolve().parent; TAB = H.parent / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ck_k24why.pkl")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, H / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


def own_check(J, T, i, T_s, o):
    """5分足を 1 分足から作り直し、足の条件を別に書いて数える。帯の線と幅だけは作り手の値を使う。"""
    np, pd = T.np, T.pd
    m = J.minutes if hasattr(J, "minutes") else T.K.V.minutes()
    m = m[(m.t < np.datetime64(T_s, "ns")) & (m.t >= np.datetime64(T_s, "ns") - np.timedelta64(20, "D"))]
    b = m.groupby(m.t.dt.floor("5min")).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    end = (b.index + pd.Timedelta("5min")).values; b = b.reset_index(drop=True)
    keep = end <= np.datetime64(T_s, "ns"); end, b = end[keep], b[keep]             # 入る時刻にまだ閉じていない足は数えない
    pc = b.c.shift().fillna(b.c); atr = (np.maximum(b.h, pc) - np.minimum(b.l, pc)).ewm(alpha=1 / 14, adjust=False).mean().values
    y = J.R[i]["ev"]; sg = 1 if y["side"] == "買い" else -1; w = o["_o"]["_w"]; line = o["_o"]["_line"]; J_end = J.b5["end"]
    first = int(np.searchsorted(end, J_end[o["_start"]])); n = len(b); assert end[first] == J_end[o["_start"]]
    found = 0
    for j in range(first, n):
        oo, h, l, c = b.o[j], b.h[j], b.l[j], b.c[j]; po, pcl = b.o[j - 1], b.c[j - 1]
        x = line(int(np.searchsorted(J_end, end[j]))); body = abs(c - oo)
        wick = min(oo, c) - l if sg > 0 else h - max(oo, c); other = h - max(oo, c) if sg > 0 else min(oo, c) - l; tip = l if sg > 0 else h
        a = sg * (tip - x) <= w + 1e-9 and sg * (c - x) > w + 1e-9 and wick > 1e-9 and wick >= 0.5 * body - 1e-9
        p = l <= x + w + 1e-9 and h >= x - w - 1e-9 and wick > body + 1e-9 and wick > other + 1e-9
        engulf = sg * (c - oo) > 0 and sg * (pcl - po) < 0 and max(oo, c) >= max(po, pcl) - 1e-9 and min(oo, c) <= min(po, pcl) + 1e-9 and body > abs(pcl - po) and body >= .5 * atr[j] - 1e-9
        power = sg * (c - oo) > 0 and body >= 2 * atr[j] - 1e-9
        found += bool(a or p or engulf or power)
    return n - first, found


def main():
    Tm = _load("ckw_t", "step_cz_k24t.py"); pd, np = Tm.pd, Tm.np
    cache = WORK.parent / "ck_cc_bars.pkl"; make = Tm.S.K.bars            # 足の束を作るだけで約 45 秒かかるので 1 回目に控える
    if not cache.exists():
        cache.write_bytes(pickle.dumps(make(Tm.S.K.V.minutes()))); print("足の束を控えた。もう一度動かす"); return
    Tm.S.K.bars = lambda m: pickle.loads(cache.read_bytes())
    rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
    K = rd("step_cz_k24t.csv.gz"); R = rd("step_dw6_main.csv.gz").set_index("id")
    X = K[K.id.isin(R.index[R["形"] == "e2"])]
    need = X[(X.K24_sign2 == "×") & (X.sign2_kind == "")]
    done = pickle.loads(WORK.read_bytes()) if WORK.exists() else {}
    J = None
    check = sorted(need.id, key=lambda i: hashlib.sha256(i.encode()).hexdigest())[:10]
    for r in need.itertuples():
        if r.id in done: continue
        if time.time() - t0 > 600: break
        J = J or Tm.S.Judge()
        T_s = R.at[r.id, "入る時刻_utc"][:16]; assert T_s == r.time_used[:16] and T_s < "2024-02-01"
        o = Tm.one(J, r.id, r.time_used)
        assert o["K24_sign2"] == "×" and not o["_signs"] and o["_start"] is not None, (r.id, o["K24_sign2"])
        n = o["_o"]["_n"] - o["_start"]
        d = dict(n=n, start=str(J.b5["end"][o["_start"]])[:16], touch_last=str(J.b5["end"][o["_end"]])[:16])
        if r.id in check: d["own"] = own_check(J, Tm, r.id, T_s, o)
        done[r.id] = d; WORK.write_bytes(pickle.dumps(done))
    left = len(need) - sum(i in done for i in need.id)
    print("残り", left, "/", len(need))
    if left: return
    out = []
    for r in X.itertuples():
        if r.id in done:
            d = done[r.id]; T_s = R.at[r.id, "入る時刻_utc"][:16]
            why = (f"帯に届いた戻りの最初の足 {d['start']} から入る時刻 {T_s} までの 5 分足 {d['n']} 本に、4 種類の足が 0 本((a)帯の外で閉じ、線の側のひげが実体の半分以上 "
                   "(a2)帯に届いたピンバー(線の側のひげが実体より長く反対のひげより長い) (b)入る向きの包み足 (c)入る向きの実体が ATR の 2 倍以上)")
        else: why = " ".join(x for x in (r.sign2_kind, r.sign2_t) if x) or "帯に届いていない(K24_fix のまま)"
        out.append(dict(id=r.id, K24=r.K24_sign2, 理由=why))
    head = "# 実験。観測専用 / 売買未使用。手順CK。K24(step_cz_k24t の K24_sign2)の理由の文。作り方 code/step_ck_k24why.py。勝ち負けは無い。\n"
    (TAB / "step_ck_k24_why.csv.gz").write_bytes(gzip.compress((head + pd.DataFrame(out).to_csv(index=False)).encode(), mtime=0))
    bad = [(i, done[i]["n"], done[i]["own"]) for i in check if done[i]["own"] != (done[i]["n"], 0)]
    print("書いた", len(out), "自分で数えた", len(check), "行。合わない", bad, [(i, done[i]["n"]) for i in check])


if __name__ == "__main__":
    main()
