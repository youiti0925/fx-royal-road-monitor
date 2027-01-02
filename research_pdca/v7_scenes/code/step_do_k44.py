"""実験。観測専用 / READY通知不可 / 売買未使用。手順DO(K44): 指標を「呼んだら止まる物」にして、数える表の入る足・値段・損切り・利確・向き・主/重ね を作り直して比べる。
渡すのは足の4本値と ATR だけ(step_be_k44.stripped)。pandas の ewm と rolling の平均・ばらつきも止める。勝ち負けは計算しない・書き出さない
(主/重ね を作る holding は「前の分が終わった時刻」だけを内部で使う)。三角の線の2点は step_bl_tri の値(三角を探し直す所はここでは回さない)。
python -B step_do_k44.py part I N / merge"""
import gzip
import importlib.util
import inspect
import pickle
import re
import sys
import types
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/do")
SEED, N_LINE = 44, 300


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


E2 = _load("do_e2", "step_bj_e2.py"); V = _load("do_cv", "step_cv_build.py"); CY = _load("do_cy", "step_cy_build.py")
CX = _load("do_cx", "step_cx2_tri_confirmed.py"); BN = _load("do_bn", "step_bn_events.py"); BE = _load("do_be", "step_be_k44.py")
np, pd, rd, NS, read = V.np, V.pd, V.rd, V.NS, V.read
NAME = re.compile(r"(^|_)(rsi|macd|sma|ema|ma|bb|bollinger|indicators?|k45)(\d*)(_|$)|market_state|ma_side")
WORD = re.compile(r"rsi|macd|bollinger|ボリンジャー|移動平均|平均線|\bsma\b|\bema\b|\.ewm\(|\.rolling\([^)]*\)[^#]*\.(mean|std)\(|market_state|ma_side|k45|indicator", re.I)


class Indicator(Exception):
    pass


HITS = []


def stop(*a, **k):
    HITS.append(inspect.stack()[1].function)
    raise Indicator("指標の関数が呼ばれた")


def modules():
    """読み込んだ全部のモジュール(sys.modules に入っていない物は、持っている側からたどる)。"""
    mine = lambda m: str(ROOT) in str(getattr(m, "__file__", "") or "") and "site-packages" not in str(m.__file__)
    todo = [m for m in list(sys.modules.values()) if mine(m)] + [sys.modules[__name__]]; seen = {}
    while todo:
        m = todo.pop()
        if id(m) in seen: continue
        seen[id(m)] = m
        todo += [v for v in list(vars(m).values()) if isinstance(v, types.ModuleType) and mine(v) and id(v) not in seen]
    return list(seen.values())


def block():
    got = []
    for m in modules():
        for n, v in list(vars(m).items()):
            if isinstance(v, types.FunctionType) and v is not stop and NAME.search(n):
                setattr(m, n, stop); got.append(f"{Path(m.__file__).relative_to(ROOT)}:{v.__code__.co_firstlineno} {n}")
    pd.Series.ewm = stop; pd.DataFrame.ewm = stop
    from pandas.core.window.rolling import Rolling
    for n in ("mean", "std", "var"): setattr(Rolling, n, stop)
    return sorted(set(got))


CALLED = set()


def prof(frame, event, arg):
    if event == "call":
        c = frame.f_code
        if c.co_filename.startswith(str(ROOT)) and "site-packages" not in c.co_filename: CALLED.add(c)


def same(a, b):
    if str(a) == str(b): return True
    try: return abs(float(a) - float(b)) < 1e-6
    except (ValueError, TypeError): return False


def line_rows():
    t = rd("step_cy_trades.csv.gz"); e = t[t["形"] == "e2"]
    return t, e.iloc[np.sort(np.random.RandomState(SEED).choice(len(e), N_LINE, replace=False))]


def tri_now(d, m, y):
    """今の形(終値で抜けた次の1分足の始値)。step_bl_table.one と同じ手順。"""
    L, DB = CX.L, CX.DB
    U, Dn = DB.line(d, y, "upper"), DB.line(d, y, "lower"); C = d.arr[y.tf][3]
    born = d.n_at(y.tf, NS(y.found_t)) - int(y.found_ago_bars)
    for i in range(max(born, 0), len(C)):
        up, dn = C[i] > CX.at(U, i) + L.OVER, C[i] < CX.at(Dn, i) - L.OVER
        if up or dn: break
    sg = 1 if up else -1; ln = U if up else Dn
    ke = int(np.searchsorted(m["t"], d.end[y.tf][i], "left")); Te = m["t"][ke]; E = round(float(m["ao" if sg > 0 else "bo"][ke]), 3)
    q = L.trade(d, Te, sg, E, float(CX.at(ln, i)), ln, y.tf); tp, _k = CY.nearest(CY.walls(d, Te, sg, E), sg)
    return {"向き": "買い" if sg > 0 else "売り", "入る時刻_utc": str(Te)[:16], "入る値段": E, "損切り": q["stop_px"], "利確": tp}


def part(k, n):
    sys.setprofile(prof)
    m1, c, d = V.A.load(); assert str(m1.t.max()) < "2024-02-01"
    d = BE.stripped(d); del c                                     # 4本値と ATR だけの入れ物
    sys.setprofile(None)
    V.A.load = CY.A.load = BN.A.load = lambda *a, **kw: (m1, None, d)
    got = block()
    sys.setprofile(prof)
    m = E2.B.arrays(m1); cm = CX.L.arrays(m1); mt = m1.t.values.astype("datetime64[ns]")
    t, S = line_rows(); e2 = rd("step_bj_e2.csv.gz").set_index("id"); pre = rd("step_bj_pre.csv.gz").set_index("id")
    tabs = {name: E2.B.rows_of(name) for name in V.A.NAMES}
    idx = {name: {x.id: x for x in v[0].itertuples(index=False)} for name, v in tabs.items()}
    out = []
    for r in S.to_dict("records")[k::n]:
        i = r["id"]; name = next(nm for nm in V.A.NAMES if i in idx[nm]); X, G, _b, B2, B3 = tabs[name]; x = idx[name][i]
        o = E2.one(d, m, x, G, B2[i], B3[i]); sg = 1 if x.side == "買い" else -1
        Te = NS(o.get("e2_t") or r["入る時刻_utc"]); E = float(o.get("e2_px") or r["入る値段"])
        _s, px, _sw, _p = V.stop_at(d, x, G, B3, Te); W = CY.walls(d, Te, sg, E); tp, _k = CY.nearest(W, sg)
        risk, gain = round(100 * sg * (E - (px if px is not None else E)), 1), round(100 * sg * (tp - E), 1)
        new = {"向き": x.side, "入る時刻_utc": str(Te)[:16], "入る値段": E, "損切り": "" if px is None else px, "利確": tp}
        bad = [c_ for c_, v in new.items() if not same(r[c_], v)]
        if o["e2_status"] != r["e2_status"] or o["e2_status"] != e2.e2_status[i]: bad.append("e2_status")
        if pre.side[i] != r["向き"]: bad.append("向き(pre)")
        keep = risk > 0 and gain / risk >= 2 - 1e-9
        if keep != (r["CY"] != "落ちた"): bad.append("表に入る/落ちる")
        out.append(dict(kind="線", id=i, 違う列="・".join(bad), **new))
    Y = rd("step_bl_tri.csv.gz").set_index("id", drop=False); C2 = rd("step_cx2_tri_confirmed.csv.gz"); C2 = C2[C2.数える表の106 == "○"]
    now = t[t["形"] == "c"]
    for r in now.to_dict("records")[k::n]:
        new = tri_now(d, cm, Y.loc[r["id"]])
        out.append(dict(kind="三角今の形", id=r["id"], 違う列="・".join(c_ for c_, v in new.items() if not same(r[c_], v)), **new))
    for r in C2.to_dict("records")[k::n]:
        o, _h = CX.confirmed(d, cm, Y.loc[r["id"]])
        cols = [c_ for c_ in o if c_.startswith("確かめ")]
        out.append(dict(kind="三角確かめ後" if r["確かめ_入る時刻"] else "三角確かめ無し", id=r["id"], 違う列="・".join(c_ for c_ in cols if not same(r[c_], o[c_])),
                        向き=o["確かめ_向き"], 入る時刻_utc=o["確かめ_入る時刻"], 入る値段=o["確かめ_入る値段"], 損切り=o["確かめ_損切り"], 利確=o["確かめ_利確"]))
    if k == 0:                                                   # 主/重ね は全部の行で作り直す(行の値は表の値。比べた行は上で一致を確かめる)
        ev = rd("step_bn_events.csv.gz").set_index("id")
        q = t[t.CY != "落ちた"].merge(ev[["brk_t", "line_tf", "line_key"]], left_on="id", right_index=True, how="left", validate="1:1")
        U = pd.DataFrame(dict(id=q.id, side=q["向き"], t=q["入る時刻_utc"], e2_t="", tf_rank=q.line_tf.map(BN.TFRANK), brk_t=q.brk_t, line_key=q.line_key, src="行",
                              e2_status="入る", e2_px=q["入る値段"], stop=q["損切り"].astype(str), tp=q["利確"].astype(str))).reset_index(drop=True)
        mm = dict(t=mt, bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float), ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))
        H = BN.holding(mm, U); held = dict(zip(U.id, H.held_same_side))
        for r in t.to_dict("records"):
            g = "落ちた(数えない)" if r["id"] not in held else "主" if held[r["id"]] == "×" else "重ね"
            out.append(dict(kind="主/重ね", id=r["id"], 違う列="" if g == r["数える組"] else "数える組"))
    sys.setprofile(None)
    late = block()                                               # 走っている間に読み込まれた指標の関数(あれば)
    src = []
    for co in CALLED:
        try: lines, no = inspect.getsourcelines(co)
        except (OSError, TypeError): continue
        if co.co_name == "<module>": continue
        src.append((str(Path(co.co_filename).relative_to(ROOT)), co.co_name, co.co_firstlineno,
                    [(co.co_firstlineno + j, s.strip()[:110]) for j, s in enumerate(lines) if WORD.search(s)]))
    (WORK / f"p_{k}_{n}.pkl").write_bytes(pickle.dumps(dict(out=out, got=got, late=[x for x in late if x not in got], hits=list(HITS), src=src)))
    print("part", k, n, "行", len(out), "止まった", len(HITS), "違う行", sum(bool(o["違う列"]) for o in out))


def merge():
    P = [pickle.loads(f.read_bytes()) for f in sorted(WORK.glob("p_*.pkl"))]
    R = pd.DataFrame([o for p in P for o in p["out"]])
    TAB = HERE / "tables/step_do_k44.csv.gz"
    TAB.write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順DO: 指標を止めて作り直した行と、数える表と違う列。勝ち負けは計算していない。作り方 code/step_do_k44.py。\n" + R.to_csv(index=False)).encode(), mtime=0))
    print(R.groupby("kind").agg(行=("id", "size"), 違う行=("違う列", lambda s: int((s != "").sum()))).to_string())
    print("違う列", R.違う列[R.違う列 != ""].value_counts().to_dict())
    print("止まった回数", sum(len(p["hits"]) for p in P), "後から読み込まれた指標の関数", sorted({x for p in P for x in p["late"]}))
    print("差し替えた関数"); print("\n".join(sorted({x for p in P for x in p["got"]})) or "(なし)")
    S = {(f, n, no): w for p in P for f, n, no, w in p["src"]}
    print("呼ばれた関数", len(S), "ファイル", len({k[0] for k in S}))
    for (f, n, no), w in sorted(S.items()):
        for ln, s in w: print(f"  語あり {f}:{ln} ({n}) {s}")
    # わざと1回呼んで、止まる事を示す
    block(); before = len(HITS)
    for label, f in (("pandas ewm", lambda: pd.Series([1.0, 2.0]).ewm(span=2)), ("rolling mean", lambda: pd.Series([1.0, 2.0]).rolling(2).mean())):
        try: f(); print(label, "止まらない")
        except Indicator as e: print(label, "->", e)
    for mod in modules():
        n = next((n for n, v in vars(mod).items() if v is stop and n != "stop"), None)
        if n:
            try: getattr(mod, n)()
            except Indicator as e: print(Path(mod.__file__).name, n, "->", e); break


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part": part(int(sys.argv[2]), int(sys.argv[3]))
    else: merge()
