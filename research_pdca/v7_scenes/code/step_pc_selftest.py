"""実験。観測専用。手順PC の試し:PREREG のまとめに合わせて足した所を、手で答えを出した作り物だけで確かめる。本物の値動き・表・結果は読まない。
python -B step_pc_selftest.py"""
import importlib.util, sys, types
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE / "code"))
import numpy as np, pandas as pd
fake = types.ModuleType("study_gate"); fake.require = lambda *_: None; fake.SYNTHETIC_ONLY = True; sys.modules["study_gate"] = fake


def load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


E = load("pcE", "step_ed_report.py"); J = load("pcJ", "step_ft_judge.py"); M = load("pcM", "step_go_money.py")
ng = 0


def ok(label, cond):
    global ng
    ng += not cond; print("合" if cond else "違", label)


def stops(label, fn, word):
    try: fn(); ok(label + "(止まらなかった)", False)
    except (SystemExit, ValueError) as e: ok(f"{label} → 止まる", word in str(e))


# ---- 主の報告(3割超・3pips未満・分けて見る列・4つ・1行) ----
ids = [f"SYN{k}" for k in range(1, 9)]
stop = ["99.900"] * 6 + ["99.980"] * 2; win = [k % 2 == 0 for k in range(8)]
res = pd.DataFrame(dict(id=ids, 向き="買い", 入る時刻=[f"2022-03-0{k} 10:00" for k in range(1, 9)], 出た時刻=[f"2022-03-0{k} 11:00" for k in range(1, 9)],
                        理由=["利確" if w else "損切り" for w in win], 入る値段="100.000", 出た値段=["100.300" if w else s for w, s in zip(win, stop)], 損切り=stop, 利確="100.300"))
items = pd.DataFrame(dict(id=ids, K09=["○", "×"] * 4))
mk = pd.DataFrame(dict(id=ids, 形="e2", 根拠の数="0", **{c: "" for c in E.MARKS}))
mk["先に結果の時期が写った"] = ["○", "○", "", "", "○", "", "", ""]
for c in E.SPLIT: mk[c] = "×"
mk["押しの大きさ"] = ["小"] * 4 + ["大"] * 4; mk["差_pips"] = ["1", "1", "1", "1", "4", "3", "1", "0.5"]
look = {i: "yes" if k % 2 == 0 else "no" for k, i in enumerate(ids)}
X, cols = E.prepare(res, items, mk); W, names = E.split_table(X, cols, mk, None)
s = E.side_numbers(X, W); a, b = s["差が損切り幅の3割超"], s["損切り3pips未満"]
ok("3割超は2回(幅10で4pips・幅2で1pips。ちょうど3割は入れない)、除くと6回2勝4敗 平均R 1/3", a["回数"] == 2 and (a["除いた時"]["回数"], a["除いた時"]["勝ち"], a["除いた時"]["負け"]) == (6, 2, 4) and abs(a["除いた時"]["平均R"] - 1 / 3) < 1e-9)
ok("3pips未満は2回、除くと6回3勝3敗 平均R 1", b["回数"] == 2 and (b["除いた時"]["勝ち"], b["除いた時"]["負け"]) == (3, 3) and abs(b["除いた時"]["平均R"] - 1) < 1e-9)
r = {(x["列"], x["値"]): x for x in E.split_rows(X, W, names)}
ok("押しの大きさ 小 4回2勝2敗 R1、大 4回2勝2敗 R4", all((r[("押しの大きさ", v)]["回数"], r[("押しの大きさ", v)]["勝ち"], r[("押しの大きさ", v)]["負け"]) == (4, 2, 2) and abs(r[("押しの大きさ", v)]["平均R"] - m) < 1e-9 for v, m in (("小", 1), ("大", 4))))
c = E.seen_cross(X, look)
ok("4つに分ける:写っていない 入る2・入らない3/写った 入る2・入らない1", [c[k]["回数"] for k in ("写っていない・入る", "写っていない・入らない", "先に写った・入る", "先に写った・入らない")] == [2, 3, 2, 1])
extra = pd.DataFrame(dict(id=ids, **{n: "×" for n in E.SPLIT + E.SPLIT_CK}, 差が損切り幅の3割超_印=["○"] + ["×"] * 7, 差_pips="0"))
extra["K48_all8"] = "○"
W2, n2 = E.split_table(X, cols, mk, extra)
ok("45項目の表の列が先(K48_all8・3割の印)", set(W2["K48_all8"]) == {"○"} and E.side_numbers(X, W2)["差が損切り幅の3割超"]["回数"] == 1 and n2 == E.SPLIT + E.SPLIT_CK)
one = res.iloc[:3].copy(); one.loc[2, ["理由", "出た時刻", "出た値段"]] = ["まだ", "", ""]
o = E.one_line(one)
ok("抜けた足の三角の1行:3回・終わった2・1勝1敗・平均R 1", (o["回数"], o["終わった"], o["勝ち"], o["負け"]) == (3, 2, 1, 1) and abs(o["平均R"] - 1) < 1e-9)
fake.SYNTHETIC_ONLY = False      # 本物の時の止まり方
stops("絵の記録を渡さない", lambda: E.report(res, items, mk, None, extra=extra), "looked")
stops("45項目の表を渡さない", lambda: E.split_table(X, cols, mk, None), "渡っていない")
stops("分ける列が無い", lambda: E.split_table(X, cols, mk.drop(columns="K38_dir"), extra.drop(columns="K38_dir")), "列が無い K38_dir")
stops("分ける列の行が足りない", lambda: E.split_table(X, cols, mk, extra.iloc[:-1]), "行が足りない")
stops("差_pips が空", lambda: E.side_numbers(X, W.assign(差_pips=[""] + ["1"] * 7)), "差_pips に空")
stops("絵の記録の無い回", lambda: E.seen_cross(X, {k: v for k, v in look.items() if k != "SYN3"}), "記録が無い")
fake.SYNTHETIC_ONLY = True

# ---- 悪い向き・項目の幅 ----
row = dict(値=-.2, 値2022=-.1, 値2023=-.3)
ok("2年とも悪い向き+5% → 悪いと書く", J.verdict(row, .01) == J.BAD and J.verdict(row, .2) == J.NOTYET and J.verdict(row | dict(値2023=.1), .01) == J.NOTYET)
n = 160; t = [pd.Timestamp("2022-03-07") + pd.Timedelta(days=k) for k in range(80)] + [pd.Timestamp("2023-03-06") + pd.Timedelta(days=k) for k in range(80)]
ans = {"K09": np.array(["○", "×"] * 80, dtype=object)}
T, tr = J.fake_tables(ans, t, np.ones(n), np.ones(n, bool)); tr["出た値段"] = ["149.900" if k % 2 == 0 else "150.100" for k in range(n)]      # ○ は R=-1、× は R=+1
q, cols = J.join(T, tr); rows = J.judge(q, cols, E); it = [x for x in rows if x["順番"] == "三番目"][0]
ok("項目:○−× = −2、幅も −2〜−2、判定は悪い方", abs(it["値"] + 2) < 1e-6 and abs(it["幅下"] + 2) < 1e-6 and abs(it["幅上"] + 2) < 1e-6 and it["判定"] == J.BAD)
ok("下書きにも出る", f"{J.BAD} 1、" in J.draft(rows) and f"K09:{J.BAD}" in J.draft(rows))

# ---- お金は 1% と 2% だけ ----
tm = pd.to_datetime(["2023-03-01 10:00", "2023-03-01 11:00"])
o, _mo, _sm = M.report(pd.DataFrame({"in": tm, "out": tm + pd.Timedelta(minutes=5), "R": [2.0, -1.0], "pips": [20.0, -10.0], "入る値段": 150.0, "損切り": 149.0}))
g = o[o["期間"].str.startswith("全")].set_index("1回に賭ける割合")["元手の倍"].to_dict()
ok("賭けは1%と2%だけ。元手 1.02×0.99=1.0098、1.04×0.98=1.0192", g == {0.01: 1.01, 0.02: 1.019})
print("違い", ng)
