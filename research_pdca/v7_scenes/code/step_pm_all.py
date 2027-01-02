"""実験。観測専用 / READY通知不可 / 売買未使用。王道を数えた後に使う降り方の道具の、1 本の入口。

使い方(リポジトリの根で):
  python3 -B research_pdca/v7_scenes/code/step_pm_all.py run    本物。下の門を全部通った時だけ 1 回
  python3 -B research_pdca/v7_scenes/code/step_pm_all.py test   作り物(id が SYN)だけで端から端まで

門(1 つでも通らなければ、どの道具も動かさない):
  1 つなぎの表 tables/step_ck_items3.csv.gz がある(無ければ「まだつないでいない」)
  2 study_gate・conditions_gate(数える許し) 3 王道をもう数えてある(ROYAL1_TRADES・ROYAL1_RESULT)
  4 table_gate(45 項目の表) 5 looked_gate(王道の回と、両側に仕掛ける形の TW_ の絵を全部見た) 6 下の出す表がまだ無い

順番 / 読む表 / 出す物(全部そろい、2 つの道具が合った時だけ、最後にまとめて書く):
  0 王道の主の 1 行  step_ed_report.one_line  / ROYAL1_TRADES(組=主)            / ROYAL1_ALL_MAIN.json
     (項目ごとの step_ed_report.report は royal_count.py が数える時に呼ぶ。ここではもう一度は出さない)
  1 手順EJ           step_ej_before ⇔ step_ej2_check / ROYAL1_TRADES・step_dw7_main・step_bj_e2・step_ej_j5c
                                                                                / ROYAL1_EJ_TABLE.csv・ROYAL1_EJ_JUDGE.csv
  2 手順PM と xR     step_pm_prob ⇔ step_pm2_check   / ROYAL1_TRADES(組=主)・1 分足 / ROYAL1_PM_CELLS.csv・ROYAL1_PM_LEGS.csv.gz・ROYAL1_PM_RESULT.json
  3 手順TW           step_tw_both ⇔ step_tw2_check   / step_tw4_plans・ROYAL1_TRADES(c_cf)・1 分足 / ROYAL1_TW.csv.gz

所有者の言葉と道具(MOMENTUM_EXIT_PLAN.md の行ごと)。「勢いないならダラダラ持つ必要ない、さっさと利確」「利確も損切りも値動きから」:
  持つだけ(xA。利確か損切りまで。主)                         → 王道の数え(royal_count.py)。ここの 0 番は同じ数の 1 行
  「伸びそうならもつ伸びないなら利確」(M645)確率の表 xP1      → step_pm_prob(高値を越えられない回数 b1 × 今の得損。得の側のマスで降りる=さっさと利確)
  同じく、平均線で見た勢い xP2                                → step_pm_prob(b2 × 今の得損)
  「利確も損切りも値動きから」(M734)の損切り                  → step_pm_prob の損の側のマス(同じ 1 つの決まり)。置いた損切りの値段も残る
  降りた後、勢いが戻ったら入り直す(M468)1 回                 → step_pm_prob の「入り直し1回」
  平均線に乗って降りてを続ける xR(M326)                      → step_pm_prob.ride ⇔ step_pm2_check.ride
  「伸びが止まった」の候補 1〜4(高値に 2 回届かない・押し上げが小さい・手前の線のひげ・逆向きの実体) → この入口に道具は無い。記録だけ step_dd_motion。確かめ 1 は不合格
  xB(押し安値を割る)・xC(平均線の逆)・xD(線の元の側)        → この入口には無い(step_ed_engine にある。どれも逆に動いた後に降りる)
  時計で降りる                                                → 使わない(M496)
  勢いが無い時の入る側                                        → 手順EJ は勝ちと負けを並べるだけ(降り方ではない)
  両側に仕掛ける TW                                           → 入り方の比べ。降り方は xA のまま(勢いで降りる話には当たらない)

確率と幅は追記 27(step_boot2。日と 4 週のまとまりの大きい方)。手順PM の 4 つは ROYAL1_PM_RESULT.json の「後の1年の4つ(ホルム)」。
"""
import gzip
import importlib.util
import json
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
_sp_bn = _ilu.spec_from_file_location("pm_all_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = _ilu.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)
CK = "step_ck_items3.csv.gz"
OUTS = ("ROYAL1_ALL_MAIN.json", "ROYAL1_EJ_TABLE.csv", "ROYAL1_EJ_JUDGE.csv", "ROYAL1_PM_CELLS.csv", "ROYAL1_PM_LEGS.csv.gz", "ROYAL1_PM_RESULT.json", "ROYAL1_TW.csv.gz")


def _load(name, file):
    sp = importlib.util.spec_from_file_location(name, FOLDER / "code" / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


PM, PM2 = _load("all_pm", "step_pm_prob.py"), _load("all_pm2", "step_pm2_check.py")
TW, TW2 = _load("all_tw", "step_tw_both.py"), _load("all_tw2", "step_tw2_check.py")
EJ, EJ2 = _load("all_ej", "step_ej_before.py"), _load("all_ej2", "step_ej2_check.py")
GUARDED = (PM, PM2, TW, TW2, EJ, EJ2)


def stop_if(bad, message):
    if bad: raise SystemExit("数えない: " + message)


def read(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")


def _close(a, b, tol=1e-9):
    a, b = float(a), float(b)
    return (np.isnan(a) and np.isnan(b)) or abs(a - b) <= tol


# ---------------------------------------------------------------- 道具(D = 読んだ表の束)
def s_royal(D):
    ED = _load("all_ed", "step_ed_report.py")          # 読み込むだけで study_gate を呼ぶ道具なので、ここで読む
    R = D["royal"]
    return ED.one_line(R[R["組"] == "主"].reset_index(drop=True))


def s_ej(D):
    R = D["royal"]
    trades, marks = EJ.main_lines(R, D["scenes"], D["e2"], D["j5"])
    tab = EJ.table(trades, marks); J = EJ.judge(tab)
    tb = EJ2.table(R, D["e2"], D["j5"]); Jb = EJ2.judge(tb).set_index("列")
    a, b = tab.set_index(["列", "組", "年"]), tb.set_index(["列", "組", "期間"])
    bad = [(k, x) for k in b.index for x in ("回数", "勝ち", "勝率", "平均R", "pips") if not _close(a.loc[k, x], b.loc[k, x], .06 if x == "pips" else 1e-9)]
    for r in J.to_dict("records"):
        o = Jb.loc[r["列"]]
        bad += [(r["列"], x) for x, y in (("差R", "差"), ("p", "p"), ("ホルム", "ホルムp"), ("p_日", "p_日"), ("p_4週", "p_4週"), ("幅下", "幅下"), ("幅上", "幅上")) if not _close(r[x], o[y])]
        if r["判断"] != o["判定"]: bad.append((r["列"], "判断"))
    stop_if(bad, f"EJ の 2 つの道具が違う {len(bad)} {bad[:5]}")
    return tab, J


def s_pm(D):
    R = D["royal"]; main = R[R["組"] == "主"].reset_index(drop=True); m1 = D["m1"]
    trades = main[["id", "向き", "入る値段", "損切り", "利確"]].assign(入る時刻_utc=main["入る時刻"])
    result, cells, legs = PM.analyse(trades, PM.Market(m1), main)
    d = PM2.Data(m1); st, ex = PM2.states(main, m1, d), PM2.exits_xA(main, m1, d)
    c2 = PM2.fit(st, PM2.hold_value(st, ex), PM2.Y1, ex)
    a = cells.assign(b=cells["b_マス"], a=cells["a_マス"]).set_index(["表", "a", "b"]); b = c2.set_index(["表", "a", "b"])
    stop_if(set(a.index) != set(b.index), "PM のマスの並びが 2 つの道具で違う")
    bad = [(k, x) for k in a.index for x, y in (("場面の数", "n"), ("平均の持つ値打ち", "mean"), ("降りる", "drop")) if not _close(a.loc[k, x], b.loc[k, y])]
    forms = {"xR": PM2.ride(main, m1, d)}
    for tab in ("xP1", "xP2"):
        forms[f"{tab} 入り直し無し"] = PM2.apply(main, m1, c2, None, tab, d, st)
        forms[f"{tab} 入り直し1回"] = PM2.apply(main, m1, c2, "once", tab, d, st)
    per = lambda x: x.groupby("id")["pips"].agg(lambda v: np.nan if v.isna().any() else round(float(v.sum()), 1))
    for name, x in forms.items():
        p, q = per(legs[legs["形"] == name]), per(x)
        bad += [(name, "場面")] if set(p.index) != set(q.index) else [(name, i) for i in p.index if not _close(p[i], q[i], .11)]
    stop_if(bad, f"PM の 2 つの道具が違う {len(bad)} {bad[:5]}")
    return result, cells, legs


def s_tw(D):
    plans, m1 = D["plans"], D["m1"]
    P = TW.place(plans, m1); O = TW.outcome(P, m1)
    p2 = TW2.place(plans, m1); o2 = TW2.outcome(p2, m1)
    stop_if(list(P.id) != list(p2.id), "TW の 2 つの道具で計画の並びが違う")
    bad = [i for (i, a), (_, b) in zip(TW2._rows(p2, o2, False), TW2._rows(P, O, True)) if a != b]
    stop_if(bad, f"TW の 2 つの道具が違う {len(bad)} {bad[:5]}")
    return TW.mark_main(O, plans, D["royal"])


MAIN_N = 1693      # 主の回の数(PREREG_clean.md の「主 1,693 回」)
COLS = ["id", "向き", "入る時刻", "出た時刻", "理由", "入る値段", "出た値段", "損切り", "利確", "利確が窓で飛んだ", "始値との差_pips", "組", "三角だけの主"]
WHEN = r"\d{4}-\d\d-\d\dT\d\d:\d\d"


def check_royal(D, gated):
    """王道の結果の表が、royal_count.py の書く形と場面の表どおりか。違えば何も動かさずに止まる。値は文に出さない。"""
    R, M = D["royal"], D["scenes"]
    stop_if(list(R.columns) != COLS, f"王道の結果の列が違う {sorted(set(R.columns) ^ set(COLS)) or '(並び)'}")
    live = M[M["形"].isin(["e2", "c_cf"]) & M["組_合わせ"].isin(["主", "重ね"])]
    stop_if(R["id"].duplicated().any() or len(R) != len(live) or set(R["id"]) != set(live["id"]), f"王道の結果の行が場面の表と違う(結果 {len(R)} 行・場面 {len(live)} 行)")
    stop_if(set(R["id"][R["組"] == "主"]) != set(live["id"][live["組_合わせ"] == "主"]) or not set(R["組"]) <= {"主", "重ね"}, f"主の回が場面の表と違う(結果 {int((R['組'] == '主').sum())} 行)")
    n = int((R["組"] == "主").sum()); stop_if(gated and n != MAIN_N, f"主の回の数が {MAIN_N} でない({n})")
    stop_if(not R["理由"].isin(["損切り", "利確", "まだ"]).all(), "理由が 損切り・利確・まだ でない行がある")
    open_ = R["理由"] == "まだ"
    stop_if(not R["入る時刻"].str.fullmatch(WHEN).all() or not R["出た時刻"][~open_].str.fullmatch(WHEN).all() or (R["出た時刻"][open_] != "").any(), "時刻の書き方が違う(YYYY-MM-DDTHH:MM。まだ は空)")


def all_synthetic(D):
    """作り物の時の入口の点検。どの表にも SYN で始まらない id があれば、何も動かす前に止まる。"""
    ids = [i for k in ("royal", "scenes", "e2", "j5", "plans") for i in D[k]["id"]]
    ids += [i for v in D["plans"]["同じ計画の番号"] for i in v.split()]
    bad = sorted({str(i) for i in ids if not str(i).startswith("SYN")})
    stop_if(bad, f"門を通っていないのに本物の id {bad[:3]}")


def run(D, outdir, gated):
    """gated = 本物の入口(real)が門を全部通した後だけ True。False の時は作り物だけ。"""
    if not gated: all_synthetic(D)
    check_royal(D, gated)
    stop_if([n for n in OUTS if (outdir / n).exists()], "降り方はもう 1 回出してある")
    for m in GUARDED: m._GATED = gated
    try:
        one = s_royal(D); tab, J = s_ej(D); result, cells, legs = s_pm(D); tw = s_tw(D)
    finally:
        for m in GUARDED: m._GATED = False
    note = D.get("banner", "作り物")
    dump = lambda n, x: (outdir / n).write_text(json.dumps({"条件の点検": note, **x}, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    dump(OUTS[0], {"王道の主": one}); tab.to_csv(outdir / OUTS[1], index=False); J.to_csv(outdir / OUTS[2], index=False)
    cells.to_csv(outdir / OUTS[3], index=False); legs.to_csv(outdir / OUTS[4], index=False, compression="gzip"); dump(OUTS[5], result)
    tw.to_csv(outdir / OUTS[6], index=False, compression="gzip")
    return dict(one=one, ej=J, pm=result, tw=tw)


# ---------------------------------------------------------------- 本物
def real_data():
    os.chdir(ROOT)
    m1 = _load("all_eng", "royal_engine_by_designer.py").load()[0]; m1 = m1[m1.t < "2024-02-01"].reset_index(drop=True)
    m1 = m1[["t", *(p + k for p in ("Bid", "Ask") for k in ("Open", "High", "Low", "Close"))]]      # 元の時刻の文字の列は道具に渡さない(TW の 2 つ目が全部の列を数にする)
    plans, d = TW.plans_real()
    TW.check_slots(plans, m1, d)
    return dict(royal=read(TAB / "ROYAL1_TRADES.csv.gz"), scenes=read(TAB / "step_dw7_main.csv.gz"), e2=read(TAB / "step_bj_e2.csv.gz"),
                j5=read(TAB / EJ.J5), plans=plans, m1=m1)


def real():
    stop_if(not (TAB / CK).exists(), f"まだつないでいない(つなぎの表 {CK} が無い)")
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    stop_if(getattr(study_gate, "SYNTHETIC_ONLY", False), "試験用の門では本物を動かさない")
    import conditions_gate
    banner = conditions_gate.require(FOLDER)
    stop_if(not all((TAB / n).exists() for n in ("ROYAL1_TRADES.csv.gz", "ROYAL1_RESULT.json")), "王道を 1 回数えた後だけ(ROYAL1_TRADES・ROYAL1_RESULT)")
    BN.check_counted(TAB)
    stop_if([n for n in OUTS if (TAB / n).exists()], "降り方はもう 1 回出してある")
    import looked_gate
    import table_gate
    RC = _load("all_rc", "royal_count.py"); stop_if(RC.TABLE.name != CK, f"つなぎの表の名前が royal_count と違う {RC.TABLE.name}")
    table_gate.require(FOLDER, RC.TABLE, RC.must())
    D = real_data()
    for m in (TW,): m._GATED = True                       # 置くだけ(当たりまで)は絵の名前を出すのに要る。勝ち負けは出さない
    try:
        names = TW.look_names(TW.place(D["plans"], D["m1"]))
    finally:
        TW._GATED = False
    looked_gate.require(FOLDER, list(D["royal"].id) + names)
    run(dict(D, banner=banner), TAB, gated=True)
    print("出した:", ", ".join(OUTS))


# ---------------------------------------------------------------- 作り物
def fake_data(seed=7, n=150):
    m1, T = PM2.fake(seed, n); ex = PM2.exits_xA(T, m1); rng = np.random.default_rng(seed)
    ids = [f"SYN{k:04d}" + ("_cf" if k % 5 == 0 else "") for k in range(n)]
    ts = lambda v: "" if pd.isna(v) or v == "" else str(v)[:16].replace(" ", "T")
    px = lambda v: "" if pd.isna(v) else f"{v:.3f}"
    group = ["重ね" if k % 7 == 3 else "主" for k in range(n)]
    royal = pd.DataFrame(dict(id=ids, 向き=T["向き"], 入る時刻=[ts(v) for v in T["入る時刻"]], 出た時刻=[ts(v) for v in ex["出た時刻"]], 理由=ex["理由"],
                              入る値段=[px(v) for v in T["入る値段"]], 出た値段=[px(v) for v in ex["出た値段"]], 損切り=[px(v) for v in T["損切り"]], 利確=[px(v) for v in T["利確"]],
                              利確が窓で飛んだ="", 始値との差_pips="", 組=group, 三角だけの主=["○" if k % 5 == 0 and k % 10 == 0 else "" for k in range(n)]))
    scenes = pd.DataFrame({"id": ids, "形": ["c_cf" if i.endswith("_cf") else "e2" for i in ids], "組_合わせ": group})
    e2 = pd.DataFrame(dict(id=ids, e2_status="入る", e2_t=royal["入る時刻"], e2_px=royal["入る値段"]))
    for c in EJ.COLS: e2[c] = np.where(rng.random(n) < .6, "○", "×")
    e2.loc[e2.index % 11 == 0, "e2_j5"] = "分からない"
    plans = TW.synth_plans(m1, seed, 60).astype(str)
    plans = TW.one_each(plans.assign(up_線の傾き="0", down_線の傾き="0"))
    return dict(royal=royal, scenes=scenes, e2=e2, j5=EJ2.fake_j5(e2), plans=plans, m1=m1)


def _stops(f, word):
    try:
        f()
    except SystemExit as e:
        assert word in str(e), e
        return str(e)
    raise AssertionError("止まらなかった: " + word)


def test():
    global TAB
    keep = (TAB, sys.modules.get("study_gate"), sys.modules.get("conditions_gate"), globals()["real_data"])
    stub = types.ModuleType("study_gate"); stub.SYNTHETIC_ONLY = True; stub.require = lambda *_: None
    try:
        with tempfile.TemporaryDirectory() as tmp:
            TAB = tmp = Path(tmp)

            def no_data(): raise AssertionError("門の前後で本物を読みに行った")
            globals()["real_data"] = no_data
            print("1 つなぎの表が無い:", _stops(real, "まだつないでいない"))
            (tmp / CK).write_bytes(gzip.compress(b"id\n"))

            def closed(*_): raise SystemExit("門")
            cg = types.ModuleType("conditions_gate"); cg.require = lambda *_: "作り物"
            sys.modules.update(study_gate=types.SimpleNamespace(require=closed), conditions_gate=cg)
            _stops(real, "門")
            sys.modules["study_gate"] = stub
            _stops(real, "試験用の門")
            sys.modules["study_gate"] = types.SimpleNamespace(require=lambda *_: None)
            cg.require = closed; _stops(real, "門"); cg.require = lambda *_: "作り物"
            _stops(real, "王道を 1 回数えた後だけ")
            assert sorted(p.name for p in tmp.iterdir()) == [CK]
            print("2 門・王道の表が無い時: 止まった(本物は読まない)")

            sys.modules["study_gate"] = stub          # step_ed_report の読み込み用(作り物の時だけ)
            D = fake_data()
            called = []
            real_steps = {k: globals()[k] for k in ("s_royal", "s_ej", "s_pm", "s_tw")}
            for k in real_steps: globals()[k] = lambda D, k=k: called.append(k)
            try:
                for key in ("royal", "scenes", "e2", "j5", "plans"):
                    row = D[key].iloc[[0]].assign(id="R0001")
                    _stops(lambda: run(dict(D, **{key: pd.concat([D[key], row], ignore_index=True)}), tmp, False), "本物の id")
            finally:
                globals().update(real_steps)
            assert not called and sorted(p.name for p in tmp.iterdir()) == [CK]
            print("3 本物の id を 1 行混ぜる(5 つの表のどれでも): 何も動かさずに止まった")

            o = run(D, tmp, False)
            assert all((tmp / n).exists() for n in OUTS)
            assert not any(m._GATED for m in GUARDED)
            tw = o["tw"]
            print("4 端から端まで: 通った。王道の回", len(D["royal"]), "主", int((D["royal"]["組"] == "主").sum()), "EJ の列", list(o["ej"]["列"]),
                  "PM の形", [k for k in o["pm"] if k not in ("条件の点検", "注")], "TW の行", len(tw), "主の三角と並ぶ行", int((tw["比べる_主の三角"] == "○").sum()))
            _stops(lambda: run(D, tmp, False), "もう 1 回出してある")
            R, empty = D["royal"], tmp / "x"; empty.mkdir()
            wrong = lambda x, word: _stops(lambda: run(dict(D, royal=x), empty, False), word)
            wrong(R.rename(columns={"出た時刻": "出た時間"}), "列が違う"); wrong(R.iloc[1:], "行が場面の表と違う")
            wrong(R.assign(組="重ね"), "主の回が"); wrong(R.assign(入る時刻=R["入る時刻"].str.replace("T", " ")), "時刻の書き方")
            wrong(R.assign(理由="xB"), "理由が"); _stops(lambda: check_royal(D, True), "1693 でない")
            assert not list(empty.iterdir())
            print("5 列の名前・行の数・主の組・時刻の書き方・理由・主 1,693 が違う: 6 つとも止まった")
    finally:
        TAB = keep[0]; globals()["real_data"] = keep[3]
        for name, mod in (("study_gate", keep[1]), ("conditions_gate", keep[2])):
            if mod is None: sys.modules.pop(name, None)
            else: sys.modules[name] = mod
    print("試験: 全部通った")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "test": test()
    elif what == "run": real()
    else: raise SystemExit("使い方: test / run")
