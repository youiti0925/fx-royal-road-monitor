"""実験。観測専用 / READY通知不可 / 売買未使用。手順DW4: 1円の節目を壁から外す回数を 2→3(資料 K23 の Filter 4)にした利確。勝ち負けは読まない。
python -B step_dw4_target3.py walls [秒] / table
壁は step_cy_build.walls を呼ぶ(書き換えない)。節目を飛ばさない形で呼び、節目だけを回数ごとに置き直す。
数え方は2つ: 主=今の walls の数え方(24時間(AIの仮)・5分足の終値・線ちょうど・向きが変わるたび1回)で3回以上を外す。
比べる列=K23 の数え方(step_bc3_table.breaks_all: 節目は1時間足・直近240本・±3pips の帯・2時間以内はまとめて1回)で3回以上を外す。"""
import gzip, sys, time, pickle, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dw4")


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


import numpy as np, pandas as pd
W3 = _load("dw4w3", H / "code/step_dw3_cols.py")
rd, base, key = W3.rd, W3.base, W3.key
OK, NG, EPS, DROP = "○", "×", 5e-4, "落ちた(数えない)"
YEN = "1円のキリ番"


def run_walls(sec):
    t0 = time.time(); Y = _load("dw4cy", H / "code/step_cy_build.py"); T3 = _load("dw4t3", H / "code/step_bc3_table.py")
    _m1, _c, d = Y.A.load(); p = WORK / "walls.pkl"; S = pickle.loads(p.read_bytes()) if p.exists() else {}; n = 0; real = Y.A.crossings
    for r in base().to_dict("records"):
        if S.get(r["id"], {}).get("key") == key(r): continue
        if time.time() - t0 > sec: break
        sg = 1 if r["向き"] == "買い" else -1; T = Y.NS(r["入る時刻_utc"]); E = float(r["入る値段"])
        Y.A.crossings = lambda *_a: 0
        try: w = Y.walls(d, T, sg, E)
        finally: Y.A.crossings = real
        piv = [x for x in w if x[1] != YEN]; k1 = float(np.floor(E + EPS) + 1 if sg > 0 else np.ceil(E - EPS) - 1)
        nh = d.n_at("H1", T)
        c24 = lambda k: real(d, T, k); k23 = lambda k: T3.breaks_all(d, "H1", k, dict(n=nh, to=nh))[0]
        o = dict(key=key(r), first=k1, n24=c24(k1), n23=k23(k1))
        for name, f, thr in (("two", c24, 2), ("three", c24, 3), ("k23", k23, 3)):
            k = k1
            while f(k) >= thr: k += sg
            o[name] = Y.nearest(piv + [(round(k, 3), YEN)], sg)
            o[name + "_yen"] = k
        S[r["id"]] = o; n += 1
    p.write_bytes(pickle.dumps(S)); print("今回", n, "済み", len(S), f"{time.time() - t0:.0f}秒")


def table():
    V = _load("dw4cv", H / "code/step_cv_build.py"); G = _load("dw4dx", H / "code/step_dx_tri_group.py"); N = G.N
    X = base().set_index("id", drop=False); S = pickle.loads((WORK / "walls.pkl").read_bytes())
    Dg = rd("step_dy_group.csv.gz").set_index("id")
    R = []
    for i, r in X.iterrows():
        s = S[i]; assert s["key"] == key(r)
        sg = 1 if r["向き"] == "買い" else -1; E, st, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確"))
        assert abs(s["two"][0] - tp) < 1e-6, (i, "2回の形が今の利確と違う", s["two"], tp)
        o = dict(id=i, 形=r["形"], 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"], 入る値段=E, 損切り=st, 利確_今=tp)
        rk, gn, rr = V.ratio(sg, E, st, tp); o.update(倍率_今=round(float(rr), 2), 今2倍以上=OK if gn - 2 * rk >= -1e-9 and gn > 0 else NG,
                                                  一番手前の節目=s["first"], 越えた回数_24h=s["n24"], 抜け回数_K23数え=s["n23"])
        for name, suf in (("three", "3回"), ("k23", "K23数え")):
            t1 = s[name][0]; rk1, g1, rr1 = V.ratio(sg, E, st, t1)
            o.update({f"利確_{suf}": t1, f"種類_{suf}": s[name][1], f"倍率_{suf}": round(float(rr1), 2), f"2倍以上_{suf}": OK if g1 > 0 and g1 - 2 * rk1 >= -1e-9 else NG,
                      f"利確違う_{suf}": OK if abs(t1 - tp) > 1e-6 else NG})
        o.update(組_合わせ_今=Dg.at[i, "組_合わせ"], 組_三角だけ_今=Dg.at[i, "組_三角だけ"]); R.append(o)
    R = pd.DataFrame(R).set_index("id", drop=False)
    # 持っている・いないの当て直し(step_dy_group と同じ組み立て)。利確と 2 倍だけを差し替える
    ev = rd("step_bn_events.csv.gz").set_index("id"); conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); bl = rd("step_bl_tri.csv.gz").set_index("id")
    m1 = N.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
    m = dict(t=m1.t.values.astype("datetime64[ns]"), bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float), ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))
    C = X

    def row(i, tpv):
        side = C.at[i, "向き"]; cf = i.endswith("_cf"); b = i[:-3] if cf else i
        if cf: brk, rank, lk = conf.at[b, "次の足_終わり"], N.TFRANK[bl.at[b, "tf"]], ev.line_key[b] if b in ev.index and ev.side[b] == side else "TC" + b
        else: brk, rank, lk = ev.at[i, "brk_t"], N.TFRANK[ev.at[i, "line_tf"]], ev.at[i, "line_key"]
        return dict(id=i, side=side, t=C.at[i, "入る時刻_utc"], brk_t=brk, tf_rank=rank, line_key=lk, e2_px=C.at[i, "入る値段"], stop=C.at[i, "損切り"], tp=str(tpv))

    def run(rows):
        U = pd.DataFrame(rows).assign(e2_t="", src="行", e2_status="入る"); H_ = N.holding(m, U)
        assert ((H_.held_same_side == "○") | (H_.opens == "○")).all()
        return {i: "主" if h == "×" else "重ね" for i, h in zip(U.id, H_.held_same_side)}
    pool = [i for i in R.index if (R.at[i, "形"] == "e2" and R.at[i, "組_合わせ_今"] != DROP) or R.at[i, "形"] == "c_cf"]
    for suf, tpc, ok in (("今", "利確_今", "今2倍以上"), ("3回", "利確_3回", "2倍以上_3回"), ("K23数え", "利確_K23数え", "2倍以上_K23数え")):
        src = pool if suf != "K23数え" else [i for i in R.index if R.at[i, "形"] in ("e2", "c_cf")]   # K23数えは前に落ちた行が戻り得る
        keep = [i for i in src if R.at[i, ok] == OK]
        both = run([row(i, R.at[i, tpc]) for i in keep]); tri = run([row(i, R.at[i, tpc]) for i in keep if i.endswith("_cf")])
        if suf == "今":
            assert all(both[i] == R.at[i, "組_合わせ_今"] for i in keep) and len(keep) == len(pool), "今の組を作り直せない"
            assert all(tri[i] == R.at[i, "組_三角だけ_今"] for i in tri)
            continue
        R[f"組_合わせ_{suf}"] = [both.get(i, DROP if i in src else "") for i in R.index]
        R[f"組_三角だけ_{suf}"] = [tri.get(i, DROP if i.endswith("_cf") else "") for i in R.index]
    head = "# 実験。観測専用 / 売買未使用。手順DW4: 節目を外す回数を2→3にした利確(主=3回、比べる列=K23数え)。24時間はAIの仮。組は持っている・いないを当て直した。勝ち負けは読んでいない。作り方 code/step_dw4_target3.py。\n"
    (TAB / "step_dw4_target3.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    main = R[R.組_合わせ_今 == "主"]
    print("主(今)", len(main), main.形.value_counts().to_dict(), "三角だけの主(今)", int((R.組_三角だけ_今 == "主").sum()))
    for suf in ("3回", "K23数え"):
        g = R[f"組_合わせ_{suf}"]
        print(suf, "| 主の中で利確が変わる", main.groupby("形")[f"利確違う_{suf}"].apply(lambda v: int((v == OK).sum())).to_dict(), "2倍を割る", main.groupby("形")[f"2倍以上_{suf}"].apply(lambda v: int((v == NG).sum())).to_dict(),
              "| 当て直した主", R[g == "主"].形.value_counts().to_dict(), int((g == "主").sum()), "| 三角だけの主", int((R[f"組_三角だけ_{suf}"] == "主").sum()),
              "| 全行で利確が変わる", int((R[f"利確違う_{suf}"] == OK).sum()), "前に落ちた行が戻る", int(((R.組_合わせ_今 == DROP) & g.isin(["主", "重ね"])).sum()))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "walls": run_walls(float(sys.argv[2]) if len(sys.argv) > 2 else 45)
    else: table()
