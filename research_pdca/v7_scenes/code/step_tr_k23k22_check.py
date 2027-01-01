"""実験。観測専用 / 売買未使用。step_tr_k23k22 の別の係の照らし(自分の書き方)。勝ち負けは読まない。入る時刻より後の足は使わない。
決め: (1) K23 役割の線の近さ=入る値段から帯の端まで(中は0)が1時間足ATR1本以内 (2) K23 条件1の4時間足の山谷は左右5本 (3) K22 斜めの線の近さ=入る値段から。
python3 -B step_tr_k23k22_check.py cur / part i n 秒 / cmp / cut i n 秒  (途中の控えは scratchpad/trchk/)"""
import importlib.util
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/trchk")
OK, NG, NA, EPS = "○", "×", "対象外", 1e-9


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def save(p, x):
    import os
    t = p.with_suffix(f".tmp{os.getpid()}"); t.write_bytes(pickle.dumps(x)); t.replace(p)


def load_pk(p):
    return pickle.loads(p.read_bytes()) if p.exists() else {}


class Env:
    def __init__(self):
        self.CZ = _load("chk_cz", "step_cz_k23.py"); self.B5, self.AU = self.CZ.mods(); B5 = self.B5
        self.np, self.pd, self.read, self.N, self.I = B5.np, B5.pd, B5.read, B5.N, B5.I
        self.BI2 = _load("chk_bi2", "step_bi2_table.py")
        rd = self.rd = lambda f: self.pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
        M = rd("step_dw7_main.csv.gz"); assert M["入る時刻_utc"].max() < "2024-02-01"; self.M = M
        it = self.pd.concat([rd(f"items45_{p}.csv.gz")[["id", "tf"]] for p in ("halfyear", "2y_extra")])
        self.tf = dict(zip(it.id, it.tf))
        why = self.pd.concat([rd("step_ck_reasons.csv.gz"), rd("step_dw6_add4__step_ck_reasons.csv")])
        why = why[why["item"] == "K22"]; self.why = dict(zip(why.id, why.numbers))
        self.cur = load_pk(WORK / "cur.pkl")
        rp = WORK / "recs.pkl"
        if not rp.exists():
            save(rp, {i: {k: x.get(k, "") for k in ("k23_tf", "k23_px", "k23_line_t")} for i, x in self.CZ.scene_rows(B5).items()})
        self.recs = load_pk(rp); self.d = B5.B.load()

    # ---- 条件1(上の足で引ける)を自分で書く ----
    def upper_ok(self, d, T, tf, px, wing_h4):
        """tf が H4 の線は日足 左右5本・800本(今のまま)。他は4時間足の山谷・600本で左右 wing_h4 本。"""
        np, read = self.np, self.read
        n4 = d.n_at("H4", T); width = .25 * read.atr_i(d, "H4", n4 - 1 - d.off.get("H4", 0))
        utf, k, last = ("D", 5, 800) if tf == "H4" else ("H4", wing_h4, 600)
        n = d.n_at(utf, T); _, h, l, _ = d.arr[utf]
        h, l = np.asarray(h[max(0, n - last):n]), np.asarray(l[max(0, n - last):n]); pts = []
        for i in range(k, len(h) - k):
            if h[i] >= h[i - k:i + k + 1].max(): pts.append(float(h[i]))
            if l[i] <= l[i - k:i + k + 1].min(): pts.append(float(l[i]))
        return any(abs(p - px) <= width + read.EPS for p in pts)

    # ---- K23 ----
    def k23(self, d, i, shape, T, E, sg, cur):
        np, pd, N = self.np, self.pd, self.N
        got = self.AU.read_all(d, T, sg); new7, k8 = got[7], got[0]["k36_v8"]
        v = {c: str(new7[c]) for c in ("k36v7_tf", "k36v7_lo", "k36v7_hi")}
        bt = new7["k36v7_brk_t"]; v["k36v7_brk_t"] = "" if bt is None or str(bt) == "" else str(bt)
        from types import SimpleNamespace as NS_
        rec = self.recs[i] if shape == "e2" else {}
        r = NS_(k23_tf=rec.get("k23_tf", ""), k23_px=rec.get("k23_px", ""), k23_line_t=rec.get("k23_line_t", ""))
        L = N.lines2(d, T, sg, r, NS_(k36_v8=k8, **v)); stf = L["a"][0] if "a" in L else None
        o = dict(a_tf="", a_px="", a_n="", a_old1="", a_new1="", d_tf="", d_px="", d_lo="", d_hi="", d_n="", d_old1="", d_new1="", edge_atr="", mid_atr="", near_old=False, near_new=False)
        for k in ("a", "d"):
            if k not in L: continue
            tf, lv, lt = L[k][:3]; lv = float(lv)
            n = self.B5.count5(d, T, tf, lv, lt, sg, stf or tf)[0]["n_1_k05"]
            old1 = self.upper_ok(d, T, tf, lv, 2); new1 = self.upper_ok(d, T, tf, lv, 5)
            assert old1 == bool(self.I.score4(d, T, tf, lv)["f"][0]), ("条件1の左右2本が今の計算と合わない", i, k)
            o.update({f"{k}_tf": tf, f"{k}_px": round(lv, 4), f"{k}_n": int(n) - int(old1) + int(new1), f"{k}_n_old": int(n), f"{k}_old1": old1, f"{k}_new1": new1})
        if o["d_px"] != "":
            A1 = float(N.read.atr_i(d, "H1", d.n_at("H1", T) - 1 - d.off.get("H1", 0)))
            lo, hi = float(v["k36v7_lo"]), float(v["k36v7_hi"]); gap = max(lo - E, E - hi, 0.0)
            o.update(d_lo=lo, d_hi=hi, edge_atr=gap / A1, mid_atr=abs(E - float(L["d"][1])) / A1, near_old=abs(E - float(L["d"][1])) < A1 - EPS, near_new=gap <= A1 + EPS)

        def answer(an, dn, near):
            full = near and dn == 4
            if shape == "e2":
                return NA if an == "" and not near else OK if an == 4 or full else NG
            flat = cur if cur in (OK, NG) else ""
            return cur
        if shape == "e2":
            o["old_rebuilt"] = answer(o.get("a_n_old", ""), o.get("d_n_old", ""), o["near_old"])
            o["K23"] = answer(o["a_n"], o["d_n"], o["near_new"])
        return o

    def k23_cf(self, o, flat):
        """三角の確かめ後: 平らな辺の値(step_cx2_trirows5 の K23)か、役割の線が近くて4つ全部なら○。"""
        flat = flat if flat in (OK, NG) else ""
        def f(near, dn): return OK if flat == OK or (near and dn == 4) else NG if flat or near else NA
        o["old_rebuilt"] = f(o["near_old"], o.get("d_n_old", "")); o["K23"] = f(o["near_new"], o["d_n"])

    # ---- K22 ----
    def k22(self, d, i, T, E, sg):
        m = re.search(r"場面の線の種類=(\w+)、三角と同じ組=(\w+)", self.why[i]); typ, hit = m[1], m[2] == "True"
        tf = self.tf[i]; q = self.read.pattern(d, T, tf); L = self.read.slants(d, T, tf); self.read.add_pattern_lines(d, T, tf, L, q)
        n = d.n_at(tf, T); n5 = d.n_at("M5", T); A = float(d.X["atr"]["M5"][n5 - 1]); close = float(d.arr["M5"][3][n5 - 1])
        px = [float(self.BI2.I.v6h.at(e["ln"], n)) for e in L["upper"] + L["lower"]]
        dc = min((abs(p - close) / A for p in px), default=None); de = min((abs(p - E) / A for p in px), default=None)
        yn = lambda x: OK if x is not None and x <= 2 + EPS else NG
        form = typ == "1" or hit
        return dict(type=typ, hit=hit, tf=tf, n_lines=len(px), lines=[round(p, 4) for p in px], close=close, atr5=A, dist_close=dc, dist_entry=de,
                    old_rebuilt=OK if form else yn(dc), K22=OK if form else yn(de))

    def row(self, d, r):
        i, shape = r["id"], r["形"]; np = self.np
        T = np.datetime64(r["入る時刻_utc"][:16], "ns"); E = float(r["入る値段"]); sg = 1 if r["向き"] == "買い" else -1
        c22, c23 = self.cur[i]; o = dict(id=i, shape=shape, cur22=c22, cur23=c23)
        if shape == "e2":
            o["k22"] = self.k22(d, i, T, E, sg); o["k23"] = self.k23(d, i, shape, T, E, sg, c23)
        elif shape == "c_cf":
            o["k23"] = self.k23(d, i, shape, T, E, sg, c23); self.k23_cf(o["k23"], self.flat[i])
        return o


def cur():
    J = _load("chk_j", "step_ck_join3.py"); _P, ids, got, _m, _b = J.build(TAB); M = J.load(TAB, "step_dw7_main")
    save(WORK / "cur.pkl", {i: (got["K22"].get(i, ""), got["K23"].get(i, "")) for i in M["id"]}); print("cur", len(M))


def part(i, n, sec):
    t0 = time.time(); p = WORK / f"p{i}of{n}.pkl"; done = load_pk(p)
    ids_all = _ids()
    if all(x in done for x in ids_all[i::n]): print("終わり", len(done)); return
    E_ = Env(); E_.flat = _flat(E_)
    k = 0; t1 = time.time(); print("読み込み", f"{t1 - t0:.0f}秒", flush=True)
    for r in E_.M.to_dict("records")[i::n]:
        if r["id"] in done: continue
        done[r["id"]] = E_.row(E_.d, r); k += 1
        if k % 5 == 0: save(p, done)
        if time.time() - t1 > sec or time.time() - t0 > 52: break
    save(p, done); print("part", i, "済", len(done), "/", len(ids_all[i::n]), f"{time.time() - t0:.0f}秒")


def fork(kids, sec):
    """1 回読み込んで kids 個に分かれる(1 回の命令は 59 秒以内)。控えは f*of1.pkl を 1 人 1 つ。"""
    import os
    t0 = time.time(); ids = _ids(); done = allrows("f"); done.update(allrows("p"))
    todo = [x for x in ids if x not in done]
    if not todo: print("終わり", len(done)); return
    E_ = Env(); E_.flat = _flat(E_); M = E_.M.set_index("id", drop=False)
    first = M.loc[todo[0]].to_dict(); save(WORK / f"f_first_{todo[0]}of1.pkl", {todo[0]: E_.row(E_.d, first)}); todo = todo[1:]
    print("読み込み", f"{time.time() - t0:.0f}秒", "残り", len(todo), flush=True)
    stamp = int(t0); pids = []
    for w in range(kids):
        pid = os.fork()
        if pid == 0:
            got = {}; p = WORK / f"f{stamp}_{w}of1.pkl"
            for x in todo[w::kids]:
                got[x] = E_.row(E_.d, M.loc[x].to_dict())
                if len(got) % 5 == 0: save(p, got)
                if time.time() - t0 > sec: break
            save(p, got); os._exit(0)
        pids.append(pid)
    for pid in pids: os.waitpid(pid, 0)
    print("済", len(ids) - len(todo), "->", len(allrows("f").keys() | allrows("p").keys()), f"{time.time() - t0:.0f}秒")


def _ids():
    import csv, gzip, io
    s = gzip.decompress((TAB / "step_dw7_main.csv.gz").read_bytes()).decode()
    return [x["id"] for x in csv.DictReader(l for l in io.StringIO(s) if not l.startswith("#"))]


def _flat(E_):
    X = E_.rd("step_fb_cols.csv.gz"); X = X[X["形"] == "c_cf"]; return dict(zip(X.id, X.K23))


def allrows(prefix="p"):
    done = {}
    for p in sorted(WORK.glob(f"{prefix}*of*.pkl")): done.update(load_pk(p))
    return done


def cmp():
    E_rd = __import__("pandas")
    done = allrows(); done.update(allrows("f")); ids = _ids(); lack = [i for i in ids if i not in done]; assert not lack, ("無い", len(lack))
    X = E_rd.read_csv(TAB / "step_tr_k23k22.csv.gz", comment="#", dtype=str, keep_default_na=False)
    print("相手の列", list(X.columns), len(X))
    return done, X


def cut(i, n, sec):
    t0 = time.time(); import numpy as np
    p = WORK / f"cut{i}of{n}.pkl"; got = load_pk(p)
    ids = _ids(); full = allrows(); full.update(allrows("f"))
    rs = np.random.RandomState(7)
    changed = [x for x in ids if any(k in full[x] and full[x][k][c] != full[x][cc] for k, c, cc in (("k22", "K22", "cur22"), ("k23", "K23", "cur23")))]
    other = [x for x in ids if x not in set(changed) and full[x]["shape"] != "c"]
    pick = list(rs.choice(changed, 30, replace=False)) + list(rs.choice(other, 30, replace=False))
    todo = [str(x) for x in pick[i::n] if str(x) not in got]
    if not todo: print("終わり", len(got), "違う", [k for k, v in got.items() if v]); return
    E_ = Env(); E_.flat = _flat(E_); B = _load("chk_bc", "step_bc_table.py"); M = E_.M.set_index("id", drop=False)
    for x in todo:
        r = M.loc[x].to_dict(); T = np.datetime64(r["入る時刻_utc"][:16], "ns")
        d2 = B.cut(E_.d, T)
        assert all(len(d2.end[t]) == 0 or d2.end[t][-1] <= T for t in d2.end)
        o = E_.row(d2, r)
        got[x] = repr(o) != repr(full[x]) and (repr(o), repr(full[x]))
        save(p, got)
        if time.time() - t0 > sec: break
    print("cut", i, len(got), "違う", [k for k, v in got.items() if v][:5])


if __name__ == "__main__":
    a = sys.argv; WORK.mkdir(parents=True, exist_ok=True)
    if a[1] == "cur": cur()
    elif a[1] == "fork": fork(int(a[2]), int(a[3]))
    elif a[1] == "part": part(int(a[2]), int(a[3]), int(a[4]))
    elif a[1] == "cut": cut(int(a[2]), int(a[3]), int(a[4]))
    else: cmp()
