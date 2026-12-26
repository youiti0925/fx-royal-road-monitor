"""打ち切り試験: 判断の時より後の1分足を消して(読む時に切って)全部作り直し、その時までの入りの全部の列と、絵が同じかを見る。
10件: T1・T4・T5 の全部、T2 から5件、T3・T6 は主の読みで0件なので「タッチ3点だけ」の読みから1件ずつ。 python cut40.py <0-9> / list / join"""
import json
import sys

import lib40 as B
from lib40 import np, pd
import gen40 as N

TOUCH3 = lambda z: z["touches"] >= 3
DIR = B.SCR / "cut"


def cases():
    d = pd.read_pickle(B.SCR / "table_USDJPY.pkl")
    p = pd.read_csv(B.OUT / "pictures.csv", encoding="utf-8-sig")
    out = [(r.type, r.time, r.side, "good", int(r.no)) for r in p.itertuples() if r.type != "T2"]
    q = p[p.type == "T2"]
    out += [(r.type, r.time, r.side, "good", int(r.no)) for r in q.iloc[np.linspace(0, len(q) - 1, 5).astype(int)].itertuples()]
    t = pd.read_pickle(DIR / "touch3.pkl")
    for k in ("T3", "T6"):
        r = t[(t.type == k) & (t.part == "main")].iloc[0]
        out.append((k, r.time, r.side, "touch3", 0))
    return out


def main(k):
    kind, when, side, read, no = cases()[k]
    full = pd.read_pickle(B.SCR / "table_USDJPY.pkl") if read == "good" else pd.read_pickle(DIR / "touch3.pkl")
    K = N.Kit("USDJPY", end=when)
    last = K.bars["M1"].t.max()
    assert last < pd.Timestamp(when)
    if read == "touch3":
        K.ok = TOUCH3
    _, d = N.table(K)
    cols = [c for c in d.columns if c in full.columns and c != "spread"]
    key = ["type", "target", "part", "time", "side", "kind", "entry"]
    a = full[full.time <= when][cols].sort_values(key).reset_index(drop=True)
    b = d[d.time <= when][cols].sort_values(key).reset_index(drop=True)
    diff = [] if len(a) == len(b) else [f"行 {len(a)} {len(b)}"]
    if not diff:
        for c in cols:
            x, y = a[c], b[c]
            num = pd.to_numeric(x, errors="coerce").notna().any() and not x.map(lambda v: isinstance(v, (str, bool))).any()
            same = np.allclose(pd.to_numeric(x), pd.to_numeric(y), equal_nan=True) if num else (x.fillna("").astype(str) == y.fillna("").astype(str)).all()
            if not same:
                diff.append(c)
    extra = [c for c in full.columns if c not in d.columns and c != "spread" and full[full.time <= when][c].notna().any()]
    hit = bool(len(b[(b.time == when) & (b.type == kind) & (b.side == side)]))
    pic = ""
    if no:
        import draw40 as D
        D.K = K
        p = pd.read_csv(B.OUT / "pictures.csv", encoding="utf-8-sig")
        f = DIR / f"pic{k}"
        f.mkdir(parents=True, exist_ok=True)
        r = next(p[p.no == no].itertuples())
        D.draw(r, f, [])
        pic = all((f / q.name).read_bytes() == q.read_bytes() for q in D.PNG.glob(f"n{no:02d}_*.webp"))
    o = dict(k=k, 入り方=kind, 判断の時=when, 残した最後の1分足=str(last), 線の読み=read, その入りが出る=hit, それまでの行=len(a), 列=len(cols), 全部同じ=not diff and not extra, 違う列=";".join(diff + extra), 絵が同じ=pic)
    json.dump(o, open(DIR / f"cut{k}.json", "w"), ensure_ascii=False)
    print(o, flush=True)


if __name__ == "__main__":
    DIR.mkdir(exist_ok=True)
    if sys.argv[1] == "touch3":
        K = N.Kit("USDJPY")
        K.ok = TOUCH3
        N.table(K)[1].to_pickle(DIR / "touch3.pkl")
    elif sys.argv[1] == "list":
        print(*cases(), sep="\n")
    elif sys.argv[1] == "join":
        d = pd.DataFrame([json.load(open(DIR / f"cut{k}.json")) for k in range(10)])
        d.to_csv(B.OUT / "check_cut.csv", index=False, encoding="utf-8-sig")
        print(d.to_string())
    else:
        main(int(sys.argv[1]))
