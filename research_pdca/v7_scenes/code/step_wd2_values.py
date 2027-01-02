"""実験。観測専用 / READY通知不可 / 売買未使用。手順WD2: 45項目の言葉に足りない値を集める。○× は変えない。勝ち負けは読まない。
入る時刻までに閉じた足だけを使う。元の計算の表に値があれば読み、無ければ元のプログラムの関数で計算し直す。
cd research_pdca/v7_scenes/code && python -B - < step_wd2_values.py   (src という名前の部品がぶつかるので標準入力から流す)
-> tables/step_wd2_values.csv.gz (id・項目・値の名前・値・出どころ)
"""
import gzip
import importlib.util
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path.cwd().parent if Path.cwd().name == "code" else Path(__file__).resolve().parents[1]
TAB = HERE / "tables"


def L(n, f):
    s = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


CK = L("wd2_ck", "step_ck_build.py")
FA = L("wd2_fa", "step_fa_cols.py")
np, pd, read, I = CK.np, CK.pd, CK.read, CK.I


def rd(name):
    p = TAB / f"{name}.csv.gz"
    if not p.exists(): return {}
    t = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
    return {r["id"]: r for r in t.to_dict("records")}


def main():
    d = CK.F.load(CK.BI.CACHE)
    H1, H4, _ = CK.IN3.load()
    M = rd("step_dw7_main")
    cy, bn, bl, cl = rd("step_cy_trades"), rd("step_bn_items2"), rd("step_bl_tri"), rd("step_cl_items_tri")
    tr5, cv, fr, dl2 = rd("step_cx2_trirows5"), rd("step_cv_stops"), rd("step_fr_cols"), rd("step_dl2_detail")
    reasons = pd.read_csv(TAB / "step_cx2_trireasons.csv.gz", comment="#", dtype=str, keep_default_na=False)
    why_cf = {(r.id, r.項目): r.理由 for r in reasons.itertuples()}
    ck = pd.read_csv(TAB / "step_ck_reasons.csv.gz", comment="#", dtype=str, keep_default_na=False)
    why_ck = {(r.id, r.item): r.numbers for r in ck.itertuples() if r.item in ("K01", "K45", "K54")}
    tf_e2 = pd.concat([pd.read_csv(TAB / f"items45_{p}.csv.gz", comment="#", dtype=str, keep_default_na=False) for p in ("halfyear", "2y_extra")]).set_index("id").tf.to_dict()
    fr5 = rd("step_fr5_brk")
    out = []
    memo = {}
    for i, r in M.items():
        T_s = r["入る時刻_utc"][:16]; T = np.datetime64(T_s, "ns"); assert T_s < "2024-02"
        cf = r["形"] == "c_cf"; sg = 1 if r["向き"] == "買い" else -1
        tid = tr5[i]["元のid"] if cf else i

        def put(k, name, v, src):
            out.append((i, k, name, v, src))

        # K15: 場面の足の流れの向きと形
        tf = tf_e2.get(i) if r["形"] == "e2" else (cl.get(tid) or bl.get(tid) or bn.get(tid, {})).get("tf")
        if tf:
            n = d.n_at(tf, T)
            if (tf, n) not in memo:
                ser = read.h4_held(d) if tf == "H4" else read.flow_series(d, tf)
                view = int(read.view_series(d, tf, ser)[0][n - 1]); shape, broken = read.shape_info(d, T, tf)
                if tf == "H4" and read.conflict_h4(d, T, dict(shape={tf: shape}, flow_h4_held=int(read.h4_held(d)[0][n - 1]))): view = 0
                memo[(tf, n)] = (view, shape, broken)
            view, shape, broken = memo[(tf, n)]
            put("K15", "足", tf, "items45")
            put("K15", "流れ", {1: "上", -1: "下"}.get(view, "様子見"), "read.view_series")
            put("K15", "形", "崩れた" if broken else {1: "上", -1: "下"}.get(shape, "レンジ"), "read.shape_info")
        # K06: 24時間の下げ・上げ
        state, fa, ri = FA.k06_state(H1, H4, T)
        n1 = FA.BR.n_at(H1, T); last = H1["end"][n1 - 1]; Aw = float(H4["w"][FA.BR.n_at(H4, last - np.timedelta64(24, "h")) - 1])
        for name, v in (("印", state), ("下げ本数", fa), ("上げ本数", ri), ("下げpips", round(100 * fa * Aw, 0)), ("上げpips", round(100 * ri * Aw, 0))):
            put("K06", name, v, "step_fa_cols.k06_state")
        # K01: 4つの材料の向き
        t = why_cf.get((i, "K01"), "") if cf else bn.get(i, {}).get("K01_why", "") or why_ck.get((i, "K01"), "")
        for x in re.split(r" / (?=中銀の姿勢:|通貨の強さ:|リスクの向き:)", t.split("。集めていない: ")[0]):
            m = re.search(r"(金利|中銀の姿勢|通貨の強さ|リスクの向き):", x)
            if m:
                put("K01", m[1], "味方" if "入る向きに味方" in x else "逆" if "入る向きに逆" in x else "どちらでもない" if "どちらでもない" in x else "分からない",
                    "三角の理由の表" if cf else "理由の表")
        # K45: 指標の値
        t = why_cf.get((i, "K45"), "") if cf else bn.get(i, {}).get("K45_why", "") or why_ck.get((i, "K45"), "")
        if "RSI" not in t and i in dl2:
            q = dl2[i]
            if q.get("K45_RSI"): t = f"状態={q['K45_相場の状態']} → 指標は{q['K45_指標の答え']}。RSI{q['K45_RSI']} MACD{q['K45_MACD']}/シグナル{q['K45_シグナル']} BB={q['K45_BB']}"
        m = re.search(r"RSI([\d.]+) MACD([+\-\d.]+)/シグナル([+\-\d.]+).*?BB=([^(]+)", t)
        if m:
            s = re.search(r"状態=([^ 。]+)", t); j = re.search(r"指標は(味方|逆|決まらない)", t)
            for name, v in (("状態", s[1] if s else "決まらない"), ("指標", j[1] if j else "決まらない"), ("RSI", m[1]), ("MACD", m[2]), ("シグナル", m[3]), ("BB", m[4].strip())):
                put("K45", name, v, "理由の表")
        # K54: 損切りの元の山谷
        px = t_sw = src = None
        t = tr5[i]["K54_why"] if cf else why_ck.get((i, "K54"), "")
        m = re.search(r"\((\d{4}-\d\d-\d\dT\d\d:\d\d) の足\)", t)
        M5h = d.arr["M5"][1 if sg < 0 else 2]; end = d.end["M5"]
        if m:
            k = int(np.searchsorted(end, np.datetime64(m[1], "ns"))); assert end[k] <= T
            px, t_sw, src = float(M5h[k]), m[1], "三角の理由の表+5分足"
        elif i in cv and cv[i]["swing_px"] and abs(float(cv[i]["stop_s6"] or 0) - float(r["損切り"])) < 1e-6:
            px, t_sw, src = float(cv[i]["swing_px"]), cv[i]["swing_t"], "step_cv_stops"
        elif i in cy and cy[i].get("K54_swing_px"):
            px = float(cy[i]["K54_swing_px"]); n5 = d.n_at("M5", T)
            hit = np.flatnonzero(np.abs(M5h[max(0, n5 - 600):n5] - px) < 5e-4)
            if len(hit): t_sw = str(end[max(0, n5 - 600) + hit[-1]])[:16]; src = "step_cy_trades+5分足"
        if px is not None and t_sw:
            assert np.datetime64(t_sw, "ns") <= T
            put("K54", "山谷の値段", round(px, 3), src); put("K54", "山谷の時刻", t_sw, src)
        # K57: 利確の所の節目
        if i in fr:
            put("K57", "節目", fr[i]["K57_近い線の全部"], "step_fr_cols")
        # K23: 三角の平らな辺の条件の数
        m = re.search(r"値段 ([\d.]+) に当てた: 4条件のうち (\d) 個", bn.get(i, {}).get("K23_why", ""))
        if m: put("K23", "線の値段", m[1], "step_bn_items2"); put("K23", "条件の数", m[2], "step_bn_items2")
        # K42: 確認の足の実体が普段の値幅の何本分か(step_fr5_brk の時刻の足を、K42 と同じ関数で測る)
        cat = fr5.get(i, {}).get("K42_確認の足の時刻", "")
        if cat:
            k = int(np.searchsorted(d.end["M5"], np.datetime64(cat, "ns"))); assert d.end["M5"][k] <= T
            put("K42", "実体の本数", round(float(I._m5(dict(d=d), k, k + 1)[0]["body"]), 3), "step_fr5_brk の時刻+items._m5")
        # K42 の「無い」を数え直す: 抜けの始まりから入る時刻までの確認の足の数
        start = fr5.get(i, {}).get("抜けの始まり", "")
        if start:
            s0 = int(np.searchsorted(d.end["M5"], np.datetime64(start, "ns"))); n5 = d.n_at("M5", T)
            sg = 1 if r["向き"] == "買い" else -1
            put("K42", "確認の足の数", sum(bool(CK.BI.MI.confirm(b, sg)) for b in I._m5(dict(d=d), s0, n5)), "step_fr5_brk の抜けの始まり〜入る時刻")
    t = pd.DataFrame(out, columns=["id", "項目", "値の名前", "値", "出どころ"])
    head = "# 実験。観測専用 / 売買未使用。手順WD2。言葉に足す値。○×は変えていない。勝ち負けは無い。時刻はUTC。作り方 code/step_wd2_values.py\n"
    (TAB / "step_wd2_values.csv.gz").write_bytes(gzip.compress((head + t.to_csv(index=False)).encode(), mtime=0))
    print("行", len(t), "id", t.id.nunique())
    print(t.groupby(["項目", "値の名前"]).size().to_string())


main()
