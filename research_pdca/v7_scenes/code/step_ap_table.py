"""実験。観測専用 / READY通知不可 / 売買未使用。手順AP: k36_v2 の直し4つを記録の列 k36_v3a・k36_v3b として足すだけ。行は減らさない。入る・見送るは決めない。勝ち負けは数えない。
下の決め方は全部 AI の仮の決め方:
帯=1時間足(直近240本)と4時間足(v3a=60本、v3b=180本)の山谷。山は実体の端〜高値、谷は安値〜実体の端。先端がその足の ATR の0.5倍以内の物をまとめる。幅は最低3pips。
止め(抜ける前)=ひげが帯(±3pips)に入り、終値が帯の元の側にある1時間足。前の該当足から3本以上離れたら別の1回。2回以上。
強い抜け=今の5分足の決まり、または1時間足の終値が帯の向こう(±3pipsの外)へ出て次の3本の終値も戻らない。新しい方を使う。
反対の役で止まった足=抜けた足より後の1時間足で、売りは高値が帯(±3pips)に入り終値が帯の下の端より下、前の足の終値が帯の上の端+3pips以下(買いは逆)。一番新しい物を「今の戻り」とする。
割れた=その足の後(足がまだ無い時は抜けの後)に帯の向こう側へ終値で出た1時間足がある、または今の値段が帯の向こう側。
答えは帯ごとで、行の答えは ○→まだ→割れた→× の順で一番良い物(今の値段が4時間足ATR1倍以内の帯だけ)。
python -B step_ap_table.py part 名前 i n / merge n"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


O = _load("v7stepapo", HERE / "code/step_ao_table.py")
G, S, read, np, pd, END, TAB, CACHE = O.G, O.S, O.read, O.np, O.pd, O.END, O.TAB, O.CACHE
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_ap")
Z, EPS = read.Z, 1e-9
LOOKS = (("v3a", 60), ("v3b", 180))
ANS = ("○", "まだ", "割れた", "×")
FIELDS = "tf lo hi stops brk_t brk_by stop_t stop_h stop_l stop_c bars_since dist_pips back_n".split()


def zones(d, T, tf, look):
    n = d.n_at(tf, T); o, h, l, c = d.arr[tf]; a = max(0, n - look); Tp, Lp = read.pivots(d, tf); P = []
    for q in Tp:
        if a <= q and q + read.WING[tf] <= n - 1: P.append((float(h[q]), float(max(o[q], c[q])), float(h[q]), q))
    for q in Lp:
        if a <= q and q + read.WING[tf] <= n - 1: P.append((float(l[q]), float(l[q]), float(min(o[q], c[q])), q))
    P.sort(); w = .5 * float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)]); G_ = []
    for tip, lo, hi, q in P:
        if G_ and tip - G_[-1][0] <= w + EPS:
            g = G_[-1]; g[1] = min(g[1], lo); g[2] = max(g[2], hi); g[3] = min(g[3], q)
        else: G_.append([tip, lo, hi, q])
    out = []
    for _tip, lo, hi, q in G_:
        if hi - lo < Z: m = (lo + hi) / 2; lo, hi = m - Z / 2, m + Z / 2
        out.append((lo, hi, q))
    return out, a


def study(d, T, tf, zone, a, sg):
    lo, hi, first = zone; o, h, l, c = d.arr["H1"]; n1 = d.n_at("H1", T); e1 = d.end["H1"]; now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    edge = hi if sg > 0 else lo; conf = d.end[tf][first + read.WING[tf]]
    n5 = d.n_at("M5", T); o5, _h, _l, c5 = d.arr["M5"]; a5 = d.X["atr"]["M5"]; a0 = max(d.n_at("M5", conf), 1); z5 = None
    if a0 < n5 - 1:                                                               # 今の5分足の決まり(step_ao と同じ)
        op, cl = sg * o5, sg * c5; thr = sg * edge + read.BREAK_ATR * a5[a0:n5 - 1]
        hit = np.flatnonzero((cl[a0:n5 - 1] >= thr) & (cl[a0:n5 - 1] > op[a0:n5 - 1]) & (cl[a0 + 1:n5] > cl[a0:n5 - 1]) & (cl[a0 - 1:n5 - 2] < thr))
        for z in hit[::-1]:
            z = a0 + int(z)
            if ((sg * (c5[z:z + 2] - o5[z:z + 2])) >= read.STRONG * a5[z:z + 2] - EPS).any(): z5 = z; break
    h0 = max(d.n_at("H1", conf), 1); zh = None
    if h0 < n1 - 3:                                                               # 1時間足の終値 + 次の3本
        b = sg * (c[h0 - 1:n1] - edge) > Z + EPS
        hit = np.flatnonzero(~b[:-4] & b[1:-3] & b[2:-2] & b[3:-1] & b[4:])
        if len(hit): zh = h0 + int(hit[-1])
    b5 = None if z5 is None else int(np.searchsorted(e1, d.end["M5"][z5], "left"))   # 抜けた5分足を含む1時間足
    bi, brk_t, by = None, None, ""
    if b5 is not None and (zh is None or b5 >= zh): bi, brk_t, by = b5, d.end["M5"][z5], "両方" if b5 == zh else "5分足"
    elif zh is not None: bi, brk_t, by = zh, e1[zh], "1時間足4本"
    i0 = max(1, int(np.searchsorted(e1, d.end[tf][a], "left"))); stop_end = n1 if bi is None else min(bi, n1)
    inb = lambda x: (x >= lo - Z - EPS) & (x <= hi + Z + EPS)
    q = (inb(l[i0:stop_end]) & (c[i0:stop_end] > hi + EPS)) if sg < 0 else (inb(h[i0:stop_end]) & (c[i0:stop_end] < lo - EPS))
    idx = np.flatnonzero(q) + i0
    stops = [int(x) for j, x in enumerate(idx) if j == 0 or x - idx[j - 1] >= 3]
    kr, back_n = None, 0
    if bi is not None and bi + 1 < n1:
        s = bi + 1
        if sg < 0: r = inb(h[s:n1]) & (c[s:n1] < lo - EPS) & (c[s - 1:n1 - 1] <= hi + Z + EPS)
        else: r = inb(l[s:n1]) & (c[s:n1] > hi + EPS) & (c[s - 1:n1 - 1] >= lo - Z - EPS)
        if r.any(): kr = s + int(np.flatnonzero(r)[-1])
        back = (c[s:n1] > hi + Z + EPS) if sg < 0 else (c[s:n1] < lo - Z - EPS)
        back_n = int(back.sum()); broke = bool(back[(0 if kr is None else kr + 1 - s):].any())
    else: broke = False
    wrong = (now > hi + Z + EPS) if sg < 0 else (now < lo - Z - EPS)
    ans = "×" if bi is None or len(stops) < 2 else "割れた" if broke or wrong else "○" if kr is not None else "まだ"
    return dict(tf=tf, lo=lo, hi=hi, ans=ans, stops=len(stops), stops_i=stops, brk_t=brk_t, brk_by=by, kr=kr, bars_since=None if kr is None else n1 - 1 - kr,
                dist_pips=100 * max(lo - now, now - hi, 0.0), back_n=back_n)


def read_row(d, T, sg, look4):
    n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1])
    near = 100 * read.atr_i(d, "H4", d.n_at("H4", T) - 1 - d.off.get("H4", 0)); L = []
    for tf, look in (("H4", look4), ("H1", read.LEVEL_LOOK["H1"])):
        Zs, a = zones(d, T, tf, look)
        for zn in Zs:
            if 100 * max(zn[0] - now, now - zn[1], 0.0) <= near + EPS: L.append(study(d, T, tf, zn, a, sg))
    L.sort(key=lambda s: (ANS.index(s["ans"]), s["dist_pips"], s["tf"] != "H4", s["lo"]))
    return (L[0]["ans"] if L else "×"), (L[0] if L and L[0]["ans"] != "×" else None), L


def cols(d, T, sg):
    out = {}
    for key, look4 in LOOKS:
        ans, s, L = read_row(d, T, sg, look4)
        out[f"k36_{key}"] = ans; out[f"k36{key}_bands_near"] = len(L)
        for a, tag in zip(ANS[:3], ("ok", "mada", "wareta")): out[f"k36{key}_bands_{tag}"] = sum(x["ans"] == a for x in L)
        for f in FIELDS: out[f"k36{key}_{f}"] = ""
        if s is None: continue
        v = dict(tf=s["tf"], lo=round(s["lo"], 3), hi=round(s["hi"], 3), stops=s["stops"], brk_t=str(s["brk_t"])[:16], brk_by=s["brk_by"], back_n=s["back_n"], dist_pips=round(s["dist_pips"], 1))
        if s["kr"] is not None:
            k = s["kr"]; _o, h, l, c = d.arr["H1"]
            v.update(stop_t=str(d.end["H1"][k])[:16], stop_h=round(float(h[k]), 3), stop_l=round(float(l[k]), 3), stop_c=round(float(c[k]), 3), bars_since=s["bars_since"])
        for f, x in v.items(): out[f"k36{key}_{f}"] = x
    return out


def source_table(name):
    return G.read_tab(TAB / ("step_ao_131.csv" if name == "131" else f"step_ao_{name}.csv.gz"))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        A = source_table(name); assert A.time_utc.max() < END; rows = []
        for k, r in enumerate(list(A.itertuples())[i::n]):
            T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; o = cols(d, T, sg); rows.append(dict(id=r.id, **o))
            if k % 150 == 0: assert cols(O.cut(d, T), T, sg) == o, ("先の足を使っている", r.id)
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    else:
        n = int(sys.argv[2]); counts = []
        for name, label in O.NAMES:
            A = source_table(name)
            V = pd.DataFrame([r for i in range(n) for r in pickle.loads((WORK / f"{name}_{i}.pkl").read_bytes())]).set_index("id").loc[list(A.id)].reset_index(drop=True)
            R = pd.concat([A, V], axis=1); assert R[A.columns].equals(A) and len(R) == len(A)
            head = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AP: 手順AO の列は全部そのまま。足した列 k36_v3a(4時間足60本)・k36_v3b(180本) は AI の仮の決め方(記録だけ。勝ち負けは計算していない)。\n"
                    "# 答え: ○=今の戻りの1時間足で反対の役に止められ、その後割れていない / まだ / 割れた / ×。決め方は code/step_ap_table.py の一番上。時刻は UTC(足の終わり)。\n")
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + head + R.to_csv(index=False)
            if name == "131": (TAB / "step_ap_131.csv").write_text(text)
            else: (TAB / f"step_ap_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            waves = lambda q: len(q[q.k31_leg_from_t != ""].drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"]))
            add = lambda col, item, q: counts.append(dict(source=label, column=col, item=item, rows=len(q), waves=waves(q)))
            for key, _ in LOOKS:
                col = f"k36_{key}"; h = R[R.k31_h == "○"]
                for a in ANS: add(col, a, R[R[col] == a])
                add(col, "h○の行", h)
                for a in ANS: add(col, f"h○ の中の {a}", h[h[col] == a])
                for a in ("○", "まだ", "×"):
                    for b in ANS: add(col, f"k36_v2_z50 {a} → {b}", R[(R.k36_v2_z50 == a) & (R[col] == b)])
        C = pd.DataFrame(counts); C.to_csv(TAB / "step_ap_counts.csv", index=False); print(C.to_string(index=False))
