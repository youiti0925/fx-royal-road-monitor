"""実験。観測専用 / READY通知不可 / 売買未使用。手順BF 2回目(D53〜D56・D58): 前の K の列は変えず、新しい列を並べる。行は消さない・止めない。
勝ち負けは計算しない。時刻より後の足は使わない。
python -B step_bf2_table.py run DIR [行数]       (DIR の c.pkl を読むだけ)
python -B step_bf2_table.py cut DIR              (30行: 時刻より後の1分足を消して作り直し、新しい列が同じか)"""
import importlib.util
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bf", HERE / "code/step_bf_check.py")
F = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(F)
M, S, read, np, pd, I = F.M, F.S, F.read, F.np, F.pd, F.I
NEW = ("K17_both", "K25_side", "k25_crossed", "K06_now", "K06_now_state", "spike_sell", "tie", "K15_shape", "k34_mid_atr",
       "gap_return", "gap_pips", "gap_t", "k08_d_flow", "k08_d_shape", "k08_h4_flow", "k08_h4_shape")
OLD = ("K17", "K25", "K06", "K15", "K34", "K08")
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BF 2回目。K17〜K08 は前の列のまま。右が新しい列(止める条件ではない)。勝ち負けは計算していない。\n"
        "# k34_mid_atr の作り(AIの仮): 二つの山は min(山1,山2)-首、二つの底は 首-max(底1,底2) を場面の足の ATR で割る。gap: 抜けた足から返した足までの、30分以上空いた所のうち一番大きい窓(次の始値-前の終値。+が上)。\n")
SH = {1: "上", -1: "下"}


def pattern_crossed(d, T, tf):
    q = read.pattern(d, T, tf)
    if q["name"] == "なし": return ""
    i = d.n_at(tf, T) - 1
    return "交わった後" if float(F.v6h.at(q["U"], i)) <= float(F.v6h.at(q["Dn"], i)) else "交わる前"


# K17 の主の列(K17_both)
def derive(r, brk, d, c):
    """r = 表の1行(K と K_why、tf、side、time_utc)。brk = 渡した線の抜けた足の時刻。-> 新しい列"""
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1; tf = r["tf"]; o = {}
    # D53
    k, why = r["K17"], r["K17_why"]
    if k == "×":
        k = "○" if "一番外は線の終わり側" in why and "本=×" not in why and "回=×" not in why else "×"
    o["K17_both"] = k  # K17
    # D54
    k, why = r["K25"], r["K25_why"]; o["K25_side"], o["k25_crossed"] = k, ""
    if k in ("○", "×"):
        m = re.search(r"上の線=([^ ]+) 下の線=([^ ]+) ", why); mine = m.group(1 if sg > 0 else 2)
        o["K25_side"] = "×" if mine in ("抜けていない", "抜け失敗") else "○"
        o["k25_crossed"] = pattern_crossed(d, T, tf)
    # D55
    cr = S.crisis(c, T, sg); state = cr["K06_state"]; tie = ""
    a, fall, rise = F.moves(d, T)
    if fall[1] is not None and abs(100 * fall[0] - cr["K06_fall_pips"]) > .051: tie = "足の取り方が合わない"
    if state != "なし" and fall[1] == fall[2] == rise[1] == rise[2]:
        op, cl = float(d.arr["H1"][0][fall[1]]), float(d.arr["H1"][3][fall[1]])
        state = "急落" if cl < op else "急騰" if cl > op else state
        tie = "同じ1本(" + ("陰線" if cl < op else "陽線" if cl > op else "同値") + ")"
    o.update(K06_now="×" if state == "急落" and sg > 0 else "○", K06_now_state=state, spike_sell="急騰の売り" if state == "急騰" and sg < 0 else "", tie=tie)
    # D56
    jp = "15分" if tf == "M15" else "5分"; why = r["K13_why"]
    short = why.split("確定した山谷が2つ無い足: ")[1].split(",") if "確定した山谷が2つ無い足: " in why else []
    if jp in short: o["K15_shape"] = "足が足りない"
    else:
        w = re.search(rf"(?<![0-9]){jp}=(上|下|レンジ|崩れた)", why).group(1)
        o["K15_shape"] = w if w in ("レンジ", "崩れた") else "○" if w == SH[sg] else "×"
    # D58
    o["k34_mid_atr"] = ""
    if r["K34"] in ("○", "×"):
        neck = float(re.search(r"首([0-9]+\.[0-9]+)", r["K33_why"]).group(1))
        m = re.search(r"(二つの山|二つの底)[^ ]* ([0-9.]+)と([0-9.]+)の差", r["K34_why"]); p, q = float(m.group(2)), float(m.group(3))
        depth = min(p, q) - neck if m.group(1) == "二つの山" else neck - max(p, q)
        atr = I.scene_atr(dict(R=dict(T=str(T)[:19]), d=d, tf=tf))
        o["k34_mid_atr"] = f"{depth / atr:.2f}"
    # gap
    i = d.n_at("M5", np.datetime64(brk, "ns")) - 1; z = d.n_at("M5", T) - 1; end = d.end["M5"]; O, _, _, C = d.arr["M5"]
    best = None
    for j in range(i + 1, z + 1):
        if end[j] - np.timedelta64(5, "m") - end[j - 1] >= np.timedelta64(30, "m"):
            g = 100 * float(O[j] - C[j - 1])
            if best is None or abs(g) > abs(best[0]): best = (g, j)
    o.update(gap_return="あり" if best else "なし", gap_pips=f"{best[0]:.1f}" if best else "", gap_t=str(end[best[1]])[:16] if best else "")
    # k08
    w = re.search(r"日足 流れ(上|下|様子見)・形(上|下|レンジ|崩れた).*?4時間 流れ(上|下|様子見)・形(上|下|レンジ|崩れた)", r["K08_why"])
    opp = SH[-sg]
    for n, col in enumerate(("k08_d_flow", "k08_d_shape", "k08_h4_flow", "k08_h4_shape"), 1): o[col] = "逆" if w.group(n) == opp else "逆でない"
    return o


def rep_brk(r, Q):
    g = Q[(r["time_utc"], r["side"])]
    return g[g.line_id == r["rep_line_id"]].time_utc.iat[0]


def run(folder, most=None):
    d = F.load(folder); c = F.context.c; T = F.both(); F.targets_all(); start = time.time(); rows = []
    for r in T.to_dict("records")[:most]:
        brk = rep_brk(r, F.context.targets[r["src"]])
        o = dict(id=r["id"], src=r["src"], time_utc=r["time_utc"], side=r["side"], tf=r["tf"], brk_t=brk, **{k: r[k] for k in OLD})
        o.update(derive(r, brk, d, c)); rows.append(o)
        if len(rows) % 500 == 0: print(len(rows), f"{time.time() - start:.0f}秒", flush=True)
    Y = pd.DataFrame(rows); print("行", len(Y), f"{time.time() - start:.0f}秒")
    if most: return
    assert len(Y) == len(T) == 9585 and Y.id.is_unique
    out = HERE / "tables/step_bf2_table.csv.gz"
    import gzip, io
    buf = io.StringIO(); buf.write(HEAD); Y.to_csv(buf, index=False)
    with open(out, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as z: z.write(buf.getvalue().encode())
    counts(Y)


def counts(Y):
    rows = []
    for old, new in (("K17", "K17_both"), ("K25", "K25_side"), ("K06", "K06_now"), ("K15", "K15_shape")):
        for (s, a, b), n in Y.groupby(["src", old, new]).size().items():
            rows.append(dict(src=s, old=old, new=new, before=a, after=b, rows=n))
    for col in ("k25_crossed", "K06_now_state", "spike_sell", "tie", "gap_return", "k08_d_flow", "k08_d_shape", "k08_h4_flow", "k08_h4_shape"):
        for (s, v), n in Y.groupby(["src", col]).size().items(): rows.append(dict(src=s, new=col, after=v, rows=n))
    for s, g in Y[Y.k34_mid_atr != ""].groupby("src"):
        v = g.k34_mid_atr.astype(float)
        for nm, x in (("最小", v.min()), ("下から1割", v.quantile(.1)), ("下から4分の1", v.quantile(.25)), ("真ん中", v.median()), ("上から4分の1", v.quantile(.75)), ("最大", v.max())):
            rows.append(dict(src=s, new="k34_mid_atr", after=nm, rows=round(float(x), 2)))
        for lim in (.5, 1.0, 1.5): rows.append(dict(src=s, new="k34_mid_atr", after=f"{lim}未満の行数", rows=int((v < lim).sum())))
    C = pd.DataFrame(rows).fillna(""); out = HERE / "tables/step_bf2_counts.csv"; out.write_text(HEAD); C.to_csv(out, mode="a", index=False)
    print(C.to_string(index=False))


def cut(folder):
    F.load(folder); T = F.both(); F.targets_all(); m1, _ = S.load(folder); bad = 0
    Y = pd.read_csv(HERE / "tables/step_bf2_table.csv.gz", skiprows=2, dtype=str, keep_default_na=False).set_index("id")
    idx = [int((j + .5) * len(T) / 30) for j in range(30)]; start = time.time()
    for n, i in enumerate(idx, 1):
        r = T.iloc[i]; t = pd.Timestamp(r.time_utc); Q = F.context.targets[r.src]
        c2 = read.v5.C(m1[m1.t < t].reset_index(drop=True), t); d2 = read.prep(c2)
        got = M.one(d2, r.time_utc, r.side, Q[(r.time_utc, r.side)])
        q = dict(time_utc=r.time_utc, side=r.side, tf=got["tf"], rep_line_id=got["rep_line_id"])
        for k, (a, why) in got["A"].items(): q[k], q[f"{k}_why"] = a, why
        new = derive(q, rep_brk(q, Q), d2, c2)
        diff = [(x, Y.loc[r.id, x], str(new[x])) for x in NEW if str(new[x]) != Y.loc[r.id, x]]
        bad += bool(diff); print("cut", n, r.id, "違い" if diff else "同じ", diff, flush=True)
        if time.time() - start > 540: break
    print(f"違う行 {bad} / {n}")


if __name__ == "__main__":
    if sys.argv[1] == "run": run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)
    else: cut(sys.argv[2])
