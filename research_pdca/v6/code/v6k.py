"""実験。観測専用 / READY通知不可 / 売買未使用。
v6k: tri / retouch の3つ目の損切り stop_bar = 合図の足の安値 −(差 + 0.5pip) と stop_line の遠い方(売りは逆)。表の列は stop_bar_price
(元の列 stop_bar は「損切りの山谷の足の番号」なので別の名前)。記録の列 bar_vs_swing。勝ち負け・出方は計算しない。
python -B v6k.py calc DIR  /  cut CSV OUT"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6j                                                  # noqa: E402
from v6j import v6i, v6, v5, np, pd                         # noqa: E402

v4, v6g = v6j.v4, v6i.v6g
BAR_PAD, SAME = .005, .001                                  # 0.5pip(AI の仮定)、同じとみなす幅 0.1pip


def bar_stop(c, k, sg, stop_line):
    got = v4.entry_at(c, dict(sg=sg), k)
    if got is None: return None
    _, e, spread = got
    lo = v6i.mir(c.d, sg)[0]                                # 売りは上下を返す(lo = -高値)
    base = float(lo[k]) - spread - BAR_PAD
    stop = min(sg * stop_line, base)                        # 返した向きでの値段
    B = v6g.swings(c, sg)[1]
    B = B[B + v6g.WING <= k]                                # 合図の足までに確定した、一番新しい5分足の押し(戻り)
    sw = float(lo[B[-1]]) if len(B) else np.nan
    d = float(lo[k]) - sw
    return dict(stop_bar_price=round(sg * stop, 3), stop_bar_pips=round(100 * (sg * e - stop), 1), bar_from=("線" if sg * stop_line < base else "足"),
                signal_extreme=round(sg * float(lo[k]), 3), swing_latest=None if sw != sw else round(sg * sw, 3),
                bar_vs_swing=None if sw != sw else "同じ" if abs(d) <= SAME + 1e-9 else "近い" if d > 0 else "遠い",
                atr_pips=round(100 * float(c.d.a[k]), 2), spread_pips=round(100 * spread, 1))


def calc(folder):
    m1, c = v6.load_all()
    A = pd.read_csv(HERE / "tables/all_moments_j.csv", comment="#", dtype={"cid": str})
    rows = [dict(cid=q.cid, k=q.k, **bar_stop(c, int(q.k), int(q.sg), float(q.stop_line))) for q in A.itertuples()]
    pd.DataFrame(rows).to_csv(Path(folder) / "bar.csv", index=False)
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
                hit.append(dict(g["row"], stop_swing=g["row"]["stop"], **ex, **bar_stop(c2, k, q["sg"], ex["stop_line"])))
        diff = "出ない" if not hit else " ".join(a for a in ("entry", "stop_swing", "stop_line", "stop_bar_price", "stop_bar_pips", "target", "bar_vs_swing")
                                              if str(hit[0].get(a)) != str(q.get(a)) and not (pd.isna(q.get(a)) and hit[0].get(a) is None))
        res.append(dict(name=q["name"], time_utc=q["time_utc"], same=int(not diff), diff=diff))
        if diff: print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(out, index=False)
    print("cut", sum(r["same"] for r in res), "/", len(res))


if __name__ == "__main__":
    if sys.argv[1] == "calc": calc(sys.argv[2])
    elif sys.argv[1] == "cut": cut(sys.argv[2], sys.argv[3])
