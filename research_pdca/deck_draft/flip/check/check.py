"""別の人の点検。値段は判断の時まで。勝ち負け、利確・損切りに届いたかは見ない。作った人の find.py は行を出すためだけに使い、確かめは自分の式。"""
import sys, csv, json
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code"))
import data, find as F
LAD = {"big": ("H4", "M15"), "small": ("H1", "M5")}


def piv(x, up):
    """左右5本の山(up)か谷。左は厳しく、右は同じ値を許す(作った人と同じ扱い)。"""
    x = x if up else -x
    s = pd.Series(x)
    left = s.shift(1).rolling(5).max().values
    right = s[::-1].shift(1).rolling(5).max()[::-1].values
    return (x > left) & (x >= right)


def direction(d):
    """M166 を自分で書いた物。押し安値 = 直近の端(最高値)より前の、最後の谷。山と谷が続いたら端の方を残す。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    H, L = piv(h, True), piv(l, False)
    seq = []; st = 0; ex = None; out = np.zeros(len(d), int)
    for i in range(len(d)):
        j = i - 5
        if j >= 0:
            new = [(1, h[j])] * bool(H[j]) + [(-1, l[j])] * bool(L[j])
            for k, v in new:
                if seq and seq[-1][0] == k:
                    if k * v > k * seq[-1][2]: seq[-1] = (k, j, v)
                else: seq.append((k, j, v))
        lh = [x for x in seq[-400:] if x[0] == 1]; ll = [x for x in seq[-400:] if x[0] == -1]
        if st == 0:
            if lh and c[i] > lh[-1][2]: st, ex = 1, i
            elif ll and c[i] < ll[-1][2]: st, ex = -1, i
        elif st == 1:
            if h[i] > h[ex]: ex = i
            q = [x for x in ll if x[1] < ex]
            if q and c[i] < q[-1][2]: st, ex = -1, ex + int(np.argmin(l[ex:i + 1]))
        else:
            if l[i] < l[ex]: ex = i
            q = [x for x in lh if x[1] < ex]
            if q and c[i] > q[-1][2]: st, ex = 1, ex + int(np.argmax(h[ex:i + 1]))
        out[i] = st
    return out


def main():
    bars = data.build("USDJPY", ["M5", "M15", "H1", "H4", "D"])
    m1 = bars["M1"]; mt = m1.t.values
    # 抜けている週
    d = pd.Series(m1.t.dt.floor("D").unique()); g = d.diff().dt.days
    print("空き(5日以上):", [(str(a.date()), int(x)) for a, x in zip(d, g) if x >= 5])
    res = []; allrows = {}
    for n, (hi, en) in LAD.items():
        L = F.Ladder(bars, hi, en); own = direction(L.H); owne = direction(L.E)
        print(n, "向き 自分の式と違う上位足の本数", int((own != L.hdir).sum()), "/", len(own), "入る足", int((owne != L.edir).sum()), "/", len(owne))
        He = L.H.end.values
        for t in "abc":
            rows, fun = L.run(t, F.P); allrows[t, n] = rows
            r0 = pd.read_csv(HERE.parent / "tables" / f"entries_{dict(a='a_role_reversal',b='b_granville3',c='c_bandwalk_dow')[t]}_{n}.csv", encoding="utf-8-sig")
            c = dict(type=t, ladder=n, entries=len(rows), csv_rows=len(r0), csv_same=int((r0.decision_time.tolist() == [r["decision_time"] for r in rows])))
            A = {s: L.arr["E", s] for s in (1, -1)}
            dec = pd.to_datetime([r["decision_time"] for r in rows]).values
            nh = np.searchsorted(He, dec, side="right") - 1
            s = np.array([r["_s"] for r in rows])
            c["dir_wrong"] = int((own[nh] != s).sum())
            c["dup_time_side"] = len(rows) - len({(r["decision_time"], r["side"]) for r in rows})
            stop_hit = tgt_seen = unconf = unconf_rr = lvl = 0; arc = []; mid = []; near = []; bfail = 0; t1fast = 0; before_above = 0; agree=0
            flags = []
            for k, r in enumerate(rows):
                a, i, sg = A[r["_s"]], r["_i"], r["_s"]
                e1 = np.searchsorted(mt, dec[k]); e0 = np.searchsorted(mt, a.end[r["_low"]])
                seg = (m1.l.values if sg > 0 else -m1.h.values)[e0:e1]
                if len(seg) and seg.min() <= sg * r["stop"] + 1e-9: stop_hit += 1
                # 利確の線: 上位足の、まだ確定していない直近の端が、値段と利確の間にあるか
                Hh = L.arr["H", sg]; m = nh[k]; q = r["_q"]
                pr, tg, sp = sg * r["price"], sg * r["target"], sg * r["stop"]
                # 今の押しが始まった頂点 = 直近10本の上位足(と作りかけの足)の高値
                part = (m1.h.values if sg > 0 else -m1.l.values)[np.searchsorted(mt, He[m]):e1]
                top5 = max([Hh.h[m - 4:m + 1].max()] + ([part.max()] if len(part) else []))
                f = pr < top5 < tg - 1e-9
                unconf += f; bad = f and (top5 - pr) / (pr - sp) < 2; unconf_rr += bad
                flags.append(bool(bad))
                if t == "a":
                    b, line = r["_brk"], sg * r["line"]; at = a.a[b]
                    if not (a.c[b] > line + .3 * at - 2e-5 and a.c[b - 1] <= line + .3 * at + 2e-5): bfail += 1
                    if (a.c[b + 1:i + 1] < line - .3 * a.a[b + 1:i + 1] - 2e-5).any(): bfail += 1
                    arc.append((a.h[b:r["_touch1"]].max() - line) / at); t1fast += r["_touch1"] <= b + 3
                    mid.append((a.h[r["_touch1"] + 1:r["_touch2"]].max() - line) / at if r["_touch2"] > r["_touch1"] + 1 else np.nan)
                    before_above += (a.c[max(0, r["_first"] - 50):r["_first"]] > line + .3 * at).any()
                    # K23: 上位足でも引ける線か(上位足の確定した山が線±0.5入る足ATRに2つ以上、判断前)
            c.update(stop_touched_m1=stop_hit, recent_extreme_before_target=unconf, of_which_rr_to_it_under2=unconf_rr)
            if t == "a":
                c.update(break_or_intact_fail=bfail, touch1_within3bars_of_break=t1fast, arc_under_1atr=int((np.array(arc) < 1).sum()), arc_median=round(float(np.median(arc)), 2),
                         rise_between_touches_under_1atr=int((np.array(mid) < 1).sum()), closes_above_line_in_50_bars_before=int(before_above))
            c["entry_dow_agrees"] = sum(r["entry_tf_dow_agrees"] for r in rows)
            if t == "c":
                sq = []
                for r in rows:
                    a = A[r["_s"]]; i = r["_i"]
                    w = pd.Series(a.c[i - 60:i + 1]).rolling(20).std(ddof=0).values
                    sq.append(w[-1] > w[-6])
                c["bandwidth_wider_than_5bars_ago"] = int(sum(sq))
            # 修正した数
            def cnt(keep):
                k = [r for r, z in zip(rows, keep) if z]
                return f"{len(k)}/{F.opportunities(k)}/週{len(k)/bars['weeks']:.2f}/日{len(k)/bars['days']:.2f}"
            c["fix_recent_extreme"] = cnt([not z for z in flags])
            c["fix_plus_entry_dow"] = cnt([not z and r["entry_tf_dow_agrees"] for z, r in zip(flags, rows)])
            res.append(c); print(json.dumps(c, ensure_ascii=False, default=int), flush=True)
    # 値を直した数え直し: 損切りの余白 0.5ATR(所有者 M164 の数)
    fix = []
    for n, lad in LAD.items():
        L = F.Ladder(bars, *lad)
        for t in "abc":
            for name, p in {"buf0.5": dict(buf=.5), "buf0.5+1回目": dict(buf=.5, touch_no=1), "buf0.5+押し安値": dict(buf=.5, stop_b="dow"),"buf0.5+all": dict(buf=.5,target="all")}.items():
                if ("1回目" in name and t != "a") or ("押し安値" in name and t != "b"): continue
                rows, _ = L.run(t, dict(F.P, **p))
                out = []
                He = L.H.end.values
                for r in rows:
                    sg = r["_s"]; w = np.datetime64(r["decision_time"]); m = np.searchsorted(He, w, side="right") - 1
                    Hh = L.arr["H", sg]; part = (m1.h.values if sg > 0 else -m1.l.values)[np.searchsorted(mt, He[m]):np.searchsorted(mt, w)]
                    top = max([Hh.h[m - 4:m + 1].max()] + ([part.max()] if len(part) else []))
                    pr, sp = sg * r["price"], sg * r["stop"]
                    if not (pr < top < sg * r["target"] - 1e-9 and (top - pr) / (pr - sp) < 2): out.append(r)
                W, D = bars["weeks"], bars["days"]
                row = dict(type=t, ladder=n, change=name)
                for lab, k in (("only", rows), ("recent_extreme", out), ("recent_extreme_and_entry_dow", [r for r in out if r["entry_tf_dow_agrees"]])):
                    row.update({lab: len(k), lab + "_opp": F.opportunities(k), lab + "_week": round(len(k) / W, 2), lab + "_day": round(len(k) / D, 2),
                      lab+"_higher_opp": len({(r["side"], r["higher_pullback_low_time"]) for r in k})})
                fix.append(row); print(row, flush=True)
    pd.DataFrame(res).to_csv(HERE / "check.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(fix).to_csv(HERE / "recount.csv", index=False, encoding="utf-8-sig")
    # 未来の値を乱数に差し替える(6件、型と組ごとに1件、種 777)
    rng = np.random.default_rng(777); base = data.read_m1("USDJPY"); orig = data.read_m1; la = []
    KEY = [k for k in allrows["a", "big"][0] if k not in ("_q",)]
    for (t, n), rows in allrows.items():
        r = rows[int(rng.integers(len(rows)))]; w = pd.Timestamp(r["decision_time"])
        fake = base.copy(); z = (fake.t >= w).values; u = rng.uniform(100, 165, (z.sum(), 4))
        fake.loc[z, "o"] = u[:, 0]; fake.loc[z, "c"] = u[:, 1]; fake.loc[z, "h"] = u.max(1); fake.loc[z, "l"] = u.min(1)
        data.read_m1 = lambda pair, cut=None: fake
        b2 = data.build("USDJPY", list(LAD[n])); data.read_m1 = orig
        x = [json.dumps({k: q[k] for k in KEY}, default=str) for q in F.Ladder(b2, *LAD[n]).run(t, F.P)[0] if pd.Timestamp(q["decision_time"]) <= w]
        y = [json.dumps({k: q[k] for k in KEY}, default=str) for q in rows if pd.Timestamp(q["decision_time"]) <= w]
        la.append(dict(type=t, ladder=n, decision=str(w), rows=len(y), same=x == y)); print(la[-1], flush=True)
    pd.DataFrame(la).to_csv(HERE / "lookahead.csv", index=False)


if __name__ == "__main__":
    main()
