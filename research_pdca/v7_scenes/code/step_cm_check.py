"""実験。観測専用 / READY通知不可 / 売買未使用。手順CM: まとめた表 tables/step_cm_trades.csv.gz の点検 (a)〜(h)。勝ち負けは数えない。
python -B step_cm_check.py [表の名前]  -> tables/step_cm_check.csv と画面。1つでも落ちると終わりの値が1。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
sp = importlib.util.spec_from_file_location("cmm", HERE / "code/step_cm_merge.py"); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
pd, rd, ITEMS, OK, NG = M.pd, M.rd, M.ITEMS, M.OK, M.NG
VOCAB = M.CD.VOCAB


def main(name="step_cm_trades.csv.gz"):
    R = rd(name).set_index("id", drop=False); basef = M.pick("数える表"); old = rd(basef).set_index("id", drop=False)
    entry = R["入る時刻_utc"].str[:16]; out = []

    def add(check, item, ok, n, detail=""):
        out.append(dict(check=check, item=item, result="通る" if ok else "落ちる", n=n, detail=detail))

    # a, b
    for k in ITEMS:
        n = int((R[k] == "").sum()); add("a 答えがある", k, n == 0, n)
        bad = R[k][(R[k] != "") & ~R[k].isin(VOCAB)].value_counts(); add("b 決まった字", k, bad.empty, int(bad.sum()), str(bad.to_dict()) if len(bad) else "")
    # c
    sg = R["向き"].map({"買い": 1, "売り": -1}); E, s, t = (pd.to_numeric(R[c], errors="coerce") for c in ("入る値段", "損切り", "利確"))
    risk, gain = sg * (E - s), sg * (t - E)
    want = pd.Series([("置けない" if pd.isna(r + g) else OK if r > 0 and g / r >= 2 - 1e-9 else NG) for r, g in zip(risk, gain)], index=R.index)
    d = want != R.K56; add("c K56 を行の値段で計算し直す", "K56", not d.any(), int(d.sum()), f"表→計算 {pd.Series(list(zip(R.K56[d], want[d])), dtype=object).value_counts().to_dict()} 例 {list(R.index[d][:5])}")
    # d  数える表が CV の時は、別の表(step_cv_stops)の新しい損切りとも比べ、K52〜K54 を行の損切りから計算し直す
    seen = pd.to_numeric(R["答えが見た損切り"], errors="coerce"); cv = basef.startswith("step_cv")
    other = pd.to_numeric(rd("step_cv_stops.csv.gz").set_index("id").stop_s6.reindex(R.index), errors="coerce") if cv else s
    for k in ("K52", "K53", "K54"):
        diff = seen.notna() & ((seen - s).abs() > 0.0005); none = seen.isna(); off = other.notna() & ((other - s).abs() > 0.0005)
        add("d 見た損切り=行の損切り", k, not diff.any() and not none.any() and not off.any(), int(diff.sum()),
            f"違う行{int(diff.sum())} 見た値段が分からない行{int(none.sum())}(三角{int((none & (R['形'] == 'c')).sum())}) 別の表(stops)と違う{int(off.sum())} stopsに無い{int(other.isna().sum())}")
    if cv:
        ba = pd.concat([rd(f"step_ba_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
        bad = []; n = 0
        for i in R.index[(R["形"] != "c") & (R.K53.isin([OK, NG]))]:
            z = ba.loc[i]; g = 1 if R.at[i, "向き"] == "買い" else -1; st = float(R.at[i, "損切り"]); o = g * (float(z.line_now) - st); n += 1
            if z.rep_type == "1": yes = o >= .5 * float(z.atr_m5_pips) / 100 - 6e-4
            elif z.rep_type == "4": yes = o > 1e-6
            elif z.rep_type == "2": yes = g * (float(R.at[i, "K54_swing_px"]) - st) > 1e-9
            else: yes = g * (float(z.k53_right_px) - st) > 1e-6
            if (OK if yes else NG) != R.at[i, "K53"]: bad.append(i)
        add("d K53 を行の損切りで計算し直す", "K53", not bad, len(bad), f"{n}行を計算。違う{len(bad)} {bad[:5]}")
    # e
    it = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    scene = it.time_utc.reindex(R.index).str[:16]; m = scene.notna(); late = int((scene[m] > entry[m]).sum())
    add("e 時刻", "場面の時刻の表(線の行)", late == 0, late, "表の作りの上の時刻。行ごとの記録ではない")
    known = []
    rec = {"K24": (rd(M.pick("CC_K24")).set_index("id"), ["touch_t", "first_t", "last_t", "back_t", "brk_t"]),
           "K40": (rd("step_bs_k40.csv.gz").set_index("id"), ["K40_candle_t"])}
    for k, (tab, cols) in rec.items():
        cols = [c for c in cols if c in tab.columns]
        if not cols: continue
        known.append(k); j = tab.reindex(R.index)[cols].fillna("")
        latest = j.apply(lambda r: max([v[:16].replace(" ", "T") for v in r if v[:2] == "20"], default=""), axis=1)
        n = int(((latest != "") & (latest > entry)).sum()); add("e 時刻", k, n == 0, n, f"記録のある行{int((latest != '').sum())} 列{cols}")
    for k in ("K47", "K48", "K49", "K50"):
        n = int((R["K47_50の時刻"] > entry).sum()); add("e 時刻", k, n == 0, n, "作り直しに使った時刻"); known.append(k)
    out.append(dict(check="e 時刻", item="行ごとの時刻の記録が無い項目", result="分からない", n=len(ITEMS) - len(known), detail=" ".join(k for k in ITEMS if k not in known)))
    # f
    src = rd(name.replace("trades.csv.gz", "sources.csv")); src = src[src.kind == "項目の元"]
    assert list(R.index) == list(old.index)
    for k in ITEMS:
        d = R[k] != old[k]
        if d.any():
            why = " ; ".join(f"{r.file}({r.rows})" for r in src[(src.name == k) & (src.file != basef)].itertuples())
            tr = pd.Series([f"{a or '空'}→{b or '空'}" for a, b in zip(old[k][d], R[k][d])]).value_counts().to_dict()
            add("f 数える表との違い", k, True, int(d.sum()), f"{tr} / 元: {why}")
    # g
    for k in ITEMS:
        v = R[k].value_counts()
        if len(v) == 1 or set(v.index) <= {OK} or set(v.index) <= {NG}: add("g 1種類の答えだけ", k, False, int(v.sum()), str(v.to_dict()))
    # h
    v = R["数える組"].value_counts().to_dict(); w = old["数える組"].value_counts().to_dict(); add("h 数が数える表と同じ", "数える組", v == w, len(R), f"{basef} 行{len(R)} {v}")
    for c in ("id", "入る時刻_utc", "入る値段", "損切り", "利確", "数える組"):
        n = int((R[c] != old[c]).sum()); add("h 行と値段が数える表と同じ", c, n == 0, n)
    O = pd.DataFrame(out); O.to_csv(TAB / "step_cm_check.csv", index=False)
    for chk, g in O.groupby("check", sort=False):
        bad = g[g.result == "落ちる"]
        print(f"[{chk}] {'落ちる' if len(bad) else '通る'} ({len(g)}件中 落ち{len(bad)})")
        for r in (g if chk.startswith(("f", "e", "h 数")) else bad).itertuples(): print("   ", r.item, r.n, r.detail[:330])
        if chk.startswith("d"): print("   ", [(r.item, r.n, r.detail) for r in g.itertuples()])
    return int((O.result == "落ちる").any())


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
