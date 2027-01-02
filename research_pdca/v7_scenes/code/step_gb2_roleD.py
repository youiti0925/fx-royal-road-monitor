"""実験。観測専用 / READY通知不可 / 売買未使用。手順GB2 の決め37: 日足の「役割が変わった線」。K36 の部品と同じ順(2 度以上止まった → 力強く抜けた → 反対側から支え・抵抗)を、
日足の山谷(800 本)の帯に、日足の足だけで当てる。帯の幅は K36 と同じ式(step_ap_table.zones、日足の値幅の 0.5 本分)。勝ち負けは読まない。入る時刻より後の足は使わない。
AI の読み: 止まった回の数え方は step_dv_k36turn.visits と同じ(3 本以上あいたら別の回)、抜けは「値幅の 0.3 本分外で閉じ次の足も同じ向き・どちらかの体が値幅 1 本分以上」か「線の外で 4 本続けて閉じる」、を日足に当てる。
python -B code/step_gb2_roleD.py run 秒"""
import sys, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
s = importlib.util.spec_from_file_location("gb2r_base", Path(__file__).resolve().parent / "step_gb2.py"); B = importlib.util.module_from_spec(s); s.loader.exec_module(B)
np, read, EPS = B.np, B.read, B.EPS
AP = B._load("gb2r_ap", "step_ap_table.py")
Z = read.Z


def breaks(d, T, lo, hi, i0, sg):
    """抜けの足の番号の一覧(日足)。"""
    o, h, l, c = d.arr["D"]; n = d.n_at("D", T); A = d.X["atr"]["D"]; edge = hi if sg > 0 else lo; out = set()
    x = sg * (c[:n] - edge); body = sg * (c[:n] - o[:n])
    for z in range(max(i0, 1), n - 1):
        thr = read.BREAK_ATR * A[z]
        if x[z] >= thr and body[z] > 0 and sg * (c[z + 1] - c[z]) > 0 and x[z - 1] < thr and (body[z] >= read.STRONG * A[z] - EPS or body[z + 1] >= read.STRONG * A[z + 1] - EPS): out.add(z)
    for z in range(max(i0, 1), n - 3):
        if x[z - 1] <= Z + EPS and (x[z:z + 4] > Z + EPS).all(): out.add(z)
    return sorted(out)


def visits(d, T, sg, lo, hi, i0, bi):
    _o, h, l, c = d.arr["D"]; n = d.n_at("D", T)
    ix = [j for j in range(i0, n) if h[j] >= lo - Z - EPS and l[j] <= hi + Z + EPS]; G_ = []
    for k, j in enumerate(ix):
        if k and j - ix[k - 1] < 3: G_[-1][1] = j
        else: G_.append([j, j])
    side = lambda j: 1 if c[j] > hi + EPS else -1 if c[j] < lo - EPS else 0; out = []
    for a, b in G_:
        if a >= bi: break
        before = next((side(j) for j in range(a - 1, -1, -1) if side(j)), None); after = next((side(j) for j in range(b + 1, bi) if side(j)), None)
        if before == -sg and after == -sg and not any(side(j) == sg for j in range(a, b + 1)): out.append(a + int(np.argmax(h[a:b + 1]) if sg > 0 else np.argmin(l[a:b + 1])))
    return out


def restart(d, T, sg, lo, hi, K, bi):
    """決め50: 使う抜けより前の同じ向きの抜けの後に手前側で閉じた日足があれば、その次から数え直す。"""
    c = d.arr["D"][3][:d.n_at("D", T)]; near = [j for j in range(len(c)) if sg * (c[j] - (lo if sg > 0 else hi)) < -Z - EPS]
    back = [next((j for j in near if b <= j < bi), None) for b in K if b < bi]
    back = [j for j in back if j is not None]
    return max(back) + 1 if back else 0


def roles(d, T, sg):
    """-> 今も生きている、役割が変わった日足の帯の一覧 dict(lo, hi, first, stops, brk, ret)(足の番号)。"""
    if "D" not in d.X["atr"]: B.band(d, "D", T, sg, float(d.arr["M5"][3][d.n_at("M5", T) - 1]))
    o, h, l, c = d.arr["D"]; n = d.n_at("D", T); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); got = []
    for lo, hi, q in AP.zones(d, T, "D", 800)[0]:
        K = breaks(d, T, lo, hi, q + read.WING["D"] + 1, sg)
        if not K: continue
        bi = K[-1]
        if any(x > bi for x in breaks(d, T, lo, hi, bi + 1, -sg)): continue               # 抜け返された
        stops = visits(d, T, sg, lo, hi, max(q, restart(d, T, sg, lo, hi, K, bi)), bi)          # 決め50
        if len(stops) < 2: continue
        edge_far = lo if sg > 0 else hi; near = hi if sg > 0 else lo; kr = None
        for j in range(bi + 1, n):                                                        # 抜けた後、反対側から帯に触れて手前で閉じ返した足
            if (l[j] <= hi + Z + EPS if sg > 0 else h[j] >= lo - Z - EPS) and sg * (c[j] - near) > EPS and sg * (c[j - 1] - edge_far) >= -Z - EPS: kr = j
        if kr is None or any(sg * (c[j] - edge_far) < -Z - EPS for j in range(kr + 1, n)) or sg * (now - edge_far) < -Z - EPS: continue
        got.append(dict(lo=float(lo), hi=float(hi), first=q, stops=stops, brk=bi, ret=kr))
    return got


def reach_band(o, sg, lo, hi):
    wl, wh, _ = o["win"]
    if wl is None or sg * (o["close"] - (lo if sg > 0 else hi)) < -EPS: return False
    ext = wl if sg > 0 else wh
    return bool((wl <= hi + EPS and wh >= lo - EPS) or lo - o["tol"] - EPS <= ext <= hi + o["tol"] + EPS)


def words(d, x):
    day = lambda j: str(d.end["D"][j])[:10]
    return f"日足の帯 {x['lo']:.3f}〜{x['hi']:.3f}(最初の山谷の日足 {day(x['first'])}): {'・'.join(day(j) for j in x['stops'])} に {len(x['stops'])} 回止まり、{day(x['brk'])} の日足で抜け、{day(x['ret'])} に反対から支えた(UTC の足の終わり)"


if __name__ == "__main__":
    import time
    d = B.G.data(); p, got = B.load_pkl("roled.pkl")
    for r in B.main_rows():
        if r["id"] in got: continue
        if time.time() - B.T0 > float(sys.argv[2]): break
        got[r["id"]] = roles(d, B.TS(r), B.SG(r))
    B.save(p, got); print("roled", len(got), f"{time.time() - B.T0:.0f}秒")
    if len(got) < 2892: sys.exit()
    _p, R = B.load_pkl("row.pkl"); Y = B.rd("step_gb2_cols.csv.gz").set_index("id"); use = []; ch = []; ex = {}
    for r in B.main_rows():
        i = r["id"]; sg = B.SG(r); hit = [x for x in got[i] if reach_band(R[i], sg, x["lo"], x["hi"])]
        if r["組_合わせ"] == "主" and hit:
            use.append(i)
            if Y.at[i, "K09_新"] == "×": ch.append(i)
        if i in ("X1208", "X6145", "X6147", "X3713"): ex[i] = [(round(x["lo"], 3), round(x["hi"], 3), x in hit) for x in got[i]]
    print("主: 役割の日足の帯に届く", len(use), "K09 ×→○", len(ch), ch[:8]); print("例", ex)
