"""実験。観測専用 / READY通知不可 / 売買未使用。
v6l: tri / retouch の利確の目標を「一番近い線」にする(利確1)。候補 = 15分足の確定した山(売りは谷)・1時間足の同じ物(どちらも左右2本、直近500本)・
K10 の壁(1円キリ番・日足と週足の山谷・直近5日の高安)。近すぎても飛ばさない(近ければ K56 で見送り)。勝ち負け・出方は計算しない。
利確2 = 型の高さを抜けから伸ばした値段(mm)と target_far(今までの目標)は記録だけ。
python -B v6l.py calc DIR  /  cut CSV OUT"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6k                                                  # noqa: E402
from v6k import v6j, v6i, v6, v5, v4, np, pd                # noqa: E402

v6h = v6i.v6h
LOOK, EPS = 500, 1e-9                                       # 山谷を探す本数(今までの利確と同じ。AI の仮定)
TFN = dict(M15="15分足", H1="1時間足")


def target1(c, k, sg):
    """-> dict。先の足は読まない(k の5分足が閉じた時点で確定した山谷だけ)。"""
    T = c.d.end["M5"][k]; e = v4.entry_at(c, dict(sg=sg), k)[1]; up = sg > 0
    cand, ys = [], "山" if up else "谷"
    for tf in ("M15", "H1"):
        n = c.n_at(tf, T); P = v6h.local(c, tf, up); px = c.arr[tf][1 if up else 2]
        P = P[(P >= n - LOOK) & (P <= n - 3)]                # 右の2本が閉じた物
        cand += [(sg * float(px[j]), f"{TFN[tf]}の{ys}", str(pd.Timestamp(c.ends[tf][j]))) for j in P]
    cand += [(sg * float(p), nm, "") for p, nm in c.swinglevels(T)]
    yen = float(np.floor(e) + 1 if up else np.ceil(e) - 1)
    cand.append((sg * yen, "キリ番(1円)", ""))
    cand = sorted(x for x in cand if x[0] > sg * e + EPS)
    noM15 = [x for x in cand if not x[1].startswith("15分足")]
    val, nm, at_ = cand[0]
    return dict(tp1=round(sg * val, 3), tp1_name=nm, tp1_bar_end_utc=at_, tp1_pips=round(100 * (val - sg * e), 1),
                alt_h1wall=round(sg * noM15[0][0], 3), alt_h1wall_name=noM15[0][1], alt_h1wall_pips=round(100 * (noM15[0][0] - sg * e), 1))


def opp_line(c, k, sg, dtf, target):
    """K22: 利確1の手前に逆向きの斜め線があるか(v6 と同じ読み方を新しい目標で)。"""
    T = c.d.end["M5"][k]; e = v4.entry_at(c, dict(sg=sg), k)[1]
    for t_ in dict.fromkeys((dtf, "H4")):
        ln = c.tlines(t_, T)[-sg]["line"]
        if ln and sg * (ln["now"] - e) > 0 and sg * (target - ln["now"]) > 0: return 1
    return 0


def calc(folder):
    m1, c = v6.load_all()
    A = pd.read_csv(HERE / "tables/all_moments_k.csv", comment="#", dtype={"cid": str})
    rows = []
    for q in A.itertuples():
        t = target1(c, int(q.k), int(q.sg))
        rows.append(dict(cid=q.cid, k=q.k, **t, opp1=opp_line(c, int(q.k), int(q.sg), v6.DTF[A.at[q.Index, "size"]], t["tp1"])))
    pd.DataFrame(rows).to_csv(Path(folder) / "tp.csv", index=False)
    print(len(rows))


def cut(src, out):
    m1, c = v6.load_all()
    res = []
    for q in pd.read_csv(src, comment="#", dtype={"cid": str}).to_dict("records"):
        part = m1[m1.t <= pd.Timestamp(q["time_utc"])].reset_index(drop=True)
        c2 = v5.C(part, part.t.iloc[-1] + pd.Timedelta("1min"))
        k = len(c2.d.end["M5"]) - 1
        while c2.d.minute(c2.d.end["M5"][k]) >= len(c2.d.t): k -= 1
        fn = v6i.cand_tri if q["source"] == "tri" else v6i.cand_retouch
        hit = []
        for x in fn(c2, k, k + 1, q["size"])[0]:
            if x["sg"] == q["sg"] and v6j.cid_of(x) == q["cid"]:
                g = v6i.judge(c2, x); ex = v6j.extra(c2, x)
                t = target1(c2, k, q["sg"])
                hit.append(dict(g["row"], **ex, **v6k.bar_stop(c2, k, q["sg"], ex["stop_line"]), **t, target_far=g["row"]["target"]))
        diff = "出ない" if not hit else " ".join(a for a in ("entry", "stop_bar_price", "stop_bar_pips", "tp1", "tp1_name", "tp1_pips", "target_far", "mm")
                                              if str(hit[0].get(a)) != str(q.get(a)) and not (pd.isna(q.get(a)) and (hit[0].get(a) is None or pd.isna(hit[0].get(a)))))
        res.append(dict(name=q["name"], time_utc=q["time_utc"], same=int(not diff), diff=diff))
        if diff: print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(out, index=False)
    print("cut", sum(r["same"] for r in res), "/", len(res))


if __name__ == "__main__":
    if sys.argv[1] == "calc": calc(sys.argv[2])
    elif sys.argv[1] == "cut": cut(sys.argv[2], sys.argv[3])
