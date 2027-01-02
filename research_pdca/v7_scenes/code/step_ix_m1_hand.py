"""実験。観測専用 / 売買未使用。手順IX の M列を、生の CSV から素朴な足し算と繰り返しでもう一度数える(本体の部品は使わない)。勝ち負けは読まない。
python3 -B step_ix_m1_hand.py  (番号ごとに3場面、種 7)
python3 -B step_ix_m1_hand.py changed  (直して値が変わった番号ごとに、変わった行から買い・売りを含む3場面)"""
import csv, gzip, random, sys, datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo
sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent; TAB = CODE.parent / "tables"; ROOT = CODE.parents[2]
H = dt.timedelta(hours=1); MIN = dt.timedelta(minutes=1); D1 = dt.timedelta(days=1); NY = ZoneInfo("America/New_York"); UTC = dt.timezone.utc

rows = []
seen = set()
for y in (2022, 2023, 2024):
    with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            s = r["DateTime"]
            t = dt.datetime(int(s[6:10]), int(s[:2]), int(s[3:5]), int(s[11:13]), int(s[14:16]))
            if t >= dt.datetime(2024, 2, 1): break
            if t not in seen:
                seen.add(t); rows.append((t, float(r["BidOpen"]), float(r["BidHigh"]), float(r["BidLow"]), float(r["BidClose"])))
rows.sort()


def k_m5(t): return t.replace(minute=t.minute - t.minute % 5)
def k_h1(t): return t.replace(minute=0)
def k_h4(t):
    ny = t.replace(tzinfo=UTC).astimezone(NY).replace(tzinfo=None) + 7 * H
    if ny.weekday() == 5: return None
    return ny.replace(hour=ny.hour - ny.hour % 4, minute=0)
def e_h4(k): return (k + 4 * H - 7 * H).replace(tzinfo=NY).astimezone(UTC).replace(tzinfo=None)
def k_d(t):
    d = (t + 2 * H).date()
    if d.weekday() == 6: d += D1
    if d.weekday() == 5: d -= D1
    return d


def bars(key, end):
    out = {}
    for t, o, h, l, c in rows:
        k = key(t)
        if k is None: continue
        b = out.get(k)
        if b is None: out[k] = [o, h, l, c, t, None, k]
        else:
            b[1] = max(b[1], h); b[2] = min(b[2], l); b[3] = c
    L = [out[k] for k in sorted(out)]
    for b in L: b[5] = end(b[6])
    return L


B = dict(m5=bars(k_m5, lambda k: k + 5 * MIN), h1=bars(k_h1, lambda k: k + H), h4=bars(k_h4, e_h4),
         d=bars(k_d, lambda k: dt.datetime(k.year, k.month, k.day, 22)))


def atr_list(L):
    a = []; prev = None
    for o, h, l, c, *_ in L:
        tr = h - l if prev is None else max(h - l, abs(h - prev), abs(l - prev))
        a.append(tr if not a else a[-1] + (tr - a[-1]) / 14); prev = c
    return a


A = {k: atr_list(B[k]) for k in ("h1", "h4", "d")}
mean = lambda v: sum(v) / len(v)


def closed(name, T): return sum(1 for b in B[name] if b[5] <= T)


def value(col, T, sg, E, SL):
    m = [r for r in rows if r[0] < T]
    if col in ("M1", "M4", "M5"):
        n = closed("h1", T); c = [b[3] for b in B["h1"][:n]]; atr = A["h1"][n - 1]
        if col == "M1":
            now, old = mean(c[-20:]), mean(c[-25:-5]); return int(sg * (E - now) > 1e-9) + int(sg * (now - old) > 1e-9), f"平均{now:.4f} 5本前{old:.4f} 入る{E}"
        if col == "M4": now = mean(c[-20:]); return sg * (E - now) / atr, f"平均{now:.4f} ATR{atr:.4f} 入る{E}"
        now, old = mean(c[-75:]), mean(c[-80:-5]); return sg * (now - old) / atr, f"平均{now:.4f} 5本前{old:.4f} ATR{atr:.4f}"
    if col == "M2":
        n = closed("h4", T); c = [b[3] for b in B["h4"][:n]]; atr = A["h4"][n - 1]; now, old = mean(c[-20:]), mean(c[-25:-5])
        return sg * (now - old) / atr, f"平均{now:.4f} 5本前{old:.4f} ATR{atr:.4f}"
    if col == "M3":
        n = closed("d", T); now = mean([b[3] for b in B["d"][n - 20:n]]); return "○" if sg * (E - now) > 1e-9 else "×", f"日足20本平均{now:.4f} 入る{E}"
    if col == "M6":
        now = mean([r[4] for r in m[-200:]]); return "○" if sg * (E - now) > 1e-9 else "×", f"平均{now:.4f} 入る{E}"
    if col in ("M7", "M8"):
        n = closed("m5", T)
        if col == "M7":
            e = B["m5"][0][3]
            for b in B["m5"][1:n]: e += (b[3] - e) * 2 / 6
            ma = mean([b[3] for b in B["m5"][n - 20:n]]); return "○" if sg * (e - ma) > 1e-9 else "×", f"指数5本{e:.4f} 20本{ma:.4f}"
        ho = hc = None
        for o, h, l, c, *_ in B["m5"][:n]:
            ho = (o + c) / 2 if ho is None else (ho + hc) / 2; hc = (o + h + l + c) / 4
        return "○" if sg * (hc - ho) > 1e-9 else "×", f"平均足始{ho:.4f} 終{hc:.4f}"
    if col == "M11":
        n = closed("d", T); last = A["d"][n - 1]; prior = A["d"][n - 61:n - 1]
        v = 100 * (sum(x < last - 1e-12 for x in prior) + sum(abs(x - last) <= 1e-12 for x in prior) / 2) / len(prior)
        return v, f"ATR{last:.4f} 下の本数{sum(x < last for x in prior)}/{len(prior)}"
    if col == "M12":
        count = {}
        for r in m: count[k_d(r[0])] = count.get(k_d(r[0]), 0) + 1
        today = k_d(T); days = sorted(d for d, c in count.items() if c >= 600 and d < today)[-20:]
        ws = []
        for d in days:
            Td = T - (today - d); w = [r for r in m if r[0] < Td][-1440:]
            ws.append(max(r[2] for r in w) - min(r[3] for r in w))
        now = max(r[2] for r in m[-1440:]) - min(r[3] for r in m[-1440:]); s = sorted(ws); med = (s[9] + s[10]) / 2
        return now / med, f"今{now * 100:.1f}pips まん中{med * 100:.1f}pips"
    if col == "M13":
        n = closed("d", T); k = 0; i = n - 1
        while i >= 19 and sg * (B["d"][i][3] - mean([b[3] for b in B["d"][i - 19:i + 1]])) > 1e-9: k += 1; i -= 1
        return k, f"数え終わりの日{B['d'][i][6]}"
    risk = sg * (E - SL)
    if col == "M14":
        w = [b for b in B["m5"] if b[5] <= T and b[4] >= T - 6 * H]; v = max(abs(b[3] - b[0]) for b in w)
        return v / risk, f"実体{v * 100:.1f}pips SL幅{risk * 100:.1f} 本数{len(w)}"
    w = [r for r in m if r[0] >= T - 120 * MIN]; v = 0.0
    for i in range(len(w)):
        for j in range(i + 1, len(w)):
            x = w[i][2] - w[j][3] if sg > 0 else w[j][2] - w[i][3]
            v = max(v, x)
    return v / risk, f"動き{v * 100:.1f}pips SL幅{risk * 100:.1f}"


LAST20 = set(next(l for l in (Path(__file__).resolve().parents[1] / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if l.startswith("- 20 場面:")).split(":", 1)[1].split())
assert len(LAST20) == 20, "最後に見る 20 場面が読めない"


def main():
    X = list(csv.DictReader(l for l in gzip.open(TAB / "step_ix_m1.csv.gz", "rt") if not l.startswith("#")))
    M = {r["id"]: r for r in csv.DictReader(l for l in gzip.open(TAB / "step_dw7_main.csv.gz", "rt") if not l.startswith("#"))}
    rnd = random.Random(7); bad = 0; only = sys.argv[1:] == ["changed"]
    for col in ("M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M11", "M12", "M13", "M14", "M15"):
        ok = [r for r in X if r[col] not in ("", "分からない") and r["id"] not in LAST20]
        if only:
            ok = [r for r in ok if r[col] != r[col + "_前"]]
            if not ok: continue
            pick = [rnd.choice([r for r in ok if r["向き"] == s]) for s in ("買い", "売り") if any(r["向き"] == s for r in ok)]
            rest = [r for r in ok if r not in pick]
            pick += rnd.sample(rest, min(3 - len(pick), len(rest)))
            print("  ", col, "変わった行", len(ok), "うち売り", sum(r["向き"] == "売り" for r in ok))
        else:
            pick = rnd.sample(ok, 3)
            if col == "M13" and all(r[col] == "0" for r in pick): pick[2] = rnd.choice([r for r in ok if r[col] != "0"])
        for r in pick:
            s = M[r["id"]]; T = dt.datetime.strptime(r["入る時刻_utc"], "%Y-%m-%dT%H:%M"); sg = 1 if r["向き"] == "買い" else -1
            v, how = value(col, T, sg, float(s["入る値段"]), float(s["損切り"]))
            same = v == r[col] if isinstance(v, str) else abs(v - float(r[col])) <= (0.006 if col == "M11" else 2e-4)
            bad += not same
            print(col, r["id"], r["向き"], r["入る時刻_utc"], "表", r[col], "手", v if isinstance(v, str) else round(v, 4), "" if same else "違う", how)
    print("違い", bad)


main()
