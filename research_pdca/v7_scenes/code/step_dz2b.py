"""実験。観測専用 / READY通知不可 / 売買未使用。手順DZ2の足し(列だけ。止める条件ではない):
三角の線が交わった後の印の形、1分足の空き、印の足が何pips離れて抜けたか・損切りまで何pips。組と利確は step_dw5_main。勝ち負けは読まない。 python -B step_dz2b.py"""
import gzip
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("dz2", HERE / "code/step_dz2.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
Z, np, pd, rd, OK, NG, TAB = C.Z, C.np, C.pd, C.rd, C.OK, C.NG, C.TAB
EPS = Z.EPS


def tri_marks(x, r, upto):
    """-> (前の形の足, 新しい形の足, 新しい足が交わった後か)。無ければ None。交わった = 上の線 <= 下の線(AI の仮)。"""
    G = x.G; s = 1 if r["向き"] == "買い" else -1; base = r["id"].replace("_cf", ""); T = np.datetime64(r["入る時刻_utc"][:16], "ns")
    k0 = int(np.searchsorted(G.t, T, "left"))
    j = np.arange(int(np.searchsorted(G.e, G.t[k0], "right")), int(np.searchsorted(G.e, upto, "right")))
    if not len(j): return None, None, False
    up, dn = (Z.line_idx(x.c, x.c.tri_fn(base, u))(j, G.e[j]) for u in (True, False))
    own, other = (up, dn) if s > 0 else (dn, up); crossed = up <= dn
    old = s * (G.c[j] - other) < -EPS
    new = s * (G.c[j] - np.where(crossed, own, other)) < -EPS
    o = int(j[old][0]) if old.any() else None
    n = int(j[new][0]) if new.any() else None
    return o, n, bool(crossed[new][0]) if new.any() else False


def main():
    x = Z.Ctx(); G = x.G; R = {r["id"]: r for r in C.rows()}
    X = rd("step_dz2_cols.csv.gz"); W = rd("step_dw5_main.csv.gz").set_index("id")
    m1 = Z.D65.A.load()[0]; assert str(m1.t.max()) < "2024-02-01"
    t1 = m1.t.values.astype("datetime64[ns]"); ac = m1.AskClose.values.astype(float); bc = m1.BidClose.values.astype(float)
    one = np.timedelta64(1, "m"); out = []
    f = type(G).__init__.__globals__["load"]()[1]          # engine と同じ 5分足
    assert np.array_equal(f.index.values.astype("datetime64[ns]"), G.e)
    pivot_x = {1: f.BidLow.values, -1: -f.BidHigh.values}; pivot_ok = {}
    for k, a in pivot_x.items():
        ok = np.zeros(len(a), bool); q = np.arange(2, len(a) - 2)
        ok[q] = (a[q] < a[q - 1]) & (a[q] < a[q - 2]) & (a[q] <= a[q + 1]) & (a[q] <= a[q + 2]); pivot_ok[k] = ok
    for z in X.to_dict("records"):
        i = z["id"]; r = R[i]; w = W.loc[i]; s = 1 if r["向き"] == "買い" else -1; stop, tp = float(r["損切り"]), float(r["利確"]); tri = r["形"] in ("c", "cf")
        assert abs(float(w["利確"]) - tp) < 5e-4 and abs(float(w["損切り"]) - stop) < 5e-4, i
        T = np.datetime64(r["入る時刻_utc"][:16], "ns"); ke = int(np.searchsorted(t1, T, "left"))
        o = dict(z); o.pop("組_合わせ_3回"); o.pop("組_三角だけ_3回"); o["組_合わせ"], o["組_三角だけ"] = w["組_合わせ"], w["組_三角だけ"]
        for n, name in ((35, "pre_直近の1分足の空き_分"), (5, "pre_直近5本の1分足の空き_分")):
            ends = np.r_[t1[ke - n:ke] + one, T]; starts = t1[ke - n + 1:ke]
            gaps = np.r_[starts - ends[:n - 1], T - ends[n - 1]] / one
            o[name] = int(max(gaps.max(), 0))
        marks = {}
        for sty in ("xB", "xC", "xD"):
            if not z[f"後_{sty}_時刻"]: continue
            t = np.datetime64(z[f"後_{sty}_時刻"], "m").astype("datetime64[ns]"); j = int(np.searchsorted(G.e, t, "left")); assert G.e[j] == t, i
            if sty == "xB": v = float(G.sw[s][j])
            elif sty == "xC": v = float(G.ma[j])
            else:
                fn = x.c.tri_fn(i.replace("_cf", ""), s > 0) if tri else x.fn(i, r["向き"])
                v = float(Z.line_idx(x.c, fn)(np.array([j]), G.e[[j]])[0])
            marks[sty] = (j, v)
        o["後_xB_割った谷は入る前か後か"] = o["後_xB_割った谷が入る値段より得の側か"] = ""
        if "xB" in marks:                                   # 谷の足は engine の _swing と同じ決まりで探し直す
            j, v = marks["xB"]
            p = j - 3
            while p >= 2 and not (pivot_ok[s][p]): p -= 1
            assert abs(s * pivot_x[s][p] - v) < 1e-9, i
            o["後_xB_割った谷は入る前か後か"] = "入る前" if G.e[p] <= T else "入った後"
            o["後_xB_割った谷が入る値段より得の側か"] = OK if s * (v - float(r["入る値段"])) > EPS else NG
        o["後_反対の線を終値で抜けた_前の形"] = o.pop("後_反対の線を終値で抜けた", "")
        for c in ("後_反対の線の印_時刻_前の形", "後_2本が交わった後か_前の形", "後_三角の印", "後_三角の印_時刻", "後_2本が交わった後か"): o[c] = ""
        if tri:
            k0 = int(np.searchsorted(G.t, T, "left")); upto = G.t[G.sim(s, k0, stop, tp)[1]]
            a, b, cr = tri_marks(x, r, upto)
            assert (a is not None) == (o["後_反対の線を終値で抜けた_前の形"] == OK), i
            base = i.replace("_cf", ""); line = lambda u, j: float(Z.line_idx(x.c, x.c.tri_fn(base, u))(np.array([j]), G.e[[j]])[0])
            if a is not None:
                o["後_反対の線の印_時刻_前の形"] = str(G.e[a])[:16]; o["後_2本が交わった後か_前の形"] = OK if line(True, a) <= line(False, a) else NG
            o["後_三角の印"] = OK if b is not None else NG
            if b is not None:
                o["後_三角の印_時刻"] = str(G.e[b])[:16]; o["後_2本が交わった後か"] = OK if cr else NG
                marks["三角の印"] = (b, line((s > 0) == cr, b))        # 交わった後=抜けた線、前=反対の線
        for name in ("xB", "xC", "xD", "三角の印"):
            d = s_ = ""
            if name in marks:
                j, v = marks[name]; k = int(np.searchsorted(t1, G.e[j], "left")) - 1
                d = round(100 * s * (v - float(G.c[j])), 1); s_ = round(100 * s * (float((bc if s > 0 else ac)[k]) - stop), 1)
            o[f"後_{name}_抜けた幅pips"], o[f"後_{name}_損切りまでpips"] = d, s_
        out.append(o)
    Y = pd.DataFrame(out)
    head = "# 実験。観測専用 / 売買未使用。手順DZ2の足し。組と利確は step_dw5_main。三角の印・1分足の空き・印の足の幅は列だけ(止める条件ではない。境目は AI の仮)。勝ち負けは無い。作り方 code/step_dz2b.py。\n"
    (TAB / "step_dz2b_cols.csv.gz").write_bytes(gzip.compress((head + Y.to_csv(index=False)).encode(), mtime=0))
    t = Y[Y["形"].isin(["c", "cf"])]
    old, new = t["後_反対の線を終値で抜けた_前の形"], t["後_三角の印"]
    ch = (old != new) | (t["後_反対の線の印_時刻_前の形"] != t["後_三角の印_時刻"])
    print("三角の行", len(t), "前の形○", int((old == OK).sum()), "うち交わった後", int((t["後_2本が交わった後か_前の形"] == OK).sum()), "新しい形○", int((new == OK).sum()), "うち交わった後", int((t["後_2本が交わった後か"] == OK).sum()))
    print("変わる行", int(ch.sum()), "○×が変わる", int((old != new).sum()), "×→○", int(((old == NG) & (new == OK)).sum()), "○→×", int(((old == OK) & (new == NG)).sum()), "○のままで時刻が違う", int(((old == OK) & (new == OK) & ch).sum()), "| 主の変わる行", int((ch & (t["組_合わせ"] == "主")).sum()))
    for c in ("pre_直近の1分足の空き_分", "pre_直近5本の1分足の空き_分"):
        big = Y[c] > 5
        print(c, ">5分", int(big.sum()), "組_合わせ", Y["組_合わせ"][big].value_counts().to_dict(), "三角だけ", Y["組_三角だけ"][big & (Y["組_三角だけ"] != "比べる")].value_counts().to_dict())
    print("主の印の足(中央値 抜けた幅/損切りまで, 損切りまで1pips未満の行)")
    for n in ("xB", "xC", "xD", "三角の印"):
        m = Y[Y["組_合わせ"] == "主"]; d = pd.to_numeric(m[f"後_{n}_抜けた幅pips"]).dropna(); q = pd.to_numeric(m[f"後_{n}_損切りまでpips"]).dropna()
        print(n, len(d), d.median(), q.median(), int((q < 1).sum()), "抜けた幅0.5未満", int((d < .5).sum()))
    for g_, m in (("全行", Y), ("主", Y[Y["組_合わせ"] == "主"])):
        k = m[m["後_xB_割った谷は入る前か後か"] != ""]
        print(g_, "xB の谷", len(k), k.groupby(["後_xB_割った谷は入る前か後か", "後_xB_割った谷が入る値段より得の側か"]).size().to_dict())
    print(Y.set_index("id").loc[["BL0014_cf", "BL0045_cf", "X5395", "R1434"]].filter(regex="空き|抜けた幅|損切りまで|三角の印|交わった|前の形").T.to_string())


if __name__ == "__main__":
    main()
