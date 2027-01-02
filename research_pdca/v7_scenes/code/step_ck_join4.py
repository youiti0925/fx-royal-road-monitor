"""実験。観測専用 / READY通知不可 / 売買未使用。手順CK 4回目(決め 92〜97): step_ck_join3 の写し。表の名前は step_ck_swap4、「届いた線」は step_ck_stage3。
前の道具の説明: 設定の表 tables/step_ck_plan3.csv だけを見てつなぐ。勝ち負けは読まない。
python -B step_ck_join4.py            点検だけ(問題を全部並べる。何も書かない)
python -B step_ck_join4.py --join     問題が0の時だけ step_ck_items3.csv.gz と step_ck_diff3.csv を書く
python -B step_ck_join4.py --selftest 理由・内訳が ○× と別の元だと止まる事などを、仮の小さい表で確かめる
表の名前・列の名前はこのプログラムに書かない(設定の表の列の見出しと id だけを知っている)。"""
import csv
import gzip
import re
import hashlib
import importlib.util
import io
import subprocess
import sys
import tempfile
from pathlib import Path
from collections import Counter
import pandas as pd

_sw = importlib.util.spec_from_file_location("step_ck_swap", Path(__file__).resolve().parent / "step_ck_swap4.py"); SW = importlib.util.module_from_spec(_sw); _sw.loader.exec_module(SW)
sys.dont_write_bytecode = True
TAB = Path(__file__).resolve().parents[1] / "tables"
PLAN = "step_ck_plan3.csv"


_READ = {}


def load(tab, name):
    p = next((q for q in (tab / f"{name}.csv.gz", tab / f"{name}.csv") if q.exists()), None)
    if p is None: return None
    key = (str(p), p.stat().st_mtime_ns, p.stat().st_size)          # 同じ表は1回だけ読む
    adds = add_paths(tab)                                           # 足りない行だけ足す表
    for A in adds: key += (A.stat().st_mtime_ns, A.stat().st_size)
    F = tab / PATCH.get(name, "-")                                  # 利確が変わった行だけの上書き(step_fe)
    if F.exists(): key += (F.stat().st_mtime_ns, F.stat().st_size)
    if key not in _READ:
        t = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
        if adds: t = filled(tab, name, added(tab, name, t))
        _READ[key] = patched(tab, name, t) if F.exists() else t
    return _READ[key]


ADD = "step_dw6_add4.csv"
ADD_WIDE = "step_fa2_add4.csv.gz"
PATCH = {"step_dw6_cols": "step_fe_cols.csv"}     # 利確の 2 行は土台 step_dw7_main に入っている


def patched(tab, name, t):
    """利確を置き直した行だけ書き換える。書き換える前の値が「前」の値と違えば止める。"""
    a = pd.read_csv(tab / PATCH[name], comment="#", dtype=str, keep_default_na=False)
    t = t.set_index("id", drop=False).copy()
    for r in a[a.id.isin(t.index) & (a["前"] != a["新"]) & a["項目"].isin(t.columns)].to_dict("records"):
        i, k = r["id"], r["項目"]
        assert t.at[i, k] in (r["前"], r["新"]), ("前の値が違う", i, k, t.at[i, k], r["前"])
        t.at[i, k] = r["新"]
        if r["理由"] and k + "_理由" in t: t.at[i, k + "_理由"] = r["理由"]
    return t.reset_index(drop=True)


def add_paths(tab):
    return [p for p in (tab / ADD, tab / ADD_WIDE) if p.exists()]


def add_rows(tab):
    """足りない行の表。ADD は縦持ち(元の表・列・id・値)、ADD_WIDE は横持ち(K09_main で始まる列は step_fa2_cols、ほかは step_fa_cols)。"""
    rd = lambda p: pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
    out = []
    if (tab / ADD).exists():
        a = rd(tab / ADD).rename(columns={"表": "元の表", "元の表の名前": "元の表"})
        a["元の表"] = a["元の表"].str.replace(r"^.*/|\.csv(\.gz)?$", "", regex=True); out.append(a)
    if (tab / ADD_WIDE).exists():
        w = rd(tab / ADD_WIDE).melt(id_vars="id", var_name="列", value_name="値")
        w["元の表"] = ["step_fa2_cols" if c.startswith("K09_main") else "step_fa_cols" for c in w["列"]]; out.append(w)
    return pd.concat(out, ignore_index=True).fillna("") if out else pd.DataFrame(columns=["元の表", "列", "id", "値"])


def filled(tab, name, t):
    """横持ちの足し表の行が元の表に空で有る時は、空の欄だけ埋める(空でない欄は変えない)。"""
    if name not in ("step_fa_cols", "step_fa2_cols") or not (tab / ADD_WIDE).exists(): return t
    t = t.set_index("id", drop=False).copy()
    for r in add_rows(tab).to_dict("records"):
        if r["元の表"] == name and r["id"] in t.index and r["列"] in t and t.at[r["id"], r["列"]] == "": t.at[r["id"], r["列"]] = r["値"]
    return t.reset_index(drop=True)


def added(tab, name, t):
    """表に無い id の行だけを足す(ある行は書き換えない)。項目が縦に並ぶ表は (id, 項目) で見る。"""
    a = add_rows(tab); a = a[a["元の表"].isin((name, "step_dw6_main" if name == "step_dw7_main" else name))]
    if not len(a): return t
    long = next((c for c in ("item", "項目") if c in t), "")
    new = {}
    for r in a.to_dict("records"):
        col, v = r["列"], r["値"]
        k = (r["id"], r.get(long, "") if long else "")
        new.setdefault(k, {"id": r["id"], **({long: k[1]} if long else {})})[col] = v
    have = set(zip(t["id"], t[long])) if long else {(i, "") for i in t["id"]}
    rows = [v for k, v in new.items() if k not in have]
    return pd.concat([t, pd.DataFrame(rows)], ignore_index=True).fillna("") if rows else t


def pick(tab, p, need, bad, what, cache):
    """p = 設定の1行。what = 元 / 上書き / 理由 / 内訳。-> 元の表(絞り・鍵の直し済み、id が索引)か None。"""
    name = p["元の表"] if what == "元" else p[what + "の表"]
    tag = f"{p['項目']}/{p['形']} {what}"
    if "?" in name: bad.append(f"{tag}: 表が未定"); return None
    key = (name, p["絞り"] if what == "元" else "", p["鍵の直し"] if what == "元" else "")
    if key not in cache:
        parts = [load(tab, n) for n in name.split("+")]
        if any(x is None for x in parts): bad.append(f"{tag}: 表が無い {name}"); return None
        t = pd.concat(parts)
        if key[1]:
            c, v = key[1].split("=")
            if c not in t: bad.append(f"{tag}: 絞りの列が無い {c}"); return None
            t = t[t[c] == v]
        if key[2]: t = t.assign(id=t.id + key[2].lstrip("+"))
        if t.id.duplicated().any(): bad.append(f"{tag}: id が重なる {name}"); return None
        cache[key] = t.set_index("id", drop=False)
    t = cache[key]
    miss = [i for i in need if i not in t.index]
    if miss: bad.append(f"{tag}: 行が足りない {name} {len(miss)}行 {miss[:3]}"); return None
    return t


def rules_of(text):
    """'対象外>間=×|逆=×;○>間=×' -> {元の値: {上書きの表の値: 新しい値}}"""
    return {a: dict(x.split("=") for x in b.split("|")) for a, b in (r.split(">") for r in text.split(";") if r)}


_MOD = {}


def module(tab, name):
    p = next(q for q in (tab / f"{name}.py", Path(__file__).resolve().parent / f"{name}.py") if q.exists())
    if p not in _MOD:
        sp = importlib.util.spec_from_file_location(name, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); _MOD[p] = m
        if hasattr(m, "SW"): m.SW = SW          # 読む部品も step_ck_swap4 の名前を使う
    return _MOD[p]


EARLY = ("損切りの位置", "ax_fib", "ax_pat_m162", "ax_flip", "axis_n", "K29", "K30", "届いた線", "逆の型", "線なしの答え")   # 後の二段が読む列


def second(tab, P, ids, got, bad):
    """2段目: 1段目でつないだ列だけを行にして、設定の関数を呼ぶ。-> {(項目, 形): (答え, 理由)}"""
    out = {}
    for p in (x for x in P if x["種類"] == "二段"):
        k, shape = p["項目"], p["形"]
        if shape not in ids: continue
        f = getattr(module(tab, p["元の表"]), p["列"]); res = {}; err = []
        for i in ids[shape]:
            try: res[i] = f({c: v.get(i, "") for c, v in got.items()})
            except (KeyError, ValueError) as ex: err.append(f"{i}:{ex}")
        if err: bad.append(f"{k}/{shape}: 2段目を作れない {len(err)}行 {err[0]}"); continue
        out[k, shape] = res
        if k in EARLY:
            got.setdefault(k, {}).update({i: v[0] for i, v in res.items()}); got.setdefault(f"{k}_理由", {}).update({i: v[1] for i, v in res.items()})          # 後の二段が読む
    return out


LEFT = {}             # 場面の時刻の答えのまま(主)の数
PARTIAL = {}          # 内訳の (項目, 形): (つないだ行, 合わなくて空の行)


def plan(tab):
    """設定の表。土台の行の表名で @土台 を置き換える。"""
    P = pd.read_csv(tab / PLAN, comment="#", dtype=str, keep_default_na=False).to_dict("records")
    base = [x["元の表"] for x in P if x["種類"] == "土台"]
    alias = {x["項目"]: x["元の表"] for x in P if x["種類"] == "別名"}
    P = [x for x in P if x["種類"] not in ("土台", "別名")]
    for x in P:
        for c in ("元の表", "上書きの表", "理由の表", "内訳の表"):
            if base: x[c] = x[c].replace("@土台", base[0])
            x[c] = alias.get(x[c], x[c])
    return P


def left_over(tab, P, got):
    """場面の時刻の答えが残っていないか: 主の行が step_ck_items の 項目_scene と同じで 項目_ck と違う。設定の「残り」の行に理由が無い項目は止める。"""
    old = load(tab, "step_ck_items")
    if old is None or "数える組" not in got: return []
    old = old.set_index("id"); why = {x["項目"]: x["決まり"] for x in P if x["種類"] == "残り" and x["決まり"]}
    main = [i for i, g in got["数える組"].items() if g == "主" and i in old.index]
    bad = []
    for c in old.columns:
        k = c[:-3]
        if not c.endswith("_ck") or f"{k}_scene" not in old or k not in got: continue
        n = [i for i in main if got[k].get(i) == old.at[i, f"{k}_scene"] != old.at[i, c]]
        LEFT[k] = len(n)
        if n and k not in why: bad.append(f"{k}: 場面の時刻の答えが残る(主) {len(n)}行 {n[:3]}。設定に理由が無い")
    return bad


WORDS = "step_fr2_words"          # K36 の空の理由と K20 の記号だけの理由(id・項目・理由)。理由だけを書き換える。○× は変えない


def words(tab, got, bad):
    t = load(tab, WORDS)
    if t is None:
        if tab == TAB: bad.append(f"理由の表が無い {WORDS}")     # 自己点検の置き場には無い
        return
    item = next(c for c in ("項目", "item") if c in t)
    for r in t.to_dict("records"):
        if r["理由"] and r["id"] in got.get(r[item], {}): got.setdefault(f"{r[item]}_理由", {})[r["id"]] = r["理由"]


# 後から来る表。あれば新しい元、無ければ設定の元のまま。どちらを使ったかは TABLE_SOURCES.csv の「入力:」の行と 1 行目の文に書く
USED = {}                                                           # 表の名前 -> 使ったファイル(None = まだ無い)
SHAPES = ("e2", "c", "c_cf")
RECORD = {"step_fz_marks": ("足が無くて遅れた分", "理由_足欠け", "合図の足から入るまでの分", "理由_分", "山の内側へ戻っている", "理由_戻り", "入る値段と山の差pips", "理由_値段差", "戻った1分足の数", "理由_戻り足数")}
NAMES = "step_fs8_names"          # 型の名前(縦持ち: id・型を見る項目・前の名前・新しい名前)。記録の列。○× は変わらない
EXTRA = {}                        # 表の行をそのまま 1 id 1 欄にまとめた記録の列
NG = "×"
NOTES = []                        # 止めないで出す照らし
BEFORE = {}                       # 前の値の列
LASTP = {}                        # つなぎに使った設定(作り直しの確かめで同じ物を使う)
WHY = {"K27": "K27_値幅の比+K27_値幅が縮んだ+K27_線の向こうに注文+K27_上の足と同じ向き+K27_step10+K27の足", "K42": "抜けの始まり+前に外で閉じた本数+K42_確認の足の時刻"}
NEXT = {  # 表: (答えを替える項目, 理由の文だけ替える項目, 値の列)
    SW.GB: (("K09", "K31", "K40", "K36", "K29", "K30", "ax_fib", "ax_flip"), (), ("K09_main_届いた物=K09_届いた物_新", "軸_戻り距離pips", "軸_役割の線距離pips=軸_役割の線距離pips_新", "K36_日足の帯も入れる", "ax_flip_日足の帯も入れる", "K30_日足の帯も入れる", "K29_日足の帯も入れる",
                      "K36_決め47", "K09_決め47", "K40_決め47", "K30_決め47", "K29_決め47")),      # 日足の帯も と 決め47 は比べる列
    "step_it2_cols": (("K18", "K45"), ("K44",), ()),      # K45 が変わると 2 段目の K47〜K50 も変わる
    "step_fr5_brk": (("K27", "K42"), (), ()),
    SW.FR: (("K24", "K28", "K41"), (), ("K41_name", "K24_cross")),
    SW.K43T: (("K43",), (), ()),      # 決め 87。_前 には表の K43_1回目の戻り を使い、SW.FR の K43 と照らす(SW.K43_BEFORE)
    SW.FS: (("K25", "K33", "K34", "K38", "K39", "逆の型"), (), ("K38_name", "K38_side", "K38_kind", "K38_dir", "K38_型の向き", "K38_入る向きと型の向きが同じ", "K38_main", "K33_main_状態", "型の線までATR", "軸_型の値段", "軸_型_距離pips", "軸_型の近さ", "K25_state", "K25_内訳")),
    "step_tr_k23k22": (("K22",), (), ()),
    SW.TR4: (("K06", "K01"), (), ("K01_味方の数", "K01_逆の数")),      # K47〜K49 の列は答えに使わず照らすだけ(check_k01)
    SW.TR3: (("K23", "K57", "K20"), (), ()),      # 決め56〜58。_前 は前の段の表(SW.TR3_BEFORE)の答えと照らす
    SW.K23T: (("K23",), (), ()),      # 決め 70。TR3 の後に当てる
    SW.WK: (("K24", "K41"), (), ("逆向きの足=逆向きの足_新", "逆向きの足_line_理由=逆向きの足_理由", "K42_戻りの後", "K24_cross", "K41_name", "K41_足の時刻", "K24_足", "K24_時刻",
             "K24_はらみ足だけで○", "K24_ひげで落とした足", "K24_下限なし", "K41_下限なし", "逆向きの足_下限なし")),      # 決め 69。FR の後に当てる(FR の古い値を上書きする)
}
BREAK = {      # 答えを次の表に替えた項目の内訳は、同じ表の列にする(plan3 の古い内訳の表を使わない)。K01 は古い内訳と理由が全行で同じ、K14・K45 は stale_breakdown
    SW.TR4: {"K06": "K06_印+K06_下げATR+K06_上げATR"}, SW.GB: {"K09": "K09_4時間の線+K09_日足の線+K09_日足の帯+K09_届いた物_新", "K40": "K40_足の時刻+K40_足の分足+K40_足の種類+K40_帯の名前+K40_帯_下+K40_帯_上"},
    "step_tr_k23k22": {"K22": "K22_場面の足+K22_形で足りる+K22_距離_終値から+K22_距離_入る値段から"}, SW.TR3: {"K23": "K23_場面の線+K23_場面の条件数_新+K23_役割の線_まん中+K23_役割の条件数_新+K23_近い_新"},
    "step_fr5_brk": {"K27": "K27_値幅の比+K27_値幅が縮んだ+K27_線の向こうに注文+K27_上の足と同じ向き"}, SW.K43T: {"K43": "K43_回数+K43_深さ+K43_戻って触れた足"},
    SW.K45T: {"K45": "K45_足+K45_状態+K45_RSI+K45_MACD+K45_シグナル+K45_ヒスト"}}
BREAK[SW.K23T] = {"K23": "+".join(f"{a}_{b}" for a, bs in (("場面の線", ("値段", "条件1", "条件2", "条件3", "条件4", "条件数")), ("役割の帯", ("下", "上", "条件数", "近い"))) for b in bs)}
K14_BREAK = "K14_足+K14_main_値段+K14_main_山谷の足+K14_main_割った足"
LATER = ((SW.K57T, "K57", SW.TR3), (SW.K27T, "K27", "step_fr5_brk"), (SW.K25T, "K25", SW.FS), (SW.K39T, "K39", SW.FS))   # 決め 92・94・96・100 の表(表, 項目, 前の段の表)
if SW.K57T: NEXT[SW.K57T] = (("K57",), (), ())          # _前 は step_tr3_cols と同じ(前の段の答え = SW.TR3_BEFORE)
if SW.K27T:
    NEXT[SW.K27T] = (("K27",), (), ()); BREAK[SW.K27T] = BREAK["step_fr5_brk"]
if SW.K25T: NEXT[SW.K25T] = (("K25",), (), ("K25_内訳", "K25_state"))
if SW.K39T: NEXT[SW.K39T] = (("K39",), (), ())
BREAK_OLD_OK = ("K01",)      # 新しい表に金利・中銀・リスクの列が無い。古い内訳と理由の文が全行で同じ(中銀は check_k01 が毎回照らす)
COMPARE = {"step_fp3_k31": ("K31_深さ_入る時刻", "K31_61_8超_入る時刻", "K31_78_6超_入る時刻"),
           "step_as2_ema": ("EMA25_場面の足_答え", "K49_EMA25_場面の足", "EMA25_1時間足_答え", "K49_EMA25_1時間足"),
           "step_as2_vix": ("K01_VIX", "K47_ファンダ_VIX", "リスクの向き_VIX"),
           SW.K43T: ("K43_1回目の戻り", "K43_1回目の深さ", "K43_前の戻りの後から", "K43_前の戻りの後からの深さ"),
           SW.K38S: ("K38_strict",)}
WHY27 = "K27_値幅の比+K27_値幅が縮んだ+K27_線の向こうに注文+K27_上の足と同じ向き+K27_step10+K27の足"
WHY42 = "抜けの始まり+前に外で閉じた本数+K42_確認の足の時刻"


def k57_from(tab, t, ids):
    """決め 92 の K57 の表は「前の答え」の欄も山谷を足して測り直すので、step_tr3_cols の K57 の列と 1 マスずつ照らす:
    違うマスは全部 step_bi57_diff.csv にあって、その「前」が step_tr3_cols の値。-> 合わない id"""
    old = load(tab, SW.TR3); p = tab / "step_bi57_diff.csv"
    if old is None or not p.exists(): return list(ids)
    old = old.set_index("id"); D = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
    said = {(r.id, r.列): (r.前, r.後) for r in D.itertuples()}
    cols = [c for c in t.columns if c.startswith("K57")]
    return [i for i in ids if any(t.at[i, c] != old.at[i, c] and said.get((i, c)) != (old.at[i, c], t.at[i, c]) for c in cols)]


def newer(tab, P, ids, bad, before=None):
    """後から来る表を設定に差し込む。行が足りない・id が違う・列が無い・言葉が違う時は bad に足す(つながない)。"""
    USED.clear(); BEFORE.clear(); P = [dict(x) for x in P]; base = {i for v in ids.values() for i in v}

    def open_(name, must, cols=()):
        f = next((q for q in (tab / f"{name}.csv.gz", tab / f"{name}.csv") if q.exists()), None); USED[name] = f
        if f is None: return None, ()
        t = load(tab, name)
        if "id" not in t or t["id"].duplicated().any(): bad.append(f"新しい表 {name}: id が無いか重なる"); return None, ()
        odd = sorted(set(t["id"]) - base)
        if odd: bad.append(f"新しい表 {name}: id が違う {len(odd)}行 {odd[:3]}")
        full = []
        for sh in SHAPES:
            if sh not in ids: continue
            n = len(set(ids[sh]) - set(t["id"]))
            if not n: full.append(sh)
            elif sh in must or n < len(ids[sh]): bad.append(f"新しい表 {name}: 行が足りない {sh} {n}行")
        miss = [c for c in cols if c not in t]
        if miss: bad.append(f"新しい表 {name}: 列が無い {miss}"); return None, ()
        return t, full

    def rows(k, shapes, kind="答え"): return [x for x in P if x["項目"] == k and x["種類"] == kind and x["形"] in shapes]

    def value(k, sh, table, col, note):
        P[:] = [x for x in P if not (x["項目"] == k and x["形"] == sh and x["種類"] == "値")]
        P.append({**{c: "" for c in P[0]}, "項目": k, "種類": "値", "形": sh, "元の表": table, "列": col, "決まり": note})


    old = [x for x in P if {"step_fs4_cols", "step_fs9_cols"} & {x["元の表"], x["理由の表"], x["内訳の表"]} and x["項目"][:3] in ("K33", "K34", "K38", "K39") and x["種類"] in ("答え", "値")]
    FS = ("step_fs4_cols", "step_fs9_cols")
    need = {x["列"] for x in old if x["元の表"] in FS} | {c for x in old if x["理由の表"] in FS for c in x["理由の列"].split("+") if c}
    near = ("軸_型の値段", "軸_型_距離pips", "軸_型の近さ")
    names = ("K38_name", "K38_型の向き", "K38_入る向きと型の向きが同じ", "K38_dir")        # fs9 で型の名前が新しくなる値の列。前の値は _前 に残す
    t, full = open_("step_fs9_cols", SHAPES, (*sorted(need), *near, *names)) if old else (None, ())
    if old and USED["step_fs9_cols"] is None: bad.append("新しい表 step_fs9_cols がまだ無い(K33・K34・K38・K39・軸_型の近さ)")
    if t is not None:
        six = load(tab, "step_fs6_cols")                              # 型の名前が替わるだけ。答えは fs6 と全部の行で同じでなければ止まる
        if six is None: bad.append("新しい表 step_fs9_cols: 照らす step_fs6_cols が無い")
        else:
            a, b = t.set_index("id"), six.set_index("id")
            if set(a.index) != set(b.index): bad.append(f"新しい表 step_fs9_cols: fs6 と行が違う {len(set(a.index) ^ set(b.index))}行")
            for c in ("K33_main", "K34_main", "K38_main", "K39_main", "軸_型の近さ"):
                ii = a.index.intersection(b.index); d = list(ii[a.loc[ii, c] != b.loc[ii, c]])
                if d: bad.append(f"新しい表 step_fs9_cols: 答えが fs6 と違う {c} {len(d)}行 {d[:3]}")
        for x in old:
            if x["形"] in full:
                for c in ("元の表", "理由の表", "内訳の表"): x[c] = x[c].replace("step_fs4_cols", "step_fs9_cols")
        odd = sorted(set(t["軸_型の近さ"]) - {"○", "×", "対象外"})
        if odd: bad.append(f"新しい表 step_fs9_cols: 軸_型の近さ の言葉が違う {odd[:3]}")
        for sh in full:
            for c in near: value(c, sh, "step_fs9_cols", c, "軸Bの近さ(2 段目の K29・K30・ax_pat が読む)")
            for c in names:
                for x in rows(c, (sh,), "値"):
                    if x["元の表"] not in FS: value(c + "_前", sh, x["元の表"], x["列"], "前の名前の値")
                value(c, sh, "step_fs9_cols", c, "型の名前が新しい方")
        f = next((q for q in (tab / "step_ee_marks.csv.gz", tab / "step_ee_marks.csv") if q.exists()), None)
        if f is not None:                                             # K38_dir の前の値(つないだ事が無い列。無い行は空)
            e = load(tab, "step_ee_marks"); v = dict(zip(e["id"], e["K38_dir"])); BEFORE["K38_dir_前"] = {i: v.get(i, "") for i in base}

    t, full = open_("step_fw_k36why", SHAPES, ("K36_turn", "理由"))
    if t is not None:
        for x in rows("K36", full): x.update(理由の表="step_fw_k36why", 理由の列="理由", 理由の答えの列="K36_turn")

    name = "step_rh3_tri4"                                          # 縦持ち(id・項目・形・答え・理由)
    f = next((q for q in (tab / f"{name}.csv.gz", tab / f"{name}.csv") if q.exists()), None); USED[name] = f
    t = None if f is None else load(tab, name)
    if t is not None:
        miss = [c for c in ("id", "項目", "形", "答え", "理由") if c not in t]
        if miss: bad.append(f"新しい表 {name}: 列が無い {miss}")
        else:
            for k, sh in (("K22", "c"), ("K22", "c_cf"), ("K52", "c"), ("K54", "c")):
                if sh not in ids: continue
                got = list(t[(t["項目"] == k) & (t["形"] == sh)]["id"])
                if len(got) != len(set(got)) or set(got) != set(ids[sh]):
                    bad.append(f"新しい表 {name}: 行が足りないか id が違う {k}/{sh} 足りない{len(set(ids[sh]) - set(got))} 余る{len(set(got) - set(ids[sh]))}"); continue
                for x in rows(k, (sh,)): x.update(元の表=name, 列="答え", 絞り=f"項目={k}", 鍵の直し="", 上書きの表="", 上書きの列="", 上書きの規則="", 理由の表=name, 理由の列="理由", 理由の答えの列="答え")

    for name, cols in COMPARE.items():
        t, full = open_(name, SHAPES, cols)
        if t is not None:
            for sh in full:
                for c in cols: value(c, sh, name, c, "比べる列。○×の数・判定に入れない")
    if USED.get(SW.K38S) is None and any(x["項目"] == "K38" and x["種類"] == "答え" for x in P) and not rehearsal(): bad.append(f"新しい表 {SW.K38S} がまだ無い(K38_strict)")
    for name, cols in RECORD.items():
        t, full = open_(name, SHAPES, cols)
        if t is not None:
            for sh in full:
                for c in cols: value(c, sh, name, c, "記録の列。○×の数・判定に入れない")

    if any(x["元の表"] == SW.LA for x in P):
        USED[SW.LA] = next((q for q in (tab / f"{SW.LA}.csv.gz", tab / f"{SW.LA}.csv") if q.exists()), None)

    EXTRA.clear(); f = next((q for q in (tab / f"{NAMES}.csv.gz", tab / f"{NAMES}.csv") if q.exists()), None); USED[NAMES] = f
    t = None if f is None else load(tab, NAMES)                      # まだ無い間は何も足さない
    if t is not None:
        miss = [c for c in ("id", "型を見る項目", "前の名前", "新しい名前") if c not in t]
        odd = [] if miss else sorted(set(t["id"]) - base)
        if miss: bad.append(f"新しい表 {NAMES}: 列が無い {miss}")
        elif odd: bad.append(f"新しい表 {NAMES}: id が違う {len(odd)}行 {odd[:3]}")
        else:
            for col, src in (("型の名前_前", "前の名前"), ("型の名前_新", "新しい名前")):
                v = {}
                for i, place, n in zip(t["id"], t["型を見る項目"], t[src]): v.setdefault(i, []).append(f"{place}={n}")
                EXTRA[col] = {i: " / ".join(v.get(i, [])) for i in base}

    # K31 の始点の直し(BD)。比べる列(step_fp3_k31)より後に当てる。無い時は止まる
    if any(x["項目"] == "K31" and x["種類"] == "答え" for x in P):
        words = ("○", "×", "まだ", "対象外")
        deep = (("K31_深さ_入る時刻", "K31_深さ_入る時刻"), ("K31_61_8超_入る時刻", "K31_61_8超"), ("K31_78_6超_入る時刻", "K31_78_6超"))
        name = "step_gb_k31"                                           # 全行
        cols = ("K31_main", "K31_main_理由", "K31_端", "軸_戻り距離pips", "K31_始点", "K31_帯下", "K31_帯上", *(c for _, c in deep))
        t, full = open_(name, SHAPES, cols)
        if USED[name] is None: bad.append(f"新しい表 {name} がまだ無い(要る列 {'・'.join(cols)})")
        if t is not None:
            for x in rows("K31", full): x.update(元の表=name, 列="K31_main", 絞り="", 鍵の直し="", 上書きの表="", 上書きの列="", 上書きの規則="", 理由の表=name, 理由の列="K31_main_理由", 理由の答えの列="K31_main")
            dn = SW.K31D                                             # 内訳の列の出どころ(無い間は name と同じ)
            if dn != name: open_(dn, SHAPES, cols[2:3] + cols[4:])
            for sh in full:
                value("軸_戻り距離pips", sh, name, "軸_戻り距離pips", "軸の材料。K31 を決めた帯までの距離")
                value("K31_端", sh, dn, "K31_端", "確かめ用")
                for c in ("K31_始点", "K31_帯下", "K31_帯上"): value(c, sh, dn, c, "記録の列")
                for k, c in deep: value(k, sh, dn, c, "比べる列。○×の数・判定に入れない")
            P[:] = [x for x in P if not (x["項目"] == "K31" and x["種類"] == "照合")]   # 軸の古い表の K31 とは照らさない(軸は 2 段目で作る)
        name = "step_gb_dep"          # K09 の 3 列と K40 の列は全行。K40 の主は K40_side2(K31 と同じ始点・失効の帯)
        cols = ("K09_main", "K09_理由", "K09_main_届いた物", "K40_side2", "K40_side2_理由")
        t, full = open_(name, SHAPES, cols)
        if USED[name] is None: bad.append(f"新しい表 {name} がまだ無い(要る列 {'・'.join(cols)})")
        if t is not None:
            for x in rows("K09", full): x.update(元の表=name, 列="K09_main", 絞り="", 鍵の直し="", 上書きの表="", 上書きの列="", 上書きの規則="", 理由の表=name, 理由の列="K09_理由", 理由の答えの列="K09_main")
            for x in rows("K40", full): x.update(元の表=name, 列="K40_side2", 絞り="", 鍵の直し="", 上書きの表="", 上書きの列="", 上書きの規則="", 理由の表=name, 理由の列="K40_side2_理由", 理由の答えの列="K40_side2")
            for sh in full: value("K09_main_届いた物", sh, name, "K09_main_届いた物", "届いた線の材料")
    if any(x["項目"] == "K50" and x["種類"] == "二段" for x in P):       # K50 の問1 の材料
        t, full = open_("step_q1_flow", SHAPES, ("場面の足の流れ", "場面の足の形"))
        if USED["step_q1_flow"] is None: bad.append("新しい表 step_q1_flow がまだ無い(場面の足の流れ・場面の足の形が無い。K50 の問1 は作らない)")
        for sh in full or ():
            if t is not None:
                for c in ("場面の足の流れ", "場面の足の形"): value(c, sh, "step_q1_flow", c, "K50 の問1 の材料")
    if before is None or not any(x["項目"] == "K31" and x["種類"] == "答え" for x in P): return P

    for x in P:      # K40 の足の先から帯までの距離は、GB の足と帯から 1 分足で数え直した表にする
        if x["項目"] == "K40_先からの距離" and x["元の表"] == "step_fg_k40": x.update(元の表=SW.EXTRA, 列="K40_先からの距離")

    # 決め 68: K14 を読む所は全部 SW.K14T(列は step_fa2_cols と同じ)
    f = next((q for q in (tab / f"{SW.K14T}.csv.gz", tab / f"{SW.K14T}.csv") if q.exists()), None); USED[SW.K14T] = f
    if f is None:
        if not rehearsal(): bad.append(f"新しい表 {SW.K14T} がまだ無い(K14)")
    else:
        for x in P:
            if x["項目"].split("_")[0] != "K14": continue
            if x["元の表"] == "step_fa2_cols": x["元の表"] = SW.K14T
            if x["種類"] == "答え": x.update(理由の表=SW.K14T, 理由の列="K14_main_理由", 理由の答えの列="K14_main", 内訳の表=SW.K14T, 内訳の列=K14_BREAK, 内訳の答えの列="K14_main")

    # 次の元(TWO_RULES)。無ければ止まる。「前の答え」が今のつなぎの答えと 1 行でも違えば止まる(古い元から作っていないかの確かめ)
    for name, (items, texts, values) in NEXT.items():
        if name == "step_it2_cols":                                   # 決め44・68: it4(it3 の決め 68 版)が元
            if (tab / f"{SW.K45T}.csv.gz").exists() or (tab / f"{SW.K45T}.csv").exists(): name = SW.K45T
            else:
                if not rehearsal(): bad.append(f"新しい表 {SW.K45T} がまだ無い(K45・K18・平均線・問4)")
                name = "step_it3_cols"
        if name in (SW.WK, SW.K23T) and not (tab / f"{name}.csv.gz").exists() and rehearsal(): USED[name] = None; continue
        cols = ["id"]
        pairs = [(v.split("=")[0], v.split("=")[-1]) for v in values]       # (つなぎの列, 元の表の列)
        t, full = open_(name, ("e2",) if name in ("step_fr5_brk", SW.K27T) else SHAPES, [c for _, c in pairs])
        if USED[name] is None: bad.append(f"新しい表 {name} がまだ無い({'・'.join(items + texts)})")
        if t is None: continue
        t = t.set_index("id", drop=False)
        for k in items + texts:
            ans = next((c for c in (f"{k}_main", f"{k}_新", k) if c in t), None)
            why = WHY.get(k) if name in ("step_fr5_brk", SW.K27T) else next((c for c in (f"{k}_理由", f"{k}_main_理由", f"{k}_文") if c in t), None)
            prev = "K43_1回目の戻り" if name == SW.K43T and "K43_1回目の戻り" in t else next((c for c in (f"{k}_前", f"前の_{k}_main", f"前の_{k}", f"{k}_main_前", f"前の_fr5_{k}_main") if c in t), None)
            miss = [w for w, c in (("前の答え", prev), ("理由", why)) if c is None] + (["答え"] if k in items and ans is None else [])
            if miss: bad.append(f"新しい表 {name}: {k} の列が無い({'・'.join(miss)})"); continue
            for sh in full:
                if k not in before: bad.append(f"新しい表 {name}: 今のつなぎの答えが作れず照らせない {k}"); break
                was = before[k]
                of = {SW.K57T: SW.TR3_BEFORE, SW.K27T: {"K27": ("step_fr5_brk", "K27_main")}, SW.K25T: {"K25": (SW.FS, "K25_main")}, SW.K39T: {"K39": (SW.FS, "K39_main")}, SW.TR3: SW.TR3_BEFORE, SW.WK: SW.WK_BEFORE, SW.K23T: SW.K23_BEFORE, SW.K43T: SW.K43_BEFORE}.get(name)
                if of:                                              # この表の _前 は、つなぎの最初の答えでなく前の段の表の答え
                    o, c = of[k]; y = load(tab, o); was = dict(zip(y["id"], y[c]))
                if name in SW.PRIOR and not k.startswith("ax_"):       # 置き直した表の _前 は、1 つ前の版(PRIOR)の答え
                    y = load(tab, SW.PRIOR[name]); c = next(x for x in (f"{k}_main", f"{k}_新", k) if x in y); was = dict(zip(y["id"], y[c]))
                d = [i for i in ids[sh] if was.get(i, "") != t.at[i, prev]] if name != SW.K57T else k57_from(tab, t, ids[sh])
                if d: bad.append(f"新しい表 {name}: 前の答えが今のつなぎと違う {k}/{sh} {len(d)}行 {d[:3]}")
                for x in [x for x in P if x["項目"] == k and x["形"] == sh and x["種類"] in ("答え", "二段")]:
                    if k == "K06" and "分からない" not in x["許す言葉"]: x["許す言葉"] += "|分からない"      # 決め43: 足の無い日をまたぐと 24 時間の動きを測れない
                    if k in texts: x.update(理由の表=name, 理由の列=why, 理由の答えの列=ans or prev)
                    else:
                        x.update(種類="答え", 元の表=name, 列=ans, 絞り="", 鍵の直し="", 上書きの表="", 上書きの列="", 上書きの規則="", 理由の表=name, 理由の列=why, 理由の答えの列=ans)
                        br = BREAK.get(name, {}).get(k)
                        if br:
                            lost = [c for c in br.split("+") if c not in t]
                            if lost: bad.append(f"新しい表 {name}: {k} の内訳の列が無い {lost}")
                            else: x.update(内訳の表=name, 内訳の列=br, 内訳の答えの列=ans)
        for sh in full:
            for c, tc in pairs: value(c, sh, name, tc, "次の元の値")
        if name in ("step_it3_cols", SW.K45T):
            for c in ("平均線", "問4"):
                if f"{c}_新" not in t or f"{c}_前" not in t: bad.append(f"新しい表 {name}: {c} の列が無い({c}_新・{c}_前)"); continue
                for sh in full:
                    d = [i for i in ids[sh] if before.get(c, {}).get(i, "") != t.at[i, f"{c}_前"]]
                    if d: bad.append(f"新しい表 {name}: 前の答えが今のつなぎと違う {c}/{sh} {len(d)}行 {d[:3]}")
                    value(c, sh, name, f"{c}_新", "次の元の値")
                    if c == "問4": value("問4_理由", sh, name, "問4_理由", "答えと同じ表の理由(決め 44)")
        # 決め 73・表に列があれば二段目の材料をそこから読む
        for want, col, src, must in (("線を終値で抜けた", "線を終値で抜けた_新", SW.GB, True), ("オシレーター", "オシレーター_新", SW.WK, False)):
            if name != src: continue
            if col in t:
                for sh in full: value(want, sh, name, col, "次の元の値(step_ck_facts_all の列は使わない)")
            elif must and not rehearsal(): bad.append(f"新しい表 {name}: 列が無い {col}(決め 73。step_ck_facts_all の値のままつながない)")
        if name == SW.GB:                 # 軸は GB がこの答えから作る。前の軸の表(step_ea_axes)との照合は外す(gb_k31 の受け口と同じ)
            P = [x for x in P if not (x["項目"] in items and x["種類"] == "照合")]
    k08_from_gb(tab, P, ids, before, bad, open_, SHAPES)
    for name, item, old in LATER:         # 前の段の表から写していた値の列・内訳も、新しい表の同じ名前の列にする
        t = load(tab, name) if name else None
        if t is None: continue
        for x in P:
            if x["項目"].split("_")[0] != item: continue
            if x["元の表"] == old and x["列"] in t: x["元の表"] = name
            for tk, ck in (("理由の表", "理由の列"), ("内訳の表", "内訳の列")):
                if x.get(tk) == old and all(c in t for c in x.get(ck, "").split("+") if c): x[tk] = name
    for x in P:                           # 決め 95: 届いた線は種類で拾う
        if x["項目"] == "届いた線" and x["種類"] == "二段": x["元の表"] = "step_ck_stage3"
    return P


def k08_from_gb(tab, P, ids, before, bad, open_, shapes):
    """決め 99: 戻りの帯の表に K08_新・K08_理由 がある時だけ、K08 の答えと理由はそこから。「決め99なし」の答えが今のつなぎと違えば止まる。"""
    f = tab / f"{SW.GB}.csv.gz"
    if not f.exists() or "K08_新" not in head_cols(f): return
    t, full = open_(SW.GB, shapes, ["K08_新", "K08_理由", "K08_決め99なし"])
    if t is None: bad.append(f"新しい表 {SW.GB}: K08 の列が読めない"); return
    t = t.set_index("id", drop=False)
    for sh in full:
        d = [i for i in ids[sh] if before.get("K08", {}).get(i, "") != t.at[i, "K08_決め99なし"]]
        if d: bad.append(f"新しい表 {SW.GB}: K08(決め99なし)が今のつなぎと違う {sh} {len(d)}行 {d[:3]}")
        for x in P:
            if x["項目"] == "K08" and x["形"] == sh and x["種類"] in ("答え", "二段"):
                x.update(種類="答え", 元の表=SW.GB, 列="K08_新", 絞り="", 鍵の直し="", 上書きの表="", 上書きの列="", 上書きの規則="", 理由の表=SW.GB, 理由の列="K08_理由", 理由の答えの列="K08_新")


def head_cols(f):
    with gzip.open(f, "rt", encoding="utf-8") as fh:
        return next(x for x in fh if not x.startswith("#")).rstrip("\n").split(",")


FEET_RE = r"(日足|4時間足)=(上|下|様子見)\(形(上|下|レンジ・崩れ)\)"


def k08_facts(tab, got, bad):
    """K08 の足の向きから作る事実 2 つ(上の同じ向き・K47_上の逆)を、決め 99 の向き(戻りの帯の表の K08_理由)で作り直す。替わる行は NOTES に数を出す。"""
    f = tab / f"{SW.GB}.csv.gz"
    if not f.exists() or "K08_理由" not in head_cols(f): return
    with gzip.open(f, "rt", encoding="utf-8") as fh:
        rows = list(csv.DictReader(x for x in fh if not x.startswith("#")))
    n = {"上の同じ向き": [], "K47_上の逆": []}
    for r in rows:
        i, why = r["id"], r["K08_理由"]
        feet = {a: (b, c) for a, b, c in re.findall(FEET_RE, why)}
        if len(feet) != 2: bad.append(f"K08_理由 から日足・4時間足の向きが読めない {i}"); return
        want, opp = ("上", "下") if r["向き"] == "買い" else ("下", "上")
        new = {"上の同じ向き": "○" if want in (feet["日足"][0], feet["4時間足"][0]) else NG, "K47_上の逆": "有" if any(opp in v for v in feet.values()) else "無"}
        for c, v in new.items():
            if got.get(c, {}).get(i) and got[c][i] != v: n[c].append(i); got[c][i] = v
    NOTES.append("決め99の向きで作り直して替わった行: " + "・".join(f"{c} {len(v)}" for c, v in n.items()))


def tie_break(tab, got):
    """決め 92 で向きの字だけ替わる K07・K13 の内訳(部品 step_ck_tie)。"""
    T = module(tab, "step_ck_tie")
    for (i, k), (a, v) in T.read(tab).items():
        if got.get(k, {}).get(i) != a: raise ValueError(f"{k} の答えが step_bi_tie_diff と違う {i}")
        c = got.get(f"{k}_内訳")
        if c and c.get(i): c[i] = T.breakdown(k, v, c[i])


TYPES = "(上昇三角|下降三角|対称三角|上昇ウェッジ|下降ウェッジ)"


def rename_text(tab, got):
    """型の抜けの理由(記録の列)の型の名前を step_fs8_names の新しい名前にする(照らし方は step_fs10_stale と同じ: 初めに出る名前)。"""
    t = load(tab, NAMES); c = got.get("型の抜けの理由")
    if t is None or not c or not {"id", "前の名前", "新しい名前"} <= set(t.columns): return
    new = t.drop_duplicates(["id", "前の名前"]).set_index(["id", "前の名前"])["新しい名前"].to_dict()
    for i, v in c.items():
        m = re.search(TYPES, v)
        if m and new.get((i, m[1])): c[i] = v.replace(m[1], new[i, m[1]])


RH3_ANSWER = "○"   # step_rh3_one_answer の理由を書いた時の答え(表に答えの列が無いのでここに置く。4 つとも全行○だった)


def check_rh3(tab, ids, got, bad):
    """三角の「全部同じ」の理由(step_rh3_one_answer)が、つないだ答えと食い違えば止まる。"""
    c = load(tab, "step_rh3_one_answer")
    if c is None: return
    for r in c.itertuples():
        sh = r.where.split("=", 1)[-1]
        if sh not in ids or r.column not in got: continue
        d = [i for i in ids[sh] if got[r.column].get(i) != RH3_ANSWER]
        if d: bad.append(f"{r.column}/{sh}: 全部{RH3_ANSWER}の理由(step_rh3_one_answer)があるのに違う答え {len(d)}行 {d[:3]}")


def keep_reason(got, before):
    """次の元の理由の欄が空で、答えが今のつなぎと同じ行は、今の理由を残す(GB2 の K36 は変わらない行の理由が空)。"""
    if before is None: return
    for name, (items, texts, _) in NEXT.items():
        for k in items:
            why = got.get(f"{k}_理由")
            if not why: continue
            for i, w in why.items():
                if not w and got.get(k, {}).get(i) == before.get(k, {}).get(i): why[i] = before.get(f"{k}_理由", {}).get(i, "")


def drop_stale_reason(got):
    """逆向きの足の理由(step_fc_cols の前の決め方の文)が今の 有・無 と合わない行。
    文に書いてある足の時刻・実体・ひげ(step_fc2_cols と同じ直前の 5 分足)から、ひげが実体以下なら今の決まりの文にする。それ以外は空(理由なし)。"""
    if USED.get(SW.WK): return      # 決め 69 の表の理由は今の答えと同じ決まりで作った文
    v, w = got.get("逆向きの足"), got.get("逆向きの足_line_理由")
    if not v or not w: return
    for i, t in w.items():
        if not t or ("有" if t.startswith("逆向きの") else "無し") == v.get(i): continue
        m = re.search(r"(5分足[0-9\-T:]+): 実体([0-9.]+)ATR(\([^)]*\)) 逆向きのひげ([0-9.]+)ATR", t)
        ok = m and v.get(i) == "無し" and float(m[4]) <= float(m[2])
        w[i] = f"逆向きの足は無い。{m[1]}: 実体{m[2]}ATR{m[3]} 逆向きのひげ{m[4]}ATR(実体より長くない)" if ok else ""


NEED_MARKS = SW.NEED_MARKS   # 表: 印に必ず入る元の表


def check_sha(files, record, root, bad):
    """files の中身の指紋が、AI 本人が照らした時の指紋(record = verified_tables.load())と同じでなければ止まる。"""
    V = importlib.util.spec_from_file_location("vt", ROOT / "scripts/verified_tables.py"); M = importlib.util.module_from_spec(V); V.loader.exec_module(M)
    for f in files:
        key = str(f.resolve().relative_to(root.resolve()))
        if not f.exists(): bad.append(f"{f.name}: 表が無い")
        elif key not in record: bad.append(f"{f.name}: 照らした指紋が無い(VERIFIED_TABLES.csv)")
        elif M.sha(f.read_bytes()) != record[key]["sha"]: bad.append(f"{f.name}: 照らした指紋が古い(照らした後に中身が替わった)")


def verified():
    V = importlib.util.spec_from_file_location("vt", ROOT / "scripts/verified_tables.py"); M = importlib.util.module_from_spec(V); V.loader.exec_module(M)
    return M.load()


OUTPUTS = ("step_ck_items3.csv.gz", "step_ck_diff3.csv", "step_ck_made.csv.gz", "TABLE_SOURCES.csv", "step_ck_sources3.csv", "step_ck_ripple.csv", f"{SW.PREV}.csv.gz")
SOURCES3 = "step_ck_sources3.csv"      # つなぎが読んだ元のファイルの指紋(つないだ表と同じ時に書く)
READ = set()                           # 読んだ表のファイル(record_reads の後)
_HOOK = []


def record_reads():
    """この後このプロセスが読むために開いた research_pdca の表のファイルを READ にためる(読み方がどこでも漏れない)。"""
    READ.clear()
    if _HOOK: return
    def hook(event, args):
        if event != "open" or not isinstance(args[0], str) or any(c in str(args[1] or "r") for c in "wax+"): return
        if args[0].endswith((".csv", ".csv.gz", ".json")): READ.add(args[0])
    sys.addaudithook(hook); _HOOK.append(hook)


def _vt():
    V = importlib.util.spec_from_file_location("vt", ROOT / "scripts/verified_tables.py"); M = importlib.util.module_from_spec(V); V.loader.exec_module(M); return M


def write_sources3(out, files, joined, record, root):
    """out に、つないだ表と読んだ元の指紋を書く。照らした控えと同じ物だけ「照らした指紋」、ほかは「読んだ時の指紋」。"""
    M = _vt(); rows = [dict(file=str(joined.resolve().relative_to(root.resolve())), 指紋=M.sha(joined.read_bytes()), 種類="つないだ表")]
    for f in sorted({Path(x).resolve() for x in files}):
        if f.name in OUTPUTS or not f.is_file() or not f.is_relative_to(root.resolve() / "research_pdca"): continue
        key = str(f.relative_to(root.resolve())); h = M.sha(f.read_bytes())
        rows.append(dict(file=key, 指紋=h, 種類="照らした指紋" if record.get(key, {}).get("sha") == h else "読んだ時の指紋"))
    pd.DataFrame(rows).to_csv(out, index=False)
    return rows


def check_sources3(path, root, bad):
    """つないだ後に、元のファイルかつないだ表が 1 つでも替わっていたら止まる。"""
    if not path.exists(): bad.append(f"つないだ表があるのに、元の指紋の控え {path.name} が無い"); return
    M = _vt()
    for r in pd.read_csv(path, dtype=str, keep_default_na=False).to_dict("records"):
        f = root / r["file"]
        if not f.exists() or M.sha(f.read_bytes()) != r["指紋"]: bad.append(f"つないだ後に替わった: {r['file']}({r['種類']})")



RULE95 = {"届いた線", "支え抵抗_三角の線も数える", "線なしの答え", "問2", "K49_line2", "K50", "K47_支え・抵抗", "K47_賛成の数", "K47_反対の数", "K47_分からない数"}


def ripple(old, new, later):
    """later = 設定の「二段」の項目(後の段で計算する物)。前につないだ表と今の表を行ごとに比べる(理由の欄は比べない)。区分 = 元の表 / 波及 / どちらでもない。-> DataFrame(id, 区分, 替わった元の項目, 替わった列)
    元の表 = SW.NEW の表が答える項目が替わった行。波及 = その後の段の項目だけが替わり、同じ行で SW.NEW の表の項目か値も替わった行。"""
    items, values = set(), {"K40_先からの距離", "線を終値で抜けた"}      # 線を… は K でない名前の、SW.GB の値の列
    for name in SW.NEW:
        if name in NEXT:
            items |= set(NEXT[name][0]); values |= {v.split("=")[0] for v in NEXT[name][2]}
    for name, ks in ((SW.K14T, ("K14",)), (SW.K45T, NEXT["step_it2_cols"][0])):       # 決め 68 の表(NEXT の名前と違う)
        if name in SW.NEW: items |= set(ks)
    base = lambda c: c if c in items else c.split("_")[0]
    old, new = old.set_index("id"), new.set_index("id"); rows = []
    cols = [c for c in sorted(set(old.columns) & set(new.columns)) if not c.endswith(("理由", "内訳")) and c not in SW.FIXED]
    both = old.index.intersection(new.index)
    a, b = (t.reindex(index=both, columns=cols, fill_value="") for t in (old, new))
    D = (a != b)
    for i in both[D.any(axis=1)]:
        ch = [c for c in cols if D.at[i, c]]
        src = [c for c in ch if c in items]
        val = [c for c in ch if c not in items and (c in values or (base(c) in items and c not in later) or c.startswith(("軸_", "型の名前", "型の抜け", "逆の材料")))]
        der = [c for c in ch if c not in src and c not in val and c in later]
        other = [c for c in ch if c not in src and c not in val and c not in der]
        kind = "どちらでもない" if other or not (src or val) else "元の表" if src else "波及"
        if kind == "どちらでもない" and "届いた線" in ch and set(ch) <= RULE95: kind = "決め95"        # 届いた線の拾い方(種類)だけで替わった行
        rows.append(dict(id=i, 区分=kind, 替わった元の項目="|".join(src) or "|".join(sorted({base(c) for c in val})), 替わった列="|".join(ch)))
    rows += [dict(id=i, 区分="どちらでもない", 替わった元の項目="", 替わった列="行が片方にしか無い") for i in sorted(set(old.index) ^ set(new.index))]
    return pd.DataFrame(rows, columns="id,区分,替わった元の項目,替わった列".split(","))


def rehearsal():
    """写しの稽古の印。本番の repo には置かない。"""
    return (ROOT / "REHEARSAL_COPY").exists()


def check_breakdown(P, bad):
    """答えを替えた項目の内訳が、答えと同じ表から来ていなければ止まる。"""
    new = set(SW.NEW) | set(NEXT) | {"step_it3_cols"}
    d = sorted({(x["項目"], x["元の表"], x["内訳の表"]) for x in P if x["種類"] == "答え" and x["元の表"] in new and x["内訳の表"]
                and x["内訳の表"] != x["元の表"] and x["項目"] not in BREAK_OLD_OK})
    if d: bad.append(f"内訳が答えと違う表から来ている {len(d)}件 {[f'{k}: 答え {a} / 内訳 {b}' for k, a, b in d[:8]]}")


def check_marks(tab, P, bad):
    """元の表の 1 行目の「使った列の印」(code/step_marks.py)が今の表と違えば止まる。互いに読む表は印が無くても止まる。"""
    M = module(tab, "step_marks")
    names = {x["元の表"] for x in P if x["元の表"]} | {x["理由の表"] for x in P if x["理由の表"]} | set(USED)
    for name in sorted(names):
        f = tab / f"{name}.csv.gz"
        if not f.exists(): continue
        head = M.read_head(f); listed = {n for n, _, _ in head}
        for src in NEED_MARKS.get(name, ()):
            if src in listed: continue
            old = next((o for o in (SW.PRIOR.get(src), *getattr(SW, "ALSO", {}).get(src, ())) if any(n == o for n, _, _ in head)), None); cols = [c for n, cs, _ in head if n == old for c in (cs.split(",") if isinstance(cs, str) else cs)]
            a, b = (load(tab, src), load(tab, old)) if cols else (None, None)
            if a is None or b is None or any(c not in a or c not in b for c in cols): bad.append(f"{name}: 印が無い({src} のどの列を使ったか)"); continue
            a, b = a.set_index("id"), b.set_index("id")
            n = sum(int((a[c].reindex(b.index) != b[c]).sum()) for c in cols) + len(set(a.index) ^ set(b.index))
            if n: bad.append(f"{name}: 印は {old}。使った列 {','.join(cols)} が {src} と {n} 違う(作り直しが要る)")
            else: NOTES.append(f"{name}: 印は {old}。使った {len(cols)} 列は {src} と全部同じと数えた")
        for src, cols in (M.check(f, tab) or []):
            bad.append(f"{name}: 使った {src} の列 {','.join(cols)} が今の表と違う(作り直しが要る)")


def k48_c_reason(tab, ids, got):
    """三角の確かめる前の行(形=c)の K48 が全部×の時の理由。数はここで数える(手で書かない)。"""
    if "c" not in ids or {got.get("K48", {}).get(i) for i in ids["c"]} != {NG}: return ""
    M = module(tab, "step_ck_stage2"); n = {}; none = 0
    for i in ids["c"]:
        bad = [k for k, x in M.eight({c: v.get(i, "") for c, v in got.items()}).items() if x["a"] == NG]
        none += not bad
        for k in bad: n[k] = n.get(k, 0) + 1
    if none: return ""
    return f"{len(ids['c'])} 行とも逆の印が 1 つ以上ある(K47 の 8 項目の式。重なりあり): " + "・".join(f"{k} {x}" for k, x in sorted(n.items(), key=lambda a: -a[1]))


CHECK_ONLY = ("K47_ファンダ", "K47", "K48", "K47_賛成の数", "K47_反対の数", "K47_分からない数")


def check_k01(tab, got, bad):
    """K01 の新しい表: 味方>逆 と K01 の答えが全行で合う事を確かめる(違えば止まる)。内訳の通貨の強さもこの表の値にする。
    K47〜K49 はこの表の列を使わず、2 段目の答えと照らして違う行を出すだけ(止めない)。"""
    t = load(tab, SW.TR4)
    if t is None or "K01_新" not in t: return
    t = t.set_index("id", drop=False); k01 = got.get("K01", {})
    d = [i for i, a in k01.items() if i not in t.index or ("○" if int(t.at[i, "K01_味方の数"]) > int(t.at[i, "K01_逆の数"]) else "×") != a]
    if d: bad.append(f"K01: 味方>逆 と答えが合わない {len(d)}行 {d[:3]}")
    inner, cb = got.get("K01_内訳", {}), 0
    for i, w in inner.items():
        if not w or i not in t.index: continue
        inner[i] = re.sub(r"K01_通貨の強さ=\S*", f"K01_通貨の強さ={t.at[i, 'K01_通貨の強さ']}", w)
        m = re.search(r"中銀の姿勢:.*?入る向きに(味方|逆)", t.at[i, "K01_理由"]); o = re.search(r"K01_中銀=(味方|逆)", w)
        cb += bool(m and o and m[1] != o[1])
    NOTES.append(f"K01_内訳の中銀(古い内訳の表)が K01 の理由の文と違う {cb}行(内訳は記録だけ)")
    for k in CHECK_ONLY:
        if f"{k}_新" not in t: continue
        d = [i for i, a in got.get(k, {}).items() if i in t.index and t.at[i, f"{k}_新"] != a]
        NOTES.append(f"照らし(止めない) {k}: {SW.TR4} と違う {len(d)}行 {d[:12]}")


WAIT_WHY = (("戻った足が無い", "確かめた足の後に線の帯へ戻った足が無い"), ("戻った足がまだ無い", "確かめの足の後に線の帯へ戻った足が無い"),
            ("離れていない", "帯の外で終値が付いておらず戻りが数えられない"), ("まだ確かめの足", "抜けの確かめの足がまだ無い"), ("戻りが無い", "入る時刻までに戻りが無い"))


WAIT = {}      # wait_reasons の結果(理由の文を言葉の表に替える前に作る)


def wait_reasons(ids, got):
    """三角の形で K24・K40・K43 が全部「まだ」の時の理由。1 行ずつの理由を数えて書く。言葉に当てはまらない行が 1 つでもあれば書かない(門で止まる)。"""
    out = {}
    for k in ("K24", "K40", "K43"):
        for sh in ("c", "c_cf"):
            if sh not in ids or {got.get(k, {}).get(i) for i in ids[sh]} != {"まだ"}: continue
            n = {}
            for i in ids[sh]:
                t = got.get(f"{k}_理由", {}).get(i, ""); w = next((w for key, w in WAIT_WHY if key in t), None)
                if w is None: break
                n[w] = n.get(w, 0) + 1
            else:
                out[k, f"形={sh}"] = (f"{len(ids[sh])} 行とも、抜けてから入るまでに線へ戻る足がまだ出ていない(1 行ずつの理由を数えた: " + "・".join(f"{w} {x} 行" for w, x in sorted(n.items(), key=lambda a: -a[1])) + ")", None)
    return out


def k29_reasons(tab, ids, got):
    """K29 がある形で全部×の時の理由。K29 を取った表(SW.GB)の 1 行ずつの「根拠の軸 N 個」を数えて書く。読めない行・3 個の行があれば書かない(門で止まる)。"""
    g = load(tab, SW.GB); out = {}
    if g is None: return out
    text = dict(zip(g["id"], g["K29_理由"]))
    for sh, rows in ids.items():
        if {got.get("K29", {}).get(i) for i in rows} != {NG}: continue
        m = [re.search(r"根拠の軸 (\d+) 個\(3個で○\)", text.get(i, "")) for i in rows]
        if not all(m) or max(int(x[1]) for x in m) >= 3: continue
        n = Counter(int(x[1]) for x in m)
        out["K29", f"形={sh}"] = (f"調べている(1 行ずつ根拠の軸を数えた。○ は 3 個): {len(rows)} 行の内訳は " + "・".join(f"{a} 個 {n[a]} 行" for a in sorted(n)) + f"。3 個の行が無いので全部×({SW.GB} の K29_理由)", None)
    return out


def build(tab, nxt=True):
    P = plan(tab)
    bad, cache, ids = [], {}, {}
    for p in (x for x in P if x["種類"] == "行"):
        t = pick(tab, p, [], bad, "元", cache)
        if t is not None: ids[p["形"]] = list(t.index)
    before = None                                       # 今のつなぎの答え(次の元を当てる前)。次の元の「前の答え」と照らす
    if nxt and any(x["項目"] == "K31" and x["種類"] == "答え" for x in P): before = build(tab, False)[2]
    P = newer(tab, P, ids, bad, before); LASTP[tab] = P
    got, moved = {}, {}
    for p in (x for x in P if x["種類"] in ("答え", "値")):
        k, shape = p["項目"], p["形"]
        if shape not in ids: continue
        need = ids[shape]
        if "?" in p["列"]: bad.append(f"{k}/{shape}: 列が未定({p['元の表']})"); continue
        t = pick(tab, p, need, bad, "元", cache)
        if t is None: continue
        if p["列"] not in t: bad.append(f"{k}/{shape}: 列が無い {p['元の表']}:{p['列']}"); continue
        v = t.loc[need, p["列"]].tolist(); over = {}
        if p["上書きの表"]:
            u = pick(tab, p, need, bad, "上書き", cache)
            if u is None: continue
            R = rules_of(p["上書きの規則"])
            for n, (a, b) in enumerate(zip(v, u.loc[need, p["上書きの列"]])):
                if b in R.get(a, {}): v[n] = R[a][b]; over[need[n]] = f"上書き: {p['上書きの表']}:{p['上書きの列']}={b}({a}→{v[n]})"
        if p["種類"] == "答え":
            allow = set(p["許す言葉"].split("|")); other = sorted({a for a in v if a not in allow})
            if other: bad.append(f"{k}/{shape}: 許していない言葉 {other} {sum(a not in allow for a in v)}行")
        got.setdefault(k, {}).update(zip(need, v))
        moved[k, shape] = "|".join((p["元の表"], p["列"], p["上書きの表"], p["上書きの列"], p["上書きの規則"]))
        if p["種類"] == "答え" and not p["理由の表"]: bad.append(f"{k}/{shape}: 理由の元が無い")
        # 理由・内訳は、○× と同じ元から来ている事を確かめる: 同じ表の列か、答えの列が付いた表(行ごとに一致)
        for what in ("理由", "内訳"):
            name = p[what + "の表"]
            if not name: continue
            s = t if name == p["元の表"] else None
            if s is None:
                if "?" in name: bad.append(f"{k}/{shape} {what}: 表が未定"); continue
                s = load(tab, name)
                if s is None: bad.append(f"{k}/{shape} {what}: 表が無い {name}"); continue
                for long in ("item", "項目"):
                    if long in s: s = s[s[long] == k]
                s = s.set_index("id", drop=False); ans = p[what + "の答えの列"]
                if ans == "味方>逆":                # K01 の理由の表は答えの列を持たない。味方の数 > 逆の数 = ○ が答えと全行で合う事を見る
                    d = [i for i, a in zip(need, v) if i not in s.index or ("○" if int(s.at[i, "K01_味方の数"]) > int(s.at[i, "K01_逆の数"]) else "×") != a]
                    if d: bad.append(f"{k}/{shape} {what}: ○× と違う元 {name} {len(d)}行 {d[:3]}"); continue
                    ans = ""
                    cols = p[what + "の列"].split("+")
                    if any(c not in s for c in cols): bad.append(f"{k}/{shape} {what}: 列が無い {name}"); continue
                    got.setdefault(f"{k}_{what}", {}).update({i: " / ".join(str(s.at[i, c]) for c in cols) for i in need}); continue
                if ans.startswith("部分"):          # 古い内訳の表: 入る時刻と答えが今と合う行だけつなぐ。合わない行は空にして数える
                    tc = "入る時刻_utc" if "入る時刻_utc" in s else "時刻"
                    m = load(tab, next(x["元の表"] for x in P if x["項目"] == "入る時刻_utc" and x["形"] == shape)).set_index("id", drop=False)
                    was = load(tab, "step_ck_items").set_index("id")[k] if ans == "部分旧" else s[ans.split(":")[1]]
                    good = [i in s.index and s.at[i, tc][:16] == m.at[i, "入る時刻_utc"][:16] and i in was.index and was[i] == a for i, a in zip(need, v)]
                    cols = p[what + "の列"].split("+")
                    if any(c not in s for c in cols): bad.append(f"{k}/{shape} {what}: 列が無い {name}"); continue
                    got.setdefault(f"{k}_{what}", {}).update({i: " ".join(f"{c}={s.at[i, c]}" for c in cols) if g else "" for i, g in zip(need, good)})
                    PARTIAL[k, shape] = (sum(good), len(need) - sum(good))
                    continue
                if not ans and name == "step_dl2_detail":   # 答えの列が無い内訳の表は、土台の表と同じ場面・同じ入る時刻かを見る
                    m = load(tab, next(x["元の表"] for x in P if x["項目"] == "入る時刻_utc" and x["形"] == shape)).set_index("id", drop=False)
                    d = [i for i in need if i not in s.index or i not in m.index or s.at[i, "入る時刻_utc"][:16] != m.at[i, "入る時刻_utc"][:16]]
                    if d: bad.append(f"{k}/{shape} {what}: 時刻が違う {name} {len(d)}行 {d[:3]}"); continue
                elif ans not in s: bad.append(f"{k}/{shape} {what}: 答えの列が無い({name}) ので同じ元か確かめられない"); continue
                if ans: d = [i for i, a in zip(need, v) if not (what == "理由" and i in over) and (i not in s.index or s.at[i, ans] != a)]      # 上書きした行の理由は上書きの文
                if d: bad.append(f"{k}/{shape} {what}: ○× と違う元 {name} {len(d)}行 {d[:3]}"); continue
            col = p[what + "の列"]
            cols = col.split("+") if col else []
            if any(c not in s for c in cols): bad.append(f"{k}/{shape} {what}: 列が無い {name}:{col}"); continue
            if cols:
                w = s.loc[need, cols].values.tolist()
                text = [r[0] if len(cols) == 1 else " ".join(f"{c}={x}" for c, x in zip(cols, r)) for r in w]
                got.setdefault(f"{k}_{what}", {}).update({i: over.get(i, x) if what == "理由" else x for i, x in zip(need, text)})
    for p in (x for x in P if x["種類"] == "照合"):
        k, shape = p["項目"], p["形"]
        if shape not in ids or k not in got: continue
        t = pick(tab, p, ids[shape], bad, "元", cache)
        if t is None: continue
        if p["列"] not in t: bad.append(f"{k}/{shape} 照合: 列が無い {p['元の表']}:{p['列']}"); continue
        d = [i for i in ids[shape] if i in got[k] and t.at[i, p["列"]] != got[k][i]]
        if d: bad.append(f"{k}/{shape}: {p['元の表']}:{p['列']} と食い違う {len(d)}行 {d[:3]}")
    # 「分からない」の行の理由は、足りない物の言葉にする
    lost = {}
    for p in (x for x in P if x["種類"] == "言葉"):
        k, shape = p["項目"], p["形"]
        if shape not in ids or k not in got: continue
        t = pick(tab, p, ids[shape], bad, "元", cache)
        if t is None: continue
        for i in ids[shape]:
            if got[k].get(i) != "分からない": continue
            if t.at[i, p["列"]]: got.setdefault(f"{k}_理由", {})[i] = t.at[i, p["列"]]
            else: lost.setdefault(k, []).append(i)
    if nxt: check_breakdown(P, bad)
    check_marks(tab, P, bad)
    keep_reason(got, before)
    drop_stale_reason(got)
    rename_text(tab, got)
    tie_break(tab, got)
    check_rh3(tab, ids, got, bad)
    k08_facts(tab, got, bad)
    for (k, shape), res in second(tab, P, ids, got, bad).items():
        p = next(x for x in P if x["種類"] == "二段" and x["項目"] == k and x["形"] == shape)
        allow = set(p["許す言葉"].split("|")); other = sorted({a for a, _ in res.values() if a not in allow})
        if other: bad.append(f"{k}/{shape}: 許していない言葉 {other}")
        got.setdefault(k, {}).update({i: a for i, (a, _) in res.items()}); got.setdefault(f"{k}_理由", {}).update({i: w for i, (_, w) in res.items()})
        moved[k, shape] = f"二段|{p['列']}"
    words(tab, got, bad)
    if nxt: NOTES.clear(); check_k01(tab, got, bad)
    for k, x in lost.items(): bad.append(f"{k}: 分からないの言葉が取れない {len(x)}行 {x[:3]}")
    for k in sorted({x["項目"] for x in P if x["種類"] in ("答え", "二段")}):
        d = [i for i, a in got.get(k, {}).items() if a == "分からない" and not got.get(f"{k}_理由", {}).get(i)]
        if d and k not in lost: bad.append(f"{k}: 分からないのに理由の言葉が無い {len(d)}行 {d[:3]}")
    for p in (x for x in P if x["種類"] == "確かめ"):
        shape = p["形"]
        if shape not in ids: continue
        f = getattr(module(tab, p["元の表"]), p["列"]); d, err = [], 0
        for i in ids[shape]:
            try:
                w = f({c: v.get(i, "") for c, v in got.items()})
                if w: d.append(f"{i}:{w}")
            except (KeyError, ValueError): err += 1
        if d or err: bad.append(f"{p['項目']}/{shape}: 食い違い {len(d)}行 {d[:2]}" + (f"、列が無くて見られない {err}行" if err else ""))
    if nxt and tab == TAB:
        here = [tab / f"{n}.csv.gz" for n in SW.NEW]; lack = [f.stem.split(".")[0] for f in here if not f.exists() and f.stem.split(".")[0] in SW.PENDING]
        if lack and rehearsal(): here = [f for f in here if f.exists()]; NOTES.append(f"稽古: まだ無い表は今の表で代用 {lack}")
        check_sha(here, verified(), ROOT, bad)
        WAIT.clear(); WAIT.update(wait_reasons(ids, got))
        n_, left = module(tab, "step_ck_plainwhy").plain(got, tab)          # 理由の文の直し(○× は変えない)
        NOTES.append(f"理由の直し {n_}")
        late = [x for x in left if "言葉の表の答え" in x[2]]
        if late and rehearsal():
            left = [x for x in left if x not in late]; NOTES.append(f"稽古: 言葉の表の作り直し待ち {dict(Counter(k for k, _, _ in late))}")
        if left: bad.append(f"理由に表や列の名前が残る・K54 の文が作れない・言葉の表の答えが違う {len(left)}行 {[(k, i, t[:60]) for k, i, t in left[:3]]}")
    if nxt: check_k23(tab, ids, got, bad)
    got.update(EXTRA); got.update(BEFORE)
    A = set(add_rows(tab)["id"]) if add_paths(tab) else set()
    got["足した行"] = {i: "足した" if i in A else "もと" for v in ids.values() for i in v}
    bad += left_over(tab, P, got)
    return P, ids, got, moved, bad


def check_k23(tab, ids, got, bad):
    """K23 の答えが、元の表の 4 条件の ○×・役割の帯の「近い」と合うか(線の場面 e2)。合わなければ止まる。"""
    t = load(tab, SW.K23T)
    if t is None or "場面の線_条件1" not in t or "K23" not in got or not any(x == "K23" for x in got): return
    t = t.set_index("id"); ng = []
    for i in ids.get("e2", []):
        r = t.loc[i]; n = sum(r[f"場面の線_条件{k}"] == "○" for k in "1234") if r["場面の線_値段"] else None
        b = re.findall(r"条件([○×]{4}) 近い=([○×])", r["K23_役割の帯_全部"])
        near = any(x == "○" for _, x in b); full = any(x == "○" and c == "○○○○" for c, x in b)
        want = "対象外" if n is None and not near else "○" if n == 4 or full else "×"
        if got["K23"].get(i) != want or (n is not None and str(n) != r["場面の線_条件数"]): ng.append(i)
    if ng: bad.append(f"K23 の答えと 4 条件の数が合わない {len(ng)}行 {ng[:3]}")


def diff(tab, P, ids, got):
    """前の回との違いを項目ごとに「元を替えた」「それ以外」に分ける。"""
    out = []
    for p in (x for x in P if x["種類"] in ("答え", "二段") and x["前の回の列"] and x["項目"] in got and x["形"] in ids):
        tname, col = p["前の回の列"].split(":"); old = load(tab, tname).set_index("id")
        now = f"二段|{p['列']}" if p["種類"] == "二段" else "|".join((p["元の表"], p["列"], p["上書きの表"], p["上書きの列"], p["上書きの規則"])); changed_src = now != p["前の回の元"]
        d = [i for i in ids[p["形"]] if i in old.index and i in got[p["項目"]] and old.at[i, col] != got[p["項目"]][i]]
        out.append(dict(項目=p["項目"], 形=p["形"], 元を替えた=len(d) if changed_src else 0, それ以外=0 if changed_src else len(d), 新しい行=sum(i not in old.index for i in ids[p["形"]]), 例=" ".join(d[:3])))
    return pd.DataFrame(out)


def run(tab, join, prev=None):
    if join: record_reads()
    P, ids, got, moved, bad = build(tab)
    D = diff(tab, P, ids, got)
    if len(D) and D["それ以外"].sum(): bad.append(f"元を替えていないのに変わった行 {int(D['それ以外'].sum())}: " + str(D[D['それ以外'] > 0][["項目", "形", "それ以外", "例"]].values.tolist()[:5]))
    rows = [dict(id=i, 形=s) for s in ("e2", "c", "c_cf") for i in ids.get(s, [])]
    for r in rows: r.update({k: v.get(r["id"], "") for k, v in got.items()})
    X = pd.DataFrame(rows); assert X.id.is_unique
    if not join and tab == TAB:                                        # --check: つないだ後の替わりと、前の表との違い
        if (tab / "step_ck_items3.csv.gz").exists(): check_sources3(tab / SOURCES3, ROOT, bad)
        prev = Path(prev) if prev else tab / f"{SW.PREV}.csv.gz"
        if not prev.exists(): bad.append(f"比べる前の表が無い {prev.name}")
        else:
            now = pd.read_csv(io.StringIO(X.to_csv(index=False)), dtype=str, keep_default_na=False)
            R = ripple(pd.read_csv(prev, comment="#", dtype=str, keep_default_na=False), now, {x["項目"] for x in P if x["種類"] == "二段"})
            R.to_csv(tab / "step_ck_ripple.csv", index=False)
            n = R["区分"].value_counts().to_dict()
            NOTES.append(f"前の表({prev.name})と違う行: 元の表で {n.get('元の表', 0)} / 波及だけ {n.get('波及', 0)} / どちらでもない {n.get('どちらでもない', 0)} / 決め95だけ {n.get('決め95', 0)}")
            b_ = pd.read_csv(prev, comment="#", dtype=str, keep_default_na=False).set_index("id"); a_ = now.set_index("id"); ii = a_.index.intersection(b_.index)
            NOTES.append("6 表の外で直した列: " + " / ".join(f"{c} {int((a_.loc[ii, c] != b_.loc[ii, c]).sum())}行" for c in SW.FIXED if c in a_ and c in b_)
                         + f"。前の表に無い列 {sorted(set(a_.columns) - set(b_.columns))[:8]} / 無くなった列 {sorted(set(b_.columns) - set(a_.columns))[:8]}")
            if n.get("どちらでもない"): bad.append(f"前の表と違う行で、元の表でも波及でもない {n['どちらでもない']}行 {R[R['区分'] == 'どちらでもない'][['id', '替わった列']].head(3).values.tolist()}")
    if not join or bad: return bad
    head = "# 実験。観測専用 / 売買未使用。手順CK 3回目。作り方 code/step_ck_join3.py と tables/step_ck_plan3.csv。勝ち負けは読んでいない。" + " / ".join(f"{n}={'使った' if f else 'まだ無い(元のまま)'}" for n, f in USED.items()) + "\n"
    text = head + X.to_csv(index=False)
    n = verify(tab, pd.read_csv(io.StringIO(text), comment="#", dtype=str, keep_default_na=False))
    if n: return [f"つないだ後の表から作り直すと違う {n}件"]
    (tab / "step_ck_items3.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
    D.to_csv(tab / "step_ck_diff3.csv", index=False)
    print("書いた行", len(X))
    out = sources(tab, P, ids, got)
    src3 = write_sources3(tab / SOURCES3, READ, tab / "step_ck_items3.csv.gz", verified(), ROOT)
    print("元の指紋を控えた", len(src3) - 1, "ファイル(照らした指紋", sum(r["種類"] == "照らした指紋" for r in src3), "・読んだ時の指紋", sum(r["種類"] == "読んだ時の指紋" for r in src3), ")")
    code, said = gate(out.parent, tab / "step_ck_items3.csv.gz")
    print(said)
    eg = Path(__file__).resolve().parent / "step_eg_check.py"          # 前に絵で決まった答えに戻っていないか(つないだ後に必ず)
    r = subprocess.run([sys.executable, "-B", str(eg), str(tab / "step_ck_items3.csv.gz")], capture_output=True, text=True, cwd=ROOT); print(r.stdout + r.stderr)
    if code: return ["表の門が止めた(上の文)"]
    return bad


ROOT = Path(__file__).resolve().parents[3]
ONE = "step_ck_one_answer.csv"          # column,where,one_answer_reason(コードの行を確かめて書いた物だけ)
MADE = "step_ck_made"
ONE_HN = ("step_rh2_one_answer", "step_rh2_same")   # 全部同じ答えの理由(HN)と、その時の答え


def reasons(tab):
    """-> {(列, where): (理由, その理由を書いた時の答え or None)}。「調べていない」の行は HN が理由の表に入れていないので、門で止まる。"""
    one = load(tab, ONE[:-4]); why = {} if one is None else {(r.column, r.where): (r.one_answer_reason, None) for r in one.itertuples()}
    a, b = (load(tab, n) for n in ONE_HN)
    if a is not None and b is not None:
        ans = {(c, w): v for c, w, v in zip(b["列"], b["形"], b["答え"])}
        why.update({(r.column, r.where): (r.one_answer_reason, ans.get((r.column, r.where))) for r in a.itertuples() if (r.column, r.where) in ans})
    c = load(tab, "step_rh3_one_answer")                              # 三角の作り直し(rh3)の分
    if c is not None: why.update({(r.column, r.where): (r.one_answer_reason, None) for r in c.itertuples()})
    return why


def sources(tab, P, ids, got, text_made_rows=None):
    """門(scripts/table_gate.py)の TABLE_SOURCES.csv を書く。そのまま写した列は元の表、道具の中で作った列(2段目・上書き・2表の足し合わせ・鍵の直し)は made の表。"""
    allk = sorted({x["項目"] for x in P if x["種類"] in ("答え", "二段")})
    cols = allk + [c for c in ("利確", "損切り", "入る値段", "入る時刻_utc", "数える組", "K32_A50", "K32_A38") if c in got]      # K32_A* は記録の列(門は見ない)
    why = reasons(tab); added = set(add_rows(tab)["id"]) if add_paths(tab) else set()
    text = k48_c_reason(tab, ids, got) if "K48" in got else ""
    if text: why["K48", "形=c"] = (text, None)
    why.update(WAIT or wait_reasons(ids, got))
    if "K29" in got: why.update(k29_reasons(tab, ids, got))
    rows, made = [], {}
    for c in cols:
        for p in (x for x in P if x["項目"] == c and x["種類"] in ("答え", "値", "二段") and x["形"] in ids):
            where = f"形={p['形']}"
            if p["種類"] == "二段" or p["上書きの表"] or "+" in p["元の表"] or p["絞り"] or p["鍵の直し"] or (tab / PATCH.get(p["元の表"], "-")).exists():
                made.setdefault(c, {}).update({i: got[c][i] for i in ids[p["形"]]}); src, col = None, c
            else:
                src = next(q for q in (tab / f"{p['元の表']}.csv.gz", tab / f"{p['元の表']}.csv") if q.exists()); col = p["列"]
                y = pd.read_csv(src, comment="#", dtype=str, keep_default_na=False); v = dict(zip(y["id"], y[col]))
                ng = {i for i in ids[p["形"]] if v.get(i) != got[c][i]}
                if ng and ng <= added:                 # 違うのが足した行だけの時は、作った表を元にする。ほかの違いは隠さず門で止める
                    made.setdefault(c, {}).update({i: got[c][i] for i in ids[p["形"]]}); src, col = None, c
            text, then = why.get((c, where), ("", None))
            if then is not None and {got[c][i] for i in ids[p["形"]]} != {then}: text = ""   # 理由を書いた時と答えが違えば使わない
            rows.append(dict(column=c, where=where, source=src, source_column=col, key="id", one_answer_reason=text))
    allid = [i for s in ("e2", "c", "c_cf") for i in ids.get(s, [])]
    m = tab / f"{MADE}.csv.gz"
    M = pd.DataFrame(dict(id=allid, **{c: [v.get(i, "") for i in allid] for c, v in made.items()}))
    m.write_bytes(gzip.compress(("# 実験。手順CK。つなぎの道具の中で作った列(code/step_ck_join3.py)。勝ち負けは無い。\n" + M.to_csv(index=False)).encode(), mtime=0))
    for r in rows:
        f = r["source"] or m
        r["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()
        r["source"] = str(f.resolve().relative_to(ROOT)) if f.resolve().is_relative_to(ROOT) else str(f.resolve())
    for n, f in USED.items():                                          # 門は見ない行。どの表を使ったかの記録
        src = "" if f is None else str(f.resolve().relative_to(ROOT)) if f.resolve().is_relative_to(ROOT) else str(f.resolve())
        rows.append(dict(column=f"入力:{n}", where="", source=src, source_column="まだ無い(元のまま)" if f is None else "使った(記録の列。○×に入れない)" if n in RECORD or n in (NAMES, SW.LA) or n in COMPARE else "使った", key="id",
                         sha256="" if f is None else hashlib.sha256(f.read_bytes()).hexdigest(), one_answer_reason=""))
    if (tab / f"{SW.WORDS}.csv.gz").exists():                          # 理由・内訳の列の出どころ
        rows += module(tab, "step_ck_plainwhy").source_rows(tab, [c for c in got], ROOT)
    out = (tab.parent if tab.name == "tables" else tab) / "TABLE_SOURCES.csv"
    pd.DataFrame(rows, columns="column,where,source,source_column,key,sha256,one_answer_reason".split(",")).to_csv(out, index=False)
    return out


def gate(folder, table):
    """門を動かして、出た文をそのまま返す。"""
    head = pd.read_csv(table, comment="#", nrows=0).columns      # 見る列は royal_count と同じ: 45 項目(K59 は数えた後に書く M703)と、数える時に使う 5 列
    must = [c for c in head if len(c) == 3 and c[0] == "K" and c[1:].isdigit() and c != "K59"] + [c for c in ("利確", "損切り", "入る値段", "入る時刻_utc", "数える組") if c in head]
    r = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/table_gate.py"), str(folder), str(table), *must], capture_output=True, text=True, cwd=ROOT)
    return r.returncode, r.stdout + r.stderr


def verify(tab, X):
    """試験: つないだ後の表の列だけから、頼る項目を作り直して数える。-> 違う数"""
    P = LASTP.get(tab) or plan(tab)
    ids = {s: list(g.id) for s, g in X.groupby("形")}; got = {c: dict(zip(X.id, X[c])) for c in X.columns if c not in ("id", "形")}
    bad = []; res = second(tab, P, ids, got, bad)
    n = sum(got[k][i] != a for (k, _), r in res.items() for i, (a, _w) in r.items())
    return n + len(bad)


def selftest():
    cols = "項目,種類,形,元の表,列,絞り,鍵の直し,上書きの表,上書きの列,上書きの規則,理由の表,理由の列,理由の答えの列,内訳の表,内訳の列,内訳の答えの列,許す言葉,前の回の列,前の回の元,決まり,FIX_HISTORY".split(",")
    row = lambda **k: {c: k.get(c, "") for c in cols}
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); W = lambda n, t: pd.DataFrame(t).to_csv(d / f"{n}.csv", index=False)
        W("a", dict(id=["1", "2"], x=["○", "対象外"])); W("s", dict(id=["1", "2"], st=["間", "同じ"])); W("why", dict(id=["1", "2"], ans=["×", "○"], t=["p", "q"])); W("old", dict(id=["1", "2"], x=["×", "○"]))
        base = dict(項目="Z", 種類="答え", 形="e2", 元の表="a", 列="x", 上書きの表="s", 上書きの列="st", 上書きの規則="対象外>同じ=○;○>間=×", 理由の表="why", 理由の列="t", 理由の答えの列="ans", 許す言葉="○|×", 前の回の列="old:x", 前の回の元="a|x|||")
        def go(**k):
            W(PLAN[:-4], [row(項目="行", 種類="行", 形="e2", 元の表="a"), row(**{**base, **k})]); return run(d, False)
        assert go() == [], go()
        W("why", dict(id=["1", "2"], ans=["○", "○"], t=["p", "q"])); assert any("違う元" in b for b in go(上書きの表="", 上書きの列="", 上書きの規則="")), "理由が別の元なのに止まらない"
        assert any("違う元" in b for b in go(理由の表="", 内訳の表="why", 内訳の列="t", 内訳の答えの列="ans")), "内訳が別の元なのに止まらない"
        assert any("表が無い" in b for b in go(元の表="nai")) and any("許していない" in b for b in go(理由の表="", 許す言葉="×"))
        W("a", dict(id=["1"], x=["○"])); W("a2", dict(id=["1", "2"], x=["○", "○"]))
        assert any("行が足りない" in b for b in go(元の表="a+a2")) or any("重なる" in b for b in go(元の表="a+a2"))
        W("a", dict(id=["1", "2"], x=["○", "○"])); assert any("元を替えていない" in b for b in go(理由の表="", 上書きの表="", 上書きの列="", 上書きの規則="")), "それ以外の違いで止まらない"
        (d / "fn.py").write_text('def f(r): return ("○" if r["Z"] == "○" else "×"), "w"\n')
        W("a", dict(id=["1", "2"], x=["○", "×"])); W("old", dict(id=["1", "2"], x=["○", "×"]))
        plain = row(**{**base, "上書きの表": "", "上書きの列": "", "上書きの規則": "", "理由の表": "a", "理由の列": "x"})
        two = row(項目="Y", 種類="二段", 形="e2", 元の表="fn", 列="f", 許す言葉="○|×")
        W(PLAN[:-4], [row(項目="行", 種類="行", 形="e2", 元の表="a"), plain, two]); assert run(d, False) == [], run(d, False)
        X = pd.DataFrame(dict(id=["1", "2"], 形=["e2", "e2"], Z=["○", "×"], Y=["○", "×"])); assert verify(d, X) == 0
        assert verify(d, X.assign(Y=["×", "×"])) == 1, "2段目の違いで止まらない"
        t = d / "step_ck_items3.csv.gz"
        _P, _ids, _got, _m, _b = build(d); t.write_bytes(gzip.compress(pd.DataFrame(dict(id=_ids["e2"], 形="e2", **{k: [v[i] for i in _ids["e2"]] for k, v in _got.items()})).to_csv(index=False).encode()))
        sources(d, _P, _ids, _got); code, said = gate(d, t); assert code == 0, said          # Z・Y は K で始まらないので列の点検は無い
        code, said = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/table_gate.py"), str(d), str(t), "Z", "Y"], capture_output=True, text=True, cwd=ROOT).returncode, ""; assert code == 0
        bytes_ = (d / "a.csv").read_bytes(); (d / "a.csv").write_bytes(bytes_ + b"3,x\n")
        assert subprocess.run([sys.executable, "-B", str(ROOT / "scripts/table_gate.py"), str(d), str(t), "Z"], capture_output=True, cwd=ROOT).returncode == 1, "元が変わっても門が止まらない"
        k = row(**{**base, "項目": "K36", "上書きの表": "", "上書きの列": "", "上書きの規則": "", "理由の表": "a", "理由の列": "x"})
        W(PLAN[:-4], [row(項目="行", 種類="行", 形="e2", 元の表="a"), k]); W("old", dict(id=["1", "2"], x=["○", "×"]))
        def new(**c): W("step_fw_k36why", c); return run(d, False)
        W("a", dict(id=["1", "2"], x=["○", "×"]))
        assert new(id=["1", "2"], K36_turn=["○", "×"], 理由=["p", "q"]) == [] and USED["step_fw_k36why"], "新しい表を使わない"
        for word, c in (("行が足りない", dict(id=["1"], K36_turn=["○"], 理由=["p"])), ("id が違う", dict(id=["1", "2", "9"], K36_turn=["○", "×", "×"], 理由=list("pqr"))),
                        ("違う元", dict(id=["1", "2"], K36_turn=["×", "×"], 理由=["p", "q"])), ("列が無い", dict(id=["1", "2"], 理由=["p", "q"]))):
            assert any(word in b for b in new(**c)), word + " で止まらない"
    with tempfile.TemporaryDirectory() as d:                          # 照らした後に替わった表・控えの無い表は止まる
        d = Path(d); f = d / "t.csv.gz"; f.write_bytes(gzip.compress(b"id,x\n1,a\n", mtime=0)); ok = {"t.csv.gz": {"sha": hashlib.sha256(b"id,x\n1,a\n").hexdigest()[:16]}}
        bad = []; check_sha([f], ok, d, bad); assert bad == [], bad
        f.write_bytes(gzip.compress(b"id,x\n1,b\n", mtime=0)); check_sha([f], ok, d, bad); assert len(bad) == 1 and "古い" in bad[0], bad
        bad = []; check_sha([f], {}, d, bad); assert len(bad) == 1 and "無い" in bad[0], bad
    with tempfile.TemporaryDirectory() as d:                          # つないだ後に、照らしていない側の元が 1 字替わったら止まる。波及の分け方
        d = Path(d).resolve(); (d / "research_pdca").mkdir(); a, b, j = (d / "research_pdca" / n for n in ("a.csv", "b.csv", "step_ck_items3.csv.gz"))
        a.write_text("id,x\n1,a\n"); b.write_text("id,y\n1,b\n"); j.write_bytes(gzip.compress(b"id\n1\n", mtime=0))
        rows = write_sources3(d / "s.csv", [str(a), str(b)], j, {"research_pdca/a.csv": {"sha": hashlib.sha256(a.read_bytes()).hexdigest()[:16]}}, d)
        assert [r["種類"] for r in rows] == ["つないだ表", "照らした指紋", "読んだ時の指紋"], rows
        bad = []; check_sources3(d / "s.csv", d, bad); assert bad == [], bad
        b.write_text("id,y\n1,c\n"); check_sources3(d / "s.csv", d, bad); assert len(bad) == 1 and "b.csv" in bad[0] and "読んだ時の指紋" in bad[0], bad
        T = lambda **c: pd.DataFrame(dict(id=["1", "2", "3", "4"], **c))
        R = ripple(T(K40=list("○○○○"), K49=list("○○○○"), K10=list("○○○○")), T(K40=list("×○○○"), K49=list("××○○"), K10=list("○○×○")), {"K49"})
        assert dict(zip(R.id, R["区分"])) == {"1": "元の表", "2": "どちらでもない", "3": "どちらでもない"} and R["替わった元の項目"].iloc[0] == "K40", R
    one = lambda src: [{"項目": "K43", "種類": "答え", "元の表": SW.K43T, "内訳の表": src}]
    bad = []; check_breakdown(one(SW.K43T), bad); assert bad == [], bad
    check_breakdown(one("step_dl2_detail"), bad); assert len(bad) == 1 and "内訳が答えと違う表" in bad[0], bad      # わざと古い表に戻すと止まる
    print("selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    else:
        if "--join" in sys.argv:                                        # AI が照らした表が替わっていたら、つながない(F706)
            r = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/verified_tables.py"), "check"], capture_output=True, text=True, cwd=ROOT)
            if r.returncode: sys.exit("つながない(照らした表の指紋)\n" + r.stdout + r.stderr)
            print(r.stdout.strip())
        bad = run(TAB, "--join" in sys.argv, sys.argv[sys.argv.index("--prev") + 1] if "--prev" in sys.argv else None)
        print("問題", len(bad)); print("\n".join(bad + NOTES))
        sys.exit(1 if bad else 0)
