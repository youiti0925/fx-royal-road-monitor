"""実験。観測専用 / READY通知不可 / 売買未使用。v6c の入り(<調査フォルダ>/tables/entries_c.csv)の成績を数える。
python -B score_c.py [--study DIR] [--names a,b|@file] [--draw]
    本番。3 つの門が通らなければ何も読まずに止まる -> score/out/
    --study  門を通し、入りの表を読む調査フォルダ(research_pdca の下。無ければ score/ の 1 つ上)
    --names  数える入りの名前(looked_gate にはこの名前を渡し、この回だけを数える。無ければ表の全部)
    --draw   まとめは出さず、出方の絵だけ描く(数える前に目で確かめる)-> score/out/exit_pics/
python -B score_c.py --synthetic E.csv P.csv OUTDIR [--names ...] [--draw]
    合成データの点検だけ。3 つともリポジトリの外でなければ止まる
AI の仮定は ASSUMED(REPORT.txt にも出る)。"""
import argparse
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def outside(p):
    p = Path(p).resolve()
    return p != ROOT and ROOT not in p.parents


AP = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
AP.add_argument("--synthetic", nargs=3, metavar=("E", "P", "OUT"))
AP.add_argument("--study")
AP.add_argument("--names")
AP.add_argument("--draw", action="store_true")
ARG = AP.parse_args()
STUDY = Path(ARG.study).resolve() if ARG.study else HERE.parent
ENTRIES = STUDY / "tables/entries_c.csv"                    # 門を通すフォルダの表だけを読む


def table_names(path):
    import csv
    with open(path, encoding="utf-8") as f:
        return [r["name"] for r in csv.DictReader(x for x in f if not x.startswith("#"))]


def chosen(path):
    """-> (数える名前, 表の名前の数)。名前の列だけを読む。"""
    have = table_names(path)
    if ARG.names is None:
        return have, len(have)
    text = Path(ARG.names[1:]).read_text(encoding="utf-8") if ARG.names.startswith("@") else ARG.names
    want = [x for x in text.replace(",", " ").split()]
    if not want or len(set(want)) != len(want) or set(want) - set(have):
        sys.exit("--names が空か、重なりがあるか、表に無い名前がある")
    return want, len(have)


SYNTH = None
if ARG.synthetic:
    SYNTH = [Path(a).resolve() for a in ARG.synthetic]
    if ARG.study or not all(outside(p) for p in SYNTH):
        sys.exit("--synthetic はリポジトリの外のファイルだけ(門は飛ばせない)")
    BANNER = "【合成テスト】45 項目のうち: 数えていない(合成データ。門は呼んでいない。成績ではない)"
    LOOKED = "【合成テスト】絵の点検は呼んでいない"
    print(BANNER, flush=True)
    NAMES, N_TABLE = chosen(SYNTH[0])
else:
    if ROOT / "research_pdca" not in STUDY.parents:
        sys.exit("--study は research_pdca の下の調査フォルダだけ")
    sys.path.insert(0, str(ROOT / "scripts"))
    import conditions_gate                                  # noqa: E402
    BANNER = conditions_gate.require(STUDY)                 # 最初の出力(45 項目のうち…)
    import study_gate                                       # noqa: E402
    study_gate.require(STUDY)                               # CLAUDE.md: 成績のスクリプトは必ず呼ぶ
    import looked_gate                                      # noqa: E402
    NAMES, N_TABLE = chosen(ENTRIES)
    LOOKED = looked_gate.require(STUDY, NAMES)              # 数える回と同じ名前
if len(NAMES) != N_TABLE:
    LOOKED += f" ※表の {N_TABLE} 回のうち {len(NAMES)} 回だけを選んで数えた。"

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

HEAD = "実験。観測専用 / READY通知不可 / 売買未使用"
PIP = .01
FLOOR = .004                                                # ask = max(ask, bid + .004)
COST = .5                                                   # pips / 回
YEN_PER_PIP = 100                                           # 1 万通貨
EPS = 1e-9
HOLE_H = 6                                                  # 時間
SMA_N = 20                                                  # 5 分足
WING = 2                                                    # 山谷: 左右の本数
YEARS = {"1年目": ("2022-02-11", "2023-02-01"), "2年目": ("2023-02-01", "2024-02-01")}
VARIANTS = {"A": "損切りか利確まで", "B": "5分足の山が切り下がり、直近の谷を終値で割ったら出る(AIの仮定)",
            "C": "5分足の20本平均を終値で逆に抜けたら出る(期間はAIの仮定)"}
ASSUMED = [
    "B(所有者 M332/M345/M468「勢いが無ければ出る」。形は AI の仮定): 5分足の山=左右2本より高い高値(2本後に確定)、谷も同じ。山と谷は入った足から後の物だけ。閉じた足の時点で (1) 一番新しい山がその前の山より低く、かつ (2) その足の終値が一番新しい谷より下、なら次の5分足の始値で出る。売りは逆。",
    "C(所有者 M326「乗って、移動平均で降りる」。期間20は AI の仮定): 入った後に終値が一度でも20本平均の有利な側で閉じ、その後の足が逆の側で閉じたら、次の5分足の始値で出る。",
    "B と C の山谷・平均は bid の5分足で見る。約定は買い=bid、売り=ask。損切りと利確は先に効く。出る始値がもう損切り・利確の向こうなら、損切り・利確として数える。",
    f"データの穴 = 週末(ニューヨーク金曜17時〜日曜17時)を除いて {HOLE_H} 時間より長く分足が無い所。穴の直前の終値で出て「穴」と印を付ける。週末は持ち越す。",
    "損切りは、始値が損切りより悪ければ始値で約定。利確は利確の値段で約定(有利なずれは数えない)。",
    "入る値段は表の entry を使わず、time_utc 以後の最初の分の始値(買い=ask、売り=bid、ask は bid+0.004 以上)で取り直す。time_utc の後6時間以内に分足が無い回は数えない。",
    "入る値段がすでに損切りの向こう、利確の向こう、または利確が無い回は数えない。",
    "持っている間(同じ大きさ)の新しい入りは見送り。分の途中で出た時は、その分の始値の入りも見送り。大小が同じ時刻なら両方数える。A・B・C は別々に数える。",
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
        bucket = self.t.astype("datetime64[m]").astype(np.int64) // 5
        st = np.flatnonzero(np.r_[True, np.diff(bucket) != 0])      # 各5分足の最初の分
        o, h, l, c = (bid[k] for k in ("Open", "High", "Low", "Close"))
        C = c[np.r_[st[1:], len(c)] - 1]
        self.bar = dict(start=st, o=o[st], h=np.maximum.reduceat(h, st), l=np.minimum.reduceat(l, st), c=C,
                        sma=pd.Series(C).rolling(SMA_N).mean().values)
        gap = np.diff(self.t) > np.timedelta64(HOLE_H, "h")
        self.holes = np.array([i for i in np.flatnonzero(gap)          # 穴の直前の分の番号
                               if open_minutes(pd.Timestamp(self.t[i]) + pd.Timedelta("1min"), pd.Timestamp(self.t[i + 1])) > 60 * HOLE_H], int)


def first(mask):
    return int(np.argmax(mask)) if mask.any() else len(mask)


def mirrored(M, sg):
    """売りは符号を返して買いと同じに読む。-> (高い側, 低い側, 終値, 平均)"""
    B = M.bar
    return (B["h"] if sg > 0 else -B["l"]), (B["l"] if sg > 0 else -B["h"]), sg * B["c"], sg * B["sma"]


def signal_b(M, sg, ib, last):
    """入った足 ib から last までの閉じた足。-> (合図の足 or None, 山の足, 谷の足)"""
    hi, lo, cl, _ = mirrored(M, sg)
    highs, lows = [], []
    for n in range(ib, last + 1):
        p = n - WING                                        # p の山谷は足 n が閉じて確定
        if p >= max(ib, WING):
            if hi[p] > max(hi[p - WING:p].max(), hi[p + 1:n + 1].max()) + EPS: highs.append(p)
            if lo[p] < min(lo[p - WING:p].min(), lo[p + 1:n + 1].min()) - EPS: lows.append(p)
        if len(highs) >= 2 and hi[highs[-1]] < hi[highs[-2]] - EPS and lows and cl[n] < lo[lows[-1]] - EPS:
            return n, highs, lows
    return None, highs, lows


def signal_c(M, sg, ib, last):
    _, _, cl, sma = mirrored(M, sg)
    right = False
    for n in range(ib, last + 1):
        if right and cl[n] < sma[n] - EPS: return n
        if cl[n] > sma[n] + EPS: right = True
    return None


def sim(M, sg, i0, e, stop, target, variant):
    """符号付きの値段。-> (出た値段, 分の番号, 理由, 始値で出たか)。同じ分は損切り。"""
    S = M.side[sg]
    h = int(np.searchsorted(M.holes, i0))
    end, late = (int(M.holes[h]) + 1, "穴") if h < len(M.holes) else (len(M.t), "データの終わり")
    a = first(S["adv"][i0:end] <= stop + EPS)
    b = first(S["fav"][i0:end] >= target - EPS)
    cut = None
    if variant != "A":
        st = M.bar["start"]
        hit = min(i0 + min(a, b), end - 1)                  # 合図の次の足の始値が、ここまでに来る足だけ見る
        ib = int(np.searchsorted(st, i0, "right")) - 1
        last = int(np.searchsorted(st, hit, "right")) - 2
        n = signal_b(M, sg, ib, last)[0] if variant == "B" else signal_c(M, sg, ib, last)
        if n is not None: cut = int(st[n + 1])
    if cut is not None:
        o = float(S["op"][cut])
        if o <= stop + EPS: return o, cut, "損切り", True
        if o >= target - EPS: return target, cut, "利確", True
        return o, cut, "山谷の形" if variant == "B" else "移動平均", True
    n = end - i0
    if a < n and a <= b:
        j = i0 + a; o = float(S["op"][j]); gapped = j > i0 and o < stop
        return (o if gapped else stop), j, "損切り", gapped
    if b < n:
        return target, i0 + b, "利確", False
    return float(S["cl"][end - 1]), end - 1, late, False


# ---------------- 入り ----------------
def read_entries():
    E = pd.read_csv(SYNTH[0] if SYNTH else ENTRIES, comment="#", dtype=str, keep_default_na=False)
    K = [c for c in E.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit()]
    assert len(K) == 45, f"条件の列が {len(K)}(45 のはず)"
    assert E.name.is_unique and set(E["size"]) <= {"BIG", "SMALL"} and set(E.side) <= {"買い", "売り"}
    E["T"] = pd.to_datetime(E.time_utc)
    assert set(NAMES) <= set(E.name) and len(E) == N_TABLE, "絵の点検の後で表が変わった"
    E = E[E.name.isin(NAMES)]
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


# ---------------- 出方の絵 ----------------
def draw_exit(trade, path):
    """trade = dict(M, name, side, time_utc, stop, target)。A/B/C を 1 枚に 3 段。入った足の30本前から出た足の10本後まで。"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAexGothic", "IPAGothic", "WenQuanYi Zen Hei") if f in have] + ["DejaVu Sans"]
    M = trade["M"]; sg = 1 if trade["side"] == "買い" else -1
    i0 = int(np.searchsorted(M.t, np.datetime64(pd.Timestamp(trade["time_utc"])), "left"))
    e = float(M.side[sg]["entry"][i0]); stop, target = sg * float(trade["stop"]), sg * float(trade["target"])
    B = M.bar; st = B["start"]
    ib = int(np.searchsorted(st, i0, "right")) - 1
    got = {v: sim(M, sg, i0, e, stop, target, v) for v in VARIANTS}
    width = max(int(np.searchsorted(st, x[1], "right")) - 1 for x in got.values()) - ib + 41
    fig, axes = plt.subplots(3, 1, figsize=(min(max(12, width * .12), 40), 14))
    for ax, (v, (price, j, why, _)) in zip(axes, got.items()):
        jb = int(np.searchsorted(st, j, "right")) - 1
        a, z = max(0, ib - 30), min(len(st), jb + 11)
        x = np.arange(a, z) - ib
        up = B["c"][a:z] >= B["o"][a:z]
        col = np.where(up, "#1a9b8a", "#e04848")
        ax.vlines(x, B["l"][a:z], B["h"][a:z], color=col, lw=1)
        ax.bar(x, np.maximum(np.abs(B["c"][a:z] - B["o"][a:z]), .001), bottom=np.minimum(B["o"][a:z], B["c"][a:z]), width=.6, color=col)
        for y, label, c in ((sg * e, "入り", "black"), (sg * stop, "損切り", "#c00000"), (sg * target, "利確", "#007a00")):
            ax.axhline(y, color=c, lw=1, ls="--")
            ax.text(x[0], y, f"{label} {y:.3f}", color=c, va="bottom", fontsize=9)
        ax.plot(0, sg * e, marker=">", color="black", ms=10)
        ax.plot(jb - ib, sg * price, marker="X", color="#7a00cc", ms=13, zorder=5)
        if v == "B":
            _, highs, lows = signal_b(M, sg, ib, jb - 1)
            for idx, hl in ((highs, "山"), (lows, "谷")):
                for p in idx:
                    top = (hl == "山") == (sg > 0)          # 売りの「山」は有利な側 = 下
                    y = B["h"][p] if top else B["l"][p]
                    ax.annotate(("高値" if top else "安値"), (p - ib, y), xytext=(0, 8 if top else -14), textcoords="offset points",
                                ha="center", fontsize=8, color="#0044dd")
                    ax.plot(p - ib, y, "v" if top else "^", color="#0044dd", ms=6)
        if v == "C":
            ax.plot(x, B["sma"][a:z], color="#b86000", lw=1.3, label=f"{SMA_N}本平均")
            ax.legend(loc="upper right")
        pips = (price - e) / PIP - COST
        ax.set_title(f"{trade['name']} {trade['side']} {v}: {VARIANTS[v]} → {why} {sg * price:.3f} ({pips:+.1f}pips)", fontsize=10)
        ax.set_xlabel("入った足からの5分足の本数(値段は bid の足。紫の X が出た所)", fontsize=8)
    fig.suptitle(f"{BANNER}\n{HEAD}", fontsize=9)
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=90)
    plt.close(fig)


# ---------------- まとめ ----------------
def stats(q):
    v = q.pips.astype(float).values
    n, w = len(v), int((v > 0).sum())
    return dict(trades=n, wins=w, losses=n - w, win_pct=round(100 * w / n, 1) if n else "", pips=round(float(v.sum()), 2),
                yen=int(round(v.sum() * YEN_PER_PIP)))


def summarise(R, K):
    """どの表も 1 行に A・B・C を横に並べる。"""
    totals, conds, buckets = [], [], []
    wide = lambda d: {f"{v}_{k}": x for v, s in d.items() for k, x in s.items()}
    done = {v: R[(R.variant == v) & (R.status == "数えた")] for v in VARIANTS}
    E = R[R.variant == "A"]
    groups = [("全部", None, None), ("BIG", "size", "BIG"), ("SMALL", "size", "SMALL")]
    groups += [(f"入り方 {s}", "entry_strategy", s) for s in sorted(set(E.entry_strategy))]
    for label, col, val in groups:
        for y in YEARS:
            d = {}
            for v in VARIANTS:
                x = R[(R.variant == v) & (R.year == y)]
                if col: x = x[x[col] == val]
                d[v] = dict(stats(x[x.status == "数えた"]), skipped_open=int((x.status == "見送り(保有中)").sum()),
                            not_counted=int((~x.status.isin(["数えた", "見送り(保有中)"])).sum()), flagged=int((x.flag != "").sum()))
            totals.append(dict(group=label, year=y, **wide(d)))
    for k in K:
        rows, flags = [dict(id=k, year=y) for y in YEARS], {}
        for v in VARIANTS:
            win, per = [], []
            for row in rows:
                q = done[v][done[v].year == row["year"]]
                a, b = stats(q[q[k] == "○"]), stats(q[q[k] == "×"])
                both = a["trades"] > 0 and b["trades"] > 0
                win.append(both and a["wins"] * b["trades"] > b["wins"] * a["trades"])
                per.append(both and a["pips"] / a["trades"] > b["pips"] / b["trades"] + EPS)
                for mark, s in (("maru", a), ("batsu", b)):
                    row.update({f"{v}_{mark}_{n}": x for n, x in s.items() if n != "losses"})
            flags.update({f"{v}_maru_beats_batsu_winrate_both_years": int(all(win)),
                          f"{v}_maru_beats_batsu_pips_per_trade_both_years": int(all(per))})
        conds += [dict(row, **flags) for row in rows]
    for y in YEARS:
        q = {v: d[d.year == y] for v, d in done.items()}
        for n in sorted(set().union(*(set(x.n_maru) for x in q.values()))):
            buckets.append(dict(year=y, n_maru=int(n), **wide({v: stats(x[x.n_maru == n]) for v, x in q.items()})))
    return pd.DataFrame(totals), pd.DataFrame(conds), pd.DataFrame(buckets)


def side_by_side(R, K):
    """1 回 1 行。A・B・C の結果を横に並べる。"""
    per = ["status", "outcome", "reason", "exit_time_utc", "exit_price", "pips", "yen", "holding_minutes", "flag"]
    out = R[R.variant == "A"].drop(columns=["variant", "n_maru"] + per + K).reset_index(drop=True)
    for v in VARIANTS:
        x = R[R.variant == v].reset_index(drop=True)
        assert list(x["name"]) == list(out["name"])
        for c in per: out[f"{v}_{c}"] = x[c]
    x = R[R.variant == "A"].reset_index(drop=True)
    return pd.concat([out, x[["n_maru"] + K]], axis=1)


def line(r):
    if not r["trades"]:
        return f"0回(保有中で見送り {r['skipped_open']}、数えない {r['not_counted']})"
    return (f"{r['yen']:+,}円 {r['pips']:+.1f}pips、{r['trades']}回 {r['wins']}勝{r['losses']}敗 勝率{r['win_pct']}%"
            f"(保有中で見送り {r['skipped_open']}、数えない {r['not_counted']}、穴かデータの終わりで出た {r['flagged']})")


def report(T, C, B):
    out = [BANNER, HEAD, LOOKED, f"USDJPY。費用{COST}pips。1万通貨で1pips={YEN_PER_PIP}円。大きい波の目標は週1回、小さい波は1日数回。", ""]
    out += [f"{v}: {name}" for v, name in VARIANTS.items()]
    weeks = {y: (pd.Timestamp(b) - pd.Timestamp(a)).days / 7 for y, (a, b) in YEARS.items()}
    for r in T.to_dict("records"):
        out += ["", f"■ {r['group']} {r['year']}"]
        for v in VARIANTS:
            s = {k[2:]: x for k, x in r.items() if k.startswith(v + "_")}
            rate = f" 週{s['trades'] / weeks[r['year']]:.2f}回" if r["group"] in ("BIG", "SMALL") else ""
            out.append(f"{v} {line(s)}{rate}")
    out += ["", "■ 条件(2年とも○が×より上)"]
    c = C.drop_duplicates("id")
    for col, label in (("maru_beats_batsu_winrate_both_years", "勝率"), ("maru_beats_batsu_pips_per_trade_both_years", "1回あたりpips")):
        out += [f"{label} {v}: {' '.join(c[c[f'{v}_{col}'] == 1].id) or 'なし'}" for v in VARIANTS]
    out += ["", "■ ○の数ごと"]
    for r in B.to_dict("records"):
        parts = [f"{v} {r[v + '_trades']}回" + (f" 勝率{r[v + '_win_pct']}% {r[v + '_pips']:+.1f}pips" if r[v + "_trades"] else "") for v in VARIANTS]
        out.append(f"○{r['n_maru']}個 {r['year']}: " + " / ".join(parts))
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
    if ARG.draw:
        for r in E.to_dict("records"):
            i0 = int(np.searchsorted(M.t, np.datetime64(r["T"]), "left"))
            if (year_of(r["T"]) == "期間の外" or not r["stop"] or not r["target"] or i0 >= len(M.t)
                    or M.t[i0] - np.datetime64(r["T"]) > np.timedelta64(HOLE_H, "h")):
                print("描かない", r["name"]); continue
            sg = 1 if r["side"] == "買い" else -1
            e = float(M.side[sg]["entry"][i0])
            if e - sg * float(r["stop"]) <= EPS or sg * float(r["target"]) - e <= EPS:
                print("描かない", r["name"]); continue
            draw_exit(dict(r, M=M), out / "exit_pics" / f"{r['name']}.png")
        print(HEAD)
        print("絵を書いた:", out / "exit_pics")
        return
    R = pd.concat([run(M, E, K, v) for v in VARIANTS], ignore_index=True)
    T, C, B = summarise(R, K)
    out.mkdir(parents=True, exist_ok=True)
    for df, name in ((side_by_side(R, K), "trades_c.csv"), (T, "totals_c.csv"), (C, "conditions_c.csv"), (B, "buckets_c.csv")):
        save(df, out / name)
    (out / "REPORT.txt").write_text(report(T, C, B), encoding="utf-8")
    print(HEAD)
    print("書いた:", out)


if __name__ == "__main__":
    main()
