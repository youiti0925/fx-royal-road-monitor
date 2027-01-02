"""実験。観測専用 / READY通知不可 / 売買未使用。
v6f: 入りの集め方は v6e のまま。直すのは2つ。勝ち負け・出方は計算しない。入る判断の足より後は使わない。
  向き: 日足 = M166 のまま。4時間足 = 日足が下の間は、一番新しい下げの61.8%を終値で戻すまで上にしない。日足が上の間は、一番新しい上げの61.8%を終値で戻すまで下にしない。
  straight_fall(記録だけ): 合図前の最後の5分足の山(左右5本)→ L が15pips以上、途中の戻りがそれまでの下げの1/3以下、合図が L から3本以内
python -B v6f.py scan A B DIR   /   python -B v6f.py cut CSV A B OUT"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v6e                                                  # noqa: E402
from v6e import v6, v6b, v6d, np, pd, mir, EPS              # noqa: E402

c6 = v6d.v6c
BACK = .618


def held_h4(x, end, dd, dend):
    """4時間足の向き。日足と同じ向きの側は、その波の61.8%を戻すまで反対へ切り替えない。"""
    R = c6.dow.direction(x); raw, org = R["state"], R["origin"]
    D = c6.dow.direction(dd)["state"]
    h, l, c = x.h.values, x.l.values, x.c.values
    out = np.zeros(len(x), dtype=int); s = 0; dn = up = None          # dn=[下げの始まりの高値, 一番安値] up=[上げの始まりの安値, 一番高値]
    for i in range(len(x)):
        r = int(raw[i]); o = int(org[i])
        if r == -1 and (i == 0 or raw[i - 1] != -1): dn = [float(h[o]), float(l[o:i + 1].min())]
        elif dn: dn[1] = min(dn[1], float(l[i]))
        if r == 1 and (i == 0 or raw[i - 1] != 1): up = [float(l[o]), float(h[o:i + 1].max())]
        elif up: up[1] = max(up[1], float(h[i]))
        n = int(np.searchsorted(dend, end[i], "right"))
        day = int(D[n - 1]) if n else 0
        if r and r != s:
            if s == 0 or day != s: s = r
            else:
                leg = dn if s == -1 else up
                size = abs(leg[0] - leg[1])
                got = (c[i] - leg[1]) if s == -1 else (leg[1] - c[i])
                if size > 0 and got / size >= BACK: s = r
        out[i] = s
    return out


def state(c, tf):
    x, end = v6d.tf_bars(c, tf)
    if tf == "D": return c.m(("dirF", tf), lambda: c6.dow.direction(x)["state"])
    return c.m(("dirF", tf), lambda: held_h4(x, end, *v6d.tf_bars(c, "D")))


def side_f(self, tf, k):
    if tf != "H4": return v6d._p["side"](self, tf, k)                  # 日足・1時間足は M166
    end = v6d.tf_bars(self, tf)[1]
    n = int(np.searchsorted(end, self.d.end["M5"][k], "right"))
    s = 0 if n < 30 else int(state(self, tf)[n - 1])
    return s, np.nan, s


v6d.v4.C.side = side_f


# ---------------- straight_fall ----------------
def highs(c, sg):
    def f():
        T, B = c6.dow.pivots(pd.DataFrame(dict(h=c.d.h, l=c.d.l)))
        return np.array(sorted(T if sg > 0 else B))
    return c.m(("piv5", sg), f)


def straight(c, sg, k, iL):
    lo, hi, _, _ = mir(c.d, sg)
    P = highs(c, sg); P = P[P <= k - 5]                                # 判断の足までに確定した山
    if iL is not None and iL >= 0:
        L = int(iL); P = P[P < L]
    if not len(P): return dict(straight_fall="×", sf_fall_pips=None, sf_max_bounce=None, sf_L_to_trigger=None)
    H = int(P[-1])
    if iL is None or iL < 0: L = H + 1 + int(np.argmin(lo[H + 1:k + 1]))
    top = float(hi[H]); low = float(lo[H]); worst = 0.0
    for i in range(H + 1, L + 1):
        fall = top - low
        if i > H + 1 and fall > 0: worst = max(worst, (float(hi[i]) - low) / fall)
        low = min(low, float(lo[i]))
    pips = 100 * (top - float(lo[L]))
    ok = pips >= 15 - EPS and worst <= 1 / 3 + EPS and k - L <= 3
    return dict(straight_fall="○" if ok else "×", sf_fall_pips=round(pips, 1), sf_max_bounce=round(worst, 2), sf_L_to_trigger=int(k - L))


_extras = v6e.extras


def extras(c, size, r, v, k, iL):
    o = _extras(c, size, r, v, k, iL)
    o.update(straight(c, r["sg"], k, iL))
    return o


v6e.extras = extras
v6e.COLS += ["sf_fall_pips", "sf_max_bounce", "sf_L_to_trigger"]

if __name__ == "__main__":
    if sys.argv[1] == "cut": v6e.cut_check(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    else: v6b.main(sys.argv[1:])
