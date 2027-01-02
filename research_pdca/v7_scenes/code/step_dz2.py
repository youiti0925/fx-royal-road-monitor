"""実験。観測専用 / READY通知不可 / 売買未使用。手順DZ2: 今の利確(step_dw4_target3 の 利確_3回)で、手順DZ の列と DI のつなぎ表を作り直し、s1〜s4・dip の後の入り直しを足す。
入り直しは xB・xC・xD と同じ royal_engine の reenter をそのまま使う(AI の仮)。利確が違わない行が1つでも変われば止まる。勝ち負けは出さない。
python -B step_dz2.py records | chunk | table"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dz2")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Z = _load("dz2z", "step_dz_cols.py")
np, pd, TAB, rd, OK, NG = Z.np, Z.pd, Z.TAB, Z.rd, Z.OK, Z.NG
SIG = ("s1", "s2", "s3", "s4", "dip")


def rows():
    """手順DZ の行の利確を 利確_3回 に差し替える。前の利確と合わない物があれば止まる。"""
    W = rd("step_dw4_target3.csv.gz").set_index("id"); R = Z.rows()
    for r in R:
        w = W.loc[r["id"]]
        assert abs(float(w["利確_今"]) - float(r["利確"])) < 5e-4 and abs(float(w["損切り"]) - float(r["損切り"])) < 5e-4 and w["入る時刻_utc"][:16] == r["入る時刻_utc"][:16], r["id"]
        r["changed"] = abs(float(w["利確_3回"]) - float(r["利確"])) > 5e-4; r["利確"] = w["利確_3回"]
        r["組"] = w["組_合わせ_3回"]; r["組三角"] = w["組_三角だけ_3回"]
    return R


def recorded():
    return set(rd("step_dy_group.csv.gz").query("組_合わせ != '落ちた(数えない)'").id)


def records():
    """利確が違う行の分ごとの記録を、今の利確で作り直す。変わらない行は60行を作り直して前と同じかを確かめる。"""
    DA = _load("dz2da", "step_dd_all.py"); M = DA.M; m1 = M.load_m1(); R = rows(); ok = recorded()
    old = pd.concat([pd.read_csv(TAB / f"step_dd_all_after_{k}.csv.gz") for k in (0, 1, 2, 3, "cf")]); old = {i: g for i, g in old.groupby("id", sort=False)}

    def run(r):
        got = M.motion(m1, r)[0]
        if not got: return None, DA.signs(got, r)
        D = pd.DataFrame(got)
        D.insert(1, "min", ((pd.to_datetime(D.pop("time_utc")) - pd.Timestamp(r["入る時刻_utc"])).dt.total_seconds() // 60).astype("int32"))
        D["pl_R"] = D.pl_R.round(2); D["best_R"] = D.best_R.round(2)
        return D, DA.signs(got, r)
    rng = np.random.RandomState(20270111); same = [r for r in R if not r["changed"] and r["id"] in old]; bad = []
    for r in [same[i] for i in rng.permutation(len(same))[:60]]:
        D = run(r)[0]; a = D.to_csv(index=False); b = old[r["id"]][D.columns].to_csv(index=False)
        if pd.read_csv(__import__("io").StringIO(a)).fillna("").astype(str).values.tolist() != pd.read_csv(__import__("io").StringIO(b)).fillna("").astype(str).values.tolist(): bad.append(r["id"])
    assert not bad, ("利確が違わない行の記録が変わった", bad)
    new, sg = {}, {}
    for r in R:
        if r["changed"] and r["id"] in ok:
            D, s = run(r); new[r["id"]] = D; sg[r["id"]] = s
    (WORK / "records.pkl").write_bytes(pickle.dumps((new, sg)))
    print("利確が違う行", sum(r["changed"] for r in R), "記録を作り直した", len(new), "/ 違わない行60の作り直し 違い0")


def all_records():
    new, sg = pickle.loads((WORK / "records.pkl").read_bytes())
    old = pd.concat([pd.read_csv(TAB / f"step_dd_all_after_{k}.csv.gz") for k in (0, 1, 2, 3, "cf")])
    rec = {i: g for i, g in old.groupby("id", sort=False) if i not in new}
    for i, D in new.items():                               # 空の字は、保存した記録と同じ「値なし」にする
        if D is None: continue
        for c in D.columns:
            if c not in ("id", "wall_px_old"): D[c] = pd.to_numeric(D[c], errors="coerce")
        rec[i] = D
    return rec, new, sg


def marks(g):
    on = dict(s1=g.miss_since_new_high >= 2, s2=g.push_pips < g.prev_push_pips, s3=g.wall_reject == 1, s4=(g.last_body_pips < 0) & (-g.last_body_pips > g.in_body_pips), dip=g.dip_broken_now == 1)
    o, at = {}, {}
    for k, m in on.items():
        pl = g.pl_R[m]
        o[f"後_{k}_最初"] = Z.state(float(pl.iat[0])) if len(pl) else "出ない"
        o[f"後_{k}_得の間"] = OK if (pl > 0).any() else NG; o[f"後_{k}_損の間"] = OK if (pl < 0).any() else NG
        if len(pl): at[k] = int(g["min"][m].iat[0])
    return o, at


def again(x, r, g):
    """s1〜s4・dip が最初に出た分の次の1分足の始値で降りたとして、同じ決まりの入り直しがあるか。-> 列と、(足の番号) の控え"""
    G = x.G; s = 1 if r["向き"] == "買い" else -1; stop, tp = float(r["損切り"]), float(r["利確"]); T = np.datetime64(r["入る時刻_utc"][:16], "ns")
    o = {f"後_{k}_入り直し": "対象外" for k in SIG}
    if g is None: return o
    k0 = int(np.searchsorted(G.t, T, "left")); a = int(np.searchsorted(G.e, G.t[k0], "right"))
    for k, mi in marks(g)[1].items():
        t = T + np.timedelta64(mi, "m"); q = int(np.searchsorted(G.t, t, "left")); j = int(np.searchsorted(G.e, t, "right")) - 1
        if q >= len(G.t) or j < a: continue
        o[f"後_{k}_入り直し"] = OK if G.reenter(s, k0, ("形", q, float(G.side(s)[0][q]), j), stop, tp) is not None else NG
    return o


def chunk():
    t0 = time.time(); p = WORK / "done.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    x = Z.Ctx(); R = rows(); rec = all_records()[0]; t1 = time.time()
    for r in R:
        if r["id"] in done: continue
        done[r["id"]] = dict(Z.one(x, r), **Z.after(x, r), **again(x, r, rec.get(r["id"])))
        if time.time() - t1 > 34: break
    p.write_bytes(pickle.dumps(done))
    print(len(done), "/", len(R), f"{time.time() - t0:.0f}秒")


def gz(name, X, what):
    head = f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順DZ2。{what}利確は step_dw4_target3 の 利確_3回。勝ち負けの列は無い。作り方 code/step_dz2.py。\n"
    (TAB / name).write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))


def table():
    import io
    done = pickle.loads((WORK / "done.pkl").read_bytes()); R = rows(); rec, new, sg = all_records()
    changed = {r["id"] for r in R if r["changed"]}
    out = []
    for r in R:
        o = dict(done[r["id"]], 利確=r["利確"], 利確が変わった=OK if r["changed"] else NG, 組_合わせ_3回=r["組"], 組_三角だけ_3回=r["組三角"])
        if r["id"] in rec: o.update(marks(rec[r["id"]])[0])
        out.append(o)
    X = pd.DataFrame(out).fillna("")
    old = rd("step_dz_cols.csv.gz").set_index("id")
    now = pd.read_csv(io.StringIO(X.to_csv(index=False)), dtype=str, keep_default_na=False).set_index("id")
    keep = [i for i in now.index if i not in changed]
    diff = {c: [i for i, a, b in zip(keep, now.loc[keep, c], old.loc[keep, c]) if a != b] for c in old.columns}
    diff = {c: v for c, v in diff.items() if v}
    assert not diff, ("利確が違わない行が変わった", {c: (len(v), v[:5]) for c, v in diff.items()})
    n = {c: int((now.loc[list(changed), c] != old.loc[list(changed), c]).sum()) for c in old.columns}
    gz("step_dz2_cols.csv.gz", X, "手順DZ の列を作り直し+s1〜s4・dip の入り直し。")
    print("利確が違わない", len(keep), "行は全列が前と同じ。違う", len(changed), "行で変わった列:", {k: v for k, v in n.items() if v})
    print("入り直し列の値", {k: X[f"後_{k}_入り直し"].value_counts().to_dict() for k in SIG})
    # DI のつなぎ表: 利確が違う行だけ差し替える
    DI = _load("dz2di", "step_di_join.py"); J = rd("step_di_join_after.csv.gz").set_index("id", drop=False)
    after_cols = [c for c in J.columns if c.startswith("後_")]
    J = J.astype(str)
    for r in R:
        i = r["id"]; J.at[i, "組_合わせ_3回"] = r["組"]; J.at[i, "組_三角だけ_3回"] = r["組三角"]
        if not r["changed"]: continue
        J.at[i, "利確"] = r["利確"]
        if i not in new: continue
        D = new[i]
        if D is None:
            for c in after_cols: J.at[i, c] = ""
            J.at[i, "つながらない理由"] = "最初の1分足で損切りか利確に届く(記録0分)"; continue
        mv = DI.moves(D)
        if r["形"] != "cf":
            t = sg[i]["r1_time"]
            if t:
                m_ = int((pd.Timestamp(t) - pd.Timestamp(r["入る時刻_utc"])).total_seconds() // 60); mv["後_r1_分"], mv["後_r1_もうけR"] = m_, D.pl_R[D["min"] == m_].iat[0]
            else: mv["後_r1_分"], mv["後_r1_もうけR"] = "", ""
        for c in after_cols: J.at[i, c] = str(mv.get(c, ""))
        J.at[i, "つながらない理由"] = ""
    gz("step_dz2_join_after.csv.gz", J, "DI のつなぎ表の利確と後_列を作り直し(○× の列は前のまま)。")
    print("つなぎ表", len(J), "差し替えた記録", len(new), "うち0分", sum(v is None for v in new.values()))


if __name__ == "__main__":
    {"records": records, "chunk": chunk, "table": table}[sys.argv[1]]()
