"""実験。観測専用 / READY通知不可 / 売買未使用。
READING_SPEC の点検5つ。131の時刻(抜けの足が閉じた時刻)で。勝ち負けは計算しない。
python -B test_read.py {full|rev|cut|mirror} DIR [秒]  /  report DIR   (途中で止まっても同じ命令で続き)"""
import sys, time, pickle, inspect
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import read                                                  # noqa: E402
from v6h import v6, v5, np, pd                               # noqa: E402
import tally_c                                               # noqa: E402

SWAP = {a: b for x, y in (("upper", "lower"), ("tops", "bottoms"), ("pull_low", "rally_high"), ("above", "below"),
                          ("stops_from_above", "stops_from_below"), ("band_lo_px", "band_hi_px"), ("touch_u_shared", "touch_d_shared")) for a, b in ((x, y), (y, x))}
NAMES = {a: b for x, y in (("上昇ウェッジ", "下降ウェッジ"), ("上昇三角", "下降三角"), ("上昇フラッグ", "下降フラッグ"), ("二つの山", "二つの底"), ("三尊", "逆三尊"), ("二つの山(山を超えた)", "二つの底(底を割った)"), ("三尊(山を超えた)", "逆三尊(底を割った)"),
                           ("直近5日の高値", "直近5日の安値")) for a, b in ((x, y), (y, x))}
SIGNED = {"flow_h4_held", "dir", "role", "from_kind", "W", "D", "H4", "H1", "M15", "M5"}


def load(folder):
    """読み込み(約40秒)を1回で済ませる控え。DIR/c.pkl。コードを直したら DIR を消す。"""
    p = Path(folder) / "c.pkl"
    if p.exists():
        m1, c, cache = pickle.loads(p.read_bytes()); read.v6c.warm._CACHE.update(cache)
    else:
        m1, c = v6.load_all(); read.read(c, times()[0][1])
        p.write_bytes(pickle.dumps((m1, c, dict(read.v6c.warm._CACHE))))
    return m1, c


def times():
    B = pd.read_csv(HERE.parent / "v6_three_ways/tables/breaks.csv", comment="#")
    return list(zip(B.id, B.break_time_utc))


def line(ln, neg):
    a, v, b, s, t = ln
    return (int(a), round(float(-v if neg else v), 6), int(b), round(float(-s if neg else s), 9), [int(i) for i in t])


def canon(x, key="", mirror=False, parent=""):
    """比べるための形。mirror=True は「値段の符号を返したら、こうなるはず」の形。"""
    if isinstance(x, dict):
        out = {}
        for k, v in x.items():
            nk = SWAP.get(k, k) if mirror else k
            if mirror and k == "U": nk = "Dn"
            elif mirror and k == "Dn": nk = "U"
            out[nk] = canon(v, k, mirror, key)
        return out
    if key in ("ln", "U", "Dn"): return line(x, mirror)
    if isinstance(x, list):
        v = [canon(i, key, mirror, parent) for i in x]
        return sorted(v, key=repr) if key in ("levels", "levels_raw") else v
    if isinstance(x, str): return NAMES.get(x, x) if mirror else x
    if x is None: return None
    f = float(x)
    if mirror and (key == "px" or key.endswith("_px") or (key in SIGNED and (key in ("flow_h4_held", "dir", "role", "from_kind") or parent in ("flow", "shape", "view")))): f = -f
    return round(f, 6) + 0.0


def diff(a, b, path=""):
    if type(a) is not type(b): return [path]
    if isinstance(a, dict): return [p for k in set(a) | set(b) for p in diff(a.get(k), b.get(k), f"{path}.{k}")]
    if isinstance(a, list):
        if len(a) != len(b): return [path + "(数)"]
        return [p for i, j in zip(a, b) for p in diff(i, j, path + "[]")]
    return [] if a == b else [path]


def run(mode, folder, budget=45.0):
    p = Path(folder) / f"t_{mode}.pkl"
    S = pickle.loads(p.read_bytes()) if p.exists() else {}
    # cutB は cut を後ろから。2つ同時に動かして、間で出会ったら終わり
    other = Path(folder) / f"t_{dict(cut='cutB', cutB='cut').get(mode)}.pkl"
    done = lambda: set(pickle.loads(other.read_bytes())) if other.exists() else set()
    start = time.time(); m1, c = load(folder); d = read.prep(c)
    if mode == "mirror": d2 = d.mirror(); d2.off = d.off
    T = times()[::-1] if mode in ("rev", "cutB") else times()
    for bid, t in T:
        if bid in S or bid in done(): continue
        if mode == "full": S[bid] = read.read(c, t)
        elif mode == "rev": S[bid] = read.read(c, t)
        elif mode == "mirror": S[bid] = read.read_data(d2, t)
        else:
            cut = pd.Timestamp(t)
            c2 = v5.C(m1[m1.t < cut].reset_index(drop=True), cut)
            S[bid] = read.read(c2, t)
        if time.time() - start > budget: break
    q = p.with_suffix(".tmp"); q.write_bytes(pickle.dumps(S)); q.replace(p)
    print(mode, len(set(S) | done()), "/", len(T), flush=True)


def report(folder):
    load = lambda m: pickle.loads((Path(folder) / f"t_{m}.pkl").read_bytes())
    F = load("full"); out = []
    cut = {**load("cut"), **(load("cutB") if (Path(folder) / "t_cutB.pkl").exists() else {})}
    assert len(cut) == len(times()) == len(F)
    for no, name, m, mir in (("1", "どの順で呼んでも同じ", "rev", False), ("2", "後のデータを消しても同じ", "cut", False), ("4", "上下を返すと逆になるだけ", "mirror", True)):
        O = cut if m == "cut" else load(m); bad = {b: diff(canon(F[b], mirror=mir), canon(O[b])) for b in O}
        ng = {b: v for b, v in bad.items() if v}
        where = pd.Series([x.replace("[]", "") for v in ng.values() for x in set(v)], dtype=str).value_counts().head(8).to_dict()
        out.append(dict(no=no, test=name, checked=len(O), same=len(O) - len(ng), differ=len(ng), ids=" ".join(sorted(ng)[:10]), where=str(where)))
    src = (HERE / "code/read.py").read_text()
    args = list(inspect.signature(read.read).parameters)
    called = [w for w in ("judge(", "flip_r(", "flips(", "flip_detail(", "evaluate(") if w in src]
    out.insert(2, dict(no="3", test="向き・入り方・大きさを取らず judge/flip を呼ばない", checked=1, same=int(args == ["c", "T"] and not called), differ=int(not (args == ["c", "T"] and not called)), ids="", where=f"引数 {args} 呼び出し {called}"))
    R = pd.DataFrame([dict(id=b, **read.row(F[b])) for b, _ in times()])
    tally_c.tally.save(HERE / "tables/read_131.csv", R.to_dict("records"))
    const = [dict(column=k, value=str(R[k].iloc[0]), n=len(R)) for k in R.columns if k != "id" and R[k].astype(str).nunique() == 1]
    tally_c.tally.save(HERE / "tables/constant_columns.csv", const)
    out.append(dict(no="5", test="いつも同じ値の列", checked=len(R.columns) - 1, same=len(const), differ=0, ids="", where=" ".join(f"{x['column']}={x['value']}" for x in const)))
    tally_c.tally.save(HERE / "tables/tests.csv", out)
    for r in out: print(r)


if __name__ == "__main__":
    if sys.argv[1] == "report": report(sys.argv[2])
    else: run(sys.argv[1], sys.argv[2], *map(float, sys.argv[3:4]))
