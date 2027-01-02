"""実験。観測専用 / READY通知不可 / 売買未使用。日足の「役割が変わった帯」を step_gb2_roleD の関数を呼ばず、決まりの文だけから書き直して照らす。勝ち負けは読まない。
決まり: 日足 800 本の山谷(左右 5 本)を値段の順に並べ、まとまりの最初の先端から日足の値幅の 0.5 本分以内を 1 つの帯にする(山=高値〜体の上、谷=安値〜体の下。幅 3pips 未満は 3pips に広げる)。
抜け=値幅の 0.3 本分外で閉じた足(体が同じ向き・次の足も同じ向き・どちらかの体が値幅 1 本分以上・前の足はそこまで出ていない)、または線の外(3pips 超)で 4 本続けて閉じた始め。一番新しい抜けを使い、逆向きの抜けが後にあれば外す。
止まり=帯に触れた足の回(3 本以上あいたら別)で、手前から来て手前へ帰り、回の中に向こう側で閉じた足が無い物が、抜けの前に 2 回以上。支え=抜けの後、帯に触れて手前で閉じ、前の足が帯の向こう端より割れていない足。
その後の終値と今の値段が向こう端を 3pips 超えて割っていない。
python -B code/step_gb2_roleD_check.py run 秒 何番 何分割 | sum"""
import sys, time, pickle, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
s = importlib.util.spec_from_file_location("gb2rc", Path(__file__).resolve().parent / "step_gb2.py"); B = importlib.util.module_from_spec(s); s.loader.exec_module(B)
E = 1e-6


def daily(d):
    o, h, l, c = ([float(v) for v in x] for x in d.arr["D"]); A = []
    for j in range(len(c)):
        pc = c[j - 1] if j else c[0]; tr = max(h[j], pc) - min(l[j], pc); A.append(tr if not j else A[-1] + (tr - A[-1]) / 14)
    return o, h, l, c, A


def roles(bars, n, now, sg):
    o, h, l, c, A = bars; P = []
    for q in range(max(5, n - 800), n - 5):
        if h[q] > max(h[q - 5:q]) and h[q] >= max(h[q + 1:q + 6]): P.append((h[q], max(o[q], c[q]), h[q], q))
        if l[q] < min(l[q - 5:q]) and l[q] <= min(l[q + 1:q + 6]): P.append((l[q], l[q], min(o[q], c[q]), q))
    groups = []
    for tip, lo, hi, q in sorted(P):
        if groups and tip - groups[-1][0] <= .5 * A[n - 1] + E: g = groups[-1]; g[1] = min(g[1], lo); g[2] = max(g[2], hi); g[3] = min(g[3], q)
        else: groups.append([tip, lo, hi, q])
    out = []
    for _t, lo, hi, q in groups:
        if hi - lo < .03: m = (lo + hi) / 2; lo, hi = m - .015, m + .015
        def beyond(way, z):                       # way の向きの抜けが足 z から始まるか
            edge = hi if way > 0 else lo; x = lambda k: way * (c[k] - edge); body = lambda k: way * (c[k] - o[k])
            if z <= n - 2 and x(z) >= .3 * A[z] and x(z - 1) < .3 * A[z] and body(z) > 0 and way * (c[z + 1] - c[z]) > 0 and (body(z) >= A[z] - E or body(z + 1) >= A[z + 1] - E): return True
            return z <= n - 4 and x(z - 1) <= .03 + E and all(x(k) > .03 + E for k in range(z, z + 4))
        bi = next((z for z in range(n - 1, q + 5, -1) if beyond(sg, z)), None)
        if bi is None or any(beyond(-sg, z) for z in range(bi + 1, n)): continue
        side = lambda k: 1 if c[k] > hi + E else -1 if c[k] < lo - E else 0
        touch = lambda k: h[k] >= lo - .03 - E and l[k] <= hi + .03 + E
        back = 0                                  # 決め50: 前の抜けの後に手前側で閉じた足の次から
        for b0 in range(q + 6, bi):
            if beyond(sg, b0):
                j = next((k for k in range(b0, bi) if sg * (c[k] - (lo if sg > 0 else hi)) < -.03 - E), None)
                if j is not None: back = max(back, j + 1)
        stops = []; j = max(q, back)
        while j < n:
            if not touch(j): j += 1; continue
            a = b = j; k = j + 1
            while k < n and k - b < 3:
                if touch(k): b = k
                k += 1
            j = b + 1
            if a >= bi: break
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
        if len(stops) < 2: continue
        near, far = (hi, lo) if sg > 0 else (lo, hi); kr = None
        for k in range(bi + 1, n):
            tip = l[k] if sg > 0 else h[k]
            if sg * (tip - near) <= .03 + E and sg * (c[k] - near) > E and sg * (c[k - 1] - far) >= -.03 - E: kr = k
        if kr is None or any(sg * (c[k] - far) < -.03 - E for k in range(kr + 1, n)) or sg * (now - far) < -.03 - E: continue
        out.append((round(lo, 5), round(hi, 5), tuple(stops), bi, kr))
    return out


if __name__ == "__main__":
    if sys.argv[1] == "run":
        d = B.G.data(); bars = daily(d); part, parts = int(sys.argv[3]), int(sys.argv[4]); p, got = B.load_pkl(f"rolec_{part}.pkl"); todo = B.main_rows()[part::parts]
        for r in todo:
            if r["id"] in got: continue
            if time.time() - B.T0 > float(sys.argv[2]): break
            T = B.TS(r); got[r["id"]] = roles(bars, int((d.end["D"] <= T).sum()), float(d.arr["M5"][3][int((d.end["M5"] <= T).sum()) - 1]), B.SG(r))
        B.save(p, got); print(part, len(got), "/", len(todo), f"{time.time() - B.T0:.0f}秒")
    else:
        got = {}
        for f in B.W.glob("rolec_*.pkl"): got.update(pickle.loads(f.read_bytes()))
        _p, R = B.load_pkl("roled.pkl"); assert len(got) == len(R) == 2892, (len(got), len(R))
        key = lambda x: (round(x["lo"], 5), round(x["hi"], 5), tuple(x["stops"]), x["brk"], x["ret"])
        bad = [i for i in R if sorted(map(key, R[i])) != sorted(got[i])]
        print("日足の役割の帯: 別の書き方との違い", len(bad), "/ 2892", [(i, sorted(map(key, R[i]))[:2], sorted(got[i])[:2]) for i in bad[:3]], "| 帯がある行", sum(bool(v) for v in got.values()))
