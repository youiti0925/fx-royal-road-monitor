"""実験。観測専用 / READY通知不可 / 売買未使用。手順FM: 波形ごとの「良かった・悪かった」(M707・M745)を、数えた結果を渡すだけで出す道具。
今は本物の結果が無いので、乱数の「にせの結果」(scratchpad/fm/FAKE_*.csv)で形を作る。勝ち負けを値動きから計算する所は無い。

python -B step_fm_casebook.py fake            にせの結果を 2 つ作る(乱数だけ / 骨組みが似ていると勝つ仕掛け)
python -B step_fm_casebook.py run 結果の表     帯ごとの表(前半 = 事例集の中 / 後半 = 相手は前半だけ)を出す
python -B step_fm_casebook.py test            手で数えた 10 場面の例と合うか
python -B step_fm_casebook.py check           仕掛けあり → 表に出る / 乱数だけ → 出ない
python -B step_fm_casebook.py pics [結果の表]  札・帯の表・札の「入った後」(別の絵)。表を渡さなければ見本で、題は「にせの結果」
入った後の足を読むのは after_bars() だけ。にせの時は本物の足を使わず作り物を描き、見本の札の場面と似た 5 つに限る。本物は、数えた表があり門を通った後だけ。

入力の表: id, 入り方, 損切り, 降り方, 入り直し, pips, R(もうけ ÷ 損切り幅), 出た値段, 出た時刻(出た 1 分足の始まり)。royal_count.py の ROYAL1_TRADES もそのまま読める。
似た相手は tables/step_fm_pairs.npz(code/step_fm_pairs.py。60% 以上の全部。20 個で切らない)。「ただ新しい」は新しい順の 20 日分。
scratchpad/fm の FAKE_ で始まり 1 行目が「# にせの結果」の物だけをにせと扱う。ほかは本物として、開く前に門(書類・45項目・封・全部の絵を見た記録)を通す。

決め(2027-01-01、数える前。相手の良い・悪いは設計者の決め。ほかは AI の仮):
 - 相手は、今の場面の 24 時間以上前に入り、そのやり方の結果が今の場面の入る時刻までに出ている物(出た 1 分足が閉じた時刻)。同じ日は一番似た 1 つ。
 - 相手が「良い」= 相手の 1 回の平均 R が、その場面より前に結果が出ている全部の場面の平均 R より上。下なら「悪い」。違う日で 5 日未満は「分けない」。
 - 似ている度合いは %。向き(12 個中)・言葉(5 個中)は % に直す。「何日分」は相手の入る日(UTC)の数。30 日分未満は「まだ分からない」。良い時・悪い時の欄は、今の場面が 30 回未満の時も。
 - 後半の事例集は前半(2023-01-31 まで)に入った場面だけ。主の表は相手も今の場面も「主」。「主+重ね」は別の行。"""
import importlib.util
import re
import sys
import zlib
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
import importlib.util as _ilu
_sp_bn = _ilu.spec_from_file_location("fm_casebook_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = _ilu.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fm")
PICS = ROOT / "docs/research/v7_scenes/step_fm"
PAIRS = TAB / "step_fm_pairs.npz"
MARK = "# にせの結果"
WAY = ["入り方", "損切り", "降り方", "入り直し"]
MAIN_WAY = ("すぐ", "今", "持つ", "無し")
CHOICES = (("すぐ", "切り替わり後"), ("今", "目印の外"), ("持つ", "押し安値割れ", "平均線", "線の中へ戻る"), ("無し", "あり"))
REPS = ("骨組み", "勢い", "足ごとの向き", "言葉")
NEW = "ただ新しい"
BANDS = (("75以上", 75, 1e9), ("70〜75", 70, 75), ("65〜70", 65, 70), ("60〜65", 60, 65), ("60以上の全部", 60, 1e9))
HALF = (("前半(事例集の中)", "2022-02-11", "2023-02-01"), ("後半(相手は前半だけ)", "2023-02-01", "2024-02-01"))
POOLS = (("主", ("主",)), ("主+重ね", ("主", "重ね")))
NEED_DAYS, NEED_N, SPLIT_DAYS, NEWEST = 30, 30, 5, 20
DAY = np.timedelta64(24, "h")
UNKNOWN = "まだ分からない"
RULE = (f"相手が「良い」= 相手の 1 回の平均(もうけ÷損切り幅)が、その場面より前に結果が出た全部の平均より上(下なら「悪い」)。相手が違う日で {SPLIT_DAYS} 日未満は分けない。"
        f"「まだ分からない」= 相手が {NEED_DAYS} 日分未満(良い時・悪い時の欄は {NEED_N} 回未満も)。")


def use_place(argv):
    """--作り物置き場 DIR: 作り物の表を読み書きする場所と絵の出し先を DIR にする(リポジトリの外だけ)。本物の門は同じ。-> 残りの argv"""
    global WORK, PICS
    import step_rh_fake as RH
    d, rest = RH.place(argv)
    if d: WORK = PICS = d
    return rest


def group_label(name):
    """組の名前。似た相手の表の「主」は線の場面だけ(三角は入れない: PREREG 追記 16)。"""
    return "主(1,693)のうち線の場面" if name == "主" else "主+重ね(横に並べる物)"


def is_fake(p):
    p = Path(p).resolve()
    if p.parent != WORK.resolve() or not p.name.startswith("FAKE_"):
        return False                                   # 中は開かない
    with open(p, encoding="utf-8") as f:
        return f.readline().startswith(MARK)


def gate(path):
    """本物の結果は、門を全部通るまで開かない。通らなければ SystemExit。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate; study_gate.require(HERE.parent / "oudo1")
    import conditions_gate; conditions_gate.require(HERE)
    BN.check_counted(TAB)
    import looked_gate
    sp = importlib.util.spec_from_file_location("fm_rc", HERE / "code/royal_count.py"); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
    M = R.read(R.MAIN); names = list(M.id[M["形"].isin(["e2", "c_cf"]) & M["組_合わせ"].isin(["主", "重ね"])])
    R.sealed(M, names)                                 # royal_freeze_by_designer.py の封と同じか
    looked_gate.require(HERE, names)


def load_results(path):
    if not is_fake(path):
        gate(path)
    X = pd.read_csv(path, comment="#", dtype={"id": str})
    if "入る値段" in X:                                 # royal_count の 1 回 1 行の表(まだ終わらない回は抜く)
        X = X[X.出た値段.notna()]
        sg = np.where(X.向き == "買い", 1, -1); risk = 100 * sg * (X.入る値段 - X.損切り)
        X = X.assign(pips=100 * sg * (X.出た値段 - X.入る値段)); X = X.assign(R=X.pips / risk, **dict(zip(WAY, MAIN_WAY)))
    assert not X.duplicated(["id"] + WAY).any(), "同じ場面・同じやり方が 2 行ある"
    assert X.出た時刻.notna().all() and X.pips.notna().all(), "出た時刻か pips が空の行がある"
    return X[["id"] + WAY + ["pips", "R", "出た値段", "出た時刻"]]


def scene_times():
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", usecols=["id", "入る時刻_utc"])
    return pd.Series(pd.to_datetime(M.入る時刻_utc).values, index=M.id)


def make_pairs(ids, group, t, now, other, way, val):
    """並べ直して持つ:今 → 表し方 → 度合いの高い順 → 新しい順 → id。"""
    ids = np.asarray(ids).astype(str); t = np.asarray(t).astype("datetime64[m]"); now, other, way = (np.asarray(x).astype(np.int32) for x in (now, other, way))
    val = np.asarray(val, np.float32); rank = np.argsort(np.argsort(ids))
    o = np.lexsort((rank[other], -t[other].astype(np.int64), -val, way, now))
    day = t.astype("datetime64[D]").astype(np.int64); day = day - day.min()
    return dict(ids=ids, 組=np.asarray(group).astype(str), t=t, day=day, now=now[o], other=other[o], way=way[o], val=val[o], pos={v: k for k, v in enumerate(ids)})


def load_pairs():
    z = np.load(PAIRS); assert [str(x) for x in z["表し方の名前"]] == list(REPS)
    return make_pairs(z["ids"], z["組"], z["時刻"], z["今"], z["相手"], z["表し方"], z["度合い"])


class Way:
    """やり方 1 つの結果を、似た相手の表の場面の順にそろえた物。known = 結果が出たと分かる時刻。"""

    def __init__(self, P, rows, groups=("主",)):
        n = len(P["ids"]); q = rows.set_index("id").reindex(P["ids"])
        self.pool = np.isin(P["組"], groups) & q.pips.notna().values
        self.R = q.R.values.astype(float); self.pips = q.pips.values.astype(float)
        self.known = (pd.to_datetime(q.出た時刻) + pd.Timedelta("1min")).values.astype("datetime64[m]")
        k = np.flatnonzero(self.pool); o = k[np.argsort(self.known[k], kind="stable")]
        self.kt, self.cum = self.known[o], np.r_[0, np.cumsum(self.R[o])]
        self.P = P

    def base(self, T):
        """T までに結果が出ている全部の場面の平均 R(無ければ NaN)。"""
        n = np.searchsorted(self.kt, T, "right")
        return np.where(n > 0, self.cum[n] / np.maximum(n, 1), np.nan)

    def partners(self, before=None):
        """使える相手だけ(24 時間以上前・結果が出ている)にして、同じ日は一番似た 1 つ。-> (今, 相手, 表し方, 度合い)"""
        P = self.P; n, k = P["now"], P["other"]
        ok = self.pool[n] & self.pool[k] & (P["t"][k] <= P["t"][n] - DAY) & (self.known[k] <= P["t"][n])
        if before is not None: ok &= P["t"][k] < np.datetime64(before)
        j = np.flatnonzero(ok); key = (n[j].astype(np.int64) * 8 + P["way"][j]) * 4096 + P["day"][k[j]]
        _u, first = np.unique(key, return_index=True); j = j[np.sort(first)]
        return n[j], k[j], P["way"][j], P["val"][j]

    def newest(self, today, before=None):
        """比べる相手「ただ新しい」: 使える相手を新しい順に 20 日分。"""
        P = self.P; k = np.flatnonzero(self.pool); k = k[np.argsort(-P["t"][k].astype(np.int64), kind="stable")]
        if before is not None: k = k[P["t"][k] < np.datetime64(before)]
        now, other = [], []
        for i in today:
            c = k[(P["t"][k] <= P["t"][i] - DAY) & (self.known[k] <= P["t"][i])]
            _u, first = np.unique(P["day"][c], return_index=True); c = c[np.sort(first)[::-1]][:NEWEST]      # 日ごとに一番新しい 1 つ、新しい日から
            now += [i] * len(c); other += list(c)
        return np.array(now, int), np.array(other, int)


def wl(p):
    return int((p > 0).sum()), int((p < 0).sum()), round(float(p.sum()), 1)


def band_table(w, P=None):
    P = w.P; rows = []; n_all = len(P["ids"])
    for half, a, z in HALF:
        today = np.flatnonzero(w.pool & (P["t"] >= np.datetime64(a)) & (P["t"] < np.datetime64(z)))
        before = a if a != HALF[0][1] else None        # 後半は、前半で作った事例集だけを相手にする
        overall = float(w.R[today].mean()); base = w.base(P["t"])
        isday = np.zeros(n_all, bool); isday[today] = True
        now, other, rep, val = w.partners(before); m = isday[now]; now, other, rep, val = now[m], other[m], rep[m], val[m]
        nn, no = w.newest(today, before)
        groups = [(r, name, lo, hi, (rep == x) & (val >= lo - 1e-6) & (val < hi - 1e-6), now, other) for x, r in enumerate(REPS) for name, lo, hi in BANDS]
        groups.append((NEW, "全部", 0, 0, np.ones(len(nn), bool), nn, no))
        tw, tl, tp = wl(w.pips[today])
        for r_, name, _lo, _hi, sel, N, O in groups:
            nw, ot = N[sel], O[sel]; p, R = w.pips[ot], w.R[ot]; days = len(np.unique(P["day"][ot])); win, lose, s = wl(p)
            r = dict(半分=half, 表し方=r_, 帯=name, 全体の回=len(today), 全体の勝ち=tw, 全体の負け=tl, 全体のpips=tp, 全体の平均R=round(overall, 3),
                     相手の回=len(ot), 相手の日数=days, 相手の勝ち=win, 相手の負け=lose, 相手のpips=s, 相手の平均R=round(float(R.mean()), 3) if len(ot) else "",
                     相手のR差=round(float(R.mean()) - overall, 3) if len(ot) else "", 相手の判定="" if days >= NEED_DAYS else UNKNOWN)
            cnt = np.bincount(nw, minlength=n_all); mean = np.bincount(nw, weights=R, minlength=n_all) / np.maximum(cnt, 1)
            split = (cnt >= SPLIT_DAYS) & ~np.isnan(base)
            r["30日分そろう場面"] = int((cnt[today] >= NEED_DAYS).sum()) if name in ("60以上の全部", "全部") else ""
            r["分けない場面"] = int(((cnt[today] > 0) & ~split[today]).sum())
            for label, who in (("良い", split & (mean > base + 1e-9)), ("悪い", split & (mean < base - 1e-9))):
                ids = np.flatnonzero(who); n2 = len(ids); gd = len(np.unique(P["day"][ot[who[nw]]])); w2, l2, s2 = wl(w.pips[ids])
                avg = float(w.R[ids].mean()) if n2 else np.nan
                r.update({f"{label}_回": n2, f"{label}_勝ち": w2, f"{label}_負け": l2, f"{label}_pips": s2, f"{label}_平均R": round(avg, 3) if n2 else "",
                          f"{label}_R差": round(avg - overall, 3) if n2 else "", f"{label}_相手の日数": gd, f"{label}_判定": "" if gd >= NEED_DAYS and n2 >= NEED_N else UNKNOWN})
            rows.append(r)
    return pd.DataFrame(rows)


def way_rows(R, way):
    return R[np.logical_and.reduce([R[c] == v for c, v in zip(WAY, way)])]


def is_main(T):
    return np.logical_and.reduce([T[c] == v for c, v in zip(WAY, MAIN_WAY)]) & (T.対象 == "主")


def run(path):
    R = load_results(path); P = load_pairs(); out = []
    for way, g in R.groupby(WAY, sort=False):
        for name, groups in POOLS:
            if name != "主" and way != MAIN_WAY: continue
            out.append(band_table(Way(P, g, groups)).assign(対象=name, **dict(zip(WAY, way))))
    T = pd.concat(out); T.insert(0, "組", [group_label(v) for v in T.対象])
    fake = is_fake(path); p = (WORK / f"bands_{Path(path).stem}.csv") if fake else TAB / "step_fm_bands.csv"
    head = (MARK + "(形だけの見本)。" if fake else "# 実験。観測専用。") + " 手順FM。作り方 code/step_fm_casebook.py\n"
    p.write_text(head + T.to_csv(index=False), encoding="utf-8")
    m = T[is_main(T) & (T.表し方 == "骨組み")]
    print(("にせの結果。" if fake else "") + "出した所:", p, "行", len(T))
    print(m[["半分", "帯", "相手の回", "相手の日数", "相手のR差", "良い_回", "良い_R差", "悪い_回", "悪い_R差", "30日分そろう場面"]].to_string(index=False))


# ---------------- にせの結果 ----------------
def scene_prices():
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#").set_index("id")
    M["sg"] = np.where(M.向き == "買い", 1, -1); return M


def make_fake(plant, seed=20270101):
    """値動きは読まない。持つ = 利確か損切りの値段で出る。もうけ = その値段 − 入る値段(入る値段は買値・売値の差を含むので、もう 1 度は引かない = royal_count と同じ)。"""
    P = load_pairs(); M = scene_prices(); t = P["t"]; rng = np.random.RandomState(seed); n = len(P["ids"])
    m = P["way"] == REPS.index("骨組み"); now, other, val = P["now"][m], P["other"][m], P["val"][m]
    start = np.searchsorted(now, np.arange(n + 1))
    main = P["組"] == "主"; win = np.zeros(n, bool); R = np.zeros(n); known = np.full(n, np.datetime64("2100-01-01", "m")); M = M.loc[P["ids"]]
    E, S, Tp, sg = (M[c].values.astype(float) for c in ("入る値段", "損切り", "利確", "sg"))
    mins = np.clip(rng.lognormal(np.log(180), 1.2, n), 2, 4320).astype(int); done = np.zeros(n, bool)
    for i in np.argsort(t, kind="stable"):
        p = .4
        if plant:
            j = slice(start[i], start[i + 1]); k = other[j][val[j] >= 65]
            k = k[main[k] & done[k] & (known[k] <= t[i]) & (t[k] <= t[i] - DAY)]
            _u, first = np.unique(P["day"][k], return_index=True); k = k[first]
            if len(k) >= SPLIT_DAYS:
                base = R[main & done & (known <= t[i])].mean(); p = .75 if R[k].mean() > base else .12
        win[i] = rng.rand() < p; ex = Tp[i] if win[i] else S[i]
        R[i] = sg[i] * (ex - E[i]) / (sg[i] * (E[i] - S[i])); known[i] = t[i] + np.timedelta64(int(mins[i]) + 1, "m"); done[i] = True
    frames = []
    for a in CHOICES[0]:
        for b in CHOICES[1]:
            for c in CHOICES[2]:
                for e in CHOICES[3]:
                    main_way = (a, b, c, e) == MAIN_WAY
                    w = win if main_way else np.where(rng.rand(n) < .85, win, ~win)
                    ex = np.where(w, Tp, S)
                    if c != "持つ": ex = np.where(w, np.round(E + (Tp - E) * rng.uniform(.4, 1, n), 3), S)
                    pips = np.round(100 * sg * (ex - E), 1); dur = mins if main_way else np.maximum(2, (mins * rng.uniform(.5, 1.2, n)).astype(int))
                    frames.append(pd.DataFrame({"id": P["ids"], "入り方": a, "損切り": b, "降り方": c, "入り直し": e, "pips": pips, "R": np.round(pips / (100 * sg * (E - S)), 4),
                                                "出た値段": np.round(ex, 3), "出た時刻": np.datetime_as_string(t + (dur * np.timedelta64(1, "m")), unit="m")}))
    return pd.concat(frames, ignore_index=True)


def fake_path(plant): return WORK / ("FAKE_results_shikake.csv" if plant else "FAKE_results_ransu.csv")


def fake():
    WORK.mkdir(parents=True, exist_ok=True)
    for plant in (False, True):
        X = make_fake(plant); fake_path(plant).write_text(f"{MARK}(乱数{'+ 骨組みが似ていると勝つ仕掛け' if plant else 'だけ'})。本物の値動きから作っていない。\n" + X.to_csv(index=False), encoding="utf-8")
        print(fake_path(plant), len(X), "行")


def check():
    P = load_pairs()
    for plant in (False, True):
        T = band_table(Way(P, way_rows(load_results(fake_path(plant)), MAIN_WAY)))
        print("仕掛けあり" if plant else "乱数だけ", "(今の場面の平均 R: 相手が良い時 − 悪い時。30日分・30回ある行だけ)")
        for rep in REPS + (NEW,):
            q = T[(T.表し方 == rep) & (T.良い_判定 == "") & (T.悪い_判定 == "")]
            g = [float(x.良い_R差) - float(x.悪い_R差) for x in q.itertuples()]
            print(f"  {rep}: 行 {len(q)}、差 最小 {min(g, default=0):+.2f} 最大 {max(g, default=0):+.2f}")
        q = T[(T.良い_判定 == "") & (T.悪い_判定 == "") & (T.表し方 != NEW)]
        w = Way(P, way_rows(load_results(fake_path(plant)), MAIN_WAY)); sd = float(np.nanstd(w.R[w.pool]))
        z = (q.良い_R差.astype(float) - q.悪い_R差.astype(float)) / (sd * np.sqrt(1 / q.良い_回.astype(float) + 1 / q.悪い_回.astype(float)))   # 差 ÷ たまたまの幅
        sk = z[q.表し方 == "骨組み"]; other = z[q.表し方 != "骨組み"]
        print(f"  差÷たまたまの幅: 骨組み {sk.min():+.1f}〜{sk.max():+.1f}({len(sk)} 行)、ほか {other.min():+.1f}〜{other.max():+.1f}({len(other)} 行)")
        if plant: assert len(sk) and (sk > 2).all() and (sk > 5).sum() >= 2, sk.values
        else: assert (z.abs() < 3).all(), z.values
    print("合格: 仕掛けは骨組みの帯に出る / 乱数だけでは出ない")


# ---------------- 手で数えた例 ----------------
def test():
    # 名: (入る時刻, R, 出た時刻)。pips = 10 × R。F は結果が遅い(3/20)。X は T1 の 19 時間前。U は後半。
    S = dict(H=("2022-02-28 10", -1, "2022-02-28 12"), A=("2022-03-01 10", 2, "2022-03-01 12"), B=("2022-03-02 10", -1, "2022-03-02 12"), C=("2022-03-03 10", 2, "2022-03-03 12"),
             D=("2022-03-04 10", -1, "2022-03-04 12"), E=("2022-03-07 10", -1, "2022-03-07 12"), F=("2022-03-08 10", 2, "2022-03-20 12"), G=("2022-03-08 11", 2, "2022-03-08 12"),
             X=("2022-03-09 15", -1, "2022-03-09 16"), T1=("2022-03-10 10", 2, "2022-03-10 12"), T2=("2022-03-11 10", -1, "2022-03-11 12"), T3=("2022-03-12 10", -1, "2022-03-12 12"),
             U=("2023-02-01 10", 2, "2023-02-01 12"), T4=("2023-02-06 10", 2, "2023-02-06 12"))
    pairs = dict(T1=dict(A=80, B=76, C=90, D=78, E=75, F=99, G=76, X=98), T2=dict(A=80, B=80, D=80, E=80, H=80), T3=dict(B=80, D=80, E=80, H=80), T4=dict(A=80, B=80, D=80, E=80, H=80, U=99))
    ids = list(S); now, other, val = zip(*[(ids.index(i), ids.index(j), v) for i, L in pairs.items() for j, v in L.items()])
    P = make_pairs(ids, ["主"] * len(ids), [np.datetime64(v[0] + ":00") for v in S.values()], now, other, [0] * len(now), val)
    rows = pd.DataFrame([dict(id=i, pips=10 * v[1], R=v[1], 出た時刻=v[2] + ":00") for i, v in S.items()])
    w = Way(P, rows); n, k, _m, _v = w.partners()
    got = {(ids[a], ids[b]) for a, b in zip(n, k)}
    assert ("T1", "F") not in got, "結果がまだ出ていない相手が残った"; assert ("T1", "X") not in got, "24 時間より近い相手が残った"; assert len(got) == 6 + 5 + 4 + 6
    assert abs(float(w.base(np.datetime64("2022-03-10T10:00"))) - (2 - 1 - 1 + 2 - 1 - 1 + 2 - 1) / 8) < 1e-9       # H A B C D E G X(F はまだ)
    T = band_table(w); T = T[T.表し方 == "骨組み"].set_index(["半分", "帯"]); a, b = HALF[0][0], HALF[1][0]
    cols = ["相手の回", "相手の日数", "相手の勝ち", "相手の負け", "相手のpips", "良い_回", "良い_勝ち", "良い_負け", "良い_pips", "悪い_回", "悪い_勝ち", "悪い_負け", "悪い_pips", "分けない場面"]
    # T1: 平均 (2-1+2-1-1+2)/6=+0.50 > 全体 +0.125 → 良い。T2: -0.40 < → 悪い。T3: 4 日 → 分けない。T4: -0.40 < 全体 → 悪い(U は後半なので相手にしない)。
    want = {(a, "75以上"): (15, 7, 4, 11, -30, 1, 1, 0, 20, 1, 0, 1, -10, 1), (a, "60以上の全部"): (15, 7, 4, 11, -30, 1, 1, 0, 20, 1, 0, 1, -10, 1), (a, "70〜75"): (0,) * 14,
            (b, "75以上"): (5, 5, 1, 4, -20, 0, 0, 0, 0, 1, 1, 0, 20, 0)}
    for key, x in want.items():
        g = tuple(float(T.loc[key, c]) for c in cols); assert g == tuple(map(float, x)), (key, g, x)
        assert T.loc[key, "相手の判定"] == UNKNOWN
    assert (T.loc[(a, "75以上"), "全体の回"], T.loc[(a, "75以上"), "全体の勝ち"], T.loc[(a, "75以上"), "全体のpips"]) == (12, 5, 10 * (2 * 5 - 7))
    assert float(T.loc[(a, "75以上"), "良い_平均R"]) == 2 and abs(float(T.loc[(a, "75以上"), "良い_R差"]) - (2 - 3 / 12)) < .001
    assert T.loc[(a, "60以上の全部"), "30日分そろう場面"] == 0
    print("手で数えた例: 帯の数が全部合った。24時間・結果がまだの相手・5 日未満は分けない・後半は前半だけ、も合った。")
    # にせの「持つ」は、出た値段 = 利確か損切り、もうけ = その差
    Z = make_fake(True); Z = Z[Z.降り方 == "持つ"].join(scene_prices()[["入る値段", "損切り", "利確", "sg"]].rename(columns={"損切り": "損切りの値段"}), on="id")
    at_tp = np.abs(Z.出た値段 - Z.利確) < 5e-4; assert (at_tp | (np.abs(Z.出た値段 - Z.損切りの値段) < 5e-4)).all()
    assert np.abs(Z.pips - 100 * Z.sg * (Z.出た値段 - Z.入る値段)).max() < .051 and ((Z.pips > 0) == at_tp).all()
    WORK.mkdir(parents=True, exist_ok=True); q = WORK / "FAKE_royal_format.csv"      # royal_count の表の形も同じ pips になるか
    q.write_text(MARK + "\nid,向き,入る値段,出た値段,損切り,出た時刻\nSYN1,買い,150.000,150.200,149.900,2022-03-01T10:00\nSYN2,売り,150.000,150.100,150.100,2022-03-01T10:00\nSYN3,買い,150.000,,149.900,\n", encoding="utf-8")
    z = load_results(q).set_index("id"); assert list(z.index) == ["SYN1", "SYN2"] and np.allclose(z.pips, [20, -10]) and np.allclose(z.R, [2, -1])
    for sg, E, stop, tp in ((1, 150.0, 149.9, 150.25), (-1, 150.0, 150.1, 149.75)):
        for ex in (stop, tp):
            bars, k = after_bars(q, "SYN1", {"SYN1"}, sg, E, ex, stop, tp)
            lo, hi = min(stop, tp), max(stop, tp); assert all(lo < b[2] and b[1] < hi for b in bars[:k]), "降りる前に線を越えた作り物の足"
            assert abs((bars[k][1] if ex > E else bars[k][2]) - ex) < 1e-9, "降りた足が出た値段に届いていない"
    print("にせの「持つ」: 出た値段は利確か損切り、もうけはその差。作り物の足は降りる足で初めて線に着く。")
    for r, sid in ((q, "SYN9"), (TAB / "ROYAL1_TRADES.csv.gz", "SYN1")):
        try: after_bars(r, sid, {"SYN1"}, 1, 150.0, 150.2, 149.9, 150.2); raise AssertionError("入った後が描けてしまう")
        except SystemExit as e: assert "入った後は描かない" in str(e)
    print("入った後の足: 数える前の本物と、見本でない場面は止まる。にせは作り物の足だけ。")
    for bad in (TAB / "ROYAL1_TRADES.csv.gz", WORK.parent / "ROYAL1_TRADES.csv"):
        try: load_results(bad); raise AssertionError("門を通らずに本物を開いた")
        except SystemExit as e: print("本物の名前では止まる:", bad.name, "->", str(e).strip().splitlines()[0][:90])


# ---------------- 絵 ----------------
def pics(path=None):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "IPAGothic"; plt.rcParams["axes.unicode_minus"] = False
    sys.path.insert(0, str(ROOT / "scripts"))
    from picture_gate import IF_WORDS, NOTICE, SKIP, ai_eye, headline, load_looked
    looked = load_looked(HERE / "LOOKED.csv")             # 読むだけ

    def banner(fig, sid):                              # 一番上の 2 行(M767)。理由は折り返すだけで切らない
        h = fig.get_figheight(); y = lambda inch: 1 - inch / h
        text, skip = ai_eye(looked, sid); n = 75 if fig.get_figwidth() >= 16 else 62
        fig.text(.5, y(.2), NOTICE, fontsize=15, ha="center", va="center")
        lines = [""]
        for w in re.findall(r"[0-9A-Za-z.]+|.", text):      # 数字や pips の途中では折らない
            if len(lines[-1]) + len(w) > n: lines.append("")
            lines[-1] += w
        assert "".join(lines) == text
        fig.text(.5, y(.4), "\n".join(lines), fontsize=13, ha="center", va="top", color="#d32f2f" if skip else "#000")
        if skip: fig.text(.008, y(.3), SKIP, fontsize=28, color="#d32f2f", va="center")
    path = path or fake_path(True); R = load_results(path); fk = is_fake(path); times = scene_times(); P = load_pairs(); w = Way(P, way_rows(R, MAIN_WAY))
    res = pd.Series(w.pips, index=P["ids"]); n_, k_, m_, v_ = w.partners(); isk = m_ == REPS.index("骨組み")
    tag = "にせの結果(形だけの見本)" if fk else "実験・観測専用"; nise = "(にせ)" if fk else ""
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#").set_index("id")
    K = pd.DataFrame(dict(今=P["ids"][n_[isk]], 相手=P["ids"][k_[isk]], 度合い=v_[isk])); K["相手の日"] = times.reindex(K.相手).dt.strftime("%Y-%m-%d").values
    g = K[times.reindex(K.今).values >= np.datetime64(HALF[1][1])].groupby("今").agg(n=("相手", "size"), top=("度合い", "max"))
    i = g[g.n >= NEED_DAYS].sort_values(["top", "n"], ascending=False).index[0]
    near = K[K.今 == i].head(5); sample = {i} | set(near.相手)                # K は今の場面ごとに似た順
    sp = importlib.util.spec_from_file_location("fm_cv", HERE / "code/step_cv_build.py"); V = importlib.util.module_from_spec(sp); sp.loader.exec_module(V)
    _m1, _c, d = V.A.load(); assert str(d.end["M5"][-1])[:10] <= "2024-02-01"
    o, h, l, c = d.arr["M5"]; end = d.end["M5"]
    words = pd.concat([pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)[["id", "words5"]] for f in ("step_de_ways.csv.gz", "step_eb2_new_mats.csv.gz")]).drop_duplicates("id").set_index("id").words5
    it = pd.read_csv(TAB / "step_ck_items3.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    counted = None if fk else pd.read_csv(path, comment="#").set_index("id")

    jst = lambda t, f="%H:%M": (pd.Timestamp(t) + pd.Timedelta(hours=9)).strftime(f)   # 絵の時刻は全部日本時間(UTC+9)

    def candle(ax, k, bar, flip):
        op, hi, lo, cl = bar; up = (cl >= op) != flip                 # 逆に描く時は色も見た目の上げ下げに合わせる
        col = "#0a8a3a" if up else "#cc2222"; ax.plot([k, k], [lo, hi], color=col, lw=.7)       # 緑=上げ・赤=下げ(振り返りの絵と同じ)
        ax.add_patch(plt.Rectangle((k - .35, min(op, cl)), .7, max(abs(cl - op), .002), color=col))

    def draw(ax, sid, after=False, flip=False, lines=True):
        x = M.loc[sid]; T = times[sid]; n = int(np.searchsorted(end, np.datetime64(T), "right")); a = n - 72        # ここは入る時刻までに閉じた足だけ
        for k, j in enumerate(range(a, n)): candle(ax, k, (o[j], h[j], l[j], c[j]), flip)
        E = float(x.入る値段); sg = 1 if x.向き == "買い" else -1; right = 72
        if after:
            ex = float(way_rows(R, MAIN_WAY).set_index("id").at[sid, "出た値段"])
            bars, kx = after_bars(path, sid, sample, sg, E, ex, float(x.損切り), float(x.利確),
                                  lambda: (o, h, l, c, end), T, None if fk else pd.Timestamp(counted.at[sid, "出た時刻"]))
            for k, bar in enumerate(bars): candle(ax, 72 + k, bar, flip)
            right = 72 + len(bars); ax.axvspan(71.5, right - .5, color="#9e9e9e", alpha=.18, zorder=0)
            ax.plot([71.5], [E], marker=">", ms=9, color="#000", ls="none", zorder=5); ax.plot([72 + kx], [ex], marker="X", ms=10, color="#ff9800", mec="#000", ls="none", zorder=5)
            ax.text(.5, -.07 if lines else -.09, ("灰色 = 入った後(作り物の足・にせ)" if fk else "灰色 = 入った後") + "\n▶入った所 ×降りた所", transform=ax.transAxes, fontsize=7, ha="center", va="top")
        if lines:                                                      # 字は線と重ねず、右の余白へ
            for v, col, nm in ((x.入る値段, "#000", "入る"), (x.損切り, "#d32f2f", "損切り"), (x.利確, "#2e7d32", "利確")):
                ls = "--" if nm != "入る" else "-"; nm = IF_WORDS[nm]
                ax.axhline(v, color=col, lw=.8, ls=ls)
                ax.annotate(f"{nm} {v:.3f}", (1.008, v), xycoords=("axes fraction", "data"), fontsize=8, va="center", ha="left", color=col, annotation_clip=False)
        else: ax.axhline(E, color="#000", lw=.7)
        ax.set_xlim(-1, right); ax.tick_params(labelsize=7); ax.grid(alpha=.15)
        ticks = [k for k in (range(0, right, 12) if lines else (0, 48)) if a + k < len(end)]           # 足の始まりの時刻(日本時間)
        ax.set_xticks(ticks); ax.set_xticklabels([jst(end[a + k] - np.timedelta64(5, "m"), "%d日%H:%M" if lines else "%H:%M") for k in ticks])
        if flip: ax.invert_yaxis()

    x = M.loc[i]; sg = 1 if x.向き == "買い" else -1
    head = f"場面の札(組: {group_label('主')})  {i}  {x.向き}  入る時刻 {jst(times[i], "%Y-%m-%d %H:%M")}(日本時間)  {headline(sg, x.入る値段, x.損切り, x.利確)}"
    fig = plt.figure(figsize=(16, 12.4)); G = fig.add_gridspec(3, 5, height_ratios=[2.2, 1.7, 1.8], hspace=.42, wspace=.3, top=.852, bottom=.13)
    banner(fig, i); fig.suptitle(f"{tag}\n{head}", fontsize=14, y=1 - .9 / 12.4)
    ax = fig.add_subplot(G[0, :3]); draw(ax, i); ax.set_title("入る前の絵(5分足 72 本。入る時刻より後は描かない。時刻は日本時間)  緑=上げ・赤=下げ", fontsize=10, loc="left")
    ax = fig.add_subplot(G[0, 3:]); ax.axis("off")
    marks = it.loc[i][[c_ for c_ in it.columns if len(c_) == 3 and c_[0] == "K" and c_[1:].isdigit()]].value_counts() if i in it.index else pd.Series(dtype=int)
    ax.text(.14, 1, "状況の言葉(古い → 今):\n" + str(words.get(i, "言葉が無い")).replace(" → ", " →\n", 2) + "\n\n45 項目の表: " + ("・".join(f"{k} {v}" for k, v in marks.items() if k in ("○", "×", "まだ", "分からない", "対象外")) or "行が無い"), va="top", fontsize=10, transform=ax.transAxes)
    mine = R[R.id == i].set_index(WAY)
    ax = fig.add_subplot(G[1, :]); ax.axis("off"); ax.set_title(f"やった事ごとの結果{nise}。1 マス = 入り直し無し / あり の pips(損切り幅の何倍)", fontsize=10, loc="left")
    def one(key): return f"{mine.loc[key].pips:+.1f}({mine.loc[key].R:+.1f})" if key in mine.index else "無し"
    cell = [[" / ".join(one((a, b, c_, e)) for e in CHOICES[3]) for c_ in CHOICES[2]] for a in CHOICES[0] for b in CHOICES[1]]
    names = [f"{a}・\n損切り {b}" for a in CHOICES[0] for b in CHOICES[1]]      # 行の名前も普通の欄にする(行見出しは右が切れる)
    tb = ax.table(cellText=[[n] + row for n, row in zip(names, cell)], colLabels=["入り方・損切り"] + [f"降り方 {c_}" for c_ in CHOICES[2]], colWidths=[.16] + [.21] * 4, bbox=[0, 0, 1, .97], cellLoc="center")
    tb.auto_set_font_size(False); tb.set_fontsize(9)
    for k, r in enumerate(near.itertuples()):
        ax = fig.add_subplot(G[2, k]); flip = M.at[r.相手, "向き"] != x.向き; draw(ax, r.相手, after=True, flip=flip, lines=False); v = res[r.相手]
        ax.set_title(f"似た場面{k + 1}: {r.相手} {M.at[r.相手, '向き']}" + ("(上下を逆に描いた)" if flip else "") + f"\n{jst(times[r.相手], "%Y-%m-%d")}(日本時間)  度合い {r.度合い:.1f}%\n{'勝ち' if v > 0 else '負け'} {v:+.1f}pips{nise}", fontsize=9, color="#2e7d32" if v > 0 else "#d32f2f")
    n5 = res.reindex(near.相手); best = []; me = P["pos"][i]
    for way, g_ in R.groupby(WAY, sort=False):                    # この場面の相手(60% 以上の全部)で、やり方ごとの平均
        ww = Way(P, g_); a_, b_, c_, _v = ww.partners(); sel = (a_ == me) & (c_ == REPS.index("骨組み"))
        if sel.sum() >= NEED_DAYS: best.append((float(ww.R[b_[sel]].mean()), int(sel.sum()), float(ww.pips[b_[sel]].sum()), way, float(ww.base(P["t"][me]))))
    sel = K[K.今 == i]; mine_mean = float(w.R[[P["pos"][j] for j in sel.相手]].mean()); base = float(w.base(P["t"][me]))
    fig.text(.01, .062, f"似た場面 上の 5 つ{nise}: 勝ち {int((n5 > 0).sum())}・負け {int((n5 < 0).sum())}・{n5.sum():+.1f}pips。60% 以上の全部 {len(sel)} 日分: 主のやり方の平均 {mine_mean:+.2f}(その時までの全体 {base:+.2f})→ 相手は「{'良い' if mine_mean > base else '悪い'}」。", fontsize=11)
    if best:
        m_, d_, p_, way, b0 = max(best)
        fig.text(.01, .038, f"この形で一番良いやり方{nise}: 入り方 {way[0]}・損切り {way[1]}・降り方 {way[2]}・入り直し {way[3]}。{d_} 日分で 1 回平均 {m_:+.2f}(損切り幅の何倍)・{p_:+.0f}pips、同じやり方の全体 {b0:+.2f}。{len(best)} 通りから一番を選んだので良く見える。", fontsize=11)
    else: fig.text(.01, .038, f"この形で一番良いやり方: {UNKNOWN}({NEED_DAYS} 日分に届かない)", fontsize=11)
    fig.text(.01, .012, RULE, fontsize=9)
    save(plt, fig, "FM_CARD_01.png")

    fig, ax = plt.subplots(figsize=(14, 7))                          # 札の場面自身の入った後は、別の絵(本物は数え終わった後だけ)
    draw(ax, i, after=True); v = res[i]
    ax.set_title(f"{tag}  2 枚目: 入った後\n{head}\n{'勝ち' if v > 0 else '負け'} {v:+.1f}pips{nise}  主のやり方(すぐ・今・持つ・入り直し無し)", fontsize=12)
    banner(fig, i); fig.subplots_adjust(right=.88, top=.77, bottom=.1)
    save(plt, fig, "FM_CARD_01_AFTER.png")

    T = band_table(w)
    cols = ["表し方", "帯", "相手\n回", "相手\n日分", "相手\n勝-負", "相手\npips", "相手の平均\n(全体との差)", "相手が良い時の今の場面\n回・勝-負・pips", "平均の差", "相手が悪い時の今の場面\n回・勝-負・pips", "平均の差", "30日分\nそろう場面"]
    fig, axes = plt.subplots(2, 1, figsize=(16, 13))
    fig.suptitle(f"{tag}\n似ている度合いの帯ごと(主のやり方: すぐ・今・持つ・入り直し無し。組: 主(1,693)のうち線の場面。平均 = もうけ÷損切り幅)" + ("\nにせには「骨組みが似ていると勝つ」仕掛けを入れてある" if fk else ""), fontsize=13)
    for ax, (half, _a, _z) in zip(axes, HALF):
        q = T[T.半分 == half]; f = q.iloc[0]; cell = []
        for r in q.to_dict("records"):
            def grp(k): return (UNKNOWN if r[f"{k}_判定"] else f"{r[k + '_回']}回 {r[k + '_勝ち']}-{r[k + '_負け']} {r[k + '_pips']:+.0f}", "" if r[f"{k}_判定"] else f"{r[k + '_R差']:+.2f}")
            u = r["相手の日数"] < NEED_DAYS
            cell.append([r["表し方"], r["帯"], r["相手の回"], r["相手の日数"], f"{r['相手の勝ち']}-{r['相手の負け']}", f"{r['相手のpips']:+.0f}", UNKNOWN if u else f"{r['相手の平均R']:+.2f}({r['相手のR差']:+.2f})",
                         *grp("良い"), *grp("悪い"), "" if r["30日分そろう場面"] == "" else f"{r['30日分そろう場面']}/{r['全体の回']}"])
        ax.axis("off"); ax.set_title(f"{half}  全体: {f.全体の回}回 {f.全体の勝ち}勝{f.全体の負け}敗 {f.全体のpips:+.0f}pips 平均 {f.全体の平均R:+.2f}", fontsize=11, loc="left")
        tb = ax.table(cellText=cell, colLabels=cols, colWidths=[.085, .075, .055, .045, .08, .055, .09, .16, .05, .16, .05, .065], bbox=[0, 0, 1, .98], cellLoc="center"); tb.auto_set_font_size(False); tb.set_fontsize(8.5)
        for k, r in enumerate(q.表し方, 1):
            if r in ("勢い", "言葉"):
                for j in range(len(cols)): tb[k, j].set_facecolor("#f1f1f1")
    fig.tight_layout(rect=(0, .025, 1, .95)); fig.text(.01, .008, RULE, fontsize=10)
    save(plt, fig, "FM_BAND_01.png")
    print("札の場面", i, "似た場面の日数", len(sel))
    print("30日分そろう場面", T[T.帯.isin(["60以上の全部"])][["半分", "表し方", "30日分そろう場面", "全体の回", "分けない場面"]].to_string(index=False))


def after_bars(results, sid, allowed, side_sg, entry, exit_px, stop, target, load_bars=None, t_in=None, t_out=None):
    """入った後の足 -> (足の list[(始, 高, 安, 終)], 降りた足の番号)。入った後の足に触れるのはここだけ。
    にせ: 値動きを読まない。見本の場面(allowed)だけ、入る値段から降りる値段へ向かう作り物の足を返す(降りる足より前は、損切りと利確の間)。
    本物: 数えた表(tables/ROYAL1_TRADES.csv.gz)があり、その表で門を全部通った時だけ読む。"""
    if is_fake(results):
        if sid not in allowed: raise SystemExit(f"入った後は描かない: にせの時は見本の場面だけ({sid})")
        rng = np.random.RandomState(zlib.crc32(sid.encode()) % (2 ** 32)); k = int(rng.randint(8, 18)); unit = abs(entry - stop)
        lo, hi = min(stop, target) + unit / 20, max(stop, target) - unit / 20
        path = np.clip(np.linspace(entry, exit_px, k + 2)[1:k + 1] + rng.normal(0, unit / 6, k), lo, hi)
        path = np.r_[path, exit_px, exit_px + np.cumsum(rng.normal(0, unit / 6, 4))]; out, prev = [], entry
        for j, c in enumerate(path):
            top = max(prev, c) + abs(rng.normal(0, unit / 10)); bot = min(prev, c) - abs(rng.normal(0, unit / 10))
            if j < k: top, bot = min(top, max(hi, prev)), max(bot, min(lo, prev))
            if j == k: top, bot = (exit_px, bot) if exit_px > entry else (top, exit_px)
            out.append((prev, max(top, prev, c), min(bot, prev, c), c)); prev = c
        return out, k
    counted = TAB / "ROYAL1_TRADES.csv.gz"
    if Path(results).resolve() != counted.resolve() or not counted.exists(): raise SystemExit("入った後は描かない: 数え終わった表が無い")
    gate(results)
    o, h, l, c, end = load_bars(); n = int(np.searchsorted(end, np.datetime64(t_in), "right")); m = int(np.searchsorted(end, np.datetime64(t_out), "right"))
    return [(o[j], h[j], l[j], c[j]) for j in range(n, min(m + 1, len(c)))], m - n


def save(plt, fig, name):
    import io
    from PIL import Image
    stem = Path(name).stem                               # 前の版は上書きしない。一番新しい版の次の番号
    old = [1 if q.stem == stem else int(q.stem[len(stem) + 2:]) for q in PICS.glob(f"{stem}*.png") if q.stem == stem or q.stem[len(stem):].startswith("_v")]
    p = PICS / (name if not old else f"{stem}_v{max(old) + 1}.png")
    for dpi in (100, 90, 80, 70):                       # 色を 64 に減らして 300KB に収める
        b = io.BytesIO(); fig.savefig(b, format="png", dpi=dpi); Image.open(b).convert("RGB").quantize(64).save(p, optimize=True)
        if p.stat().st_size <= 300_000: break
    plt.close(fig); print(p, p.stat().st_size)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE / "code"))
    sys.argv[1:] = use_place(sys.argv[1:])
    cmd = sys.argv[1]
    if cmd == "run": run(sys.argv[2])
    elif cmd == "pics": pics(*sys.argv[2:3])
    else: dict(fake=fake, test=test, check=check, pics=pics)[cmd]()
