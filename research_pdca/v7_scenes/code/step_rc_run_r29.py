"""実験。観測専用 / READY通知不可 / 売買未使用。手順RC3: 王道を 1 回数えた後に、比べる形を主と並べる(PREREG_ROYAL1.md 追記 16(イ)・17・22)。
本物: python -B step_rc_run_r29.py        (門 3 つと tables/ROYAL1_RESULT.json が無ければ、値動きを開く前に止まる)
作り物: python -B step_rc_run_r29.py --作り物 X.csv --出力 DIR   (X と DIR は repo の外だけ。場面の id は SYN で始まる物だけ)
下見: python -B step_rc_run_r29.py prices     (値段の表が組めるかだけ。勝ち負けは読まない)
試し: python -B step_rc_run_r29.py test       (手で作った値段と、わざと間違えた入力)
比べる数 = 降り方 9(xB・xC・xD × 入り直し 3)+ 値段の形 9(s6_old を含む)= 18(AI の決め)。
追記 29(この版 _r29 だけの直し): e0・e1 は e2 より前に入る回が多く、主は「後で e2 が来た場面」だけなので、主と同じ場面での差は出さない・回もたどらない。
「先の足が混じる。判定しない」と書き、主より前に入った回の数だけを書く(e2 が来なかった場面も入れた比べは、その場面の絵を AI 本人が見終わるまで出さない)。
値動きで比べるのは 16(降り方 9 + 値段の形 7)。前の版 step_rc_run.py は e0・e1 の差を出すので、本物では使わない。
2 倍以上が × の行は、その形では見送りなので比べる場面に入れない(数は書く)。
その形だけの組(追記 16(ア))は、入る回数と幅(損・利のまん中)だけ。重ねの場面の値段が無い値段の形は出せない(そう書く)。"""
import importlib.util
import os
import sys
import tempfile
import types
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
TAB = FOLDER / "tables"
import importlib.util as _ilu
_sp_bn = _ilu.spec_from_file_location("rc_run_r29_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = _ilu.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)
sys.path.insert(0, str(ROOT / "scripts"))
TABLE_FORMS = ("s5", "s6b", "s6h", "t7", "t9", "円の節目", "e0", "e1")      # step_rc2_forms・step_rc3_s6h の表にある形
PRICE_FORMS = TABLE_FORMS + ("s6_old",)                                       # s6_old は主の表の 損切り_前 から作る
HELD = ("e0", "e1")                                          # 追記 29: 差を出さない形
COMPARE_FORMS = tuple(f for f in PRICE_FORMS if f not in HELD)
HELD_NOTE = "先の足が混じる。判定しない"
EXIT_FORMS = [(m, n) for m in ("xB", "xC", "xD") for n in ("無し", "hold", "same")]
NEED = ["id", "形", "入り直し", "何回目", "入った時刻", "入った値段", "損切り", "R"]


def stop_if(bad, message):
    if bad: raise SystemExit("止まる: " + message)


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, FOLDER / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def rd(p): return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")


def price_rows(M, tables):
    """M = 主の行。tables = step_rc2_forms と step_rc3_s6h をつないだ表。-> ({形: forms に渡す行}, [形ごとの数])"""
    stop_if(M.id.duplicated().any(), "主の表に同じ id が 2 つ")
    stop_if(set(tables.形) != set(PRICE_FORMS), f"形の名前が決めた 9 つと違う {sorted(set(tables.形) ^ set(PRICE_FORMS))}")
    stop_if(tables.duplicated(["id", "形"]).any(), "同じ場面・同じ形が 2 行")
    main = M.set_index("id"); out, info = {}, []
    stop_if(not set(tables.id) <= set(main.index), "値段の表に、主に無い場面がある")
    for f in PRICE_FORMS:
        g = tables[tables.形 == f]
        stop_if(len(g) != len(main), f"{f}: 主の場面が全部そろっていない {len(g)}/{len(main)}")
        m = main.loc[g.id]
        stop_if((g.向き.values != m.向き.values).any(), f"{f}: 向きが主と違う")
        full = g[g.作れない理由 == ""]; mf = main.loc[full.id]; s = np.where(full.向き == "買い", 1, -1)
        stop_if((full[["入る時刻_utc", "入る値段", "損切り", "利確"]] == "").any().any(), f"{f}: 作れない理由が空なのに値段が無い")
        E, st, tp = (full[k].astype(float).values for k in ("入る値段", "損切り", "利確"))
        stop_if((s * (E - st) <= 0).any() or (s * (tp - E) <= 0).any(), f"{f}: 損切り・利確の向きが逆")
        two = s * (tp - E) >= 2 * s * (E - st) - 1e-6
        stop_if((two != (full["2倍以上"] == "○").values).any(), f"{f}: 2倍以上の印が値段と合わない")
        same = {"入る値段": abs(E - mf.入る値段.astype(float).values) < 5e-4, "損切り": abs(st - mf.損切り.astype(float).values) < 5e-4,
                "利確": abs(tp - mf.利確.astype(float).values) < 5e-4, "入る時刻_utc": full.入る時刻_utc.str[:16].values == mf.入る時刻_utc.str[:16].values}
        said = full.主と違う所.values
        for k, eq in same.items():
            stop_if(any((k in t.split("・")) == bool(e) for t, e in zip(said, eq)), f"{f}: 「主と違う所」の {k} が今の主の表と合わない(表が古い)")
        use = full[two]
        out[f] = use[["id", "向き", "入る時刻_utc", "入る値段", "損切り", "利確"]].assign(形=mf.形.values[two])
        info.append(dict(形=f, 主の場面=len(main), 作れない=int((g.作れない理由 != "").sum()), 二倍に足りず見送り=int((~two).sum()), 比べる行=len(use),
                         損切り幅pips中央=round(float(np.median(100 * np.abs(E - st)[two])), 1) if len(use) else None))
    return out, info


def old_rows(M):
    """s6_old(前の損切り)。入る所・利確は主のまま。損切り_前 が空の行は直していないので主と同じ。"""
    stop_if("損切り_前" not in M.columns, "主の表に 損切り_前 が無い")
    st = M.損切り_前.where(M.損切り_前 != "", M.損切り); s = np.where(M.向き == "買い", 1, -1)
    E, o, tp = (pd.to_numeric(x).values.astype(float) for x in (M.入る値段, st, M.利確))
    bad = s * (E - o) <= 0; two = s * (tp - E) >= 2 * s * (E - o) - 1e-6
    diff = np.abs(o - M.損切り.astype(float).values) > 5e-4
    return pd.DataFrame({"id": M.id.values, "形": "s6_old", "向き": M.向き.values, "入る時刻_utc": M.入る時刻_utc.values, "入る値段": M.入る値段.values, "損切り": st.values,
                         "利確": M.利確.values, "2倍以上": np.where(bad, "", np.where(two, "○", "×")), "主と違う所": np.where(diff, "損切り", ""),
                         "作れない理由": np.where(bad, "前の損切りが反対側に無い", "")})


def early_counts(M, tables):
    """追記 29:e0・e1 の入る時刻と主(e2)の入る時刻の前後を数えるだけ。値段と結果は使わない。M = 主の行。"""
    main = M.set_index("id")["入る時刻_utc"].str[:16]; out = []
    for f in HELD:
        g = tables[(tables.形 == f) & (tables.入る時刻_utc != "")]
        t = g.入る時刻_utc.str[:16].values; m = main.loc[g.id].values; before = t < m
        out.append(dict(形=f, 主の場面=len(main), 入る所がある回=len(g), 主より前=int(before.sum()), 主より前で2倍以上=int((before & (g["2倍以上"] == "○").values).sum()),
                        主と同じ時刻=int((t == m).sum()), 主より後=int((t > m).sum())))
    return pd.DataFrame(out)


def own_groups(A, X, prices, order, hold):
    """追記 16(ア):その形だけで「2倍以上」と「持っている間は同じ向きに入らない」を当てた組の、入る回数と幅。勝ち負けは出さない。
    A = 主と重ねの全部の場面。X = A の降り方の回(forms の出す表)。prices = {値段の形: その形の行(2倍以上だけ)と、その xA の回}。"""
    def one(form, name, rows, legs):
        g = legs.groupby("id"); out_t = g["出た時刻"].agg(lambda v: "9999" if (v == "").any() else max(v))
        res = rows[rows.id.isin(out_t.index)]; res = pd.DataFrame(dict(id=res.id.values, 向き=res.向き.values, 入る時刻=res.入る時刻_utc.str[:16].values, 出た時刻=out_t.loc[res.id].values))
        keep = hold(res, order); z = rows.set_index("id").loc[keep]
        E, st, tp = (z[c].astype(float).values for c in ("入る値段", "損切り", "利確"))
        return dict(形=form, 入り直し=name, 入る回数=len(keep), 損切り幅pips中央=round(float(np.median(100 * np.abs(E - st))), 1) if keep else None,
                    利確幅pips中央=round(float(np.median(100 * np.abs(tp - E))), 1) if keep else None, 備考="")
    out = [one(m, n, A, X[(X["形"] == m) & (X["入り直し"] == n)]) for m, n in EXIT_FORMS]
    for f in PRICE_FORMS:
        if f in prices: out.append(one(f, "無し", *prices[f]))
        else: out.append(dict(形=f, 入り直し="無し", 入る回数=None, 損切り幅pips中央=None, 利確幅pips中央=None, 備考="出せない:値段の表に重ねの場面の行が無い"))
    return pd.DataFrame(out)


def all_forms(R, M, prices, G, B, E2, lines, trades):
    """主は降り方 10 通り(xA を ROYAL1 の数えた表と照らす)。値段の形は xA だけで、形の名前に付け替える。"""
    X = [R.forms(M, G, B, E2, lines, trades)]
    for f in COMPARE_FORMS:
        x = R.forms(prices[f], G, B, E2, lines, only=("xA",)); x["形"] = f; X.append(x)
    return pd.concat(X, ignore_index=True)


def check_X(X):
    stop_if([c for c in NEED if c not in X.columns], f"列が足りない {[c for c in NEED if c not in X.columns]}")
    stop_if(X.duplicated(["id", "形", "入り直し", "何回目"]).any(), "同じ回が 2 行")
    stop_if(X["形"].isin(HELD).any(), f"追記 29: {'・'.join(HELD)} は{HELD_NOTE}。回の表に入れない")
    keys = set(X[["形", "入り直し"]].itertuples(index=False, name=None))
    want = {("xA", "無し")} | set(EXIT_FORMS) | {(f, "無し") for f in COMPARE_FORMS}
    stop_if(("xA", "無し") not in keys, "主(xA)が無い")
    stop_if(not keys <= want, f"決めた 16 の形に無い形がある {sorted(keys - want)}")


def report(R, X, marks, info, fake, boot=10000, own=None, early=None):
    check_X(X)
    C = R.compare(X, marks, boot=boot)
    have = set(zip(C.形, C.入り直し)); missing = [k for k in EXIT_FORMS + [(f, "無し") for f in COMPARE_FORMS] if k not in have]
    n = lambda v, f="{:+.3f}": "-" if v is None or pd.isna(v) else f.format(v)
    L = ([] if not fake else ["##########  作り物  ##########  本物の勝ち負けではない  ##########", ""])
    L += ["比べる形(追記 16(イ)・17・22・27)。主と同じ場面だけ。1 場面の R の差。差と幅を並べるだけで、良い形を選んで主にしない。",
          "幅(90%)は日と 4 週のまとまりを選び直した広い方。全体 20 週・各年 30 場面に足りなければ「足りない」。",
          "入り直し 3 通り:無し/hold = 入り直した後は損切り・利確まで持つ/same = 入り直した後も同じ形で降りる。", ""]
    for r in C.to_dict("records"):
        width = "足りない" if r["足りない"] else f"{n(r['幅下'])}〜{n(r['幅上'])}"
        L.append(f"[{r['形']} {r['入り直し']}] 同じ場面 {r['同じ場面']}(2022 {r['場面2022']} / 2023 {r['場面2023']}) 平均R 主 {n(r['主の平均R'])} → {n(r['その形の平均R'])} 差 {n(r['差R'])}"
                 f"(2022 {n(r['差2022'])} / 2023 {n(r['差2023'])}) 差の90%幅 {width}")
        L.append(f"    損切り 3pips 未満 {r['損切り3pips未満の場面']} 場面。除くと 主 {n(r['それを除いた主の平均R'])} → {n(r['それを除いたその形の平均R'])} 差 {n(r['それを除いた差R'])}")
    L += [f"[{a} {b}] 比べる場面が無い" for a, b in missing]
    L += ["", f"入り方 {'・'.join(HELD)}(追記 29): {HELD_NOTE}。差は出さない。主より前に入った回の数だけ。",
          "(e2 が来なかった場面も入れて主を「入らない = 0」とした比べは、その場面の絵を見終わるまで出さない)"]
    if early is not None: L.append(early.to_string(index=False))
    info = None if info is None else [r for r in info if r["形"] not in HELD]
    if info: L += ["", "値段の形の行の数(主の場面の中):", pd.DataFrame(info).to_string(index=False)]
    if own is not None: L += ["", "その形だけで組んだ組(追記 16(ア))。入る回数と幅だけ。勝ち負けは出さない。", own.to_string(index=False)]
    if fake: L += ["", "##########  作り物  ##########"]
    return "\n".join(L) + "\n", C


def outside(p):
    p = Path(p).resolve()
    stop_if(p == ROOT or ROOT in p.parents, f"作り物は repo の中に置けない・書けない {p}")
    return p


def run_fake(src, out):
    src, out = outside(src), outside(out)
    X = rd(src); check_X(X)
    stop_if(not X.id.str.startswith("SYN").all(), "作り物の道には SYN で始まる id だけ(本物の場面は渡せない)")
    for c in ("R", "入った値段", "損切り"): X[c] = pd.to_numeric(X[c].replace("", np.nan))
    R = _load("rcr_forms", "step_rc_forms.py")
    text, C = report(R, X, pd.DataFrame(dict(id=X.id.unique())), None, fake=True, boot=2000)
    out.mkdir(parents=True, exist_ok=True); (out / "SAKUMONO_COMPARE.txt").write_text(text, encoding="utf-8"); C.assign(作り物="作り物").to_csv(out / "SAKUMONO_COMPARE.csv", index=False)
    print(text)


def tables_now():
    M = rd(TAB / "step_dw7_main.csv.gz"); M = M[M.組_合わせ == "主"]
    T = pd.concat([rd(TAB / "step_rc2_forms.csv.gz"), rd(TAB / "step_rc3_s6h.csv.gz")], ignore_index=True)
    return M, pd.concat([T[T.形 != "s6_old"], old_rows(M)], ignore_index=True).fillna("")


def run_real():
    os.chdir(ROOT)
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    import conditions_gate
    import looked_gate
    conditions_gate.require(FOLDER)
    import table_gate
    RC = _load("rcr_rc", "royal_count.py"); table_gate.require(FOLDER, RC.TABLE, RC.must())
    BN.check_counted(TAB)
    D7 = rd(TAB / "step_dw7_main.csv.gz")
    names = list(D7.id[D7["形"].isin(["e2", "c_cf"]) & D7["組_合わせ"].isin(["主", "重ね"])]); looked_gate.require(FOLDER, names)
    res, trd = TAB / "ROYAL1_RESULT.json", TAB / "ROYAL1_TRADES.csv.gz"
    stop_if(not res.exists() or not trd.exists(), "王道を 1 回数えた後だけ(tables/ROYAL1_RESULT.json と ROYAL1_TRADES.csv.gz が要る)")
    outs = [TAB / "ROYAL1_COMPARE.txt", TAB / "ROYAL1_COMPARE.csv", TAB / "ROYAL1_COMPARE_legs.csv.gz"]
    stop_if(any(p.exists() for p in outs), "比べる形はもう 1 回出してある")
    M, T = tables_now(); prices, info = price_rows(M, T)
    R = _load("rcr_forms", "step_rc_forms.py"); D = _load("rcr_eng1", "royal_engine_by_designer.py"); E2 = _load("rcr_eng2", "step_ed_engine.py")
    m1, _ = D.load(); trades = rd(trd); trades = trades[trades.id.isin(M.id)]
    G, B = D.Engine(), E2.Bars(m1)
    X = all_forms(R, M, prices, G, B, E2, R.make_lines(M), trades)
    A = D7[D7["形"].isin(["e2", "c_cf"]) & D7["組_合わせ"].isin(["主", "重ね"])]
    XA = R.forms(A, G, B, E2, R.make_lines(A), only=("xB", "xC", "xD"))
    old = old_rows(A); old = old[(old.作れない理由 == "") & (old["2倍以上"] == "○")]
    own = own_groups(A, XA, {"s6_old": (old, R.forms(old, G, B, E2, R.make_lines(A[A.id.isin(old.id)]), only=("xA",)))}, RC.orders(), RC.hold)
    text, C = report(R, X, M[["id"]], info, fake=False, own=own, early=early_counts(M, T))
    X.to_csv(outs[2], index=False, compression="gzip"); C.to_csv(outs[1], index=False); outs[0].write_text(text, encoding="utf-8"); print(text)


def prices_only():
    M, T = tables_now(); _p, info = price_rows(M, T); print(pd.DataFrame([r for r in info if r["形"] not in HELD]).to_string(index=False))
    print(f"{'・'.join(HELD)}(追記 29: {HELD_NOTE}。数だけ)"); print(early_counts(M, T).to_string(index=False))


def test():
    ng = 0
    def must_stop(label, f):
        nonlocal ng
        try: f(); ng += 1; print("違 止まらない:", label)
        except SystemExit as e: print("合 止まる:", label, "|", str(e)[:70])
    M, T = tables_now(); price_rows(M, T)
    def bad(col, val, cond):
        t = T.copy(); i = t.index[cond(t)][0]; t.loc[i, col] = val(t.loc[i]); return lambda: price_rows(M, t)
    full = lambda t: (t.作れない理由 == "") & (t.形 == "t7")
    must_stop("向きが逆の行", bad("向き", lambda r: "売り" if r.向き == "買い" else "買い", full))
    must_stop("値段が空", bad("利確", lambda r: "", full))
    must_stop("2倍の印がうそ", bad("2倍以上", lambda r: "×" if r["2倍以上"] == "○" else "○", full))
    wide = lambda t: full(t) & (t["2倍以上"] == "○") & (t.主と違う所 == "")      # 利確を 2pips 遠くする(2倍の印は変わらない)
    must_stop("古い表(利確が主と違うのに書いていない)", bad("利確", lambda r: str(float(r.利確) + (.02 if r.向き == "買い" else -.02)), wide))
    must_stop("1 行抜け", lambda: price_rows(M, T.drop(T.index[0])))
    must_stop("形が 1 つ無い", lambda: price_rows(M, T[T.形 != "s6h"]))
    must_stop("s6_old が無い", lambda: price_rows(M, T[T.形 != "s6_old"]))
    must_stop("損切り_前 の列が無い", lambda: old_rows(M.drop(columns="損切り_前")))
    must_stop("同じ行が 2 回", lambda: price_rows(M, pd.concat([T, T.iloc[:1]])))
    # 手で作った値段:主と値段の形を本物と同じ道で通す
    fake_gate = types.ModuleType("study_gate"); fake_gate.require = lambda *_: None; fake_gate.SYNTHETIC_ONLY = True; sys.modules["study_gate"] = fake_gate
    R = _load("rcr_forms_t", "step_rc_forms.py"); RC = _load("rcr_rc_t", "royal_count.py")
    base = {"n": 60, 20: (100.0, 100.05, 99.80, 100.0), 40: (100.0, 100.05, 99.99, 100.0), 41: (100.0, 100.01, 99.90, 99.90), 42: (99.90, 99.96, 99.90, 99.95), "flat": 99.97, 50: (99.97, 100.65, 99.96, 99.97)}
    G, B, E2 = R.engines(R.synth(base)); t = "2022-03-01T03:20"
    m = pd.DataFrame([dict(id="SYN1", 形="e2", 向き="買い", 入る時刻_utc=t, 入る値段="100.010", 損切り="99.800", 利確="100.600")])
    prices = {f: m.copy() for f in PRICE_FORMS}; prices["s6h"] = m.assign(損切り="99.750"); line = {"SYN1": lambda _t: 99.95}
    X = all_forms(R, m, prices, G, B, E2, line, RC.trades(m, G, B, E2))
    ok = len(X[(X.形 == "s6h")]) == 1 and abs(float(X[X.形 == "s6h"].R.iloc[0]) - 59 / 26) < 1e-6 and abs(float(X[(X.形 == "xA")].R.iloc[0]) - 59 / 21) < 1e-6
    ng += not ok; print("合" if ok else "違", "手の答え: 主 R=59/21、損切りだけ広い s6h R=59/26")
    # s6_old の手の例:前の損切り 99.750 → 2倍以上 ○((100.600−100.010)=59 ≥ 2×26)。99.600 → ×(59 < 82)。空は主と同じ
    o = old_rows(pd.concat([m.assign(損切り_前="99.750"), m.assign(id="SYN2", 損切り_前="99.600"), m.assign(id="SYN3", 損切り_前="")], ignore_index=True))
    ok = list(o["2倍以上"]) == ["○", "×", "○"] and list(o.損切り) == ["99.750", "99.600", "99.800"] and list(o.主と違う所) == ["損切り", "損切り", ""]
    ng += not ok; print("合" if ok else "違", "手の答え: s6_old の損切りと 2 倍の印")
    # (ア)の手の例:①00:00→01:00 ②00:30(①を持っているので入らない)③01:00(出た分と同じ分=まだ持つ)④01:01→まだ ⑤02:00(④を持っている)⑥売り 00:30 は入る → 入る 3 回(①④⑥)
    t = lambda h: "2022-03-01T" + h
    A = pd.DataFrame([dict(id=f"SYN{k}", 向き=v, 入る時刻_utc=t(a), 入る値段="100.000", 損切り=st, 利確="100.600" if v == "買い" else "99.400") for k, v, a, st in
                      ((1, "買い", "00:00", "99.900"), (2, "買い", "00:30", "99.800"), (3, "買い", "01:00", "99.800"), (4, "買い", "01:01", "99.700"), (5, "買い", "02:00", "99.800"), (6, "売り", "00:30", "100.200"))])
    out_t = {"SYN1": t("01:00"), "SYN2": t("00:45"), "SYN3": t("01:30"), "SYN4": "", "SYN5": t("03:00"), "SYN6": t("00:50")}
    legs = pd.DataFrame([dict(id=i, 形=mm, 入り直し=nn, 出た時刻=v) for i, v in out_t.items() for mm, nn in EXIT_FORMS])
    own = own_groups(A, legs, {}, dict.fromkeys(out_t, 0), RC.hold); a = own.iloc[0]
    ok = len(own) == 18 and a.入る回数 == 3 and a.損切り幅pips中央 == 20.0 and a.利確幅pips中央 == 60.0 and own.備考.str.startswith("出せない").sum() == 9
    ng += not ok; print("合" if ok else "違", "手の答え: (ア)入る 3 回・損切り中央 20・利確中央 60", "" if ok else a.to_dict())
    z = old_rows(m.assign(損切り_前="99.750")); Xs = R.forms(m, G, B, E2, line, only=("xB", "xC", "xD")); legs = R.forms(z, G, B, E2, line, only=("xA",))
    w = own_groups(m, Xs, {"s6_old": (z, legs)}, {"SYN1": 0}, RC.hold).set_index(["形", "入り直し"])
    ok = w.at[("s6_old", "無し"), "入る回数"] == 1 and w.at[("s6_old", "無し"), "損切り幅pips中央"] == 26.0 and w.at[("xB", "same"), "入る回数"] == 1 and w.at[("xB", "same"), "利確幅pips中央"] == 59.0
    ng += not ok; print("合" if ok else "違", "手の答え: (ア)を値段の道具から作る道(s6_old 損切り 26pips、利確 59pips)")
    must_stop("数えた表と xA が違う", lambda: all_forms(R, m, prices, G, B, E2, line, RC.trades(m, G, B, E2).assign(理由="損切り")))
    # 作り物の道
    d = Path(tempfile.mkdtemp(dir="/tmp/claude-0/s/297670254253/scratchpad/ixf_mirror19"))
    rows = []
    for k in range(80):
        when = (pd.Timestamp("2022-03-01 10:00") if k < 40 else pd.Timestamp("2023-03-01 10:00")) + pd.Timedelta(days=(k % 40) * 4)      # 追記 27:週が 20 以上要る
        for f, r in (("xA", -1.0 + 2 * (k % 2)), ("s6h", -.5 + 2 * (k % 2)), ("t7", -1.0 + 2 * (k % 2))):
            rows.append(dict(id=f"SYN{k}", 形=f, 入り直し="無し", 何回目=1, 入った時刻=str(when), 入った値段=100.0, 損切り=99.98 if k < 3 else 99.9, R=r))
    F = pd.DataFrame(rows); F.to_csv(d / "x.csv", index=False); run_fake(d / "x.csv", d / "out")
    C = pd.read_csv(d / "out/SAKUMONO_COMPARE.csv").set_index("形")
    ok = abs(C.at["s6h", "差R"] - .5) < 1e-9 and abs(C.at["s6h", "幅下"] - .5) < 1e-9 and abs(C.at["s6h", "幅上"] - .5) < 1e-9 and C.at["t7", "差R"] == 0 and "判定" not in C.columns and C.at["s6h", "損切り3pips未満の場面"] == 3
    ng += not ok; print("合" if ok else "違", "作り物の手の答え")
    must_stop("作り物が repo の中", lambda: run_fake(TAB / "step_rc_sources.csv", d / "o"))
    must_stop("出力が repo の中", lambda: run_fake(d / "x.csv", TAB / "x"))
    F.assign(id=F.id.str.replace("SYN", "R")).to_csv(d / "real.csv", index=False); must_stop("本物の id", lambda: run_fake(d / "real.csv", d / "o"))
    F.drop(columns="R").to_csv(d / "col.csv", index=False); must_stop("列が足りない", lambda: run_fake(d / "col.csv", d / "o"))
    F.assign(形=F.形.replace("t7", "t8")).to_csv(d / "f.csv", index=False); must_stop("知らない形", lambda: run_fake(d / "f.csv", d / "o"))
    F[F.形 != "xA"].to_csv(d / "n.csv", index=False); must_stop("主が無い", lambda: run_fake(d / "n.csv", d / "o"))
    print("違い", ng)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: run_real()
    elif a == ["test"]: test()
    elif a == ["prices"]: prices_only()
    elif len(a) == 4 and a[0] == "--作り物" and a[2] == "--出力": run_fake(a[1], a[3])
    else: sys.exit(__doc__)
