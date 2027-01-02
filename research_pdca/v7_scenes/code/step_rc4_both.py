"""手順RC4(所有者 M213・M216、決まり14): 向かい合う2本の線がある場面の、両側の形の記録。勝ち負けは読まない・数えない。止める条件も○×も作らない。
対象: 三角(dw7 の c_cf と c の id)と、線の場面(主+重ね)で step_cx2b_cols の K25_shape が三角・ウェッジの物。
計画 = 抜ける前の時刻(三角は見つけた時、2本の線は両方の点が山谷に決まった時)までの足だけ。入る値段=その時の線の値段。
       損切り=主と同じ(5分足の直近の山谷+D69の直し。step_ei)。利確=主と同じ(step_ef.targets+週足の壁。step_rc2_forms.targets)。
抜けた時 = 主の表(dw7)の値。先に抜けた側・反対側 = 5分足の終値が線の外(計画の時刻の後〜入る時刻までに閉じた足)。
python -B code/step_rc4_both.py build | cut | hand | pics"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB, ROOT = HERE / "tables", HERE.parents[1]
OUT = TAB / "step_rc4_both.csv.gz"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/rc4")
sp = importlib.util.spec_from_file_location("rc4f", HERE / "code/step_rc2_forms.py"); R2 = importlib.util.module_from_spec(sp); sp.loader.exec_module(R2)
EI, CY, A, np, pd, rd = R2.EI, R2.CY, R2.A, R2.np, R2.pd, R2.rd
read = CY.read; at = read.v6h.at; OVER = .001; OK, NG = "○", "×"
NS = lambda s: np.datetime64(str(s)[:16], "ns"); ts = lambda t: str(t)[:16]


def population():
    """-> [dict(id, 元, 線の作り方, 基準, rows={形: dw7の行})]"""
    M = rd("step_dw7_main.csv.gz"); out = []
    bl = rd("step_bl_tri.csv.gz").set_index("id")
    tri = {}
    for r in M[M.形.isin(["c", "c_cf"])].to_dict("records"): tri.setdefault(r["id"].replace("_cf", ""), {})[r["形"]] = r
    for i, g in sorted(tri.items()):
        out.append(dict(id=i, 元="三角", spec=("bl", bl.loc[i].to_dict()), R=(g.get("c_cf") or g["c"])["入る時刻_utc"], rows=g))
    cx = rd("step_cx2b_cols.csv.gz").set_index("id"); own = rd("step_bm2_derived.csv.gz").set_index("id").tri_ids
    kinds = rd("step_bi2_table.csv.gz").set_index("id").k38_lines
    it = pd.concat([rd("items45_halfyear.csv.gz"), rd("items45_2y_extra.csv.gz")]).set_index("id")
    E = M[(M.形 == "e2") & M.組_合わせ.isin(["主", "重ね"])]
    for r in E.to_dict("records"):
        i = r["id"]
        if i not in cx.index or cx.K25_shape[i] in ("", "なし"): continue
        hit = own.get(i, "").split()
        spec = ("bl", bl.loc[hit[0]].to_dict()) if hit else ("read", dict(T=it.at[i, "time_utc"], tf=it.at[i, "tf"], kind=kinds[i], name=cx.K25_shape[i]))
        out.append(dict(id=i, 元="2本の線", spec=spec, R=r["入る時刻_utc"], rows=dict(e2=r), shape=cx.K25_shape[i], at_entry=(cx.K25_upper_at_entry[i], cx.K25_lower_at_entry[i])))
    return out


def lines(d, spec):
    """-> (足, 上の線, 下の線, 計画の時刻, 名前)。線 = (足番号a, 値, 足番号b, 傾き)"""
    how, q = spec
    if how == "bl":
        tf = q["tf"]; end = d.end[tf]
        def line(tag):
            ia, ib = (int(np.searchsorted(end, NS(q[f"{tag}_{e}_t"]))) for e in "ab"); a, b = float(q[f"{tag}_a_px"]), float(q[f"{tag}_b_px"])
            return (ia, a, ib, (b - a) / (ib - ia))
        return tf, line("upper"), line("lower"), NS(q["found_t"]), q["name"]
    T, tf = NS(q["T"]), q["tf"]
    pq = read.pattern(d, T, tf); L = dict(upper=[], lower=[]) if q["kind"].startswith("型の2本") else read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, pq)
    U, D = L["upper"][0]["ln"], L["lower"][0]["ln"]
    born = max(U[2], D[2]) + read.WING[tf]                  # 2本目の点が山谷に決まる足
    return tf, U, D, d.end[tf][born], q["name"]


def plan(d, m, tf, U, D, P, sg):
    ln = U if sg > 0 else D
    i = d.n_at(tf, P) - 1; E = round(float(at(ln, i)), 3)
    e5 = d.end["M5"]; fn = lambda p: float(at(ln, int(np.searchsorted(d.end[tf], e5[p], "left"))))
    q = EI.A3.swing_stop(d, P, sg, fn, 2); st = None if q is None else EI.placed(sg, E, EI.repair(m, d, sg, q[0], P)["新"])
    t = R2.targets(d, P, sg, E)["今"]; tp = None if t is None else t[0]
    o = {"線": E, "損切り": "" if st is None else st, "利確": "" if tp is None else tp, "倍率": "", "2倍以上": ""}
    if st is not None and tp is not None:
        rr, ok = EI.ratio(sg, E, st, tp); o.update(倍率=rr, **{"2倍以上": OK if ok else NG})
    return o


def breaks(d, tf, U, D, P, R):
    """計画の時刻より後、入る時刻までに閉じた5分足の終値が線の外。-> (先の側, 時刻, 反対側の時刻 か None)"""
    e5 = d.end["M5"]; C = d.arr["M5"][3]; first, t1 = 0, None
    for i in range(int(np.searchsorted(e5, P, "right")), d.n_at("M5", R)):
        k = d.n_at(tf, read.prev5(d, i))
        u, dn = C[i] > at(U, k) + OVER, C[i] < at(D, k) - OVER
        if at(U, k) <= at(D, k): break                       # 2本が交わった後は数えない
        if not first and (u or dn): first, t1 = (1 if u else -1), e5[i]
        elif first and (dn if first > 0 else u): return first, t1, e5[i]
    return first, t1, None


def one(d, m, q):
    tf, U, D, P, name = lines(d, q["spec"]); R = NS(q["R"]); assert P <= R or q["元"] == "2本の線", q["id"]
    P = min(P, R)
    o = dict(id=q["id"], 元=q["元"], 形=q.get("shape", name), 線の足=tf, 組="・".join(f"{k}:{v['組_合わせ']}" for k, v in sorted(q["rows"].items())), 基準の時刻=ts(R), 計画の時刻=ts(P))
    first, t1, t2 = breaks(d, tf, U, D, P, R)
    # 計画の時刻より前に、もう線の外で閉じていないか(左端〜計画の時刻)
    i = d.n_at(tf, P) - 1; c = float(d.arr["M5"][3][d.n_at("M5", P) - 1]); inside = at(D, i) - OVER <= c <= at(U, i) + OVER
    o["計画の時の値段が2本の間"] = OK if inside else NG
    o["上の線が下の線より上"] = OK if at(U, i) > at(D, i) else NG
    for p, sg in (("up", 1), ("down", -1)):
        o.update({f"{p}_計画_{k}": v for k, v in plan(d, m, tf, U, D, P, sg).items()})
    o["抜ける前の計画として使える"] = OK if o["計画の時の値段が2本の間"] == OK and o["上の線が下の線より上"] == OK else NG
    o["両側の計画が2倍以上"] = OK if o["up_計画_2倍以上"] == OK and o["down_計画_2倍以上"] == OK else NG
    o["先に抜けた側"] = {1: "上", -1: "下", 0: "入る時刻まで無し"}[first]; o["先に抜けた時刻"] = "" if t1 is None else ts(t1)
    o["計画から抜けまでの本数"] = "" if t1 is None else d.n_at(tf, t1 - np.timedelta64(1, "ns")) + 1 - d.n_at(tf, P)
    o["反対側も抜けた"] = "" if not first else OK if t2 is not None else NG
    o["反対側を抜けた時刻"] = "" if t2 is None else ts(t2)
    for k, pre in (("c_cf", "抜けた時cf_"), ("c", "抜けた時c_"), ("e2", "抜けた時e2_")):
        r = q["rows"].get(k)
        for col, src in (("向き", "向き"), ("入る時刻", "入る時刻_utc"), ("入る値段", "入る値段"), ("損切り", "損切り"), ("利確", "利確"), ("倍率", "倍率"), ("2倍以上", "2倍以上")):
            o[pre + col] = "" if r is None else r[src][:16] if col == "入る時刻" else r[src]
    ne = d.n_at(tf, R)
    return o, (round(float(at(U, ne)), 3), round(float(at(D, ne)), 3))


def data():
    m1, c, d = A.load(); assert str(m1.t.max()) < "2024-02-01"
    return m1, d, EI.arrays(m1)


def build():
    m1, d, m = data(); rows = []; bad = []; Q = population()
    for q in Q:
        o, now = one(d, m, q); rows.append(o)
        if "at_entry" in q and any(abs(a - float(b)) > 1.5e-3 for a, b in zip(now, q["at_entry"])): bad.append((q["id"], now, q["at_entry"]))
    X = pd.DataFrame(rows)
    OUT.write_bytes(gzip.compress(("# 実験。観測専用 / 売買未使用。手順RC4: 両側の形の記録。勝ち負けは無い。up_/down_計画_ = 抜ける前の時刻までの足だけ。抜けた時_ = 主の表の値。作り方 code/step_rc4_both.py。\n" + X.to_csv(index=False)).encode(), mtime=0))
    print("行", len(X), X.元.value_counts().to_dict(), "形", X.形.value_counts().to_dict())
    print("入る時の線の値段が前の表(K25)と違う", len(bad), bad[:4])
    for g, Z in X.groupby("元"):
        Z0 = Z[Z.抜ける前の計画として使える == OK]
        print(g, "使える計画", len(Z0), "両側2倍", int((Z0.両側の計画が2倍以上 == OK).sum()), "片側だけ", int(((Z0.up_計画_2倍以上 == OK) ^ (Z0.down_計画_2倍以上 == OK)).sum()))
        print(g, len(Z), "両側2倍", int((Z.両側の計画が2倍以上 == OK).sum()), "片側だけ2倍", int(((Z.up_計画_2倍以上 == OK) ^ (Z.down_計画_2倍以上 == OK)).sum()),
              "損切り置けない(上/下)", int((Z.up_計画_損切り == "").sum()), int((Z.down_計画_損切り == "").sum()), "計画の時にもう2本の外", int((Z.計画の時の値段が2本の間 == NG).sum()), "交わり済み", int((Z.上の線が下の線より上 == NG).sum()))
        print("  先に抜けた側", Z.先に抜けた側.value_counts().to_dict(), "反対側も", Z.反対側も抜けた.value_counts().to_dict())
        v = pd.to_numeric(Z.計画から抜けまでの本数, errors="coerce").dropna(); print("  本数 下1割/中/上1割", v.quantile(.1), v.median(), v.quantile(.9), "損切り幅pips中(上/下)",
              *[round(float((100 * abs(pd.to_numeric(Z[f"{p}_計画_線"]) - pd.to_numeric(Z[f"{p}_計画_損切り"], errors="coerce"))).median()), 1) for p in ("up", "down")])
    J = X[X.抜けた時cf_向き != ""]; s = J.抜けた時cf_向き.map({"買い": "上", "売り": "下"})
    print("cf の向きが先に抜けた側と同じ/反対/抜け無し", int((s == J.先に抜けた側).sum()), int(((s != J.先に抜けた側) & J.先に抜けた側.isin(["上", "下"])).sum()), int((J.先に抜けた側 == "入る時刻まで無し").sum()))


def cut():
    """入る時刻より後の足を消して、同じ行になるか(20行)。"""
    m1, d, m = data(); Q = population(); rs = np.random.RandomState(20270131); pick = rs.choice(len(Q), 20, replace=False); bad = []
    for k in pick:
        q = Q[k]; R = NS(q["R"]); dc = CY.V.cut_d(d, R); assert all(dc.end[tf][-1] <= R for tf in ("M5", "M15", "H1", "H4", "D", "W"))
        n = int(np.searchsorted(m["t"], R, "left")); mc = {key: v[:n] for key, v in m.items()}
        a, b = one(d, m, q)[0], one(dc, mc, q)[0]
        diff = [c for c in a if str(a[c]) != str(b[c])]
        if diff: bad.append((q["id"], diff))
    print("後の足を消して", len(pick), "行(", pd.Series([Q[k]["元"] for k in pick]).value_counts().to_dict(), ")違い", len(bad), bad[:5])


def table(): return pd.read_csv(OUT, comment="#", dtype=str, keep_default_na=False)


def hand():
    """生の1分足だけでたどる3行(線の2点と、先に抜けた側)。"""
    m1 = A.load()[0].set_index("t"); X = table().set_index("id"); Q = {q["id"]: q for q in population()}
    b5 = m1.resample("5min", label="right", closed="left").agg({"BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
    rs = np.random.RandomState(20270132)
    pool = X[(X.元 == "三角") & (X.先に抜けた側 != "入る時刻まで無し")]
    for i in rs.choice(pool.index, 3, replace=False):
        r = X.loc[i]; q = Q[i]["spec"][1]; tfm = {"M5": "5min", "M15": "15min"}[r.線の足]
        bt = m1.resample(tfm, label="right", closed="left").agg({"BidClose": "last"}).dropna().index
        P, R = pd.Timestamp(r.計画の時刻), pd.Timestamp(r.基準の時刻); got = {}
        for tag in ("upper", "lower"):
            ta, tb = pd.Timestamp(q[f"{tag}_a_t"]), pd.Timestamp(q[f"{tag}_b_t"]); a, b = float(q[f"{tag}_a_px"]), float(q[f"{tag}_b_px"])
            col = "BidHigh" if tag == "upper" else "BidLow"
            for t, v in ((ta, a), (tb, b)):
                w = m1[(m1.index >= t - pd.Timedelta(tfm)) & (m1.index < t)][col]; assert abs((w.max() if tag == "upper" else w.min()) - v) < 6e-4, (i, tag, t)
            s = (b - a) / (bt.get_loc(tb) - bt.get_loc(ta))
            got[tag] = lambda t, a=a, s=s, ta=ta: a + s * (int(np.searchsorted(bt, t, "right")) - 1 - bt.get_loc(ta))
        first = None
        for t, c in b5[(b5.index > P) & (b5.index <= R)].BidClose.items():
            side = "上" if c > got["upper"](t) + OVER else "下" if c < got["lower"](t) - OVER else ""
            if side: first = (side, t, c); break
        print(i, r.線の足, "計画", str(P)[5:16], "線 上", round(got["upper"](P), 3), "下", round(got["lower"](P), 3), "(表", r.up_計画_線, r.down_計画_線, ")",
              "| 先に抜けた", first[0], str(first[1])[5:16], "終値", first[2], "(表", r.先に抜けた側, r.先に抜けた時刻[5:], ")", "| 上の損切り", r.up_計画_損切り, "利確", r.up_計画_利確, "下", r.down_計画_損切り, r.down_計画_利確)


def pics():
    sys.path.insert(0, str(ROOT / "scripts"))
    import picture_gate as PG
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "IPAGothic"
    m1, d, m = data(); X = table().set_index("id"); Q = {q["id"]: q for q in population()}; rs = np.random.RandomState(20270133)
    full = X[(X.up_計画_損切り != "") & (X.down_計画_損切り != "") & (X.計画の時の値段が2本の間 == OK) & (X.先に抜けた側 != "入る時刻まで無し")]
    pick = [rs.choice(full.index[(full.元 == "三角") & (full.両側の計画が2倍以上 == OK)]), rs.choice(full.index[(full.元 == "三角") & (full.両側の計画が2倍以上 == NG)]),
            rs.choice(full.index[full.形.str.contains("ウェッジ")]), rs.choice(full.index[(full.元 == "三角") & (full.反対側も抜けた == OK)] if ((full.元 == "三角") & (full.反対側も抜けた == OK)).any() else full.index[full.元 == "2本の線"])]
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    for ax, i in zip(axes.ravel(), pick):
        r = X.loc[i]; q = Q[i]; tf, U, D, _P, _n = lines(d, q["spec"]); P, R = NS(r.計画の時刻), NS(r.基準の時刻)
        n = d.n_at(tf, R); a = max(0, min(U[0], D[0]) - 5); a = max(a, n - 110); o, h, l, c = (v[a:n] for v in d.arr[tf])
        for k in range(n - a):
            col = "#c33" if c[k] >= o[k] else "#36c"; ax.plot([k, k], [l[k], h[k]], color=col, lw=.8); ax.plot([k, k], [o[k], c[k]], color=col, lw=2.8)
        for ln in (U, D):
            x0 = max(a, ln[0]); ax.plot([x0 - a, n - a + 2], [float(at(ln, x0)), float(at(ln, n + 2))], color="black", lw=1)
        ip = d.n_at(tf, P) - 1 - a; ax.axvline(ip, color="#999", lw=.8, ls=":")
        vals = [float(l.min()), float(h.max())]; w = n - a; labs = []
        for p, sg, name in (("up", 1, "上へ"), ("down", -1, "下へ")):
            E, st, tp = (float(r[f"{p}_計画_{k}"]) for k in ("線", "損切り", "利確")); vals += [E, st, tp]
            x0, x1 = (w + 2, w + 14) if sg > 0 else (w + 16, w + 28)
            for v, col, lab in ((E, "black", f"{name}:" + PG.entry_label(sg, E, st, tp)), (st, "#e07000", f"{name}:損切り"), (tp, "#008000", f"{name}:利確")):
                ax.plot([x0, x1], [v, v], color=col, lw=1.6); labs.append((v, f"{lab} {v:.3f}", col))
        lo, hi = min(vals), max(vals); ax.set_ylim(lo - (hi - lo) * .06, hi + (hi - lo) * .06); last = -1e9
        for v, lab, col in sorted(labs):
            y = max(v, last + (hi - lo) * .055); last = y; ax.text(w + 30, y, lab, color=col, fontsize=7.5, va="center")
        ax.set_xlim(-1, w + 75); ax.set_xticks([])
        head = " / ".join(f"{name}: " + PG.headline(sg, *(float(r[f"{p}_計画_{k}"]) for k in ("線", "損切り", "利確"))) for p, sg, name in (("up", 1, "上"), ("down", -1, "下")))
        ax.set_title(f"{i} {r.形} {tf} 計画 {r.計画の時刻[5:]} → {r.基準の時刻[5:]}  先に抜けた {r.先に抜けた側}・反対側も {r.反対側も抜けた or '-'}\n" + head.replace(" / 下: ", "\n下: "), fontsize=8.5)
    fig.suptitle("両側の計画の線(抜ける前の時刻までの足で決めた値。点線=計画の時刻。右の線は左が上へ・右が下へ。足は入る時刻まで。勝ち負けは描かない)", fontsize=11); fig.tight_layout()
    d_ = ROOT / "docs/research/v7_scenes/step_rc"; p = d_ / "RC4_01.png"; v = 1
    while p.exists(): v += 1; p = d_ / f"RC4_01_v{v}.png"
    fig.savefig(p, dpi=80); print(p, pick, p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    {"build": build, "cut": cut, "hand": hand, "pics": pics}[sys.argv[1]]()
