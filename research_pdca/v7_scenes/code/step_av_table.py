"""実験。観測専用 / READY通知不可 / 売買未使用。手順AV(D23 K57): 入る向きの先にある「利確の線の候補」を種類ごとに列で出すだけ。どれを利確にするかは決めない。入る・見送るは決めない。勝ち負けは数えない。
今の値段=その時刻より前に閉じた最後の5分足の終値。先=買いは上、売りは下(今の値段ちょうどは入れない)。使うのはその時刻より前の閉じた足だけ。
山谷(t_h1_alive・t_h4・t_d1)=今の表の決まり(read.pivots。左右5本、右が閉じて確定した物だけ。買いは山、売りは谷)。
t_h1_small=今のプログラム(v6m)の利確の1時間足の決まり: 左右2本の山谷、直近500本、先で一番近い物(終値で越えられたかは見ない)。t_h1_small_broken=その山谷はもう終値で越えられたか。
まだ越えられていない=その山谷の足より後の終値(閉じた同じ足と、その後の5分足)が 1pip より先へ出ていない。
t_round=先で一番近い50pips刻み。t_h1_w5_any(係が足した列)=左右5本の1時間足の山谷で先の一番近い物(越えられた物も含む)。
探す本数(AI の仮): 1時間足は 2022-02-11 以降の全部(それより前の足は使わない)、4時間足600本、日足800本(4時間足・日足は助走の足を含む)。
各候補の列: _px=値段 / _pips=今の値段からの pips / _age_bars=その山谷の足が何本前か(その足の本数) / _span_bars=前後この本数の中で一番高い(低い)(山谷の足から左右それぞれ、より高い(低い)足が出るまでの本数の少ない方。右は今まで)。無ければ空。
python -B step_av_table.py part 名前 i n / merge"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


U = _load("v7stepavu", HERE / "code/step_au_table.py")
O, G, S, read, np, pd, END, TAB, CACHE = U.O, U.G, U.S, U.read, U.np, U.pd, U.END, U.TAB, U.CACHE
V6H = read.v6h
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_av")
H1_FROM = np.datetime64("2022-02-11T00:00", "ns")
LOOK = dict(H1=None, H4=600, D=800)
KINDS = ("t_h1_small", "t_h1_alive", "t_h4", "t_d1", "t_round", "t_h1_w5_any")
EPS = 1e-9


def now_price(d, T):
    return float(d.arr["M5"][3][d.n_at("M5", T) - 1])


def start_of(d, tf, n):
    if tf == "H1": return int(np.searchsorted(d.end["H1"], H1_FROM, "right"))
    return max(0, n - LOOK[tf])


def broken_mask(d, tf, T, Q_, px, sg):
    """足の番号 Q_ の値段 px が、その後の終値で 1pip より先へ出られたか。"""
    n = d.n_at(tf, T); c = sg * d.arr[tf][3][:n]
    suf = np.r_[np.maximum.accumulate(c[::-1])[::-1], -np.inf]
    a = d.n_at("M5", d.end[tf][n - 1]); b = d.n_at("M5", T)
    tail = (sg * d.arr["M5"][3][a:b]).max() if b > a else -np.inf
    return np.maximum(suf[np.asarray(Q_) + 1], tail) - sg * px > read.TOUCH + EPS


def span(d, tf, T, q, sg):
    n = d.n_at(tf, T); v = sg * d.arr[tf][1 if sg > 0 else 2][:n]; a = int(np.searchsorted(d.end["H1"], H1_FROM, "right")) if tf == "H1" else 0
    left = np.flatnonzero(v[a:q] > v[q] + EPS); right = np.flatnonzero(v[q + 1:n] > v[q] + EPS)
    return min(q - a - (left[-1] + 1) if len(left) else q - a, int(right[0]) if len(right) else n - 1 - q)


def candidate(d, T, sg, kind):
    """-> dict(tf, q, px) か None。t_round は q なし。"""
    now = now_price(d, T)
    if kind == "t_round":
        k = np.floor(now / .5 + EPS) + 1 if sg > 0 else np.ceil(now / .5 - EPS) - 1
        return dict(tf=None, q=None, px=float(k * .5))
    tf = "H4" if kind == "t_h4" else "D" if kind == "t_d1" else "H1"
    n = d.n_at(tf, T); side = 1 if sg > 0 else 2
    if kind == "t_h1_small":
        P = V6H.local(d, "H1", sg > 0); P = P[(P >= max(n - 500, start_of(d, "H1", n))) & (P <= n - 3)]
    else:
        P = np.array(sorted(read.pivots(d, tf)[0 if sg > 0 else 1]), int)
        P = P[(P >= start_of(d, tf, n)) & (P <= n - 1 - read.WING[tf])]
    px = d.arr[tf][side][P]; ok = sg * (px - now) > EPS; P, px = P[ok], px[ok]
    if kind in ("t_h1_alive", "t_h4", "t_d1") and len(P):
        ok = ~broken_mask(d, tf, T, P, px, sg); P, px = P[ok], px[ok]
    if not len(P): return None
    i = int(np.lexsort((-P, sg * px))[0])                                           # 一番近い(同じ値段なら新しい方)
    return dict(tf=tf, q=int(P[i]), px=float(px[i]))


def cols(d, T, sg):
    now = now_price(d, T); out = {}
    for k in KINDS:
        x = candidate(d, T, sg, k)
        out[f"{k}_px"] = "" if x is None else round(x["px"], 3)
        out[f"{k}_pips"] = "" if x is None else round(100 * sg * (x["px"] - now), 1)
        if k != "t_round":
            out[f"{k}_age_bars"] = "" if x is None else d.n_at(x["tf"], T) - 1 - x["q"]
            out[f"{k}_span_bars"] = "" if x is None else int(span(d, x["tf"], T, x["q"], sg))
        if k == "t_h1_small":
            out["t_h1_small_broken"] = "" if x is None else "○" if broken_mask(d, "H1", T, [x["q"]], np.array([x["px"]]), sg)[0] else "×"
    return out


def cut(d, T):
    """先の足を見ていない事の確かめ用: T までの足だけの写し。"""
    arr = {t: tuple(v[:d.n_at(t, T)] for v in d.arr[t]) for t in ("D", "H4", "H1", "M5")}; end = {t: d.end[t][:d.n_at(t, T)] for t in arr}
    x = read.D(arr, end, {}); return x


def load():
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; return read.prep(c)


def source_table(name):
    X = G.read_tab(TAB / ("step_au_131.csv" if name == "131" else f"step_au_{name}.csv.gz"))
    return X[X.time_utc < END].reset_index(drop=True)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); d = load(); rows = []
        for k, r in enumerate(list(source_table(name).itertuples())[i::n]):
            T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; new = cols(d, T, sg)
            rows.append(dict(id=r.id, **new))
            if k % 150 == 0: assert cols(cut(d, T), T, sg) == new, ("先の足を使っている", r.id)
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    else:
        counts = []; BINS = ((0, 5), (5, 10), (10, 20), (20, 50), (50, 1e9))
        for name, label in O.NAMES:
            X = source_table(name)
            rows = [r for f in sorted(WORK.glob(f"{name}_*.pkl")) for r in pickle.loads(f.read_bytes())]
            V = pd.DataFrame(rows).set_index("id").loc[list(X.id)].reset_index(drop=True)
            R = pd.concat([X, V], axis=1); assert R[X.columns].equals(X) and len(R) == len(X) and R.columns.is_unique
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順AV: 手順AU の列は全部そのまま。足した列は利確の線の候補(記録だけ。勝ち負けは計算していない)。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + head + R.to_csv(index=False)
            if name == "131": (TAB / "step_av_131.csv").write_text(text)
            else: (TAB / f"step_av_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            for k in KINDS:
                v = pd.to_numeric(V[f"{k}_pips"], errors="coerce")
                for a, b in BINS: counts.append(dict(source=label, candidate=k, pips=f"{a}〜{b}" if b < 1e9 else f"{a}以上", rows=int(((v >= a) & (v < b)).sum())))
                counts.append(dict(source=label, candidate=k, pips="候補なし", rows=int(v.isna().sum())))
        pd.DataFrame(counts).to_csv(TAB / "step_av_counts.csv", index=False)
