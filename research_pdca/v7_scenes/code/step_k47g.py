"""実験。観測専用 / 売買未使用。手順K47G。勝ち負けは読まない。
python -B step_k47g.py words 答えの控え    三角の向きが変わった行の理由の文 -> step_k47_facts に K01_理由_main、step_k47g_words.csv
python -B step_k47g.py synth              作り物の1分足で、数える道具2つ(royal_engine_by_designer と step_ed_engine)を比べる
python -B step_k47g.py roll 答えの控え     朝 5:55〜7:05 に入る主の行の、抜けた足・戻った足・確かめの足 -> step_k47g_roll.csv"""
import collections
import gzip
import importlib.util
import pickle
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / "code"))
import numpy as np
import pandas as pd

TAB = H / "tables"
NOTE = "# 実験。観測専用 / 売買未使用。手順K47G。{} 作り方 code/step_k47g.py。勝ち負けは無い。\n"


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m


def rd(n):
    return pd.read_csv(next(p for p in (TAB / f"{n}.csv.gz", TAB / f"{n}.csv") if p.exists()), comment="#", dtype=str, keep_default_na=False).set_index("id")


def words(cache):
    ids, got, bad = pickle.loads(Path(cache).read_bytes()); M = rd("step_dw7_main"); cf = rd("step_cx2_tri_confirmed"); X = rd("step_k47_facts")
    assert list(X.index) == list(M.index)
    side = {"金利": "金利", "中銀の姿勢": "中銀", "通貨の強さ": "通貨の強さ", "リスクの向き": "リスク"}
    new, changed = {}, []
    for i in M.index:
        t = got["K01_理由"].get(i, ""); n = t
        segs = re.split(r"( / (?=中銀の姿勢:|通貨の強さ:|リスクの向き:))", t)
        miss = 0
        for seg in segs:
            m = re.search(r"(金利|中銀の姿勢|通貨の強さ|リスクの向き): ", seg); w = re.search(r"→ 入る向きに(逆|味方)", seg)
            if m and w and X.at[i, "K01_" + side[m[1]]] != w[1]: miss += 1
        if miss:
            parts = []
            for seg in segs:
                m = re.search(r"(金利|中銀の姿勢|通貨の強さ|リスクの向き): ", seg)
                if m and X.at[i, "K01_" + side[m[1]]] in ("逆", "味方"): seg = re.sub(r"→ 入る向きに(逆|味方)", "→ 入る向きに" + X.at[i, "K01_" + side[m[1]]], seg)
                parts.append(seg)
            n = re.sub(r"前の答え=(○|×|分からない)", "今の向きの答え=" + got["K01"][i], "".join(parts)); changed.append(i)
            g, b = int(X.at[i, "K01_味方の数"]), int(X.at[i, "K01_逆の数"])
            assert got["K01"][i] == ("○" if g > b else "×"), ("答えが数と合わない", i)
        new[i] = n
    assert sum(new[i] != got["K01_理由"].get(i, "") for i in M.index) == len(changed)
    print("書き直した行", len(changed), changed)
    X["K01_理由_main"] = [new[i] for i in X.index]
    head = (TAB / "step_k47_facts.csv.gz"); first = gzip.decompress(head.read_bytes()).decode().split("\n", 1)[0]
    head.write_bytes(gzip.compress((first + ("" if "K01_理由_main" in first else " K01_理由_main = K01 の理由の文(向きが変わった三角は今の向きで書き直し。ほかは前の文のまま)。") + "\n" + X.reset_index().to_csv(index=False)).encode(), mtime=0))
    # 45項目の理由の列を全部: 向きの言葉が今の向きと合うか
    rows = []; cols = [k for k in got if k.endswith("_理由") or k.endswith("_内訳")]
    for i in changed:
        sg = 1 if M.at[i, "向き"] == "買い" else -1; me, other = ("買い", "売り") if sg > 0 else ("売り", "買い"); up = "上" if sg > 0 else "下"
        assert cf.at[i[:-3], "確かめ_向き"] == up
        for k in cols:
            t = str(got[k].get(i, "")); why = []
            if re.search(other, t.replace("買いではない", "")): why.append(f"「{other}」がある(今は{me})")   # K05「売り … 買いではない」は正しい文
            for w in re.findall(r"(上|下)の線を抜けた", t):
                if w != up: why.append(f"「{w}の線を抜けた」(今は{up})")
            for a, b_, v in re.findall(r"流れ (上|下|様子見)[^/]*?と入る向き (買い|売り) は(同じ|逆|様子見)", t):
                want = "様子見" if a == "様子見" else "同じ" if (a == "上") == (b_ == "買い") else "逆"
                if b_ != me or v != want: why.append("流れと入る向きの言葉が合わない")
            if k == "K01_理由" and new[i] != t: why.append("味方と逆が逆向き")
            if why:
                src = "step_fa_cols の K01_why" if k == "K01_理由" else "つないだ列 " + k
                rows.append({"id": i, "項目": k.rsplit("_", 1)[0], "何が合わない": "・".join(why), "今の文": t, "正しい文": new[i] if k == "K01_理由" else "", "元の表と列": src})
    W = pd.DataFrame(rows, columns=["id", "項目", "何が合わない", "今の文", "正しい文", "元の表と列"])
    (TAB / "step_k47g_words.csv").write_text(NOTE.format("向きが変わった三角の理由の文で、今の向きと合わない物。") + W.to_csv(index=False))
    print("見た理由の列", len(cols), " 合わない文", len(W), dict(collections.Counter(W["項目"])))
    # 線の事実(一番急な線・型の線の始まり・損切りの線)が、今の向きの線の物か
    bl = rd("step_bl_tri"); n_ok = collections.Counter()
    for i in changed:
        s = "upper" if M.at[i, "向き"] == "買い" else "lower"; b = bl.loc[i[:-3]]
        m = re.search(r"場面 ([\d.]+)pips", got["K18_理由"][i]); n_ok["K18 の傾きが今の線"] += bool(m) and abs(abs(float(b[s + "_slope_pips_per_bar"])) - float(m[1])) < .006
        m = re.search(r"型の線 ([\d\-T:]+)", got["K17_理由"][i]); n_ok["K17 の始まりが今の線"] += bool(m) and m[1] == b[s + "_a_t"]
    print(dict(n_ok), "/", len(changed))


def mark(cache):
    """主の全部の行に 抜けが差だけ(印。止める条件ではない)を step_k47_spread に足す。"""
    import functools, io
    F3 = load("g_fj3", H / "code/step_fj3_pics.py"); d = load("g_c", H / "code/step_fb_common.py").DN.load()[0]
    crd = functools.lru_cache(None)(rd)
    class B: pass
    B.d, B._sl = d, None; B.rec = lambda n, i: crd(n).loc[i].to_dict()
    M = rd("step_dw7_main"); bn = rd("step_bn_events")
    use = ["DateTime", "BidClose", "AskClose"]; P = []
    for y in (2022, 2023, 2024):
        x = pd.read_csv(H.parents[1] / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=use)
        x["t"] = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); P.append(x[x.t < "2024-02-01"])
    m = pd.concat(P).drop_duplicates("t").sort_values("t"); t = m.t.values.astype("datetime64[ns]"); bc = m.BidClose.values; ac = m.AskClose.values
    out = {}; notbeyond = []
    for i in M.index[M["組_合わせ"] == "主"]:
        sg = 1 if M.at[i, "向き"] == "買い" else -1; form = M.at[i, "形"]
        if form == "e2":   # 線の値段は抜けた足の時の line_px(表の値)
            tf = bn.at[i, "line_tf"]; end = np.datetime64(bn.at[i, "brk_t"][:16], "ns"); level = float(bn.at[i, "line_px"])
        else:
            tf = "M5"; Te = np.datetime64(M.at[i, "入る時刻_utc"][:16], "ns"); end = Te - np.timedelta64(5, "m") if form == "c_cf" else Te
            level = float(F3.line_at(d, F3.tri_lines(B, i)[0][0 if sg > 0 else 1], np.array([end]))[0])
        a, b = np.searchsorted(t, [end - np.timedelta64(5, "m"), end]); assert b > a
        dist = 100 * sg * (bc[b - 1] - level)
        if not dist > 0: notbeyond.append(i)
        only = sg < 0 and dist > 0 and sg * (ac[b - 1] - level) <= 0
        out[i] = ("○" if only else "×", round(float(dist), 2), round(float(100 * (ac[b - 1] - bc[b - 1])), 2))
    p = TAB / "step_k47_spread.csv.gz"; head, body = gzip.decompress(p.read_bytes()).decode().split("\n", 1)
    X = pd.read_csv(io.StringIO(body), dtype=str, keep_default_na=False)
    for j, n in enumerate(("抜けが差だけ", "抜けた足の終値_線からのBid_pips", "抜けた足の終値の差_pips")):
        X[n] = [out[i][j] if i in out else "" for i in X.id]
    if "抜けが差だけ" not in head: head += " 抜けが差だけ = 印(主だけ。止めない)。売りで抜けた足の終値が Bid は線の向こう・Ask は線の内。作り方 code/step_k47g.py mark。"
    p.write_bytes(gzip.compress((head + "\n" + X.to_csv(index=False)).encode(), mtime=0))
    Y = X[X["抜けが差だけ"] == "○"]; v = Y["抜けた足の終値_線からのBid_pips"].astype(float); w = Y["抜けた足の終値の差_pips"].astype(float)
    print("主", len(out), "売り", int((M.loc[list(out), "向き"] == "売り").sum()), "差だけ", len(Y), "朝の中の時刻の行", int((Y["朝5時55分_7時05分"] == "○").sum()), "終値が線の向こうでない", len(notbeyond), notbeyond[:5])
    print("差だけ: 線からの距離 中央", v.median(), "最大", v.max(), "/ 差 中央", w.median(), "90%", round(w.quantile(.9), 2), "差0.8以下", int((w <= .8).sum()))


def frame(rows):
    """作り物の1分足。rows = (Bid 始高安終, 差)"""
    t = pd.date_range("2023-01-10 00:00", periods=len(rows), freq="1min")
    d = dict(t=t, DateTime=t)
    for j, k in enumerate(("Open", "High", "Low", "Close")):
        d["Bid" + k] = [r[0][j] for r in rows]; d["Ask" + k] = [round(r[0][j] + r[1], 3) for r in rows]
    return pd.DataFrame(d)


def synth():
    A = load("g_eng", H / "code/royal_engine_by_designer.py"); B = load("g_ed", H / "code/step_ed_engine.py")
    q = (100.0, 100.01, 99.99, 100.0)
    # (名前, 向き, 足の並び, 損切り, 利確)
    C = [("売り: 入った瞬間に Ask が損切りより外", -1, [(q, .10)] + [(q, .01)] * 3, 100.05, 99.80),
         ("売り: 入る時の Ask がちょうど損切り", -1, [(q, .05)] + [(q, .01)] * 3, 100.05, 99.80),
         ("買い: 入った瞬間に Bid が損切りより外", 1, [(q, .10)] + [(q, .01)] * 3, 100.05, 100.40),
         ("買い: 入る時の Bid がちょうど損切り", 1, [(q, .05)] + [(q, .01)] * 3, 100.00, 100.40),
         ("買い: 入った足で両方", 1, [((100.0, 100.30, 99.80, 100.0), .01), (q, .01)], 99.90, 100.20),
         ("売り: 入った足で両方", -1, [((100.0, 100.20, 99.70, 100.0), .01), (q, .01)], 100.10, 99.80),
         ("買い: 後の足で両方", 1, [(q, .01), (q, .01), ((100.0, 100.30, 99.80, 100.0), .01)], 99.90, 100.20),
         ("売り: 後の足で両方", -1, [(q, .01), (q, .01), ((100.0, 100.20, 99.70, 100.0), .01)], 100.10, 99.80),
         ("売り: Bid は届かず Ask だけ損切りに届く", -1, [(q, .01), ((100.0, 100.04, 99.99, 100.0), .08), (q, .01)], 100.10, 99.80),
         ("売り: Bid は利確に届くが Ask は届かない", -1, [(q, .01), ((100.0, 100.01, 99.79, 100.0), .05), (q, .01)], 100.30, 99.80),
         ("買い: 始値が飛んで損切りの外", 1, [(q, .01), ((99.70, 99.75, 99.65, 99.70), .01)], 99.90, 100.40),
         ("売り: 始値が飛んで利確の外", -1, [(q, .01), ((99.50, 99.55, 99.45, 99.50), .01)], 100.30, 99.80)]
    diff = 0
    for name, s, rows, stop, tp in C:
        df = frame(rows); a = A.Engine.__new__(A.Engine); a.t = df.t.values.astype("datetime64[ns]")
        a.p = {k: df[k].values for k in ("BidOpen", "BidHigh", "BidLow", "AskOpen", "AskHigh", "AskLow")}
        E = float(a.side(s)[3][0]); x = a.sim(s, 0, stop, tp)
        b = B.Bars(df); y = B.exit_xA(b, s, 0, stop, tp)
        r1 = (x[0], x[1], None if x[2] is None else round(x[2], 3)); r2 = (y[2], y[0], None if y[1] is None else round(y[1], 3))
        pips = lambda r: None if r[2] is None else round(100 * s * (r[2] - E), 1)
        same = r1 == r2 or (r1[0] == r2[0] == "まだ" and r1[2] is None and r2[2] is None); diff += not same
        print(f"{'同じ' if same else '違う'} {name}: 入る{E:.3f} 損切り{stop} 利確{tp} -> 道具1 {r1} {pips(r1)}pips / 道具2 {r2} {pips(r2)}pips")
    print("違い", diff, "/", len(C))


def roll(cache):
    F3 = load("g_fj3", H / "code/step_fj3_pics.py"); C = load("g_c", H / "code/step_fb_common.py"); d = C.DN.load()[0]
    M = rd("step_dw7_main"); Sp = rd("step_k47_spread"); e2 = rd("step_bj_e2"); bn = rd("step_bn_events"); bl = rd("step_bl_tri")
    ids = [i for i in M.index if M.at[i, "組_合わせ"] == "主" and Sp.at[i, "朝5時55分_7時05分"] == "○"]
    use = ["DateTime", "BidOpen", "BidClose", "AskOpen", "AskClose"]; P = []
    for y in (2022, 2023, 2024):
        x = pd.read_csv(H.parents[1] / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=use)
        x["t"] = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); P.append(x[x.t < "2024-02-01"])
    m = pd.concat(P).drop_duplicates("t").sort_values("t"); t = m.t.values.astype("datetime64[ns]"); V = {k: m[k].values for k in use[1:]}
    MIN = {"M1": 1, "M5": 5, "M15": 15, "H1": 60, "H4": 240}
    class B: pass
    B.d, B._sl = d, None; B.rec = lambda n, i: rd(n).loc[i].to_dict()
    T = lambda s: np.datetime64(str(s)[:16], "ns")

    def bar(start, mins):
        a, b = np.searchsorted(t, [start, start + np.timedelta64(mins, "m")]); assert b > a, ("足が無い", start)
        jst = str(start.astype("datetime64[m]") + np.timedelta64(9, "h"))[11:16]
        return dict(bo=V["BidOpen"][a], bc=V["BidClose"][b - 1], ao=V["AskOpen"][a], ac=V["AskClose"][b - 1], inwin="05:55" <= jst <= "07:05", jst=jst)

    out = []; bad_level = 0
    for i in ids:
        sg = 1 if M.at[i, "向き"] == "買い" else -1; form = M.at[i, "形"]
        if form == "e2":
            v = bn.loc[i]; tf = "M5"; end = T(v.brk_t); level = float(v.line_px)   # 抜けた足は5分足(線の足が何でも。brk_t は5分の区切り)
            brk = bar(end - np.timedelta64(5, "m"), 5); back = bar(T(e2.at[i, "e2_bottom_t"]), 1); conf = bar(T(e2.at[i, "e2_break_t"]), 1)
        else:
            tf = "M5"; Te = T(M.at[i, "入る時刻_utc"]); end = Te - np.timedelta64(5, "m") if form == "c_cf" else Te
            lines = F3.tri_lines(B, i)[0]; level = float(F3.line_at(d, lines[0 if sg > 0 else 1], np.array([end]))[0])
            brk = bar(end - np.timedelta64(5, "m"), 5); back = None; conf = bar(Te - np.timedelta64(5, "m"), 5) if form == "c_cf" else None
        bad_level += not sg * (brk["bc"] - level) > 0
        o = dict(id=i, 形=form, 向き=M.at[i, "向き"], 抜けた足の分足=tf, 抜けた足_始まり_日本=brk["jst"], 線の値段=round(level, 3))
        for name, x in (("抜けた足", brk), ("戻った足", back), ("確かめの足", conf)):
            o[name + "_朝の中"] = "" if x is None else "○" if x["inwin"] else "×"
            o[name + "_差の広がりだけ"] = "" if x is None or not x["inwin"] else "○" if sg * (x["bc"] - x["bo"]) > 1e-9 and sg * (x["ac"] - x["ao"]) <= 1e-9 else "×"
        o["抜けた足_終値がBidだけ線の向こう"] = "○" if sg * (brk["bc"] - level) > 0 and sg * ((brk["ac"] if sg < 0 else brk["bc"]) - level) <= 0 else "×"
        out.append(o)
    X = pd.DataFrame(out)
    print("確かめ: 抜けた足の Bid の終値が線の向こうでない行", bad_level)
    (TAB / "step_k47g_roll.csv").write_text(NOTE.format("朝 5:55〜7:05(日本時間)に入る主の行。差の広がりだけ = Bid は入る向きに動き Ask は動かない足。") + X.to_csv(index=False))
    print("行", len(X), dict(collections.Counter(X["形"])), dict(collections.Counter(X["向き"])))
    for n in ("抜けた足", "戻った足", "確かめの足"): print(n, "朝の中", int((X[n + "_朝の中"] == "○").sum()), "うち差の広がりだけ", int((X[n + "_差の広がりだけ"] == "○").sum()), "足がある", int((X[n + "_朝の中"] != "").sum()))
    both = (X["抜けた足_朝の中"] == "○") & (X["確かめの足_朝の中"] == "○")
    print("抜けた足と確かめの足の両方が朝の中", int(both.sum()), "うちどちらかが差の広がりだけ", int((both & ((X["抜けた足_差の広がりだけ"] == "○") | (X["確かめの足_差の広がりだけ"] == "○"))).sum()))
    print("3本とも朝の中", int((both & (X["戻った足_朝の中"] == "○")).sum()), " 抜けた足の終値が Bid だけ線の向こう(全64のうち)", int((X["抜けた足_終値がBidだけ線の向こう"] == "○").sum()),
          "うち抜けた足が朝の中", int(((X["抜けた足_終値がBidだけ線の向こう"] == "○") & (X["抜けた足_朝の中"] == "○")).sum()))


if __name__ == "__main__":
    {"words": words, "roll": roll, "mark": mark}.get(sys.argv[1], lambda *a: synth())(*sys.argv[2:])
