"""実験。観測専用 / READY通知不可 / 売買未使用。手順PM(確率の表で決める降り方)と xR(平均線に乗って降りてを続ける形)の部品。
決まりの文は MOMENTUM_EXIT_PLAN.md の「確率の表で決める降り方」から下。数字と定義は全部 AI の仮。

  states(trades, m1) -> 1 行 = 場面 × 閉じた 5 分足
  hold_value(states, exits_xA) -> 持つ値打ち(2 枚の表 xP1=a×b1・xP2=a×b2 で、1 場面 1 マス 1 回)
  fit(states, hold, year1) -> マスの表(表ごとに 15 マス)
  apply(trades, m1, cells, reentry) -> 1 回 1 行(cells は 1 枚の表の分)
  ride(trades, m1) -> xR
  leave_one_month_out(trades, m1, exits_xA, table, reentry, year1) / compare(a, b)
  run_real() -> 数えるプログラム(royal_count.py)が結果を出した後だけ。門を通らなければ止まる
trades の列: id・向き(買い/売り)・入る時刻_utc・入る値段・損切り・利確。m1 は DataFrame(t, Bid/Ask の OHLC)か Market。
exits_xA の列: id・出た時刻・出た値段・理由(損切り/利確/まだ。ROYAL1_TRADES と同じ)。

文に無い所(仮の読み。コードでは「仮N」):
 仮1  「入った後に始まった 5 分足」= 始まりが入る時刻以上(同じ時刻の足は入れる)。持っている間に閉じた足だけ。
 仮2  「同じ足で損切りか利確に当たった時は入れない」の足 = 状態を見る 5 分足(当たった足では、もう持っていないので状態を作らない)。
      次の 1 分足の中で後から当たる時は入れる(外すと先を見て選ぶ事になる)。次の始値がもう損切り・利確の外の時は入れない(降りる前に xA が終わる)。
 仮3  b1 の山は step_dd_motion と同じく出る側の値段(売りは Ask の安値)。b2 の 5 分足と平均線は xC と同じ Bid。
 仮4  b2 の「側にある」「動いている」は同じ値なら「はい」にしない。平均線が足りない(23 本未満)所は xP2 に入れない。
 仮5  xA が「まだ」の場面は、持つ値打ち・比べ方に入れない。
 仮6  日は UTC の日付。前の 1 年は入る時刻で分ける(出る時刻が 2023-02 に掛かる場面もそのまま使う)。
 仮7  「五分の見込み」の今の値段 = a を出したのと同じ 1 分足の終値。
 仮8  入り直しの「一番先の値段」= 入ってから降りるまでの 1 分足の Bid の高値(売りは安値。ひげを含む)。越えるのは Bid の 5 分足の終値。
 仮9  入り直しは、越えた最初の足だけ見る(2 倍に足りなければそこで終わり。追記 7 の入り直しと同じ)。
 仮10 入り直した後は降りず、損切りか利確まで持つ(降りるのは「初めて」の 1 回)。
 仮11 xR の「戻った」= 平均線の反対側・同じ値から、入る向きの側へ出た時。2 倍に足りない後は、一度反対側へ出てから次の戻りを見る。
      降りている間に損切りか利確の値段に当たったら、その場面は終わり。
 仮12 比べ方の勝ち = 場面の全部の回の pips の和がプラス(0 は勝ちでも負けでもない)。引き直しは 2,000 回・95%・種 20270101。
python -B step_pm_prob.py test [hand gate others future trap layout]   作り物の試験(本物の値動きは読まない)
python -B step_pm_prob.py random A B    乱歩の試し。種 A 以上 B 未満
python -B step_pm_prob.py run           本物(run_real)"""
import importlib.util
import json
import sys
import tempfile
import types
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
_sp_bn = importlib.util.spec_from_file_location("pm_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = importlib.util.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)
CODE = FOLDER / "code"
TAB = FOLDER / "tables"

EPS, PIP = 1e-9, 0.01
YEAR1 = (pd.Timestamp("2022-02-11"), pd.Timestamp("2023-02-01"))      # 前の 1 年(終わりは含まない)
YEAR2 = (pd.Timestamp("2023-02-01"), pd.Timestamp("2024-02-01"))
TABLES = {"xP1": "b1", "xP2": "b2"}
A_EDGES = (-0.5, 0.0, 1.0, 2.0)
A_NAMES = ("-0.5未満", "-0.5以上0未満", "0以上1未満", "1以上2未満", "2以上")
MIN_SCENES, BOOT, SEED = 30, 2000, 20270101
STATE_COLS = ["id", "向き", "入る時刻", "入る値段", "損切り", "利確", "足の終わり", "now", "a", "a_マス", "b1", "b1_マス", "b2", "b2_マス", "次の時刻", "次の始値", "始値で決着"]
LEG_COLS = ["id", "何回目", "向き", "入った時刻", "入った値段", "出た時刻", "出た値段", "理由", "損切り", "利確", "pips", "R"]


_GATED = False          # 本物の入口(run_real())が門を通した後だけ True


def _guard(ids):
    """門を通した入口から呼ばれた時か、作り物(id が SYN で始まる)の時だけ集計できる。"""
    if _GATED: return
    bad = [str(i) for i in ids if not str(i).startswith("SYN")]
    if bad: raise SystemExit(f"数えない: 門を通っていないのに本物の id {bad[:3]}")


def stop_if(bad, message):
    if bad: raise SystemExit("数えない: " + message)


def _load(name, file):
    sp = importlib.util.spec_from_file_location(name, CODE / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B2 = _load("pm_boot2", "step_boot2.py")          # 確率と幅(追記 27)
E2 = _load("pm_ed", "step_ed_engine.py")      # 1 分足の道具(当たり方・xA・xC)。読み込むだけでは値動きを読まない


class Market:
    def __init__(self, m1):
        stop_if(not m1.t.is_monotonic_increasing or m1.t.duplicated().any(), "1 分足が時刻の順でない・重なりがある")
        b = self.b = E2.Bars(m1); F = self.F = E2.five(b)
        key = b.t.astype("datetime64[s]").astype(np.int64) // 300
        st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
        self.peak_side = {1: F["h"], -1: -np.minimum.reduceat(b.al, st)}     # 仮3: 出る側を入る向きが上に
        c = F["c"]; self.ma = np.full(len(c), np.nan)
        if len(c) >= 20: self.ma[19:] = np.lib.stride_tricks.sliding_window_view(c, 20).mean(axis=1)
        H = self.peak_side
        self.peaks = {}
        for side, h in H.items():                        # 左右 2 本の山(step_dd_motion.is_peak と同じ)
            if len(h) >= 5: self.peaks[side] = 2 + np.flatnonzero((h[2:-2] > h[:-4]) & (h[2:-2] > h[1:-3]) & (h[2:-2] >= h[3:-1]) & (h[2:-2] >= h[4:]))
            else: self.peaks[side] = np.array([], dtype=int)
        self.b2 = {}
        for side in (1, -1):                             # 仮4
            v = np.full(len(c), -1)
            if len(c) >= 23: v[22:] = (side * (c[22:] - self.ma[22:]) > EPS).astype(int) + (side * (self.ma[22:] - self.ma[19:-3]) > EPS).astype(int)
            self.b2[side] = v
        self.end_s = np.datetime_as_string(F["end"], unit="m").astype(object)
        self.seen = {}                                   # 場面ごとの状態(同じ場面を何度も作り直さない)


def market(m1):
    return m1 if isinstance(m1, Market) else Market(m1)


def _scene(M, r):
    """trades の 1 行 -> (向き, 入る 1 分足, 値段, 損切り, 利確, 損切り幅)。入る値段が始値と違えば止まる。"""
    stop_if(r["向き"] not in ("買い", "売り"), f"{r['id']}: 向きが 買い・売り でない")
    s = 1 if r["向き"] == "買い" else -1; i0 = M.b.entry_index(r["入る時刻_utc"])
    entry, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
    stop_if(abs(float(M.b.entry_px(s, "o")[i0]) - entry) > 5e-4, f"{r['id']}: 入る値段が、その時の始値と違う")
    stop_if(not (s * (entry - stop) > EPS and s * (tp - entry) > EPS), f"{r['id']}: 損切り・利確の向きが逆")
    return s, i0, entry, stop, tp, s * (entry - stop)


def _stamp(t):
    return str(t)[:16]


def a_bin(a):
    return sum(a >= e - EPS for e in A_EDGES)


def _scene_states(M, r):
    key = tuple(r[k] for k in ("id", "向き", "入る時刻_utc", "入る値段", "損切り", "利確"))
    if key not in M.seen: M.seen[key] = _make_states(M, r)
    return M.seen[key]


def _make_states(M, r):
    """1 場面の状態(列ごとの配列)。値は足の終わり T より前に始まった足だけから。次の 1 分足の始値は降りる値段で、判断には使わない。"""
    s, i0, entry, stop, tp, risk = _scene(M, r); b, F = M.b, M.F
    ix = E2.exit_xA(b, s, i0, stop, tp)[0]
    limit = b.t[ix] if ix is not None else b.t[-1] + np.timedelta64(1, "m")   # この時刻までに閉じた足の時だけ、持っている
    first = int(np.searchsorted(F["end"], b.t[i0], "right")); last = int(np.searchsorted(F["end"], limit, "right"))
    j = np.arange(first, max(first, last)); j = j[F["start"][j] >= b.t[i0]]                       # 仮1
    H = M.peak_side[s]; P = M.peaks[s]
    P = P[np.searchsorted(P, first):np.searchsorted(P, last - 2)]               # 入った後の山。右の 2 本が閉じて決まる
    since = np.zeros(len(P) + 1, int); high = None
    for q, k in enumerate(P):
        if high is not None: since[q + 1] = 0 if H[k] > high else since[q] + 1
        high = H[k] if high is None else max(high, H[k])
    b1 = since[np.searchsorted(P, j - 2, "right")]
    n = np.searchsorted(b.t, F["end"][j], "left"); now = (b.bc if s > 0 else b.ac)[n - 1]; a = s * (now - entry) / risk
    b2 = M.b2[s][j]
    more = n < b.n; m = np.minimum(n, b.n - 1)
    o = np.where(more, b.exit_px(s, "o")[m], np.nan)
    done = more & ((s * (o - stop) <= EPS) | (s * (o - tp) >= -EPS))
    k = len(j); same = lambda v: np.full(k, v, dtype=object)
    return {"id": same(r["id"]), "向き": same(r["向き"]), "入る時刻": same(_stamp(b.t[i0])), "入る値段": np.full(k, entry), "損切り": np.full(k, stop), "利確": np.full(k, tp),
            "足の終わり": M.end_s[j], "now": now, "a": a, "a_マス": sum((a >= e - EPS).astype(int) for e in A_EDGES), "b1": b1, "b1_マス": np.minimum(b1, 2), "b2": b2, "b2_マス": b2,
            "次の時刻": np.where(more, np.datetime_as_string(b.t[m], unit="m").astype(object), ""), "次の始値": o, "始値で決着": done}


def states(trades, m1):
    _guard(trades["id"])
    M = market(m1); stop_if(trades.id.duplicated().any(), "trades に同じ id が 2 つ")
    got = [_scene_states(M, r) for r in trades.to_dict("records")]
    if not got: return pd.DataFrame(columns=STATE_COLS)
    cols = {c: np.concatenate([g[c] for g in got]) for c in STATE_COLS}
    return pd.DataFrame({c: pd.Series(v, dtype=v.dtype) for c, v in cols.items()})          # 文字の列は object のまま(速さのため)


def hold_value(states, exits_xA):
    """持つ値打ち =(xA で出た値段 − 次の 1 分足の始値)を入る向きにそろえて ÷ 損切り幅。"""
    _guard(states["id"])
    x = exits_xA[["id", "出た時刻", "出た値段", "理由"]]; stop_if(x.id.duplicated().any(), "xA の表に同じ id が 2 つ")
    stop_if(not set(states.id) <= set(x.id), "xA の表に無い場面がある")
    n_last = states[states["次の時刻"] != ""].groupby("id")["次の時刻"].max()
    done = x[x["理由"] != "まだ"].set_index("id")["出た時刻"].astype(str).str[:16].str.replace(" ", "T")
    both = n_last.index.intersection(done.index)
    stop_if((done.loc[both] < n_last.loc[both]).any(), "xA の出た時刻が、持っていると見た時刻より前(表と足が違う)")
    use = states["次の始値"].notna().values & ~states["始値で決着"].values.astype(bool) & states.id.isin(done.index).values      # 仮2・仮5
    z = states.loc[use, ["id", "向き", "入る時刻", "入る値段", "損切り", "利確", "足の終わり", "now", "a_マス", "b1_マス", "b2_マス", "次の始値"]].sort_values("足の終わり", kind="stable")
    out = []
    for table, col in TABLES.items():
        q = z[z[col + "_マス"] >= 0].drop_duplicates(["id", "a_マス", col + "_マス"]).merge(x, on="id", how="left")      # 1 場面 1 マス 最初の 1 回
        s = np.where(q["向き"] == "買い", 1, -1); out_px = pd.to_numeric(q["出た値段"]).astype(float)
        out.append(pd.DataFrame(dict(表=table, a_マス=q["a_マス"], b_マス=q[col + "_マス"], id=q.id, 日=q["入る時刻"].str[:10], 入る時刻=q["入る時刻"], 足の終わり=q["足の終わり"],
                                     持つ値打ち=s * (out_px - q["次の始値"]) / (s * (q["入る値段"] - q["損切り"])), 先に利確=(q["理由"] == "利確"),
                                     五分=s * (q["now"] - q["損切り"]) / (s * (q["利確"] - q["損切り"])))))
    return pd.concat(out, ignore_index=True).sort_values(["表", "id", "足の終わり"], kind="stable").reset_index(drop=True)


def _edges(values, days, boot, seed):
    """日をまとまりにした引き直し(日を、ある日の数だけ重ねて取る)の、平均の 2.5% と 97.5%。"""
    u, code = np.unique(days, return_inverse=True); D = len(u)
    total, count = np.bincount(code, values, D), np.bincount(code, minlength=D).astype(float)
    pick = np.random.RandomState(seed).randint(0, D, size=(boot, D))
    m = total[pick].sum(axis=1) / count[pick].sum(axis=1)
    return float(np.quantile(m, .025)), float(np.quantile(m, .975))


def _between(times, span):
    t = pd.to_datetime(times)
    return (t >= span[0]) & (t < span[1])


def fit(states, hold, year1=YEAR1, boot=BOOT, seed=SEED):
    _guard(states["id"])
    u = states[["id", "入る時刻"]].drop_duplicates("id"); ids = set(u.id[_between(u["入る時刻"], year1)]); h = hold[hold.id.isin(ids)]
    groups = {k: g for k, g in h.groupby(["表", "a_マス", "b_マス"])}; rows = []
    for table in TABLES:
        for a in range(5):
            for b in range(3):
                g = groups.get((table, a, b)); n = 0 if g is None else len(g)
                r = dict(表=table, a_マス=a, b_マス=b, a=A_NAMES[a], 場面の数=n, 日の数=0, 平均の持つ値打ち=np.nan, 下の端=np.nan, 上の端=np.nan, 先に利確の割合=np.nan, 五分の見込み=np.nan, 降りる=False)
                if n:
                    stop_if(g.id.duplicated().any(), "1 つのマスに同じ場面が 2 回")
                    v = g["持つ値打ち"].values.astype(float); lo, hi = _edges(v, g["日"].values.astype(str), boot, seed)
                    r.update(日の数=g["日"].nunique(), 平均の持つ値打ち=float(v.mean()), 下の端=lo, 上の端=hi, 先に利確の割合=float(g["先に利確"].mean()), 五分の見込み=float(g["五分"].mean()),
                             降りる=bool(n >= MIN_SCENES and hi < -EPS))
                rows.append(r)
    return pd.DataFrame(rows)


def _leg(M, rid, side_name, n_leg, s, i_in, px_in, stop, tp, risk0, i_out, px_out, why):
    """1 回の行。R は 1 回目の損切り幅で割る(step_rc_forms と同じ)。"""
    still = i_out is None
    pips = np.nan if still else round(100 * s * (float(px_out) - px_in), 4)
    return (rid, n_leg, side_name, _stamp(M.b.t[i_in]), round(px_in, 3), "" if still else _stamp(M.b.t[i_out]), np.nan if still else round(float(px_out), 3),
            "まだ" if still else why, round(stop, 3), round(tp, 3), pips, np.nan if still else pips / (100 * risk0))


def apply(trades, m1, cells, reentry=False):
    """cells = fit の表のうち 1 枚(表 = xP1 か xP2)。降りるマスが無ければ xA と同じ。"""
    _guard(trades["id"])
    M = market(m1); b, F = M.b, M.F
    stop_if(cells["表"].nunique() != 1, "cells は 1 枚の表だけ")
    col = TABLES[cells["表"].iloc[0]] + "_マス"
    down = {(int(a), int(c)) for a, c, d in zip(cells["a_マス"], cells["b_マス"], cells["降りる"]) if d}
    out = []
    for r in trades.to_dict("records"):
        s, i0, entry, stop, tp, risk = _scene(M, r); ix, px, why = E2.exit_xA(b, s, i0, stop, tp)
        head = (r["id"], r["向き"])
        row = None
        if down:
            g_ = _scene_states(M, r)
            q = next((q for q, key in enumerate(zip(g_["a_マス"].tolist(), g_[col].tolist())) if key in down), None)
            if q is not None: row = {c: g_[c][q] for c in STATE_COLS}
        if row is None or not row["次の時刻"] or row["始値で決着"]:
            out.append(_leg(M, *head, 1, s, i0, entry, stop, tp, risk, ix, px, why)); continue
        k = b.first_at(row["次の時刻"])
        out.append(_leg(M, *head, 1, s, i0, entry, stop, tp, risk, k, float(b.exit_px(s, "o")[k]), "降りる"))
        if not reentry: continue
        best = float((s * (b.bh if s > 0 else b.bl)[i0:k]).max())                          # 仮8
        g = int(np.searchsorted(F["end"], np.datetime64(row["足の終わり"], "ns"), "right"))
        while g < len(F["c"]):
            if ix is not None and b.t[ix] < F["end"][g]: break                             # 降りた後に損切りか利確に当たった
            if s * F["c"][g] > best + EPS:
                n = int(np.searchsorted(b.t, F["end"][g], "left"))
                if n >= b.n: break
                if E2.hit(b, s, n, stop, tp) and (s * (b.exit_px(s, "o")[n] - stop) <= EPS or s * (b.exit_px(s, "o")[n] - tp) >= -EPS): break
                new = float(b.entry_px(s, "o")[n]); danger, gain = s * (new - stop), s * (tp - new)
                if danger > EPS and gain > EPS and gain >= 2 * danger - EPS:
                    j2, p2, w2 = E2.exit_xA(b, s, n, stop, tp)
                    out.append(_leg(M, *head, 2, s, n, new, stop, tp, risk, j2, p2, w2))
                break                                                                      # 仮9・仮10
            g += 1
    return pd.DataFrame(out, columns=LEG_COLS)


def ride(trades, m1):
    """xR: xC で降り、平均線の入る向きの側へ戻ったら同じ損切り・利確で入り直す。何度でも。"""
    _guard(trades["id"])
    M = market(m1); b, F = M.b, M.F; c = F["c"]; out = []
    for r in trades.to_dict("records"):
        s, i_in, px_in, stop, tp, risk = _scene(M, r); n_leg = 1
        while True:
            k, px, why, j = E2.run(b, F, s, "xC", i_in, stop, tp, None)
            out.append(_leg(M, r["id"], r["向き"], n_leg, s, i_in, px_in, stop, tp, risk, k, px, why))
            if why != "xC": break
            ih = E2.exit_xA(b, s, k, stop, tp)[0]; g, armed, again = j + 1, True, False
            while g < len(c) and (ih is None or b.t[ih] >= F["end"][g]):
                gap = s * (c[g] - M.ma[g])
                if armed and gap > 1e-6:
                    n = int(np.searchsorted(b.t, F["end"][g], "left"))
                    if n >= b.n: break
                    o = float(b.exit_px(s, "o")[n])
                    if s * (o - stop) <= EPS or s * (o - tp) >= -EPS: break
                    new = float(b.entry_px(s, "o")[n]); danger, gain = s * (new - stop), s * (tp - new)
                    if danger > EPS and gain > EPS and gain >= 2 * danger - EPS:
                        i_in, px_in, again = n, new, True; break
                    armed = False                                                          # 仮11
                elif gap < -1e-6:
                    armed = True
                g += 1
            if not again: break
            n_leg += 1
    return pd.DataFrame(out, columns=LEG_COLS)


def main_legs(trades, exits_xA):
    """主(xA)の表を、比べ方に渡す 1 回 1 行の形にする(値動きは読まない)。"""
    _guard(trades["id"])
    x = exits_xA.set_index("id"); out = []
    for r in trades.to_dict("records"):
        e = x.loc[r["id"]]; s = 1 if r["向き"] == "買い" else -1; entry, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確")); still = e["理由"] == "まだ"
        out_px = np.nan if still else float(e["出た値段"]); pips = np.nan if still else round(100 * s * (out_px - entry), 4)
        out.append((r["id"], 1, r["向き"], str(r["入る時刻_utc"])[:16].replace(" ", "T"), entry, "" if still else str(e["出た時刻"])[:16].replace(" ", "T"), out_px, e["理由"], stop, tp,
                    pips, np.nan if still else pips / (100 * s * (entry - stop))))
    return pd.DataFrame(out, columns=LEG_COLS)


def _paired(a, b):
    """-> (主の場面ごとの R・pips, その形の同じ, id)。両方にあって「まだ」の無い場面だけ。"""
    def scenes(x):
        g = x.groupby("id")[["R", "pips"]].agg(lambda v: np.nan if v.isna().any() else v.sum()); return g.dropna()
    A, B = scenes(a), scenes(b); ids = A.index.intersection(B.index); return A.loc[ids], B.loc[ids], ids


def holm(p):
    """-> 割り増した確率(渡した順のまま)。step_ed_report.holm と同じ。"""
    m = len(p); order = np.argsort(p, kind="stable"); out = np.empty(m); run = 0.0
    for k, i in enumerate(order):
        run = max(run, (m - k) * p[i]); out[i] = min(1.0, run)
    return [float(v) for v in out]


SEEN4, NOTYET4 = "後の 1 年でも差があった", "まだ分からない"


def enough(times):
    """追記 27:確かめる回が 30 に足りないか、週が 20 に足りなければ、確率も幅も出さない。"""
    return len(times) >= B2.MIN_N and B2.weeks(times) >= B2.MIN_WEEKS


def _mean2(d, times):
    if not enough(times): return dict(p_日=None, p_4週=None, p=None, 幅下=None, 幅上=None)
    return B2.two(d, np.ones(len(d), bool), None, times)


def holm_four(base, forms):
    """手順 PM の 4 つ(追記 27)。forms = {形の名前: 後の 1 年の回の表}。確率は日と 4 週のまとまりの大きい方に Holm、
    5% を切った時だけ「後の 1 年でも差があった」、ほかは「まだ分からない」。確率が出ない形は、1 として 4 つの中に数える。"""
    stop_if(len(forms) != 4, f"ホルムは 4 つ。渡された形 {len(forms)}")
    _guard([*base["id"], *(i for x in forms.values() for i in x["id"])])
    rows = []
    for name, x in forms.items():
        A, B, ids = _paired(base, x)
        d = (B.R - A.R).values.astype(float)
        times = base.drop_duplicates("id").set_index("id").loc[ids, "入った時刻"].values
        rows.append({"形": name, "同じ場面": len(ids), "週の数": B2.weeks(times), "差R": float(d.mean()) if len(ids) else None, **_mean2(d, times)})
    for r, v in zip(rows, holm([1.0 if r["p"] is None else r["p"] for r in rows])):
        r["ホルム"] = None if r["p"] is None else v
        r["言葉"] = SEEN4 if r["ホルム"] is not None and r["ホルム"] < .05 else NOTYET4
    return rows


def compare(a, b):
    """a = 主の回の表、b = 比べる形。両方にある場面だけ。1 場面 = 全部の回の和(どれかが「まだ」なら数えない)。差は b − a。"""
    _guard([*a["id"], *b["id"]])
    A, B, ids = _paired(a, b)
    out = dict(同じ場面=len(ids))
    if not len(ids): return out
    day = a.drop_duplicates("id").set_index("id").loc[ids, "入った時刻"].str[:10].values.astype(str)
    d = (B.R - A.R).values.astype(float); q = _mean2(d, day)
    out.update(日の数=len(set(day)), 違う場面=int((np.abs(d) > 1e-9).sum()), 差R=float(d.mean()), 差R下=q["幅下"], 差R上=q["幅上"])
    for name, x in (("主", A), ("その形", B)):
        win, lose = x.pips[x.pips > 1e-9], x.pips[x.pips < -1e-9]                          # 仮12
        out[name] = dict(平均R=float(x.R.mean()), pips=round(float(x.pips.sum()), 1), 勝ち=len(win), 負け=len(lose), 勝率=len(win) / len(x), 損益分岐の勝率=BN.breakeven(x)["損益分岐の勝率"],
                         平均のもうけpips=float(win.mean()) if len(win) else None, 平均の損pips=float(lose.mean()) if len(lose) else None)
    return out


def leave_one_month_out(trades, m1, exits_xA, table, reentry=False, year1=YEAR1, states_=None):
    """前の 1 年の場面を、入った月を 1 つずつ抜いて当てはめ、抜いた月に当てる。-> (1 回 1 行, {月: 降りるマスの数})"""
    M = market(m1); t = trades[_between(trades["入る時刻_utc"], year1)]
    st = states(t, M) if states_ is None else states_[states_.id.isin(set(t.id))]
    hv = hold_value(st, exits_xA); month = t["入る時刻_utc"].astype(str).str[:7]; out, n = [], {}
    for m in sorted(month.unique()):
        inside = set(t.id[month == m])
        cells = fit(st[~st.id.isin(inside)], hv[~hv.id.isin(inside)], year1); cells = cells[cells["表"] == table]
        n[m] = int(cells["降りる"].sum()); out.append(apply(t[month == m], M, cells, reentry))
    return (pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=LEG_COLS)), n


def run_real():
    """本物。数えるプログラム(royal_count.py)が ROYAL1_TRADES を出した後に 1 回だけ。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    import conditions_gate
    banner = conditions_gate.require(FOLDER)
    table = TAB / "ROYAL1_TRADES.csv.gz"
    stop_if(not table.exists(), "王道を 1 回数えた後だけ(tables/ROYAL1_TRADES.csv.gz が無い)")
    outs = [TAB / n for n in ("ROYAL1_PM_CELLS.csv", "ROYAL1_PM_LEGS.csv.gz", "ROYAL1_PM_RESULT.json")]
    stop_if(any(p.exists() for p in outs), "手順 PM はもう 1 回出してある")
    BN.check_counted(TAB)
    import looked_gate
    import table_gate
    RC = _load("pm_rc", "royal_count.py"); table_gate.require(FOLDER, RC.TABLE, RC.must())
    R = pd.read_csv(table, dtype=str, keep_default_na=False)
    looked_gate.require(FOLDER, list(R.id))
    R = R[R["組"] == "主"]
    trades = R[["id", "向き", "入る値段", "損切り", "利確"]].assign(入る時刻_utc=R["入る時刻"])
    M = Market(_load("pm_load", "royal_engine_by_designer.py").load()[0])
    global _GATED
    _GATED = True
    try:
        result, cells, legs = analyse(trades, M, R)
    finally:
        _GATED = False
    result = {"条件の点検": banner, **result}          # 45 項目のうち何個かを結果の一番上に
    cells.to_csv(outs[0], index=False); legs.to_csv(outs[1], index=False, compression="gzip")
    outs[2].write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1, default=str))


def analyse(trades, M, exits_xA):
    """決まり 1〜11 の並べ方。本物は run_real からだけ呼ぶ。"""
    _guard(trades["id"])
    base = main_legs(trades, exits_xA)
    mine = apply(trades, M, pd.DataFrame(dict(表=["xP1"], a_マス=[0], b_マス=[0], 降りる=[False])))
    same = base.merge(mine, on="id", suffixes=("", "_2"))
    stop_if(len(same) != len(base) or (same["理由"] != same["理由_2"]).any() or (same["出た時刻"] != same["出た時刻_2"]).any()
            or (same["出た値段"].fillna(0) - same["出た値段_2"].fillna(0)).abs().max() > 6e-4, "主(xA)の表と、足からたどった答えが違う")
    st = states(trades, M); hv = hold_value(st, exits_xA); cells = fit(st, hv, YEAR1)
    ids = {k: set(trades.id[_between(trades["入る時刻_utc"], y)]) for k, y in (("前", YEAR1), ("後", YEAR2))}
    part = lambda x, k: x[x.id.isin(ids[k])]
    result, legs, four = {}, [], {}
    for table in TABLES:
        c = cells[cells["表"] == table]; n_down = int(c["降りる"].sum())
        for reentry in (False, True):
            name = f"{table} 入り直し{'1回' if reentry else '無し'}"; x = apply(trades, M, c, reentry)
            lomo, n = leave_one_month_out(trades, M, exits_xA, table, reentry, YEAR1, st)
            result[name] = {"降りるマスの数": n_down, "メモ": "" if n_down else "降りるマスが無い = 主と同じ",
                            "後の1年": compare(part(base, "後"), part(x, "後")), "作った期間(前の1年)": compare(part(base, "前"), part(x, "前")),
                            "作った期間・月を1つずつ抜いた": compare(part(base, "前"), lomo), "抜いた時の降りるマスの数": n}
            legs.append(x.assign(形=name)); four[name] = part(x, "後")
    result["後の1年の4つ(ホルム)"] = holm_four(part(base, "後"), four)
    x = ride(trades, M); legs.append(x.assign(形="xR"))
    result["xR"] = {"後の1年": compare(part(base, "後"), part(x, "後")), "前の1年": compare(part(base, "前"), part(x, "前"))}
    result["注"] = "良くても結果とは書かない。次の決めた期間で 1 回だけ確かめる候補"
    return result, cells, pd.concat(legs, ignore_index=True)


# ====================================================================== 作り物の試験(本物の値動きは読まない)
def fake_m1(seed, start="2022-02-11", end="2023-02-01", revert=0.0, sd=0.008, spread=(1, 4), missing=0.01):
    """作り物の 1 分足。週末の穴・欠けた分・Bid と Ask の差。revert > 0 は真ん中へ戻る足(持つと損になる仕掛け)。"""
    g = np.random.RandomState(seed)
    t = pd.date_range(start, end, freq="min", inclusive="left")
    day, hour = t.dayofweek, t.hour
    t = t[~((day == 5) | ((day == 4) & (hour >= 22)) | ((day == 6) & (hour < 22)))]
    t = t[g.rand(len(t)) >= missing]; n = len(t)
    step = g.randn(n, 4) * sd / 2
    jump = np.r_[False, np.diff(t.values).astype("timedelta64[m]").astype(int) > 600]
    step[jump, 0] += g.randn(int(jump.sum())) * sd * 20                      # 週末明けの窓
    if revert:
        x = np.empty((n, 4)); v = 0.0
        for i, row in enumerate(step.tolist()):
            for q in range(4):
                v += row[q] - revert / 4 * v
                x[i, q] = v
    else:
        x = np.cumsum(step.ravel()).reshape(n, 4)
    x = np.round(130 + x, 3)
    o, h, l, c = x[:, 0], x.max(axis=1), x.min(axis=1), x[:, 3]
    sp = g.randint(spread[0], spread[1] + 1, n) / 1000
    d = {"t": t}
    for k, v in zip(("Open", "High", "Low", "Close"), (o, h, l, c)):
        d["Bid" + k] = v; d["Ask" + k] = np.round(v + sp, 3)
    return pd.DataFrame(d)


def fake_trades(m1, seed, n):
    g = np.random.RandomState(seed + 7); rows = []
    for k, i in enumerate(np.sort(g.choice(len(m1) - 3000, n, replace=False) + 500)):
        s = 1 if g.rand() < .5 else -1
        e = float(m1["AskOpen" if s > 0 else "BidOpen"].iat[i]); d = g.randint(80, 251) / 1000; m = g.randint(20, 36) / 10
        rows.append(dict(id=f"SYN{k:04d}", 向き="買い" if s > 0 else "売り", 入る時刻_utc=str(m1.t.iat[i])[:16].replace(" ", "T"),
                         入る値段=e, 損切り=round(e - s * d, 3), 利確=round(e + s * np.ceil(m * d * 1000) / 1000, 3)))
    return pd.DataFrame(rows)


def xa_of(trades, M):
    x = apply(trades, M, pd.DataFrame(dict(表=["xP1"], a_マス=[0], b_マス=[0], 降りる=[False])))
    return x[["id", "出た時刻", "出た値段", "理由"]]


def _bars_of(rows, start="2022-03-07 00:00"):
    """手で作る 1 分足。rows = (分, Bid の O,H,L,C)。Ask は Bid + 0.002。"""
    t0 = pd.Timestamp(start); d = dict(t=[t0 + pd.Timedelta(minutes=r[0]) for r in rows])
    for k, j in (("Open", 1), ("High", 2), ("Low", 3), ("Close", 4)):
        d["Bid" + k] = [r[j] for r in rows]; d["Ask" + k] = [round(r[j] + .002, 3) for r in rows]
    return pd.DataFrame(d)


def _one(side="買い", e=100.002, stop=99.902, tp=100.202, when="2022-03-07T00:00"):
    return pd.DataFrame([dict(id="SYN1", 向き=side, 入る時刻_utc=when, 入る値段=e, 損切り=stop, 利確=tp)])


def _cells(down, table="xP1"):
    return pd.DataFrame([dict(表=table, a_マス=a, b_マス=b, 降りる=(a, b) in down) for a in range(5) for b in range(3)])


def test_hand():
    flat = lambda n, p=100.0: (n, p, p, p, p)
    # a のマスの境目
    assert [a_bin(v) for v in (-.51, -.5, -1e-12, 0, .999, 1, 2, 3)] == [0, 1, 2, 2, 2, 3, 4, 4]
    # 同じ 1 分足で両方に当たる -> 損切り。当たった 5 分足の状態は作らない
    m = _bars_of([flat(i) for i in range(7)] + [(7, 100.0, 100.25, 99.85, 100.0)] + [flat(i) for i in range(8, 12)])
    x = xa_of(_one(), Market(m)); assert (x["理由"][0], x["出た値段"][0]) == ("損切り", 99.902)
    assert list(states(_one(), m)["足の終わり"]) == ["2022-03-07T00:05"]
    # 安値がちょうど損切り(1 pip の幅)なら当たり。1 ミリ上なら当たらない
    for low, why in ((99.992, "損切り"), (99.993, "まだ")):
        m = _bars_of([flat(0), (1, 100.0, 100.0, low, 100.0)])
        assert xa_of(_one(e=100.002, stop=99.992, tp=100.022), Market(m))["理由"][0] == why
    # 次の 1 分足が無い -> 状態はあるが持つ値打ちに入れない。週末を挟んだ次の足はそのまま使う
    m = _bars_of([flat(i) for i in range(5)]); s = states(_one(), m)
    assert len(s) == 1 and s["次の時刻"][0] == "" and np.isnan(s["次の始値"][0])
    m = _bars_of([flat(i) for i in range(5)] + [(2880, 100.05, 100.05, 100.05, 100.05)]); s = states(_one(), m)
    assert s["次の時刻"][0] == "2022-03-09T00:00" and s["次の始値"][0] == 100.05
    # 次の始値がもう損切りの外 -> 持つ値打ちに入れない。降りるマスでも xA の損切りになる
    m = _bars_of([flat(i) for i in range(5)] + [(5, 99.8, 99.8, 99.8, 99.8)])
    s = states(_one(), m); assert bool(s["始値で決着"][0]) and not len(hold_value(s, xa_of(_one(), Market(m))))
    cell = (int(s["a_マス"][0]), 0)
    y = apply(_one(), m, _cells({cell})); assert (y["理由"][0], y["出た値段"][0], len(y)) == ("損切り", 99.8, 1)
    # 降りる -> 次の始値。入り直し: 一番先の値段を 5 分足の終値が越え、利確までがちょうど 2 倍なら入る。1 ミリ足りなければ入らない
    for price, legs in ((100.031, 2), (100.032, 1)):      # Ask = price+0.002。損切り 99.931、利確 100.237
        m = _bars_of([flat(0)] + [(i, 100.0, 100.02, 99.99, 100.0) for i in range(1, 5)] + [flat(5)]
                     + [(i, 100.01, 100.021, 100.01, 100.021) for i in range(10, 15)] + [flat(15, price)] + [flat(16, price)])
        t = _one(stop=99.931, tp=100.237); s = states(t, m); cell = (int(s["a_マス"][0]), 0)
        y = apply(t, m, _cells({cell}), reentry=True)
        assert y["理由"][0] == "降りる" and y["出た値段"][0] == 100.0 and len(y) == legs, (price, y)
        assert len(apply(t, m, _cells({cell}), reentry=False)) == 1
    # 次の始値は内側で、同じ分の後で損切り -> 持つ値打ちに入れる(後の動きで行を選ばない)
    m = _bars_of([flat(i) for i in range(5)] + [(5, 100.0, 100.0, 99.85, 99.9)]); s = states(_one(), m)
    h = hold_value(s, xa_of(_one(), Market(m))); assert len(h) and abs(h["持つ値打ち"].iat[0] - (99.902 - 100.0) / .1) < 1e-9, h
    # 入り直す分の始値で、Bid はもう損切りの外・Ask は内 -> 入らない
    m = _bars_of([(5 * j + q, p, p, p, p) for j, p in enumerate((100.0, 100.05, 100.05)) for q in range(5)])
    m.loc[10, ["BidOpen", "BidLow"]] = 99.90                  # 00:10 = 入り直す分
    t = _one(stop=99.93, tp=100.30); s = states(t, m); cell = (int(s["a_マス"][0]), 0)
    y = apply(t, m, _cells({cell}), reentry=True); assert list(y["理由"]) == ["降りる"], y
    # 1 枚ずつのマスの決まり: 29 場面では降りない、30 場面なら降りる。上の端が 0 ちょうどは降りない
    for n, v, want in ((29, -.1, False), (30, -.1, True), (30, 0.0, False)):
        st = pd.DataFrame(dict(id=[f"SYN{i}" for i in range(n)], 入る時刻="2022-03-07T00:00"))
        hv = pd.DataFrame(dict(表="xP1", a_マス=2, b_マス=0, id=st.id, 日=[f"2022-03-{1 + i % 20:02d}" for i in range(n)], 持つ値打ち=v, 先に利確=False, 五分=.3))
        c = fit(st, hv); assert int(c["降りる"].sum()) == int(want), (n, v)
    # xR: 平均線の逆で降りて、戻ったら入り直す。2 回目の回も同じ損切り・利確
    closes = [100.0] * 25 + [100.01] * 5 + [99.97] + [100.03] * 3
    m = _bars_of([(5 * j + q, p, p, p, p) for j, p in enumerate(closes) for q in range(5)])
    y = ride(_one(e=100.012, stop=99.912, tp=100.312, when="2022-03-07T02:05"), m)
    assert list(y["理由"]) == ["xC", "まだ"] and y["出た値段"][0] == 100.03 and y["入った値段"][1] == 100.032, y
    # 2 倍に足りなかった後、終値が平均線と同じ値になっただけでは、反対側に出た事にしない
    closes = [100.0] * 25 + [100.01] * 5 + [99.981, 100.02, 100.15]
    closes += [sum(closes[-19:]) / 19] + [100.16] * 3
    m = _bars_of([(5 * j + q, p, p, p, p) for j, p in enumerate(closes) for q in range(5)])
    y = ride(_one(e=100.012, stop=99.912, tp=100.312, when="2022-03-07T02:05"), m)
    assert list(y["理由"]) == ["xC"], y
    print("手で作った場面: 通った")


def test_against_others():
    """b1 は step_dd_motion と、a・b2 は足を T で切って pandas で作り直した物と、apply は 1 分ずつの歩きと比べる。"""
    dd = _load("pm_dd", "step_dd_motion.py")
    m1 = fake_m1(11, end="2022-05-01"); M = Market(m1); tr = fake_trades(m1, 11, 60); st = states(tr, M)
    rng = np.random.RandomState(3); checked = 0
    rows = {r["id"]: r for r in tr.to_dict("records")}
    for rid, g in st.groupby("id"):
        want = {q["time_utc"]: q["miss_since_new_high"] for q in dd.motion(m1, rows[rid])[0]}
        for end, b1 in zip(g["足の終わり"], g["b1"]):
            key = end.replace("T", " ")
            if key in want: assert want[key] == b1, (rid, end, b1, want[key]); checked += 1
    assert checked > 300 and (st.b1 > 0).any()
    for i in rng.choice(len(st), 60, replace=False):
        q = st.iloc[i]; T = pd.Timestamp(q["足の終わり"]); cut = m1[(m1.t < T) & (m1.t >= T - pd.Timedelta(days=6))]
        s = 1 if q["向き"] == "買い" else -1
        c = cut.set_index("t").BidClose.resample("5min").last().dropna(); ma = c.rolling(20).mean()
        b2 = int(s * (c.iat[-1] - ma.iat[-1]) > EPS) + int(s * (ma.iat[-1] - ma.iat[-4]) > EPS)
        now = cut["BidClose" if s > 0 else "AskClose"].iat[-1]
        assert q.b2 == b2 and abs(q.a - s * (now - q["入る値段"]) / (s * (q["入る値段"] - q["損切り"]))) < 1e-9, (q.id, T)
    down = {(a, b) for a in (0, 2, 3) for b in (0, 2)}
    col = "b1_マス"; got = apply(tr, M, _cells(down), reentry=True); T_ = m1.t.values; legs2 = 0
    for r in tr.to_dict("records"):
        s = 1 if r["向き"] == "買い" else -1; P = "Bid" if s > 0 else "Ask"; Q = "Ask" if s > 0 else "Bid"
        o, h, l = (m1[P + k].values for k in ("Open", "High" if s > 0 else "Low", "Low" if s > 0 else "High"))
        stop, tp = r["損切り"], r["利確"]
        def walk(i):
            for k in range(i, len(m1)):
                if s * (o[k] - stop) <= EPS: return k, o[k], "損切り"
                if s * (l[k] - stop) <= EPS: return k, stop, "損切り"
                if s * (h[k] - tp) >= -EPS: return k, tp, "利確"
            return None, np.nan, "まだ"
        i0 = int(np.searchsorted(T_, np.datetime64(r["入る時刻_utc"])))
        first = st[(st.id == r["id"])]
        first = first[[(a, b) in down for a, b in zip(first["a_マス"], first[col])]]
        k, px, why = walk(i0); want = []
        if len(first) and not first["始値で決着"].iat[0] and first["次の時刻"].iat[0]:
            n = int(np.searchsorted(T_, np.datetime64(first["次の時刻"].iat[0]))); want.append((n, o[n], "降りる"))
            best = max(s * m1["BidHigh" if s > 0 else "BidLow"].values[i0:n])
            cl = m1.set_index("t").BidClose.resample("5min", label="right", closed="left").last().dropna()
            for end, c in cl[cl.index > pd.Timestamp(first["足の終わり"].iat[0])].items():
                if k is not None and T_[k] < np.datetime64(end): break
                if s * c > best + EPS:
                    z = int(np.searchsorted(T_, np.datetime64(end)))
                    if z >= len(m1) or s * (o[z] - stop) <= EPS or s * (o[z] - tp) >= -EPS: break
                    new = m1[Q + "Open"].iat[z]
                    if s * (new - stop) > EPS and s * (tp - new) >= 2 * s * (new - stop) - EPS: want.append(walk(z)); legs2 += 1
                    break
        else:
            want.append((k, px, why))
        g = got[got.id == r["id"]]
        have = [(x, y) for x, y in zip(g["出た時刻"], g["理由"])]
        assert have == [("" if w[0] is None else str(T_[w[0]])[:16], w[2]) for w in want], (r["id"], have, want)
        assert np.allclose(g["出た値段"].values, [w[1] for w in want], equal_nan=True)
    assert (got["理由"] == "降りる").sum() > 10
    print(f"別の作り方との照らし: 通った(b1 {checked} 行・a b2 60 行・apply {len(tr)} 場面・うち入り直し {legs2})")


def test_future():
    """T より後の足を変えても、T までの判断が変わらない。"""
    m1 = fake_m1(5, end="2022-05-01"); tr = fake_trades(m1, 5, 60); rng = np.random.RandomState(9)
    M = Market(m1); st = states(tr, M); down = {(a, b) for a in (0, 2, 3) for b in (0, 2)}
    full = {"降り方": apply(tr, M, _cells(down), True), "xP2": apply(tr, M, _cells(down, "xP2"), True), "xR": ride(tr, M)}
    n_rows = n_legs = 0
    for _ in range(6):
        cut = int(rng.randint(5000, len(m1) - 100)); T = m1.t.iat[cut]
        m2 = m1.copy(); shift = np.round(np.cumsum(rng.randn(len(m1) - cut)) * .03, 3)
        for c in m2.columns[1:]: m2.loc[m2.index[cut:], c] = np.round(m2[c].values[cut:] + shift, 3)
        M2 = Market(m2); old = tr[pd.to_datetime(tr["入る時刻_utc"]) < T]; key = str(T)[:16].replace(" ", "T")
        s2 = states(old, M2); cols = [c for c in STATE_COLS if c not in ("次の時刻", "次の始値", "始値で決着")]
        A, B = (x[x.id.isin(set(old.id)) & (x["足の終わり"] <= key)].reset_index(drop=True) for x in (st, s2))
        pd.testing.assert_frame_equal(A[cols], B[cols], check_dtype=False); n_rows += len(A)
        pd.testing.assert_frame_equal(A[A["足の終わり"] < key].reset_index(drop=True), B[B["足の終わり"] < key].reset_index(drop=True), check_dtype=False)
        for name, x in full.items():
            y = apply(old, M2, _cells(down, "xP2" if name == "xP2" else "xP1"), True) if name != "xR" else ride(old, M2)
            before = lambda z: z[z.id.isin(set(old.id)) & (z["出た時刻"] != "") & (z["出た時刻"] < key)].reset_index(drop=True)
            pd.testing.assert_frame_equal(before(x), before(y), check_dtype=False); n_legs += len(before(x))
    assert n_rows > 500 and n_legs > 100
    print(f"先の足を変える試し: 通った(状態 {n_rows} 行・終わった回 {n_legs})")


def test_trap():
    """持つと損になる仕掛け(真ん中へ戻る足)では、得の側の降りるマスが見つかる。"""
    m1 = fake_m1(21, end="2022-08-01", revert=0.02, sd=0.02); M = Market(m1); tr = fake_trades(m1, 21, 500)
    x = xa_of(tr, M); st = states(tr, M); cells = fit(st, hold_value(st, x))
    for table in TABLES:
        c = cells[cells["表"] == table]
        assert c["降りる"].any() and c[c["降りる"]]["a_マス"].max() >= 2, c
        r = compare(main_legs(tr, x), apply(tr, M, c))
        assert r["差R下"] > 0, r
        print(f"作り物(戻る仕掛け) {table}: 降りるマス {int(c['降りる'].sum())}、主との差R(作り物・作った期間) {r['差R']:+.3f}")


def test_holm():
    """追記 27 の比べを、手で答えを出した 3 例と「足りない時は出さない」で。40 回 = 1 週に 1 回、4 週のまとまり 10 個。"""
    assert np.allclose(holm([.01, .04, .03, .005]), [.03, .06, .06, .02])
    days = [str(t.date()) + "T10:00" for t in pd.date_range("2023-02-06", periods=40, freq="7D")]      # 02-06 は 4 週の区切り
    base = pd.DataFrame(dict(id=[f"SYN{i}" for i in range(40)], 入った時刻=days, R=0.0, pips=0.0))
    form = lambda v: base.assign(R=v, pips=v)
    got = holm_four(base, {"どれも上": form([.5] * 40), "同じ": form([0.0] * 40), "初めの4週だけ": form([1.0] * 4 + [0.0] * 36), "どれも下": form([-.5] * 40)})
    up, same, one, down = got; t = 2 / 10001
    assert [r["同じ場面"] for r in got] == [40] * 4 and np.allclose([r["差R"] for r in got], [.5, 0, .1, -.5])
    # 例1 どの回も +0.5(下は −0.5): 選び直しの平均は 0 をまたがない -> 2/10001、幅は 0.5〜0.5、Holm 4 倍
    assert abs(up["p"] - t) < 1e-12 and abs(down["p"] - t) < 1e-12 and (up["幅下"], up["幅上"]) == (.5, .5) and abs(up["ホルム"] - 4 * t) < 1e-12 and up["言葉"] == down["言葉"] == SEEN4
    # 例2 差が全部 0 -> 1
    assert same["p"] == same["ホルム"] == 1.0 and same["言葉"] == NOTYET4
    # 例3 初めの 4 週だけ +1: 日では 0.9^40 の 2 倍 = 約 0.030、4 週では 0.9^10 の 2 倍 = 約 0.70。大きい方なので「まだ分からない」
    assert abs(one["p_日"] - 2 * .9 ** 40) < .008 and abs(one["p_4週"] - 2 * .9 ** 10) < .03 and one["p"] == one["p_4週"] and one["言葉"] == NOTYET4, one
    # 足りない: 29 回、または 30 回でも 19 週 -> 確率も幅も出ない
    few = base.iloc[:29]; crowd = base.iloc[:30].assign(入った時刻=[days[i % 19] for i in range(30)])
    for b_ in (few, crowd):
        x = b_.assign(R=.5, pips=.5); r = holm_four(b_, {k: x for k in "abcd"})[0]; c = compare(b_, x)
        assert r["p"] is None and r["ホルム"] is None and r["幅下"] is None and r["言葉"] == NOTYET4 and c["差R下"] is None and c["差R上"] is None, (r, c)
    assert compare(base, form([.5] * 40))["差R下"] == .5
    print("追記 27 の比べ: 手の答え 3 例と、足りない時に出ない事が合った")


def test_layout():
    """決まり 1〜11 の並べ方が最後まで通るか(後の 1 年の場面が無くても止まらない)。"""
    m1 = fake_m1(22, end="2022-06-01", revert=0.02, sd=0.02); M = Market(m1); tr = fake_trades(m1, 22, 250); x = xa_of(tr, M)
    result, cells, _ = analyse(tr, M, x)
    text = x.assign(出た値段=["" if np.isnan(v) else f"{v:.3f}" for v in x["出た値段"]])       # 本物の表(ROYAL1_TRADES)と同じ文字の形
    again, cells2, _ = analyse(tr.astype(str), M, text)
    assert json.dumps(again, default=str) == json.dumps(result, default=str) and cells2.equals(cells)          # 並べる所が最後まで通るか(後の 1 年の場面が無くても止まらない)
    assert result["xR"]["後の1年"] == dict(同じ場面=0)


def test_gate():
    """門の順と、結果の表が無ければ止まる事。値動きは読まない。"""
    import os
    global TAB
    keep, tab = {k: sys.modules.get(k) for k in ("study_gate", "conditions_gate")}, TAB; calls = []
    try:
        for k in keep: sys.modules[k] = types.SimpleNamespace(require=lambda *a, k=k: calls.append(k))
        with tempfile.TemporaryDirectory() as d:
            TAB = Path(d)
            try: run_real(); raise AssertionError("結果の表が無いのに止まらない")
            except SystemExit as e: assert "ROYAL1_TRADES" in str(e), e
            assert not os.listdir(d)
        assert calls == ["study_gate", "conditions_gate"], calls
    finally:
        TAB = tab
        for k, v in keep.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    print("門の順と、表が無い時の止まり: 通った")


def test_guard():
    """門なしで本物の id を渡すと、どの集計も止まる。"""
    r = pd.DataFrame({"id": ["R0001"]})
    for f in (lambda: states(r, None), lambda: hold_value(r, r), lambda: fit(r, r), lambda: apply(r, None, r), lambda: ride(r, None),
              lambda: main_legs(r, r), lambda: compare(r, r), lambda: analyse(r, None, r)):
        try: f()
        except SystemExit as e: assert "門を通っていない" in str(e), e
        else: raise AssertionError("本物の id が通った")
    assert not _GATED
    print("門なしの本物の id: 8 つとも止まった")


def random_walks(lo, hi, n=800):
    """ただの乱歩で、降りるマスが見つかる割合。1 行 = 1 回。"""
    for seed in range(lo, hi):
        m1 = fake_m1(1000 + seed); M = Market(m1); tr = fake_trades(m1, 1000 + seed, n)
        st = states(tr, M); cells = fit(st, hold_value(st, xa_of(tr, M)))
        print("WALK", seed, *(int(cells[cells["表"] == t]["降りる"].sum()) for t in TABLES),
              *(int((cells[cells["表"] == t]["場面の数"] >= MIN_SCENES).sum()) for t in TABLES), flush=True)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "test"
    if what == "test":
        # 1 つの命令を 1 分以内にするため、名前を指して分けて動かせる(名前が無ければ全部)
        parts = dict(guard=test_guard, hand=test_hand, gate=test_gate, others=test_against_others, future=test_future, trap=test_trap, holm=test_holm, layout=test_layout)
        for name in sys.argv[2:] or list(parts):
            parts[name](); print("通った:", name, flush=True)
    elif what == "random":
        random_walks(int(sys.argv[2]), int(sys.argv[3]))
    elif what == "run":
        run_real()
    else:
        raise SystemExit("test / random A B / run")
