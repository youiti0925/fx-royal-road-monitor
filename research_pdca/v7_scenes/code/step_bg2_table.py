"""実験。観測専用 / READY通知不可 / 売買未使用。手順BG 2回目: 金融庁を足した記録で K02・K05 を出し直し、K05_announced を足す。
d05_06.py の決まりのまま。前の列(BG 1回目)は *_bg1 で残す。勝ち負けは計算しない。
K05_announced: 買いで、直近24時間に終わった大臣会見が「その日・直前に介入を実施した」と言っていれば ×。ほかは K05_2y と同じ。
python3 -B step_bg2_table.py -> tables/step_bg2_table.csv.gz, step_bg2_diff_halfyear.csv, step_bg2_strong_rows.csv"""
import gzip
import importlib.util
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


T1 = _load("bg2_t1", HERE / "code/step_bg_table.py")
G, Y, A, B = T1.G, T1.Y, T1.A, T1.B


def new_data():
    r0, w0, e, iv, _b = G.load()
    r1 = pd.read_csv(TAB / "step_bg2_remarks.csv", comment="#")
    r1["start"], r1["stop"] = G.utc(r1.datetime_utc), G.utc(r1.datetime_end_utc)
    r1["stop"] = r1.stop.fillna(r1.start + G.H1)
    w1 = pd.read_csv(TAB / "step_bg2_fx_words.csv", comment="#")
    w1 = w1.merge(r1[["event_id", "start", "stop", "date_local", "time_local", "title"]], on="event_id", how="left")
    r = pd.concat([r0, r1], ignore_index=True); w = pd.concat([w0, w1], ignore_index=True)
    assert r.event_id.is_unique and r.date_local.max() <= B
    ann = pd.read_csv(TAB / "step_bg2_announced.csv", comment="#").drop_duplicates("event_id")
    ann = ann.merge(r[["event_id", "start", "stop", "time_local", "title"]], on="event_id", how="left")
    return r, w, e, iv, ann


def announced_at(T, side, base, why, ann):
    if side == "売り":
        return base, why, ""
    for x in ann.itertuples():
        if pd.notna(x.stop) and T - G.H24 <= x.stop <= T:
            return "×", f"直近24時間の会見 {x.event_id} で大臣が介入を実施したと発言: {x.sentence}", x.event_id
    for x in ann.itertuples():
        if pd.isna(x.stop) and G.may_be_between(x, T - G.H24, T):
            return "分からない", f"時刻不明の会見 {x.event_id} に介入実施の発言があり、直近24時間に入り得る", x.event_id
    return base, why, ""


def strong_of(text):
    import re
    return re.findall(r"直近24時間の大臣会見に強い言葉: ([^、]+)", text)


def main():
    X = T1.rows(); r, w, e, iv, ann = new_data()
    bg1 = pd.read_csv(TAB / "step_bg_table.csv.gz", comment="#", keep_default_na=False, usecols=["id", "time_utc", "K02_2y", "K05_2y", "K05_2y_yuryo"])
    bg1.columns = ["id", "time_utc", "K02_bg1", "K05_bg1", "K05_yuryo_bg1"]
    X = X.merge(bg1, on=["id", "time_utc"], how="left", validate="one_to_one"); assert X.K02_bg1.notna().all()
    gap = T1.mof_gap(pd.read_csv(TAB / "step_bg2_coverage.csv", comment="#", dtype=str))
    G.FIRST, G.LAST = Y.FIRST, Y.LAST = A, B
    out = []
    for x in X.itertuples():
        T = pd.Timestamp(x.time_utc); px = float(x.now)
        a = G.d05(T, r, e); b = G.d06(T, x.side, px, w, iv); y = Y.d06(T, x.side, px, w, iv)
        k02, k02w = a["k02"], a["k02_why"]
        if k02 != "×" and any(gap(G.local_date(t, o)) for t in (T - G.H1, T + G.H1) for o in G.TZ):
            k02, k02w = "×", "大臣の会見を集めていない日がかかる(step_bg2_coverage.csv)"
        d06gap = any(gap(d) for d in {G.local_date(T - G.H24, "MOF"), G.local_date(T, "MOF")})
        def k5(v):
            if d06gap and v["k05"] == "○" and x.side != "売り":
                return "分からない", "大臣の会見を集めていない日が直近24時間にかかる"
            return v["k05"], v["k05_why"].split("。財務官の発言")[0]
        k05, k05w = k5(b); ky, kyw = k5(y)
        kn, knw, knid = announced_at(T, x.side, k05, k05w, ann)
        out.append(dict(id=x.id, src=x.src, time_utc=x.time_utc, side=x.side, K02_old=x.K02, K02_bg1=x.K02_bg1, K02_2y=k02, K02_2y_why=k02w.split("。覆っていない物")[0],
                        K05_old=x.K05, K05_bg1=x.K05_bg1, K05_2y=k05, K05_2y_why=k05w, K05_yuryo_bg1=x.K05_yuryo_bg1, K05_2y_yuryo=ky, K05_2y_yuryo_why=kyw,
                        K05_announced=kn, K05_announced_why=knw, announced_event=knid))
    R = pd.DataFrame(out)
    head = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BG 2回目。*_bg1 は1回目(金融庁を足す前)、K05_announced は介入実施の発言で買いを×にする別の列。\n"
            "# 出典: 金融庁ウェブサイト(https://www.fsa.go.jp/common/conference/minister/)ほか公式の公開ページを加工して作成。\n")
    (TAB / "step_bg2_table.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    h = R[R.src == "半年分"]
    D = h[(h.K02_bg1 != h.K02_2y) | (h.K05_bg1 != h.K05_2y) | (h.K05_yuryo_bg1 != h.K05_2y_yuryo) | (h.K05_bg1 != h.K05_announced)]
    (TAB / "step_bg2_diff_halfyear.csv").write_text(head + D[["id", "time_utc", "side", "K02_bg1", "K02_2y", "K05_bg1", "K05_2y", "K05_yuryo_bg1", "K05_2y_yuryo", "K05_announced", "announced_event", "K02_2y_why"]].to_csv(index=False))
    # 足した会見の強い言葉が×にした行の数
    st = pd.read_csv(TAB / "step_bg2_strong.csv", comment="#")
    st["rows_x"] = [int(((R.K05_2y == "×") & R.K05_2y_why.str.contains(i)).sum()) for i in st.event_id]
    st["rows_x_yuryo"] = [int(((R.K05_2y_yuryo == "×") & R.K05_2y_yuryo_why.str.contains(i)).sum()) for i in st.event_id]
    (TAB / "step_bg2_strong_rows.csv").write_text(head + st.to_csv(index=False))
    # 場面より後に終わった会見を消しても同じ(30行。×になる行を半分まぜる)
    xs = list(R.index[R.K05_announced != R.K05_2y]); rest = list(range(0, len(R), len(R) // 15))[:15]
    for i in xs[::max(1, len(xs) // 15)][:15] + rest:
        q = R.iloc[i]; x = X.iloc[i]; T = pd.Timestamp(q.time_utc); px = float(x.now)
        assert x.id == q.id
        cw = w[w.stop.isna() | (w.stop <= T)]; ca = ann[ann.stop.isna() | (ann.stop <= T)]
        v = G.d06(T, q.side, px, cw, iv)["k05"]
        assert v == G.d06(T, q.side, px, w, iv)["k05"], q.id
        assert announced_at(T, q.side, q.K05_2y, q.K05_2y_why, ca)[0] == q.K05_announced, q.id
    print("cut30 ok", "announced で変わる行を含む", min(15, len(xs)))
    for s, q in R.groupby("src", sort=False):
        print(s, len(q))
        for c in ("K02_bg1", "K02_2y", "K05_bg1", "K05_2y", "K05_yuryo_bg1", "K05_2y_yuryo", "K05_announced"):
            print("  ", c, q[c].value_counts().to_dict())
        d = q[q.K05_2y != q.K05_announced]
        print("   announced 違い", len(d), d.groupby(["K05_2y", "K05_announced"]).size().to_dict(), (d.id.min(), d.id.max(), d.time_utc.min(), d.time_utc.max()) if len(d) else "")
    print("半年分で変わった行", len(D))
    for c1, c2 in (("K02_bg1", "K02_2y"), ("K05_bg1", "K05_2y"), ("K05_yuryo_bg1", "K05_2y_yuryo"), ("K05_bg1", "K05_announced")):
        d = D[D[c1] != D[c2]]
        print("  ", c1, "->", c2, len(d), d.groupby([c1, c2]).size().to_dict(), list(d.id)[:40])
    print(st[["event_id", "date_local", "word", "rows_x", "rows_x_yuryo"]].to_string(index=False))


if __name__ == "__main__":
    main()
