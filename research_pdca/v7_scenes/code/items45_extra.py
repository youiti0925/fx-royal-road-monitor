"""実験。観測専用 / READY通知不可 / 売買未使用。items45.py を半年分の外の期間の表(2y_extra)に並べて走らせる。
項目の決まりは items45.py のまま(ここでは何も決めない)。番号は X0001 から(半年分の R とは別)。
python -B items45_extra.py run DIR 何本目 本数 [--days N]   (DIR/c.pkl を使う。途中で止まっても続きから)
python -B items45_extra.py report DIR 本数
python -B items45_extra.py cut DIR 何本目 本数              (20行: 時刻より後の1分足を消して作り直し、同じ答えか)"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7items45", HERE / "code/items45.py")
M = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(M)
S, read, np, pd = M.S, M.read, M.np, M.pd
SUF = "2y_extra"


def log(folder, text):
    with open(Path(folder) / "progress.log", "a") as f: f.write(f"{time.strftime('%m-%d %H:%M:%S')}(UTC) {text}\n")


def parts(folder):
    got = {}
    for p in Path(folder).glob("part_*.pkl"): got.update(pickle.loads(p.read_bytes()))
    return got


def run(folder, k, n, days=None):
    p = Path(folder) / f"part_{k}of{n}.pkl"; K = pickle.loads(p.read_bytes()) if p.exists() else {}
    Q = M.targets(SUF)
    if days: first = sorted({t[:10] for t, _, _ in Q})[:days]; Q = [q for q in Q if q[0][:10] in first]
    mine = Q[k::n]; done = parts(folder)
    todo = [q for q in mine if (q[0], q[1]) not in done]
    _, c = S.load(folder); d = read.prep(c); start = last_save = last_log = time.time(); did = 0
    for t, side, g in todo:
        K[(t, side)] = M.one(d, t, side, g); did += 1; now = time.time()
        if now - last_save > 120: save(p, K); last_save = now
        if now - last_log > 1800: log(folder, f"part{k} {did}/{len(todo)} 1行{(now - start) / did:.2f}秒 残り約{(len(todo) - did) * (now - start) / did / 60:.0f}分"); last_log = now
    save(p, K)
    log(folder, f"part{k} 終わり {did}行 {time.time() - start:.0f}秒" + (f" (始めの{days}日 {len(Q)}行)" if days else ""))


def save(p, K):
    tmp = p.with_suffix(".tmp"); tmp.write_bytes(pickle.dumps(K)); tmp.replace(p)


def report(folder, n):
    K = parts(folder); Q = M.targets(SUF)
    miss = [(t, s) for t, s, _ in Q if (t, s) not in K]
    if miss: raise SystemExit(f"途中。残り {len(miss)}")
    T = M.flat([K[(t, side)] for t, side, _ in Q]); T["id"] = [f"X{i:04d}" for i in range(1, len(T) + 1)]
    head = M.HEAD + "# 半年分の外の期間(2022-02-11〜08-31、2023-03-01〜2024-01-31)。番号 X は半年分の R と別。\n"
    out = HERE / f"tables/items45_{SUF}.csv"; out.write_text(head); T.to_csv(out, mode="a", index=False)
    T.to_csv(str(out) + ".gz", index=False, compression=dict(method="gzip", mtime=0))
    rows = []
    for k in M.ORDER + ["K06_buy_only"]:                                  # 数え方は items45.report と同じ
        c = {a: int((T[k] == a).sum()) for a in (M.OK, M.NG, M.WAIT, M.UNK, M.NA, M.CANNOT)}
        got = T[k][T[k] != M.CANNOT]
        mark = "置いただけ(材料が無い)" if k in M.FIXED else "全部同じ" if len(got) and got.nunique() == 1 else ""
        rows.append(dict(item=k, name=M.NAMES.get(k, "K06 の買いだけ止める案"), **c, mark=mark))
    out2 = HERE / f"tables/items45_{SUF}_summary.csv"; out2.write_text(head); pd.DataFrame(rows).to_csv(out2, mode="a", index=False)
    print(pd.DataFrame(rows).drop(columns="name").to_string(index=False))
    print("行", len(T), "向き", T.side.value_counts().to_dict(), "渡した線", T.line_passed.value_counts().to_dict(), "状態", T.line_state.value_counts().to_dict(),
          "線の種類", T.rep_type.value_counts().to_dict(), "場面の足", T.tf.value_counts().to_dict(),
          "抜けた足が行と同じ", int((T.line_brk_same == "○").sum()), "返した足が行と同じ", int((T.line_back_same == "○").sum()))
    for k in ["K08", "K24", "K24_v2", "K24_v3", "K40", "K40_v2", "K40_v3", "K23", "K23_v2", "K27", "K30"]:
        print(k, T[k].value_counts().to_dict())
    for k, cuts in (("K43_left_pips", ((-1e9, 5, "5未満"), (5, 10, "5〜10"), (10, 1e9, "10以上"))), ("K43_left_bars", ((1, 3, "1〜2"), (3, 6, "3〜5"), (6, 1e9, "6以上")))):
        v = pd.to_numeric(T[k]); print(k, {nm: int(((v >= lo) & (v < hi)).sum()) for lo, hi, nm in cuts}, "最小/真ん中/最大", v.min(), v.median(), v.max())
    H = pd.read_csv(HERE / "tables/items45_halfyear.csv", comment="#", usecols=["time_utc", "side"])
    print("半年分の表と時刻・向きが同じ行", len(T.merge(H, on=["time_utc", "side"])), "時刻", T.time_utc.min(), T.time_utc.max())
    print("月ごと", T.time_jst.str[:7].value_counts().sort_index().to_dict())


def cut(folder, k, n):
    """表の行を時刻順に等間隔で20行。その時刻より後の1分足を消して読み直し、答え(A)・別の案の列(X)と文が同じか。"""
    Q = M.targets(SUF); K = parts(folder); m1, _ = S.load(folder); bad = []
    for i in [int((j + .5) * len(Q) / 20) for j in range(20)][k::n]:
        t, side, g = Q[i]; T = pd.Timestamp(t)
        c2 = read.v5.C(m1[m1.t < T].reset_index(drop=True), T)
        got = M.one(read.prep(c2), t, side, g); full = K[(t, side)]
        diff = [x for x in got if repr(got[x]) != repr(full[x]) and x not in ("A", "X")]
        diff += [x for p in ("A", "X") for x in got[p] if repr(got[p][x]) != repr(full[p][x])]
        if diff: bad.append((t, side, [(x, full["A"].get(x, full["X"].get(x, full.get(x))), got["A"].get(x, got["X"].get(x, got.get(x)))) for x in diff]))
        print("cut", t, side, "違い" if diff else "同じ", diff, flush=True)
    print(f"part{k} 違う行", len(bad), bad[:3], flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]; days = None
    if "--days" in a: i = a.index("--days"); days = int(a[i + 1]); del a[i:i + 2]
    mode, folder = a[0], a[1]
    if mode == "run": run(folder, int(a[2]), int(a[3]), days)
    elif mode == "report": report(folder, int(a[2]))
    else: cut(folder, int(a[2]), int(a[3]))
