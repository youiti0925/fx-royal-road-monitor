"""実験。観測専用 / READY通知不可 / 売買未使用。手順DD9: 入った後の1分ごとの記録を、今の場面の表 step_dw7_main の入り方で取り直す。使うのは波形の良かった・悪かったの一覧
(CASEBOOK_PLAN.md)だけで、数えるプログラムには入らない。勝ち負け・割合・合計は出さない。落ちた行(組_合わせ=落ちた)は作らない。
古い記録(step_dd_all_after_*)と入り方(向き・入る時刻・値段・損切り・利確)が同じ行は古い記録をそのまま写し、ほかは step_dd_motion.motion で作る。古い記録は消さない。
出力: tables/step_dd9_after_{0,1,2}.csv.gz(記録)、step_dd9_entries_{0,1,2}.csv.gz(使った入り方と元)、step_dd9_signs_{0,1,2}.csv.gz(印の時刻)
python -B step_dd9.py part K | check K     (K=0,1,2。check は別の書き方で最初の分・最後の分・止まる所を照らす: 作り直した行の全部と、写した行 200)"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = _load("dd9c", HERE / "code/step_dd_c.py"); A, M, np, pd = C.A, C.M, C.np, C.pd
TAB = M.TAB
COLS = ["向き", "入る時刻_utc", "入る値段", "損切り", "利確"]
NPART, SEED, OLD_CHECK = 3, 20270110, 200


def scenes():
    m = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return m[~m["組_合わせ"].str.startswith("落ちた")][["id", "形", *COLS, "組_合わせ"]].reset_index(drop=True)


def old_entries():
    cy = pd.read_csv(TAB / "step_cy_trades.csv.gz", skiprows=1, dtype=str, keep_default_na=False)
    return pd.concat([cy[["id", *COLS]], C.cf_trades()]).set_index("id")


def same(r, old):
    if r["id"] not in old.index: return False
    o = old.loc[r["id"]]
    return o["向き"] == r["向き"] and o["入る時刻_utc"][:16] == r["入る時刻_utc"][:16] and all(abs(float(o[c]) - float(r[c])) <= 5e-4 for c in COLS[2:])


def part(k):
    S = scenes().iloc[k::NPART].to_dict("records"); old = old_entries(); m1 = None
    rec = pd.concat([pd.read_csv(TAB / f"step_dd_all_after_{j}.csv.gz") for j in (0, 1, 2, 3, "cf")]); R = {i: g for i, g in rec.groupby("id", sort=False)}
    sg = pd.read_csv(TAB / "step_dd_signs_after.csv.gz", dtype=str, keep_default_na=False).set_index("id", drop=False)
    out, ent, signs = [], [], []
    for r in S:
        i = r["id"]
        if same(r, old) and i in R:
            D, src = R[i], "古い記録"; n = len(D)
            if i in sg.index: signs.append(sg.loc[i].to_dict())
        else:
            if m1 is None: m1 = M.load_m1()
            rows = M.motion(m1, r)[0]; n = len(rows); src = "作り直し"; signs.append(A.signs(rows, r)); D = None
            if rows:
                D = pd.DataFrame(rows)
                D.insert(1, "min", ((pd.to_datetime(D.pop("time_utc")) - pd.Timestamp(r["入る時刻_utc"])).dt.total_seconds() // 60).astype("int32"))
                D["pl_R"] = D.pl_R.round(2); D["best_R"] = D.best_R.round(2)
        if D is not None: out.append(D)
        ent.append(dict({c: r[c] for c in ["id", "形", *COLS, "組_合わせ"]}, 元=src, 記録の分数=n))
    rec_cols = list(rec.columns)
    pd.concat(out)[rec_cols].to_csv(TAB / f"step_dd9_after_{k}.csv.gz", index=False, compression=A.GZ)
    E = pd.DataFrame(ent); E.to_csv(TAB / f"step_dd9_entries_{k}.csv.gz", index=False, compression=A.GZ)
    pd.DataFrame(signs, columns=list(sg.columns)).to_csv(TAB / f"step_dd9_signs_{k}.csv.gz", index=False, compression=A.GZ)
    print("part", k, "場面", len(E), E.元.value_counts().to_dict(), "記録0分", int((E.記録の分数 == 0).sum()), E.元[E.記録の分数 == 0].value_counts().to_dict())


# ---- 別の書き方の照らし(motion も load_m1 も使わない) ----
def raw_m1():
    f = [pd.read_csv(M.ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"]) for y in (2022, 2023, 2024)]
    x = pd.concat(f); x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); x = x[x.t < "2024-02-01"].drop_duplicates("t").sort_values("t")
    return {c: x[c].to_numpy() for c in x.columns if c != "DateTime"}


def walk(m, r):
    """-> (分の一覧, 最後のもうけ, 止まった訳, 見た足の時刻)。1 本ずつ前から見る。"""
    buy = r["向き"] == "買い"; t0 = np.datetime64(r["入る時刻_utc"][:16], "ns"); px, sl, tp = (float(r[c]) for c in COLS[2:])
    i = int(np.searchsorted(m["t"], t0, "left")); mins, last, why, seen = [], None, "データの終わり", [t0]
    while i < len(m["t"]):
        if len(mins) == 1440: why = "1440本で打ち切り"; break
        hi, lo, cl = (m[("Bid" if buy else "Ask") + k][i] for k in ("High", "Low", "Close"))
        seen.append(m["t"][i])
        if (lo <= sl or hi >= tp) if buy else (hi >= sl or lo <= tp): why = "損切りか利確に着く足の手前"; break
        mins.append(int((m["t"][i] + np.timedelta64(1, "m") - t0) / np.timedelta64(1, "m"))); last = (cl - px) / (px - sl) if buy else (px - cl) / (sl - px); i += 1
    return mins, last, why, seen


def check(k):
    E = pd.concat([pd.read_csv(TAB / f"step_dd9_entries_{j}.csv.gz", dtype={c: str for c in COLS}) for j in range(NPART)])
    assert E.id.is_unique and set(E.id) == set(scenes().id)
    old = E[(E.元 == "古い記録")]
    pick = pd.concat([E[E.元 == "作り直し"], old.iloc[np.random.RandomState(SEED).choice(len(old), OLD_CHECK, replace=False)]]).iloc[k::NPART]
    rec = pd.concat([pd.read_csv(TAB / f"step_dd9_after_{j}.csv.gz", usecols=["id", "min", "pl_R"]) for j in range(NPART)]); R = {i: g for i, g in rec.groupby("id", sort=False)}
    m = raw_m1(); bad, why_n = [], {}; holes = {}
    for r in pick.to_dict("records"):
        mins, last, why, _ = walk(m, r); g = R.get(r["id"]); got = [] if g is None else g["min"].tolist()
        if mins != got or (mins and abs(round(last, 2) - g.pl_R.iat[-1]) > 0.0101): bad.append((r["id"], r["元"], mins[:1], got[:1], mins[-1:], got[-1:], len(mins), len(got)))
        why_n[(r["元"], why)] = why_n.get((r["元"], why), 0) + 1
    for r in E.iloc[k::NPART].to_dict("records"):                       # 穴をまたぐ行は全部の場面で数える(入る時刻から止まる足まで、1 分足の間が 60 分より長い所)
        seen = walk(m, r)[3]; gap = [(a, b) for a, b in zip(seen, seen[1:]) if b - a > np.timedelta64(60, "m")]
        week = [pd.Timestamp(a).dayofweek == 4 and b - a < np.timedelta64(60, "h") for a, b in gap]
        h = dict(週末をまたぐ=any(week), 週末でない穴をまたぐ=any(not w for w in week), 穴20230630から0709=any(a < np.datetime64("2023-07-09") and b > np.datetime64("2023-06-30T21:00") and b - a > np.timedelta64(60, "h") for a, b in gap))
        for n, v in h.items(): holes[n] = holes.get(n, 0) + bool(v)
    p = Path(__file__).resolve().parents[3]
    print("check", k, "照らした", len(pick), pick.元.value_counts().to_dict(), "違い", len(bad), bad[:5])
    print("止まり方", why_n)
    print("穴", holes, "(場面", len(E.iloc[k::NPART]), ")")
    assert not bad


if __name__ == "__main__":
    {"part": part, "check": check}[sys.argv[1]](int(sys.argv[2]))
