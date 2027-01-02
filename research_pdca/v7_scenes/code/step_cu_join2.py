"""実験。観測専用 / READY通知不可 / 売買未使用。手順CU2: step_cu_join を今の主の表(step_dw7_main の主と重ね)で作り直す。入る前の列だけ。
step_cr_record の post・cand・record は呼ばない。1分足は入る時刻より前で切ってから渡す(入る足の始値の差だけは別に渡す)。勝ち負けは計算しない。
値段・損切り・利確・向き・時刻・組 = dw7。45項目 = step_ck_items3。線の名前・抜けの時刻 = 線は step_bn_events、
確かめ後の三角(c_cf)は線の名前「三角」・向きの側の線(step_cx2_tri_confirmed と同じ)・抜けの時刻 step_cx2_trirows5 の「今の抜けの始まり」。
python3 -B step_cu_join2.py all     (作り直しはこれ 1 つ。1 回 1 分以内。「全部済み」が出るまで繰り返す。表が替われば最初から作る)
中の段: rows / join i n / jm n / pre i n / merge n。確かめ: cut i n"""
import gzip
import hashlib
import pickle
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(HERE / "code"))
import numpy as np
import pandas as pd
import step_cu_join as J
R = J.R
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/side6/D"); OUT = TAB / "step_cu_pre2.csv.gz"


def rd(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def live():
    M = rd("step_dw7_main.csv.gz")
    return M[M["形"].isin(["e2", "c_cf"]) & M["組_合わせ"].isin(["主", "重ね"])].reset_index(drop=True)


def rows():
    """-> 1回ごとの dict(step_cu_join の q と同じ名前)。線からの離れ・足の穴_日は join で足す。"""
    M = live(); ev = rd("step_bn_events.csv.gz").set_index("id"); t5 = rd("step_cx2_trirows5.csv.gz").set_index("id")
    C = rd("step_ck_items3.csv.gz").set_index("id"); assert M.id.is_unique and set(M.id) <= set(C.index)
    K = [c for c in C.columns if c[0] == "K" and c[1:].isdigit()]; out = []
    for r in M.to_dict("records"):
        i = r["id"]; cf = r["形"] == "c_cf"
        o = {k: r[k] for k in ("id", "形", "向き", "入る時刻_utc", "入る値段", "損切り", "利確")}
        o.update(数える組=r["組_合わせ"], 線の種類="三角" if cf else ev.at[i, "line_name"], brk_fix=(t5.at[i, "今の抜けの始まり"] if cf else ev.at[i, "brk_t"])[:16], 足の穴=C.at[i, "足の穴"])
        o.update({k: C.at[i, k] for k in K}); out.append(o)
    return out


class Lines(J.Lines):
    def __init__(self, qs):
        # step_cu_join.Lines の作りと同じ。場面の行は先に rows の段で作って置いた物を読む(1回1分に収めるため)
        self.K = J._load("v7cuk", "step_bk4_keypoints.py"); self.A, self.read = self.K.A, self.K.A.read
        self.rows = pickle.loads((WORK / "rows.pkl").read_bytes())
        tb = lambda f: self.K.read(f).set_index("id", drop=False)
        self.bt, self.bl = tb("step_bt_tri.csv.gz"), tb("step_bl_tri.csv.gz"); self.scene = tb("step_bn_items.csv.gz").tf
        # 確かめ後の三角を、元の三角の行から足す(線は向きの側の2点)
        bl = rd("step_bl_tri.csv.gz").set_index("id", drop=False); add = [q for q in qs if q["形"] == "c_cf"]
        A = bl.loc[[q["id"][:-3] for q in add]].copy(); A.index = [q["id"] for q in add]
        self.bl = pd.concat([self.bl, A])
        self.bt = pd.concat([self.bt, pd.DataFrame(dict(brk_t=[q["brk_fix"] for q in add]), index=A.index)])
        self.scene = pd.concat([self.scene, A.tf])

    def value_of(self, d, q):
        """線の値(5分足の始まり s → 値)。step_cu_join.Lines.trade の中と同じ読み。"""
        i = q["id"]; sg = 1 if q["向き"] == "買い" else -1
        if i in self.rows:
            x, r = self.rows[i]
            if r.type == "1":
                e, _w, ltf = self.K.M.row_line(d, np.datetime64(x.time_utc, "ns"), r, sg)
                return self.stepped(d, e["ln"], ltf)
            return lambda s, v=float(r.line_px): v
        y = self.bl.loc[i]; end = d.end[y.tf]; tag = "upper" if sg > 0 else "lower"
        ia, ib = (int(np.searchsorted(end, np.datetime64(y[f"{tag}_{k}_t"], "ns"), "left")) for k in "ab")
        pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"])
        return self.stepped(d, (ia, pa, ib, (pb - pa) / (ib - ia)), y.tf)


def scene_rows():
    """要る id の場面の行だけ。選び方は step_bk4 の rows_of と同じ。"""
    K = J._load("v7cuk", "step_bk4_keypoints.py"); want = {q["id"] for q in rows()}; got = {}
    for name in ("halfyear", "2y_extra"):
        X, G = K.A.source(name)
        for x in X[X.id.isin(want)].itertuples(index=False):
            r = next(G[(x.time_utc, x.side, x.rep_line_id)].sort_values(["after_touch_t", "time_utc"], kind="stable").itertuples(index=False))
            got[x.id] = (SimpleNamespace(**x._asdict()), SimpleNamespace(**r._asdict()))
    (WORK / "rows.pkl").write_bytes(pickle.dumps(got)); print("場面の行", len(got))


def join(part, n):
    every = rows(); L = Lines(every); qs = every[part::n]; _m1, _c, d = L.A.load(); m = J.minutes()
    CP = J._load("cu2cp", "step_bp_cards.py"); D = CP.Data.__new__(CP.Data); D.d, D.m = d, CP.B.arrays(_m1); t = D.m["t"]
    D.holes = [(t[k], t[k + 1], CP.open_hours(t[k], t[k + 1]) / 24) for k in np.flatnonzero(np.diff(t) >= np.timedelta64(24, "h")) if CP.open_hours(t[k], t[k + 1]) >= 24]
    mt = m.t.values; cv = rd("step_cv_trades.csv.gz").set_index("id"); got = []; diff = {}

    def note(name, i, a, b):
        diff.setdefault(name, []).append((i, a, b))
    for q in qs:
        i = q["id"]; T = np.datetime64(q["入る時刻_utc"], "ns"); k = int(mt.searchsorted(T)); assert mt[k] == T, i
        spread = round(100 * (m.AskOpen.iat[k] - m.BidOpen.iat[k]), 1) + 0.0     # 入る足の始値の差だけ
        q["スプレッド"] = spread; q["線からの離れ_pips"] = ""
        trade, add = L.trade(d, q); v = L.value_of(d, q)
        vals = trade["line"]["values"]; assert all(abs(v(s) - x) < 1e-9 for s, x in vals.items()), i
        dist = add["dist_pips"]; atr = float(d.X["atr"]["M5"][int(np.searchsorted(d.end["M5"], T, "right")) - 1])
        days = CP.hole_days(D, T); ck_hole = q["足の穴"]; q["足の穴"] = R.OK if days else R.NG      # 45項目の表は「無い」が空。前の表と同じ ○×で書く
        old = cv.loc[i] if i in cv.index else None
        q["線からの離れ_pips"] = old["線からの離れ_pips"] if old is not None else str(dist)
        q["線からの離れ_ATR"] = old["線からの離れ_ATR"] if old is not None else str(round(dist / 100 / atr, 2))
        q["足の穴_日"] = f"{days:.1f}" if days else ""
        add["table_dist_pips"] = q["線からの離れ_pips"]; add["dist_diff"] = round(dist - float(add["table_dist_pips"]), 1) if add["table_dist_pips"] else ""
        if old is not None:
            if abs(float(old["スプレッド"]) - spread) > .051: note("spread", i, old["スプレッド"], spread)
            if old["足の穴_日"] != q["足の穴_日"]: note("hole_days", i, old["足の穴_日"], q["足の穴_日"])
            if old["足の穴"] != q["足の穴"]: note("hole", i, old["足の穴"], q["足の穴"])
            a = round(dist / 100 / atr, 2)
            if old["線からの離れ_ATR"] and abs(float(old["線からの離れ_ATR"]) - a) > .051: note("dist_atr_formula", i, old["線からの離れ_ATR"], a)
        if (ck_hole == R.OK) != bool(days): note("hole_vs_ck", i, ck_hole, days)
        got.append((trade, add, q))
    (WORK / f"join_{part}_{n}.pkl").write_bytes(pickle.dumps((got, diff))); print("分け", part, "行", len(got))


def join_merge(n):
    parts = [pickle.loads((WORK / f"join_{k}_{n}.pkl").read_bytes()) for k in range(n)]; diff = {}
    for _g, d_ in parts:
        for k, v in d_.items(): diff.setdefault(k, []).extend(v)
    by = {q["id"]: (t, a, q) for g, _d in parts for t, a, q in g}; got = [by[i] for i in live().id]
    (WORK / "trades.pkl").write_bytes(pickle.dumps(got)); cv = rd("step_cv_trades.csv.gz").set_index("id")
    A = pd.DataFrame([a for _t, a, _q in got])
    old = rd("step_cu_join.csv.gz").set_index("id"); new = A.set_index("id").astype(str); same = [i for i in new.index if i in old.index]
    print("行", len(A), "前の step_cu_join と同じ id", len(same), "前にあって今の主と重ねに無い", len(old) - len(same), "今だけ", len(A) - len(same))
    anyd = np.zeros(len(same), bool)
    for c in old.columns:
        a, b = old.loc[same, c], new.loc[same, c]
        if c in ("line_px_entry", "line_px_last5", "dist_pips", "table_dist_pips", "dist_diff"):
            x, y = pd.to_numeric(a, errors="coerce"), pd.to_numeric(b, errors="coerce"); bad = ((x - y).abs() > 1e-6) | (x.isna() != y.isna())
        else:
            bad = a.str[:16] != b.str[:16]
        anyd |= bad.values; print("  違う", c, int(bad.sum()), list(a[bad].index[:3]))
    print("  どれかの値が違う行", int(anyd.sum()))
    df = pd.to_numeric(A.dist_diff, errors="coerce"); print("表の離れと0.15pips超違う", int((df.abs() > .15).sum()), "表の値が無く自分で出した行", len(A) - sum(i in cv.index for i in A.id))
    print({k: (len(v), v[:3]) for k, v in diff.items()})


INPUTS = ("step_dw7_main.csv.gz", "step_ck_items3.csv.gz", "step_bn_events.csv.gz", "step_cx2_trirows5.csv.gz", "step_cv_trades.csv.gz", "step_bn_items.csv.gz", "step_bt_tri.csv.gz", "step_bl_tri.csv.gz")
STEPS = [("rows", [], "rows.pkl")] + [("join", [k, 3], f"join_{k}_3.pkl") for k in range(3)] + [("jm", [3], "trades.pkl")] + [("pre", [k, 8], f"pre_{k}_8.pkl") for k in range(8)] + [("merge", [8], "merged.done")]


def stamp():
    return "\n".join(f"{n} {hashlib.sha256((TAB / n).read_bytes()).hexdigest()}" for n in INPUTS) + "\n"


def run_all(budget=15):
    """まだの段を順に動かす。始めてから budget 秒を過ぎたら、次の段は次の回。読む表の指紋が控えと違えば、途中の物を捨てて最初から。"""
    WORK.mkdir(parents=True, exist_ok=True); mark = WORK / "all.stamp"; now = stamp()
    if not mark.exists() or mark.read_text(encoding="utf-8") != now:
        for _m, _a, f in STEPS: (WORK / f).unlink(missing_ok=True)
        mark.write_text(now, encoding="utf-8")
    t0 = time.time()
    for k, (mode, args, f) in enumerate(STEPS):
        if (WORK / f).exists() and not (mode == "merge" and not OUT.exists()): continue
        if time.time() - t0 > budget: print(f"続きあり({k}/{len(STEPS)} 段まで済み)。もう一度 all"); return
        step(mode, args); stop = stamp() != now
        if stop: (WORK / f).unlink(missing_ok=True); raise SystemExit("作っている間に、読む表が替わった。もう一度 all(最初から作る)")
        if mode == "merge": (WORK / f).write_text("済み", encoding="utf-8")
        print(f"段 {k + 1}/{len(STEPS)} {mode} {' '.join(map(str, args))} 済み", flush=True)
    print("全部済み", OUT.name, hashlib.sha256(OUT.read_bytes()).hexdigest())


def main():
    if sys.argv[1] == "all": return run_all()
    step(sys.argv[1], sys.argv[2:])


def step(mode, args):
    WORK.mkdir(parents=True, exist_ok=True)
    if mode == "rows": return scene_rows()
    if mode == "join": return join(int(args[0]), int(args[1]))
    if mode == "jm": return join_merge(int(args[0]))
    got = pickle.loads((WORK / "trades.pkl").read_bytes())
    if mode == "pre":
        i, n = int(args[0]), int(args[1]); m = J.minutes()
        out = [dict(id=t["id"], side=t["side"], **J.one_pre(t, m)) for t, _a, _q in got[i::n]]
        (WORK / f"pre_{i}_{n}.pkl").write_bytes(pickle.dumps(out))
    elif mode == "merge":
        n = int(args[0]); P = {r["id"]: r for k in range(n) for r in pickle.loads((WORK / f"pre_{k}_{n}.pkl").read_bytes())}
        ids = [t["id"] for t, _a, _q in got]; lost = [i for i in live().id if i not in P]
        out = [dict(**P[t["id"]], **J.casebook(q, a)) for t, a, q in got]
        X = pd.DataFrame(out); assert list(X.id) == ids == list(live().id) and all(c in ("id", "side") or c.startswith("pre_") for c in X.columns)
        head = f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順CU2: 入る前の列だけ({len(X)}行 = step_dw7_main の主と重ね)。入った後の値動き・勝ち負けは無い。code/step_cu_join2.py\n"
        OUT.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
        print("行", len(X), "列", len(X.columns), "足りない id", len(lost))
        own = [c for c in X.columns if c.startswith("pre_") and not c.startswith("pre_K")]
        print("分からないがある列", {c: int((X[c].astype(str) == R.UNK).sum()) for c in own if (X[c].astype(str) == R.UNK).any()})
    else:
        i, n = int(args[0]), int(args[1]); m = J.minutes(); L = Lines(rows()); m1 = L.A.load()[0]
        pick = np.random.RandomState(20270121).choice(len(got), 100, replace=False); bad = []
        for z in pick[i::n]:
            t, a, q = got[z]; T = t["entry_t"]; full = (J.one_pre(t, m), a)
            mc = m1[m1.t < T].reset_index(drop=True); d2 = L.read.prep(L.A.read.v5.C(mc, T)); mine = m[m.t < T]
            t2, a2 = L.trade(d2, q); a2["table_dist_pips"], a2["dist_diff"] = a["table_dist_pips"], a["dist_diff"]
            again = (J.one_pre(t2, mine), a2)
            if str(full) != str(again): bad.append((t["id"], [c for c in full[0] if str(full[0][c]) != str(again[0][c])] + [c for c in a if str(a[c]) != str(a2[c])]))
        print("分け", i, "後を消して確かめた", len(pick[i::n]), "違う行", len(bad), bad[:4])


if __name__ == "__main__":
    main()
