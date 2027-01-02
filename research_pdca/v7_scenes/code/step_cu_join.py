"""実験。観測専用 / READY通知不可 / 売買未使用。手順CU: 振り返りの道具を本物の表につなぐ。本物で作るのは入る前の列だけ。
step_cr_record の post・cand・record は呼ばない。1分足は入る時刻より前で切ってから渡す。勝ち負けは計算しない。
python -B step_cu_join.py join          線の値段・抜けの時刻・場面の足 -> tables/step_cu_join.csv.gz(と作業用の pickle)
python -B step_cu_join.py pre i n       入る前の列を分けて作る
python -B step_cu_join.py merge n       -> tables/step_cu_pre.csv.gz と数
python -B step_cu_join.py cut i n       後の足を全部消して作り直し(100行)"""
import gzip
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; DATA = HERE.parents[1] / "data/ohlc"
sys.path.insert(0, str(HERE / "code"))
import numpy as np
import pandas as pd
import step_cr_record as R

WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/step_cu"); END = "2024-02-01"
FIVE = pd.Timedelta("5min")


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def trades():
    return pd.read_csv(TAB / "step_cv_trades.csv.gz", comment="#", dtype=str, keep_default_na=False)


def minutes():
    files = [DATA / "fxcm_m1_old/USDJPY_m1_2021.csv.gz"] + [DATA / f"fxcm_m1/USDJPY_m1_{y}.csv.gz" for y in (2022, 2023, 2024)] + [DATA / "fxcm_m1_gapfill/USDJPY_2023_week27.csv.gz"]
    cols = ["DateTime"] + [s + k for s in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close")]
    out = []
    for f in files:
        if not f.exists(): continue
        x = pd.read_csv(f, usecols=cols); x.insert(0, "t", pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"))
        out.append(x[x.t < END])
    return pd.concat(out).drop_duplicates("t").sort_values("t").reset_index(drop=True)


# ---------------- 線 ----------------
class Lines:
    """今ある道具(step_bk4 の行、items45 の斜めの線、step_ca の三角の線)で、5分足ごとの線の値を出す。"""

    def __init__(self):
        self.K = _load("v7cuk", "step_bk4_keypoints.py"); self.A, self.read = self.K.A, self.K.A.read
        self.rows = {x.id: (x, r) for x, r in self.K.all_rows()}
        rd = lambda f: self.K.read(f).set_index("id", drop=False)
        self.bt, self.bl = rd("step_bt_tri.csv.gz"), rd("step_bl_tri.csv.gz"); self.scene = rd("step_bn_items.csv.gz").tf

    def stepped(self, d, ln, tf):
        """線の足の本数で伸ばした値(表の line_dist を作った道具と同じ読み: 1本前の5分足が閉じた時に出来ている線の足の番号)。"""
        e5 = d.end["M5"]

        def value(s):
            k = int(np.searchsorted(e5, np.datetime64(s, "ns"), "right"))
            return float(self.read.v6h.at(ln, d.n_at(tf, e5[k - 1])))
        return value

    def trade(self, d, q):
        """q = step_cm の1行。-> (trade, 付け足し)"""
        i = q["id"]; sg = 1 if q["向き"] == "買い" else -1; T = pd.Timestamp(q["入る時刻_utc"]); Te = np.datetime64(T, "ns")
        e5 = d.end["M5"]; n = int(np.searchsorted(e5, Te, "right"))
        starts = pd.DatetimeIndex(e5[max(n - 60, 0):n]) - FIVE
        form = T.floor("5min")
        if not len(starts) or starts[-1] != form: starts = starts.append(pd.DatetimeIndex([form]))
        if i in self.rows:
            x, r = self.rows[i]; scene_tf, decided = x.tf, x.time_utc
            if r.type == "1":
                e, _w, ltf = self.K.M.row_line(d, np.datetime64(x.time_utc, "ns"), r, sg)
                value = self.stepped(d, e["ln"], ltf); line_tf = ltf
            else:
                value = lambda s, v=float(r.line_px): v; line_tf = r.tf
        else:
            t, y = self.bt.loc[i], self.bl.loc[i]; tf = y.tf; end = d.end[tf]; tag = "upper" if sg > 0 else "lower"
            ia, ib = (int(np.searchsorted(end, np.datetime64(y[f"{tag}_{k}_t"], "ns"), "left")) for k in "ab")
            pa, pb = float(y[f"{tag}_a_px"]), float(y[f"{tag}_b_px"]); ln = (ia, pa, ib, (pb - pa) / (ib - ia))

            value = self.stepped(d, ln, tf)
            scene_tf, decided, line_tf = self.scene[i], t.brk_t, tf        # 場面の足は項目の表(step_bn_items)の足。線の足は tf
        vals = pd.Series([float(value(s)) for s in starts], index=starts)
        E = float(q["入る値段"])
        trade = dict(id=i, side=q["向き"], entry_t=T, entry_px=E, stop=float(q["損切り"]), target=float(q["利確"]), line=dict(values=vals),
                     brk_t=pd.Timestamp(q["brk_fix"]), spread_pips=float(q["スプレッド"]))
        last = vals[vals.index + FIVE <= T]
        dist = round(100 * sg * (E - float(last.iloc[-1])), 1)
        tab = q["線からの離れ_pips"]
        add = dict(id=i, line_kind=q["線の種類"], line_tf=line_tf, scene_tf=scene_tf, decided_t=str(decided)[:16], brk_t=q["brk_fix"],
                   line_px_entry=round(float(vals.iloc[-1]), 4), line_px_last5=round(float(last.iloc[-1]), 4), dist_pips=dist, table_dist_pips=tab,
                   dist_diff="" if tab == "" else round(dist - float(tab), 1))
        return trade, add


def one_pre(trade, m, days=40):
    """m は全部の1分足。入る時刻より前だけを切って渡す。"""
    T = trade["entry_t"]; a = m.t.values.searchsorted(np.datetime64(T - pd.Timedelta(days=days), "ns")); z = m.t.values.searchsorted(np.datetime64(T, "ns"), "left")
    cut = m.iloc[a:z]; assert cut.t.iat[-1] < T
    return R.pre(trade, R.Bars(trade, cut))


# ---------------- 事例集の欄(入る前の物だけ) ----------------
def casebook(q, add):
    T = pd.Timestamp(q["入る時刻_utc"]); jst = T + pd.Timedelta("9h"); sg = 1 if q["向き"] == "買い" else -1; E = float(q["入る値段"])
    o = dict(pre_method="王道", pre_entry_form=q["形"], pre_decided_t=add["decided_t"], pre_entry_t=q["入る時刻_utc"], pre_weekday_jst="月火水木金土日"[jst.weekday()], pre_hour_jst=jst.hour,
             pre_entry_px=E, pre_stop_px=float(q["損切り"]), pre_target_px=float(q["利確"]), pre_line_kind=q["線の種類"], pre_line_tf=add["line_tf"], pre_scene_tf=add["scene_tf"],
             pre_brk_t=add["brk_t"], pre_line_px=add["line_px_entry"], pre_line_dist_pips=q["線からの離れ_pips"], pre_line_dist_atr=q["線からの離れ_ATR"], pre_group=q["数える組"],
             pre_candle_hole=q["足の穴"], pre_candle_hole_days=q["足の穴_日"])
    ks = [c for c in q if c[0] == "K" and c[1:].isdigit()]
    o.update({f"pre_{k}": q[k] for k in ks})
    return o


def main():
    mode = sys.argv[1]; WORK.mkdir(parents=True, exist_ok=True); Q = trades(); rows = Q.to_dict("records"); assert len(rows) >= 2483 and Q.id.is_unique
    if mode == "join":
        L = Lines(); _m1, _c, d = L.A.load(); got = [L.trade(d, q) for q in rows]
        (WORK / "trades.pkl").write_bytes(pickle.dumps(got))
        J = pd.DataFrame([a for _t, a in got])
        head = f"# 実験。観測専用。手順CU: step_cv の {len(J)} 行に線の値段・抜けの時刻・場面の足。勝ち負けは読んでいない。dist_pips = 向き×(入る値段 − 入る前の最後の5分足の線)\n"
        (TAB / "step_cu_join.csv.gz").write_bytes(gzip.compress((head + J.to_csv(index=False)).encode(), mtime=0))
        df = pd.to_numeric(J.dist_diff, errors="coerce"); bad = J[df.abs() > .15]
        J["kind"] = J.line_kind.str.replace(r"\(.*|:.*", "", regex=True)
        print("行", len(J), "表の値が無い", int(df.isna().sum()), "差が0.15pips超", len(bad))
        print(J[df.abs() > .15].kind.value_counts().to_dict(), "| 差の大きさ", df.abs().describe().round(2).to_dict())
        print("種類ごとの行", J.kind.value_counts().to_dict())
    elif mode == "pre":
        i, n = int(sys.argv[2]), int(sys.argv[3]); got = pickle.loads((WORK / "trades.pkl").read_bytes()); m = minutes()
        out = [dict(id=t["id"], side=t["side"], **one_pre(t, m)) for t, _a in got[i::n]]
        (WORK / f"pre_{i}_{n}.pkl").write_bytes(pickle.dumps(out))
    elif mode == "merge":
        n = int(sys.argv[2]); got = pickle.loads((WORK / "trades.pkl").read_bytes())
        P = {r["id"]: r for k in range(n) for r in pickle.loads((WORK / f"pre_{k}_{n}.pkl").read_bytes())}
        out = [dict(**P[t["id"]], **casebook(q, a)) for (t, a), q in zip(got, rows)]
        X = pd.DataFrame(out); assert len(X) == len(rows) and all(c in ("id", "side") or c.startswith("pre_") for c in X.columns)
        head = f"# 実験。観測専用 / READY通知不可 / 売買未使用。手順CU: 入る前の列だけ({len(X)}行)。入った後の値動き・勝ち負けは無い。決め方は PREREG_ROYAL1 追記9。code/step_cu_join.py\n"
        (TAB / "step_cu_pre.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
        own = [c for c in X.columns if c.startswith("pre_") and not c.startswith("pre_K")]
        cnt = [dict(column=c, unknown=int((X[c].astype(str) == R.UNK).sum()), ok=int((X[c].astype(str) == R.OK).sum()), ng=int((X[c].astype(str) == R.NG).sum())) for c in X.columns if c != "id"]
        pd.DataFrame(cnt).to_csv(TAB / "step_cu_counts.csv", index=False)
        print("行", len(X), "列", len(X.columns)); print("分からないがある列", {r["column"]: r["unknown"] for r in cnt if r["unknown"] and r["column"] in own})
        print("45項目の写しで分からないがある列の数", sum(1 for r in cnt if r["unknown"] and r["column"].startswith("pre_K")))
        for k in range(1, 7):
            v = X[f"pre_m{k}"]; a, b, u = int((v == R.OK).sum()), int((v == R.NG).sum()), int((v == R.UNK).sum())
            print(f"印{k} ○{a} ×{b} 分からない{u} ○の割合 {100 * a / (a + b):.1f}%")
        for c in ("pre_m4_range", "pre_spread_wide", "pre_gap_mark"): print(c, X[c].value_counts().to_dict())
        print("pre_rr が2未満", int((X.pre_rr < 2).sum()), "pre_line_pips が0以下", int((X.pre_line_pips <= 0).sum()))
    else:
        i, n = int(sys.argv[2]), int(sys.argv[3]); got = pickle.loads((WORK / "trades.pkl").read_bytes()); m = minutes(); L = Lines(); m1 = L.A.load()[0]
        pick = np.random.RandomState(20270121).choice(len(rows), 100, replace=False); bad = []
        for z in pick[i::n]:
            t, a = got[z]; q = rows[z]; T = t["entry_t"]; full = (one_pre(t, m), a)
            mc = m1[m1.t < T].reset_index(drop=True); d2 = L.read.prep(L.A.read.v5.C(mc, T)); mine = m[m.t < T]
            t2, a2 = L.trade(d2, q); again = (one_pre(t2, mine), a2)
            if str(full) != str(again): bad.append((t["id"], [c for c in full[0] if str(full[0][c]) != str(again[0][c])] + [c for c in a if str(a[c]) != str(a2[c])]))
        print("分け", i, "後を消して確かめた", len(pick[i::n]), "違う行", len(bad), bad[:4])


if __name__ == "__main__":
    main()
