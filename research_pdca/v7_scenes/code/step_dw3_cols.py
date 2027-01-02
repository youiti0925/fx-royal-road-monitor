"""実験。観測専用 / READY通知不可 / 売買未使用。手順DW3: PREREG_ROYAL1 追記12 の「横に並べる」列だけを作る。勝ち負けは読まない。
python -B step_dw3_cols.py walls 始 終 [秒] / table / cut
walls は step_cy_build.walls をそのまま呼ぶ(切らない版と、1円の節目を飛ばす所だけ切った版=A.crossings を 0 にする)。結果は作業場に足していく。
まとめ(step_ck_items)の3回目の後は walls(入る値段・時刻が変わった行だけ走る)→ table で作り直せる。"""
import gzip, sys, time, pickle, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dw3")
def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
import numpy as np, pandas as pd
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
OK, NG = "○", "×"


def base():
    """-> 2888行。線と前の形の三角=step_ck_items、確かめ後の三角=trirows(まとめに _cf の行が入ったらそちら)。"""
    X = rd("step_ck_items.csv.gz"); C = rd("step_cy_trades.csv.gz").set_index("id"); T = rd("step_cx2_trirows.csv.gz")
    X["向き"] = [C.向き[i] if i in C.index else "" for i in X.id]; X["スプレッド"] = [C["スプレッド"][i] if i in C.index else "" for i in X.id]
    T = T[~T.id.isin(X.id)].assign(形="c_cf"); X = X[["id", "形", "数える組", "向き", "入る時刻_utc", "入る値段", "損切り", "利確", "スプレッド", "K03", "K05", "K06", "K08"]]
    X = pd.concat([X, T[X.columns]], ignore_index=True)
    m = X.id.str.endswith("_cf"); X.loc[m, "形"] = "c_cf"
    for r in T.itertuples():
        X.loc[(X.id == r.id) & (X.向き == ""), ["向き", "スプレッド"]] = [r.向き, r.スプレッド]
    assert X.id.is_unique and (X.向き != "").all() and (X.スプレッド != "").all()
    return X


key = lambda r: (r["向き"], r["入る時刻_utc"], r["入る値段"])


def store():
    p = WORK / "walls.pkl"; return pickle.loads(p.read_bytes()) if p.exists() else {}


def both(Y, d, r):
    sg = 1 if r["向き"] == "買い" else -1; T = Y.NS(r["入る時刻_utc"]); E = float(r["入る値段"])
    a = Y.nearest(Y.walls(d, T, sg, E), sg)
    keep = Y.A.crossings; Y.A.crossings = lambda *_a: 0
    try: b = Y.nearest(Y.walls(d, T, sg, E), sg)
    finally: Y.A.crossings = keep
    return a, b


def run_walls(a, b, sec):
    t0 = time.time(); Y = _load("dw3cy", H / "code/step_cy_build.py"); _m1, _c, d = Y.A.load(); S = store(); WORK.mkdir(parents=True, exist_ok=True); n = 0
    for r in base().iloc[a:b].to_dict("records"):
        if S.get(r["id"], (None,))[0] == key(r): continue
        if time.time() - t0 > sec: break
        S[r["id"]] = (key(r), *both(Y, d, r)); n += 1
    (WORK / "walls.pkl").write_bytes(pickle.dumps(S))
    print("今回", n, "済み", len(S), f"{time.time() - t0:.0f}秒")


def table():
    V = _load("dw3cv", H / "code/step_cv_build.py"); X = base(); S = store()
    rows = []; diff = []
    for r in X.to_dict("records"):
        i = r["id"]; assert S[i][0] == key(r), ("walls が古い/無い", i)
        _k, (tp0, _kind0), (tp1, kind1) = S[i]
        sg = 1 if r["向き"] == "買い" else -1; E, st, tp, sp = (float(r[c]) for c in ("入る値段", "損切り", "利確", "スプレッド"))
        if abs(tp0 - tp) > 1e-6: diff.append((i, r["形"], r["数える組"], tp, tp0))
        rk, gn, rr = V.ratio(sg, E, st, tp); net = (gn - sp) / (rk + sp)
        rk1, gn1, rr1 = V.ratio(sg, E, st, tp1); two = lambda g, k: OK if g > 0 and g - 2 * k >= -1e-9 else NG
        stop = [k for k in ("K03", "K05", "K06", "K08") if r[k] == NG]
        rows.append(dict(id=i, 形=r["形"], 数える組=r["数える組"], 入る時刻_utc=r["入る時刻_utc"], 倍率=round(float(rr), 2), 倍率2倍以上=two(gn, rk),
                         倍率_差引=round(float(net), 3), 差引2倍以上=OK if gn > 0 and gn - sp >= 2 * (rk + sp) - 1e-9 else NG, スプレッド_pips=sp,
                         利確_今=tp, 利確_節目も見る=tp1, 利確_節目も見る_種類=kind1, 倍率_節目も見る=round(float(rr1), 2), 節目も見る2倍以上=two(gn1, rk1),
                         利確_違う=OK if abs(tp1 - tp) > 1e-6 else NG, 切らない呼び出しと今の利確=("同じ" if abs(tp0 - tp) <= 1e-6 else "違う"),
                         止める4つ=NG if stop else OK, 止める4つ_どれ=" ".join(stop)))
    R = pd.DataFrame(rows)
    head = "# 実験。観測専用 / 売買未使用。手順DW3: 追記12 の横に並べる列。倍率_差引=(利確幅-差)÷(損切り幅+差)(step_cy_build と同じ式)。利確_違う=○は違う。止める4つ=×は K03・K05・K06・K08 のどれかが ×。勝ち負けは読んでいない。\n"
    (TAB / "step_dw3_cols.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    print("行", len(R), "切らない呼び出しと違う", len(diff), pd.Series([f"{f}/{g}" for _i, f, g, *_ in diff], dtype=str).value_counts().to_dict(), diff[:4])
    for name, z in (("全部の行", R), ("主", R[R.数える組 == "主"])):
        for f, g in (("線", z[z.形 == "e2"]), ("三角(確かめ後)", z[z.形 == "c_cf"]), ("三角(前の形)", z[z.形 == "c"])):
            print(name, f, len(g), "| 今2倍未満", int((g.倍率2倍以上 == NG).sum()), "| 差引で割る", int(((g.倍率2倍以上 == OK) & (g.差引2倍以上 == NG)).sum()),
                  "| 節目で利確が変わる", int((g.利確_違う == OK).sum()), "うち2倍を割る", int(((g.利確_違う == OK) & (g.倍率2倍以上 == OK) & (g.節目も見る2倍以上 == NG)).sum()),
                  "| 止める4つ×", int((g.止める4つ == NG).sum()))


def cut():
    Y = _load("dw3cy", H / "code/step_cy_build.py"); _m1, _c, d = Y.A.load(); X = base(); S = store(); bad = []
    for j in range(20):
        r = X.iloc[int((j + .5) * len(X) / 20)].to_dict(); T = Y.NS(r["入る時刻_utc"]); dc = Y.V.cut_d(d, T)
        assert all(dc.end[tf][-1] <= T for tf in ("M5", "H1", "H4", "D", "W"))
        a, b = both(Y, dc, r)
        if (a, b) != S[r["id"]][1:]: bad.append((r["id"], a, b, S[r["id"]][1:]))
    print("後の足を切って 20 行で違い", len(bad), bad[:3])


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "walls": run_walls(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 40)
    else: dict(table=table, cut=cut)[c]()
