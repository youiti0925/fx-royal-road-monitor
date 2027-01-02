"""実験。観測専用 / READY通知不可 / 売買未使用。手順IZ: 王道を 1 回数えた後に、案(列 49・形 49・賭け方 9)をまとめて比べる(IDEA_PLAN と直し 1〜36、PREREG_ROYAL1.md 追記 28・29・33・35)。
追記 35:e0・e1・E3_e0・E8_e0・E6・G8 も 2,415 場面(主に入らない場面は主 = 0)で比べ、形と同じ 1 つの組。e0 の値段は tables/step_iz_e0e1.csv.gz(code/step_iz_e0e1.py)。
この 6 形は、その形だけで続けて売買して同じ向きを持っている場面を 0(決め 88)。持っている間 = その形の走らせた結果の終わりの足が閉じるまでで、数える時に自動で決まる。
今ある step_ix_* は直さず呼ぶだけ。案は 1 つ = 1 行で必ず出る。答えは 残った / 残らない / 回数不足 / 判定しない の 4 つ。

本物(門を全部通った後だけ。1 分ずつ、済むまで同じ命令を繰り返す):
  python3 -B step_iz_compare.py outcomes 秒 --作業 DIR     (案ごとの 1 場面ずつの R を DIR に作る。DIR は repo の外)
  python3 -B step_iz_compare.py compare --作業 DIR         -> tables/IZ_COMPARE.csv・IZ_COMPARE.txt・IZ_IDEAS_WRITEBACK.csv(1 回だけ)
  python3 -B step_iz_compare.py decisions                  (決めが要る所の一覧)
試し(作り物だけ): python3 -B step_iz_test.py
本物の決めは research_pdca/v7_scenes/IZ_DECISIONS.csv(列 key,value)。1 つでも無ければ止まる。作り物の時だけ下の「仮」を使う。"""
import hashlib
import importlib.util
import io
import json
import pickle
import re
import sys
import time
from math import erfc
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
from scipy.stats import t as student

CODE = Path(__file__).resolve().parent; FOLDER = CODE.parent; ROOT = FOLDER.parents[1]; TAB = FOLDER / "tables"
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(CODE))
WIN, LOSE, SHORT, NOJ = "残った", "残らない", "回数不足", "判定しない"
START, MID, END = (pd.Timestamp(x) for x in ("2022-02-11", "2023-02-01", "2024-02-01"))
MIN_WEEKS, MIN_YEAR = 20, 30                      # 追記 25・27
TOP, ALPHA = 3, .05
UNDECIDED_COLS = ("T1", "T2", "F4", "L14", "M2", "M11", "M15")      # 良いはずの側が「決めない」(IDEA_PLAN 決まり 4)
FORM_IDS = [f"S{i}" for i in range(1, 10)] + [f"P{i}" for i in range(1, 13)] + [f"X{i}" for i in range(1, 19)] + [f"E{i}" for i in range(1, 9)] + ["R1", "R2"]
COL_IDS = [f"T{i}" for i in range(1, 10)] + [f"F{i}" for i in range(1, 5)] + [f"L{i}" for i in range(1, 15)] + [f"M{i}" for i in range(1, 23)]
G_IDS = [f"G{i}" for i in range(1, 10)]
ADDED = ["e0", "e1", "E3_e0", "E8_e0"]             # 追記 35 で足した形
E0_FORMS = ADDED + ["E6", "G8"]                    # e0・e1 の表を使う形
FAMILY = FORM_IDS + ADDED + ["G8"]                 # 前の年の上位 3 を選ぶ 1 つの組
NOT_JUDGED = ("E1_e0", "E2_e0", "E4_e0")           # 中身は e0 と同じ。e0 の行で比べる

# 計画に書いていない決め: key -> (聞く事, 選べる値, 作り物で使う仮の値)
DECISIONS = {
    "列の片側の下限": ("列の比べで、良い側・ほかの側のそれぞれ、前の年と後の年に何回要るか。足りない列は「回数不足」", ("30", "20", "10"), "30"),
    "列の前の年の向き": ("前の年の差が良い向きでない列が上位 3 に入った時、後の年だけで残ってよいか", ("前の年も良い向きが要る", "後の年だけでよい"), "前の年も良い向きが要る"),
    "形の確かさの出し方": ("形の差の確率は、列と同じ「週と 4 週のまとまりの厳しい方」でよいか(追記 27 は 19 の形の決め)", ("週と4週",), "週と4週"),
    "形の一族": ("「前の年で上位 3」は足した形も合わせて全部で 1 回か、損切り・利確・降り方・入り方の組ごとか", ("全部まとめて", "組ごと"), "全部まとめて"),
    "利確形の2倍未満": ("利確を替える形で、利確が損切りの 2 倍に足りなくなる場面は比べから外すか、入れるか", ("外す", "入れる"), "外す"),
    "後で入る形の入らない場面": ("主より後に入る形(E5・E7 など)が入らなかった場面は 0 と数えるか、比べから外すか", ("0", "外す"), "0"),
    "置けない場面": ("主より前にも入る形で、損切り・利確が置けない場面は「入らない = 0」でよいか", ("0", "外す"), "0"),
    "E6の判定": ("E6(半分を場面が分かった時に入る)を 2,415 場面で比べるか", ("比べる",), "比べる"),
    "入り直しの数え方": ("R1・R2 は、主の損得に入り直しの損得を足した物と主を比べる形でよいか", ("足した合計",), "足した合計"),
    "まぐれの数え方": ("「まぐれでも良く見える数」の「良く見える」は、良い向きで 5% の列の数でよいか", ("良い向きで5%",), "良い向きで5%"),
    "G1の丸の数": ("G1 の ○ の数は、王道の一番目と同じ項目(止める 4 項目と K59 を除く)で数えるか", ("一番目と同じ", "全部"), "一番目と同じ"),
    "賭け方の当たり": ("賭け方 G1〜G9 は何がどうなれば「残った」か(計画に当たりの決め方が無い)", ("数を並べるだけ",), "数を並べるだけ"),
    "早く入る形の持っている間": ("早く入る 6 形で、その形だけで続けて売買して同じ向きを持っている場面はどう数えるか", ("0(入らない)。入った事にした差は横に並べるだけ",), "0(入らない)。入った事にした差は横に並べるだけ"),
    "G8の線の所": ("G8 の「線の所で入る」はどの値段を使うか", ("場面が分かった時(e0)の値段",), "場面が分かった時(e0)の値段"),
}


def stop_if(bad, message):
    if bad: raise SystemExit("止まる: " + message)


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, CODE / f); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def rd(p): return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")


def spec(path=None):
    S = rd(path or FOLDER / "IDEA_SPEC_BY_DESIGNER.csv")
    want = set(COL_IDS + FORM_IDS + G_IDS)
    stop_if(S.番号.duplicated().any() or set(S.番号) != want, f"案の作り方の番号が 107 個と違う {sorted(set(S.番号) ^ want)}")
    return S.set_index("番号")


def decisions(path):
    stop_if(not Path(path).is_file(), f"決めが無い({Path(path).name})。python3 -B step_iz_compare.py decisions で一覧")
    D = rd(path); got = dict(zip(D.key, D.value))
    bad = [k for k, (_q, ok, _d) in DECISIONS.items() if got.get(k) not in ok]
    stop_if(bool(bad), f"決まっていない・知らない値の決めがある {bad}")
    return got


def fake_decisions(**kw): return {k: v[2] for k, v in DECISIONS.items()} | kw


# ================= 門 =================
def gate_counted(tab=TAB):
    """(a) 王道を 1 回数えた印。ほかの何より先。"""
    stop_if(not (tab / "ROYAL1_RESULT.json").exists() or not (tab / "ROYAL1_TRADES.csv.gz").exists(), "王道を 1 回数えた後だけ(tables/ROYAL1_RESULT.json と ROYAL1_TRADES.csv.gz が要る)")


def looked_all(ids, looked, fh3, lst, root=ROOT):
    """(b) 主より前に入る形の門。ids = 2,415 場面。looked = LOOKED.csv、fh3 = LOOKED_FH3.csv、lst = step_fh3_list.csv の表。1 つでも欠け・同じ文・指紋違いなら止まる。"""
    for name, X in (("LOOKED.csv", looked), ("LOOKED_FH3.csv", fh3), ("step_fh3_list.csv", lst)):
        stop_if(X.name.duplicated().any(), f"{name} に同じ場面が 2 行")
    L, F, T = looked.set_index("name"), fh3.set_index("name"), lst.set_index("name")
    stop_if(set(F.index) != set(T.index), f"LOOKED_FH3 と絵の一覧の場面が違う(欠け {len(set(T.index) - set(F.index))}・余り {len(set(F.index) - set(T.index))})")
    off = [i for i in T.index if (F.at[i, "picture"], F.at[i, "sha256"]) != (T.at[i, "picture"], T.at[i, "sha256"])]
    stop_if(bool(off), f"見た絵・指紋が絵の一覧と違う {len(off)} 行 {off[:3]}")
    need = sorted(set(ids)); miss = [i for i in need if i not in F.index and i not in L.index]
    stop_if(bool(miss), f"絵を見た記録が無い場面 {len(miss)} 行 {miss[:3]}")
    seen, digest = {}, {}
    for i in need:
        r = F.loc[i] if i in F.index else L.loc[i]
        p = Path(root) / r.picture
        if p not in digest: digest[p] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        stop_if(digest[p] is None, f"{i}: 絵が無い {r.picture}")
        stop_if(digest[p] != r.sha256.strip(), f"{i}: 絵の指紋が見た時と違う")
        why = r.reason.strip()
        stop_if(len(why) < 20, f"{i}: 理由が短い")
        stop_if(why in seen, f"{i}: 理由が {seen.get(why)} と同じ文")
        stop_if(r.enter.strip() not in ("yes", "no"), f"{i}: enter が yes/no でない")
        seen[why] = i
    return len(need)


def verified(paths, book=None):
    """(c) 表が、照らした時の中身のままか(docs/research/VERIFIED_TABLES.csv の一番新しい指紋)。"""
    import verified_tables
    V = rd(book or ROOT / "docs/research/VERIFIED_TABLES.csv")
    for p in paths:
        p = Path(p).resolve(); name = str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p); q = V[V["table"] == name]
        stop_if(not len(q) or verified_tables.sha(p.read_bytes()) != q.sha.iloc[-1], f"照らした記録が無いか、照らした後に中身が替わった表 {name}")


NOT_EVIDENCE = ("入る時刻", "降りる予定", "次の", "週の引け", "日本", "ロンドン", "月末")


def no_later_bars(name, X, entry):
    """列の表の「何を見て決めたか」の時刻が、入る時刻より後なら止まる。entry = {id: 入る時刻_utc}。時刻を残していない列の先読みは、これでは分からない。"""
    cols = [c for c in X.columns if ("時刻" in c or "発表" in c) and not any(w in c for w in NOT_EVIDENCE)]
    for c in cols:
        for i, v in zip(X.id, X[c].astype(str)):
            late = [s for s in re.findall(r"20\d\d-\d\d-\d\d[ T]\d\d:\d\d", v) if pd.Timestamp(s) > pd.Timestamp(entry[i])]
            if late: stop_if(True, f"{name} の {c}: 入る時刻より後の足を見ている({i} {late[0]})")
    return len(cols)


TABLES = ("step_iz_e0e1.csv.gz", "step_ix_count.csv.gz", "step_ix_tf.csv.gz", "step_ix_l.csv.gz", "step_ix_m1.csv.gz", "step_ix_m2.csv.gz",
          "step_ix_bsbe.csv.gz", "step_ix_bsbe_all.csv.gz", "step_ix_bt.csv.gz", "step_ix_bx.csv.gz", "step_dw7_main.csv.gz")


def same_as_counted(tab=None):
    """王道を数えた時の表と同じ中身か(ROYAL1_RESULT.json の指紋)。"""
    tab = tab or TAB
    J = json.loads((tab / "ROYAL1_RESULT.json").read_text(encoding="utf-8"))["指紋"]
    for f in ("ROYAL1_TRADES.csv.gz", "step_ck_items3.csv.gz", "step_dw7_main.csv.gz"):
        stop_if(hashlib.sha256((tab / f).read_bytes()).hexdigest() != J.get(f), f"数えた時と指紋が違う {f}")


def gates_real():
    gate_counted()
    import os
    os.chdir(ROOT)
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    import conditions_gate, looked_gate, table_gate
    conditions_gate.require(FOLDER)
    RC = _load("iz_rc", "royal_count.py"); table_gate.require(FOLDER, RC.TABLE, RC.must())
    D7 = rd(TAB / "step_dw7_main.csv.gz")
    looked_gate.require(FOLDER, list(D7.id[D7["形"].isin(["e2", "c_cf"]) & D7["組_合わせ"].isin(["主", "重ね"])]))
    verified([TAB / t for t in TABLES])
    same_as_counted()
    entry = dict(zip(D7.id, D7.入る時刻_utc))
    for t in ("step_ix_tf.csv.gz", "step_ix_l.csv.gz", "step_ix_m1.csv.gz", "step_ix_m2.csv.gz"): no_later_bars(t, rd(TAB / t), entry)


def gate_pictures():
    A = rd(TAB / "step_ix_bsbe_all.csv.gz")
    stop_if(len(A) != 2415, f"場面が 2,415 でない {len(A)}")
    return looked_all(A.id, rd(FOLDER / "LOOKED.csv"), rd(FOLDER / "LOOKED_FH3.csv"), rd(TAB / "step_fh3_list.csv"))


# ================= 1 場面ずつの R(step_ix_* を呼ぶだけ)=================
def _sim(B, 足, sc, form=None):
    r = B.走らせる(足, sc, form)
    return None if r["できない"] or r["R"] is None else float(r["R"]), r


def pairs(rows):
    """rows = [(id, 主R, 形R)]。どちらかが無い(まだ・外す)行は除く。"""
    return pd.DataFrame([r for r in rows if r[1] is not None and r[2] is not None and np.isfinite(r[1]) and np.isfinite(r[2])], columns=["id", "主R", "形R"])


def s_pairs(B, M, 足, main, T, n, base):
    """損切りの形。T = step_ix_bsbe の表(id が番号)。main = {id: 場面}。base = {id: 主R}。S5 は足の終値で切る形。
    追記 35:2 倍に足りない・置けない場面は、その形では入らない = 0。対象外・分からないは比べない。"""
    rows = []
    for i, sc in main.items():
        r = T.loc[i]
        st = "使う" if n == 5 else r[f"S{n}_状態"]
        if st == "置けない": R = 0.0
        elif st != "使う": R = None
        elif r[f"S{n}_2倍"] != "○": R = 0.0
        elif n == 5: R = _sim(B, 足, sc, M.S5(dict(s=sc.s)))[0]
        else: R = _sim(B, 足, sc, M.損切り形(float(r[f"S{n}_損切り"])))[0]
        rows.append((i, base[i], R))
    return pairs(rows)


def p_pairs(B, BT, 足, main, T, n, base, D):
    """利確を替える形。利確が置けない = 0(追記 35)。型の利確が無い線(P1_対象 ×)は比べない。
    2 倍に足りなくなる場面は比べから外し、数を .attrs["外した"] に残す(追記 16・35)。"""
    rows, cut = [], 0
    for i, sc in main.items():
        r = T.loc[i].to_dict()
        m = r | dict(s=sc.s, E=sc.入る値段, 損切り=sc.損切り, 利確=sc.利確)
        if r.get(f"P{n}_対象") == "×": R = None
        elif r.get(f"P{n}_作れる") != "○": R = 0.0
        elif D["利確形の2倍未満"] == "外す" and r.get(f"P{n}_2倍未満") == "○": R = None; cut += 1
        else:
            form = getattr(BT, f"P{n}")(m); R = 0.0 if form is None else _sim(B, 足, sc, form)[0]
        rows.append((i, base[i], R))
    q = pairs(rows); q.attrs["外した"] = cut
    return q


def x_pairs(BX, 足, main, env, n, base):
    rows = []
    for i, sc in main.items():
        r = BX.ALL[f"X{n}"](足, sc, env)
        rows.append((i, base[i], None if r.get("できない") or r["R"] is None else float(r["R"])))
    return pairs(rows)


def e_value(status, R, notin):
    """入り方の形の 1 場面の R。R = 入った時の結果、notin = 入らない時の扱い("0" か "外す")。"""
    if status == "入る": return R
    if status == "分からない" or status.startswith("対象外"): return None
    if status in ("入らない", "見送り(2倍に足りない)", "置けない", "利確が無い"): return 0.0 if notin == "0" else None
    raise SystemExit(f"止まる: 知らない状態 {status}")


def e_pairs(B, 足, A, n, base, D):
    """A = step_ix_bsbe_all の表(id が番号。主の組・状態・時刻・値段・損切り・利確)。主に入らない場面は 主 = 0。
    主より前に入る回がある形は全部の場面、無い形は主の場面だけ。-> (pairs, 全部の場面か)。E6 は e0_pairs。"""
    name = f"E{n}"; full = bool(((A.主の組 == "主") & (A[f"{name}_主より"] == "前")).any())
    rows = []
    for i, r in A.iterrows():
        ismain = r["主の組"] == "主"
        if not ismain and not full: continue
        main_R = base.get(i) if ismain else 0.0
        st = r[f"{name}_状態"]; R = None
        if st == "入る":
            sc = B.場面(1 if r["向き"] == "買い" else -1, r[f"{name}_時刻"], r[f"{name}_値段"], r[f"{name}_損切り"], r[f"{name}_利確"], 途中入り=r[f"{name}_途中入り"] == "○", id=i)
            R = _sim(B, 足, sc)[0]
        key = "置けない場面" if st in ("置けない", "利確が無い") else "後で入る形の入らない場面"
        notin = D[key] if (key == "置けない場面" or not full) else "0"
        rows.append((i, main_R, e_value(st, R, notin)))
    return pairs(rows), full


TFRANK = dict(W=0, D=1, H4=2, H1=3, M15=4, M5=5)     # step_bn_events と同じ(同じ分に 2 つある時の順)


def order_keys(ids, ev, tri):
    """同じ分に 2 つある時の順 = (線の足の順, 抜けの時刻)。線は step_bn_events、三角(番号の前の部分が step_bl_tri)は線の足だけ。"""
    return {i: (TFRANK[ev.line_tf[i]], ev.brk_t[i]) if i in ev.index else (TFRANK[tri.tf[i.split("_")[0]]], "") for i in ids}


def held(parts):
    """決め 88: 同じ向きを持っている間は新しく入らない。parts = [(入る時刻, 順の鍵, 場面 id, 向き, 終わりの時刻か None)]。
    持っている = 終わりの足が閉じる(終わりの時刻 + 1 分)より前(step_bn_events.holding と同じ)。
    -> 入れない (場面 id, 入る時刻) の集まり。場面の一番目の分が入れなければ、その場面の後の分も入れない。"""
    open_, out, dead, seen = [], set(), set(), set()
    for t, _key, i, sg, end in sorted(parts, key=lambda v: (v[0], v[1], v[2])):
        first = i not in seen; seen.add(i)
        if i in dead: out.add((i, t)); continue
        open_ = [q for q in open_ if q[2] is None or q[2] > t]
        if any(q[1] == sg and q[0] != i for q in open_):
            out.add((i, t))
            if first: dead.add(i)
            continue
        open_.append((i, sg, None if end is None else end + np.timedelta64(1, "m")))
    return out


def e0_pairs(B, 足, A, E, name, main, res, rank):
    """追記 35 の足した形。2,415 場面の全部。E = step_iz_e0e1(番号 (id, 形))。A = step_ix_bsbe_all。主に入らない場面は 主 = 0。
    main = {id: 主の場面}、res = {id: 主の走らせた結果}、rank = {id: (足の順, 抜けの時刻)}。
    その時に入れない(2 倍に足りない・置けない・合図が来ない・三角には無い)= 0。同じ向きをこの形で持っている = 0(決め 88)。
    E3_e0・E8_e0 は、e0 までにその合図がある場面だけ e0 に入る。E6 = e0 と主を半分ずつ。G8 = e0 が 3 分の 1、主が 3 分の 2。
    -> 列 id・主R・形R・形R重ね込み(持っていても入った事にした値。判定に使わない)。"""
    f = "e1" if name == "e1" else "e0"; two = name in ("E6", "G8"); share = {"E6": .5, "G8": 1 / 3}.get(name, 1.0)
    got, parts = [], []
    for i, r in A.iterrows():
        ismain = r["主の組"] == "主"; sg = 1 if r["向き"] == "買い" else -1
        main_R = (None if res[i]["できない"] else res[i]["R"]) if ismain else 0.0
        stop_if(i not in rank, f"{i}: 順の鍵が無い")
        signal = True
        if name in ("E3_e0", "E8_e0"):
            st = r[f"{name}_状態"]
            stop_if(st not in ("入る", "見送り(2倍に足りない)", "置けない", "利確が無い", "対象外", "入らない"), f"{name}: 知らない状態 {st}")
            signal = st not in ("対象外", "入らない")
        w = E.loc[(i, f)]; early = None
        stop_if(w["状態"] not in ("入る", "見送り(2倍に足りない)", "置けない", "利確が無い", "合図が来ない", "三角には無い"), f"{f}: 知らない状態 {w['状態']}")
        if signal and w["状態"] == "入る":
            sc = B.場面(sg, w["入る時刻_utc"], w["入る値段"], w["損切り"], w["利確"], id=i)
            R, o = _sim(B, 足, sc)
            if R is not None or not o["できない"]:
                early = (np.datetime64(w["入る時刻_utc"], "ns"), R); parts.append((early[0], rank[i], i, sg, o["出た時刻"]))
            else: early = (None, None)                               # 走らせられない
        late = None
        if two and ismain and main_R is not None:
            late = np.datetime64(main[i].入る時刻, "ns"); parts.append((late, rank[i], i, sg, res[i]["出た時刻"]))
        got.append((i, main_R, early, late))
    no = held(parts)
    rows, n_held = [], 0
    for i, main_R, early, late in got:
        v = 0.0 if early is None else early[1]
        if main_R is None or v is None: continue
        plain = share * v + (1 - share) * main_R if two else v
        skip_early = early is not None and (i, early[0]) in no
        skip_late = late is not None and (i, late) in no
        now = (share * (0.0 if skip_early else v) + (1 - share) * (0.0 if skip_late else main_R)) if two else (0.0 if skip_early else v)
        n_held += skip_early or skip_late
        rows.append((i, main_R, now, plain))
    q = pd.DataFrame(rows, columns=["id", "主R", "形R", "形R重ね込み"]); q.attrs["持っている"] = int(n_held)
    return q


def r_pairs(B, M, 足, main, Q, P, n, results):
    """入り直し。results = {id: 主の走らせた結果}。形R = 主R + 入り直しの R(起きなければ主のまま)。"""
    rows = []
    for i, sc in main.items():
        r = results[i]
        if r["できない"] or r["R"] is None: continue
        add = 0.0
        if n == 1:
            o = M.R1(P, Q[i], r)
            if o["状態"] == "分からない": continue
            if o["状態"] == "入る":
                add = _sim(B, 足, B.場面(sc.s, o["t"], o["値段"], o["損切り"], sc.利確, id=i))[0]
        else:
            again = M.R2(P, Q[i], r)
            if again is not None: add = _sim(B, 足, again)[0]
        rows.append((i, r["R"], None if add is None else r["R"] + add))
    return pairs(rows)


# ================= 比べる =================
def _weeks(t):
    d = t.values.astype("datetime64[D]").astype(int); return np.unique((d + 3) // 7, return_inverse=True)[1]


def _blocks(t):
    d = t.values.astype("datetime64[D]"); return np.unique((d - np.datetime64("2022-02-07")).astype(int) // 28, return_inverse=True)[1]


def test_value(R, x, t, min_weeks=MIN_WEEKS):
    """x が None なら R の平均、そうでなければ R を x(0/1 か数)で見る傾き。週のまとまり(正規)と 4 週のまとまり(t)の厳しい方。
    -> dict(b, p, lo, hi) か None(週が足りない・x がそろっている)。"""
    R = np.asarray(R, float); n = len(R)
    if n < 2: return None
    w, m = _weeks(t), _blocks(t)
    if len(np.unique(w)) < min_weeks or len(np.unique(m)) < 2: return None
    if x is None:
        b = float(R.mean()); res = R - b; z, den = res, float(n)
    else:
        x = np.asarray(x, float); c = x - x.mean()
        if np.ptp(x) == 0: return None
        den = float(c @ c); b = float(R @ c / den); z = (R - R.mean() - b * c) * c
    sw, s4 = (float(np.sqrt((np.bincount(g, z) ** 2).sum()) / den) for g in (w, m)); df = len(np.unique(m)) - 1
    p_ = lambda s, f: float(f(abs(b) / s)) if s > 1e-12 else (0.0 if abs(b) > 1e-12 else 1.0)
    p = max(p_(sw, lambda v: erfc(v / np.sqrt(2))), p_(s4, lambda v: 2 * student.sf(v, df)))
    half = max(1.6449 * sw, float(student.ppf(.95, df)) * s4)
    return dict(b=b, p=p, lo=b - half, hi=b + half)


def holm(p):
    order = np.argsort(p, kind="stable"); out = np.empty(len(p)); run = 0.0
    for k, i in enumerate(order): run = max(run, (len(p) - k) * p[i]); out[i] = min(1.0, run)
    return out


def _row(番号, **kw):
    base = dict(番号=番号, 何回=0, 何回前の年=0, 何回後の年=0, どう数えたか="", 答え=NOJ, 理由="", 差R=None, 幅下=None, 幅上=None, 前の年の差=None, 後の年の差=None, p=None, 割り増しp=None, 参考_持っていても入った差R=None)
    return base | kw


def _pick_and_test(rows, items, D, test_later, need_prev):
    """前の年の差が大きい順に TOP 個、後の年で 1 回、Holm。items = [(番号, 前の年の差)](回数が足りる物だけ)。"""
    order = sorted(items, key=lambda v: (-v[1], v[0]))                      # 同じ差は番号の順
    top = [k for k, _ in order[:TOP]]
    later = {k: test_later(k) for k in top}
    adj = dict(zip(top, holm(np.array([1.0 if later[k] is None else later[k]["p"] for k in top])))) if top else {}
    for k, prev in order:
        r = rows[k]
        if k not in top:
            r.update(答え=LOSE, 理由=f"前の年の順が上位 {TOP} に入らなかった(後の年では判定していない)"); continue
        got = later[k]
        if got is None: r.update(答え=SHORT, 理由="上位に入ったが、後の年の週が足りない"); continue
        r.update(後の年の差=got["b"], p=got["p"], 割り増しp=float(adj[k]))
        ok = got["b"] > 0 and adj[k] < ALPHA and (prev > 0 or not need_prev)
        r.update(答え=WIN if ok else LOSE, 理由=("前の年の上位 " f"{TOP}。後の年も良い向きで、割り増し後 5% を切った。候補(使っていない期間の 1 回を通るまで、良くなったとは言わない)") if ok else
                 f"前の年の上位 {TOP}。後の年で、良い向き・割り増し後 5%" + ("・前の年も良い向き" if need_prev else "") + " がそろわなかった(まだ分からない)")


def compare_columns(X, side, main, D):
    """X = 列の表(id を番号に、列は文字)、side = {番号: 良い側}、main = DataFrame(id, t, R, 良い数)。-> ({番号: 行}, 一番目の行, まぐれの数)"""
    IC = _load("iz_count", "step_ix_count.py")
    main = main.set_index("id"); X = X.loc[main.index]
    prev = (main.t < MID).values; need = int(D["列の片側の下限"])
    rows, good, ranked = {}, {}, []
    for c in COL_IDS:
        s, sd = X[c], "無" if side[c] == "無し" else side[c]
        if c in UNDECIDED_COLS:
            n = int((~s.isin(IC.NOVAL)).sum())
            rows[c] = _row(c, 何回=n, どう数えたか="値ごとに並べるだけ", 理由="良いはずの側を先に決めていない(IDEA_PLAN 決まり 4)"); continue
        if sd in ("○", "無"):
            pair = ("○", "×") if sd == "○" else ("無", "有")
            bad = set(s) - set(pair) - set(IC.NOVAL)
            stop_if(bool(bad), f"{c}: 知らない値 {sorted(bad)[:3]}")
            g = (s == pair[0]).astype(float).where(s.isin(pair))
        else:
            v = pd.to_numeric(s.where(~s.isin(IC.NOVAL)), errors="raise")
            g = IC.split(v, pd.Series(prev, index=v.index), sd)[0] if v[prev].notna().any() else v * np.nan
        good[c] = g
        have = g.notna().values; k = [int(((g == a).values & m).sum()) for a in (1, 0) for m in (prev, ~prev)]      # 良い前, 良い後, ほか前, ほか後
        z = main[have]; x = g[have].values
        allp = test_value(z.R, x, z.t)
        r = _row(c, 何回=int(have.sum()), 何回前の年=int((have & prev).sum()), 何回後の年=int((have & ~prev).sum()), どう数えたか="良い側の平均R − ほかの平均R(主の場面)。前の年で上位を選び、後の年で 1 回")
        r.update(差R=None if allp is None else allp["b"], 幅下=None if allp is None else allp["lo"], 幅上=None if allp is None else allp["hi"])
        rows[c] = r
        if min(k) < need:
            r.update(答え=SHORT, 理由=f"良い側 前{k[0]}・後{k[1]}、ほか 前{k[2]}・後{k[3]}。どれも {need} 回が要る"); continue
        pv = float(main.R[(g == 1).values & prev].mean() - main.R[(g == 0).values & prev].mean())
        r["前の年の差"] = pv; ranked.append((c, pv))

    def later(c):
        m = good[c].notna().values & ~prev; return test_value(main.R[m], good[c][m].values, main.t[m])
    _pick_and_test(rows, ranked, D, later, D["列の前の年の向き"] == "前の年も良い向きが要る")
    # 一番目:良い側に入った数
    first = _row("列の一番目", 何回=len(main), 何回前の年=int(prev.sum()), 何回後の年=int((~prev).sum()), どう数えたか="良い側に入った列の数と R の傾き(王道の一番目と同じ計り方)")
    got = test_value(main.R, main.良い数, main.t)
    yy = [test_value(main.R[m], main.良い数[m], main.t[m], min_weeks=1) for m in (prev, ~prev)]
    if got is None or None in yy or min(prev.sum(), (~prev).sum()) < MIN_YEAR: first.update(答え=SHORT, 理由="週か回数が足りない")
    else:
        ok = got["p"] < ALPHA and got["b"] > 0 and yy[0]["b"] > 0 and yy[1]["b"] > 0
        first.update(差R=got["b"], 幅下=got["lo"], 幅上=got["hi"], p=got["p"], 前の年の差=yy[0]["b"], 後の年の差=yy[1]["b"], 答え=WIN if ok else LOSE,
                     理由="2 つの年とも良い向きで 5% を切った。候補" if ok else "2 つの年とも良い向き・5% がそろわなかった(まだ分からない)")
    return rows, first, luck(good, main)


def luck(good, main, reps=1000, seed=20270102):
    """まぐれだけでも良く見える列の数: 週ごとに向きをでたらめに入れ替え(R の平均からのずれに ±1)、良い向きで 5% を切る列を数える。-> (列の数×5%, まん中, 上から 5%)"""
    if not good: return (0.0, 0.0, 0.0)
    rng = np.random.RandomState(seed); W, Bk = _weeks(main.t), _blocks(main.t)
    sign = rng.choice([-1.0, 1.0], size=(reps, W.max() + 1))[:, W]
    R = main.R.values.astype(float); Rs = R.mean() + sign * (R - R.mean())
    count = np.zeros(reps)
    for c, g in good.items():
        have = g.notna().values; x = g.values[have].astype(float)
        if len(x) < 2 or np.ptp(x) == 0 or len(np.unique(W[have])) < MIN_WEEKS: continue
        cx = x - x.mean(); den = cx @ cx; Y = Rs[:, have]; b = Y @ cx / den
        Z = (Y - Y.mean(1, keepdims=True) - np.outer(b, cx)) * cx; p = []
        for groups, kind in ((W[have], "z"), (Bk[have], "t")):
            ids, inv = np.unique(groups, return_inverse=True)
            se = np.sqrt(((Z @ np.eye(len(ids))[inv]) ** 2).sum(1)) / den; v = np.abs(b) / np.maximum(se, 1e-12)
            p.append(2 * student.sf(v, len(ids) - 1) if kind == "t" else np.vectorize(erfc)(v / np.sqrt(2)))
        count += (b > 0) & (np.maximum(*p) < ALPHA)
    return (len(good) * ALPHA, float(np.median(count)), float(np.quantile(count, .95)))


def compare_forms(got, when, D, full=()):
    """got = {番号: pairs の表}、when = {id: 入る時刻(主に入らない場面は場面の時刻)}、full = 全部の場面で比べた形。-> {番号: 行}"""
    rows, data, ranked = {}, {}, []
    for k in FAMILY:
        how = "全部の場面で 1 場面ずつの R の差(主に入らない場面は主 = 0)" if k in full else "主と同じ場面で 1 場面ずつの R の差"
        if k not in got: rows[k] = _row(k, どう数えたか=how, 答え=SHORT, 理由="比べる場面が 1 つも無い"); continue
        q = got[k]; t = pd.to_datetime(q.id.map(when)); d = (q.形R - q.主R).values.astype(float); prev = (t < MID).values
        if "持っている" in q.attrs: how += f"。この形で同じ向きを持っている {q.attrs['持っている']} 場面は入らない = 0(決め 88)"
        if q.attrs.get("外した"): how += f"。利確が 2 倍に足りなくなる {q.attrs['外した']} 場面は外した"
        data[k] = (d, t, prev)
        allp = test_value(d, None, t)
        r = _row(k, 何回=len(d), 何回前の年=int(prev.sum()), 何回後の年=int((~prev).sum()), どう数えたか=how, 差R=float(d.mean()) if len(d) else None,
                 幅下=None if allp is None else allp["lo"], 幅上=None if allp is None else allp["hi"])
        if "形R重ね込み" in q: r["参考_持っていても入った差R"] = float((q.形R重ね込み - q.主R).mean())
        rows[k] = r
        if len(d) == 0 or allp is None or min(prev.sum(), (~prev).sum()) < MIN_YEAR:
            r.update(答え=SHORT, 理由=f"全体 {MIN_WEEKS} 週・各年 {MIN_YEAR} 場面が要る(前 {int(prev.sum())}・後 {int((~prev).sum())})"); continue
        r["前の年の差"] = float(d[prev].mean()); ranked.append((k, r["前の年の差"]))

    def later(k):
        d, t, prev = data[k]; return test_value(d[~prev], None, t[~prev])
    groups = [ranked] if D["形の一族"] == "全部まとめて" else [[v for v in ranked if v[0][0].upper() == c] for c in "SPXERG"]
    for g in groups: _pick_and_test(rows, g, D, later, True)
    return rows


def compare_money(tables):
    """tables = {G番号: step_ix_money の表} -> {番号: 行}。当たりの決め方が無いので、数を並べるだけ。"""
    rows = {}
    for k in G_IDS:
        if k == "G8": continue                                     # G8 は形として比べる(追記 35)
        t = tables.get(k)
        if t is None: rows[k] = _row(k, どう数えたか="数えていない", 答え=SHORT, 理由="並びが作れない"); continue
        a = t[t.期間 == "全期間"]
        text = " / ".join(f"{r['組']}: {int(r['回数'])}回 元手{r['元手の倍']:.2f}倍 減り{100 * r['一番大きい減り']:.0f}%" for r in a.to_dict("records"))
        rows[k] = _row(k, 何回=int(a.回数.max()), どう数えたか="お金の決まりを主の並びに当てた。" + text, 理由="賭け方に「残った」の決め方が計画に無い。数を並べるだけ(決めが要る)")
    return rows


# ================= 出す =================
def assemble(S, colrows, first, formrows, grows, variants=None):
    """案 1 つ = 1 行。抜けがあれば止まる。variants = {判定しない形の名前: 回数}"""
    rows = dict(colrows) | dict(formrows) | dict(grows)
    want = COL_IDS + FORM_IDS + G_IDS + ADDED
    miss = [k for k in want if k not in rows]
    stop_if(bool(miss), f"行の抜けた案 {len(miss)} {miss[:5]}")
    out = [first | dict(案="", 名前="良い側に入った列の数")]
    for k in want: out.append(rows[k] | (dict(案="", 名前="比べる形 " + k) if k in ADDED else dict(案=" ".join(sorted(set(S.at[k, "案"].split()))), 名前=S.at[k, "名前"])))
    for name in NOT_JUDGED:
        out.append(_row(name, 何回=int((variants or {}).get(name, 0)), どう数えたか="数だけ", 理由="判定しない(中身は e0 と同じ。e0 の行で比べた)") | dict(案="", 名前="比べる形 " + name))
    X = pd.DataFrame(out)
    stop_if(not set(X.答え) <= {WIN, LOSE, SHORT, NOJ}, "知らない答えの言葉")
    stop_if(X.番号.duplicated().any(), "同じ案が 2 行")
    cols = ["番号", "案", "名前", "何回", "どう数えたか", "答え", "理由"]
    return X[cols + [c for c in X.columns if c not in cols]]


def writeback(X):
    """IDEAS.csv の id ごとの state・result・next(IDEAS.csv は書き換えない)。"""
    got = {}
    for r in X.to_dict("records"):
        for i in r["案"].split(): got.setdefault(i, []).append(r)
    out = []
    for i in sorted(got):
        rs = got[i]; judged = [r for r in rs if r["答え"] != NOJ]
        result = "。".join(f"{r['番号']} {r['名前']}: {r['答え']}({r['何回']}回)" for r in rs) + "。IZ_COMPARE.csv"
        nxt = "使っていない期間で 1 回確かめる(所有者に聞いてから)" if any(r["答え"] == WIN for r in rs) else "決め方を決めてから数える" if not judged else "記録に残す(まだ分からない)"
        out.append(dict(id=i, state="数えた" if judged else "表あり", result=result, next=nxt))
    return pd.DataFrame(out, columns=["id", "state", "result", "next"])


def header(X, 運, n_tried_other="追記 16 の 19 の形・手順 PM・TW・EJ・ヒントは別の一族(この表の数に入っていない)"):
    n = X.答え.value_counts().to_dict()
    return "\n".join(["実験。観測専用 / READY通知不可 / 売買未使用。案をまとめて比べた(IDEA_PLAN)。主・判定・数える 1 回は変えない。",
                      f"試した案: 列 49・形 49・賭け方 9(G8 は形として比べた)。ほかに列の一番目 1、足した形 {len(ADDED)}(形・G8 と 1 つの組)、判定しない形 {len(NOT_JUDGED)}。{n_tried_other}。",
                      f"答えの数: " + "・".join(f"{k} {n.get(k, 0)}" for k in (WIN, LOSE, SHORT, NOJ)),
                      f"まぐれだけでも良く見える列の数: 列の数×5% = {運[0]:.1f}。週ごとに向きを入れ替えた 1,000 回では まん中 {運[1]:.0f}・20 回に 1 回は {運[2]:.0f} 以上。",
                      "「残らない」は「まだ分からない」の意味。小さい差は見逃す(勝つ割合の差 8 点で 4 回に 1 回しか見つからない)。",
                      "相場の波と良い側の出やすさが 6 週以上続く時は、差が無くても出る割合が狙いより高い(追記 26)。", ""])


# ================= 本物 =================
def _work(argv):
    stop_if("--作業" not in argv, "--作業 DIR が要る")
    p = Path(argv[argv.index("--作業") + 1]).resolve(); stop_if(p == ROOT or ROOT in p.parents, "作業の置き場は repo の外"); p.mkdir(parents=True, exist_ok=True); return p


TODO = FORM_IDS + ADDED + G_IDS


def outcomes(sec, work):
    t0 = time.time()
    gates_real()
    D = decisions(FOLDER / "IZ_DECISIONS.csv")
    gate_pictures()                                                       # 主より前に入る形の R を作る前に必ず
    B = _load("ix_base_iz", "step_ix_base.py"); 足 = B.本物の足()
    p = work / "iz_outcomes.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}
    main = {s.id: s for s in B.主の場面()}
    if "base" not in got:
        res = {i: B.走らせる(足, s) for i, s in main.items()}
        T = rd(TAB / "ROYAL1_TRADES.csv.gz").set_index("id")
        bad = [i for i, r in res.items() if not r["できない"] and r["終わった"] and (r["理由"] != T.at[i, "理由"] or abs(r["部分"][-1]["値段"] - float(T.at[i, "出た値段"])) > 5e-4)]
        stop_if(bool(bad), f"主の結果が数えた表と違う {len(bad)} 行")
        got["base"] = res; p.write_bytes(pickle.dumps(got))
    base = {i: (None if r["できない"] else r["R"]) for i, r in got["base"].items()}
    M = _load("ix_bsbe_iz", "step_ix_bsbe.py"); sys.modules["ix_bsbe_main"] = M; BT = _load("ix_bt_iz", "step_ix_bt.py"); BX = _load("ix_bx_iz", "step_ix_bx.py"); G = _load("ix_money_iz", "step_ix_money.py")
    S = rd(TAB / "step_ix_bsbe.csv.gz").set_index("id"); A = rd(TAB / "step_ix_bsbe_all.csv.gz").set_index("id"); T = rd(TAB / "step_ix_bt.csv.gz").set_index("id")
    env, RR = None, None
    E = rd(TAB / "step_iz_e0e1.csv.gz").set_index(["id", "形"])
    stop_if(len(E) != 2 * len(A) or E.index.duplicated().any() or set(E.index.get_level_values(0)) != set(A.index), "e0・e1 の表の場面が 2,415 と違う")
    for k in TODO:
        if k in got: continue
        if time.time() - t0 > sec: break
        if k in E0_FORMS:
            ev = rd(TAB / "step_bn_events.csv.gz").set_index("id")
            rank = order_keys(A.index, ev, rd(TAB / "step_bl_tri.csv.gz").set_index("id"))
            got[k] = (e0_pairs(B, 足, A, E, k, main, got["base"], rank), True); p.write_bytes(pickle.dumps(got)); continue
        n = int(k[1:])
        if k[0] == "S": got[k] = (s_pairs(B, M, 足, main, S, n, base), False)
        elif k[0] == "P": got[k] = (p_pairs(B, BT, 足, main, T, n, base, D), False)
        elif k[0] == "E": got[k] = e_pairs(B, 足, A, n, base, D)
        elif k[0] == "X":
            if env is None:
                from step_dw6_k03_by_designer import windows
                HN = _load("iz_hn", "step_hn_build.py"); ms = list(main.values())
                env = dict(指標=sorted({np.datetime64(a, "ns") for _, _, a, _ in windows()}), 場面=ms, K08=BX.k08_map(ms), A1=BX.A1_from_book(HN.Book(HN.load_raw())), ふだんの差=BX.usual_spread(足))
            got[k] = (x_pairs(BX, 足, main, env, n, base), False)
        elif k[0] == "R":
            if RR is None:
                R_ = _load("ix_bsbe_real_iz", "step_ix_bsbe_real.py"); P = R_.load_real(); Q = R_.get_Q(P); RR = (P, Q)
            got[k] = (r_pairs(B, M, 足, main, RR[1], RR[0], n, got["base"]), False)
        else:
            got[k] = _money(B, G, 足, main, k, D)
        p.write_bytes(pickle.dumps(got))
    left = [k for k in TODO if k not in got]
    print("済", len(TODO) - len(left), "/", len(TODO), "残り", left[:5])


def _money(B, G, 足, main, k, D):
    both = B.主の場面(("主", "重ね")); q = G.並び(足, both)
    if k == "G1":
        T = rd(TAB / "step_ck_items3.csv.gz").set_index("id")
        drop = ("K03", "K05", "K06", "K08", "K59") if D["G1の丸の数"] == "一番目と同じ" else ("K59",)
        cols = [c for c in T.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit() and c not in drop]
        q["丸の数"] = (T.loc[q.id, cols] == "○").sum(axis=1).values
    if k == "G5": q["前の含み"] = G.前の含み(足, both)
    if k == "G6": return G.G6(G.G6の並び(足, list(main.values())))
    return getattr(G, k)(q)


def write_outputs(X, 運, out):
    names = [out / "IZ_COMPARE.csv", out / "IZ_COMPARE.txt", out / "IZ_IDEAS_WRITEBACK.csv"]
    stop_if(any(p.exists() for p in names), "案の比べはもう 1 回出してある")
    X.to_csv(names[0], index=False, encoding="utf-8")
    body = "\n".join(f"{r['番号']} {r['名前']} | {r['何回']}回 | {r['答え']} | {r['理由']}" for r in X.to_dict("records"))
    names[1].write_text(header(X, 運) + body + "\n", encoding="utf-8")
    writeback(X).to_csv(names[2], index=False, encoding="utf-8")


def compare_real(work):
    gates_real()
    D = decisions(FOLDER / "IZ_DECISIONS.csv"); gate_pictures()
    got = pickle.loads((work / "iz_outcomes.pkl").read_bytes())
    left = [k for k in TODO if k not in got]
    stop_if(bool(left), f"outcomes が済んでいない {left[:5]}")
    S = spec(); IC = _load("iz_count_r", "step_ix_count.py")
    _m, X = IC.load()                                                      # 主と id・向き・入る時刻が合わなければ止まる
    D7 = rd(TAB / "step_dw7_main.csv.gz"); A = rd(TAB / "step_ix_bsbe_all.csv.gz")
    good = rd(TAB / "step_ix_count.csv.gz").set_index("id").良い数.astype(float)
    base = {i: r["R"] for i, r in got["base"].items() if not r["できない"] and r["R"] is not None}
    e = D7.set_index("id").入る時刻_utc
    main = pd.DataFrame(dict(id=list(base), R=list(base.values()))); main["t"] = pd.to_datetime(main.id.map(e)); main["良い数"] = main.id.map(good)
    main = main.sort_values(["t", "id"]).reset_index(drop=True)
    colrows, first, 運 = compare_columns(X, S.良いはずの側.to_dict(), main, D)
    when = dict(zip(A.id, A.主_時刻.where(A.主_時刻 != "", A.場面の時刻_e0))) | e.to_dict()
    formrows = compare_forms({k: got[k][0] for k in FAMILY if len(got[k][0])}, when, D, full={k for k in FAMILY if got[k][1]})
    grows = compare_money({k: got[k] for k in G_IDS if k in got and k != "G8"})
    variants = {k: int((A[f"{k}_状態"] == "入る").sum()) for k in NOT_JUDGED}
    write_outputs(assemble(S, colrows, first, formrows, grows, variants), 運, TAB)
    print((TAB / "IZ_COMPARE.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["decisions"]:
        for k, (q, ok, d) in DECISIONS.items(): print(f"{k} | {q} | 選ぶ: {' / '.join(ok)} | 仮: {d}")
    elif a[:1] == ["outcomes"] and len(a) == 4: gate_counted(); outcomes(float(a[1]), _work(a))
    elif a[:1] == ["compare"] and len(a) == 3: gate_counted(); compare_real(_work(a))
    else: print(__doc__)
