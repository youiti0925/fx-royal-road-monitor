"""実験。観測専用 / READY通知不可 / 売買未使用。手順 RH4: 数える日の順番どおりの通し(全部にせの値)。本物の勝ち負けは作らない・読まない。
つないだ表 → 門 → royal_count → ft_judge → go_money → rc_run → rv → fm → fq を、repo の外の置き場に全部出す。門はゆるめない。
python3 -B step_rh4_all.py 置き場            全部(1 段でも落ちたら、そこで止まる)
python3 -B step_rh4_all.py 置き場 --壊す      通しの後の置き場で、1 つずつ壊して止まる事を見る
royal_count は「作り物しか数えない」印の門(設計者の試験と同じ物)で SYN の世界だけを数える。本物の場面の id は数えさせられないので、
後ろの道具へは、同じ列の並びの「本物の id・入る時の値段・にせの結果」の表を渡す(ここで値はつながらない)。"""
import gzip
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

F = Path(__file__).resolve().parents[1]; ROOT = F.parents[1]; CODE = F / "code"; TAB = F / "tables"; ME = str(Path(__file__).resolve())
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(ROOT / "scripts"))
import step_rh_fake as RH  # noqa: E402
ENV = dict(os.environ, OPENBLAS_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
OX = ["○", "×", "分からない", "対象外", "まだ"]
EXTRA = ("利確", "損切り", "入る値段", "入る時刻_utc", "数える組")


def load(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def rd(p): return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")


def marked(d, name, t):
    text = (RH.MARK + "(乱数)。本物の値動きから作っていない。\n" + t.to_csv(index=False)).encode()
    RH.out(d, name).write_bytes(gzip.compress(text, mtime=0) if name.endswith(".gz") else text)


def must(T): return [c for c in T.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit() and c != "K59"] + list(EXTRA)


def live():
    M = rd(TAB / "step_dw7_main.csv.gz"); return M, M[M["形"].isin(["e2", "c_cf"]) & M["組_合わせ"].isin(["主", "重ね"])]


def rv_pages():
    """振り返りの絵の枚数:主 + 三角だけの主(重なりは 1 回)を 4 回ずつ。"""
    _M, L = live(); return (int(((L["組_合わせ"] == "主") | (L["組_三角だけ"] == "主")).sum()) + 3) // 4


def c_rows(M): return M[(M["形"] == "c") & (M["2倍以上"] == "○")]      # royal_count が参考の 1 行にする抜けた足の三角(絵も先に見る)


def sources(d, table, src):
    T = rd(table); h = hashlib.sha256(src.read_bytes()).hexdigest()
    pd.DataFrame([dict(column=c, where="", source=str(src), source_column=c, key="id", sha256=h, one_answer_reason="") for c in must(T)]).to_csv(d / "TABLE_SOURCES.csv", index=False)


# ---------------- 段 ----------------
def s_table(d):
    J = load("rh4j", "step_ck_join3.py"); _P, ids, got, _m, bad = J.build(TAB)
    T = pd.DataFrame([{"id": i, "形": s} | {c: got[c].get(i, "") for c in got} for s in ("e2", "c", "c_cf") for i in ids.get(s, [])])
    rng = np.random.default_rng(20270104)
    for c in sorted(x for x in got if len(x) == 3 and x[0] == "K" and x[1:].isdigit()): T[c] = rng.choice(OX, len(T), p=[.5, .35, .05, .05, .05])
    M = rd(TAB / "step_dw7_main.csv.gz").set_index("id")
    for c in EXTRA: assert (T[c] == M.loc[T.id, "組_合わせ" if c == "数える組" else c].values).all(), c
    marked(d, "step_ck_items3.csv.gz", T); shutil.copy(d / "step_ck_items3.csv.gz", d / "fake_source.csv.gz")
    print("つないだ表", len(T), "行。今のつなぎ方の問題", len(bad), "(○× は乱数)")


def s_gates(d):
    import conditions_gate, looked_gate, study_gate, table_gate
    _M, L = live(); names = list(L.id)
    for label, f in (("study_gate", lambda: study_gate.require(F.parent / "oudo1")), ("conditions_gate", lambda: conditions_gate.require(F)), ("looked_gate", lambda: looked_gate.require(F, names))):
        try: f(); sys.exit(f"本物の門 {label} が通ってしまった")
        except SystemExit as e:
            if "通ってしまった" in str(e): raise
            print("本物の調査フォルダは今", label, "で止まる(正しい)")
    r = subprocess.run([sys.executable, "-B", str(CODE / "royal_count.py")], capture_output=True, text=True, env=ENV)       # study_gate が止まる事を上で見た後だけ
    assert r.returncode != 0, "royal_count が本物で動いた"; print("royal_count.py をそのまま動かすと止まる")
    T = d / "step_ck_items3.csv.gz"; sources(d, T, d / "fake_source.csv.gz"); table_gate.require(d, T, must(rd(T)))
    ids = conditions_gate.required_ids()
    pd.DataFrame(dict(id=ids, in_reading="in", note="作り物", requirement="作り物")).to_csv(d / "CONDITIONS_USED.csv", index=False)
    pic = d / "fake_pic.txt"; pic.write_text("作り物の絵の代わり\n", encoding="utf-8"); h = hashlib.sha256(pic.read_bytes()).hexdigest()
    seen = names + list(c_rows(_M).id)
    pd.DataFrame(dict(name=seen, picture=str(pic), sha256=h, enter="yes", reason=[f"作り物の理由の文。下げいこの行 {i} の分だけに書く" for i in seen])).to_csv(d / "LOOKED.csv", index=False)
    conditions_gate.require(d); looked_gate.require(d, seen)
    print("作り物の置き場では 3 つの門が通る", len(names))


def stub_count():
    """設計者の試験(royal_count_selftest_by_designer.py)と同じ。本物の門で止まる事を見てから、作り物しか数えない印の門に置き換わる。"""
    S = load("rh4self", "royal_count_selftest_by_designer.py"); assert S.STOPPED, "本物の門で止まらない"; return S


def seal_repo(d, rows, name="royal1_frozen.csv"):
    z = load("rh4fz", "../../v7_guard/code/freeze.py"); r = d / "seal"; r.mkdir(exist_ok=True)
    z.freeze(rows, r / name)
    for a in (["init", "-q"], ["add", "-A"], ["-c", "user.name=fake", "-c", "user.email=fake@example.invalid", "commit", "-qm", "fake"]):
        subprocess.run(["git", "-C", str(r), *a], check=True, capture_output=True)
    return r / name


def s_count(d):
    M, L = live(); rf = load("rh4rf", "royal_freeze_by_designer.py"); seal = seal_repo(d, rf.rows(M))      # 封は本物の入る時の値段(結果は入っていない)
    S = stub_count(); R = S.R; names = list(L.id)
    R.sealed(M, names, seal); print("封と場面の表が同じ", len(names))
    order = R.orders(); assert set(names) <= set(order), "同じ分の順が無い場面"; mk = R.marks_table(); assert set(names) <= set(mk.id), "印の表に無い場面"
    os.chdir(ROOT)                                    # 値段を読む道具は repo の一番上からの道で開く(royal_count 自体は移動しない)
    D = load("rh4eng", "royal_engine_by_designer.py"); m1, _ = D.load()
    look_c = list(c_rows(M).id); R.fresh_stop(M.set_index("id", drop=False).loc[names + look_c], m1); print("損切りの目印を越えた場面 0(入る前の足だけ)。c", len(look_c), "行も")
    G, B, Ms, Ts, mks, od, rep = S.world(20270201, 160); g = np.random.default_rng(7); n = len(Ts)
    for c in S.REP.SPLIT_CK: Ts[c] = g.choice(["甲", "乙"], n)
    for c in S.REP.SPLIT: mks[c] = g.choice(["甲", "乙"], n)
    mks["差_pips"] = g.choice(["0.3", "2.0"], n); mks["先に結果の時期が写った"] = g.choice(["○", ""], n, p=[.2, .8])
    X, out = R.count(Ts, Ms, mks, od, G, B, S.E2, rep, {i: "yes" if a % 3 else "no" for a, i in enumerate(Ms.id)})
    g0 = out["主"]["混ぜた"]
    assert {r["列"] for r in g0["分けて見る列"]["行"]} == set(S.REP.SPLIT + S.REP.SPLIT_CK), "分けて見る列が欠けている"
    assert len(g0["先に写った×入る"]) == 4 and "損切り3pips未満" in g0 and "差が損切り幅の3割超" in g0, "出る所が欠けている"
    marked(d, "SYN_ROYAL1_TRADES.csv.gz", X.reset_index(drop=True))
    (d / "SYN_ROYAL1_RESULT.json").write_text(json.dumps(out, ensure_ascii=False, default=str), encoding="utf-8")
    print("royal_count.count(SYN の世界)", len(X), "回", list(out))
    rng = np.random.default_rng(20270105); rows = []
    for r in L.to_dict("records"):
        sg = 1 if r["向き"] == "買い" else -1; E, st, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        why = "まだ" if rng.random() > .998 else "利確" if rng.random() < 1 / (1 + abs(tp - E) / abs(E - st)) else "損切り"
        t = min(np.datetime64(r["入る時刻_utc"], "m") + int(np.ceil(rng.exponential(60))), np.datetime64("2024-01-31T20:00", "m"))
        rows.append({"id": r["id"], "向き": r["向き"], "入る時刻": r["入る時刻_utc"][:16], "出た時刻": "" if why == "まだ" else str(t), "理由": why, "入る値段": r["入る値段"],
                     "出た値段": "" if why == "まだ" else f"{tp if why == '利確' else st:.3f}", "損切り": r["損切り"], "利確": r["利確"], "利確が窓で飛んだ": "", "始値との差_pips": "",
                     "組": r["組_合わせ"], "三角だけの主": "○" if r["組_三角だけ"] == "主" else ""})
    Tr = pd.DataFrame(rows); assert list(Tr.columns) == list(X.columns), ("列の並びが royal_count の出力と違う", list(X.columns))
    assert not ((Tr["出た時刻"] != "") & (Tr["出た時刻"] < Tr["入る時刻"])).any()
    marked(d, "ROYAL1_TRADES.csv.gz", Tr); marked(d, "FAKE_royal.csv", Tr)
    print("本物の id のにせの表", len(Tr), Tr["組"].value_counts().to_dict())


def s_judge(d):
    J = load("rh4ft", "step_ft_judge.py"); S = J.fake_report()
    q, cols = J.join(rd(d / "step_ck_items3.csv.gz"), RH.read(d, "ROYAL1_TRADES.csv.gz")); rows = J.judge(q, cols, S)
    # わざと「○ が多いほど負ける」にせの結果を植えて、悪い向きの判定が文に出るかを見る
    Tr = RH.read(d, "ROYAL1_TRADES.csv.gz"); T = rd(d / "step_ck_items3.csv.gz").set_index("id"); rng = np.random.default_rng(11)
    K = [c for c in cols if c not in J.STOP4]; n = (T.loc[Tr.id, K] == "○").sum(axis=1).values; k1 = (T.loc[Tr.id, "K01"] == "○").values
    win = rng.random(len(Tr)) < np.clip(.45 - .35 * k1 - .06 * (n - n.mean()), 0, 1)
    Tr["理由"] = np.where(win, "利確", "損切り"); Tr["出た値段"] = np.where(win, Tr["利確"], Tr["損切り"]); Tr.loc[Tr["出た時刻"] == "", "出た時刻"] = "2024-01-31T20:00"
    q2, _c = J.join(T.reset_index(), Tr); bad = J.judge(q2, cols, S); text = J.draft(bad)
    assert bad[0]["判定"] == J.BAD and next(r for r in bad if r["名前"] == "K01")["判定"] == J.BAD and J.BAD in text, (bad[0]["判定"],)
    RH.out(d, "JUDGE_ROYAL1_わるい向き.txt").write_text(RH.BANNER + "\n" + text, encoding="utf-8"); print("悪い向きの判定が出る:", J.BAD)
    pd.DataFrame(rows).to_csv(RH.out(d, "JUDGE_ROYAL1.csv"), index=False, encoding="utf-8")
    RH.out(d, "JUDGE_ROYAL1.txt").write_text(RH.BANNER + "\n" + J.draft(rows), encoding="utf-8"); print("ft_judge", len(rows), "行", len(cols), "項目")


GROUP_PARTS = (("主",), ("K03・K05・K06・K08 の × を除いて当て直した形",), ("三角だけの主", "絵を見て 入る とした回(主のうち)", "絵を見て 入らない とした回(主のうち)"))


def s_rep(d, part):
    """数える日と同じ 5 組の出力を、本物の列の中身(分けて見る列・印)+にせの結果で出す。id は SYN に付け替える(作り物の門の決まり)。
    既定の選び直し 10,000 回・でたらめ 200 組(本番と同じ重さ)。でたらめの足も乱歩。"""
    S = stub_count(); R, REP = S.R, S.REP; M, L = live(); Tr = RH.read(d, "ROYAL1_TRADES.csv.gz"); T = rd(d / "step_ck_items3.csv.gz"); mk = R.marks_table()
    ren = {i: f"SYN{n:05d}" for n, i in enumerate(T.id)}
    assert set(Tr.id) <= set(mk.id), "印の表に無い回がある"
    K = [c for c in T.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit() and c not in R.EXEMPT]
    order = R.orders(); res = Tr.set_index("id", drop=False)
    look = {i: "yes" if n % 3 else "no" for n, i in enumerate(L.id)}; main = list(L.id[L["組_合わせ"] == "主"]); items = T.set_index("id")[K]
    ids = {"主": main, "三角だけの主": list(M.id[(M["形"] == "c_cf") & (M["組_三角だけ"] == "主")]),
           "K03・K05・K06・K08 の × を除いて当て直した形": R.hold(res[~(items.loc[res.index, list(R.SKIP4)] == "×").any(axis=1)], order),
           "絵を見て 入る とした回(主のうち)": [i for i in main if look[i] == "yes"], "絵を見て 入らない とした回(主のうち)": [i for i in main if look[i] != "yes"]}
    t = pd.date_range("2022-02-11", "2024-01-31 23:59", freq="min"); t = t[t.weekday != 5]; g = np.random.default_rng(13)
    c = 130 + np.cumsum(g.normal(0, .008, len(t))); o = np.r_[130, c[:-1]]
    df = pd.DataFrame({"t": t, "BidOpen": o, "BidHigh": np.maximum(o, c) + .003, "BidLow": np.minimum(o, c) - .003, "BidClose": c})
    for k in ("Open", "High", "Low", "Close"): df["Ask" + k] = df["Bid" + k] + .004
    B = S.E2.Bars(df); extra = T.assign(id=T.id.map(ren)); out = {}
    for name in GROUP_PARTS[part]:
        q = res.loc[ids[name]].reset_index(drop=True); m = mk.set_index("id").drop(columns=["利確が窓で飛んだ"], errors="ignore").loc[ids[name]].reset_index()
        m = m.merge(q[["id", "利確が窓で飛んだ", "始値との差_pips"]], on="id"); q = q.drop(columns=["利確が窓で飛んだ", "始値との差_pips"])
        looked = {ren[i]: look[i] for i in ids[name]}
        out[name] = REP.report(q.assign(id=q.id.map(ren)), items.loc[ids[name]].reset_index().assign(id=lambda z: z.id.map(ren)), m.assign(id=m.id.map(ren)), B, extra=extra, looked=looked)
        g0 = out[name]["混ぜた"] if "混ぜた" in out[name] else out[name]["三角"]
        assert {r["列"] for r in g0["分けて見る列"]["行"]} == set(REP.SPLIT + REP.SPLIT_CK), "分けて見る列が欠けている"
        assert len(g0["先に写った×入る"]) == 4 and "損切り3pips未満" in g0 and "差が損切り幅の3割超" in g0, "出る所が欠けている"
        print(name, "回数", g0["全体"]["回数"], "分けて見る列", len(REP.SPLIT + REP.SPLIT_CK), "先に写った×入る", {k: v["回数"] for k, v in g0["先に写った×入る"].items()}, flush=True)
    if part == 2:      # 抜けた足で入る三角(参考の 1 行)。break_line と同じ組み方
        c = c_rows(M); tf = rd(TAB / "step_bl_tri.csv.gz").set_index("id")["tf"]; rank = {"W": 0, "D": 1, "H4": 2, "H1": 3, "M15": 4, "M5": 5}
        f = pd.DataFrame({"id": c.id.values, "向き": c["向き"].values, "入る時刻": c["入る時刻_utc"].str[:16].values, "出た時刻": c["入る時刻_utc"].str[:16].values, "理由": "損切り",
                          "入る値段": c["入る値段"].values, "出た値段": c["損切り"].values, "損切り": c["損切り"].values, "利確": c["利確"].values})
        keep = R.hold(f, {i: (rank[tf[i]], "") for i in f.id}); out["抜けた足で入る三角(参考の1行)"] = REP.one_line(f[f.id.isin(keep)])
        print("抜けた足で入る三角 回数", len(keep))
    (RH.out(d, f"SYN_ROYAL1_REPORT_{part}.json")).write_text(json.dumps(out, ensure_ascii=False, default=str), encoding="utf-8")


def s_own(d):
    """s6_old と「その形だけで組んだ組」。主と重ねの本物の値段(入る時の値だけ)と、にせの出た時刻。"""
    stub_count(); C = load("rh4rco", "step_rc_run_r29.py"); R = load("rh4rcx", "royal_count.py"); M, A = live()
    old = C.old_rows(A); old = old[(old["作れない理由"] == "") & (old["2倍以上"] == "○")]
    legs = lambda z: pd.DataFrame({"id": z.id.values, "出た時刻": (pd.to_datetime(z["入る時刻_utc"]) + pd.Timedelta("1h")).dt.strftime("%Y-%m-%dT%H:%M").values})
    X = pd.concat([legs(A).assign(形=m, 入り直し=n) for m, n in C.EXIT_FORMS])
    own = C.own_groups(A, X, {"s6_old": (old, legs(old))}, R.orders(), R.hold)
    F_ = pd.read_csv(d / "rc_fake.csv"); F_["R"] = F_.R.astype(float); forms = load("rh4frm", "step_rc_forms.py")
    text, Cm = C.report(forms, F_, pd.DataFrame(dict(id=F_.id.unique())), None, fake=True, boot=2000, own=own)
    assert (len(Cm) == 16) and not set(Cm["形"]) & set(C.HELD) and "判定" not in Cm.columns and "s6_old" in set(Cm["形"]) and "その形だけで組んだ組" in text and len(own) == 18, (len(own), Cm["比べた形の数"].unique())
    RH.out(d, "SYN_COMPARE_with_own.txt").write_text(text, encoding="utf-8"); print("16 形(e0・e1 は判定しない)・s6_old・その形だけの組", len(own), "行")


def s_check(d):
    """出る物がそろっているか。"""
    go = rd(d / "step_go_money.csv"); bets = sorted(set(go["1回に賭ける割合"].astype(float))); assert bets == [.01, .02], bets
    C = rd(d / "rc" / "SAKUMONO_COMPARE.csv"); assert "判定" not in C.columns and "s6_old" in set(C["形"]) and not {"e0", "e1"} & set(C["形"]) and len(C) == 16, len(C)
    rep = [json.loads((d / f"SYN_ROYAL1_REPORT_{p}.json").read_text(encoding="utf-8")) for p in range(3)]
    n = sum(len(x) for x in rep); assert n == 6, n
    pics = list(d.glob("RV_FAKE_*.png")); assert len(pics) == rv_pages(), (len(pics), rv_pages())
    assert not list(d.glob("RV_*_v2.png")), "同じ名前の絵が 2 回描かれた"
    print("賭け 1%・2% だけ / 比べる形 16(s6_old 込み。e0・e1 は判定しない) / 数える日の組 6 / 振り返りの絵", len(pics), "枚")


def s_rcdata(d):
    C = load("rh4rc", "step_rc_run_r29.py"); rng = np.random.default_rng(5); rows = []
    for k in range(400):
        when = pd.Timestamp("2022-03-01 10:00" if k < 200 else "2023-03-01 10:00") + pd.Timedelta(days=k % 200)
        for f, n in [("xA", "無し")] + C.EXIT_FORMS + [(f, "無し") for f in C.COMPARE_FORMS]:
            rows.append(dict(id=f"SYN{k}", 形=f, 入り直し=n, 何回目=1, 入った時刻=str(when), 入った値段=100.0, 損切り=99.9, R=2.0 if rng.random() < .33 else -1.0))
    pd.DataFrame(rows).to_csv(d / "rc_fake.csv", index=False); print("比べる形の作り物", len(rows), "行")


def s_fqdata(d):
    rng = np.random.default_rng(3); t = pd.date_range("2023-01-02", periods=400000, freq="min"); t = t[t.weekday < 5]
    c = 130 + np.cumsum(rng.normal(0, .008, len(t))); o = np.r_[130, c[:-1]]
    m = pd.DataFrame({"t": t, "BidOpen": o.round(3), "BidHigh": (np.maximum(o, c) + .003).round(3), "BidLow": (np.minimum(o, c) - .003).round(3)})
    for k in ("Open", "High", "Low"): m["Ask" + k] = (m["Bid" + k] + .004).round(3)
    M = rd(TAB / "step_dw7_main.csv.gz"); ids = M.id[M["組_合わせ"] == "主"].values; n = len(ids)
    k = np.sort(rng.choice(len(m) // 2, n, replace=False)); side = rng.choice(["買い", "売り"], n)
    E = np.where(side == "買い", m.AskOpen.values[k], m.BidOpen.values[k]); w = rng.uniform(.05, .2, n).round(3)
    sc = pd.DataFrame({"id": ids, "向き": side, "入る時刻_utc": m.t.iloc[k].dt.strftime("%Y-%m-%dT%H:%M").values, "入る値段": E, "損切り": (E - np.where(side == "買い", 1, -1) * w).round(3)})
    for a, part in enumerate((sc.iloc[:n // 2], sc.iloc[n // 2:])):
        p = d / f"fq{a}"; p.mkdir(exist_ok=True); marked(p, "fake_main.csv", part); marked(p, "fake_m1.csv.gz", m)


def s_fqcat(d):
    X = pd.concat([RH.read(d / f"fq{a}", "step_fq_first_fake.csv") for a in (0, 1)], ignore_index=True)
    assert X.id.is_unique; marked(d, "step_fq_first_fake.csv", X); print("fq_first", len(X), "回")


STAGE = dict(table=s_table, gates=s_gates, count=s_count, judge=s_judge, rcdata=s_rcdata, own=s_own, fqdata=s_fqdata, fqcat=s_fqcat, check=s_check, rep0=lambda d: s_rep(d, 0), rep1=lambda d: s_rep(d, 1), rep2=lambda d: s_rep(d, 2))


# ---------------- 通し ----------------
def cmd(script, *a): return [sys.executable, "-B", str(CODE / script), *map(str, a)]


def chain(d):
    P = RH.OPT; own = lambda s: [sys.executable, "-B", ME, str(d), "--段", s]
    pages = rv_pages(); cut = [round(pages * i / 3) for i in range(4)]
    return [("つないだ表", [own("table")]), ("門", [own("gates")]), ("royal_count", [own("count")]), ("結果の表 5 組+c(3 つに分けて並列)", [own(f"rep{i}") for i in range(3)]), ("ft_judge", [own("judge")]),
            ("go_money", [cmd("step_go_money.py", P, d)]), ("rc 値段の表(本物の入る値段だけ)", [cmd("step_rc_run_r29.py", "prices")]), ("rc_run の材料", [own("rcdata")]), ("rc_run", [cmd("step_rc_run_r29.py", "--作り物", d / "rc_fake.csv", "--出力", d / "rc")]), ("rc 16形とその形だけの組", [own("own")]),
            ("rv 表", [cmd("step_rv_tables.py", P, d)]), ("rv 1分", [cmd("step_rv_m1.py", P, d)]),
            ("rv 絵(3 つに分けて並列)", [cmd("step_rv_pics.py", P, d, "--ページ", f"{cut[i] + 1}-{cut[i + 1]}") for i in range(3)]),
            ("fm 作り物", [cmd("step_fm_casebook.py", P, d, "fake")]), ("fm run", [cmd("step_fm_casebook.py", P, d, "run", d / "FAKE_royal.csv")]),
            ("fm 絵", [cmd("step_fm_casebook.py", P, d, "pics", d / "FAKE_royal.csv")]),
            ("fq の材料", [own("fqdata")]), ("fq_first(2 つに分けて並列)", [cmd("step_fq_first.py", P, d / f"fq{a}") for a in (0, 1)]), ("fq つなぐ", [own("fqcat")]),
            ("fq2", [cmd("step_fq2.py", "--result", d / "step_fq_first_fake.csv")]), ("出る物の確かめ", [own("check")])]


def run_all(d):
    logs = d / "log"; logs.mkdir(exist_ok=True); times = []
    for n, (name, cmds) in enumerate(chain(d)):
        t0 = time.time(); hs = [(logs / f"{n:02d}_{i}.txt").open("w", encoding="utf-8") for i in range(len(cmds))]
        ps = [subprocess.Popen(["nice", "-n", "19", *c], stdout=h, stderr=subprocess.STDOUT, env=ENV) for c, h in zip(cmds, hs)]
        codes = [p.wait() for p in ps]; sec = round(time.time() - t0, 1); times.append(dict(段=name, 秒=sec, 並列=len(cmds), 終了=max(map(abs, codes))))
        pd.DataFrame(times).to_csv(d / "times.csv", index=False); print(f"{name}: {sec} 秒 {'OK' if not any(codes) else '落ちた ' + str(codes)}", flush=True)
        if any(codes): sys.exit(f"止まる: {name}(後ろの段は動かさない)。{logs}/{n:02d}_*.txt")
    print("通し終わり。合計", round(sum(t["秒"] for t in times)), "秒")


# ---------------- 壊す ----------------
def breaks(d):
    import conditions_gate, looked_gate, table_gate
    b = d / "break"; b.mkdir(); T = rd(d / "step_ck_items3.csv.gz"); M, L = live(); names = list(L.id); S = stub_count(); R = S.R
    J = load("rh4ftb", "step_ft_judge.py"); Tr = RH.read(d, "ROYAL1_TRADES.csv.gz"); res = []

    def stops(label, word, f):
        try: f(); res.append((label, False, "止まらない")); return
        except (SystemExit, ValueError) as e: msg = str(getattr(e, "code", e))
        res.append((label, word in msg, msg.replace("\n", " ")[:90]))

    def run(*c):
        def f():
            r = subprocess.run(c, capture_output=True, text=True, env=ENV)
            if r.returncode: raise SystemExit((r.stderr or r.stdout).strip()[-300:])
        return f

    def table(edit):
        def f():
            p = b / f"t{len(res)}.csv.gz"; X = T.copy(); edit(X); marked(b, p.name, X); q = b / f"src{len(res)}"; q.mkdir()
            sources(q, p, d / "fake_source.csv.gz"); r = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/table_gate.py"), str(q), str(p), *must(X)], capture_output=True, text=True)
            if r.returncode: raise SystemExit(r.stderr)
        return f

    stops("置き場が repo の中", "リポジトリの外", run(*cmd("step_go_money.py", RH.OPT, F / "tables")))
    n = b / "nomark"; n.mkdir(); (n / "ROYAL1_TRADES.csv.gz").write_bytes(gzip.compress(Tr.to_csv(index=False).encode()))
    stops("にせの印が無い表", "1 行目", run(*cmd("step_go_money.py", RH.OPT, n)))
    stops("--許し と一緒", "一緒に使えない", run(*cmd("step_rv_tables.py", RH.OPT, d, "--許し", "x")))
    stops("表の値が元と 1 つ違う", "値が違う", table(lambda X: X.__setitem__("K01", [("×" if v == "○" else "○") if a == 0 else v for a, v in enumerate(X.K01)])))
    stops("列が全部同じ・理由なし", "全部", table(lambda X: X.__setitem__("K02", "○")))
    q = b / "looked"; q.mkdir(); rd(d / "LOOKED.csv").iloc[1:].to_csv(q / "LOOKED.csv", index=False)
    stops("見た記録が 1 枚足りない", "見た記録がない", lambda: looked_gate.require(q, names))
    q = b / "looked_c"; q.mkdir(); L_ = rd(d / "LOOKED.csv"); L_[L_.name != c_rows(M).id.iloc[0]].to_csv(q / "LOOKED.csv", index=False)
    stops("c の絵の記録が 1 枚足りない", "見た記録がない", lambda: looked_gate.require(q, names + list(c_rows(M).id)))
    C_ = load("rh4rcb", "step_rc_run_r29.py")
    stops("損切り_前 の列が無い", "損切り_前", lambda: C_.old_rows(L.drop(columns="損切り_前")))
    q = b / "cond"; q.mkdir(); c = rd(d / "CONDITIONS_USED.csv"); c.loc[0, "in_reading"] = "part"; c.to_csv(q / "CONDITIONS_USED.csv", index=False)
    stops("45 項目の 1 つが半分", c.loc[0, "id"], lambda: conditions_gate.require(q))
    one = M.copy(); j = one.index[one.id == names[0]][0]; one.loc[j, "損切り"] = f"{float(one.loc[j, '損切り']) - .01:.3f}"
    stops("封の後に損切りを変える", "封の値段と違う", lambda: R.sealed(one, names, d / "seal/royal1_frozen.csv"))
    q = b / "noseal"; q.mkdir(); z = load("rh4fzb", "../../v7_guard/code/freeze.py"); z.freeze(load("rh4rfb", "royal_freeze_by_designer.py").rows(M), q / "f.csv")
    stops("封を git に入れていない", "git", lambda: R.sealed(M, names, q / "f.csv"))
    bad = Tr.copy(); bad.loc[0, "組"] = "重ね" if bad.loc[0, "組"] == "主" else "主"
    stops("結果の組が 45 項目の表と違う", "組が", lambda: J.join(T, bad))
    G, B, Ms, Ts, mk, od, rep = S.world(20270202, 60)
    stops("royal_count に本物の id", "作り物の場面しか", lambda: R.trades(Ms.assign(id=Ms.id.str.replace("SYN", "R")), G, B, S.E2))
    x = pd.read_csv(d / "rc_fake.csv"); x.assign(id=x.id.str.replace("SYN", "R")).to_csv(b / "rc_real.csv", index=False)
    stops("rc_run に本物の id", "SYN", run(*cmd("step_rc_run_r29.py", "--作り物", b / "rc_real.csv", "--出力", b / "rc")))
    for a in res: print("合" if a[1] else "違", a[0], "|", a[2])
    pd.DataFrame(res, columns=["壊した物", "止まった", "出た言葉"]).to_csv(d / "breaks.csv", index=False)
    print("壊した", len(res), "通り、違い", sum(not a[1] for a in res))
    if any(not a[1] for a in res): sys.exit(1)


def main(argv):
    if not argv: sys.exit(__doc__)
    d = Path(argv[0]).resolve()
    if RH.inside_repo(d): sys.exit("止まる: 置き場はリポジトリの外だけ")
    if argv[1:2] == ["--段"]: return STAGE[argv[2]](d)
    if argv[1:] == ["--壊す"]: return breaks(d)
    if argv[1:]: sys.exit(__doc__)
    if d.exists() and any(d.iterdir()): sys.exit("止まる: 置き場が空でない(前の絵を描き替えない)。新しい場所にする")
    d.mkdir(parents=True, exist_ok=True); run_all(d)


if __name__ == "__main__":
    main(sys.argv[1:])
