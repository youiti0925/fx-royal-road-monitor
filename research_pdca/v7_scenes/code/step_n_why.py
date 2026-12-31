"""実験。観測専用 / READY通知不可 / 売買未使用。手順N: k31_now ○ の行で K36 が ○ にならない理由を列にする。直さない。
python -B step_n_why.py DIR   read.levels の中の分かれ道をそのまま追い直し、役割の線が read.levels と同じになる事を1行ずつ確かめる。"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


L = _load("v7stepl", HERE / "code/step_l_pics.py")
B, S, read, np, pd, I, END = L.B, L.S, L.read, L.np, L.pd, L.I, L.END
STAGES = ["強い抜けが一度も無い(入る向き)", "後で逆向きに強く抜けた", "抜け3回以上(期限切れ)", "抜ける前の止めが2回未満", "抜けた後に終値が10pips超戻した", "今の値段が10pips超反対側"]


def walk(d, T, sg):
    """read.levels と同じ順で水平の線を1本ずつ見て、入る向き sg の役割の線になれない最初の分かれ道を返す。"""
    out = []; n5 = d.n_at("M5", T); o5, h5, l5, c5 = d.arr["M5"]; a5 = d.X["atr"]["M5"]; now = float(c5[n5 - 1])
    for tf in ("H4", "H1", "M15"):
        off = d.off.get(tf, 0); n = d.n_at(tf, T); o, h, l, c = (v[off:n] for v in d.arr[tf]); atr = d.X["atr"][tf][:n - off]; m = len(c); a = max(0, m - read.LEVEL_LOOK[tf])
        T_, L_ = read.pivots(d, tf)
        for P, px in ((T_, h), (L_, l)):
            for q in sorted(P):
                i = q - off
                if not (a <= i and i + read.WING[tf] <= m - 1): continue
                lv = float(px[i]); got, _ = read.v5.touch_events(o, h, l, c, atr, lv, a, m)
                side = np.where(c[a:] > lv + read.Z, 1, np.where(c[a:] < lv - read.Z, -1, 0)); side = side[side != 0]; breaks = int((np.diff(side) != 0).sum())
                known = d.n_at("M5", d.end[tf][off + i + read.WING[tf]]) - 1; hits = {}
                for up in (1, -1):
                    a0 = max(known + 1, 1)
                    if a0 >= n5 - 1: continue
                    op, cl = up * o5, up * c5; thr = up * lv + read.BREAK_ATR * a5[a0:n5 - 1]
                    hit = np.flatnonzero((cl[a0:n5 - 1] >= thr) & (cl[a0:n5 - 1] > op[a0:n5 - 1]) & (cl[a0 + 1:n5] > cl[a0:n5 - 1]) & (cl[a0 - 1:n5 - 2] < thr))
                    for z in hit[::-1]:
                        z = a0 + int(z)
                        if ((up * (c5[z:z + 2] - o5[z:z + 2])) >= read.STRONG * a5[z:z + 2] - read.EPS).any(): hits[up] = z; break
                r = dict(tf=tf, px=lv, bar_t=str(d.end[tf][off + i])[:16], dist=100 * abs(now - lv), breaks=breaks, z=hits.get(sg), before=0, stage=None, role=False)
                if sg not in hits: r["stage"] = 0
                elif -sg in hits and hits[-sg] > hits[sg]: r["stage"] = 1          # 同じ足の時は read と同じく up=1 が先
                elif -sg in hits and hits[-sg] == hits[sg] and sg < 0: r["stage"] = 1
                if sg in hits:
                    z = hits[sg]; mz = d.n_at(tf, d.end["M5"][z - 1]) - off; r["before"] = sum(1 for k, s in got if k < mz and s == -sg)
                    if r["stage"] is None:
                        if breaks >= 3: r["stage"] = 2
                        elif r["before"] < 2: r["stage"] = 3
                        elif (sg * c5[z:n5] < sg * lv - read.BROKE_BACK - read.EPS).any(): r["stage"] = 4
                        elif not sg * (now - lv) >= -read.BROKE_BACK - read.EPS: r["stage"] = 5
                        else: r["role"] = True
                out.append(r)
    return out, now


if __name__ == "__main__":
    folder = Path(sys.argv[1]); m1, c = S.load(folder); assert str(m1.t.max()) < END; d = read.prep(c)
    A = L.table("2y_extra"); N = B.read_csv(HERE / "tables/step_m_items_2y_extra.csv.gz")
    A = A.merge(N[["id", "now_px", "band_lo", "band_hi", "k31_now", "h4_atr_pips"]], on="id"); A = A[A.k31_now == "○"]
    part = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else None          # 何本目 本数(並べて走らせる)
    total = len(A); parts = folder / "n_parts"
    if part: A = A.iloc[part[0]::part[1]]
    elif len(sys.argv) > 2: A = A.iloc[0:0]                                             # join: 控えをまとめるだけ
    rows = []
    for n, r in enumerate(A.itertuples(), 1):
        T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; lo, hi = float(r.band_lo), float(r.band_hi)
        raw = read.levels(d, T, raw=True); x = dict(R=dict(T=str(T)[:19], levels=read.merge(raw)), d=d, sg=sg)
        W, now = walk(d, T, sg)
        mine = sorted((q["tf"], q["px"], q["bar_t"]) for q in W if q["role"]); theirs = sorted((q["tf"], q["px"], q["bar_t"]) for q in raw if q["role"] == sg)
        assert mine == theirs, (r.id, mine, theirs)
        ans, why = I.k36(x); assert ans == r.K36 and why == r.K36_why, (r.id, ans, why, r.K36_why)
        q, first, near = I._role(x); other = [p for p in raw if p["role"] == -sg]
        o = dict(id=r.id, time_utc=r.time_utc, time_jst=r.time_jst, side=r.side, K31=r.K31, K33=r.K33, K36=r.K36, now_px=round(now, 3), band_lo=lo, band_hi=hi, h4_atr_pips=round(near, 1))
        if q is not None:
            assert ans == "まだ"; reason = "まだ: 1ATR内に役割の線はあるが、抜けた後の戻って返しが無い"; cand = q
        elif first is not None:
            reason = "×: 役割の線はあるが遠い(4時間足ATRより先)"; cand = first
        else:
            deep = max((p["stage"] for p in W), default=0); reason = f"×: 役割の線が無い。一番先まで残った線の落ちた所={STAGES[deep]}"; cand = None
        o.update(reason=reason, cand_px="" if cand is None else round(cand["px"], 3), cand_dist_pips="" if cand is None else round(100 * abs(now - cand["px"]), 1),
                 cand_dist_atr="" if cand is None else round(100 * abs(now - cand["px"]) / near, 2), opposite_role_lines=len(other))
        o["levels_n"] = len(W)
        for k, name in enumerate(STAGES): o[f"left_after_{k + 1}"] = sum(p["role"] or p["stage"] > k for p in W)      # 分かれ道 k を通った本数
        broke = [p for p in W if p["z"] is not None]; b = min(broke, key=lambda p: (p["dist"], p["px"])) if broke else None
        o.update(broke_px="" if b is None else round(b["px"], 3), broke_tf="" if b is None else b["tf"], broke_bar_t="" if b is None else b["bar_t"],
                 broke_t="" if b is None else str(d.end["M5"][b["z"]])[:16], broke_dist_pips="" if b is None else round(b["dist"], 1),
                 broke_in_band="" if b is None else ("yes" if lo <= b["px"] <= hi else "no"), broke_fails="" if b is None else ("落ちない(役割の線)" if b["role"] else STAGES[b["stage"]]),
                 broke_breaks="" if b is None else b["breaks"], broke_stops_before="" if b is None else b["before"])
        inband = [p for p in broke if lo <= p["px"] <= hi]; o["broke_in_band_n"] = len(inband)
        m = re.search(r"4時間足の波 [\d.]+\(([^)]+)\)(?:\([^)]*\))?→[\d.]+\(([^)]+)\)", r.K31_why.split(" / 参考")[0])
        o["wave_bars"] = L.ix(d, "H4", m[2]) - L.ix(d, "H4", m[1])
        past = (lo - now) if sg > 0 else (now - hi)                                   # 戻りの向きに帯を越えた幅
        o.update(past_band="yes" if past > 1e-9 else "no", past_band_pips=round(100 * max(past, 0.0), 1))
        inb = [p for p in W if lo <= p["px"] <= hi]; o["inband_levels_n"] = len(inb)          # 帯の中の線だけの分かれ道
        for k in range(len(STAGES)): o[f"inband_left_after_{k + 1}"] = sum(p["role"] or p["stage"] > k for p in inb)
        rows.append(o)
        if n % 10 == 0: print(n, "/", len(A), flush=True)
    if part:
        parts.mkdir(exist_ok=True); pd.DataFrame(rows).to_pickle(parts / f"p{part[0]}.pkl"); raise SystemExit
    R = pd.concat([pd.read_pickle(p) for p in sorted(parts.glob("p*.pkl"))]).sort_values(["time_utc", "side"]).reset_index(drop=True); assert len(R) == total
    head = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順N(追加分の k31_now ○ の行)。勝ち負けは計算していない。\n"
            "# reason=K36 の分かれ道。left_after_1〜6=入る向きで、分かれ道を1つずつ通った水平の線の本数(強い抜けあり→逆の抜けが後に無い→抜け3回未満→前の止め2回以上→終値が戻していない→今の値段が正しい側)。\n"
            "# broke_*=入る向きに強く抜けた事がある水平の線のうち今の値段に一番近い物。past_band=今の値段が帯を戻りの向きに通り過ぎた側か。wave_bars=波の始まりから端までの4時間足の本数。\n")
    (HERE / "tables/step_n_k36why.csv").write_text(head + R.to_csv(index=False))
    print("行", len(R), "K36", R.K36.value_counts().to_dict(), "K33○", int((R.K33 == "○").sum()))
    print(R.reason.value_counts().to_string())
    for k in ["broke_fails", "broke_in_band", "past_band"]: print(k, R[k].value_counts().to_dict())
    print("帯の中に前に抜けた線がある行", int((R.broke_in_band_n > 0).sum()))
    print("帯の中だけの本数の合計", {c: int(R[c].sum()) for c in ["inband_levels_n"] + [f"inband_left_after_{k}" for k in range(1, 7)]})
    print("帯の中に役割の線が残る行", int((R.inband_left_after_6 > 0).sum()), "wave_bars 0〜1本の行", int((R.wave_bars <= 1).sum()))
    print("本数の合計", {c: int(R[c].sum()) for c in ["levels_n"] + [f"left_after_{k}" for k in range(1, 7)]})
    print("線が1本以上残る行", {c: int((R[c] > 0).sum()) for c in [f"left_after_{k}" for k in range(1, 7)]})
    w = pd.to_numeric(R.wave_bars); print("wave_bars 最小/真ん中/最大", w.min(), w.median(), w.max(), "60本超", int((w > 60).sum()))
    p = pd.to_numeric(R.past_band_pips); print("past pips 真ん中(yesのみ)", p[p > 0].median(), "最大", p.max())
    f = R[R.cand_px.astype(str) != ""]; print("遠い行の距離pips 中央", pd.to_numeric(f[f.reason.str.startswith("×")].cand_dist_pips).median(), "ATR倍", pd.to_numeric(f[f.reason.str.startswith("×")].cand_dist_atr).median())
    print("逆向きの役割の線がある行", int((R.opposite_role_lines > 0).sum()))
    print(R[["id", "time_jst", "side", "reason", "broke_fails"]].to_csv(index=False) if False else "")
