"""実験。観測専用 / READY通知不可 / 売買未使用。手順BH(1〜3): req45 の抜けを列にする(K08・K01・K05・K06)。
行は消さない・止める条件は足さない・前の列は変えない・勝ち負けは計算しない。その行の時刻までに閉じた足だけ。
python -B step_bh_table.py part DIR i n   -> DIR/p{i}.pkl
python -B step_bh_table.py merge DIR n    -> tables/step_bh_table.csv.gz と step_bh_counts.csv
python -B step_bh_table.py cut DIR [i n]  -> 30行: 時刻より後の1分足を消して作り直し、足から作った列が同じか"""
import importlib.util
import pickle
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


F = _load("v7bhF", HERE / "code/step_bf_check.py")
S, read, np, pd, M = F.S, F.read, F.np, F.pd, F.M
CACHE = "/tmp/claude-0/s/297670254253/scratchpad/stepl"          # 1分足の控え(読むだけ)。2024-02-01 より前だけ
TFS = (("w", "W"), ("d", "D"), ("h4", "H4"), ("h1", "H1"))
WORD = {1: "上", -1: "下", 0: "様子見"}
SHAPE = {1: "上", -1: "下", 0: "レンジ・崩れ"}
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BH(1〜3)。右の列は記録で、止める条件ではない。勝ち負けは計算していない。\n"
        "# AIの仮: _fs=流れか形のどちらかが逆なら逆。_flow=流れだけ。日足レンジ=流れが様子見か形がレンジ・崩れ。\n"
        "# AIの仮: 3日・5日=直前の閉じた1時間足72本・120本。下げ=高値の後の安値。大下げ=日足ATR(窓の前)の2倍以上/3倍以上の2通り。\n")


def daily_atr(d, T):
    """step_ba2_table.daily_atr と同じ式(T までに閉じた日足)"""
    n = d.n_at("D", T); o, h, l, c = (v[max(0, n - 300):n] for v in d.arr["D"])
    return float(np.asarray(read.upper.gen.atr(pd.DataFrame(dict(o=o, h=h, l=l, c=c))))[-1])


def bar_cols(d, T, sg):  # K08 K11 K12
    """足から作る列(K08 の向きと 3日・5日の下げ)"""
    o = {}; view, shape = {}, {}
    held = read.h4_held(d)
    for k, tf in TFS:
        i = d.n_at(tf, T) - 1
        view[tf] = int(read.view_series(d, tf, held if tf == "H4" else read.flow_series(d, tf))[0][i])
        shape[tf] = int(read.shape_info(d, T, tf)[0])
    R = dict(shape=shape, flow_h4_held=int(held[0][d.n_at("H4", T) - 1]))
    if read.conflict_h4(d, T, R): view["H4"] = 0
    for k, tf in TFS: o[f"k08_{k}_flow"], o[f"k08_{k}_shape"] = WORD[view[tf]], SHAPE[shape[tf]]
    opp = lambda tf, fs: view[tf] == -sg or (fs and shape[tf] == -sg)
    o["k08_opp_n_flow"] = sum(opp(tf, False) for _, tf in TFS)
    o["k08_opp_n_fs"] = sum(opp(tf, True) for _, tf in TFS)
    o["k08_neutral_n"] = sum(view[tf] == 0 for _, tf in TFS)
    rng = view["D"] == 0 or shape["D"] == 0
    for fs, name in ((True, "fs"), (False, "flow")):
        if rng: ok = view["H4"] == sg and not opp("H4", fs)                       # M162・M164
        else: ok = not opp("D", fs) and not opp("H4", fs) and sg in (view["D"], view["H4"])
        o[f"K08_strict_{name}"] = "○" if ok else "×"
        o[f"K08_w_{name}"] = "○" if ok and not opp("W", fs) else "×"
    # 3日・5日の下げ
    h, l = d.arr["H1"][1], d.arr["H1"][2]; n = d.n_at("H1", T)
    for days, bars in ((3, 72), (5, 120)):
        hs, ls = h[n - bars:n], l[n - bars:n]
        fall = float(np.max(np.maximum.accumulate(hs) - ls))
        t0 = d.end["H1"][n - bars - 1]                                            # 窓の直前の1時間足が閉じた時刻
        atr = daily_atr(d, t0)
        o[f"k06_fall{days}d_pips"] = round(100 * fall, 1); o[f"k06_fall{days}d_datr"] = round(fall / atr, 2)
        for x in (2, 3): o[f"k06_big{days}d_x{x}"] = "大下げ" if fall / atr >= x else "なし"
    return o


def base():
    A = F.both()
    bg = pd.read_csv(TAB / "step_bg_table.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "K05_2y"])
    bf = pd.read_csv(TAB / "step_bf2_table.csv.gz", skiprows=2, dtype=str, keep_default_na=False, usecols=["id", "K06_now_state"])
    return A.merge(bg, on="id", how="left", validate="one_to_one").merge(bf, on="id", how="left", validate="one_to_one")


# K01 の答え(向き)を作る
def text_cols(r):
    """前の列の文から作る列(K01・K05・K06の24時間の印)"""
    o = {}
    parts = re.split(r" / (?=中銀の姿勢:|通貨の強さ:|リスクの向き:)", r["K01_why"].split("。集めていない: ")[0])
    assert len(parts) == 4, r["id"]
    good = sum("入る向きに味方" in p for p in parts); bad = sum("入る向きに逆" in p for p in parts)
    for name, p in zip(("rate", "cb", "fx", "risk"), parts):
        o[f"k01_{name}"] = "合う" if "入る向きに味方" in p else "逆" if "入る向きに逆" in p else "分からない"
    o.update(k01_agree_n=good, k01_against_n=bad, k01_unknown_n=4 - good - bad,
             K01_agree="分からない" if good + bad == 0 else "○" if good > bad else "×")
    o["K05_yen_flag"] = "円の組・発言の記録なし" if r["K05_2y"] == "分からない" else ""
    st = r["K06_now_state"]
    o["k06_24h"] = st
    o["k06_crash_mark"] = "急落中" if st == "急落" else ""
    return o


def row(d, r):
    T = np.datetime64(r["time_utc"], "ns"); sg = 1 if r["side"] == "買い" else -1
    o = dict(id=r["id"], time_utc=r["time_utc"], side=r["side"], K08_orig=r["K08"])
    b = bar_cols(d, T, sg)
    # 前の K07・K08 の文と、読んだ向きが同じかを確かめる
    assert "4つの足の流れ: " + " ".join(f"{j}{b[f'k08_{k}_flow']}" for j, k in (("週", "w"), ("日", "d"), ("4時間", "h4"), ("1時間", "h1"))) == r["K07_why"], (r["id"], r["K07_why"], b)
    v = {k: {"上": 1, "下": -1}.get(b[f"k08_{k}_flow"], 0) for k in ("d", "h4")}
    s = {k: {"上": 1, "下": -1}.get(b[f"k08_{k}_shape"], 0) for k in ("d", "h4")}
    again = v["h4"] == sg if (v["d"] == 0 or s["d"] == 0) and v["h4"] != 0 else all(v[k] != -sg and s[k] != -sg for k in ("d", "h4"))
    assert ("○" if again else "×") == r["K08"], (r["id"], b)
    o.update(b); o.update(text_cols(r)); return o


def part(folder, i, n):
    d = F.load(CACHE); A = base(); rows = [row(d, r) for r in A.to_dict("records")[i::n]]
    (Path(folder) / f"p{i}.pkl").write_bytes(pickle.dumps(rows)); print("part", i, len(rows))


def merge(folder, n):
    rows = [x for i in range(n) for x in pickle.loads((Path(folder) / f"p{i}.pkl").read_bytes())]
    order = {v: k for k, v in enumerate(base().id)}; rows.sort(key=lambda x: order[x["id"]])
    T = pd.DataFrame(rows); assert len(T) == 9585 and T.id.is_unique
    with open(TAB / "step_bh_table.csv.gz", "wb") as f:
        import gzip
        f.write(gzip.compress((HEAD + T.to_csv(index=False)).encode("utf-8"), mtime=0))
    cols = [c for c in T.columns if c.startswith(("K08", "K01", "K05", "k06_big", "k06_crash", "k06_24h", "k01_", "k08_opp", "k08_neutral"))]
    out = [dict(column=c, value=v if v != "" else "(空)", rows=int(k)) for c in cols for v, k in T[c].value_counts().sort_index().items()]
    pd.DataFrame(out).to_csv(TAB / "step_bh_counts.csv", index=False)
    for c in cols: print(c, T[c].value_counts().to_dict())
    print("K08○→strict_fs×", ((T.K08_orig == "○") & (T.K08_strict_fs == "×")).sum(), "K08×→strict_fs○", ((T.K08_orig == "×") & (T.K08_strict_fs == "○")).sum(),
          "K08○→strict_flow×", ((T.K08_orig == "○") & (T.K08_strict_flow == "×")).sum(), "K08×→strict_flow○", ((T.K08_orig == "×") & (T.K08_strict_flow == "○")).sum())


def cut(folder, i=0, n=1):
    m1, c = S.load(CACHE); d = read.prep(c); assert str(m1.t.max()) < "2024-02-01"
    A = base(); pick = A.iloc[np.sort(np.random.RandomState(20270105).choice(len(A), 30, replace=False))]
    bad = []
    for r in pick.to_dict("records")[i::n]:
        T = pd.Timestamp(r["time_utc"]); sg = 1 if r["side"] == "買い" else -1; t = np.datetime64(T, "ns")
        full = bar_cols(d, t, sg)
        m2 = m1[m1.t < T].reset_index(drop=True); c2 = read.v5.C(m2, T); got = bar_cols(read.prep(c2), t, sg)
        diff = {k: (full[k], got[k]) for k in full if str(full[k]) != str(got[k])}
        if diff: bad.append((r["id"], diff))
    print("時刻で切った確かめ", len(pick.iloc[i::n]), "行(30行の分け", i, ")。違う行", len(bad), bad[:5])


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "part": part(a[2], int(a[3]), int(a[4]))
    elif a[1] == "merge": merge(a[2], int(a[3]))
    else: cut(a[2], int(a[3]), int(a[4])) if len(a) > 3 else cut(a[2])
