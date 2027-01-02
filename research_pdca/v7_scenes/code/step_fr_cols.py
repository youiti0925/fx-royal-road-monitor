"""実験・観測専用。手順FR: K57_main(利確の前後3pipsに日足・週足の山谷(抜かれた物も)、4時間足の山谷(まだ終値で越えられていない物だけ)、1円の節目があれば○。今○の行はそのまま)。K57_全部数える は4時間足の抜かれた物も入れると K34_理由。
入る時刻より後の足は使わない。勝ち負けは読まない。元の表は変えない。
python3 -B code/step_fr_cols.py part 秒 | table | check | cut"""
import gzip, importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"; W = Path("/tmp/claude-0/s/297670254253/scratchpad/fr")
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
K = L("fr_k10", "step_dw6_k10.py"); CY = L("fr_cy", "step_cy_build.py")
np, pd, rd, read, AV = CY.np, CY.pd, CY.rd, CY.read, CY.AV
OK, NG, TOL = "○", "×", read.Z                  # 0.03円 = 3pips
ORDER = ("週足の山谷", "日足の山谷", "4時間足の山谷", "1円の節目")


def walls(d, T, sg, E, every=False):
    """-> [(値段, 種類)]。step_dc_cols.wall_times と同じ山谷 + step_dw6_k10 の昔の週足の壁。1円は別。"""
    out = []
    for tf, src in (("H4", "4時間足の山谷"), ("D", "日足の山谷")):
        n = d.n_at(tf, T); P = np.array(sorted(read.pivots(d, tf)[0 if sg > 0 else 1]), int); P = P[P <= n - 1 - read.WING[tf]]
        if tf == "H4": P = P[P >= AV.start_of(d, tf, n)]
        px = d.arr[tf][1 if sg > 0 else 2][P]
        if tf == "H4" and not every and len(P): px = px[~AV.broken_mask(d, tf, T, P, px, sg)]
        out += [(float(v), src) for v in px]
    for tf, src, k, last in (("D", "日足の山谷", 5, 800), ("W", "週足の山谷", 2, 200)):
        n = d.n_at(tf, T); a = max(0, n - last); o, h, l, c = (v[a:n] for v in d.arr[tf])
        out += [(float(p), src) for p, _i in read.upper.pivots_k(pd.DataFrame(dict(o=o, h=h, l=l, c=c)), k)]
    out += [(p, "週足の山谷") for p, _q in K.old_weeks(CY, d, T, sg, E)]
    return [(round(p, 3), s) for p, s in out]


def walls2(d, T, sg, E, every=False):
    """確かめ用の別の書き方: 山谷を 1 本ずつ数える。"""
    out = []
    def piv(x, j, n, k, up, strict):
        if j - k < 0 or j + k > n - 1: return False
        s = 1 if up else -1; v = s * x[j]
        left = all(v > s * x[i] if strict else v >= s * x[i] for i in range(j - k, j))
        return left and all(v >= s * x[i] for i in range(j + 1, j + k + 1))
    up = sg > 0
    for tf, src in (("H4", "4時間足の山谷"), ("D", "日足の山谷")):
        n = d.n_at(tf, T); x = d.arr[tf][1 if up else 2]; first = max(0, n - 600) if tf == "H4" else 0
        got = [j for j in range(first, n) if piv(x, j, n, 5, up, True)]
        if tf == "H4" and not every:
            cl = d.arr[tf][3]; t1 = d.end[tf][n - 1]; tail = d.arr["M5"][3][d.n_at("M5", t1):d.n_at("M5", T)]
            got = [j for j in got if not any(sg * (q - x[j]) > .01 + 1e-9 for q in list(cl[j + 1:n]) + list(tail))]
        out += [(float(x[j]), src) for j in got]
    for tf, src, k, last in (("D", "日足の山谷", 5, 800), ("W", "週足の山谷", 2, 200)):
        n = d.n_at(tf, T); a = max(0, n - last); _o, h, l, _c = d.arr[tf]
        for x, u in ((h, True), (l, False)):
            x = x[a:n]; out += [(float(x[j]), src) for j in range(len(x)) if piv(x, j, len(x), k, u, False)]
    n = d.n_at("W", T); x = d.arr["W"][1 if up else 2]; c = d.arr["W"][3]
    t1 = d.end["W"][n - 1]; c5 = d.arr["M5"][3][d.n_at("M5", t1):d.n_at("M5", T)]
    for j in range(0, n - 200):
        v = float(x[j])
        if not (sg * (v - E) > 1e-9 and piv(x, j, n, 5, up, True)): continue
        later = list(c[j + 1:n]) + list(c5)
        if not any(sg * (q - v) > .01 + 1e-9 for q in later): out.append((v, "週足の山谷"))
    return [(round(p, 3), s) for p, s in out]


def near(ws, tp):
    got = [(round(abs(p - tp) * 100, 1), ORDER.index(s), p) for p, s in ws if abs(p - tp) <= TOL + 1e-9]
    y = float(np.round(tp))
    if abs(y - tp) <= TOL + 1e-9: got.append((round(abs(y - tp) * 100, 1), ORDER.index("1円の節目"), y))
    return sorted(got)


def alive(d, r):
    """比べる列: 近い山谷のうち、入る時刻までに終値で 1pip より先へ抜かれていない物があるか(1円の節目は抜けを問わない)。"""
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1; tp = float(r["利確"]); E = float(r["入る値段"])
    for tf in ("H4", "D", "W"):
        n = d.n_at(tf, T); P = np.array(sorted(read.pivots(d, tf)[0 if sg > 0 else 1]), int); P = P[P <= n - 1 - read.WING[tf]]
        if tf == "H4": P = P[P >= AV.start_of(d, tf, n)]
        px = d.arr[tf][1 if sg > 0 else 2][P]; m = np.abs(np.round(px, 3) - tp) <= TOL + 1e-9
        if m.any() and (~AV.broken_mask(d, tf, T, P[m], px[m], sg)).any(): return "抜かれていない山谷あり"
    return "1円の節目あり(抜かれていない山谷は無い)" if abs(np.round(tp) - tp) <= TOL + 1e-9 else "抜かれた山谷だけ"


def inputs():
    M = rd("step_dw7_main.csv.gz"); a = rd("step_dw6_cols.csv.gz").set_index("id").K57.to_dict(); t = rd("step_dw6b_tri.csv.gz").set_index("id").K57.to_dict()
    return M, {i: t.get(i, a.get(i, "")) for i in M.id}


def one(d, r, prev, fn=walls):  # K57
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1; E = float(r["入る値段"]); tp = float(r["利確"])
    got = near(fn(d, T, sg, E), tp); al = near(fn(d, T, sg, E, True), tp)
    o = dict(id=r["id"], 形=r["形"], 組=r["組_合わせ"], 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"], 入る値段=r["入る値段"], 利確=r["利確"], 利確の種類=r["利確の種類"],
             K57_前=prev, K57_main=OK if prev == OK or got else prev, K57_全部数える=OK if prev == OK or al else prev, K57_近い線の種類="", K57_近い線の値段="", K57_差pips="", K57_線の側="", K57_近い線の全部=" / ".join(dict.fromkeys(f"{ORDER[k]} {p:.3f}" for _d, k, p in got)))
    if got:
        dist, k, p = got[0]
        side = "同じ" if dist <= .06 else "利確が線の手前" if sg * (p - tp) > 0 else "利確が線を越えた先"
        o.update(K57_近い線の種類=ORDER[k], K57_近い線の値段=f"{p:.3f}", K57_差pips=dist, K57_線の側=side)
    o["K57_理由"] = ("前から○" if prev == OK else f"利確 {tp:.3f} から {o['K57_差pips']}pips に {o['K57_近い線の種類']} {o['K57_近い線の値段']}({o['K57_線の側']})" if got
                    else f"利確 {tp:.3f} の前後3pipsに日足・週足・4時間足の山谷も1円の節目も無い")
    return o


def part(sec):
    t0 = time.time(); W.mkdir(parents=True, exist_ok=True); p = W / "part.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    M, prev = inputs(); d = CY.A.load()[2]
    for r in M.to_dict("records"):
        if r["id"] in done: continue
        if time.time() - t0 > sec: break
        done[r["id"]] = one(d, r, prev[r["id"]])
    p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(M))


def k34_text():
    """二つの山・底の線の行: step_dn3_k34 の数字を文にする。-> {id: (文, 出し直した答え)}"""
    X = rd("step_dn3_k34.csv.gz"); out = {}
    for r in X[X.形 == "e2"].to_dict("records"):
        dep, pips = float(r["depth_atr"]), float(r["depth_pips"]); atr = pips / dep if dep else 0
        diff = abs(float(r["a_px"]) - float(r["b_px"])) * 100
        level = r["K34_main"] == OK; deep = dep >= 1.5 - 1e-9; what = "山" if "山" in r["型"] else "底"
        t = (f"二つの{what}({r['型の足']}足) {float(r['a_px']):.3f} と {float(r['b_px']):.3f}。高さの差 {diff:.1f}pips"
             f"({f'普段の足の幅の{diff / atr:.2f}本分。' if atr else ''}0.5本分以内の条件は{'○' if level else '×'})。"
             f"間の振れは {pips:.1f}pips = 普段の足の幅の {dep:.2f} 本分で、1.5本分に{'届いた' if deep else '届かない'}。答え {OK if level and deep else NG}")
        out[r["id"]] = (t, OK if level and deep else NG)
    return out


def table():
    done = pickle.loads((W / "part.pkl").read_bytes()); M, prev = inputs(); X = pd.DataFrame([done[i] for i in M.id]); assert len(X) == 2892
    k = k34_text(); now = rd("step_fb2_cols.csv.gz").set_index("id").K34_fb2.to_dict()
    X["K34_理由"] = [k[i][0] if i in k else "" for i in X.id]
    bad = [(i, now.get(i), a) for i, (_t, a) in k.items() if now.get(i) != a]
    d = CY.A.load()[2]; R = M.set_index("id", drop=False)
    X["K57_近い線の抜け"] = [alive(d, R.loc[i].to_dict()) if k else "" for i, k in zip(X.id, X.K57_近い線の種類)]
    X["K57_抜かれた線を除くと"] = [OK if p == OK or (k and a != "抜かれた山谷だけ") else p for p, k, a in zip(X.K57_前, X.K57_近い線の種類, X.K57_近い線の抜け)]
    m = X[X.組 == "主"]; f = m[(m.K57_前 != OK) & (m.K57_main == OK)]
    print("主の×→○の近い線", f.K57_近い線の抜け.value_counts().to_dict(), "抜かれた線を除くと○", int((m.K57_抜かれた線を除くと == OK).sum()))
    head = "# 実験・観測専用 / 売買未使用。手順FR。K57_main(利確の前後3pips)と K34_理由(二つの山・底の線の行)。作り方 code/step_fr_cols.py。勝ち負けは無い。\n"
    (TAB / "step_fr_cols.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    m = X[X.組 == "主"]
    f = m[(m.K57_前 != OK) & (m.K57_main == OK)]
    print("主 × 前", int((m.K57_前 != OK).sum()), "後", int((m.K57_main != OK).sum()), "×→○", len(f), "全部数える×→○", int(((m.K57_前 != OK) & (m.K57_全部数える == OK)).sum()))
    print("  一番近い線の種類", f.K57_近い線の種類.value_counts().to_dict(), "側", f.K57_線の側.value_counts().to_dict())
    print("  帯の中の種類の組", f.K57_近い線の全部.map(lambda v: "+".join(sorted({x.rsplit(" ", 1)[0] for x in v.split(" / ")}))).value_counts().to_dict())
    print("K34 文", len(k), "答えが違う", len(bad), bad[:5])
    for nm, z in (("全部", X), ("主", m)):
        f = z[(z.K57_前 != OK) & (z.K57_main == OK)]
        print(nm, len(z), "前", z.K57_前.value_counts().to_dict(), "後", z.K57_main.value_counts().to_dict(), "×→○", len(f), "形", f.形.value_counts().to_dict())
        print("  種類", f.K57_近い線の種類.value_counts().to_dict(), "側", f.K57_線の側.value_counts().to_dict())
    print(m[(m.K57_前 != OK) & (m.K57_main == OK)][["id", "向き", "利確", "K57_近い線の全部"]].to_string(index=False))
    print(X[X.id.isin(["R1279", "X0565", "X0566"])][["id", "利確", "利確の種類", "K57_前", "K57_main", "K57_近い線の種類", "K57_近い線の値段", "K57_差pips"]].to_string(index=False))


def check(sec):
    t0 = time.time(); p = W / "check.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    M, prev = inputs(); d = CY.A.load()[2]
    for r in M.to_dict("records"):
        if r["id"] in done: continue
        if time.time() - t0 > sec: break
        done[r["id"]] = one(d, r, prev[r["id"]], walls2)
    p.write_bytes(pickle.dumps(done)); print("別の書き方", len(done), "/", len(M))
    if len(done) == len(M):
        a = pickle.loads((W / "part.pkl").read_bytes())
        keys = ("K57_main", "K57_全部数える", "K57_近い線の値段", "K57_差pips", "K57_近い線の種類", "K57_近い線の全部")
        for c in keys:
            bad = [i for i in M.id if (set(str(a[i][c]).split(" / ")) != set(str(done[i][c]).split(" / ")))]
            print(c, "違う行", len(bad), bad[:6])


def cut():
    X = rd("step_fr_cols.csv.gz"); M, prev = inputs(); d = CY.A.load()[2]
    f = X[(X.K57_前 != OK) & (X.K57_main == OK)]
    ids = list(f.id.sample(15, random_state=1)) + list(X[~X.id.isin(f.id)].id.sample(15, random_state=2)); bad = []
    for r in M[M.id.isin(ids)].to_dict("records"):
        T = np.datetime64(r["入る時刻_utc"][:16], "ns")
        end = {t: d.end[t][:d.n_at(t, T)] for t in d.arr}; arr = {t: tuple(v[:len(end[t])] for v in d.arr[t]) for t in d.arr}
        x = read.D(arr, end, d.X["atr"]); a, b = one(d, r, prev[r["id"]]), one(x, r, prev[r["id"]])
        if a != b: bad.append(r["id"])
    print("後の足を消した", len(ids), "行 違う", len(bad), bad)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "part": part(float(sys.argv[2]))
    elif c == "table": table()
    elif c == "check": check(float(sys.argv[2]))
    elif c == "cut": cut()
