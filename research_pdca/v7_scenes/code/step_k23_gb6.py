"""実験。観測専用 / 売買未使用。K36 が決め 92 で替わった時だけ使う: step_tr5_k23 と step_sl_k23 を、step_gb6 の K36(step_gb6_cols)と同値の山谷で流し直す。
元の 2 つのプログラムは書き替えない(読み込む時に表の名前だけ読み替える)。出す表 = tables/step_tr6_k23.csv.gz・step_sl_k23b.csv.gz。勝ち負けは読まない。
python3 -B code/step_k23_gb6.py need           K36 の使う 5 列が step_gb4_cols と違う行を数える(0 なら作り直さない)
python3 -B code/step_k23_gb6.py bands 秒 | four 秒 | write1 | part I N 秒 | write2
試し(表を書かない): STANDIN=step_gb5_cols VAR=off python3 -B code/step_k23_gb6.py bands 秒"""
import os, sys, types, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
import pandas as pd

_gs = importlib.util.spec_from_file_location("k23_gbname", H / "code/step_ck_gbname.py"); GN = importlib.util.module_from_spec(_gs); _gs.loader.exec_module(GN)
GB = os.environ.get("STANDIN", GN.GB); VAR = os.environ.get("VAR", "both")
_f = H / f"tables/{GB}.csv.gz"
TAG = "_" + __import__("hashlib").sha256(_f.read_bytes()).hexdigest()[:8] if _f.exists() else ""   # 控えは元の表の中身ごと(表が作り直されたら使い回さない)
SC = "scratchpad/tr6" + TAG + ("_try" if "STANDIN" in os.environ else "")
COLS = ["K36_新", "K36_帯の足", "K36_帯の下端", "K36_帯の上端", "K36_○の帯の本数"]
rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")


def need():
    a, b = rd("step_gb4_cols")[COLS], rd(GB)[COLS]
    assert set(a.index) == set(b.index)
    d = (a != b.loc[a.index]).any(axis=1)
    print("K36 の使う列が違う行", int(d.sum()), {c: int((a[c] != b.loc[a.index, c]).sum()) for c in COLS})
    return int(d.sum())


def swap(src, a, b):
    assert src.count(a) >= 1, ("読み替える字が無い", a); return src.replace(a, b)


def module(name, file, pairs, extra=None):
    p = H / "code" / file; src = p.read_text(encoding="utf-8")
    for a, b in pairs: src = swap(src, a, b)
    m = types.ModuleType(name); m.__file__ = str(p); sys.modules[name] = m; m.__dict__.update(extra or {}); exec(compile(src, str(p), "exec"), m.__dict__); return m


def gb6():
    if GB == "step_gb7_cols":                               # 決め 98(帯のまとめ)・99(保つ向き)を step_gb7 の差し替えで入れる。帯が表と同じかは check_gb が毎行見る
        sp = importlib.util.spec_from_file_location("k23_gb7base", H / "code/step_gb7.py"); G7 = importlib.util.module_from_spec(sp); sp.loader.exec_module(G7); G7.use(VAR); return G7.g
    sp = importlib.util.spec_from_file_location("k23_gb6base", H / "code/step_gb6.py"); G = importlib.util.module_from_spec(sp); sp.loader.exec_module(G); G.use(VAR); return G


def tr6(G, name="k23_tr6"):
    return module(name, "step_tr5_k23.py", [('"step_gb4_cols.csv.gz"', f'"{GB}.csv.gz"'), ('("step_gb4_cols", [', f'("{GB}", ['), ('scratchpad/tr5")', f'{SC}")'),
                                             ('OUT = TAB / "step_tr5_k23.csv.gz"', 'OUT = TAB / "step_tr6_k23.csv.gz"'),
                                             ('N = m._load("tr5ea", "step_ea_k36.py")', 'm = WRAP(m); N = m._load("tr5ea", "step_ea_k36.py")')], {"WRAP": G.wrap})


# K23(この下の関数がこの項目を決める所か部品)
def sl(G):
    T5 = tr6(G, "k23_sl_tr6")
    pairs = [('T5 = _mod("sl_tr5", "step_tr5_k23.py")', "T5 = TR6"), ('rd("step_tr5_k23.csv.gz")', 'rd("step_tr6_k23.csv.gz")'), ('("step_tr5_k23", [', '("step_tr6_k23", ['),
             ('OUT = TAB / "step_sl_k23.csv.gz"', 'OUT = TAB / "step_sl_k23b.csv.gz"'), ('scratchpad/sline/k23z")', f'scratchpad/sline/k23b{TAG}")'),
             ('("step_gb4_cols", gb)', f'("{GB}", gb)'),
             ('g4, g5 = (rd(f"{n}.csv.gz").set_index("id")[gb] for n in ("step_gb4_cols", "step_gb5_cols")); assert (g4 == g5.reindex(g4.index)).all().all(), "gb4 と gb5 の K36 の列が違う"', "")]
    return module("k23_sl", "step_sl_k23.py", pairs, {"TR6": T5})


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "need": sys.exit(0 if need() == 0 else 3)
    assert "STANDIN" not in os.environ or c == "bands", "試しでは表を書かない"
    G = gb6()
    if c in ("bands", "four", "write1"):
        T = tr6(G)
        if c == "write1": T.write()
        elif c == "bands":                                   # step_tr5_k23 の __main__ の bands と同じ呼び方(K36 の表と同じ帯かを毎行照らす)
            _m, N, KA = T.k36_env(); d = N.M.A3.A.load()[2]
            def one(i):
                b = T.bands_one(KA, d, i); T.check_gb(i, b); return b
            T.run("bands", list(T.M.id), one, float(sys.argv[2]))
        else:                                                # four も step_tr5_k23 の __main__ と同じ
            K, E = T.four_env(); T.W.mkdir(parents=True, exist_ok=True); (T.W / "recs.pkl").write_bytes(T.pickle.dumps(dict(E.recs))); bands = T.get("bands"); assert len(bands) == len(T.M)
            T.run("four", list(T.M.id), lambda i: T.four_one(E, E.d, i, bands[i]["bands"]), float(sys.argv[2]))
    else:
        S = sl(G)
        if c == "part": S.part(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
        else: S.write()
