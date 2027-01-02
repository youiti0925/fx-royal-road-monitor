"""実験。観測専用 / 売買未使用。手順GB2の照らし(作った係とは別の書き方)。K09・K40 を文だけから計算する。勝ち負けは読まない。
python -B step_gb2_blind_a.py run 出力.csv / cut 出力.csv(後の足を消した20行で同じか)
文に無い所(この書き方の仮):役割の帯=山谷±0.25ATR(その足)。力強く抜けた=帯の外へ0.3ATR以上・向きの色・次の終値がさらに先・抜けた足か次の足の実体がATR以上。
戻りの先=戻りの始まり(無い三角は抜けの始まり)から入るまでの5分足の一番先。日足ATR=直近14本のTRの平均。反転の足=5分と15分。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("blind_a_ba", HERE / "code/step_ba_table.py")
A = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(A)
read, np, pd = A.read, A.np, A.pd
PIP, EPS = .01, 1e-9
OK, NG = "○", "×"
LAST = set("X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split())
LOOK = dict(H4=600, D=800)
W = 5
TF_J = dict(H4="4時間足", D="日足")


def atr_of(d, tf, T):
    n = d.n_at(tf, T)
    if tf == "D":
        _, h, l, c = d.arr["D"]
        pc = c[n - 15:n - 1]
        return float(np.mean(np.maximum(h[n - 14:n], pc) - np.minimum(l[n - 14:n], pc)))
    return float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)])


def swings(x):
    """左5本より高く、右5本以上の高さ(山)。谷は -l を渡す。"""
    s = pd.Series(x)
    left = s.rolling(W).max().shift(1).values; right = s[::-1].rolling(W).max().shift(1).values[::-1]
    return np.flatnonzero((x > left) & (x >= right))


def frame(d, tf, T, sg):
    """閉じた足だけ。売りは値段を裏返して、いつも「買い」の形にする。"""
    n = d.n_at(tf, T); a = max(0, n - LOOK[tf] - 20)
    o, h, l, c = (v[a:n] for v in d.arr[tf])
    if sg < 0: o, h, l, c = -o, -l, -h, -c
    return o, h, l, c


def plain_lines(d, tf, T, sg, E):
    """まだ終値で越えられていない山谷(裏返した値段で返す)。入る値段が入る向きの側。"""
    o, h, l, c = frame(d, tf, T, sg); n = len(c); lo_i = max(0, n - LOOK[tf]); out = []
    for x, past in ((h, 1), (-l, -1)):                       # 山は上へ、谷は下へ越える
        for j in swings(x):
            if j < lo_i or j + W > n - 1: continue
            lv = float(h[j] if past > 0 else l[j])
            after = c[j + 1:]
            if np.any(past * (after - lv) >= PIP - EPS): continue
            if E - lv >= -EPS: out.append(lv)
    return out


def role_bands(d, tf, T, sg, E):
    """天井に2度以上止まる -> 力強く上へ抜けた -> その後終値で帯の下へ戻っていない(床)。"""
    o, h, l, c = frame(d, tf, T, sg); n = len(c); lo_i = max(0, n - LOOK[tf]); atr = atr_of(d, tf, T); half = .25 * atr; out = []
    for j in swings(h):
        if j < lo_i or j + W > n - 1: continue
        lv = float(h[j]); lo, hi = lv - half, lv + half
        if E < lo - EPS: continue
        stops, inside, brk = 0, False, None
        for i in range(max(lo_i, 1), n - 1):
            if not inside:
                if not (c[i - 1] < lo and h[i] >= lo): continue          # 下から来た足だけ
                inside = True
            if c[i] < lo: stops += 1; inside = False
            elif c[i] > hi:
                inside = False
                strong = (c[i] >= lv + .3 * atr and c[i] > o[i] and c[i + 1] > c[i] and max(c[i] - o[i], abs(c[i + 1] - o[i + 1])) >= atr)
                if strong and stops >= 2: brk = i; break
        # 帯の上に出た後は、下から来る足(前の終値が帯の下)まで数えない
        if brk is None or np.any(c[brk + 1:] < lo - EPS): continue
        out.append((lo, hi))
    return out


def pull_band(d, tf, T, sg):
    """K31 の帯の部品:波(wave_big)・始点の取り直し・終値で78.6%超の失効・足1本より短い波は使わない。-> (lo, hi) 裏返した値段。"""
    w = read.wave_big(d, tf, T)
    if not w.get("ok") or w["dir"] != sg: return None
    F = sg * w["end_px"]; start = sg * w["start_px"]
    n5 = d.n_at("M5", T); _, h5, l5, c5 = (v for v in d.arr["M5"])
    e5 = d.end["M5"]
    hi5, lo5 = (h5, l5) if sg > 0 else (-l5, -h5)
    Ft = np.datetime64(w["end_t"], "ns"); St = np.datetime64(w["start_t"], "ns")
    a = int(np.searchsorted(e5, St, "right")); z = int(np.searchsorted(e5, Ft, "left"))
    one = bool(w["one_bar"])
    if z > a:
        over = np.flatnonzero(hi5[a:z] > F + 3 * PIP + EPS)
        if len(over):
            k = a + int(over[-1]) + 1
            if k > z: return None
            m = k + int(np.argmin(lo5[k:z + 1])); start = float(lo5[m])
            one = d.n_at(tf, e5[m] - np.timedelta64(1, "m")) == d.n_at(tf, Ft - np.timedelta64(1, "m"))
    size = F - start
    if size <= 0 or one: return None
    n = d.n_at(tf, T); cl = sg * d.arr[tf][3][:n]
    i = int(np.searchsorted(d.end[tf][:n], Ft, "left"))                  # 端を含む足から(その終値は端の後)
    if np.any(cl[i:n] < F - .786 * size - EPS): return None
    return F - .618 * size, F - .5 * size


def reversal(d, tf, i):
    """i 番目の足(裏返していない値段)の反転の足の名前を向き別に返す。-> {1: [...], -1: [...]}"""
    o, h, l, c = d.arr[tf]; atr = float(d.X["atr"][tf][i])
    op, hp, lp, cp = o[i - 1], h[i - 1], l[i - 1], c[i - 1]
    o_, h_, l_, c_ = o[i], h[i], l[i], c[i]
    body = abs(c_ - o_); uw = h_ - max(o_, c_); dw = min(o_, c_) - l_; col = 1 if c_ > o_ + EPS else -1 if c_ < o_ - EPS else 0
    out = {1: [], -1: []}
    for sg, wick, other in ((1, dw, uw), (-1, uw, dw)):
        if wick >= .5 * atr - EPS and wick >= 2 * body - EPS and wick >= 2 * other - EPS: out[sg].append("ピンバー")
        elif wick > body + EPS and wick >= .5 * atr - EPS: out[sg].append("長いひげ")
    if col:
        pcol = 1 if cp > op else -1 if cp < op else 0
        if pcol == -col and max(o_, c_) >= max(op, cp) - EPS and min(o_, c_) <= min(op, cp) + EPS and body >= .5 * atr - EPS: out[col].append("包み足")
        if h_ <= max(op, cp) + EPS and l_ >= min(op, cp) - EPS: out[col].append("はらみ足")
        if body >= 2 * atr - EPS: out[col].append("大陽線" if col > 0 else "大陰線")
    return out


def one(d, r):
    T = np.datetime64(r["T"], "ns"); sg = 1 if r["side"] == "買い" else -1; E = sg * r["E"]
    ps = np.datetime64(r["ps"], "ns")
    e5 = d.end["M5"]; a = int(np.searchsorted(e5, ps, "left")); b = d.n_at("M5", T)
    _, h5, l5, _c = d.arr["M5"]
    hi5, lo5 = (h5, l5) if sg > 0 else (-l5, -h5)
    a = min(a, b - 1)
    x = a + int(np.argmin(lo5[a:b])); ext = float(lo5[x])
    tol = .25 * atr_of(d, "H4", T)
    got, zones = {}, []                                # zones: (名前, lo, hi, 支える側の下限)
    for tf in ("H4", "D"):
        nm = TF_J[tf] + "の線"
        for lv in plain_lines(d, tf, T, sg, E):
            straddle = bool(np.any((lo5[x:b] <= lv + EPS) & (hi5[x:b] >= lv - EPS)))
            if straddle or abs(ext - lv) <= tol + EPS: got.setdefault(nm, []).append(round(sg * lv, 3))
            zones.append((nm, lv - 3 * PIP, lv + 3 * PIP, lv))
        nm = TF_J[tf] + "の役割の帯"
        for lo, hi in role_bands(d, tf, T, sg, E):
            if ext <= hi + tol + EPS: got.setdefault(nm, []).append((round(sg * lo, 3), round(sg * hi, 3)))
            zones.append((nm, lo - 3 * PIP, hi + 3 * PIP, lo - 3 * PIP))
        nm = TF_J[tf] + "の戻りの帯"
        z = pull_band(d, tf, T, sg)
        if z:
            lo, hi = z
            if ext <= hi + tol + EPS and E >= lo - tol - EPS: got.setdefault(nm, []).append((round(sg * lo, 3), round(sg * hi, 3)))
            zones.append((nm, lo - 3 * PIP, hi + 3 * PIP, lo - 3 * PIP))
    hit = None
    for tf in ("M15", "M5"):
        e = d.end[tf]; i0 = int(np.searchsorted(e, ps, "left")); i1 = d.n_at(tf, T)
        o, h, l, c = d.arr[tf]
        for i in range(i1 - 1, i0 - 1, -1):                # 新しい足から
            names = reversal(d, tf, i)[sg]
            if not names: continue
            hh, ll, cc = (h[i], l[i], c[i]) if sg > 0 else (-l[i], -h[i], -c[i])
            zs = [z for z in zones if ll <= z[2] + EPS and hh >= z[1] - EPS and cc >= z[3] - EPS]
            if zs:
                q = (e[i], tf, names, zs[0])
                if hit is None or q[0] > hit[0]: hit = q
                break
    z = None if hit is None else hit[3]
    return dict(id=r["id"], K09=OK if got else NG, K09_種類="、".join(got), K09_値=";".join(f"{k}:{v[:3]}" for k, v in got.items()),
                K40=OK if hit else NG, K40_足の時刻="" if hit is None else str(hit[0])[:16], K40_分足="" if hit is None else hit[1],
                K40_足の種類="" if hit is None else "・".join(hit[2]), K40_帯="" if z is None else z[0],
                K40_帯_下="" if z is None else round(min(sg * z[1], sg * z[2]), 3), K40_帯_上="" if z is None else round(max(sg * z[1], sg * z[2]), 3),
                戻りの先=round(sg * ext, 3), ps=str(ps)[:16], ps_src=r["src"])


def rows():
    m = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#")
    f = pd.read_csv(TAB / "step_fr6_cols.csv.gz", comment="#", usecols=["id", "戻りの始まり", "抜けの始まり"]).set_index("id")
    out = []
    for r in m.itertuples():
        if r.id.replace("_cf", "") in LAST: continue
        ps, src = f.at[r.id, "戻りの始まり"], "戻りの始まり"
        if pd.isna(ps): ps, src = f.at[r.id, "抜けの始まり"], "抜けの始まり"
        out.append(dict(id=r.id, T=r.入る時刻_utc, side=r.向き, E=float(r.入る値段), ps=ps, src=src))
    return out


if __name__ == "__main__":
    cmd, path = sys.argv[1], sys.argv[2]
    m1, c, d = A.load()
    assert str(m1.t.max()) < "2024-02-01"
    R = rows()
    if cmd == "run":
        out = []
        for k, r in enumerate(R):
            out.append(one(d, r))
            if k % 200 == 0: print(k, len(R), flush=True)
        pd.DataFrame(out).to_csv(path, index=False); print("done", len(out))
    else:
        rng = np.random.RandomState(20); bad = []
        for k in rng.choice(len(R), 20, replace=False):
            r = R[k]; T = pd.Timestamp(r["T"])
            m2 = m1[m1.t < T].reset_index(drop=True); c2 = read.v5.C(m2, T)
            full, cut = one(d, r), one(read.prep(c2), r)
            diff = [q for q in full if str(full[q]) != str(cut[q])]
            print(r["id"], diff, [(full[q], cut[q]) for q in diff][:3], flush=True)
            if diff: bad.append(r["id"])
        print("後の足を消した20行 違う行", len(bad), bad)
