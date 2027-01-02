"""実験。観測専用 / READY通知不可 / 売買未使用。手順AQ: k36_v3a の帯ごと・行ごとに記録の列を足すだけ。v3a の答えは変えない。行は減らさない。入る・見送るは決めない。勝ち負けは数えない。
数字と決め方は全部 AI の仮の決め方(見た絵に合わせて変えていない):
hold_from_near=止まった1時間足の1本前の終値が帯の手前側(買いは帯の上、売りは帯の下。帯の端そのもの)。hold_reject=止まった足の終値がその足の高安の手前側半分。
cross_after=強い抜けの足から今まで、1時間足の終値が帯の上と下を行き来した回数(帯の中の終値は数えない)。cross_before=抜けの足の前120本の同じ回数。
brk_h1_only=強い抜けを「1時間足の終値が帯の向こうへ出て(前の終値は出ていない)、4本以内の終値が帯の端から1時間足ATR1倍以上」だけで見た時の答え(新しい物)。
band_w_atr=帯の幅÷今の4時間足ATR。hold_age_h1=止まった足の後の1時間足の本数。
one_stop_band=抜ける前の止めが2回以上の帯は v3a のまま、1回だけの帯は brk_h1_only の抜けがあれば帯にする、とした時の答え。
k36_v4=v3a が○の帯の中に hold_from_near○・hold_reject○・cross_after≦1・band_w_atr≦1.0・hold_age_h1≦24 が全部そろう帯があれば○、無ければ「ゆるい○」。v3a が○でない行は v3a のまま。
k36_v4_chosen=同じ条件を v3a が選んだ帯だけに当てた物。k36_v4_add=(v3aがまだ かつ brk_h1_only が○)か(v3aが× かつ one_stop_band が○)なら○(v4 には混ぜない)。
k36v4_* の帯の値は代表の帯: k36_v4 が○ならそろった帯、それ以外は v3a が選んだ帯(×の行は空)。
python -B step_aq_table.py part 名前 i n / merge n"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


A = _load("v7stepaqa", HERE / "code/step_ap_table.py")
O, G, S, read, np, pd, END, TAB, CACHE, Z, EPS, ANS = A.O, A.G, A.S, A.read, A.np, A.pd, A.END, A.TAB, A.CACHE, A.Z, A.EPS, A.ANS
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_aq")
ZF = "hold_from_near hold_reject cross_after cross_before band_w_atr hold_age_h1".split()
yn = G.yn


def atr_h1(d):
    """1時間足の全部の足の ATR。M5 の始まる前の足は 14本の平均(助走だけ)。"""
    def f():
        _o, h, l, c = d.arr["H1"]; off = d.off["H1"]; pc = np.r_[c[0], c[:-1]]
        tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); a = np.array(pd.Series(tr).rolling(14, min_periods=14).mean())
        a[off:off + len(d.X["atr"]["H1"])] = d.X["atr"]["H1"][:len(a) - off]
        return a
    return d.m(("aq_atr",), f)


def brk_h1(d, T, tf, zone, sg):
    lo, hi, first = zone; c = d.arr["H1"][3]; n1 = d.n_at("H1", T); edge = hi if sg > 0 else lo
    h0 = max(d.n_at("H1", d.end[tf][first + read.WING[tf]]), 1)
    if h0 >= n1: return None
    x = sg * (c[h0 - 1:n1] - edge); beyond = x > Z + EPS; atr = atr_h1(d)[h0 - 1:n1]
    for i in np.flatnonzero(beyond[1:] & ~beyond[:-1])[::-1] + 1:
        if (x[i:i + 4] >= atr[i:i + 4] - EPS).any(): return h0 - 1 + int(i)
    return None


def answer(d, T, tf, lo, hi, a, sg, bi, need):
    """抜けの足 bi を決めた時の答え(止め・反応・割れたの決まりは step_ap.study と同じ)。"""
    _o, h, l, c = d.arr["H1"]; n1 = d.n_at("H1", T); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
    i0 = max(1, int(np.searchsorted(d.end["H1"], d.end[tf][a], "left"))); stop_end = n1 if bi is None else min(bi, n1)
    inb = lambda x: (x >= lo - Z - EPS) & (x <= hi + Z + EPS)
    q = (inb(l[i0:stop_end]) & (c[i0:stop_end] > hi + EPS)) if sg < 0 else (inb(h[i0:stop_end]) & (c[i0:stop_end] < lo - EPS))
    idx = np.flatnonzero(q) + i0; stops = sum(1 for j, x in enumerate(idx) if j == 0 or x - idx[j - 1] >= 3)
    kr, broke = None, False
    if bi is not None and bi + 1 < n1:
        s = bi + 1
        if sg < 0: r = inb(h[s:n1]) & (c[s:n1] < lo - EPS) & (c[s - 1:n1 - 1] <= hi + Z + EPS)
        else: r = inb(l[s:n1]) & (c[s:n1] > hi + EPS) & (c[s - 1:n1 - 1] >= lo - Z - EPS)
        if r.any(): kr = s + int(np.flatnonzero(r)[-1])
        back = (c[s:n1] > hi + Z + EPS) if sg < 0 else (c[s:n1] < lo - Z - EPS)
        broke = bool(back[(0 if kr is None else kr + 1 - s):].any())
    wrong = (now > hi + Z + EPS) if sg < 0 else (now < lo - Z - EPS)
    ans = "×" if bi is None or stops < need else "割れた" if broke or wrong else "○" if kr is not None else "まだ"
    return ans, stops, kr


def zone_cols(d, T, sg, s, atr4):
    """帯1本の足す列。"""
    _o, h, l, c = d.arr["H1"]; n1 = d.n_at("H1", T); lo, hi = s["lo"], s["hi"]; k = s["kr"]
    out = dict.fromkeys(ZF, ""); out["band_w_atr"] = round((hi - lo) * 100 / atr4, 2)
    if k is not None:
        out["hold_from_near"] = yn(c[k - 1] > hi + EPS if sg > 0 else c[k - 1] < lo - EPS)
        mid = (h[k] + l[k]) / 2; out["hold_reject"] = yn(c[k] >= mid - EPS if sg > 0 else c[k] <= mid + EPS)
        out["hold_age_h1"] = n1 - 1 - k
    if s["brk_t"] is not None:
        bi = int(np.searchsorted(d.end["H1"], s["brk_t"], "left"))
        def cross(x):
            side = np.where(x > hi + EPS, 1, np.where(x < lo - EPS, -1, 0)); side = side[side != 0]
            return int((np.diff(side) != 0).sum())
        out["cross_after"] = cross(c[bi:n1]); out["cross_before"] = cross(c[max(0, bi - 120):min(bi, n1)])
    return out


def passes(s, z):
    return s["ans"] == "○" and z["hold_from_near"] == "○" and z["hold_reject"] == "○" and z["cross_after"] <= 1 and z["band_w_atr"] <= 1.0 and z["hold_age_h1"] <= 24


def read_all(d, T, sg):
    """v3a の帯を全部読み、足す列を付ける。-> (行の列, v3a の帯の一覧(順は v3a と同じ))"""
    n5 = d.n_at("M5", T); now = float(d.arr["M5"][3][n5 - 1])
    atr4 = 100 * read.atr_i(d, "H4", d.n_at("H4", T) - 1 - d.off.get("H4", 0)); L = []
    for tf, look in (("H4", 60), ("H1", read.LEVEL_LOOK["H1"])):
        Zs, a = A.zones(d, T, tf, look)
        for zn in Zs:
            if 100 * max(zn[0] - now, now - zn[1], 0.0) > atr4 + EPS: continue
            s = A.study(d, T, tf, zn, a, sg)
            bi = None if s["brk_t"] is None else int(np.searchsorted(d.end["H1"], s["brk_t"], "left"))
            assert answer(d, T, tf, s["lo"], s["hi"], a, sg, bi, 2) == (s["ans"], s["stops"], s["kr"])
            bh = brk_h1(d, T, tf, zn, sg)
            s["h1_t"] = None if bh is None else d.end["H1"][bh]
            s["h1_ans"] = answer(d, T, tf, s["lo"], s["hi"], a, sg, bh, 2)[0]
            one = answer(d, T, tf, s["lo"], s["hi"], a, sg, bh, 1)
            s["g_ans"] = one[0] if one[1] == 1 and s["stops"] < 2 else s["ans"]
            s["z"] = zone_cols(d, T, sg, s, atr4); s["pass4"] = passes(s, s["z"]); L.append(s)
    L.sort(key=lambda s: (ANS.index(s["ans"]), s["dist_pips"], s["tf"] != "H4", s["lo"]))
    best = lambda key: min((s[key] for s in L), key=ANS.index, default="×")
    v3 = L[0]["ans"] if L else "×"; chosen = L[0] if L and v3 != "×" else None
    ok = next((s for s in L if s["pass4"]), None); rep = ok or chosen
    h1, g = best("h1_ans"), best("g_ans")
    out = dict(k36_v4="○" if ok else "ゆるい○" if v3 == "○" else v3, k36_v4_chosen="○" if chosen and chosen["pass4"] else "ゆるい○" if v3 == "○" else v3,
               k36_v4_add="○" if (v3 == "まだ" and h1 == "○") or (v3 == "×" and g == "○") else "", k36_brk_h1_only=h1, k36_brk_h1_changes=yn(h1 != v3), k36_one_stop_band=g)
    for f in ("tf", "lo", "hi"): out[f"k36v4_{f}"] = "" if rep is None else (rep[f] if f == "tf" else round(rep[f], 3))
    for f in ZF: out[f"k36v4_{f}"] = "" if rep is None else rep["z"][f]
    out["k36v4_brk_h1_t"] = "" if rep is None or rep["h1_t"] is None else str(rep["h1_t"])[:16]
    return out, L


def source_table(name):
    return G.read_tab(TAB / ("step_ap_131.csv" if name == "131" else f"step_ap_{name}.csv.gz"))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "part":
        name, i, n = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        A_ = source_table(name); assert A_.time_utc.max() < END; rows = []
        for k, r in enumerate(list(A_.itertuples())[i::n]):
            T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; o, L = read_all(d, T, sg)
            assert (L[0]["ans"] if L else "×") == r.k36_v3a, ("v3a が変わった", r.id)
            rows.append(dict(id=r.id, **o))
            if k % 150 == 0: assert read_all(O.cut(d, T), T, sg)[0] == o, ("先の足を使っている", r.id)
        (WORK / f"{name}_{i}.pkl").write_bytes(pickle.dumps(rows)); print(name, i, len(rows))
    else:
        n = int(sys.argv[2]); counts = []
        for name, label in O.NAMES:
            A_ = source_table(name)
            rows = [r for f in sorted(WORK.glob(f"{name}_*.pkl")) for r in pickle.loads(f.read_bytes())]
            V = pd.DataFrame(rows).set_index("id").loc[list(A_.id)].reset_index(drop=True)
            R = pd.concat([A_, V], axis=1); assert R[A_.columns].equals(A_) and len(R) == len(A_)
            head = "# 実験。観測専用 / READY通知不可 / 売買未使用。手順AQ: 手順AP の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。勝ち負けは計算していない)。\n" + "".join(f"# {x}\n" for x in __doc__.split("\n")[1:-1])
            text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + head + R.to_csv(index=False)
            if name == "131": (TAB / "step_aq_131.csv").write_text(text)
            else: (TAB / f"step_aq_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
            waves = lambda q: len(q[q.k31_leg_from_t != ""].drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"]))
            add = lambda col, item, q: counts.append(dict(source=label, column=col, item=item, rows=len(q), waves=waves(q)))
            for col in ("k36_v3a", "k36_brk_h1_only", "k36_one_stop_band"):
                for a in ANS: add(col, a, R[R[col] == a])
            for col in ("k36_v4", "k36_v4_chosen"):
                for a in ("○", "ゆるい○", "まだ", "割れた", "×"): add(col, a, R[R[col] == a])
            add("k36_v4_add", "○", R[R.k36_v4_add == "○"]); add("k36_v4_add", "○(v3aがまだ・brk_h1_only○)", R[(R.k36_v4_add == "○") & (R.k36_v3a == "まだ")]); add("k36_v4_add", "○(v3aが×・one_stop_band○)", R[(R.k36_v4_add == "○") & (R.k36_v3a == "×")])
            add("k36_brk_h1_changes", "○(v3aと違う)", R[R.k36_brk_h1_changes == "○"])
            o_ = R[R.k36_v3a == "○"]                                               # 足した列(代表の帯)は v3a ○ の行で数える
            for f in ("hold_from_near", "hold_reject"):
                for a in ("○", "×"): add(f"k36v4_{f}(v3a○の行)", a, o_[o_[f"k36v4_{f}"] == a])
            for f, t in (("cross_after", 1), ("cross_before", 1), ("band_w_atr", 1.0), ("hold_age_h1", 24)):
                v = o_[f"k36v4_{f}"].astype(float)
                add(f"k36v4_{f}(v3a○の行)", f"{t}以下", o_[v <= t]); add(f"k36v4_{f}(v3a○の行)", f"{t}より大きい", o_[v > t])
        C = pd.DataFrame(counts); C.to_csv(TAB / "step_aq_counts.csv", index=False); print(C.to_string(index=False))
