"""python -B g.py pics | count   Reading G (PREREG addendum). EXPERIMENT."""
from count import *

W = H1()
RUN, BACK, RUNK = 19, 18, (1.5, 2.3, 5.0)
S = {}
for s in (1, -1):
    x = W.S[s]; s20, s75 = x["s20"], x["s75"]
    up = (x["c"] > s20) & (s20 > s75)
    rl = np.zeros(W.n, int)
    for i in range(1, W.n): rl[i] = rl[i-1] + 1 if up[i] else 0
    leg = (rl >= RUN) & np.r_[np.zeros(18, bool), s20[18:] > s20[:-18]]
    last = np.full(W.n, -999)                                   # last leg end strictly before i
    for i in range(1, W.n): last[i] = i - 1 if leg[i-1] else last[i-1]
    side = pd.Series(x["c"] > s75)
    calm = (side != side.shift()).astype(float).rolling(35).sum().values <= 2
    touch = x["l"] <= s20 + MID["near"] * W.a
    med = pd.Series(np.abs(x["c"] - x["o"])).rolling(20).median().shift(1).values
    trend = W.dir_ok(s, MID["slope"]) & calm & (np.arange(W.n) - last <= BACK)
    S[s] = dict(last=last, touch=touch, med=med, trend=trend)


def signals(k):
    out = []
    for s in (1, -1):
        x = W.S[s]; q = S[s]; prev = -1
        for i in np.flatnonzero(q["trend"] & (W.year > 0)):
            e = q["last"][i]; body = x["c"][i] - x["o"][i]
            top = max(x["s20"][i], x["s75"][i])
            if not (body > 0 and body >= k * q["med"][i] and x["c"][i] > top and x["l"][i] <= top + MID["near"] * W.a[i]): continue
            t = [j for j in range(max(e, prev) + 1, i + 1) if q["touch"][j]]
            if not t: continue
            out.append(dict(s=s, i=int(i), low=x["l"][e+1:i+1].min(), L=int(i - e), start=t[0], ref=top, year=W.year[i]))
            prev = i
    return sorted(out, key=lambda d: (d["i"], d["s"]))


def pics():
    from pics import entry
    E = signals(2.3)
    rng = np.random.default_rng(1023)
    pick = sorted(rng.choice(len(E), min(8, len(E)), replace=False))
    for n, j in enumerate(pick, 1): entry(W, E[j], n, "g_", "読み方G")
    pd.DataFrame([dict(pic=f"g_entry_{n}", side=E[j]["s"], close_time=pd.Timestamp(W.end[E[j]["i"]])) for n, j in enumerate(pick, 1)]).to_csv(
        HERE / "tables/picture_scenes_g.csv", index=False)
    for k in RUNK:
        e = signals(k); print("k", k, len(e), {y: sum(d["year"] == y for d in e) for y in (1, 2)})


def count():
    B = Book(); B.W = W
    state = {s: S[s]["trend"] for s in (1, -1)}
    out = []
    for k in RUNK:
        E = signals(k)
        for stop in ("S1", "S2"):
            for early in (None, "close"):
                rows, T = B.row(dict(kind="basic"), stop, early, True, state=state, events=E)
                out += [dict(reading="G", k=k, stop=stop, early_exit=early or "no", **d) for d in rows]
    D = pd.DataFrame(out); D.to_csv(HERE / "tables/rows_g.csv", index=False)
    F = pd.read_csv(HERE / "tables/rows_f.csv"); F = F[(F.entry == "basic") & F.reading.isin(["old", "F"])]
    for _, r in pd.concat([F, D], ignore_index=True).iterrows():
        k = "" if pd.isna(r.get("k")) else f" k={r.k}"
        print(f"{r.reading}{k} {r.stop} early={r.early_exit} Y{int(r.year)}: {int(r.entries)}回 {int(r.wins)}勝{int(r.losses)}敗 "
              f"勝率{r.win_pct}%(分かれ目{r.breakeven_pct}%) {int(r.pips):+}pips {int(r.yen):+,}円 週{r.per_week}回 最悪{int(r.worst_pips)}pips "
              f"最大の下げ{int(r.maxdd_pips)} | でたらめ {int(r.rand_mean):+} p={r.rand_p} | 同じ幅 {int(r.randw_mean):+} p={r.randw_p}")


if __name__ == "__main__":
    pics() if sys.argv[1] == "pics" else count()
