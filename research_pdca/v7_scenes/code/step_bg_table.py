"""実験。観測専用 / READY通知不可 / 売買未使用。手順BG: 9,585行の K02・K05 を、足した発言の記録でもう一度出す。
答え方は v7_guard/code/d05_06.py の d05・d06 のまま。元の表は変えない。勝ち負けは計算しない。
python3 -B step_bg_table.py -> tables/step_bg_table.csv.gz, step_bg_diff_halfyear.csv, step_bg_strong.csv"""
import gzip
import importlib.util
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent
TAB = HERE / "tables"
A, B = "2022-02-11", "2024-01-31"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


G = _load("bg_d0506", RP / "v7_guard/code/d05_06.py")
Y = _load("bg_d0506y", RP / "v7_guard/code/d05_06.py")
Y.STRONG = G.STRONG + ("憂慮",)                                   # 別の列だけ。元の表は変えない


def rows():
    q = [pd.read_csv(TAB / f"items45_{s}.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "time_utc", "side", "K02", "K05"]).assign(src=n)
         for s, n in (("halfyear", "半年分"), ("2y_extra", "追加2年分"))]
    X = pd.concat(q, ignore_index=True)
    P = pd.read_csv(TAB / "step_bd_table2.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "time_utc", "now"])
    X = X.merge(P, on=["id", "time_utc"], how="left", validate="one_to_one")
    assert len(X) == 9585 and X.now.notna().all() and X.time_utc.max() < "2024-02-01"
    return X


def new_data():
    r0, w0, e, iv, _b = G.load()
    r1 = pd.read_csv(TAB / "step_bg_remarks.csv", comment="#")
    r1["start"], r1["stop"] = G.utc(r1.datetime_utc), G.utc(r1.datetime_end_utc)
    r1["stop"] = r1.stop.fillna(r1.start + G.H1)
    w1 = pd.read_csv(TAB / "step_bg_fx_words.csv", comment="#")
    w1 = w1.merge(r1[["event_id", "start", "stop", "date_local", "time_local", "title"]], on="event_id", how="left")
    r = pd.concat([r0, r1], ignore_index=True); w = pd.concat([w0, w1], ignore_index=True)
    assert r.event_id.is_unique and r.date_local.max() <= B
    return r0, w0, r, w, e, iv


def mof_gap(cov):
    q = cov[(cov.org == "MOF") & (cov.state == "集めていない")]
    def f(day):
        return day < A or day > B or any(a <= day <= b for a, b in zip(q["from"], q["to"]))
    return f


def main():
    X = rows(); r0, w0, r, w, e, iv = new_data()
    gap = mof_gap(pd.read_csv(TAB / "step_bg_coverage.csv", comment="#", dtype=str))
    old_first, old_last = G.FIRST, G.LAST
    out = []
    for x in X.itertuples():
        T = pd.Timestamp(x.time_utc); px = float(x.now)
        G.FIRST, G.LAST = old_first, old_last                    # 1) 元の記録だけで前の答えが出ることを確かめる
        a = G.d05(T, r0, e); b = G.d06(T, x.side, px, w0, iv)
        assert (a["k02"], b["k05"]) == (x.K02, x.K05), (x.id, a["k02"], x.K02, b["k05"], x.K05)
        G.FIRST, G.LAST = Y.FIRST, Y.LAST = A, B                 # 2) 足した記録
        a = G.d05(T, r, e); b = G.d06(T, x.side, px, w, iv); y = Y.d06(T, x.side, px, w, iv)
        k02, k02w = a["k02"], a["k02_why"]
        d05days = {G.local_date(t, o) for t in (T - G.H1, T + G.H1) for o in G.TZ}
        if any(gap(d) for d in d05days) and k02 != "×":
            k02, k02w = "×", "大臣の会見を集めていない日がかかる(step_bg_coverage.csv)"
        d06gap = any(gap(d) for d in {G.local_date(T - G.H24, "MOF"), G.local_date(T, "MOF")})
        def k5(v):
            if d06gap and v["k05"] == "○" and x.side != "売り":
                return "分からない", "大臣の会見を集めていない日が直近24時間にかかる"
            return v["k05"], v["k05_why"]
        k05, k05w = k5(b); ky, kyw = k5(y)
        out.append(dict(id=x.id, src=x.src, time_utc=x.time_utc, side=x.side, K02_old=x.K02, K02_2y=k02, K02_2y_why=k02w.split("。覆っていない物")[0],
                        K05_old=x.K05, K05_2y=k05, K05_2y_why=k05w.split("。財務官の発言")[0], K05_2y_yuryo=ky, K05_2y_yuryo_why=kyw.split("。財務官の発言")[0],
                        remarks_60m=a["remarks_60m"], mof_gap_k02=int(any(gap(d) for d in d05days))))
    R = pd.DataFrame(out)
    head = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BG。K02_2y・K05_2y は d05_06.py の決まりのまま、足した記録で出した。K05_2y_yuryo は強い言葉に「憂慮」を足した別の列。\n"
            "# K02 の×は「指標の予定か発言の記録がその日を覆っていない」(指標の時刻を止める答えではない)。時刻が分からない発言がある日は「分からない」。\n")
    (TAB / "step_bg_table.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    h = R[R.src == "半年分"]
    D = h[(h.K02_old != h.K02_2y) | (h.K05_old != h.K05_2y)]
    (TAB / "step_bg_diff_halfyear.csv").write_text(head + D.drop(columns=["K05_2y_yuryo", "K05_2y_yuryo_why"]).to_csv(index=False))
    # 後から分かる言葉を消しても K05 は同じ(30行)
    for i in list(range(0, len(X), len(X) // 30))[:30]:
        x = X.iloc[i]; T = pd.Timestamp(x.time_utc); cutw = w[w.stop.isna() | (w.stop <= T)]
        G.FIRST, G.LAST = A, B
        assert G.d06(T, x.side, float(x.now), cutw, iv)["k05"] == G.d06(T, x.side, float(x.now), w, iv)["k05"], x.id
    for s, q in R.groupby("src", sort=False):
        print(s, len(q), "買い", int((q.side == "買い").sum()))
        for c in ("K02_old", "K02_2y", "K05_old", "K05_2y", "K05_2y_yuryo"):
            print("  ", c, q[c].value_counts().to_dict())
    print("半年分で違う行", len(D), D.groupby(["K02_old", "K02_2y", "K05_old", "K05_2y"]).size().to_dict())
    print("K02×のうち大臣の記録の穴", int(((R.K02_2y == "×") & (R.mof_gap_k02 == 1)).sum()), "K02× 全部", int((R.K02_2y == "×").sum()))
    print("憂慮で変わった行", int((R.K05_2y != R.K05_2y_yuryo).sum()), R[R.K05_2y != R.K05_2y_yuryo].groupby(["K05_2y", "K05_2y_yuryo"]).size().to_dict())
    z = pd.to_datetime(R.time_utc)
    print(R.assign(m=R.time_utc.str[:7]).groupby("m").K02_2y.value_counts().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
