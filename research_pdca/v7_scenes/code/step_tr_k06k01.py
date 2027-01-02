"""実験。観測専用 / 売買未使用。決め 21(K06)と 22(K01)を当てた時の列。勝ち負けは読まない。ほかの表は変えない。
python -B step_tr_k06k01.py join 控え置き場   今の主の答え(step_ck_join3.build。書かない)を控える
python -B step_tr_k06k01.py bars 控え置き場   1分・1時間・4時間の足(2024-02-01 より前)を控える
python -B step_tr_k06k01.py run  控え置き場   今の答えを作り直せる事を確かめてから -> tables/step_tr_k06k01.csv.gz
読む足は入る時刻より前だけ(閉じた足と、始まりの時刻が入る時刻より前の1分足)。"""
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
OK, NG, UNK = "○", "×", "分からない"
LIMIT = pd.Timestamp("2024-02-01")
SHORT = (("金利", "金利"), ("中銀", "中銀の姿勢"), ("通貨の強さ", "通貨の強さ"), ("リスク", "リスクの向き"))


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m


def join(work):
    import step_ck_join3 as J
    P, ids, got, moved, bad = J.build(J.TAB)
    assert not bad, bad[:5]
    (work / "got.pkl").write_bytes(pickle.dumps((ids, got, bad))); print("join 問題0", {k: len(v) for k, v in ids.items()})


def bars(work):
    BR = load("tr_br", H / "code/step_br_check.py")
    m = BR.minutes(); m = m[m.t < LIMIT]
    H1, H4 = BR.bars(m, "H1"), BR.bars(m, "H4"); H4["w"] = BR.wilder(H4)
    (work / "bars.pkl").write_bytes(pickle.dumps((m, H1, H4))); print("1分足", len(m), "最後", m.t.max())


def n_at(b, T):
    return int(np.searchsorted(b["end"], T, "right"))


def measure(o, h, l, c, A):  # K06
    """step_fa_cols.k06_state の 58〜68 行と同じ式。足の並び(o,h,l,c)と普段の値幅 A を受ける。"""
    df = np.maximum.accumulate(h) - l; ri = h - np.minimum.accumulate(l)
    fall, rise = float(df.max()), float(ri.max()); jf, jr = int(df.argmax()), int(ri.argmax())
    state = "なし" if max(fall, rise) < 3 * A else "急落" if fall >= rise else "急騰"
    i_f, i_r = int(h[:jf + 1].argmax()), int(l[:jr + 1].argmin())
    if state != "なし" and jf == i_f == i_r == jr: state = "急落" if c[jf] < o[jf] else "急騰"
    after = bool(fall >= 3 * A and jf > jr)                     # step_ck_build 132 行(上げの後の急落)の条件の残り
    return dict(state=state, fall=round(fall / A, 2), rise=round(rise / A, 2), after=after, pips=round(100 * float(A), 1))


def clock24(H1, H4, T):
    """今の測り方: 最後に閉じた1時間足の終わりから時計の24時間。"""
    n = n_at(H1, T); last = H1["end"][n - 1]; ref = last - np.timedelta64(24, "h")
    a = int(np.searchsorted(H1["end"], ref, "right"))
    r = measure(*(H1[k][a:n] for k in "ohlc"), H4["w"][n_at(H4, ref) - 1])
    r.update(closed=n - a, forming=0, first=H1["end"][a] - np.timedelta64(1, "h"), forming_min=0)
    return r


def traded24(m, t, H1, H4, T, atr_clock=False):  # K06
    """決め21: 作りかけの1時間足(入る時刻より前の1分足)と、その前の閉じた足を合わせて24本。"""
    n = n_at(H1, T); hour = T.astype("datetime64[h]").astype("datetime64[ns]")
    i, j = int(np.searchsorted(t, hour)), int(np.searchsorted(t, T)); forming = int(j > i)
    a = n - (24 - forming)
    assert a >= 1 and (not forming or H1["end"][n - 1] <= hour)
    x = {k: H1[k][a:n] for k in "ohlc"}
    if forming:
        add = dict(o=m["o"][i], h=m["h"][i:j].max(), l=m["l"][i:j].min(), c=m["c"][j - 1])
        x = {k: np.append(x[k], add[k]) for k in "ohlc"}
    assert len(x["h"]) == 24
    # 普段の値幅: 窓の直前の1時間足が閉じた時の4時間足ATR(今の式の「窓の始まりの時点」と同じ所)
    ref = H1["end"][a - 1]
    if atr_clock: ref = H1["end"][n - 1] - np.timedelta64(24, "h")
    r = measure(*(x[k] for k in "ohlc"), H4["w"][n_at(H4, ref) - 1])
    r.update(closed=24 - forming, forming=forming, first=H1["end"][a] - np.timedelta64(1, "h"), forming_min=j - i)
    return r


def k06_answer(r, buy):  # K06
    """今の答えの付け方: 印が急落なら両方 ×。買いは、急騰の印でも下げが3倍以上で下げの方が後なら ×。ほかは ○。"""
    if r["state"] == "急落": return NG
    return NG if buy and r["state"] == "急騰" and r["after"] else OK


def k06_why(r, buy):
    head = f"取引のある24本の1時間足(閉じた{r['closed']}本+作りかけ{r['forming']}本): 下げ{r['fall']:.2f}本分・上げ{r['rise']:.2f}本分(4時間足の普段の値幅{r['pips']}pips、3本分以上で印)。"
    if r["state"] == "急落": return head + "急落の印が立つ間(買いも売りも ×)"
    if k06_answer(r, buy) == NG: return head + "上げの後の急落(買いは ×)"
    return head + ("急騰の印。急落の後ではない" if r["state"] == "急騰" else "急な動きの印は立っていない")


def mats(CK, T, sg, D):
    parts = CK.k01(T, sg, D)[1]
    return {s: ("集めていない" if parts[long][0] is None else CK.side_word(sg, parts[long][0])) for s, long in SHORT}, parts


def count(a):
    return sum(v == "味方" for v in a.values()), sum(v == "逆" for v in a.values())


def k01_answer(g, b):  # K01
    return UNK if g + b == 0 else OK if g > b else NG


def run(work):
    ids, got, _bad = pickle.loads((work / "got.pkl").read_bytes())
    m, H1, H4 = pickle.loads((work / "bars.pkl").read_bytes())
    assert m.t.max() < LIMIT
    t = m.t.values.astype("datetime64[ns]"); mm = {k: m[k].values for k in "ohlc"}
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    assert len(M) == 2892 and M.index.is_unique and pd.Timestamp(M["入る時刻_utc"].max()[:16]) < LIMIT
    CK = load("tr_checks", H.parent / "v7_checks/code/checks.py"); S2 = load("tr_s2", H / "code/step_ck_stage2.py")
    D = CK.load_daily()
    # 今の式の通貨の強さは UTC の日付。新しい式は NY の日付(ほかの式は同じ関数をそのまま使う)
    cur = D["cur"][D["cur"].date < LIMIT]; D["cur"] = cur

    def new_k01(T, sg):  # K01
        day = CK.ny_date(T); D2 = dict(D, cur=cur[cur.usable_from <= day])      # k01 の中の UTC の日付の絞りは NY の日付以上なので、この絞りだけが効く
        return mats(CK, T, sg, D2)

    out, dates, diff = [], [], collections.Counter()
    for i in M.index:
        buy = M.at[i, "向き"] == "買い"; sg = 1 if buy else -1
        T = pd.Timestamp(M.at[i, "入る時刻_utc"][:16]); T64 = np.datetime64(T, "ns")
        o = dict(id=i, 形=M.at[i, "形"], 組=M.at[i, "組_合わせ"], 向き=M.at[i, "向き"], 入る時刻_utc=str(T)[:16])
        row = {c: v.get(i, "") for c, v in got.items()}
        # ---- K06 ----
        was, new = clock24(H1, H4, T64), traded24(mm, t, H1, H4, T64)
        diff["作り直し違い K06"] += k06_answer(was, buy) != got["K06"][i]
        mark_only = NG if new["state"] == "急落" else row["K06_前"] or OK       # 別の読み: 印の行だけ替え、前の答えの中の24時間は残す
        diff["作り直し違い K06(印+前の答え)"] += (NG if was["state"] == "急落" else row["K06_前"] or OK) != got["K06"][i]
        alt = traded24(mm, t, H1, H4, T64, atr_clock=True)
        a6 = k06_answer(new, buy)
        o.update(K06_新=a6, K06_前=got["K06"][i], K06_理由=k06_why(new, buy), K06_印=new["state"], K06_下げATR=new["fall"], K06_上げATR=new["rise"],
                 K06_ATRpips=new["pips"], K06_閉じた本数=new["closed"], K06_作りかけの分=new["forming_min"], K06_窓の始まり=str(new["first"])[:16],
                 K06_前_印=was["state"], K06_前_下げATR=was["fall"], K06_前_上げATR=was["rise"], K06_前_本数=was["closed"],
                 K06_印だけ替えた時=mark_only, K06_ATRを時計24時間前にした時=k06_answer(alt, buy), K06_決め="21" if a6 != got["K06"][i] else "")
        # ---- K01 ----
        old, op = mats(CK, T, sg, D); a, p = new_k01(T, sg)
        g0, b0 = count(old); g, b = count(a)
        diff["作り直し違い K01 の4材料"] += any(old[s] != row_facts for s, row_facts in ((s, FACTS.at[i, "K01_" + s]) for s, _ in SHORT))
        diff["作り直し違い K01 の数"] += (g0, b0) != (int(row["K01_味方の数"]), int(row["K01_逆の数"]))
        diff["作り直し違い K01"] += k01_answer(g0, b0) != got["K01"][i]
        k1 = k01_answer(g, b)
        line = f"通貨の強さ: {p['通貨の強さ'][1]}" + ("" if p["通貨の強さ"][0] is None else f" → 入る向きに{a['通貨の強さ']}")
        why = row["K01_理由"]
        if p["通貨の強さ"][1] != op["通貨の強さ"][1]:
            why, n = re.subn(r"通貨の強さ: .*?(?= / リスクの向き:)", lambda _: line, why)
            if not n: why = why + " / " + line
            if k1 != got["K01"][i]: why += f"。決め22の答え: 味方{g}・逆{b}"
        day = CK.ny_date(T)
        o.update(K01_新=k1, K01_前=got["K01"][i], K01_理由=why, K01_味方の数=g, K01_逆の数=b, K01_味方の数_前=g0, K01_逆の数_前=b0,
                 K01_通貨の強さ=a["通貨の強さ"], K01_通貨の強さ_前=old["通貨の強さ"], K01_決め="22" if k1 != got["K01"][i] else "")
        # ---- 日付の一覧(新しい作り方で使った一番新しい値の日) ----
        c = cur[cur.usable_from <= day].sort_values("date"); c0 = cur[cur.usable_from <= T.normalize()].sort_values("date")
        us = D["us10"][D["us10"].index < day].index[-1]; jp = CK.jp_known(D["jp10"], day)[1]; spx = D["spx"][D["spx"].index < day].index[-1]
        fed, boj = (D[k][D[k].datetime_utc < T].datetime_utc.max() for k in ("fed", "boj"))
        ny = {k: ("" if pd.isna(v) else str(CK.ny_date(v).date())) for k, v in (("fed", fed), ("boj", boj))}
        dates.append(dict(id=i, NY日=str(day.date()), UTC日=str(T.date()), 通貨=str(c.date.max().date()), 通貨_使える日=str(c.usable_from.max().date()),
                          通貨_前=str(c0.date.max().date()), 米10年=str(us.date()), 日10年=str(jp.date()), SP500=str(spx.date()), FRB_NY日=ny["fed"], 日銀_NY日=ny["boj"]))
        o.update(K01_NY日=str(day.date()), K01_通貨の最後の日=dates[-1]["通貨"], K01_通貨の最後の日_前=dates[-1]["通貨_前"])
        # ---- K47 のファンダと、それを読む K47 の数・K48 ----
        r2 = dict(row, K01=k1, K01_味方の数=str(g), K01_逆の数=str(b))
        f0, f1 = S2.eight(row)["ファンダ"], S2.eight(r2)["ファンダ"]
        diff["作り直し違い K47_ファンダ"] += f0["a"] != got["K47_ファンダ"][i]
        diff["作り直し違い K48"] += S2.k48(row)[0] != got["K48"][i]
        for k, f in (("K47_賛成の数", S2.k47_yes), ("K47_反対の数", S2.k47_no), ("K47_分からない数", S2.k47_unknown)):
            diff["作り直し違い " + k] += f(row)[0] != got[k][i]
        for k, f in (("K47", S2.k47), ("K49", S2.k49)):          # K50 はファンダを読まない(問は支え・抵抗、上の足、ローソク足ほか)
            diff["作り直し違い " + k] += f(row)[0] != got[k][i]
            diff["決めで答えが変わる " + k] += f(r2)[0] != got[k][i]
        o.update(K47_ファンダ_新=f1["a"], K47_ファンダ_前=got["K47_ファンダ"][i], K47_ファンダ_理由=f1["why"], K47_ファンダ_決め="22" if f1["a"] != got["K47_ファンダ"][i] else "")
        for k, fn in (("K47", S2.k47), ("K48", S2.k48)):
            ans, w = fn(r2)
            o.update({f"{k}_新": ans, f"{k}_前": got[k][i], f"{k}_理由": w if (g, b) != (g0, b0) else got[f"{k}_理由"][i],
                      f"{k}_決め": "22" if ans != got[k][i] else ""})
        for k, f in (("K47_賛成の数", S2.k47_yes), ("K47_反対の数", S2.k47_no), ("K47_分からない数", S2.k47_unknown)):
            o.update({f"{k}_新": f(r2)[0], f"{k}_前": got[k][i]})
        out.append(o)
    for k, v in sorted(diff.items()): print(k, int(v))
    X, Y = pd.DataFrame(out), pd.DataFrame(dates)
    assert all(v == 0 for k, v in diff.items() if k.startswith("作り直し違い") and "印+前の答え" not in k), "今の主の答えを作り直せない"
    main = X["組"] == "主"
    print("行", len(X), "主", int(main.sum()))
    for k in ("K06", "K01", "K47_ファンダ", "K47", "K48", "K47_賛成の数", "K47_反対の数", "K47_分からない数"):
        d = X[f"{k}_新"] != X[f"{k}_前"]
        print("変わる", k, int(d.sum()), "主", int((d & main).sum()), dict(collections.Counter(zip(X[d][f"{k}_前"], X[d][f"{k}_新"]))))
        if k in ("K06", "K01", "K47_ファンダ", "K48"): print("  id", " ".join(X[d].id))
    for k in ("K06_印だけ替えた時", "K06_ATRを時計24時間前にした時"):
        d = X[k] != X["K06_前"]; print("別の読み", k, "前と違う", int(d.sum()), "主", int((d & main).sum()), " 新と違う", int((X[k] != X["K06_新"]).sum()))
    d = X["K06_印"] != X["K06_前_印"]; print("K06 印が変わる", int(d.sum()), "主", int((d & main).sum()))
    d = (X["K06_下げATR"] != X["K06_前_下げATR"]) | (X["K06_上げATR"] != X["K06_前_上げATR"]); print("K06 値が変わる", int(d.sum()))
    print("通貨の強さの向きが変わる", int((X["K01_通貨の強さ"] != X["K01_通貨の強さ_前"]).sum()), "使う最後の日が変わる", int((Y["通貨"] != Y["通貨_前"]).sum()), "NY日とUTC日が違う", int((Y.NY日 != Y.UTC日).sum()))
    for k in ("通貨", "通貨_使える日", "米10年", "日10年", "SP500", "FRB_NY日", "日銀_NY日"):
        v = Y[k]; after = (v > Y.NY日) & (v != ""); same = v == Y.NY日
        print(f"日付 {k}: NY日より後 {int(after.sum())} 同じ日 {int(same.sum())}", " ".join(Y[same].id[:8]) if same.any() and k != "通貨_使える日" else "")
        if k != "通貨_使える日": assert not after.any()
    assert (Y["通貨"] < Y.NY日).all()
    head = ("# 実験。観測専用 / 売買未使用。決め21(K06: 取引のある24本の1時間足。作りかけを含む)と決め22(K01: 通貨の強さも NY の日付で前の日まで)を当てた列。"
            "_前 = 今の主の答え(作り直して違い0)。_決め = 答えが変わった行の決めの番号。K47・K48 は通貨の強さを読むので一緒に作り直した。"
            "K06_印だけ替えた時・K06_ATRを時計24時間前にした時 は別の読み(比べる列)。作り方 code/step_tr_k06k01.py。勝ち負けは無い。\n")
    (TAB / "step_tr_k06k01.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    (work / "dates.csv").write_text(Y.to_csv(index=False))
    print("書いた", len(X))


FACTS = None
if __name__ == "__main__":
    cmd, work = sys.argv[1], Path(sys.argv[2]); work.mkdir(parents=True, exist_ok=True)
    if cmd == "run": FACTS = pd.read_csv(TAB / "step_k47_facts.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    dict(join=join, bars=bars, run=run)[cmd](work)
