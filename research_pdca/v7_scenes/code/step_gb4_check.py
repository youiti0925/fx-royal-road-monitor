"""実験。観測専用 / READY通知不可 / 売買未使用。手順GB4 の日足の帯の照らし。step_gb4_roleD の判定を呼ばず、step_gb3_check の書き直しに決め63(前の抜けは見る本数の初めから)・決め65(まとめは 1 回、切る所より前の回は捨てる)・決め66(使う抜けも見る本数の初めから)を足した物。勝ち負けは読まない。
K09・K40 の照らしは、文だけの作り直し(step_fz12_run)に決め63を足して別に行った。
python -B code/step_gb4_check.py roles 秒 何番 何分割 | sum"""
import sys, time, pickle, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
def _l(n, f):
    s = importlib.util.spec_from_file_location(n, H / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
B = _l("gb3c_gb2", "step_gb2.py"); np = B.np; W3 = B.W.parent / "gb4"; W3.mkdir(exist_ok=True); E = 1e-6


def daily(d):
    o, h, l, c = ([float(v) for v in x] for x in d.arr["D"]); A = []
    for j in range(len(c)):
        pc = c[j - 1] if j else c[0]; tr = max(h[j], pc) - min(l[j], pc); A.append(tr if not j else A[-1] + (tr - A[-1]) / 14)
    return o, h, l, c, A


def roles(bars, n, now, sg):
    """-> (決め51の(1)〜(3)だけの帯, (4)まで当てた帯)。帯 = (下, 上, 止まりの足, 抜けの足, 支えの足)"""
    o, h, l, c, A = bars; P = []; first_bar = max(0, n - 800)
    for q in range(max(5, first_bar), n - 5):
        if h[q] > max(h[q - 5:q]) and h[q] >= max(h[q + 1:q + 6]): P.append((h[q], max(o[q], c[q]), h[q], q))
        if l[q] < min(l[q - 5:q]) and l[q] <= min(l[q + 1:q + 6]): P.append((l[q], l[q], min(o[q], c[q]), q))
    groups = []
    for tip, lo, hi, q in sorted(P):
        if groups and tip - groups[-1][0] <= .5 * A[n - 1] + E: g = groups[-1]; g[1] = min(g[1], lo); g[2] = max(g[2], hi); g[3] = min(g[3], q)
        else: groups.append([tip, lo, hi, q])
    V13, V16 = [], []
    for _t, lo, hi, q in groups:
        if hi - lo < .03: m = (lo + hi) / 2; lo, hi = m - .015, m + .015
        def breaks(way):
            """(手前側の終値の足, 抜けの足)。手前側で閉じた足が前にない抜けは数えない。"""
            edge, other = (hi, lo) if way > 0 else (lo, hi); out = []; near = None
            for z in range(0, n):
                x = lambda k: way * (c[k] - edge); body = lambda k: way * (c[k] - o[k])
                if z >= max(1, first_bar) and near is not None:      # 決め66・63: 見る本数の初めから
                    one = z <= n - 2 and x(z) >= .3 * A[z] and x(z - 1) < .3 * A[z] and body(z) > 0 and way * (c[z + 1] - c[z]) > 0 and (body(z) >= A[z] - E or body(z + 1) >= A[z + 1] - E)
                    four = z <= n - 4 and x(z - 1) <= .03 + E and all(x(k) > .03 + E for k in range(z, z + 4))
                    if one or four: out.append((near, z))
                if way * (c[z] - other) < -.03 - E: near = z
            return out
        up = breaks(sg)
        if not up: continue
        newest = max(k for k, _z in up); first_use = sorted(z for k, z in up if k == newest)[0]
        side = lambda k: 1 if c[k] > hi + E else -1 if c[k] < lo - E else 0
        touch = lambda k: h[k] >= lo - .03 - E and l[k] <= hi + .03 + E
        near_edge, far_edge = (hi, lo) if sg > 0 else (lo, hi)

        def count(bi, start):
            cut = start
            for _k, b0 in up:                                   # 決め50・決め63
                if b0 >= bi: continue
                j = next((k for k in range(b0, bi) if sg * (c[k] - far_edge) < -.03 - E), None)
                if j is not None: cut = max(cut, j + 1)
            stops = []; j = max(1, first_bar)                  # 決め65: まとめは見る本数の最初の足から 1 回
            while j < n:
                if not touch(j): j += 1; continue
                a = b = j; k = j + 1
                while k < n and k - b < 3:
                    if touch(k): b = k
                    k += 1
                j = b + 1
                if a >= bi: break
                if a < cut: continue
                k = a - 1
                while k >= 0 and not side(k): k -= 1
                before = side(k) if k >= 0 else 0
                k = b + 1
                while k < bi and not side(k): k += 1
                after = side(k) if k < bi else 0
                if before == -sg and after == -sg and all(side(k) != sg for k in range(a, b + 1)):
                    best = a
                    for k in range(a, b + 1):
                        if (sg > 0 and h[k] > h[best]) or (sg < 0 and l[k] < l[best]): best = k
                    stops.append(best)
            return stops

        def hold(bi):
            left = False; kr = None
            for k in range(bi + 1, n):
                tip = l[k] if sg > 0 else h[k]
                if left and lo - .03 - E <= tip <= hi + .03 + E and sg * (c[k] - near_edge) > E and sg * (c[k - 1] - far_edge) >= -.03 - E: kr = k
                if not left and sg * (tip - near_edge) > .03 + E and sg * (c[k] - near_edge) >= A[k] - E: left = True
            lost = any(sg * (c[k] - far_edge) < -.03 - E for k in range((bi if kr is None else kr) + 1, n)) or sg * (now - far_edge) < -.03 - E
            return ("×" if lost else "まだ" if kr is None else "○"), kr

        stops = count(first_use, max(first_bar, 1)); got, kr = hold(first_use) if len(stops) >= 2 else ("×", None)
        opposite = [z for _k, z in breaks(-sg) if z > first_use]
        item = (round(lo, 5), round(hi, 5), tuple(stops), first_use, kr)
        if got == "○" and not opposite: V13.append(item)
        if got != "×":
            sides = []
            for k in range(max(0, n - 120), n):
                v = 1 if c[k] > hi + A[n - 1] + E else -1 if c[k] < lo - A[n - 1] - E else 0
                if v and (not sides or sides[-1] != v): sides.append(v)
            if len(sides) - 1 >= 4 or hi - lo > A[n - 1] + E: continue
        if got == "×": continue
        if opposite:
            last = max(opposite); again = sorted(z for _k, z in up if z > last)
            if not again: continue
            st = count(again[0], max(first_bar, 1, last)); g2, k2 = hold(again[0])
            if len(st) >= 2 and g2 == "○" and got == "○": V16.append((item[0], item[1], tuple(st), again[0], k2))
        elif got == "○": V16.append(item)
    return V13, V16


if __name__ == "__main__":
    if sys.argv[1] == "roles":
        d = B.G.data(); bars = daily(d); part, parts = int(sys.argv[3]), int(sys.argv[4]); p = W3 / f"chk_role_{part}.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}; todo = B.main_rows()[part::parts]
        for r in todo:
            if r["id"] in got: continue
            if time.time() - B.T0 > float(sys.argv[2]): break
            T = B.TS(r); got[r["id"]] = roles(bars, int((d.end["D"] <= T).sum()), float(d.arr["M5"][3][int((d.end["M5"] <= T).sum()) - 1]), B.SG(r))
        p.write_bytes(pickle.dumps(got)); print(part, len(got), "/", len(todo), f"{time.time() - B.T0:.0f}秒")
    else:
        R3 = pickle.loads((B.W / "roled4both_both.pkl").read_bytes()); RC = {}
        for f in W3.glob("chk_role_*.pkl"): RC.update(pickle.loads(f.read_bytes()))
        assert len(R3) == len(RC) == 2892, (len(R3), len(RC))
        key = lambda x: (round(x["lo"], 5), round(x["hi"], 5), tuple(x["stops"]), x["brk"], x["ret"])
        for v, n in ((0, "v13"), (1, "v16")):
            bad = [i for i in R3 if sorted(map(key, R3[i][n])) != sorted(RC[i][v])]
            print("日足の帯", n, "全", len(R3), "行の違い", len(bad), [(i, sorted(map(key, R3[i][n]))[:2], sorted(RC[i][v])[:2]) for i in bad[:3]])
