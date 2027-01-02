"""実験。観測専用 / READY通知不可 / 売買未使用。決め63(step_gb3_roleD に「前の抜けは見る本数の初めから」を足した物)。決め51: 日足の「役割が変わった帯」を K36 と同じ順・同じ決まり(notes/step_k36_rule.md 7〜13・15・16)で、日足の足と日足の値幅で判定する。
勝ち負けは読まない。入る時刻より後の足は使わない。K36 の 6(候補の絞り)・14(遠い)は、前の版と同じく当てていない(届き方は reach_band が見る)。
python -B code/step_gb4_roleD.py run 秒"""
import os, sys, time, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
s = importlib.util.spec_from_file_location("gb3r_gb2", Path(__file__).resolve().parent / "step_gb2_roleD.py"); R2 = importlib.util.module_from_spec(s); s.loader.exec_module(R2)
B, np, read, AP = R2.B, R2.np, R2.read, R2.AP
Z, E = read.Z, 1e-6
V = os.environ.get("GB4V", "both")             # 決め65・66 の切り分け用。both=正式 / 65 / 66 / none(決め63 まで=step_gb4_cols_v1)
assert V in ("both", "65", "66", "none")
F65, F66 = V in ("both", "65"), V in ("both", "66")
breaks, reach_band, words = R2.breaks, R2.reach_band, R2.words          # 抜けの形(日足の読み)・届き方・文は前の版と同じ


def latest(K):
    """決まり8: 手前側の終値が一番新しい抜け。同じなら足の番号が小さい方。K = [(手前側の終値の番号, 抜けの番号)]"""
    last = max(k for k, _b in K); return min(b for k, b in K if k == last)


def near_filter(c, n, sg, lo, hi, brks):
    far = lo if sg > 0 else hi; near = np.flatnonzero(sg * (c[:n] - far) < -Z - E); out = []
    for b in brks:
        k = int(np.searchsorted(near, b, "left")) - 1
        if k >= 0: out.append((int(near[k]), b))
    return out


def stop_list(c, h, l, n, sg, lo, hi, i0, bi, cut=0):
    """決まり9。-> 止まった回の、一番奥まで入った足の番号"""
    ix = [j for j in range(i0, n) if h[j] >= lo - Z - E and l[j] <= hi + Z + E]; G_ = []
    for j in ix:
        if G_ and j - G_[-1][1] < 3: G_[-1][1] = j
        else: G_.append([j, j])
    side = lambda j: 1 if c[j] > hi + E else -1 if c[j] < lo - E else 0; out = []
    for a, b in G_:
        if a >= bi: break
        if a < cut: continue                                  # 決め65: まとめは切る前の足で 1 回。回の最初の足が切る所より前なら数えない
        before = next((side(j) for j in range(a - 1, -1, -1) if side(j)), 0); after = next((side(j) for j in range(b + 1, bi) if side(j)), 0)
        if before == -sg and after == -sg and not any(side(j) == sg for j in range(a, b + 1)): out.append(a + int(np.argmax(h[a:b + 1]) if sg > 0 else np.argmin(l[a:b + 1])))
    return out


def support(c, h, l, atr, n, now, sg, lo, hi, bi):
    """決まり10・11。-> (○/まだ/×, 離れた足, 支えた足)"""
    near, far = (hi, lo) if sg > 0 else (lo, hi); gone = kr = None
    for j in range(bi + 1, n):
        tip = l[j] if sg > 0 else h[j]
        if sg * (tip - near) > Z + E and sg * (c[j] - near) >= atr[j] - E: gone = j; break
    if gone is not None:
        for j in range(gone + 1, n):
            tip = l[j] if sg > 0 else h[j]
            if lo - Z - E <= tip <= hi + Z + E and sg * (c[j] - near) > E and sg * (c[j - 1] - far) >= -Z - E: kr = j
    broke = any(sg * (c[j] - far) < -Z - E for j in range((bi if kr is None else kr) + 1, n)) or sg * (now - far) < -Z - E
    return ("×" if broke else "○" if kr is not None else "まだ"), gone, kr


def prior(d, T, lo, hi, a, sg):
    """決め63: 決め50 の「前の抜け」は、帯の山谷の確定を待たず、見る本数の初めの日足から全部探す(手前側の終値が前にある物)。使う抜けは今のまま確定より後。"""
    _o, _h, _l, c = d.arr["D"]; return near_filter(c, d.n_at("D", T), sg, lo, hi, breaks(d, T, lo, hi, max(1, a), sg))


def count(c, h, l, n, sg, lo, hi, base, low, bi):
    """止まりの数え方。base=見る本数の最初の足、low=ここより前は数えない(決め50の戻り・抜け返し)。決め65 が無ければ low からまとめ直す(前の版)。"""
    if F65: return stop_list(c, h, l, n, sg, lo, hi, base, bi, cut=low)
    return stop_list(c, h, l, n, sg, lo, hi, max(base, low), bi)


def used_from(first, a):
    """決め66: 使う抜け・抜け返しも、山谷の確定を待たず見る本数の初めから探す。"""
    return max(1, a) if F66 else first + read.WING["D"] + 1


def judge(d, T, sg, lo, hi, first, a):
    """1 本の帯。-> (決め51の(1)〜(3)だけの答え, (4)まで当てた答え, 中身)"""
    _o, h, l, c = d.arr["D"]; atr = d.X["atr"]["D"]; n = d.n_at("D", T); now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); i0 = max(1, a); start = used_from(first, a)
    brks = breaks(d, T, lo, hi, start, sg); K = near_filter(c, n, sg, lo, hi, brks)
    if not K: return "×", "×", dict(why="抜け無し")
    bi = latest(K); st = count(c, h, l, n, sg, lo, hi, i0, R2.restart(d, T, sg, lo, hi, [x[1] for x in prior(d, T, lo, hi, a, sg)], bi), bi)          # 決まり9・決め50
    info = dict(stops=st, brk=bi, ret=None, gone=None, why="")
    if len(st) < 2: base = "×"; info["why"] = "止まり不足"
    else: base, info["gone"], info["ret"] = support(c, h, l, atr, n, now, sg, lo, hi, bi); info["why"] = "割れた" if base == "×" else ""
    back = [x for x in near_filter(c, n, -sg, lo, hi, breaks(d, T, lo, hi, start, -sg)) if x[1] > bi]
    v13 = "×" if back else base                                                   # (1)〜(3): 抜け返されたら外す(前の版のまま)
    word = base
    if word != "×":                                                               # 決まり12・13
        x = c[max(0, n - 120):n]; A = atr[n - 1]; sd = np.where(x > hi + A + E, 1, np.where(x < lo - A - E, -1, 0)); sd = sd[sd != 0]
        if int((np.diff(sd) != 0).sum()) >= 4: word = "×"; info["why"] = "もみ合い"
        elif hi - lo > A + E: word = "×"; info["why"] = "広い"
    if word != "×" and back:                                                      # 決まり15・16
        rbi = max(x[1] for x in back); again = [x for x in K if x[1] > rbi]; ok = False
        if again:
            b2 = min(x[1] for x in again)
            st2 = count(c, h, l, n, sg, lo, hi, i0, max(rbi, R2.restart(d, T, sg, lo, hi, [x[1] for x in prior(d, T, lo, hi, a, sg)], b2)), b2)
            base2, g2, k2 = support(c, h, l, atr, n, now, sg, lo, hi, b2)
            if len(st2) >= 2 and base2 == "○": ok = True; info.update(stops=st2, brk=b2, gone=g2, ret=k2, why="抜け返しの後にもう一度")
        if not ok: word = "×"; info["why"] = "抜け返された"
    return v13, word, info


def roles(d, T, sg):
    """-> dict(v13=[帯...], v16=[帯...])。帯 = dict(lo, hi, first, stops, brk, gone, ret)。○ の帯だけ。v13 の帯の中身は抜け返しを見る前の物。"""
    if "D" not in d.X["atr"]: B.band(d, "D", T, sg, float(d.arr["M5"][3][d.n_at("M5", T) - 1]))
    zs, a = AP.zones(d, T, "D", 800); out = dict(v13=[], v16=[])
    for lo, hi, q in zs:
        v13, v16, info = judge(d, T, sg, lo, hi, q, a)
        base = dict(lo=float(lo), hi=float(hi), first=q)
        if v16 == "○": out["v16"].append(dict(base, **{k: info[k] for k in ("stops", "brk", "gone", "ret")}))
        if v13 == "○":
            _o, h, l, c = d.arr["D"]; n = d.n_at("D", T); brks = breaks(d, T, lo, hi, used_from(q, a), sg); K = near_filter(c, n, sg, lo, hi, brks); bi = latest(K)
            st = count(c, h, l, n, sg, lo, hi, max(1, a), R2.restart(d, T, sg, lo, hi, [x[1] for x in prior(d, T, lo, hi, a, sg)], bi), bi)
            _x, gone, kr = support(c, h, l, d.X["atr"]["D"], n, float(d.arr["M5"][3][d.n_at("M5", T) - 1]), sg, lo, hi, bi)
            out["v13"].append(dict(base, stops=st, brk=bi, gone=gone, ret=kr))
    return out


if __name__ == "__main__":
    d = B.G.data(); p, got = B.load_pkl(f"roled4both_{V}.pkl")
    for r in B.main_rows():
        if r["id"] in got: continue
        if time.time() - B.T0 > float(sys.argv[2]): break
        got[r["id"]] = roles(d, B.TS(r), B.SG(r))
        if len(got) % 100 == 0: B.save(p, got)
    B.save(p, got); print("roled4", len(got), f"{time.time() - B.T0:.0f}秒")
    if len(got) == 2892:
        for v, f in (("v13", f"roled4_13_{V}.pkl"), ("v16", f"roled4_{V}.pkl")): B.save(B.W / f, {i: x[v] for i, x in got.items()})
        print({v: sum(bool(x[v]) for x in got.values()) for v in ("v13", "v16")}, "帯がある行")
