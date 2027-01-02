"""点検役の数え直し。入る時までに分かっている事だけ(入った後の値段・勝ち負けは見ない)。例外は、次の1分足の「時刻」だけ(値段は読まない)。"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "small_wave/code"))
import numpy as np, pandas as pd
import data, rules, run, structure as S, candidates as C, values as V
per = pd.read_csv(ROOT / "small_wave/data/entries_by_ladder.csv", encoding="utf-8-sig")
pool = pd.read_csv(ROOT / "small_wave/data/pool.csv", encoding="utf-8-sig")
key = ["ladder", "side", "etype", "form", "time"]
bars = data.load_bars(); ctx = rules.Ctx(bars)
m1 = bars["M1"].t.values
out = []
for name in C.ladders():
    P = C.Pair(bars, name); rows, _ = run.evaluate(bars, ctx, name, {name: P})
    wtf = P.wave; w = bars[wtf]
    for r in rows:
        s, i = r["s"], r["i"]; D = P.D[s]; T = np.datetime64(pd.Timestamp(r["time"]))
        x = {k: r[k] for k in ("ladder", "side", "etype", "form", "time")}
        entry, stop, goal = D.c[i], s * r["stop"], s * r["wave_end"]
        x["next_gap_min"] = (m1[np.searchsorted(m1, T)] - T) / np.timedelta64(1, "m") if np.searchsorted(m1, T) < len(m1) else -1
        if r["form"] == "C2":
            b = rules.second_bottom(D, r)
            x["c2_other_high"] = b is not None and D.h[b:r["low_i"] + 1].max() > D.h[r["a1"]] + 1e-9
        x["wall_first"] = ctx.wall_price(s, T, entry) < goal
        x["touched"] = D.h[r["end_i"] + 1:i + 1].max() >= goal
        n = ctx.closed(wtf, T); d = w.iloc[:n]; d = d if s > 0 else S.mirror(d)
        hi = np.nonzero(S.pivot_flags(d.h.values[-600:], d.l.values[-600:], 5)[0])[0]; h = d.h.values[-600:][hi]
        up = h[h > entry]
        last = up[-1] if len(up) else np.nan                       # 波の足の、いちばん新しい、入る値段より先の高値
        x["last_high_diff"] = abs(last - goal) > 0.002; x["rr_last"] = (last - entry) / (entry - stop); x["rr"] = (goal - entry) / (entry - stop)
        x["shoulder_vs_neck"] = r["form"] == "HS" and D.l[r["hs_p2"]] > s * r["level"] - 0.5 * D.a[i]
        x["d_nd"] = 0
        out.append(x)
f = pd.DataFrame(out); print("組ごとの入り", len(f), len(per))
p = pool.merge(f.drop(columns="rr"), on=key, how="left"); assert len(p) == len(pool) and p.next_gap_min.notna().all()
for nm, q in (("一覧", p), ("組ごと", per.merge(f.drop(columns="rr"), on=key))):
    print("==", nm, len(q))
    print("次の1分足まで1分を超えて空く", int((q.next_gap_min > 0).sum()), "60分以上", int((q.next_gap_min >= 60).sum()), "最大(分)", q.next_gap_min.max())
    print("C2で首より高い山が2つの底の間にある", int(q.c2_other_high.fillna(False).astype(bool).sum()), "/", int((q.form == "C2").sum()))
    print("利確の手前に日足・週足の線かキリ番", int(q.wall_first.sum())); print("入る前に利確の値段に触れていた", int(q.touched.sum()))
    print("いちばん新しい高値が利確と違う", int(q.last_high_diff.sum()), "その時の比<2", int((q.rr_last < 2).sum()), "比の中央値", round(q.rr_last.median(), 2), "今", round(q.rr.median(), 2))
    print("三尊の右肩が首からATR0.5以内", int(q.shoulder_vs_neck.sum()), "/", int((q.form == "HS").sum()))
    lo = q.ladder.isin(["S2", "P15", "S3", "P05"]); print("1時間足が逆(波が30分以下の組)", int((lo & (q.dir_h1 == -1)).sum()), "/", int(lo.sum()))
    print("差2pips超", int((q.spread_pips > 2).sum()))
    print("根拠Bが『三回の底』の入り", int((q.form == "C3").sum()))
cal = pd.read_csv(ROOT / "small_wave/data/calendar.csv", encoding="utf-8-sig", keep_default_na=False)
z = cal[cal.event.isin(["ECB", "BOE"]) & (cal.time_utc != "")]; ev = pd.to_datetime(z.date_utc + " " + z.time_utc).values
no = cal[(cal.time_utc == "") & (cal.date_utc >= "2022") & (cal.date_utc < "2025-07")]
cpi = (pd.to_datetime(no.date_utc + " 08:30").dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)).values
for nm, e in (("ECB・BOE", ev), ("時刻の無いCPI", cpi)):
    for lab, q in (("一覧", pool), ("組ごと", per)):
        print(nm, "の前後60分の入り", lab, sum((abs((e - np.datetime64(pd.Timestamp(t))) / np.timedelta64(1, "m")) <= 60).any() for t in q.time))
# 時刻が世界標準時か: 雇用統計の1分足の値幅
nf = cal[(cal.event == "NFP") & (cal.date_utc >= "2022") & (cal.date_utc < "2025-07")]; t = pd.to_datetime(nf.date_utc + " " + nf.time_utc)
M = bars["M1"].set_index("t"); rg = (M.h - M.l)
print("雇用統計の1分足の値幅の中央値(pips):", {k: round(100 * rg.reindex(t + pd.Timedelta(hours=k)).median(), 1) for k in (-2, -1, 0, 1, 2)})
