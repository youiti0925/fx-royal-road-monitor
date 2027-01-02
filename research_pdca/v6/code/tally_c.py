"""実験。観測専用 / READY通知不可 / 売買未使用。v6c の表(入りの本数と判定だけ。勝ち負け・出方は計算しない)。
python -B tally_c.py DIR  (DIR/T, DIR/TG, DIR/TGD に v6c.py scan の結果)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6c                                                   # noqa: E402
from v6c import v6, v6b, np, pd, Z, EPS, OUT_PIPS            # noqa: E402
import tally_b                                               # noqa: E402

tally = tally_b.tally; T = tally.T
STOPS = v6b.STOPS
ORDER = tally_b.ORDER
EXTRA = ["fall_pips", "fall_bars", "signal_utc", "entry_time_utc", "dirD", "dirH4", "dirH1", "k23_line", "k23_touches", "k23_breaks", "k23_f", "k36_role",
         "k38_name", "k38_break", "k39_name", "k41_names", "k01_text", "k02_text", "k05_text", "k06_fall"]


def load(folder):
    M = tally_b.read(folder, "mom").sort_values(["time_utc", "size", "cid", "k"]).reset_index(drop=True)
    M["stopped_by"] = M[STOPS].apply(lambda r: ";".join(g for g in STOPS if not r[g]), axis=1)
    M["o"] = M.strategy.map(ORDER); M["ab"] = M.chase.abs()
    return M


def old_keep(M):
    ok = M[M.stopped_by == ""]
    return ok.sort_values(["time_utc", "o", "ab", "cid"]).drop_duplicates(["size", "sg", "time_utc"])


def new_keep(c, M):
    """同じ5分足の大小は1行。同じ線(±3pips)は、値段が線の帯から10pipsより離れて戻るまで1回だけ。-> (keep の index, 大きさ, 見送りの理由)"""
    ok = M[M.stopped_by == ""].sort_values(["k", "o", "ab", "size", "cid"])
    sizes, why, kept = {}, {}, []
    for (k, sg), g in ok.groupby(["k", "sg"], sort=True):
        lead = None
        for i, r in g.iterrows():
            if lead is not None:
                why[i] = "同じ足の重なり"; continue
            L = sg * r["line"]
            prev = next((p for p in reversed(kept) if p[1] == sg and abs(p[2] - r["line"]) <= Z + EPS), None)
            if prev is not None:
                px = (c.d.h if sg > 0 else -c.d.l)[prev[0] + 1:int(k) + 1]
                if not (px > max(L, sg * prev[2]) + Z + OUT_PIPS + EPS).any():
                    why[i] = "同じ線の同じ訪れ"; continue
            lead = i; kept.append((int(k), sg, float(r["line"])))
            sizes[i] = "+".join(sorted(set(g["size"])))
    return list(sizes), sizes, why


def table(X):
    O = tally_b.table(X)
    for a in EXTRA: O[a] = X[a]
    O.insert(2, "sizes", X.sizes)
    return O


def main(folder):
    m1, c = v6.load_all()
    A = load(Path(folder) / "TGD")
    funnel = []
    base = pd.read_csv(T / "entries_b.csv", comment="#")
    cnt = lambda E: dict(entries=len(E), buy=int((E.sg > 0).sum()), sell=int((E.sg < 0).sum()), big=int((E["size"] == "BIG").sum()), small=int((E["size"] == "SMALL").sum()))
    funnel.append(dict(step="v6b(元)", **cnt(base)))
    for name, d_ in (("1 折り返しの合図", "T"), ("2 線は K23 を満たす物だけ", "TG")):
        funnel.append(dict(step=name, **cnt(old_keep(load(Path(folder) / d_)))))
    keep, sizes, _ = new_keep(c, load(Path(folder) / "TG"))
    funnel.append(dict(step="3 重なりの整理(大小同じ足は1行・線の1訪れ1回)", **cnt(load(Path(folder) / "TG").loc[keep])))
    keep, sizes, why = new_keep(c, A)
    funnel.append(dict(step="4 向き M166 と K06 の温め", **cnt(A.loc[keep])))
    A["result"] = np.where(A.stopped_by != "", "見送り", "同じ分の重なり"); A.loc[keep, "result"] = "入る"
    for i, w in why.items(): A.loc[i, "result"] = w
    A["sizes"] = A["size"]; A.loc[list(sizes), "sizes"] = pd.Series(sizes)
    E = A[A.result == "入る"].sort_values(["time_utc", "size"])
    A["name_"] = ""; A.loc[E.index, "name_"] = [f"C{i + 1:03d}" for i in range(len(E))]
    E = A.loc[E.index]
    tally.save(T / "entries_c.csv", table(E).to_dict("records"))
    tally.save(T / "all_moments_c.csv", table(A).to_dict("records"))
    tally.save(T / "funnel_c.csv", funnel)
    W = tally_b.weeks()
    freq, st, by, rec = [], [], [], []
    for size in ("BIG", "SMALL", "両方"):
        m = A if size == "両方" else A[A.sizes.str.contains(size)]
        e = m[m.result == "入る"]
        for y, a, b in (("全体", "2022-02-11", "2024-02-01"), ("2022", "2022-02-11", "2023-01-01"), ("2023", "2023-01-01", "2024-01-01"), ("2024年1月", "2024-01-01", "2024-02-01")):
            sel = lambda x: x[(x.time_utc >= a) & (x.time_utc < b)]
            wk = (pd.Timestamp(b) - pd.Timestamp(a)).days / 7; ee = sel(e)
            freq.append(dict(size=size, year=y, entries=len(ee), per_week=round(len(ee) / wk, 2), per_day=round(len(ee) / wk / 5, 2),
                             target=dict(BIG="週1回ほど", SMALL="1日数回", 両方="")[size], buy=int((ee.sg > 0).sum()), sell=int((ee.sg < 0).sum())))
        st.append(tally_b.stats(e, "入る", size))
        row = dict(size=size, moments=len(m)); alive = m
        for g in STOPS:
            row[f"{g}_alone"] = int((m[g] == 0).sum()); alive = alive[alive[g] == 1]; row[f"after_{g}"] = len(alive)
        row.update(dup_removed=len(alive) - len(e), entries=len(e)); by.append(row)
    for i in range(1, 70):
        col = f"ans_K{i:02d}"
        if col not in A: continue
        row = dict(id=f"K{i:02d}", stops="止める" if f"K{i:02d}" in STOPS or i == 23 else "記録")
        for nm, x in (("entries", E), ("moments", A)):
            for a, mk in (("yes", "○"), ("no", "×"), ("unknown", "？"), ("na", "-")): row[f"{nm}_{a}"] = int((x[col] == mk).sum())
        rec.append(row)
    tally.save(T / "frequency_c.csv", freq); tally.save(T / "stop_stats_c.csv", st); tally.save(T / "stopped_by_c.csv", by); tally.save(T / "answers_c.csv", rec)
    Q = ["勝った時に揃っていた物", "負けた時に欠けていた物", "入るべきでなかった条件", "損切りの位置が悪い", "入る位置が悪い", "上位足に逆らった", "ファンダに逆らった", "線や根拠がなかった"]
    tally.save(T / "review_c.csv", [dict(name=n, **{q: "" for q in Q}, note="成績を数える時に記入") for n in E.name_])
    mo = E.assign(month=E.time_utc.str[:7]).groupby(["month", "sg"]).size().unstack(fill_value=0)
    mo = mo.reindex([x.strftime("%Y-%m") for x in v6.MONTHS], fill_value=0).rename(columns={1: "buy", -1: "sell"})
    tally.save(T / "months_c.csv", mo.reset_index(names="month").to_dict("records"))
    print(pd.DataFrame(funnel).to_string(index=False)); print(pd.DataFrame(freq).to_string(index=False)); print(pd.DataFrame(st).T.to_string())
    print(pd.DataFrame(by).T.to_string()); print(mo.to_string())
    print(pd.DataFrame(rec).to_string(index=False))
    print("K23 3回以上の線の入り", int(((E.cid.str[2] == "F") & (E.k23_touches >= 3)).sum()), "線の入り", int((E.cid.str[2] == "F").sum()))
    print("大小両方", int((E.sizes == "BIG+SMALL").sum()), "A_time×", int((E.A_time == 0).sum()), "fall pips median", E.fall_pips.median(), "bars median", E.fall_bars.median())
    print(E.strategy.value_counts().to_dict(), E.k38_name.value_counts().to_dict(), E.k39_name.value_counts().to_dict())


if __name__ == "__main__":
    main(sys.argv[1])
