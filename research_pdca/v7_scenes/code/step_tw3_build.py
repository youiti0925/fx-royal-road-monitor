"""実験。観測専用 / 売買未使用。手順TW3: 両側の計画の表 tables/step_tw3_plans.csv.gz を作る。勝ち負けは読まない。
python3 -B step_tw3_build.py run 秒(「済み 442 / 442」まで繰り返す。1 行ごとに後の足を消して同じかも見る) → step_tw3_build.py write
表がもうあれば書き換えず、ほどいた中身の sha256 が同じかだけを出す。"""
import gzip, hashlib, importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
S = Path("/tmp/claude-0/s/297670254253/scratchpad/tw3_build"); S.mkdir(parents=True, exist_ok=True)          # 途中の控え
sp = importlib.util.spec_from_file_location("tw3_rc4", HERE / "code/step_rc4_both.py"); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
np, pd, EI, CY, A, read, at = R.np, R.pd, R.EI, R.CY, R.A, R.read, R.at
OK, NG, NS, ts = R.OK, R.NG, R.NS, R.ts
DROP20 = {"BL0137", "BL0125", "BL0184", "BL0256"}          # FINAL32 の最後の 20 の三角(元の番号)


def one(d, m, q):
    tf, U, D, P, name = R.lines(d, ("bl", q))
    i = d.n_at(tf, P) - 1; c = float(d.arr["M5"][3][d.n_at("M5", P) - 1]); u, lo = float(at(U, i)), float(at(D, i))
    o = {"id": q["id"], "元": "三角", "形": name, "線の足": tf, "計画の時刻": ts(P)}
    o["計画の時の値段が2本の間"] = OK if lo - R.OVER <= c <= u + R.OVER else NG
    o["上の線が下の線より上"] = OK if u > lo else NG
    for p, sg in (("up", 1), ("down", -1)):
        o.update({f"{p}_計画_{k}": v for k, v in R.plan(d, m, tf, U, D, P, sg).items()})
    o["抜ける前の計画として使える"] = OK if o["計画の時の値段が2本の間"] == OK and o["上の線が下の線より上"] == OK else NG
    o["両側の計画が2倍以上"] = OK if o["up_計画_2倍以上"] == OK and o["down_計画_2倍以上"] == OK else NG
    o["交わるまでの本数"] = (u - lo) / (D[3] - U[3]) if D[3] - U[3] > 1e-12 else ""
    return {k: str(v) for k, v in o.items()}


def rows():
    dump = R.rd("step_fz5_tri_dump.csv.gz"); bl = R.rd("step_bl_tri.csv.gz").set_index("id", drop=False)
    ids = [i for i in dump.id if i.replace("_cf", "") not in DROP20]
    assert len(dump) == 446 and len(ids) == 442, (len(dump), len(ids))
    X = dump.set_index("id")
    for i in ids:                                            # 抜き出し表と bl の線の点が同じ
        q = bl.loc[i]
        assert str(X.at[i, "見つけた時刻_utc"])[:16].replace(" ", "T") == str(q["found_t"])[:16].replace(" ", "T"), i
        for a, b in (("上1", "upper_a"), ("上2", "upper_b"), ("下1", "lower_a"), ("下2", "lower_b")):
            assert str(X.at[i, f"{a}_閉じた時刻_utc"])[:16].replace(" ", "T") == str(q[f"{b}_t"])[:16].replace(" ", "T"), (i, a)
            assert abs(float(X.at[i, f"{a}_値段"]) - float(q[f"{b}_px"])) < 5e-4, (i, a)
            assert NS(q[f"{b}_t"]) <= NS(q["found_t"]), ("線の点が見つけた時刻より後", i, b)
    return ids, bl


def run(sec):
    t0 = time.time(); p = S / "p.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    ids, bl = rows(); m1, d, m = R.data()
    for i in ids:
        if i in done: continue
        if time.time() - t0 > sec: break
        q = bl.loc[i].to_dict(); P = NS(q["found_t"])
        mm = m1[m1.t < P].reset_index(drop=True); dc = read.prep(read.v5.C(mm, P))
        assert all(dc.end[tf][-1] <= P for tf in ("M5", "M15", "H1", "H4", "D", "W"))
        a, b = one(d, m, q), one(dc, EI.arrays(mm), q)
        done[i] = (a, [k for k in a if a[k] != b[k]], {k: b[k] for k in a if a[k] != b[k]})
        if done[i][1]: p.write_bytes(pickle.dumps(done)); raise SystemExit(f"違いあり {i} {done[i][1]} {done[i][2]} 全部 {a}")
    p.write_bytes(pickle.dumps(done)); print("済み", len(done), "/", len(ids), "違い", sum(bool(v[1]) for v in done.values()), round(time.time() - t0), "秒")


def write():
    ids, _ = rows(); done = pickle.loads((S / "p.pkl").read_bytes())
    assert set(done) == set(ids) and not any(v[1] for v in done.values())
    X = pd.DataFrame([done[i][0] for i in ids])
    _m1, d, _m = R.data(); bl = R.rd("step_bl_tri.csv.gz").set_index("id", drop=False)
    slopes = [R.lines(d, ("bl", bl.loc[i].to_dict()))[1:3] for i in ids]        # 傾きは線の 2 点(過去の足)だけで決まる
    X["up_線の傾き"] = [f"{U[3]:.9f}" for U, _ in slopes]; X["down_線の傾き"] = [f"{D[3]:.9f}" for _, D in slopes]
    out = HERE / "tables/step_tw3_plans.csv.gz"
    head = "# 実験。観測専用 / 売買未使用。手順TW3: 見つけた三角の両側の計画(FINAL32 の最後の 20 の三角 4 個を除く 442 行)。計画の時刻=見つけた時刻。全部の値はその時刻までに閉じた足だけ(後の足を消して 442 行とも同じ)。勝ち負けは無い。\n"
    new = (head + X.to_csv(index=False)).encode()
    if out.exists():
        a, b = (hashlib.sha256(x).hexdigest() for x in (gzip.decompress(out.read_bytes()), new))
        print("今の表", a, "\n作り直し", b, "\n同じ" if a == b else "\n違う")
        if a != b: raise SystemExit(1)
    else: out.write_bytes(gzip.compress(new, mtime=0))
    print("行", len(X), "使える", int((X["抜ける前の計画として使える"] == OK).sum()))


if __name__ == "__main__":
    run(float(sys.argv[2])) if sys.argv[1] == "run" else write()
