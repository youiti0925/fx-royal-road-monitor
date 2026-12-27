"""python -B g12.py pics | count   Readings G1 / G2 (PREREG addendum). EXPERIMENT."""
from g import *

B = Book(); B.W = W
K = 2.3
age_ok, age = {}, {}
for s in (1, -1):
    h = W.S[s]["h"]; a = np.zeros(W.n, int)
    for i in range(48, W.n): a[i] = 48 - int(np.argmax(h[i-48:i]))     # bars back to the leg extreme (buy form)
    age[s] = a; age_ok[s] = a >= 18


def candidates(shape):
    """every bar that meets G's candle and state conditions (the per-pullback rules are applied in select)."""
    out = []
    for s in (1, -1):
        x = W.S[s]; q = S[s]; body = x["c"] - x["o"]
        for i in np.flatnonzero(q["trend"] & (W.year > 0)):
            i = int(i); e = q["last"][i]; top = max(x["s20"][i], x["s75"][i])
            if not (body[i] > 0 and body[i] >= K * q["med"][i] and x["c"][i] > top and x["l"][i] <= top + MID["near"] * W.a[i]): continue
            touch = [j for j in range(e + 1, i + 1) if q["touch"][j]]
            if not touch: continue
            if shape:
                j0 = i - age[s][i]
                if not age_ok[s][i] or (-body[j0:i]).max() > body[i]: continue
            out.append(dict(s=s, i=i, e=int(e), low=x["l"][e+1:i+1].min(), L=int(i - e), touch=touch, start=touch[0], ref=top, year=W.year[i]))
    return sorted(out, key=lambda d: (d["i"], -d["s"]))


def select(C, again, stop, early):
    out, prev, stopped, open_until = [], {1: -1, -1: -1}, {1: None, -1: None}, -1
    for c in C:
        s, i = c["s"], c["i"]
        if int(B.fm[i]) <= open_until: continue
        t = [j for j in c["touch"] if j > prev[s]]
        if not t: continue
        jx = stopped[s]
        if jx is not None:
            if again == "a":
                x = W.S[s]; away = np.flatnonzero(x["l"][jx+1:i+1] > x["s20"][jx+1:i+1] + MID["near"] * W.a[jx+1:i+1])
                if not (len(away) and any(j > jx + 1 + away[0] for j in t)): continue
            elif not c["e"] >= jx + 19: continue
        r = B.trade(s, i, B.stop(s, i, stop, c["low"]), early)
        if not r: continue
        out.append(dict(c, start=t[0]))
        prev[s] = i; open_until = r["k"]
        stopped[s] = int(np.searchsorted(W.start, W.D.t[r["k"]], side="right")) - 1 if r["how"] == "stop" else None
    return out


NAMES = (("G1a", False, "a"), ("G1b", False, "b"), ("G2a", True, "a"), ("G2b", True, "b"))


def pics():
    from pics import entry, OUT
    from PIL import Image
    E = select(candidates(True), "a", "S1", None)
    rng = np.random.default_rng(1025)
    sells = [n for n, e in enumerate(E) if e["s"] < 0]
    pick = list(rng.choice(sells, min(3, len(sells)), replace=False))
    rest = [n for n in range(len(E)) if n not in pick]
    pick = sorted(pick + list(rng.choice(rest, min(8 - len(pick), len(rest)), replace=False)))
    for n, j in enumerate(pick, 1): entry(W, E[j], n, "g2_", "読み方G2")
    sheet = Image.new("RGB", (1600, 1800), "black")
    for n in range(len(pick)):
        sheet.paste(Image.open(OUT / f"g2_entry_{n+1}.png").resize((800, 450), Image.LANCZOS), ((n % 2) * 800, (n // 2) * 450))
    sheet.save(OUT / "g2_sheet.png")
    pd.DataFrame([dict(pic=f"g2_entry_{n}", side=E[j]["s"], close_time=pd.Timestamp(W.end[E[j]["i"]])) for n, j in enumerate(pick, 1)]).to_csv(
        HERE / "tables/picture_scenes_g2.csv", index=False)
    print("G2a signals", len(E), "sells", len(sells))


def count():
    import f
    trend = {s: S[s]["trend"] for s in (1, -1)}
    shaped = {s: trend[s] & age_ok[s] for s in (1, -1)}
    old = W.signals(); g = signals(K)
    sets = [("old", "S1", None, old, {}), ("F", "S1", None, [e for e in old if f.passes(e)], dict(state=f.ST, cand=W.f_low_ok)),
            ("G", "S1", None, g, dict(state=trend))]
    for name, shape, again in NAMES:
        C = candidates(shape)
        for stop in ("S1", "S2"):
            for early in (None, "close"):
                sets.append((name, stop, early, select(C, again, stop, early), dict(state=shaped if shape else trend)))
    out = []
    for name, stop, early, E, kw in sets:
        for side, lab in ((0, "all"), (1, "buys"), (-1, "sells")):
            ev = [e for e in E if side in (0, e["s"])]
            rows, _ = B.row(dict(kind="basic"), stop, early, True, events=ev, **kw)
            out += [dict(reading=name, stop=stop, early_exit=early or "no", side=lab, **d) for d in rows]
    D = pd.DataFrame(out); D.to_csv(HERE / "tables/rows_g12.csv", index=False)
    for r in D[(D.stop == "S1") & (D.early_exit == "no")].itertuples():
        print(f"{r.reading} {r.side} Y{r.year}: {r.entries}回 {r.wins}勝{r.losses}敗 {r.win_pct}% {r.pips:+}pips {r.yen:+,}円 週{r.per_week} 最悪{r.worst_pips} "
              f"中央幅{r.median_width_pips} | でたらめ{r.rand_mean:+} p={r.rand_p}")
    a = D[(D.side == "all") & D.reading.str.match("G[12]") & ~((D.stop == "S1") & (D.early_exit == "no"))]
    for r in a.itertuples():
        print(f"{r.reading} {r.stop} early={r.early_exit} Y{r.year}: {r.entries} {r.wins}-{r.losses} {r.win_pct}% {r.pips:+} p={r.rand_p}")
    print("cells", len(D[D.reading.str.match('G[12]') & (D.side == 'all')]), "p<.05 among them", int((D[D.reading.str.match('G[12]') & (D.side == 'all')].rand_p < .05).sum()))
    # stop distance in median bodies: the four sells of 2022-12-02..05 against all G
    w = []
    for e in g:
        r = B.trade(e["s"], e["i"], B.stop(e["s"], e["i"], "S1", e["low"]), None)
        w.append((pd.Timestamp(W.end[e["i"]]), r["width"] * PIP / S[e["s"]]["med"][e["i"]], e["s"], W.year[e["i"]], age[e["s"]][e["i"]]))
    w = pd.DataFrame(w, columns=["t", "x", "s", "y", "age"])
    print("G stop/median body: median", round(w.x.median(), 1), "| Dec 2-5 sells", w[(w.s < 0) & (w.t >= "2022-12-02") & (w.t < "2022-12-06")][["x", "age"]].round(1).values.tolist())


if __name__ == "__main__":
    pics() if sys.argv[1] == "pics" else count()
