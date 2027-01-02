"""実験・観測専用。手順TR(K57): 決め20(800本より昔の日足の山谷は、まだ越えられていない物だけ = step_dw6_k10.old_walls)と
決め6(4時間足の山谷の「越えた」は、山谷の後の5分足の終値も見る = step_ba3_table.beyond_after)を K57_main に当てる。
入る時刻より後の足は使わない。勝ち負けは読まない。元の表は変えない。
python3 -B code/step_tr_k57.py part 秒 | table | check 秒 | cut 秒"""
import gzip, importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"; W = Path("/tmp/claude-0/s/297670254253/scratchpad/tr_k57")
_s = importlib.util.spec_from_file_location("tr_fr", H / "code/step_fr_cols.py"); F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)
np, pd, rd, read, AV, CY, K = F.np, F.pd, F.rd, F.read, F.AV, F.CY, F.K
OK, NG = F.OK, F.NG
OUT = TAB / "step_tr_k57.csv.gz"
VARS = {"今": (), "20": (20,), "6": (6,), "新": (6, 20)}      # 当てる決め
COLS = ("K57_main", "K57_理由", "K57_近い線の種類", "K57_近い線の値段", "K57_差pips", "K57_線の側", "K57_近い線の全部")


def tagged(d, T, sg, E):
    """-> [(値段, 種類, 外す決めの番号 or 0)]。step_fr_cols.walls と同じ並びに印を付ける。"""
    out = []
    for tf, src in (("H4", "4時間足の山谷"), ("D", "日足の山谷")):
        n = d.n_at(tf, T); P = np.array(sorted(read.pivots(d, tf)[0 if sg > 0 else 1]), int); P = P[P <= n - 1 - read.WING[tf]]
        if tf == "H4": P = P[P >= AV.start_of(d, tf, n)]
        px = d.arr[tf][1 if sg > 0 else 2][P]; tag = np.zeros(len(P), int)
        if tf == "H4" and len(P):
            keep = ~AV.broken_mask(d, tf, T, P, px, sg); P, px = P[keep], px[keep]; tag = np.zeros(len(P), int)
            if len(P): tag[np.asarray(CY.A3.beyond_after(d, T, sg, tf, P, px, d.end["M5"][0]), bool)] = 6
        if tf == "D":
            alive = {q for _p, q in K.old_walls(CY, d, T, sg, E)}
            tag = np.array([20 if q < n - AV.LOOK["D"] and int(q) not in alive else 0 for q in P], int)
        out += [(float(v), src, int(t)) for v, t in zip(px, tag)]
    for tf, src, k, last in (("D", "日足の山谷", 5, 800), ("W", "週足の山谷", 2, 200)):
        n = d.n_at(tf, T); a = max(0, n - last); o, h, l, c = (v[a:n] for v in d.arr[tf])
        out += [(float(p), src, 0) for p, _i in read.upper.pivots_k(pd.DataFrame(dict(o=o, h=h, l=l, c=c)), k)]
    out += [(p, "週足の山谷", 0) for p, _q in K.old_weeks(CY, d, T, sg, E)]
    return [(round(p, 3), s, t) for p, s, t in out]


def row(d, r, prev):  # K57
    """-> {版: step_fr_cols.one の結果}。新には、帯の中で外した線を覚える。"""
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1
    assert T < np.datetime64("2024-02-01")
    ws = tagged(d, T, sg, float(r["入る値段"])); res = {}
    for name, ds in VARS.items():
        fn = lambda *a, ds=ds: [(p, s) for p, s, t in ws if t not in ds]
        res[name] = {k: v for k, v in F.one(d, r, prev, fn).items() if k in COLS}
    tp = float(r["利確"])
    res["外した"] = sorted({(t, s, p) for p, s, t in ws if t and abs(p - tp) <= F.TOL + 1e-9})
    return res


def _run(name, sec, fn):
    t0 = time.time(); W.mkdir(parents=True, exist_ok=True); p = W / f"{name}.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    M, prev = F.inputs(); d = CY.A.load()[2]
    for r in M.to_dict("records"):
        if r["id"] in done: continue
        if time.time() - t0 > sec: break
        done[r["id"]] = fn(d, r, prev[r["id"]])
    p.write_bytes(pickle.dumps(done)); print(name, len(done), "/", len(M))
    return M, done


def same(a, b):
    return set(str(a).split(" / ")) == set(str(b).split(" / "))


def table():
    done = pickle.loads((W / "part.pkl").read_bytes()); M, _prev = F.inputs(); assert len(M) == 2892
    old = rd("step_fr_cols.csv.gz").set_index("id")
    bad = {c: [i for i in M.id if not same(done[i]["今"][c], old.at[i, c])] for c in COLS}
    print("今の主の作り直し 違い", {c: len(v) for c, v in bad.items()}); assert not any(bad.values())
    it = rd("step_ck_items3.csv.gz") if (TAB / "step_ck_items3.csv.gz").exists() else None
    if it is not None and "K57" in it.columns:
        z = it.set_index("id").K57; print("step_ck_items3 の K57 と step_fr_cols の違い", sum(z.get(i) != old.at[i, "K57_main"] for i in M.id))
    rows = []
    for i in M.id:
        v = done[i]; now, new = v["今"], v["新"]
        nums = [str(n) for n in (6, 20) if any(not same(v[str(n)][c], now[c]) for c in COLS)]
        if not nums and any(not same(new[c], now[c]) for c in COLS): nums = ["6", "20"]
        why = new["K57_理由"]
        if nums and v["外した"]: why += "。抜かれていて数えない線: " + "・".join(f"{s} {p:.3f}(決め{t})" for t, s, p in v["外した"])
        o = dict(id=i, K57=new["K57_main"], K57_前=now["K57_main"], K57_理由=why)
        o.update({c: new[c] for c in COLS[2:]}); o.update({c + "_前": now[c] for c in COLS[2:]})
        o["変わった決め"] = ",".join(nums); rows.append(o)
    X = pd.DataFrame(rows)
    head = "# 実験・観測専用 / 売買未使用。手順TR。K57(決め6: 4時間足の山谷は後の5分足の終値でも越えた。決め20: 800本より昔の日足の山谷は未だ越えていない物だけ)。_前は今の主 step_fr_cols。作り方 code/step_tr_k57.py。勝ち負けは無い。\n"
    OUT.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    g = M.set_index("id"); X["組"] = g.組_合わせ.reindex(X.id).values; X["形"] = g.形.reindex(X.id).values
    for n in ("6", "20", "新"):
        ch = [i for i in M.id if done[i][n]["K57_main"] != done[i]["今"]["K57_main"]]
        col = [i for i in M.id if any(not same(done[i][n][c], done[i]["今"][c]) for c in COLS if c != "K57_理由")]
        print("版", n, "答えが変わる", len(ch), [(i, done[i]["今"]["K57_main"] + ">" + done[i][n]["K57_main"], g.at[i, "組_合わせ"], g.at[i, "形"]) for i in ch])
        print("   壁の列が変わる行", len(col), "主", int((g.組_合わせ.reindex(col) == "主").sum()))
    for nm, z in (("全部", X), ("主", X[X.組 == "主"])):
        print(nm, len(z), "前", z.K57_前.value_counts().to_dict(), "後", z.K57.value_counts().to_dict())
    print(X[X.K57 != X.K57_前][["id", "組", "形", "K57_前", "K57", "変わった決め", "K57_理由"]].to_string(index=False))


def check_row(d, r, prev):
    """別の書き方(step_fr_cols.walls2 に、1本ずつ数える2つの絞りを足す)。"""
    def fn(d_, T, sg, E, every=False):
        if every: return []          # 比べる列(全部数える)はここでは見ない
        base = F.walls2(d_, T, sg, E)
        nD = d_.n_at("D", T); xD = d_.arr["D"][1 if sg > 0 else 2]; nH = d_.n_at("H4", T); xH = d_.arr["H4"][1 if sg > 0 else 2]
        n5 = d_.n_at("M5", T); e5 = d_.end["M5"][:n5]; c5 = d_.arr["M5"][3][:n5]
        e1 = d_.end["H1"]; c1 = d_.arr["H1"][3]; k1 = int((e1 <= d_.end["M5"][0]).sum())
        def gone(tf, j, x):
            t = d_.end[tf][j]
            vals = np.r_[c5[e5 > t], c1[:k1][e1[:k1] > t]]
            return bool((sg * (vals - x[j]) >= .01 - 1e-9).any())
        def piv(x, j, n):
            s = 1 if sg > 0 else -1
            return j >= 5 and j + 5 <= n - 1 and all(s * x[j] > s * x[i] for i in range(j - 5, j)) and all(s * x[j] >= s * x[i] for i in range(j + 1, j + 6))
        drop = [(round(float(xH[j]), 3), "4時間足の山谷") for j in range(max(0, nH - 600), nH) if not every and piv(xH, j, nH) and gone("H4", j, xH)]
        cD = d_.arr["D"][3]; t1 = d_.end["D"][nD - 1]; tail = c5[e5 > t1]
        for j in range(0, nD - 800):
            if not piv(xD, j, nD): continue
            alive = sg * (xD[j] - E) > 5e-4 and not (sg * (np.r_[cD[j + 1:nD], tail] - xD[j]) > .01 + 1e-9).any() and not gone("D", j, xD)
            if not alive: drop.append((round(float(xD[j]), 3), "日足の山谷"))
        tp = float(r["利確"])
        for q in drop:
            if abs(q[0] - tp) <= F.TOL + 1e-9 and q in base: base.remove(q)
        return base
    return {k: v for k, v in F.one(d, r, prev, fn).items() if k in COLS}


def check(sec):
    M, done = _run("check", sec, check_row)
    if len(done) == len(M):
        a = pickle.loads((W / "part.pkl").read_bytes())
        for c in COLS:
            bad = [i for i in M.id if not same(a[i]["新"][c], done[i][c])]
            print(c, "違う行", len(bad), bad[:8])


def cut(sec):
    """入る時刻より後の足を消して、変わった行と他の20行を作り直す。"""
    t0 = time.time(); X = rd(OUT.name); M, prev = F.inputs(); d = CY.A.load()[2]
    ids = list(X[X.変わった決め != ""].id)[:40]; ids += list(X[~X.id.isin(ids)].id.sample(20, random_state=6)); bad = []; n = 0
    p = W / "cut.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in M[M.id.isin(ids)].to_dict("records"):
        if r["id"] in done: continue
        if time.time() - t0 > sec: break
        T = np.datetime64(r["入る時刻_utc"][:16], "ns")
        end = {t: d.end[t][:d.n_at(t, T)] for t in d.arr}; arr = {t: tuple(v[:len(end[t])] for v in d.arr[t]) for t in d.arr}
        x = read.D(arr, end, d.X["atr"])
        done[r["id"]] = row(d, r, prev[r["id"]]) != row(x, r, prev[r["id"]])
    p.write_bytes(pickle.dumps(done)); print("後の足を消した", len(done), "/", len(ids), "違う", [i for i, v in done.items() if v])


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "part": _run("part", float(sys.argv[2]), row)
    elif c == "table": table()
    elif c == "check": check(float(sys.argv[2]))
    elif c == "cut": cut(float(sys.argv[2]))
