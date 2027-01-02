"""EXPERIMENT 実験 (study gate not passed). Take profit at a higher-frame swing high/low on dow_ride's rides. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/fade_signs/code"))
from fade import Fade, snapshots, PIP, EXTRA, np, pd   # noqa: E402  (Fade() asserts the X0 totals)

HIGHER = {"H1": "H4", "H4": "D"}


class TP(Fade):
    def __init__(self):
        super().__init__()
        W = self.W
        self.marks = {tf: snapshots(W.B[tf], 2.0) for tf in ("H4", "D")}
        for (tf, y), rs in self.rides.items():
            J = W.fills(tf, y)[0]; d = W.dow(tf, y)
            for r, q in zip(rs, d.itertuples()):
                assert q.i == r["i"]
                r["atr"] = float(W.B[tf]["a"][J[q.k0]])
                self.levels(tf, r)

    def known(self, tf, side, price, minute):
        """nearest swing high above (long) / low below (short) price, among marks known at that minute."""
        h = HIGHER[tf]
        k = int(np.searchsorted(self.W.B[h]["end"], self.W.t[minute], side="right")) - 1
        if k < 0: return None
        c = [m for m in self.marks[h][k] if m[0] == ("H" if side > 0 else "L") and side * (m[2] - price) > 1e-9]
        if not c: return None
        m = min(c, key=lambda x: side * x[2])
        assert self.W.B[h]["end"][m[3]] <= self.W.t[minute]
        return dict(price=float(m[2]), date=pd.Timestamp(self.W.B[h]["start"][m[1]]))

    def touch(self, r, level, start):
        stop = r["j"] + 1 if r["at_end"] else r["j"]
        if start >= stop: return None
        px = self.bh[start:stop] if r["side"] > 0 else self.al[start:stop]
        hit = r["side"] * (px - level) >= -1e-9
        return start + int(hit.argmax()) if hit.any() else None

    def part(self, r, minute, price):
        """(pips, given back) of a part closed at this minute and price."""
        side = r["side"]
        pips = side * (price - r["entry"]) / PIP - EXTRA
        px = (self.bh if side > 0 else self.al)[r["i"]:minute + 1]
        best = max(float((side * (px - r["entry"]) / PIP - EXTRA).max()) if len(px) else pips, pips)
        return pips, best - pips

    def levels(self, tf, r):
        W = self.W; side = r["side"]; b = W.B[tf]
        r["x0"] = (r["pips"], r["best"] - r["pips"])
        r["L1"] = self.known(tf, side, r["entry"], r["i"])
        r["m1"] = r["L2"] = r["m2"] = r["be"] = None
        if r["L1"]:
            r["m1"] = self.touch(r, r["L1"]["price"], r["i"])
        if r["m1"] is not None:
            r["L2"] = self.known(tf, side, r["L1"]["price"], r["m1"])
            if r["L2"]: r["m2"] = self.touch(r, r["L2"]["price"], r["m1"])
            endm = np.searchsorted(W.t, b["end"])
            for i in r["bars"]:
                fm = int(endm[i])
                if fm <= r["m1"] or fm >= r["j"]: continue
                if side * (b["c"][i] - r["entry"]) < 0:
                    r["be"] = fm; break

    def results(self, r):
        """exit -> (pips, given back)."""
        x0 = r["x0"]; half = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        out = {"X0": x0}
        first = x0 if r["m1"] is None else self.part(r, r["m1"], r["L1"]["price"])
        out["P1-full"] = first
        out["P1-half"] = half(first, x0)
        second = x0 if r["m2"] is None else self.part(r, r["m2"], r["L2"]["price"])
        out["P2"] = half(first, second)
        rest = x0
        if r["be"] is not None:
            rest = self.part(r, r["be"], (self.W.bo if r["side"] > 0 else self.W.ao)[r["be"]])
        out["P3"] = half(first, rest)
        return out

    def control(self, r):
        """array (k, 2) of the possible random-exit results of one ride."""
        ok = [q for q in r["rows"] if q["open"] > 0]
        if not ok: return np.array([r["x0"]])
        px = self.W.bo if r["side"] > 0 else self.W.ao
        return np.array([self.part(r, q["fm"], px[q["fm"]]) if q["fm"] < r["j"] else r["x0"] for q in ok])
