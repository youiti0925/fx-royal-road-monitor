"""実験。観測専用 / READY通知不可 / 売買未使用。v6c の入り(../tables/entries_c.csv)の成績を数える。
python -B score_c.py                                   本番。3 つの門が通らなければ何も読まずに止まる -> score/out/
python -B score_c.py --synthetic E.csv P.csv OUTDIR    合成データの点検だけ。3 つともリポジトリの外でなければ止まる
AI の仮定は ASSUMED(REPORT.txt にも出る)。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
ROOT = STUDY.parents[1]
ENTRIES = STUDY / "tables/entries_c.csv"


def outside(p):
    p = Path(p).resolve()
    return p != ROOT and ROOT not in p.parents


SYNTH = None
if len(sys.argv) > 1:
    if sys.argv[1] != "--synthetic" or len(sys.argv) != 5:
        sys.exit(__doc__)
    SYNTH = [Path(a).resolve() for a in sys.argv[2:]]
    if not all(outside(p) for p in SYNTH):
        sys.exit("--synthetic はリポジトリの外のファイルだけ(門は飛ばせない)")
    BANNER = "【合成テスト】45 項目のうち: 数えていない(合成データ。門は呼んでいない。成績ではない)"
    LOOKED = "【合成テスト】絵の点検は呼んでいない"
    print(BANNER, flush=True)
else:
    sys.path.insert(0, str(ROOT / "scripts"))
    import conditions_gate                                  # noqa: E402
    BANNER = conditions_gate.require(STUDY)                 # 最初の出力(45 項目のうち…)
    import study_gate                                       # noqa: E402
    study_gate.require(STUDY)                               # CLAUDE.md: 成績のスクリプトは必ず呼ぶ
    import csv                                              # noqa: E402
    import looked_gate                                      # noqa: E402
    with open(ENTRIES, encoding="utf-8") as _f:             # 名前の列だけ(looked_gate は 1 回ずつの名前を取る)
        _names = [r["name"] for r in csv.DictReader(x for x in _f if not x.startswith("#"))]
    LOOKED = looked_gate.require(STUDY, _names)             # 数える回 = v6c の入り全部

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

HEAD = "実験。観測専用 / READY通知不可 / 売買未使用"
PIP = .01
FLOOR = .004                                                # ask = max(ask, bid + .004)
COST = .5                                                   # pips / 回
YEN_PER_PIP = 100                                           # 1 万通貨
EPS = 1e-9
HOLE_H = 6                                                  # 時間
B_BARS = 12                                                 # 5 分足の本数
YEARS = {"1年目": ("2022-02-11", "2023-02-01"), "2年目": ("2023-02-01", "2024-02-01")}
VARIANTS = {"A": "損切りか利確まで", "B": "勢いが無ければ60分で出る(AIの仮定)"}
ASSUMED = [
    "B(所有者 M468「勢いが無ければ利確/損切り。後で入り直すのは可」の形は AI の仮定): 入った足を含む5分足12本の間に、有利な向きの一番先が損切り幅の1倍に届かなければ、次の5分足の始値で出る。",
    f"データの穴 = 週末(ニューヨーク金曜17時〜日曜17時)を除いて {HOLE_H} 時間より長く分足が無い所。穴の直前の終値で出て「穴」と印を付ける。週末は持ち越す。",
    "損切りは、始値が損切りより悪ければ始値で約定。利確は利確の値段で約定(有利なずれは数えない)。",
    "入る値段は表の entry を使わず、time_utc 以後の最初の分の始値(買い=ask、売り=bid、ask は bid+0.004 以上)で取り直す。time_utc の後6時間以内に分足が無い回は数えない。",
    "入る値段がすでに損切りの向こう、利確の向こう、または利確が無い回は数えない。",
    "持っている間(同じ大きさ)の新しい入りは見送り。分の途中で出た時は、その分の始値の入りも見送り。大小が同じ時刻なら両方数える。A と B は別々に数える。",
    "勝ち = 費用後の pips がプラス。0 以下は負け。年の分け方は入った時刻(UTC)。",
    "条件の「○が×より上」は、両方の年で勝率が上かどうかと、1回あたりの pips が上かどうかを別々に出す。",
]


# ---------------- 値段 ----------------
def load_prices():
    if SYNTH:
        m = pd.read_csv(SYNTH[1], parse_dates=["t"])
    else:
        sys.path.append(str(ROOT / "research_pdca/sheet20/code"))
        import gen                                          # v4/v5/v6 と同じ読み込み(2022-02-11..2024-01-31)
        m = gen.load_m1()
        assert m.t.max() < pd.Timestamp("2024-02-01") and m.t.min() >= pd.Timestamp("2022-02-11")
    assert m.t.is_monotonic_increasing and m.t.is_unique
    return m


def open_minutes(a, b):
    """a から b(UTC)の間で、週末でない分数。"""
    ny = lambda x: x.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    a, b = ny(a), ny(b)
    total = (b - a) / pd.Timedelta("1min")
    fri = a.normalize() - pd.Timedelta(days=(a.dayofweek - 4) % 7) + pd.Timedelta("17h")
    while fri < b:
        total -= max(pd.Timedelta(0), min(b, fri + pd.Timedelta("48h")) - max(a, fri)) / pd.Timedelta("1min")
        fri += pd.Timedelta("7D")
    return total


class Market:
    def __init__(self, m):
        self.t = m.t.values.astype("datetime64[ns]")
        bid = {k: m[f"Bid{k}"].values.astype(float) for k in ("Open", "High", "Low", "Close")}
        ask = {k: np.maximum(m[f"Ask{k}"].values.astype(float), bid[k] + FLOOR) for k in bid}
        self.side = {}
        for sg in (1, -1):                                  # 売りは符号を返して買いと同じに読む
            X, O = (bid, ask) if sg > 0 else (ask, bid)     # X = 出る側, O = 入る側
            self.side[sg] = dict(entry=sg * O["Open"], op=sg * X["Open"], cl=sg * X["Close"],
                                 fav=X["High"] if sg > 0 else -X["Low"], adv=X["Low"] if sg > 0 else -X["High"])
        self.m5 = self.t.astype("datetime64[m]").astype(np.int64) // 5
        gap = np.diff(self.t) > np.timedelta64(HOLE_H, "h")
        self.holes = np.array([i for i in np.flatnonzero(gap)          # 穴の直前の分の番号
                               if open_minutes(pd.Timestamp(self.t[i]) + pd.Timedelta("1min"), pd.Timestamp(self.t[i + 1])) > 60 * HOLE_H], int)


def first(mask):
    return int(np.argmax(mask)) if mask.any() else len(mask)


def sim(M, sg, i0, e, stop, target, variant):
    """符号付きの値段。-> (出た値段, 分の番号, 理由, 始値で出たか)。同じ分は損切り。"""
    S = M.side[sg]
    h = int(np.searchsorted(M.holes, i0))
    end, late = (int(M.holes[h]) + 1, "穴") if h < len(M.holes) else (len(M.t), "データの終わり")
    cut = None
    if variant == "B":
        starts = i0 + 1 + np.flatnonzero(np.diff(M.m5[i0:end]))        # 次の5分足の最初の分
        if len(starts) >= B_BARS:
            k = int(starts[B_BARS - 1])
            if S["fav"][i0:k].max() < e + (e - stop) - EPS: cut = k
    stop_at = end if cut is None else cut
    a = first(S["adv"][i0:stop_at] <= stop + EPS)
    b = first(S["fav"][i0:stop_at] >= target - EPS)
    n = stop_at - i0
    if a < n and a <= b:
        j = i0 + a; o = float(S["op"][j]); gapped = j > i0 and o < stop
        return (o if gapped else stop), j, "損切り", gapped
    if b < n:
        return target, i0 + b, "利確", False
    if cut is not None:
        return float(S["op"][cut]), cut, "時間切れ", True
    return float(S["cl"][end - 1]), end - 1, late, False


# ---------------- 入り ----------------
def read_entries():
    E = pd.read_csv(SYNTH[0] if SYNTH else ENTRIES, comment="#", dtype=str, keep_default_na=False)
    K = [c for c in E.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit()]
    assert len(K) == 45, f"条件の列が {len(K)}(45 のはず)"
    assert E.name.is_unique and set(E["size"]) <= {"BIG", "SMALL"} and set(E.side) <= {"買い", "売り"}
    E["T"] = pd.to_datetime(E.time_utc)
    if not SYNTH:
        assert list(E.name) == _names, "絵の点検の後で表が変わった"
    return E.sort_values(["T", "size", "name"]).reset_index(drop=True), K


def year_of(T):
    return next((y for y, (a, b) in YEARS.items() if pd.Timestamp(a) <= T < pd.Timestamp(b)), "期間の外")


def run(M, E, K, variant):
    free, rows = {}, []
    for r in E.to_dict("records"):
        sg = 1 if r["side"] == "買い" else -1
        o = dict(variant=variant, name=r["name"], size=r["size"], side=r["side"], entry_strategy=r["entry_strategy"], at=r["at"],
                 time_utc=r["time_utc"], year=year_of(r["T"]), status="", outcome="", reason="", entry_fill="", stop=r["stop"],
                 target=r["target"], exit_time_utc="", exit_price="", pips="", yen="", holding_minutes="", flag="",
                 n_maru=sum(r[k] == "○" for k in K), **{k: r[k] for k in K})
        rows.append(o)
        if o["year"] == "期間の外": o["status"] = "期間の外"; continue
        i0 = int(np.searchsorted(M.t, np.datetime64(r["T"]), "left"))
        if i0 >= len(M.t) or M.t[i0] - np.datetime64(r["T"]) > np.timedelta64(HOLE_H, "h"):
            o["status"] = "分足なし"; continue
        t0 = pd.Timestamp(M.t[i0])
        if r["size"] in free and t0 < free[r["size"]]: o["status"] = "見送り(保有中)"; continue
        e = float(M.side[sg]["entry"][i0])
        if not r["target"] or not r["stop"]: o["status"] = "利確か損切りなし"; continue
        stop, target = sg * float(r["stop"]), sg * float(r["target"])
        o["entry_fill"] = round(sg * e, 3)
        if e - stop <= EPS: o["status"] = "損切りの向こうで入る"; continue
        if target - e <= EPS: o["status"] = "利確の向こうで入る"; continue
        price, j, why, at_open = sim(M, sg, i0, e, stop, target, variant)
        t1 = pd.Timestamp(M.t[j])
        pips = round((price - e) / PIP - COST, 2)
        free[r["size"]] = t1 if at_open else t1 + pd.Timedelta("1min")
        o.update(status="数えた", outcome="勝ち" if pips > 0 else "負け", reason=why, exit_time_utc=str(t1), exit_price=round(sg * price, 4),
                 pips=pips, yen=int(round(pips * YEN_PER_PIP)), holding_minutes=int((t1 - t0) / pd.Timedelta("1min")),
                 flag=why if why in ("穴", "データの終わり") else "")
    return pd.DataFrame(rows)


# ---------------- まとめ ----------------
def stats(q):
    v = q.pips.astype(float).values
    n, w = len(v), int((v > 0).sum())
    return dict(trades=n, wins=w, losses=n - w, win_pct=round(100 * w / n, 1) if n else "", pips=round(float(v.sum()), 2),
                yen=int(round(v.sum() * YEN_PER_PIP)))


def summarise(R, K):
    totals, conds, buckets = [], [], []
    for variant, g in R.groupby("variant", sort=False):
        done = g[g.status == "数えた"]
        groups = [("全部", g), ("BIG", g[g["size"] == "BIG"]), ("SMALL", g[g["size"] == "SMALL"])]
        groups += [(f"入り方 {s}", g[g.entry_strategy == s]) for s in sorted(set(g.entry_strategy))]
        for label, q in groups:
            for y in YEARS:
                x = q[q.year == y]
                totals.append(dict(variant=variant, group=label, year=y, **stats(x[x.status == "数えた"]),
                                   skipped_open=int((x.status == "見送り(保有中)").sum()),
                                   not_counted=int((~x.status.isin(["数えた", "見送り(保有中)"])).sum()),
                                   flagged=int((x.flag != "").sum())))
        for k in K:
            rows, win, per = [], [], []
            for y in YEARS:
                a, b = (stats(done[(done.year == y) & (done[k] == mark)]) for mark in ("○", "×"))
                both = a["trades"] > 0 and b["trades"] > 0
                win.append(both and a["wins"] * b["trades"] > b["wins"] * a["trades"])
                per.append(both and a["pips"] / a["trades"] > b["pips"] / b["trades"] + EPS)
                rows.append(dict(variant=variant, id=k, year=y, **{f"maru_{n}": v for n, v in a.items() if n != "losses"},
                                 **{f"batsu_{n}": v for n, v in b.items() if n != "losses"}))
            for row in rows:
                row.update(maru_beats_batsu_winrate_both_years=int(all(win)), maru_beats_batsu_pips_per_trade_both_years=int(all(per)))
            conds += rows
        for y in YEARS:
            x = done[done.year == y]
            for n in sorted(set(x.n_maru)):
                buckets.append(dict(variant=variant, year=y, n_maru=int(n), **stats(x[x.n_maru == n])))
    return pd.DataFrame(totals), pd.DataFrame(conds), pd.DataFrame(buckets)


def line(r):
    if not r.trades:
        return f"0回(保有中で見送り {r.skipped_open}、数えない {r.not_counted})"
    return (f"{r.yen:+,}円 {r.pips:+.1f}pips、{r.trades}回 {r.wins}勝{r.losses}敗 勝率{r.win_pct}%"
            f"(保有中で見送り {r.skipped_open}、数えない {r.not_counted}、穴かデータの終わりで出た {r.flagged})")


def report(T, C, B):
    out = [BANNER, HEAD, LOOKED, f"USDJPY。費用{COST}pips。1万通貨で1pips={YEN_PER_PIP}円。大きい波の目標は週1回、小さい波は1日数回。"]
    weeks = {y: (pd.Timestamp(b) - pd.Timestamp(a)).days / 7 for y, (a, b) in YEARS.items()}
    for v, name in VARIANTS.items():
        out += ["", f"■ {v}: {name}"]
        for r in T[T.variant == v].itertuples():
            rate = f" 週{r.trades / weeks[r.year]:.2f}回" if r.group in ("BIG", "SMALL") else ""
            out.append(f"{r.group} {r.year}: {line(r)}{rate}")
        c = C[C.variant == v].drop_duplicates("id")
        for col, label in (("maru_beats_batsu_winrate_both_years", "勝率"), ("maru_beats_batsu_pips_per_trade_both_years", "1回あたりpips")):
            ids = " ".join(c[c[col] == 1].id)
            out.append(f"2年とも○が×より{label}が上の条件: {ids or 'なし'}")
        for r in B[B.variant == v].itertuples() if len(B) else []:
            out.append(f"○が{r.n_maru}個 {r.year}: {r.trades}回 勝率{r.win_pct}% {r.pips:+.1f}pips")
    out += ["", "条件ごとの比べは45個を並べて見ただけ。偶然でも上になる物が出る。ここから決まりは選ばない。", "", "■ AI の仮定"]
    out += [f"・{a}" for a in ASSUMED]
    return "\n".join(out) + "\n"


def save(df, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# {BANNER}\n# {HEAD}\n")
        df.to_csv(f, index=False)


def main():
    out = SYNTH[2] if SYNTH else HERE / "out"
    E, K = read_entries()
    M = Market(load_prices())
    R = pd.concat([run(M, E, K, v) for v in VARIANTS], ignore_index=True)
    T, C, B = summarise(R, K)
    out.mkdir(parents=True, exist_ok=True)
    for df, name in ((R, "trades_c.csv"), (T, "totals_c.csv"), (C, "conditions_c.csv"), (B, "buckets_c.csv")):
        save(df, out / name)
    (out / "REPORT.txt").write_text(report(T, C, B), encoding="utf-8")
    print(HEAD)
    print("書いた:", out)


if __name__ == "__main__":
    main()
