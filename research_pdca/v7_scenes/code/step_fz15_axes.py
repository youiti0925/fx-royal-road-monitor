"""実験。観測専用 / 売買未使用。FZ15: K29・K30・軸を notes/step_k29_k30_rule.md の文から作り直して step_gb4_cols と照らす。勝ち負けは読まない。
K31・K36 と帯は自分の作り(step_fz14_gb4 の控え x.csv)。A(1時間足の値幅)は足から計算。型の軸は K33_main と 軸_型の値段 を step_fs12_cols から借りる(型の選び方は許された文に無い)。
先に: python step_fz14_gb4.py run 0..3 4。使い方: python -B step_fz15_axes.py"""
import sys
sys.dont_write_bytecode = True
import step_fz12_run as F
from step_fz14_gb4 import d_roles
from step_fz10_common import *
from step_fz10_k36 import B, AT

NOA = {"R0625", "R2444", "X5027", "R2410"}; E9 = 1e-9
NAMES = ("戻りの波の半値の帯", "型の線", "役割が変わった帯")
X = pd.read_csv(S / "fz14/x.csv", index_col=0)
t = rd("step_gb4_cols").set_index("id").loc[X.index]; M = rd("step_dw7_main").set_index("id").loc[X.index]
P = rd("step_fs12_cols").set_index("id"); ea = rd("step_ea_axes").set_index("id")["atr_h1_pips"]
num = lambda s: pd.to_numeric(s, errors="coerce")


def pips(lo, hi, E):
    lo, hi = round(float(lo), 3), round(float(hi), 3)
    return round(max(lo - E, E - hi, 0) / 0.01 + E9, 1)


out = {}; diffA = []; diffNear = []; edge = {}
for i in X.index:
    r = M.loc[i]; T = np.datetime64(r.入る時刻_utc[:16], "ns"); E = float(r.入る値段); s = 1 if r.向き == "買い" else -1
    raw = AT["H1"][n_at(B["H1"], T) - 1] / 0.01; A = round(float(raw), 1)
    if i in ea.index and ea[i] and abs(float(ea[i]) - A) > 0.05: diffA.append((i, A, ea[i]))
    has = i not in NOA
    v = {}; dist = {}
    if has and X.at[i, "K31"] == "○": dist[0] = pips(X.at[i, "plo"], X.at[i, "phi"], E); v[0] = f"{X.at[i, 'plo']:.3f}〜{X.at[i, 'phi']:.3f}"
    px = P.at[i, "軸_型の値段"]
    if P.at[i, "K33_main"] == "○" and px not in ("", "対象外"):
        dist[1] = abs(float(px) - E) / 0.01; v[1] = f"{float(px):.3f}"
        if ("○" if dist[1] <= A + E9 else "×") != P.at[i, "軸_型の近さ"]: diffNear.append(i)
    if has and X.at[i, "K36"] == "○": dist[2] = pips(X.at[i, "lo"], X.at[i, "hi"], E); v[2] = f"{X.at[i, 'lo']:.3f}〜{X.at[i, 'hi']:.3f}"
    on = [k for k, d in dist.items() if d <= A + E9]
    on.sort()
    o = dict(A=A, fib="○" if 0 in on else "×", pat="○" if 1 in on else "×", flip="○" if 2 in on else "×", n=len(on),
             why="、".join(NAMES[k] for k in on), val="、".join(v[k] for k in on),
             K30="○" if len(on) >= 2 else "×", K29="○" if len(on) == 3 else "×")
    for k, d in dist.items():
        if abs(d - raw) < 0.05 and (d <= A + E9) != (d <= raw + E9): edge.setdefault(i, []).append((NAMES[k], round(d, 3), round(float(raw), 3), A))
    # 6 節: 日足の帯も入れる(届いた日足の役割の帯)
    now = F.m5["c"][n_at(F.m5, T) - 1]; n = n_at(F.m5, T); j = F.base(T, s); a4 = AT["H4"][n_at(B["H4"], T) - 1]; reach = []
    if j is not None:
        lo_, hi_ = F.m5["l"][j:n], F.m5["h"][j:n]; tip = lo_.min() if s > 0 else hi_.max()
        for a, b in d_roles(T, s):
            if s * (now - (a if s > 0 else b)) >= -1e-6 and (np.any((lo_ <= b + 1e-6) & (hi_ >= a - 1e-6)) or a - .25 * a4 - 1e-6 <= tip <= b + .25 * a4 + 1e-6): reach.append((a, b))
    dflip = 2 in on or (has and bool(reach) and min(pips(a, b, E) for a, b in reach) <= A + E9)
    nd = (0 in on) + (1 in on) + dflip
    o.update(dflip="○" if dflip else "×", dK30="○" if nd >= 2 else "×", dK29="○" if nd == 3 else "×", dK36="○" if X.at[i, "K36"] == "○" or reach else X.at[i, "K36"])
    out[i] = o
Y = pd.DataFrame.from_dict(out, orient="index")
last = np.array([not used(i) for i in Y.index]); grp = X.組
tn = t.K29K30_根拠.apply(lambda x: len(x.split("、")) if x else 0); tpat = t.K29K30_根拠.str.contains("型の線").map({True: "○", False: "×"})


def rep(name, d):
    a = d & ~last
    print(f"{name}: 違い {int(a.sum())} {grp[a].value_counts().to_dict() if a.any() else ''} / 最後の20: {int((d & last).sum())}", list(Y.index[a][:8]))


print("行", len(Y), "組", grp.value_counts().to_dict(), "最後の20", int(last.sum()))
for c, o_ in (("K30", t.K30_新), ("K29", t.K29_新), ("fib", t.ax_fib_新), ("flip", t.ax_flip_新), ("pat", tpat), ("n", tn), ("why", t.K29K30_根拠), ("val", t.K29K30_根拠の値段),
              ("dflip", t["ax_flip_日足の帯も入れる"]), ("dK30", t["K30_日足の帯も入れる"]), ("dK29", t["K29_日足の帯も入れる"]), ("dK36", t["K36_日足の帯も入れる"])):
    rep(c, Y[c] != o_)
print("A と step_ea_axes の違い(>0.05pips)", len(diffA), diffA[:3], "/ 型の近さの再計算の違い", len([i for i in diffNear if used(i)]), diffNear[:5])
print("丸めで替わる行", {k: v for k, v in edge.items() if used(k)}, "最後の20:", sum(not used(k) for k in edge))
for i in ("R0899", "X2363", "X3659"):
    if used(i): print(i, "文", Y.at[i, "why"], Y.at[i, "K30"], Y.at[i, "K29"], "表", t.at[i, "K29K30_根拠"], t.at[i, "K30_新"], t.at[i, "K29_新"])
