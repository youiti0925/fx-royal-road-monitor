"""実験。観測専用。手順FZ5: 三角の控え(入る時刻・向き・損切り・利確は書かない)と、draft_count/fz5_tri_text.csv の文の確かめ(文の数字だけで書いた探し方が、三角の表と同じ三角を出すか)。
勝ち負けは読まない。各足の終わりでは、その足までの足だけを使う。作った人の関数は呼ばない(足の配列は step_fz_dump.py の控え)。
python -B code/step_fz5_tri.py scan i n 秒 / join(確かめ) / dump"""
import gzip, io, pickle, sys, time
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; W = Path("/tmp/claude-0/s/297670254253/scratchpad/fz")
rd = lambda f: pd.read_csv(H / f"tables/{f}.csv.gz", comment="#", dtype=str, keep_default_na=False)
T0, T1 = np.datetime64("2022-02-11", "ns"), np.datetime64("2024-02-01", "ns")
TRI = ("対称三角", "上昇三角", "下降三角")


def atr(h, l, c):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h, pc) - np.minimum(l, pc)
    return pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values


class TF:
    def __init__(self, b, tf):
        _o, self.h, self.l, self.c = b["arr"][tf]; self.end = np.asarray(b["end"][tf], "datetime64[ns]"); self.atr = atr(self.h, self.l, self.c); self.memo = {}
        self.piv = {}
        for up, x in ((True, self.h), (False, -self.l)):
            self.piv[up] = np.flatnonzero(x >= pd.Series(x).rolling(5, center=True).max().values)

    def line(self, up, n, N):
        """足 0..n-1 が閉じた時の線。-> (a, 値a, b, 傾き, 触れの足)"""
        k = (up, n, N)
        if k in self.memo: return self.memo[k]
        sg = 1 if up else -1; px = self.h if up else self.l; y = sg * px; yc = sg * self.c
        L = self.piv[up]; L = L[np.searchsorted(L, n - N):np.searchsorted(L, n - 3, "right")]
        best = None
        if len(L) >= 4:
            tol = .25 * self.atr[n - 1]; s = int(L[np.argmax(y[L])])
            for e in L.tolist():
                if abs(e - s) < 20: continue
                a, b = min(s, e), max(s, e); sl = (y[b] - y[a]) / (b - a)
                M = L[(L >= a + 4) & (L <= b - 4)]; near = M[np.abs(y[M] - (y[a] + sl * (M - a))) <= tol]
                touches = []
                for i in near.tolist():
                    if not touches or i - touches[-1] >= 4: touches.append(i)
                if len(touches) < 2: continue
                key = (abs(sl), len(touches), b)
                if best is not None and not key > best[0]: continue
                if (yc[a:n] > y[a] + sl * (np.arange(a, n) - a) + .001).any(): continue
                best = (key, (a, float(px[a]), b, float(sg * sl), touches))
        self.memo[k] = None if best is None else best[1]
        return self.memo[k]

    def named(self, n, N):
        U, D = self.line(True, n, N), self.line(False, n, N)
        if U is None or D is None: return None
        at = lambda L, i: L[1] + L[3] * (i - L[0])
        left = max(U[0], D[0]); span = n - left
        if span < 10: return None
        w0, wn = at(U, left) - at(D, left), at(U, n) - at(D, n)
        if w0 <= 0 or wn <= 0: return None
        flat = lambda s: 0 if abs(s * span) <= .25 * w0 else int(np.sign(s))
        a, b = flat(U[3]), flat(D[3]); conv = wn <= .75 * w0 + 1e-9; name = None
        if conv and a == b and a != 0: name = "ウェッジ"
        elif conv and a * b == -1: name = "対称三角" if a < 0 else None
        elif conv and a == 0 and b == 1: name = "上昇三角"
        elif conv and a == -1 and b == 0: name = "下降三角"
        elif .75 * w0 < wn <= 1.25 * w0 and a == b and a != 0 and span <= 100:
            z = max(0, left - span); mid = (at(U, left) + at(D, left)) / 2
            up_b = left > z and mid - self.l[z:left].min() >= 2 * w0; dn_b = left > z and self.h[z:left].max() - mid >= 2 * w0
            pole = 1 if up_b and not dn_b else -1 if dn_b and not up_b else 0
            if pole == -a: name = "旗"
        if name is None: return None
        return name, U, D

    def pick(self, n):
        for born in range(n, max(n - 24, 60), -1):
            for N in (210, 120, 60):
                if born < N: continue
                q = self.named(born, N)
                if q is None: continue
                name, U, D = q; left = max(U[0], D[0])
                if all(sum(k >= left for k in (L[0], L[2], *L[4])) >= 1 for L in (U, D)):
                    return (name, U, D) if name in TRI else None
        return None


def scan(i, n, sec):
    t0 = time.time(); b = pickle.loads((W / "bars.pkl").read_bytes()); p = W / f"tri_{i}_{n}.pkl"
    done = pickle.loads(p.read_bytes()) if p.exists() else dict(pos={}, got={})
    for tf in ("M15", "M5"):
        F = TF(b, tf); a, z = int(np.searchsorted(F.end, T0, "right")), int(np.searchsorted(F.end, T1, "right"))
        cut = np.linspace(a, z, n + 1).astype(int); j = done["pos"].get(tf, int(cut[i])); m = 0
        while j < cut[i + 1]:
            if time.time() - t0 > sec: break
            q = F.pick(j + 1)
            if q:
                name, U, D = q; key = (tf, U[0], U[2], D[0], D[2])
                if key not in done["got"]: done["got"][key] = dict(n=j + 1, name=name)
            j += 1; m += 1
            if m % 500 == 0: F.memo = {k: v for k, v in F.memo.items() if k[1] > j - 30}
        done["pos"][tf] = j
        if j < cut[i + 1]:
            p.write_bytes(pickle.dumps(done)); print(i, "途中", tf, j - cut[i], "/", cut[i + 1] - cut[i]); return
    done["fin"] = True; p.write_bytes(pickle.dumps(done)); print(i, "済み", len(done["got"]))


def table_keys(b):
    Y = rd("step_bl_tri"); out = {}
    for r in Y.to_dict("records"):
        e = np.asarray(b["end"][r["tf"]], "datetime64[ns]")
        ix = [int(np.searchsorted(e, np.datetime64(r[f"{s}_{q}_t"], "ns"))) for s in ("upper", "lower") for q in "ab"]
        out[r["id"]] = ((r["tf"], *ix), r, e)
    return out


def join():
    b = pickle.loads((W / "bars.pkl").read_bytes()); got = {}; parts = [pickle.loads(p.read_bytes()) for p in W.glob("tri_*.pkl")]
    assert parts and all(x.get("fin") for x in parts), "まだ途中の組がある"
    for x in parts:
        for k, v in x["got"].items():
            if k not in got or v["n"] < got[k]["n"]: got[k] = v
    T = table_keys(b); mine = set(got); theirs = {v[0] for v in T.values()}
    late = [i for i, (k, r, e) in T.items() if k in got and str(e[got[k]["n"] - 1])[:16] != r["found_t"]]
    names = [i for i, (k, r, e) in T.items() if k in got and got[k]["name"] != r["name"]]
    print("文から作った三角", len(mine), "表の三角", len(theirs), "両方", len(mine & theirs), "文だけ", len(mine - theirs), "表だけ", len(theirs - mine), "見つけた時刻が違う", len(late), "呼び名が違う", len(names))


def dump():
    b = pickle.loads((W / "bars.pkl").read_bytes()); rows = []
    for i, (k, r, e) in table_keys(b).items():
        _tf, ua, ub, da, db = k; o = dict(id=i, 三角の足=r["tf"])
        for tag, a, z, s in (("上", ua, ub, "upper"), ("下", da, db, "lower")):
            for q, n in (("1", a), ("2", z)):
                o.update({f"{tag}{q}_番号": n, f"{tag}{q}_閉じた時刻_utc": str(e[n])[:16], f"{tag}{q}_値段": r[f"{s}_{'a' if q == '1' else 'b'}_px"]})
        su = (float(r["upper_b_px"]) - float(r["upper_a_px"])) / (ub - ua); sd = (float(r["lower_b_px"]) - float(r["lower_a_px"])) / (db - da)
        left = max(ua, da); w0 = float(r["upper_a_px"]) + su * (left - ua) - float(r["lower_a_px"]) - sd * (left - da)
        o.update(見つけた時刻_utc=r["found_t"], 交わる所_番号=round(left + w0 / (sd - su), 3) if sd - su > 0 else "交わらない", 交わる所_時刻_utc=r["apex_t"])
        rows.append(o)
    X = pd.DataFrame(rows); assert len(X) == 446
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as g:
        g.write(("# 実験・観測専用。手順FZ5: 三角の控え。番号は、その足(Bid)の 2022-02-11 00:00 UTC からの最初の足を 0 とした通し番号。入る時刻・向き・損切り・利確は書いていない。\n" + X.to_csv(index=False)).encode())
    (H / "tables/step_fz5_tri_dump.csv.gz").write_bytes(buf.getvalue()); print(len(X), list(X.columns))


if __name__ == "__main__":
    {"scan": lambda: scan(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])), "join": join, "dump": dump}[sys.argv[1]]()
