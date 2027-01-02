"""実験。観測専用 / READY通知不可 / 売買未使用。王道を 1 回だけ数える入口(設計者が書いた。決まりは PREREG_ROYAL1.md)。
一番最初に門を通す。1 つでも通らなければ、本物の値動きを開く前に止まる:
  study_gate(書類と所有者の OK)→ conditions_gate(45 項目)→ table_gate(古い値・調べていない列)→ looked_gate(数える回の絵を全部見た記録)
その後:道具 2 つ(royal_engine_by_designer・step_ed_engine)で 1 回ずつたどり、1 つでも違えば止まる。持っている・いないも自分で当て直し、表と違えば止まる。
出す物:tables/ROYAL1_TRADES.csv.gz(1 回 1 行)と ROYAL1_RESULT.json(数)。どちらかがもうあれば数えない(1 回だけの決まり)。
並べる形:主/三角だけの主/K03・K05・K06・K08 の × を除いて当て直した物(追記 12)。主を後から選び直さない。
損切りの目印の山谷を、入る前にもう越えている場面が 1 つでもあれば止まる(D69。追記 17)。入り方・損切り・利確を変えた形は別の物(追記 16・17)で、ここでは数えない。"""
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path
sys.dont_write_bytecode = True
FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
os.chdir(ROOT)                                 # 値段の足は repo の一番上からの道で読む。どこから動かしても同じにする
sys.path.insert(0, str(ROOT / "scripts"))
import study_gate  # noqa: E402

STUDY = FOLDER.parent / "oudo1"                # 数える前の書類 5 つ(PREREG・FIDELITY・ASSUMPTIONS・SOURCES・OWNER_APPROVAL)と見本の絵の置き場


def papers():
    """書類と所有者の OK。通らなければ、値動きを開く前に止まる。"""
    # K60 見本の絵と所有者の OK / K62 読んだ資料と AI が決めた物の一覧 / K63 決まりを結果より先に git へ入れたか
    study_gate.require(STUDY)


def shown(study=None):
    """所有者に見せた紙・表が、返事の後に替わっていないか。紙と表の指紋を書いた DESIGN.md は、返事より前にコミットした物のままか。"""
    import datetime as dt
    import re
    import subprocess
    study = Path(study or STUDY); git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    sp = importlib.util.spec_from_file_location("okpack", FOLDER / "code/step_ok_pack.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    P.paper_unchanged(study); P.tables_unchanged(study); d = str(study / "DESIGN.md")
    said = dt.datetime.fromisoformat(re.search(r"(?m)^timestamp: (\S+)", (study / "OWNER_APPROVAL.md").read_text(encoding="utf-8")).group(1).replace("Z", "+00:00"))
    last = git("log", "-1", "--format=%cI", "--", d)
    if not last or git("status", "--porcelain", "--", d) or dt.datetime.fromisoformat(last.replace("Z", "+00:00")) >= said:
        raise SystemExit("数えない: 紙と表の指紋(DESIGN.md)が、所有者の返事より前にコミットした物と違う")


papers()
import conditions_gate  # noqa: E402
import looked_gate  # noqa: E402
import table_gate  # noqa: E402
import verified_tables  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

TAB = FOLDER / "tables"
TABLE = TAB / "step_ck_items3.csv.gz"          # 45 項目をつないだ最後の表
MAIN = TAB / "step_dw7_main.csv.gz"            # 場面・損切り・利確・組(追記 17)
MARKS2 = "step_ee_marks2.csv.gz"                # 分けて見る印の表(今の主の表 dw7 で作り直した物)
PLUS = TAB / "step_dw8_main.csv.gz"            # 流し忘れた 3 日の 5 場面を足した物(FIX 335・336)。「5 場面を足した時の合計」の 1 行だけに使う
PLUS_SHA = "a0614ad6503693fa6f5e20ba09574462260c47bf7ba821a207f910da0a855bc8"     # 数える前に git に入れた物。中身が変われば止まる
PLUS_IDS = ("X6850", "X6851", "X6852", "X6853", "X6854")
FROZEN = TAB / "royal1_frozen.csv"             # 入る前に決めた損切り・利確の封(K52・D08。royal_freeze_by_designer.py が作る)
EXTRA = ("利確", "損切り", "入る値段", "入る時刻_utc", "数える組")
EXEMPT = ("K59",)                              # 数えた後に書く(M703)
SKIP4 = ("K03", "K05", "K06", "K08")           # 追記 12 で横に並べる形
SHAPES = ("xB", "xC", "xD")                    # 並べるだけの降り方(入り直し無し)
EPS = 1e-6


def _load(name, file):
    sp = importlib.util.spec_from_file_location(name, FOLDER / "code" / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def stop_if(bad, message):
    if bad: raise SystemExit("数えない: " + message)


def read(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")


def trades(rows, G, B, E2):
    """rows(id・向き・入る時刻_utc・入る値段・損切り・利確)を損切りか利確まで持つ。道具 2 つの答えが違えば止まる。"""
    fake = bool(rows.id.str.startswith("SYN").all())
    stop_if(getattr(study_gate, "SYNTHETIC_ONLY", False) and not fake, "試験用の門では、作り物の場面しか通せない")
    if not fake: gates()                          # 本物の場面は、どこから呼ばれても、門と「もう数えてある」を通す(追記 25)
    ix = pd.Index(G.t); stop_if(len(G.t) != B.n or not (G.t == B.t).all(), "2 つの道具の足が違う"); out, bad = [], []
    for r in rows.to_dict("records"):
        s = {"買い": 1, "売り": -1}[r["向き"]]; t = np.datetime64(r["入る時刻_utc"], "ns"); px, st, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        stop_if(t not in ix, f"{r['id']}: 入る時刻の 1 分足が無い")
        k0 = ix.get_loc(t); first, _, _, inn = G.side(s)
        stop_if(abs(float(inn[k0]) - px) > 5e-4, f"{r['id']}: 入る値段が、その時の始値と違う")
        stop_if(not (s * (px - st) > EPS and s * (tp - px) > EPS), f"{r['id']}: 損切りか利確が、入る値段の反対側に無い")
        stop_if(s * (tp - px) < 2 * s * (px - st) - EPS, f"{r['id']}: 利確が損切りの 2 倍に足りない")
        why, k, got, _ = G.sim(s, k0, st, tp); a = E2.trade(B, None, s, "xA", B.entry_index(t), px, st, tp)[0]
        two = ("まだ", None, None) if a["why"] == E2.OPEN else (a["why"], int(a["i_out"]), round(float(a["px_out"]), 3)); one = ("まだ", None, None) if why == "まだ" else (why, k, round(got, 3))
        if one != two: bad.append((r["id"], [n for n, a_, b_ in zip(("理由", "出た足", "出た値段"), one, two) if a_ != b_])); continue      # 勝ち負けは文に出さない
        jump = why == "利確" and s * (float(first[k]) - tp) > EPS
        out.append({"id": r["id"], "向き": r["向き"], "入る時刻": str(t)[:16], "出た時刻": "" if why == "まだ" else str(G.t[k])[:16], "理由": why, "入る値段": r["入る値段"],
                    "出た値段": "" if why == "まだ" else f"{got:.3f}", "損切り": r["損切り"], "利確": r["利確"], "利確が窓で飛んだ": "○" if jump else "", "始値との差_pips": f"{100 * s * (float(first[k]) - tp):.1f}" if jump else ""})
    stop_if(bad, f"2 つの道具の答えが違う {len(bad)} 回 {bad[:3]}"); return pd.DataFrame(out)


def hold(res, order):
    """時刻順に、同じ向きを持っていない時だけ入る。-> 主に残る id。同じ分は order(足の大きさ・抜けた時刻・id)の順。"""
    keep, until = [], {"買い": "", "売り": ""}
    for r in sorted(res.to_dict("records"), key=lambda r: (r["入る時刻"], order[r["id"]], r["id"])):
        if r["入る時刻"] <= until[r["向き"]]: continue            # 出た 1 分足の始まりと同じ分に入る時は、まだ持っている
        keep.append(r["id"]); until[r["向き"]] = r["出た時刻"] or "9999"
    return keep


def count(T, M, marks, order, G, B, E2, report, looked=None):
    """T = 45 項目の表、M = 場面の表、marks = 印の表。-> (1 回 1 行の表, 数)"""
    live = M[M["形"].isin(["e2", "c_cf"]) & M["組_合わせ"].isin(["主", "重ね"])]
    K = [c for c in T.columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit() and c not in EXEMPT]
    items, mk = T.set_index("id")[K], marks.set_index("id").drop(columns=["利確が窓で飛んだ"], errors="ignore"); R = trades(live, G, B, E2).set_index("id", drop=False)

    def part(ids, res, judge=False):
        if not ids: return {"回数": 0, "注": "この組の回は無い"}
        q = res.loc[ids].reset_index(drop=True); m = mk.loc[ids].reset_index().merge(q[["id", "利確が窓で飛んだ", "始値との差_pips"]], on="id")
        return report(q.drop(columns=["利確が窓で飛んだ", "始値との差_pips"]), items.loc[ids].reset_index(), m, B, extra=T, looked=looked, judge=judge)

    main = list(live.id[live["組_合わせ"] == "主"]); mine = hold(R, order); stop_if(set(mine) != set(main), f"持っている・いないを当て直すと、主の組が表と違う {len(set(mine) ^ set(main))} 回 {sorted(set(mine) ^ set(main))[:5]}")
    tri = list(M.id[(M["形"] == "c_cf") & (M["組_三角だけ"] == "主")]); Rt = R.loc[[i for i in R.index if i.endswith("_cf")]]
    stop_if(set(hold(Rt, order)) != set(tri), "三角だけの組が表と違う")
    four = hold(R[~(items.loc[R.index, list(SKIP4)] == "×").any(axis=1)], order)
    out = {"主": part(main, R, judge=True), "三角だけの主": part(tri, R), "重ね(同じ向きを持っている時に出た回。主に混ぜず、別に数える)": part(list(live.id[live["組_合わせ"] == "重ね"]), R), "K03・K05・K06・K08 の × を除いて当て直した形": part(four, R)}
    if looked is not None:
        yes = [i for i in main if looked[i] == "yes"]; out["絵を見て 入る とした回(主のうち)"] = part(yes, R); out["絵を見て 入らない とした回(主のうち)"] = part([i for i in main if looked[i] != "yes"], R)
    return R.assign(組=["主" if i in set(main) else "重ね" for i in R.id], 三角だけの主=["○" if i in set(tri) else "" for i in R.id]), out


def sealed(M, names, table=None):  # K52
    """損切り・利確・入る値段・入る時刻・向きが、数える前に git に入れた封と同じか。違う・無い・作り直した時は止まる(K52)。"""
    z = _load("rc_freeze", "../../v7_guard/code/freeze.py").load_frozen(table or FROZEN); q = M.set_index("id").loc[names]
    stop_if(set(z) != set(names), f"封の場面と数える場面が違う {len(set(z) ^ set(names))}")
    bad = [i for i, r in zip(q.index, q.to_dict("records")) if r["向き"] != z[i]["side"] or r["入る時刻_utc"][:16] != z[i]["entry_bar_utc"][:16].replace(" ", "T")
           or any(abs(float(r[a]) - z[i][b]) > EPS for a, b in (("入る値段", "entry"), ("損切り", "stop"), ("利確", "target")))]
    stop_if(bad, f"封の値段と違う場面 {len(bad)} {bad[:5]}")


def fresh_stop(rows, m1):
    """損切りの目印の 5 分足の山谷を、入る前にもう越えていたら止まる(入る足とその後は読まない)。"""
    z = _load("rc_s6", "check_s6_broken_by_designer.py").broken(rows, m1); bad = z[z["目印"] != "越えていない"]
    stop_if(len(bad), f"損切りの目印をもう越えている・見つからない場面が {len(bad)} {list(bad.id)[:5]}")


def orders():
    """同じ分に 2 つ出た時の順:上の足の線、先に抜けた方、id(追記 5)。場面の表を作った step_dy_group と同じ元の列から。"""
    ev, bl, cf = read(TAB / "step_bn_events.csv.gz").set_index("id"), read(TAB / "step_bl_tri.csv.gz").set_index("id"), read(TAB / "step_cx2_tri_confirmed.csv.gz").set_index("id")
    rank = {"W": 0, "D": 1, "H4": 2, "H1": 3, "M15": 4, "M5": 5}; o = {i: (rank[a], b) for i, a, b in zip(ev.index, ev.line_tf, ev.brk_t) if a in rank}
    return o | {i + "_cf": (rank[bl.at[i, "tf"]], t) for i, t in zip(cf.index, cf["次の足_終わり"])}


def marks_table(tab=None):
    """印の表。今の主の表 step_dw7_main から作り直した step_ee_marks2 だけを読む(code/step_ee2_marks.py。F812)。古い表は読まない。"""
    return read((tab or TAB) / MARKS2)


def scope():
    # K68 波形と王道が先。時間帯の手法は最後
    return "王道(資料の 45 項目)。時間帯で選ぶ手法ではない。結果を見て、別の手法に替えない"


def head(names, R):
    # K64 何を調べたか(通貨・足・期間・回数・入る理由)を、普通の日本語で一番上に書く
    kind = R["id"].str.endswith("_cf"); n = int((R["組"] == "主").sum())
    return {"手法": scope(), "通貨と期間": "ドル円 2022-02-11〜2024-01-31(前にも何度も使った期間。良い数でも、勝てる証拠とは言わない)",
            "足": "線は日足〜5 分足、場面は 5 分足と 15 分足。線の所は 1 分足で入り、三角は次の 5 分足か 15 分足を確かめてから入る",
            "値段の元": "FXCM という会社の過去の値段。楽天の値段ではない",  # K70
            "印だけで止めない条件": "大きな発表と中央銀行の会見は、前後 60 分に印(60 分は AI が選んだ数字。確認の紙の K04)。日足と 4 時間足の向きが食い違う回は、組を分けて出す(確認の紙の K12)",  # K04
            "回数": f"線を抜けて戻って返した所と、三角を抜けた所。見つけた場面 {len(names)}(うち三角 {int(kind.sum())})、同じ向きを持っていない時に入る主 {n}",
            "入る理由": "線を抜けた → 線へ戻った → 1 分足が前の山(売りは谷)を越えた。三角は、外で閉じて、次の足も外へ進んだ。条件の ○× は止めずに記録だけ。止めるのは、利確が損切りの 2 倍に足りない時だけ",
            "費用": "買値と売値の差は引いてある。注文のずれと、日をまたぐ金利は引いていない(引いた時の数は、この後の費用の表)", "決まりの指紋": sha(STUDY / "PREREG.md")}  # K63


def before():
    # K67 悪い結果の後に別の手法へ飛ばない。前の回の負けの原因と、今回変えた所を、結果の前に出す
    t = (STUDY / "PREREG.md").read_text(encoding="utf-8").splitlines(); out = [x[2:] for x in t if x.startswith(("- 前の回で分かった負けの原因", "- 今回それを直すために変える所"))]
    stop_if(len(out) != 2, "PREREG に、前の回の負けの原因と、今回変える所の 2 行が無い"); return out


def weak():
    # K69 分からない事・弱い所を先に言う。確かめた物と、確かめていない物を分ける
    t = (ROOT / "docs/research/fable_review2/JUDGED.md").read_text(encoding="utf-8").split("## 知らせる", 1)[1].split("\n## ", 1)[0]
    k = [x.split(". ", 1)[1].replace("**", "") for x in t.splitlines() if x[:1].isdigit() and ". " in x[:4]]; stop_if(len(k) != 10, f"弱い所の一覧が 10 個でない {len(k)}")
    sure = ["1 回ずつの勝ち負けは、別々に書いた 2 つのプログラムで同じ答え", "入る値段は、入る時刻の 1 分足の始まりの値段と同じ", "損切り・利確・入る時刻は、数える前に記録した物と同じ",
            "数える場面の絵は全部、数える前に AI が見て「入る・入らない」を書いた", "条件の ○× の表は、作った係とは別の係が、決まりの文から作り直して照らした"]      # どれも、違えばここまで来る前に止まる
    return {"弱い所": k, "確かめた物": sure, "確かめていない物": ["別の期間でも同じか(この後、使っていない期間で 1 回だけ)", "楽天など本物の業者の値段・差・注文のずれ", "ドル円の外", "勝ち負けの理由(1 回ずつの振り返りは、この後に書く)"]}


def scenes(M):
    """数える場面の id(主と重ね)。"""
    return list(M.id[M["形"].isin(["e2", "c_cf"]) & M["組_合わせ"].isin(["主", "重ね"])])


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def shape_path(mode): return TAB / f"ROYAL1_TRADES_{mode}.csv.gz"


def shape_tables(R, M, G, B, E2):
    """降り方 B・C・D の 1 回 1 行の表。列と行と組は主の表 R のまま(持っている・いないは当て直さない)。出た所と理由だけ降り方ごと。"""
    F = _load("rc_forms", "step_rc_forms.py"); q = M[M.id.isin(R.id)]
    X = F.forms(q, G, B, E2, F.make_lines(q), only=SHAPES); X = X[X["入り直し"] == "無し"]; out = {}
    for mode in SHAPES:
        p = X[X["形"] == mode].set_index("id"); stop_if(set(p.index) != set(R.id) or p.index.duplicated().any(), f"{mode} の回が主の表と違う")
        p = p.loc[list(R.id)]
        out[mode] = R.assign(理由=p["理由"].values, 出た時刻=p["出た時刻"].values, 出た値段=["" if pd.isna(v) else f"{float(v):.3f}" for v in p["出た値段"]], 利確が窓で飛んだ="", 始値との差_pips="")
    return out


def same_rows(T, M):
    """45 項目の表と場面の表が、同じ場面を 1 行ずつ持つか。数え始める前に見る。"""
    for n, t in (("45 項目の表", T), ("場面の表", M)): stop_if(t["id"].duplicated().any(), f"{n}に同じ場面が 2 行ある {sorted(t.id[t.id.duplicated()])[:5]}")
    lack = set(T.id) - set(M.id); stop_if(lack, f"45 項目の表にあるのに場面の表に無い {len(lack)} {sorted(lack)[:5]}")
    lack = set(scenes(M)) - set(T.id); stop_if(lack, f"数える場面なのに 45 項目の表に無い {len(lack)} {sorted(lack)[:5]}")


def same_marks(X, T, M):
    """印の表が、今の場面の表・45 項目の表と同じ物から作られているか(F812: 前の損切りの表で作ったまま数える所だった)。"""
    stop_if(X["id"].duplicated().any() or set(X["id"]) != set(M["id"]), "印の表の場面が、場面の表と違う")
    X, t, m = X.set_index("id"), T.set_index("id"), M.set_index("id").loc[X["id"]]
    for a, b, src in (("向き", "向き", m), ("組_合わせ", "組_合わせ", m), ("組_三角だけ", "組_三角だけ", m), ("根拠の数", "axis_n", t), ("K38_name", "K38_name", t), ("K38_dir", "K38_dir", t), ("K48_all8", "K48", t), ("差_pips", "差_pips", t)):
        k = [i for i in X.index if i in src.index]; x, y = X.loc[k, a], src.loc[k, b]
        bad = (x.astype(float) - y.astype(float)).abs() > 1e-6 if a in ("差_pips", "根拠の数") else x != y
        stop_if(bad.any(), f"印の表の {a} が、今の表と違う {int(bad.sum())} 行 {list(bad.index[bad])[:5]}")


def verified(paths, book=None):
    """照らし終わった表か。照らした記録(docs/research/VERIFIED_TABLES.csv)の一番新しい指紋と、今の中身が違えば止まる。"""
    V = read(book or ROOT / "docs/research/VERIFIED_TABLES.csv")
    for p in paths:
        name = str(Path(p).resolve().relative_to(ROOT)) if Path(p).resolve().is_relative_to(ROOT) else str(p); q = V[V["table"] == name]
        stop_if(not len(q) or verified_tables.sha(Path(p).read_bytes()) != q["sha"].iloc[-1], f"照らした記録が無いか、照らした後に中身が替わった表 {name}")


K23_TABLE = TAB / "step_sl_k23b.csv.gz"   # K36 の帯が替わって作り直した版があればそれ。水平の線の 4 条件の数(0〜4)を読む表。step_ed_report.K23_TABLE と同じ名前でなければ試験が落ちる


def same_k23(T, K):
    """4 条件の数の表が、45 項目の表の K23 を作った物と同じか。答えが 1 行でも違えば止まる。"""
    x = K.set_index("id")["K23"]; stop_if(not x.index.is_unique or set(x.index) != set(T["id"]), "水平の線の 4 条件の表の場面が、45 項目の表と違う")
    y = T.set_index("id")["K23"]; bad = y != x.loc[y.index]; stop_if(bad.any(), f"水平の線の 4 条件の表の答えが、45 項目の表と違う {int(bad.sum())} 行 {list(bad.index[bad])[:5]}")


_PASSED = []


def gates():
    """本物の足に触る前に必ず通す物。1 つでも通らなければ止まる。同じ動きの中では 1 回だけ。"""
    # K61 数える回の絵を、AI が 1 枚ずつ開いて書いた記録があるか(looked_gate)
    done = [p for p in (TAB / "ROYAL1_TRADES.csv.gz", TAB / "ROYAL1_RESULT.json", *map(shape_path, SHAPES)) if p.exists()]; stop_if(done, f"もう 1 回数えてある {done}")
    if _PASSED: return
    shown()
    conditions_gate.require(FOLDER); table_gate.require(FOLDER, TABLE, must()); M = read(MAIN)
    verified([TABLE, MAIN, TAB / MARKS2, K23_TABLE]); same_rows(read(TABLE), M); same_marks(marks_table(), read(TABLE), M); same_k23(read(TABLE), read(K23_TABLE))
    looked_gate.require(FOLDER, scenes(M) + list(M.id[(M["形"] == "c") & (M["2倍以上"] == "○")]) + list(PLUS_IDS)); _PASSED.append(True)


def main():
    gates(); M = read(MAIN); names = scenes(M); told = {"前の回": before(), **weak()}      # 書けない物があれば、数える前に止まる
    stop_if(hashlib.sha256(PLUS.read_bytes()).hexdigest() != PLUS_SHA, "流し忘れた 5 場面の表が、数える前に決めた物と違う"); W = read(PLUS)
    c = M[(M["形"] == "c") & (M["2倍以上"] == "○")]; look_c = list(c.id)   # 抜けた足で入る三角(比べるための参考の 1 行)。数えるなら、その絵も先に見る
    look = read(FOLDER / "LOOKED.csv").set_index("name")["enter"].to_dict(); T = read(TABLE); stop_if(set(names) - set(T.id), "45 項目の表に無い場面がある")
    for a, b in (("利確", "利確"), ("損切り", "損切り"), ("入る値段", "入る値段"), ("入る時刻_utc", "入る時刻_utc"), ("数える組", "組_合わせ")): stop_if((T.set_index("id")[a] != M.set_index("id").loc[T.id, b]).any(), f"45 項目の表の {a} が場面の表と違う")
    sealed(M, names)
    D, E2, S = _load("rc_eng1", "royal_engine_by_designer.py"), _load("rc_eng2", "step_ed_engine.py"), _load("rc_rep", "step_ed_report.py")
    m1, _ = D.load(); fresh_stop(M.set_index("id", drop=False).loc[names + look_c], m1); fresh_stop(W[W.id.isin(PLUS_IDS)], m1)
    R, out = count(T, M, marks_table(), orders(), (G := D.Engine()), (B := E2.Bars(m1)), E2, S.report, look)
    for name, job in (("抜けた足で入る三角(参考の1行)", lambda: break_line(c, G, B, E2, S, look)), ("流し忘れた5場面を足した時の合計(参考の1行)", lambda: plus_line(M, W, PLUS_IDS, orders(), G, B, E2, S))):
        try: out[name] = job()                    # 参考の行が止まっても、数えた事は必ず記録に残す(黙ってもう 1 度数えない)
        except (Exception, SystemExit) as e: out[name] = {"出せなかった": str(e)}
    out = {"はじめに": head(names, R) | told} | out
    R.to_csv(TAB / "ROYAL1_TRADES.csv.gz", index=False, compression="gzip")
    try:                                          # 並べるだけの表。作れなくても・書けなくても、数えた事は必ず記録に残す
        shapes = shape_tables(R, M, G, B, E2)
        for mode, t in shapes.items(): t.to_csv(shape_path(mode), index=False, compression="gzip")
    except (Exception, SystemExit) as e:          # 途中まで書けた物は、この回で作った物だけ(前からある時は gates が止めている)
        shapes = {}; out["降り方 B・C・D"] = {"出せなかった": str(e)}
        for mode in SHAPES: shape_path(mode).unlink(missing_ok=True)
    out["指紋"] = {"step_ck_items3.csv.gz": sha(TABLE), "ROYAL1_TRADES.csv.gz": sha(TAB / "ROYAL1_TRADES.csv.gz"), "step_dw7_main.csv.gz": sha(MAIN), MARKS2: sha(TAB / MARKS2), K23_TABLE.name: sha(K23_TABLE), "royal1_frozen.csv": sha(FROZEN)} | {shape_path(m).name: sha(shape_path(m)) for m in shapes}
    (TAB / "ROYAL1_RESULT.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v.get("混ぜた", v.get("三角", {})).get("全体", v) if "混ぜた" in v or "三角" in v else v for k, v in out.items()}, ensure_ascii=False, indent=1, default=str))


def break_line(c, G, B, E2, S, look):
    """抜けた足で入る三角(形 c)の 1 行。確かめ後の三角と並べるだけで、主の判定には使わない。持っている・いないは c の中だけで当てる。"""
    R = trades(c, G, B, E2); tf = read(TAB / "step_bl_tri.csv.gz").set_index("id")["tf"]; rank = {"W": 0, "D": 1, "H4": 2, "H1": 3, "M15": 4, "M5": 5}
    keep = hold(R, {i: (rank[tf[i]], "") for i in R.id}); return S.one_line(R[R.id.isin(keep)])


def plus_line(M, W, ids, order, G, B, E2, S):
    """流し忘れた場面を足して、持っている・いないを当て直した時の合計(1 行)。主の判定には使わない。条件の列は無いので項目の比べにも入れない。"""
    extra = W[~W.id.isin(M.id)]; stop_if(sorted(extra.id) != sorted(ids), f"足す場面が決めた物と違う {list(extra.id)[:6]}")
    stop_if(not W.set_index("id").loc[M.id].equals(M.set_index("id")), "足した表の、前からある行が違う")
    live = W[W["形"].isin(["e2", "c_cf"]) & W["組_合わせ"].isin(["主", "重ね"])]; R = trades(live, G, B, E2); keep = hold(R, order | {i: (9, "") for i in ids})
    return {"足した id": list(ids), "そのうち入る回": [i for i in keep if i in ids], "合計": S.one_line(R[R.id.isin(keep)])}


def must():
    return [c for c in read(TABLE).columns if len(c) == 3 and c[0] == "K" and c[1:].isdigit() and c not in EXEMPT] + list(EXTRA)


if __name__ == "__main__":
    main()
