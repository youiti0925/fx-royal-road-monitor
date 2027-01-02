"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
1時間足が閉じるたびに、その時刻までの足だけで v7 の帯(step_ap の zones: 4時間足60本・1時間足240本)と抜け(study)を作り、
いま閉じた足が初めて「はっきり離れた足」(step_ar と同じ: 抜けより後、足全体が帯±3pips の外、終値が端から 1時間足ATR 以上)なら、帯の上下と向きを固定して記録する。
合図・k36 の答え・「今の値段の近く」では選ばない。v7 のファイルは読むだけ。勝ち負けは計算しない。
  python -B research_pdca/v9_maride/code/dride95_bands.py month 2022-09 [2022-10 ...]   月ごとに控えへ保存(出来た月は飛ばす)
  python -B research_pdca/v9_maride/code/dride95_bands.py cut 番号                        後の足を消して作り直す確かめ(表を作った後)"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7arr", HERE.parent / "v7_scenes/code/step_ar_table.py")
AR = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(AR)
Q, A, S, read, np, pd, CACHE, Z, EPS = AR.Q, AR.Q.A, AR.S, AR.read, AR.np, AR.pd, AR.CACHE, AR.Z, AR.EPS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/dride95")
START, END = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")


def at_close(d, k):
    """1時間足 k が閉じた時点で、その足で初めて離れた帯。"""
    T = d.end["H1"][k]
    n1 = d.n_at("H1", T)
    _o, h, l, c = d.arr["H1"]
    atr = Q.atr_h1(d)
    out = []
    for tf, look in (("H4", 60), ("H1", read.LEVEL_LOOK["H1"])):
        zones, a = A.zones(d, T, tf, look)
        for zn in zones:
            lo, hi = zn[0], zn[1]
            for sg in (1, -1):
                # 速くするため: いま閉じた足が条件を満たさない帯は study を呼ばない
                i = n1 - 1
                if sg > 0 and not (l[i] > hi + Z + EPS and c[i] >= hi + AR.LEAVE * atr[i] - EPS):
                    continue
                if sg < 0 and not (h[i] < lo - Z - EPS and c[i] <= lo - AR.LEAVE * atr[i] + EPS):
                    continue
                s = A.study(d, T, tf, zn, a, sg)
                if s["brk_t"] is None:
                    continue
                b = int(np.searchsorted(d.end["H1"], s["brk_t"], "left")) + 1
                if b > i:
                    continue
                if sg > 0:
                    ok = (l[b:n1] > hi + Z + EPS) & (c[b:n1] >= hi + AR.LEAVE * atr[b:n1] - EPS)
                else:
                    ok = (h[b:n1] < lo - Z - EPS) & (c[b:n1] <= lo - AR.LEAVE * atr[b:n1] + EPS)
                if not ok.any() or b + int(np.flatnonzero(ok)[0]) != i:
                    continue
                out.append(dict(side=sg, tf=tf, lo=float(lo), hi=float(hi), gone=pd.Timestamp(T), stops=s["stops"], brk_t=pd.Timestamp(s["brk_t"])))
    return out


def load():
    m1, c = S.load(CACHE)
    assert pd.Timestamp(m1.t.max()) < END
    return m1, c


def month(names):
    WORK.mkdir(parents=True, exist_ok=True)
    todo = [m for m in names if not (WORK / f"{m}.pkl").exists()]
    if not todo:
        print("all saved")
        return
    t0 = time.time()
    _, c = load()
    d = read.prep(c)
    ends = d.end["H1"]
    print(f"load {time.time() - t0:.0f}s", flush=True)
    for m in todo:
        if time.time() - t0 > 80:
            print("stop (time)")
            break
        t1 = time.time()
        a, z = pd.Timestamp(m + "-01"), pd.Timestamp(m + "-01") + pd.offsets.MonthBegin(1)
        ks = np.flatnonzero((ends >= np.datetime64(max(a, START), "ns")) & (ends < np.datetime64(min(z, END), "ns")))
        rows = [r for k in ks for r in at_close(d, int(k))]
        (WORK / f"{m}.pkl").write_bytes(pickle.dumps(rows))
        print(m, "H1 bars", len(ks), "departures", len(rows), f"{time.time() - t1:.1f}s", flush=True)


def cut(n):
    """表の場面から等間隔の 5 つの n 番目: 離れた時刻より後の 1分足を消して読み込みから作り直し、同じ帯・同じ離れが出るか。"""
    t = pd.read_csv(HERE / "tables/dride95_scenes.csv", comment="#", parse_dates=["gone_utc"])
    t = t[t.state == "触れ"].reset_index(drop=True)
    r = t.iloc[int(np.linspace(0, len(t) - 1, 7)[1:-1][n])]
    m1, _ = load()
    G = r.gone_utc
    c2 = read.v5.C(m1[m1.t < G].reset_index(drop=True), G)
    d2 = read.prep(c2)
    k = int(np.searchsorted(d2.end["H1"], np.datetime64(G, "ns"), "left"))
    assert k == len(d2.end["H1"]) - 1 and pd.Timestamp(d2.end["H1"][k]) == G, (k, len(d2.end["H1"]), d2.end["H1"][-1], G)
    sg = 1 if r.side == "買い" else -1
    got = [x for x in at_close(d2, k) if x["side"] == sg and x["tf"] == r.tf]
    same = [x for x in got if abs(x["lo"] - r.band_lo) < 5e-4 and abs(x["hi"] - r.band_hi) < 5e-4]
    print(f"cut {n}: wave {r.wave} {r.side} {r.tf} {r.band_lo}-{r.band_hi} gone {G} | 後を消した 1分足の最後 {m1[m1.t < G].t.max()} | 同じ帯・同じ離れ: {'○' if same else '×'}", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "month":
        month(sys.argv[2:])
    else:
        cut(int(sys.argv[2]))
