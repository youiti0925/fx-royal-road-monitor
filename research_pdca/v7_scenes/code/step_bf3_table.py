"""実験。観測専用 / READY通知不可 / 売買未使用。手順BF 3回目: 絵で残った4点の列を足す。前の列は残す。行は消さない・止めない。勝ち負けは計算しない。
python -B step_bf3_table.py run DIR      (DIR の c.pkl を読むだけ)
python -B step_bf3_table.py cut DIR      (30行: 時刻より後の1分足を消して作り直し、新しい列が同じか)"""
import gzip
import importlib.util
import io
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bf2t", HERE / "code/step_bf2_table.py")
B = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(B)
F, M, S, read, np, pd, I = B.F, B.M, B.S, B.read, B.np, B.pd, B.I
NEW = ("K15_big", "K15_leg", "K34_mid10", "K34_mid15", "k17_touch_gap_min", "k17_touch_span", "K17_spread", "K17_spread10", "K25_clean")
BASE = ("K15", "K15_shape", "K34", "k34_mid_atr", "K17_both", "K25_side", "k25_crossed", "gap_return")
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BF 3回目。左は前の列のまま、右が新しい列(止める条件ではない)。勝ち負けは計算していない。\n"
        "# AIの仮: K15_legの測り方、K34の深さ1.0と1.5、K17の10本。K17_spreadの20本は所有者M039の「20本以上」を触れにも当てた別の案(元の決まりは変えていない)。\n")
LEG = 210


def leg(d, tf, T, sg):
    """形を決めた4つの山谷の幅 / その前の逆向きの動き(直近210本の一番外から)。-> dict(ratio, width, size, i0(一番外), i1(行き着いた先), pts) または None"""
    n = d.n_at(tf, T); _, h, l, _ = d.arr[tf]
    U, D = I.confirmed(d, tf, True, n)[-2:], I.confirmed(d, tf, False, n)[-2:]
    if len(U) < 2 or len(D) < 2: return None
    s0 = min(U + D); a = max(0, n - LEG)
    if s0 < a: return None
    px = [float(h[i]) for i in U] + [float(l[i]) for i in D]
    if sg > 0:
        i0 = a + int(np.argmax(h[a:s0 + 1])); i1 = i0 + int(np.argmin(l[i0:n])); size = float(h[i0] - l[i1])
    else:
        i0 = a + int(np.argmin(l[a:s0 + 1])); i1 = i0 + int(np.argmax(h[i0:n])); size = float(h[i1] - l[i0])
    if size <= 0: return None
    return dict(ratio=(max(px) - min(px)) / size, width=max(px) - min(px), size=size, i0=i0, i1=i1, U=U, D=D)


def touches(ln):
    a, b = int(ln[0]), int(ln[2]); t = sorted(int(i) for i in ln[4] if a < i < b)
    seq = [a] + t + [b]
    return dict(a=a, b=b, t=t, gaps=[y - x for x, y in zip(seq, seq[1:])])


# K15 の主の列(K15_big)
def derive(y, d, ctx):  # K15
    """y = 2回目の列(と tf, side, time_utc)。ctx() = その行の場面の線(斜めの線の行だけ呼ぶ)。"""
    T = np.datetime64(y["time_utc"], "ns"); sg = 1 if y["side"] == "買い" else -1; o = {}
    o["K15_big"] = "○" if y["K15"] == "○" and y["K15_shape"] == "○" else "×"
    q = leg(d, y["tf"], T, sg); o["K15_leg"] = f"{q['ratio']:.2f}" if q else ""
    for col, lim in (("K34_mid10", 1.0), ("K34_mid15", 1.5)):
        k = y["K34"]
        o[col] = k if k != "○" else "○" if float(y["k34_mid_atr"]) >= lim else "×"
    o.update(k17_touch_gap_min="", k17_touch_span="", K17_spread="対象外", K17_spread10="対象外")
    if y["K17_both"] != "対象外":
        c = ctx(); w = touches(c["e"]["ln"])
        o["k17_touch_gap_min"] = str(min(w["gaps"]))
        if len(w["t"]) >= 2: o["k17_touch_span"] = f"{(w['t'][1] - w['a']) / (w['b'] - w['a']):.2f}"
        for col, lim in (("K17_spread", 20), ("K17_spread10", 10)):
            o[col] = "○" if y["K17_both"] == "○" and min(w["gaps"]) >= lim else "×"
    if y["K25_side"] not in ("○", "×"): o["K25_clean"] = y["K25_side"]
    else: o["K25_clean"] = "○" if y["K25_side"] == "○" and y["k25_crossed"] == "交わる前" and y["gap_return"] == "なし" else "×"
    return o


def line_of(d, r):
    """F.context の中の「場面の線」の所だけ(読みを作らないので速い)。"""
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1
    g = F.context.targets[r["src"]][(r["time_utc"], r["side"])]
    rep = M.ranked(d, T, g, sg, M.RANK)[0]
    assert rep.type == "1", r["id"]
    e, _, _ = M.row_line(d, T, rep, sg)
    return dict(e=e)


def prev():
    Y = pd.read_csv(HERE / "tables/step_bf2_table.csv.gz", skiprows=2, dtype=str, keep_default_na=False)
    assert len(Y) == 9585
    return Y


def run(folder):
    d = F.load(folder); F.targets_all(); T = F.both().set_index("id", drop=False); start = time.time(); rows = []
    for y in prev().to_dict("records"):
        o = dict(id=y["id"], src=y["src"], time_utc=y["time_utc"], side=y["side"], tf=y["tf"], **{k: y[k] for k in BASE})
        o.update(derive(y, d, lambda: line_of(d, T.loc[y["id"]]))); rows.append(o)
        if len(rows) % 1000 == 0: print(len(rows), f"{time.time() - start:.0f}秒", flush=True)
    Y = pd.DataFrame(rows); assert len(Y) == 9585 and Y.id.is_unique
    buf = io.StringIO(); buf.write(HEAD); Y.to_csv(buf, index=False)
    with open(HERE / "tables/step_bf3_table.csv.gz", "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as z: z.write(buf.getvalue().encode())
    counts(Y)


def counts(Y):
    rows = []
    for old, new in (("K15_shape", "K15_big"), ("K34", "K34_mid10"), ("K34", "K34_mid15"), ("K17_both", "K17_spread"), ("K17_both", "K17_spread10"), ("K25_side", "K25_clean")):
        for (a, b), n in Y.groupby([old, new]).size().items(): rows.append(dict(old=old, new=new, before=a, after=b, rows=n))
    for col in ("K15_leg", "k17_touch_gap_min", "k17_touch_span"):
        v = Y[Y[col] != ""][col].astype(float); rows.append(dict(new=col, after="数のある行", rows=len(v)))
        for nm, x in (("最小", v.min()), ("下から4分の1", v.quantile(.25)), ("真ん中", v.median()), ("上から4分の1", v.quantile(.75)), ("最大", v.max())):
            rows.append(dict(new=col, after=nm, rows=round(float(x), 2)))
    for shape, g in Y[Y.K15_leg != ""].groupby("K15_big"):
        v = g.K15_leg.astype(float)
        rows.append(dict(new="K15_leg", before=f"K15_big={shape}", after="0.33未満の行数", rows=int((v < .33).sum())))
        rows.append(dict(new="K15_leg", before=f"K15_big={shape}", after="行数", rows=len(v)))
    C = pd.DataFrame(rows).fillna(""); out = HERE / "tables/step_bf3_counts.csv"; out.write_text(HEAD); C.to_csv(out, mode="a", index=False)
    print(C.to_string(index=False))


def cut(folder):
    F.load(folder); T = F.both().set_index("id", drop=False); F.targets_all(); m1, _ = S.load(folder); bad = 0
    Y = pd.read_csv(HERE / "tables/step_bf3_table.csv.gz", skiprows=2, dtype=str, keep_default_na=False)
    slant = Y.index[Y.K17_both != "対象外"]; other = Y.index[Y.K17_both == "対象外"]
    idx = [int(v[int((j + .5) * len(v) / 15)]) for v in (slant, other) for j in range(15)]; start = time.time()
    for n, i in enumerate(idx, 1):
        y = Y.iloc[i]; r = T.loc[y.id]; t = pd.Timestamp(r.time_utc); Q = F.context.targets[r.src]
        c2 = read.v5.C(m1[m1.t < t].reset_index(drop=True), t); d2 = read.prep(c2)
        got = M.one(d2, r.time_utc, r.side, Q[(r.time_utc, r.side)])
        q = dict(time_utc=r.time_utc, side=r.side, tf=got["tf"], rep_line_id=got["rep_line_id"])
        for k, (a, why) in got["A"].items(): q[k], q[f"{k}_why"] = a, why
        whole = F.context.c; F.context.c = c2
        z = dict(q); z.update(B.derive(q, B.rep_brk(q, Q), d2, c2))
        rr = r.to_dict()
        new = derive(z, d2, lambda: line_of(d2, rr)); F.context.c = whole
        diff = [(x, y[x], str(new[x])) for x in NEW if str(new[x]) != y[x]]
        bad += bool(diff); print("cut", n, y.id, "違い" if diff else "同じ", diff, flush=True)
        if time.time() - start > 540: break
    print(f"違う行 {bad} / {n}")


if __name__ == "__main__":
    dict(run=run, cut=cut)[sys.argv[1]](sys.argv[2])
