"""波の端が「始まりから判断の足まで」の本当の一番端かを、1分足で数え直す。成績は計算しない。"""
import lib33 as B
from lib33 import pd, np
import rules33 as Q

ctx = Q.Ctx(Q.load_book())
m1 = ctx.book.bars["M1"]
h4 = ctx.book.bars["H4"]
T, H, L = m1.t.values, m1.h.values, m1.l.values


def over(d):
    out = []
    for r in d.itertuples():
        a = int(np.searchsorted(T, h4.t.values[int(r.wave_start_h4)]))
        b = int(np.searchsorted(T, np.datetime64(pd.Timestamp(r.time))))
        beyond = (H[a:b].max() - r.wave_end) if r.side == "long" else (r.wave_end - L[a:b].min())
        out.append(round(float(beyond) * 100, 1))
    return np.array(out)


rows = []
for name in ("old", "end", "free", "s_old", "s_end", "o_old", "o_end"):
    d = ctx.get(name)
    o = over(d)
    rows.append(dict(table=name, rows=len(d), rows_beyond_end=int((o > 0.05).sum()), max_pips=float(o.max())))
for n in ("0", "1", "3a", "3b", "3c", "3d"):
    d = pd.read_csv(B.OUT / f"step_{n}.csv", encoding="utf-8-sig")
    o = over(d)
    rows.append(dict(table="step " + n, rows=len(d), rows_beyond_end=int((o > 0.05).sum()), max_pips=float(o.max())))
t = pd.DataFrame(rows)
t.to_csv(B.OUT / "check_wave_end.csv", index=False, encoding="utf-8-sig")
print(t.to_string(index=False))
a = pd.read_csv(B.OUT / "step_0.csv", encoding="utf-8-sig")
a["beyond"] = over(a)
print(a[a.beyond > 0][["side", "time", "wave_start", "wave_end", "beyond"]].to_string(index=False))
# 前の「必須なし」の形の版(27場面)でも同じ2場面目を確かめる
F = Q.F
free = {**Q.BASE, "rules": ()}
x = Q.choose(ctx, free)
x["beyond"] = over(x)
y = Q.choose(ctx, {**free, "rows": ("end", "s_end")})
print("必須なし", Q.count(x), "->", Q.count(y))
for r in x[x.beyond > 0].itertuples():
    same = y[(y.side == r.side) & (y.time == r.time)]
    print(" beyond:", r.side, r.kind, r.time, r.wave_start, r.wave_end, r.beyond, "after fix:", "gone" if same.empty else same.wave_end.iloc[0])
