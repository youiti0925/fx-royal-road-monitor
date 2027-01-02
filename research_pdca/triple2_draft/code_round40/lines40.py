"""round40: 昔の線の読み方と、売りの読み方を変えた時の数(ドル円)。どれも選ばない。上限を知るための表。 python lines40.py -> line_readings.csv"""
import lib40 as B
from lib40 import np, pd
import gen40 as N
import tab40 as T

READ = (("主: タッチ3点以上・ブレイク3回未満(キリ番は記録)", lambda z: z["good"]),
        ("4つ全部(キリ番の近くも必要)", lambda z: z["good"] and z["round"]),
        ("ブレイク回数を見ない(タッチ3点以上だけ)", lambda z: z["touches"] >= 3),
        ("どんな線でもよい(2回おさえられただけ)= 上限", lambda z: True))


def main():
    K = N.Kit("USDJPY")
    out = []
    v2 = {(r.side, int(r.i), r.kind) for t in ("wave", "figwave") for r in K.J.choose(sell4h=True, target=t).itertuples()}
    for name, ok in READ:
        K.ok, K.tally = ok, {}
        counts, d = N.table(K)
        d["spread"] = B.spread_at("USDJPY", d.time)
        for tgt in ("far", "near"):
            parts = {k: T.pick(d, (k,), tgt) for k in N.NAMES}
            five = parts["T5"], parts["T6"]
            strict = pd.concat([parts[k] for k in ("T0", "T1", "T2", "T3", "T4")] + [q[q.axis_n >= 2] for q in five])
            loose = pd.concat([parts[k] for k in ("T0", "T1", "T2", "T3", "T4")] + list(five))
            row = lambda sell, a, b, p: dict(昔の線の読み=name, 売り=sell, 利確の線_AIの仮定=T.T_[tgt], **{k: T.groups(q) for k, q in p.items()},
                                            資料の決まりを守った全部=T.groups(a), 週に=round(T.groups(a) / len(B.WEEKS), 2), 図と例のとおりも足す=T.groups(b), それで週に=round(T.groups(b) / len(B.WEEKS), 2))
            out.append(row("買いと同じ", strict, loose, parts))
            keep = lambda q: q[(q.type != "T0") | np.array([(a, int(b), c) in v2 for a, b, c in zip(q.side, q.i, q.kind)], bool)]
            if name.startswith("主"):
                out.append(row("4時間足が下の時だけ(波全体の版)", keep(strict), keep(loose), {k: keep(q) for k, q in parts.items()}))
        out[-1]["線を通る押しと抜け"] = "; ".join(f"{k} {v}" for k, v in counts["線"].items())
        print(out[-1], flush=True)
    pd.DataFrame(out).to_csv(B.OUT / "line_readings.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
