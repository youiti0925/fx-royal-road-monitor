"""python -B timing.py                    build ../tables/events.csv (one row per scene x attempt; no aggregate rows)
python -B timing.py cut N             cut-off check on N scenes (data after the entry bar removed); prints only
実験 / 観測専用 / READY通知不可 / 売買未使用. Pictures-only material: nothing is counted or summed.
Every number below is an AI assumption, listed in ../assumptions.csv."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/sheet20/code"))
import gen                                                # noqa: E402  (read only: data loader, bars, ATR)
from gen import np, pd, JST                               # noqa: E402

ZONE = .03          # touch zone: line +- 3 pips
TURN = 2            # M5 bars with lows above L before a trigger can happen
BODY = .5           # trigger body >= BODY x M5 ATR(14)
FAR = 1.0           # entry at most FAR x H1 ATR(14) from the line
WRONG = .10         # L at most 10 pips beyond the line
DEAD = .10          # H1 close more than 10 pips beyond the line kills it
BUF = .01           # stop = spread + 1 pip beyond L
RRMIN = 2.0
D1_BARS, D1_FRAC = 6, .5
D2_BARS = 3
MAXN = 3
WALK = 3 * 288      # 3 trading days of M5 bars after the break
GAP = 60            # minutes: no entry if the next minute is later than this
EPS = 1e-9
FOOT = "実験。観測専用 / READY通知不可 / 売買未使用"


def md(t):
    return f"{t.month}/{t.day} {t.hour:02d}:{t.minute:02d}"


def scenes():
    E = pd.read_csv(ROOT / "research_pdca/v3_count/tables/entries.csv", comment="#")
    E = E[E.in_all == 1].sort_values("time_utc").reset_index(drop=True)
    N = pd.read_csv(ROOT / "research_pdca/v3_review/tables/review.csv", comment="#", usecols=["name", "time_utc", "side"])
    E = E.merge(N, on=["time_utc", "side"], how="left", validate="one_to_one")
    assert len(E) == 51 and E.name.notna().all()
    return E.sort_values("name").reset_index(drop=True)


class Market:
    def __init__(self, m1):
        F = gen.frames(m1)
        self.M5, self.H1 = F["M5"], F["H1"]
        self.t = m1.t.values.astype("datetime64[ns]")
        self.bid = {k: m1["Bid" + k].values for k in ("Open", "High", "Low", "Close")}
        self.ask = {k: np.maximum(m1["Ask" + k].values, m1["Bid" + k].values + .004) for k in ("Open", "High", "Low", "Close")}
        self.end = self.M5.end.values.astype("datetime64[ns]")
        self.h1end = self.H1.end.values.astype("datetime64[ns]")
        self.a5, self.a1 = gen.atr(self.M5), gen.atr(self.H1)

    def minute(self, when):
        """first M1 index at or after `when` (len if none)."""
        return int(np.searchsorted(self.t, when))


def run_scene(mk, s):
    """-> list of attempt records for one scene, and why the walk ended. Only data up to the bar in hand is used."""
    sg = 1 if s["side"] == "buy" else -1
    M5 = mk.M5
    o, c = sg * M5.o.values, sg * M5.c.values
    hi = M5.h.values if sg > 0 else -M5.l.values          # side-signed: hi = favourable
    lo = M5.l.values if sg > 0 else -M5.h.values
    L = sg * s["line"]
    brk_end = np.datetime64(pd.Timestamp(s["break_jst"]) - JST, "ns")
    i0 = int(np.searchsorted(mk.end, brk_end))
    assert i0 < len(mk.end) and mk.end[i0] == brk_end, s["name"]
    # first H1 close (after the break) that kills the line
    j1 = int(np.searchsorted(mk.h1end, brk_end, "right"))
    bad = np.flatnonzero(sg * mk.H1.c.values[j1:] - L < -DEAD - EPS)
    dead = mk.h1end[j1 + bad[0]] if len(bad) else None

    out, skipped = [], {}
    n_in, iL, blocked = 0, None, False
    j = i0 + 1
    stop_j = min(i0 + WALK, len(mk.end) - 1)
    why = ""
    while True:
        if j > stop_j: why = "3営業日たった"; break
        if dead is not None and mk.end[j] >= dead: why = f"線が終わった(1時間足の終値が線の10pips先 {md(pd.Timestamp(dead) + JST)})"; break
        k = j; j += 1
        if blocked:
            if c[k] > L: blocked = False
            continue
        if iL is None:
            if lo[k] <= L + ZONE + EPS: iL = k
            continue
        if lo[k] <= lo[iL] + EPS:
            iL = k
            continue
        n1 = int(np.searchsorted(mk.h1end, mk.end[k], "right")) - 1
        a1, a5 = float(mk.a1[n1]), float(mk.a5[k])
        if k - iL >= TURN + 1:
            H = float(hi[iL:k].max())
            body = c[k] - o[k]
            if c[k] > H + EPS and body > 0 and body >= BODY * a5 - EPS and c[k] >= (hi[k] + lo[k]) / 2 - EPS:
                r = attempt(mk, s, sg, iL, k, H, lo[iL], a5, a1)
                Lv = lo[iL]; iL = None
                if Lv < L - WRONG - EPS:
                    blocked = True; skipped["止まった所が線の10pipsより先(線割れ)"] = skipped.get("止まった所が線の10pipsより先(線割れ)", 0) + 1
                    continue
                if r is None:
                    skipped["次の足がない(週末など)"] = skipped.get("次の足がない(週末など)", 0) + 1
                    continue
                if abs(r["entry"] - s["line"]) > a1 + EPS:
                    skipped["線から遠すぎ(1時間足ATRより先)"] = skipped.get("線から遠すぎ(1時間足ATRより先)", 0) + 1
                    continue
                out.append(r)
                if r["status"] != "entry": continue
                n_in += 1; r["no"] = n_in
                leave(mk, r, sg)
                if r["exit_kind"] == "利確": why = "利確で終わり"; break
                if r["exit_kind"] == "データの終わり": why = "データの終わり"; break
                if n_in >= MAXN: why = f"入り直しは{MAXN}回まで"; break
                j = max(j, r["exit_bar"] + 1)
                continue
        if c[k] - L > a1: iL = None                        # ran away: wait for a new visit
    return out, why, skipped


def attempt(mk, s, sg, iL, k, H, Lv, a5, a1):
    km = mk.minute(mk.end[k])
    if km >= len(mk.t) or mk.t[km] - mk.end[k] > np.timedelta64(GAP, "m"): return None
    bo, ao = float(mk.bid["Open"][km]), float(mk.ask["Open"][km])
    e = ao if sg > 0 else bo
    spread = ao - bo
    L = sg * Lv                                            # price of the turn low / high (Bid)
    stop = L - sg * (spread + BUF)
    risk = sg * (e - stop)
    target, src = float(s["target1"]), "利確1"
    if sg * (target - e) <= 0: target, src = float(s["flow"]), "流れの端"
    status = "entry"
    if sg * (target - e) <= 0:
        status, rr = "見送り(利確先なし)", np.nan
    else:
        rr = sg * (target - e) / risk
        if rr < RRMIN - EPS: status = "見送り(RR)"
    # had price already traded at the target level when we decide? (old target may be formed after this bar)
    brk = int(np.searchsorted(mk.end, np.datetime64(pd.Timestamp(s["break_jst"]) - JST, "ns")))
    ext = mk.M5.h.values if sg > 0 else mk.M5.l.values
    seen = bool((sg * (ext[max(0, brk - 576):k + 1] - target) >= -5e-4).any())
    # did price leave the zone (whole bar) between the break and the turn low? if not, this is not a "return"
    z = sg * s["line"] + ZONE
    left = bool(((mk.M5.l.values[brk:iL] if sg > 0 else -mk.M5.h.values[brk:iL]) > z + EPS).any())
    beyond = round(100 * sg * (s["line"] - stop), 1)          # <0 : the stop is in front of the line
    known = 1 if (s["type"] == "pattern" and src == "利確1") or seen or k >= s["_old_bar"] else 0
    return dict(no="", status=status, iL=iL, k=k, L=round(L, 3), H=round(sg * H, 3), km=km, entry=round(e, 3), spread=spread,
                stop=round(stop, 3), risk=risk, stop_pips=round(100 * risk, 1), m5x=round(risk / a5, 2), h1x=round(risk / a1, 2),
                target=round(target, 3), target_src=src, target_known=known, left=int(left), beyond=beyond, rr=round(rr, 2) if rr == rr else "",
                line_pips=round(100 * sg * (e - s["line"]), 1), exit_kind="", exit_bar=None, exit_time=None, exit_price="", pips="")


def leave(mk, r, sg):
    """stop / target by M1 first touch (same minute = stop); momentum exits on M5 closes, filled at the next open."""
    S = mk.bid if sg > 0 else mk.ask                       # the side we close on
    fav = S["High" if sg > 0 else "Low"]; adv = S["Low" if sg > 0 else "High"]
    e, stop, tgt, risk, k = r["entry"], r["stop"], r["target"], r["risk"], r["k"]
    c = mk.M5.c.values; lo = mk.M5.l.values if sg > 0 else mk.M5.h.values
    trig = c[k]; went, got1r = False, False
    m = r["km"]

    def done(kind, bar, mi, price):
        r.update(exit_kind=kind, exit_bar=int(bar), exit_time=pd.Timestamp(mk.t[mi]), exit_price=round(float(price), 3),
                 pips=round(100 * sg * (float(price) - e), 1))
    for j in range(k + 1, len(mk.end)):
        z = mk.minute(mk.end[j])
        while m < z:
            if sg * (adv[m] - stop) <= EPS:
                op = S["Open"][m]
                return done("損切り", j, m, op if m > r["km"] and sg * (op - stop) < 0 else stop)
            if sg * (fav[m] - tgt) >= -EPS: return done("利確", j, m, tgt)
            if sg * (fav[m] - e) >= risk - EPS: got1r = True
            m += 1
        kind = ""
        if sg * (c[j] - trig) >= D1_FRAC * risk - EPS: went = True
        if j - k == D1_BARS and not went: kind = "勢いなしで降りる"
        if not kind and got1r and j - D2_BARS > k - 1:
            prev = lo[j - D2_BARS:j]
            if sg * (c[j] - (prev.min() if sg > 0 else prev.max())) < -EPS: kind = "勢いが止まったので利確"
        if kind:
            if z >= len(mk.t): break
            return done(kind, j, z, S["Open"][z])
    done("データの終わり", len(mk.end) - 1, len(mk.t) - 1, S["Close"][-1])


def prepare(mk, s):
    """old sign bar (the bar that ends at the old entry)."""
    s["_old_bar"] = int(np.searchsorted(mk.end, np.datetime64(pd.Timestamp(s["time_utc"]), "ns"), "right")) - 1
    return s


def ts(k, mk):
    """M5 bar open time, JST, as text."""
    return str(mk.M5.t.iat[k])[:16]


def rows_of(mk, s, A, why, skipped):
    base = dict(name=s["name"], size=s["size"], type=s["type"], side=s["side"], line=s["line"], old_time_utc=s["time_utc"], old_time_jst=s["time_jst"],
                old_entry=s["entry"], old_stop=s["stop"], break_jst=s["break_jst"])
    note = "; ".join(f"{k}:{v}回見送り" for k, v in skipped.items())
    jst = lambda t: str(t + JST)[:16]
    out = []
    for r in A:
        out.append(dict(base, attempt=r["no"], status=r["status"], L_time_jst=ts(r["iL"], mk), L_price=r["L"], H=r["H"], trigger_bar_jst=ts(r["k"], mk),
                        entry_time_utc=str(pd.Timestamp(mk.t[r["km"]]))[:16], entry_time_jst=jst(pd.Timestamp(mk.t[r["km"]])), entry=r["entry"],
                        stop=r["stop"], stop_pips=r["stop_pips"], stop_over_m5_atr=r["m5x"], stop_over_h1_atr=r["h1x"], line_to_entry_pips=r["line_pips"],
                        target=r["target"], target_from=r["target_src"], target_seen_before_entry=r["target_known"], left_zone_before_turn=r["left"], spread_pips=round(100 * r["spread"], 1), stop_beyond_line_pips=r["beyond"], rr=r["rr"],
                        exit_kind=r["exit_kind"], exit_time_jst=jst(r["exit_time"]) if r["exit_time"] is not None else "",
                        exit_price=r["exit_price"], pips=r["pips"], walk_end=why, skipped_note=note))
    if not A:
        out.append(dict(base, attempt="", status="no trigger", walk_end=why, skipped_note=note))
    return out


def main():
    mk = Market(gen.load_m1())
    rows = []
    for s in scenes().to_dict("records"):
        prepare(mk, s)
        rows += rows_of(mk, s, *run_scene(mk, s))
    R = pd.DataFrame(rows)
    R["attempt"] = R.attempt.astype(str)
    with open(HERE / "tables/events.csv", "w", encoding="utf-8") as f:
        f.write(f"# {FOOT}\n# 場面ごと・入る試みごとに1行。合計や勝率は出していない。時刻の _jst は日本時間。足の時刻は足の始まり。\n")
        R.to_csv(f, index=False)


def cut(n):
    """recompute with every minute after the entry bar removed; L / H / trigger / entry / stop must be identical."""
    m1 = gen.load_m1(); mk = Market(m1)
    have = []
    for s in scenes().to_dict("records"):
        prepare(mk, s)
        A = [r for r in run_scene(mk, s)[0] if r["status"] == "entry"]
        if A: have.append((s, A))
    pick = [have[i] for i in np.linspace(0, len(have) - 1, n).round().astype(int)]
    keys = ("iL", "k", "L", "H", "km", "entry", "stop", "target", "rr", "status")
    for q, (s, A) in enumerate(pick):
        r = A[q % len(A)]                                  # alternate between 1st / 2nd / 3rd entry
        limit = mk.end[r["k"]] + np.timedelta64(5, "m")
        mc = Market(m1[m1.t.values < limit].reset_index(drop=True))
        s2 = dict(s); prepare(mc, s2)
        s2["_old_bar"] = s["_old_bar"]                     # only used for the target_seen flag
        B = [x for x in run_scene(mc, s2)[0] if x["status"] == "entry"]
        got = next((x for x in B if x["no"] == r["no"]), None)
        same = got is not None and all(str(got[k]) == str(r[k]) for k in keys)
        print(s["name"], f"entry#{r['no']}", "data cut at", str(pd.Timestamp(limit) + JST)[:16], "JST", "SAME" if same else f"DIFF {got}", flush=True)


if __name__ == "__main__":
    cut(int(sys.argv[2])) if sys.argv[1:2] == ["cut"] else main()
