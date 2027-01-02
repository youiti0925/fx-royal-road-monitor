"""打ち切り試験: 判断の時より後の1分足を読む時に切って、直した見つけ方で全部作り直し、その時までの入りが全期間の時と同じか、絵が同じかを見る。
変わった場面から決めた乱数で6件(5分足の大きい波2・最後の波2・15分足2。増えた物を先に)。 python cut42.py <0-5> / join"""
import json
import sys
import lib42 as Z
from lib42 import B, F, N, Q, np, pd
import finder42 as G

DIR = Z.SCR / "cut"
NAME = "alt+line"


def cases():
    k = pd.read_csv(Z.OUT / "changed_key.csv", encoding="utf-8-sig")
    k = k[k.change == "増えた"]
    out = []
    for w in ("big_M5", "leg_M5", "big_M15"):
        q = k[k.versions.str.split("・").apply(lambda x: w in x)].sample(2, random_state=42)
        out += [(w, r.time, r.side, r.kind, r.blind) for r in q.itertuples()]
    return out


def main(n):
    w, when, side, kind, blind = cases()[n]
    full = pd.read_pickle(Z.SCR / f"sel_{NAME}.pkl")[w]
    F.pattern_rows = lambda *a: G.pattern_rows(*a, fix=("alt", "line"))
    B.use_pair("USDJPY")
    if w == "leg_M5":
        K = N.Kit("USDJPY", end=when)
        last, bars = K.bars["M1"].t.max(), K.bars
        t = N.table(K)[1]
        d = t[(t.type == "T2") & (t.part == "main") & (t.target == "far")]
    else:
        P = F.Params(when, "M15" if w == "big_M15" else None)
        bars = F.load_bars(P)
        last = bars["M1"].t.max()
        ctx = F.context(P, bars)
        d = Q.Judge(P, bars, pd.concat([F.pattern_rows(P, bars, ctx), F.shape_rows(P, bars, ctx)], ignore_index=True)).choose()
    assert last < pd.Timestamp(when)
    cols = [c for c in full.columns if c in d.columns and c != "spread"]
    key = ["time", "side", "kind", "entry"]
    a, b = (x[x.time.astype(str) <= str(when)][cols].sort_values(key).reset_index(drop=True) for x in (full, d))
    diff = [] if len(a) == len(b) else [f"行 {len(a)} {len(b)}"]
    if not diff:
        for c in cols:
            x, y = pd.to_numeric(a[c], errors="coerce"), pd.to_numeric(b[c], errors="coerce")
            ok = np.allclose(x, y, equal_nan=True) if x.notna().any() else (a[c].fillna("").astype(str) == b[c].fillna("").astype(str)).all()
            if not ok:
                diff.append(c)
    hit = bool(((b.time.astype(str) == str(when)) & (b.side == side) & (b.kind == kind)).any())
    import draw42 as D
    r = next(x for x in pd.read_csv(Z.OUT / "changed_key.csv", encoding="utf-8-sig").itertuples() if x.blind == blind)
    f = DIR / f"{blind:02d}.webp"
    if w == "leg_M5" or w == "big_M5":
        b3 = {k: bars[k] for k in ("M5", "H4")}
    else:
        b3 = {k: bars[k] for k in ("M15", "H4")}
    D.draw(b3, r, f, False)
    pic = f.read_bytes() == (D.PNG / "blind" / f"{blind:02d}.webp").read_bytes()
    o = dict(版=w, 判断の時=str(when), 向き=side, 残した最後の1分足=str(last), その入りが出る=hit, それまでの行=len(a), 比べた列=len(cols), 全部同じ=not diff, 違う列=";".join(diff), 絵が同じ=pic)
    json.dump(o, open(DIR / f"cut{n}.json", "w"), ensure_ascii=False)
    print(o, flush=True)


if __name__ == "__main__":
    DIR.mkdir(exist_ok=True)
    if sys.argv[1] == "join":
        d = pd.DataFrame([json.load(open(DIR / f"cut{n}.json")) for n in range(6)])
        d.to_csv(Z.OUT / "truncation_check.csv", index=False, encoding="utf-8-sig")
        print(d.to_string())
    else:
        main(int(sys.argv[1]))
