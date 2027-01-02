"""実験。観測専用 / READY通知不可 / 売買未使用。手順EJ の別の係の計算(確かめ用)。
決まりの文 ../MOMENTUM_EXIT_PLAN.md の「入る前の 1 分足の反応と勢い(手順 EJ)」だけから書いた。
本物の足・入った後の表は読まない。ここは作り物(乱数)だけで動かす。本物を数える入口は持たない。

e2_j1〜e2_j6(step_bj_e2.one が step_bj_table.signs を呼んで作る。6 つとも ○× の列。
入る足 = e2 で入る 1 分足。見るのはその足の始まりより前に閉じた足だけ。値段は Bid。売りは上下を返す)
 e2_j1  入る前の 1 分足 5 本のうち、終値が線より入る向きの側にある本数が 4 本以上なら ○(単位は本。j1_bars)。
 e2_j2  入る前の 1 分足 10 本の中に、直近の 1 分足の山(左右 2 本で決まった物)を終値で新しく越えた足があれば ○(何分前かが j2_min_ago)。
 e2_j3  入る前の 1 分足 15 本で、向きの側の実体の長さの合計が、逆の実体の合計より大きければ ○(pips)。
 e2_j4  直前 5 分の進み(終値−始値)が、その前の 30 分を 5 分ずつ 6 つに分けた進みの大きさの平均より大きければ ○(pips)。
 e2_j5  抜ける前の最後の上げ幅に対して、その高値からの戻りが半分より浅ければ ○(割合。5 分足)。
        抜けた時刻・山谷が無い等で出せない時は「分からない」。
 e2_j6  入る前に最後に閉じた 5 分足の、向きの先のひげが実体より短ければ ○(pips)。

文に無い所と、ここで選んだ仮の読み(★):
 ★1 前の 1 年 = 入る時刻 2022-02-11〜2023-01-31、後の 1 年 = 2023-02-01〜2024-01-31(PREREG_ROYAL1 の年の分け方)。
    期間の外・空の入る時刻があれば、黙って除かずに止まる。
 ★2 主の線の場面 = 組が「主」で、形が e2(三角 c_cf は入れない。形の列が無ければ id の終わりが _cf でない)。
 ★3 終わっていない回(R が無い)は、回数・勝率に入れず、「まだ」の数を別に出す。勝ち = R > 0。pips は合計。
 ★4 差 = 平均R(○) − 平均R(×)。「分からない」は組として表に出すが、差には使わない。値の列なら 上 − 下。
 ★5 p は PREREG_ROYAL1 の「項目ごとの比べ」のとおり。終わった回の入る日(世界時。日付の順)をまとまりに 10,000 回選び直し
    (種 20270102、乱数の作り方は今の数える道具と同じ RandomState)、両側の確率。前後 2 年を合わせて 1 つ。
 ★6 「差があるように見える」に、ホルム後の p < 0.05 も要るとする(PREREG_ROYAL1 の判断の決まりと同じ)。
     字面どおり(同じ向き+各組 30 以上)の答えは列「字面の読み」に並べる。
 ★7 各組 30 以上 = 全部の組(○×。値の列は下・中・上の 3 つ)が、前の年・後の年のそれぞれで 30 回以上。「分からない」は数えない。
 ★8 判定は j3〜j6 の 4 列(j1・j2 は表にだけ出す)。ホルムの数は、p が出ない列があっても 4 のまま。j5 は 0.001 円の整数で比べ直した表の答え。
 ★9 値の列の 3 等分の境目は前の年の 1/3・2/3 の所(終わっていない回の値も使う)。境目ちょうどは下の組の側。
 ★10 ○× の列の空の印は、入力の表が壊れているとして止まる。
 ★11 差が 0(ずれ 1e-12 以内)の年があれば、同じ向きにしない。
"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

COLS = [f"e2_j{i}" for i in range(1, 7)]
NOT_TESTED = ("e2_j1", "e2_j2")
FIRST, MID, END = (pd.Timestamp(x) for x in ("2022-02-11", "2023-02-01", "2024-02-01"))
PERIODS = ("前の1年", "後の1年")
REPS, SEED, MIN_N, ALPHA = 10000, 20270102, 30, .05


_sp = importlib.util.spec_from_file_location("ej2_ft", Path(__file__).resolve().parent / "step_ft_judge.py")
FT = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(FT)

_GATED = False          # 本物の入口(この道具には無い)が門を通した後だけ True


def _guard(ids):
    """門を通した入口から呼ばれた時か、作り物(id が SYN で始まる)の時だけ集計できる。"""
    if _GATED: return
    bad = [str(i) for i in ids if not str(i).startswith("SYN")]
    if bad: raise SystemExit(f"数えない: 門を通っていないのに本物の id {bad[:3]}")


def prepare(trades_with_R, e2j, j5):
    """trades_with_R: id, 入る時刻(か 入る時刻_utc), R, pips(無ければ 向き・入る値段・出た値段・損切り から作る), 組, 形"""
    t = trades_with_R.copy()
    if "id" not in t: t = t.reset_index()
    _guard(t["id"])
    tc = "入る時刻" if "入る時刻" in t else "入る時刻_utc"
    if "R" not in t or "pips" not in t:
        s = t["向き"].map({"買い": 1, "売り": -1}); px, out, st = (pd.to_numeric(t[c], errors="coerce") for c in ("入る値段", "出た値段", "損切り"))
        if "pips" not in t: t["pips"] = 100 * s * (out - px)
        if "R" not in t: t["R"] = s * (out - px) / (s * (px - st))
    t["R"] = pd.to_numeric(t["R"], errors="coerce"); t["pips"] = pd.to_numeric(t["pips"], errors="coerce")
    if "組" in t: t = t[t["組"] == "主"]
    t = t[t["形"] == "e2"] if "形" in t else t[~t["id"].astype(str).str.endswith("_cf")]
    e = e2j if "id" in e2j else e2j.reset_index()
    assert e["id"].is_unique and t["id"].is_unique
    if any(c not in e for c in COLS): raise SystemExit("e2_j の列が 6 つそろっていない")
    if (t["R"].isna() != t["pips"].isna()).any(): raise SystemExit("pips と R の片方だけが空")
    miss = set(t["id"]) - set(e["id"])
    if miss: raise SystemExit(f"e2_j の表に無い場面が {len(miss)} {sorted(miss)[:5]}")
    x = t.merge(e[["id"] + COLS], on="id", how="left")
    if set(x["id"]) - set(j5["id"]): raise SystemExit("j5 の直した表に無い場面がある")
    new = j5.set_index("id").loc[x["id"]]
    if (new["前の答え"].to_numpy() != x["e2_j5"].to_numpy()).any(): raise SystemExit("j5 の直した表の前の答えが、入る前の列と違う")
    x["e2_j5"] = new["新しい答え"].to_numpy()
    when = pd.to_datetime(x[tc])
    x["期間"] = np.where((when >= FIRST) & (when < MID), PERIODS[0], np.where((when >= MID) & (when < END), PERIODS[1], ""))
    x["日"] = when.dt.strftime("%Y-%m-%d")
    if (x["期間"] == "").any(): raise SystemExit("入る時刻が空か、2 年の期間の外")
    return x.reset_index(drop=True)


def groups(x, col):
    """-> (組の名前の列, (高い方の組, 低い方の組))"""
    v = x[col].fillna("").astype(str)
    if set(v) <= {"○", "×", "分からない", ""}:
        if (v == "").any(): raise SystemExit(f"{col} の印が空の場面がある")
        return v, ("○", "×")
    n = pd.to_numeric(v.replace({"": np.nan, "分からない": np.nan}), errors="raise").astype(float); base = n[x["期間"] == PERIODS[0]].dropna()
    lo, hi = (np.quantile(base, q) for q in (1 / 3, 2 / 3))
    g = np.where(n.isna(), "分からない", np.where(n <= lo, "下", np.where(n <= hi, "中", "上")))
    return pd.Series(g, index=x.index), ("上", "下")


def table(trades_with_R, e2j, j5):
    x = prepare(trades_with_R, e2j, j5); rows, raw = [], {}
    for col in COLS:
        g, pair = groups(x, col); raw[col] = (g.to_numpy(), pair)
        names = ["○", "×"] if pair == ("○", "×") else ["上", "中", "下"]
        if (g == "分からない").any(): names.append("分からない")
        for name in names:
            for per in PERIODS:
                q = x[(g == name) & (x["期間"] == per)]; r = q.dropna(subset=["R"]); n = len(r)
                rows.append(dict(列=col, 組=name, 期間=per, 回数=n, 勝ち=int((r["R"] > 0).sum()), 勝率=float((r["R"] > 0).mean()) if n else np.nan,
                                 平均R=float(r["R"].mean()) if n else np.nan, pips=float(r["pips"].sum()), まだ=len(q) - n))
    T = pd.DataFrame(rows); T.attrs["x"] = x[["日", "期間", "R"]]; T.attrs["raw"] = raw
    return T


def _diff(r, a, b):
    return np.nan if not a.any() or not b.any() else float(r[a].mean() - r[b].mean())


def boot_p(code, r, a, b, W):
    """W = (引き直しの回数, まとまりの数) の重み。-> (確率, 幅下, 幅上)。確率は差が 0 の両側のどちらに寄るか、幅は 90%。"""
    D = W.shape[1]
    S = [np.bincount(code[m], weights=w, minlength=D) for m, w in ((a, r[a]), (a, np.ones(a.sum())), (b, r[b]), (b, np.ones(b.sum())))]
    sa, na, sb, nb = (W @ s for s in S); ok = (na > 0) & (nb > 0)
    boot = sa[ok] / na[ok] - sb[ok] / nb[ok]; n = len(boot)
    low = (int((boot <= 1e-12).sum()) + 1) / (n + 1); high = (int((boot >= -1e-12).sum()) + 1) / (n + 1)
    return float(min(1.0, 2 * min(low, high))), float(np.quantile(boot, .05)), float(np.quantile(boot, .95))


def holm(ps, m):
    order = sorted((p, i) for i, p in enumerate(ps) if not np.isnan(p)); out = [np.nan] * len(ps); top = 0.
    for k, (p, i) in enumerate(order):
        top = max(top, min(1., (m - k) * p)); out[i] = top
    return out


def judge(T, reps=REPS, seed=SEED):
    x, raw = T.attrs["x"], T.attrs["raw"]
    has = x["R"].notna().to_numpy(); r = x["R"].to_numpy(float); per = x["期間"].to_numpy()
    when = pd.to_datetime(x["日"].to_numpy(str)[has])                       # 終わった回の日だけ
    names, code = np.unique(x["日"].to_numpy(str)[has], return_inverse=True)
    four = FT.blocks(pd.DataFrame({"t_in": when})) if has.any() else code     # 4 週の分け方は主の判定と同じ物
    n_weeks = len(np.unique(FT.weeks(pd.DataFrame({"t_in": when})))) if has.any() else 0
    units = []
    for unit, c_, s_ in (("p_日", code, seed), ("p_4週", four, seed + 2)):
        D = int(c_.max()) + 1 if len(c_) else 0; full = np.zeros(len(x), dtype=int); full[has] = c_
        units.append((unit, full, np.random.RandomState(s_).multinomial(D, np.full(D, 1 / D), size=reps).astype(float) if D else None))
    rows = []
    for col, (g, (hi, lo)) in raw.items():
        if col in NOT_TESTED: continue          # j1・j2 は表にだけ出す
        a, b = (g == hi) & has, (g == lo) & has
        o = dict(列=col, 差=_diff(r, a, b), p=np.nan, p_日=np.nan, p_4週=np.nan, 幅下=np.nan, 幅上=np.nan); ns = []
        for p_, k in zip(PERIODS, ("前", "後")):
            m = per == p_; o[f"差_{k}"] = _diff(r, a & m, b & m)
            o[f"n_{k}_{'高'}"], o[f"n_{k}_{'低'}"] = int((a & m).sum()), int((b & m).sum())
            ns += [int(((g == name) & has & m).sum()) for name in (("○", "×") if hi == "○" else ("上", "中", "下"))]
        two = np.array([o["差_前"], o["差_後"]])
        o["同じ向き"] = bool(not np.isnan(two).any() and (two.min() > 1e-12 or two.max() < -1e-12))
        o["各組30以上"] = min(ns) >= MIN_N
        if o["各組30以上"] and n_weeks >= FT.MIN_WEEKS and a.any() and b.any():      # 追記 27。足りなければ出さない
            got = {unit: boot_p(c_, r, a, b, W) for unit, c_, W in units}
            o.update(p_日=got["p_日"][0], p_4週=got["p_4週"][0], p=max(got["p_日"][0], got["p_4週"][0]), 幅下=min(g[1] for g in got.values()), 幅上=max(g[2] for g in got.values()))
        rows.append(o)
    J = pd.DataFrame(rows); J["ホルムp"] = holm(list(J["p"]), len(COLS) - len(NOT_TESTED))
    yes, no = "差があるように見える", "まだ決められない"
    J["字面の読み"] = np.where(J["同じ向き"] & J["各組30以上"], yes, no)
    J["判定"] = np.where(J["同じ向き"] & J["各組30以上"] & (J["ホルムp"] < ALPHA), yes, no)
    return J


# ---------- 作り物 ----------
def fake_j5(E):
    """作り物の直した表。5 場面に 1 つ、○ と × を入れ替える(直した答えを使っているかが分かるように)。"""
    old = E["e2_j5"].to_numpy(); swap = np.arange(len(E)) % 5 == 0
    new = np.where(swap & (old == "○"), "×", np.where(swap & (old == "×"), "○", old))
    return pd.DataFrame({"id": E["id"], "前の答え": old, "新しい答え": new})


def make_bars(seed):
    """作り物の 1 分足(Bid と Ask、0.001 刻み)。週末の穴と欠けた分あり。"""
    g = np.random.default_rng(seed)
    t = pd.date_range("2022-02-07", "2024-02-09", freq="min")
    t = t[~((t.dayofweek == 5) | ((t.dayofweek == 4) & (t.hour >= 21)) | ((t.dayofweek == 6) & (t.hour < 21)))]
    t = t[g.random(len(t)) > .01]
    step = np.round(g.normal(0, .008, len(t)), 3); gap = np.r_[False, np.diff(t.values) > np.timedelta64(1, "h")]
    step[gap] += np.round(g.normal(0, .25, gap.sum()), 3)
    c = np.round(130 + np.cumsum(step), 3); o = np.r_[130, c[:-1]]; o[gap] = np.round(o[gap] + step[gap], 3)
    h = np.round(np.maximum(o, c) + np.abs(g.normal(0, .004, len(t))), 3); low = np.round(np.minimum(o, c) - np.abs(g.normal(0, .004, len(t))), 3)
    sp = np.round(g.choice([.002, .004, .01, .05], len(t), p=[.6, .3, .09, .01]), 3)
    return dict(t=t.values, bo=o, bh=h, bl=low, bc=c, ao=o + sp, ah=h + sp, al=low + sp, ac=c + sp)


def make_scenes(m, seed, n=600):
    """作り物の足で xA(損切りか利確まで)をたどる。-> (回の表, e2_j の表)。利確は損切りの 2 倍以上。"""
    g = np.random.default_rng(seed + 1); t = m["t"]; rows, js = [], []
    idx = np.sort(g.choice(np.arange(10, len(t) - 10), n, replace=False))
    for b in ("2022-02-11 00:00", "2023-01-31 23:59", "2023-02-01 00:00", "2024-01-31 23:59"):
        idx = np.r_[idx, np.searchsorted(t, np.datetime64(b))]
    idx = idx[(t[idx] >= np.datetime64("2022-02-11")) & (t[idx] < np.datetime64("2024-02-01"))]      # 期間の外は入口で止まる
    for no, k0 in enumerate(np.unique(idx)):
        s = 1 if g.random() < .5 else -1; px = round(float(m["ao" if s > 0 else "bo"][k0]), 3)
        risk = .01 if no % 40 == 0 else float(np.round(g.uniform(.03, .15), 3)); st = round(px - s * risk, 3); tp = round(px + s * risk * float(g.choice([2, 2.5, 3])), 3)
        why, out, ko = "まだ", np.nan, None
        for k in range(k0, min(k0 + 20000, len(t))):
            worst = m["bl"][k] if s > 0 else m["ah"][k]; best = m["bh"][k] if s > 0 else m["al"][k]; first = m["bo"][k] if s > 0 else m["ao"][k]
            if s * (worst - st) <= 1e-9: why, out, ko = "損切り", (min(st, first) if s > 0 else max(st, first)), k; break
            if s * (best - tp) >= -1e-9: why, out, ko = "利確", tp, k; break
        main = "重ね" if no % 7 == 3 else "主"; form = "c_cf" if no % 11 == 5 else "e2"
        rows.append(dict(id=f"SYN{no:05d}" + ("_cf" if form == "c_cf" else ""), 向き="買い" if s > 0 else "売り", 入る時刻=str(t[k0])[:16], 理由=why,
                         入る値段=px, 出た値段=np.nan if why == "まだ" else round(float(out), 3), 損切り=st, 利確=tp, 組=main, 形=form))
    T = pd.DataFrame(rows); sg = T["向き"].map({"買い": 1, "売り": -1})
    T["pips"] = 100 * sg * (T["出た値段"] - T["入る値段"]); T["R"] = sg * (T["出た値段"] - T["入る値段"]) / (sg * (T["入る値段"] - T["損切り"]))
    for i in T["id"]:
        d = dict(id=i)
        for c, q in zip(COLS, (.9, .7, .6, .35, .5, .65)):
            d[c] = "分からない" if c == "e2_j5" and g.random() < .15 else ("○" if g.random() < q else "×")
        js.append(d)
    return T, pd.DataFrame(js)


def random_table(seed, n=1500, plant=0.):
    """足を使わない乱数の回。日ごとに共通の揺れあり。plant = e2_j3 の ○ に足す R。"""
    g = np.random.default_rng(seed); days = pd.date_range(FIRST, END - pd.Timedelta(days=1), freq="B")
    d = g.integers(0, len(days), n); when = days[d] + pd.to_timedelta(g.integers(0, 1440, n), unit="min")
    J = {c: np.where(g.random(n) < q, "○", "×") for c, q in zip(COLS, (.85, .7, .6, .35, .5, .65))}
    win = g.random(n) < np.clip(1 / 3 + g.normal(0, .12, len(days))[d], 0, 1)
    R = np.where(win, 2., -1.) + np.where(J["e2_j3"] == "○", plant, 0.)
    ids = [f"SYN{i:05d}" for i in range(n)]
    return (pd.DataFrame(dict(id=ids, 入る時刻=when.astype(str), R=R, pips=10 * R, 組="主", 形="e2")), pd.DataFrame(dict(id=ids, **J)))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "demo"
    if mode == "demo":
        real = pd.DataFrame({"id": ["R0001"]})
        try: table(real, real, real)
        except SystemExit as e: assert "門を通っていない" in str(e); print("門なしの本物の id: 止まった")
        else: raise AssertionError("本物の id が通った")
        m = make_bars(1); T, E = make_scenes(m, 1); tb = table(T, E, fake_j5(E)); print(len(T), T["理由"].value_counts().to_dict()); print(judge(tb).to_string())
    elif mode in ("null", "plant"):
        plant = 0. if mode == "null" else .5; a = int(sys.argv[2]); b = int(sys.argv[3]); hit = lit = 0
        for i in range(a, b):
            T, E = random_table(1000 + i, plant=plant); J = judge(table(T, E, fake_j5(E)))
            if mode == "null": hit += (J["判定"] != "まだ決められない").any(); lit += (J["字面の読み"] != "まだ決められない").any()
            else: hit += J.set_index("列")["判定"]["e2_j3"] != "まだ決められない"; lit += J.set_index("列")["字面の読み"]["e2_j3"] != "まだ決められない"
        print(mode, b - a, "回のうち 仮の読み", int(hit), "字面の読み", int(lit))
