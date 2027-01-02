"""実験。観測専用 / READY通知不可 / 売買未使用。手順AO: K36 の線の見つけ方を変えた記録の列 k36_v2 を足すだけ。K31・K36・K29 の○×と items.py・read.py は変えない。勝ち負けは数えない。
下の決め方は AI の仮の決め方: 帯は足ごと(H1 は直近240本、H4 は直近60本の山と谷。K36 の今の範囲のまま)に、安い方から順に、帯の幅がその足の ATR の 0.25倍/0.5倍を超えない所までまとめる。
止め・抜け・反応の決まりは今の K36 と同じで、線の代わりに帯の端を使う(±3pips は同じ)。強い抜けは帯の一番早い山谷が確定した後の5分足から探す。
python -B step_ao_table.py part 名前 i n / merge"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


G = _load("v7stepaog", HERE / "code/step_ag_table.py")
S, read, np, pd, END, TAB = G.S, G.read, G.np, G.pd, G.END, G.TAB
v5 = read.v5
CACHE = "/tmp/claude-0/s/297670254253/scratchpad/stepl"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/stepl/ao")
EPS, Z = 1e-9, read.Z
WIDTH = (("z25", .25), ("z50", .5))
NAMES = (("halfyear", "半年分"), ("2y_extra", "追加2年分"), ("131", "131回(直す前のプログラムが見つけた場面)"))
FIELDS = "tf lo hi stops brk_t react_t cross_all cross_after dist_pips dist_atr later_opp closed_back".split()


def touches(o, h, l, c, atr, lo, hi, a, z):
    """v5.touch_events の帯版(lo==hi なら同じ)。-> [(触れた足, 側, 止まり終えた足)]"""
    got, k, lz, hz = [], max(a, 1), lo - Z, hi + Z
    while k < z:
        s = 1 if c[k - 1] > hz else -1 if c[k - 1] < lz else 0
        if s == 0 or not (l[k] <= hz + EPS and h[k] >= lz - EPS):
            k += 1; continue
        near, far = (hi, lo) if s > 0 else (lo, hi); end = None
        for j in range(k, min(z, k + v5.TOUCH_N)):
            if s * (c[j] - near) >= v5.TOUCH_OUT * atr[j] - EPS and s * (c[j] - near) > Z:
                got.append((k, s, j)); end = j; break
            if -s * (c[j] - far) > Z: end = j; break
        k = (end + 1) if end is not None else min(z, k + v5.TOUCH_N)
    return got


def zones(d, T, tf, mult):
    """-> (帯の一覧 [(安い端, 高い端, 一番早い山谷の番号)], 足の束)"""
    off = d.off.get(tf, 0); n = d.n_at(tf, T); o, h, l, c = (x[off:n] for x in d.arr[tf]); atr = d.X["atr"][tf][:n - off]; m = len(c)
    a = max(0, m - read.LEVEL_LOOK[tf]); Tp, Lp = read.pivots(d, tf); P = []
    for S_, px in ((Tp, h), (Lp, l)):
        P += [(float(px[q - off]), q - off) for q in S_ if a <= q - off and q - off + read.WING[tf] <= m - 1]
    P.sort(); out = []; w = mult * float(atr[-1])
    for p, i in P:
        if out and p - out[-1][0] <= w + EPS: out[-1][1] = p; out[-1][2] = min(out[-1][2], i)
        else: out.append([p, p, i])
    return out, (o, h, l, c, atr, off, a, m)


def study(d, T, tf, zone, bars, sg):
    """帯1本を、入る向き sg の K36 の段で読む。"""
    lo, hi, first = zone; o, h, l, c, atr, off, a, m = bars; n5 = d.n_at("M5", T); o5, _h, _l, c5 = d.arr["M5"]; a5 = d.X["atr"]["M5"]
    edge = lambda up: hi if up > 0 else lo
    a0 = max(d.n_at("M5", d.end[tf][off + first + read.WING[tf]]), 1)
    def brk(up):
        if a0 >= n5 - 1: return None
        op, cl = up * o5, up * c5; thr = up * edge(up) + read.BREAK_ATR * a5[a0:n5 - 1]
        hit = np.flatnonzero((cl[a0:n5 - 1] >= thr) & (cl[a0:n5 - 1] > op[a0:n5 - 1]) & (cl[a0 + 1:n5] > cl[a0:n5 - 1]) & (cl[a0 - 1:n5 - 2] < thr))
        for z in hit[::-1]:
            z = a0 + int(z)
            if ((up * (c5[z:z + 2] - o5[z:z + 2])) >= read.STRONG * a5[z:z + 2] - EPS).any(): return z
        return None
    got = touches(o, h, l, c, atr, lo, hi, a, m); z = brk(sg)
    side = np.where(c > hi + Z, 1, np.where(c < lo - Z, -1, 0))
    cross = lambda x: int((np.diff(x[x != 0]) != 0).sum())
    out = dict(tf=tf, lo=lo, hi=hi, z=z, mz=None, stops_i=[k for k, s, _ in got if s == -sg], react_i=None, cross_all=cross(side[a:]), cross_after=None, later_opp=False, closed_back=False)
    if z is None: return out
    mz = d.n_at(tf, d.end["M5"][z - 1]) - off                                   # 抜けた5分足を含む足
    zz = brk(-sg); far = edge(sg)
    react = [j for k, s, j in touches(o, h, l, c, atr, lo, hi, mz + 1, m) if s == sg and k >= mz + 1]
    out.update(mz=mz, stops_i=[k for k, s, _ in got if k < mz and s == -sg], react_i=react[0] if react else None, cross_after=cross(side[mz:]),
               later_opp=zz is not None and zz > z, closed_back=bool((sg * c5[z:n5] < sg * far - read.BROKE_BACK - EPS).any()))
    return out


def read_row(d, T, sg, mult, near=None):
    """-> (答え, 選んだ帯 or None, 4時間足ATRの1倍以内の帯を全部読んだ物(近い順))"""
    n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1])
    if near is None:
        off = d.off.get("H4", 0); near = 100 * read.atr_i(d, "H4", d.n_at("H4", T) - 1 - off)
    L = []
    for tf in ("H4", "H1"):
        Zs, bars = zones(d, T, tf, mult)
        for q in Zs:
            dist = 100 * max(q[0] - now, now - q[1], 0.0)
            if dist <= near + EPS:
                s = study(d, T, tf, q, bars, sg); s.update(dist_pips=dist, dist_atr=dist / near); L.append(s)
    L.sort(key=lambda s: (s["dist_pips"], s["tf"] != "H4", s["lo"]))
    for s in L: s["ans"] = ("○" if s["react_i"] is not None else "まだ") if s["z"] is not None and len(s["stops_i"]) >= 2 else "×"
    best = next((s for s in L if s["ans"] == "○"), None) or next((s for s in L if s["ans"] == "まだ"), None)
    return ("×" if best is None else best["ans"]), best, L


def cols(d, T, sg):
    o = {}
    for key, mult in WIDTH:
        ans, b, L = read_row(d, T, sg, mult)
        o[f"k36_v2_{key}"] = ans; o[f"k36v2_{key}_bands_near"] = len(L); o[f"k36v2_{key}_bands_pass"] = sum(s["ans"] != "×" for s in L)
        for f in FIELDS:
            name = f"k36_{f}_{key}" if f.startswith("cross") else f"k36v2_{key}_{f}"
            o[name] = ""
            if b is None: continue
            off = d.off.get(b["tf"], 0)
            o[name] = dict(tf=b["tf"], lo=round(b["lo"], 3), hi=round(b["hi"], 3), stops=len(b["stops_i"]), brk_t=str(d.end["M5"][b["z"]])[:16],
                           react_t="" if b["react_i"] is None else str(d.end[b["tf"]][off + b["react_i"]])[:16], cross_all=b["cross_all"], cross_after=b["cross_after"],
                           dist_pips=round(b["dist_pips"], 1), dist_atr=round(b["dist_atr"], 2), later_opp=G.yn(b["later_opp"]), closed_back=G.yn(b["closed_back"]))[f]
    return o


def source_table(name):
    return G.read_tab(TAB / ("step_am_131.csv" if name == "131" else f"step_am_{name}.csv.gz"))


def cut(d, T):
    """先の足を見ていない事の確かめ用: T までの足だけの写し。"""
    arr = {t: tuple(v[:d.n_at(t, T)] for v in d.arr[t]) for t in ("H4", "H1", "M5")}; end = {t: d.end[t][:d.n_at(t, T)] for t in arr}
    atr = {t: d.X["atr"][t][:len(arr[t][0]) - d.off.get(t, 0)] for t in arr}
    x = read.D(arr, end, atr); x.off = d.off; return x


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        A = source_table(name); assert A.time_utc.max() < END; rows = []
        for k, r in enumerate(list(A.itertuples())[i::n]):
            T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; o = cols(d, T, sg); rows.append(dict(id=r.id, **o))
            if k % 150 == 0:
                assert cols(cut(d, T), T, sg) == o, ("先の足を使っている", r.id)
                Zs, b = zones(d, T, "H1", .5)                                  # 幅ゼロの帯は本体の数え方と同じになる事
                for q in Zs[:5]:
                    want = v5.touch_events(*b[:5], q[0], b[6], b[7])[0]
                    assert [(x, s) for x, s, _ in touches(*b[:5], q[0], q[0], b[6], b[7])] == want
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    else:
        n = int(sys.argv[2]); counts = []
        for name, label in NAMES:
            A = source_table(name)
            V = pd.DataFrame([r for i in range(n) for r in pickle.loads((WORK / f"{name}_{i}.pkl").read_bytes())]).set_index("id").loc[list(A.id)].reset_index(drop=True)
            B = pd.DataFrame(dict(k31_beyond_pips=A.k31_dist_pips, k31_beyond_atr=A.k31_dist_over_h4atr))
            R = pd.concat([A, B, V], axis=1); assert R[A.columns].equals(A) and len(R) == len(A)
            head = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AO: 手順AM の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。勝ち負けは計算していない)。\n"
                    "# k31_beyond_pips/atr=今の終値が帯からはみ出した幅(帯の中は0。どちら側かは k31_side)。\n"
                    "# k36_v2_z25/z50=1時間足・4時間足の山谷をまとめた帯(幅はその足のATRの0.25/0.5倍以内)で、反対側から2回止め→強い抜け→今の値段が4時間足ATR1倍以内。反対の役の反応があれば○、無ければまだ。\n"
                    "# 抜けの回数(k36_cross_all/after)・later_opp(後で逆向きに強く抜けた)・closed_back(抜けた後に終値で戻した)は記録だけで、×の理由にしない。\n")
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + head + R.to_csv(index=False)
            if name == "131": (TAB / "step_ao_131.csv").write_text(text)
            else: (TAB / f"step_ao_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            waves = lambda q: len(q[q.k31_leg_from_t != ""].drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"]))
            add = lambda col, item, q: counts.append(dict(source=label, column=col, item=item, rows=len(q), waves=waves(q)))
            for key, _ in WIDTH:
                col = f"k36_v2_{key}"
                for a in ("○", "まだ", "×"): add(col, a, R[R[col] == a])
                h = R[R.k31_h == "○"]; hv = h[h[col] != "×"]
                add(col, "h○の行", h); add(col, "h○ かつ v2が○かまだ", hv); add(col, "h○ かつ v2が○", h[h[col] == "○"]); add(col, "h○ かつ v2が○かまだ かつ k29_pattern○", hv[hv.k29_pattern == "○"])
                o_ = R[R[col] == "○"]; add(col, "○のうち later_opp も closed_back も無い", o_[(o_[f"k36v2_{key}_later_opp"] == "×") & (o_[f"k36v2_{key}_closed_back"] == "×")]); add(col, "○のうち later_opp○", o_[o_[f"k36v2_{key}_later_opp"] == "○"]); add(col, "○のうち closed_back○", o_[o_[f"k36v2_{key}_closed_back"] == "○"])
        C = pd.DataFrame(counts); C.to_csv(TAB / "step_ao_counts.csv", index=False); print(C.to_string(index=False))
