"""実験。観測専用 / READY通知不可 / 売買未使用。「直った」とした不具合が、表を作り直した時に元へ戻っていないかを見る(F670 / M746)。勝ち負けは読まない。
2026 の終わりまでに直した 60 件のうち 9 件が、作り直しで黙って元へ戻っていた(FIX_HISTORY 303)。1 件ずつ「直った印」を式で書き、1 つでも外れたら止まる。
表は step_ck_items3(つないだ後)。まだ無い時は --plan で、つなぐ設定(step_ck_plan3.csv)の元の列を直に読んで試す。
python -B check_fixed_defects_by_designer.py [--plan]   終わりの印 0 = 全部残っている
分からない事: 式に書けない不具合(絵の言葉など)は「機械では見ない」と出る。それは絵で見る。"""
import csv
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[3]; F = ROOT / "research_pdca/v7_scenes"; TAB = F / "tables"
OK, NG, NA, UNK, YET = "○", "×", "対象外", "分からない", "まだ"


def rd(name):
    return _join().load(TAB, name).set_index("id")          # 足した 4 行(step_dw6_add4)・利確が変わった行の上書きも、つなぐ時と同じに読む


def _join(box=[]):
    if not box:
        import importlib.util
        sp = importlib.util.spec_from_file_location("cf_join", F / "code/step_ck_join3.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); box.append(m)
    return box[0]


def _rd_plain(name):
    p = next(q for q in (TAB / f"{name}.csv.gz", TAB / f"{name}.csv") if q.exists())
    return pd.read_csv(p, comment="#", dtype=str, keep_default_na=False).set_index("id")


def SW(name, box=[]):
    """後から作り直した表の名前は step_ck_swap.py の 1 か所だけで決める(古い名前を読み続けた事が 1 回あった。F771)"""
    if not box:
        import importlib.util
        sp = importlib.util.spec_from_file_location("cf_swap", F / "code/step_ck_swap.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); box.append(m)
    return getattr(box[0], name)


class Table:
    """項目の列を出す。つないだ表があればそれ、--plan なら設定の元の列。"""
    def __init__(self, plan):
        self.B = rd("step_dw7_main"); self.cache = {}
        use = self.B["組_合わせ"].isin(["主", "重ね"]) & self.B["形"].isin(["e2", "c_cf"]); self.ids = self.B.index[use]
        self.plan = plan
        if plan:
            with open(TAB / "step_ck_plan3.csv", encoding="utf-8") as h: self.P = list(csv.DictReader(x for x in h if not x.startswith("#")))
        else: self.X = rd("step_ck_items3"); assert set(self.ids) <= set(self.X.index), "数える行がつないだ表に無い"

    def src(self, name):
        if name not in self.cache: self.cache[name] = rd(name)
        return self.cache[name]

    def __call__(self, col):
        if not self.plan: return self.X.loc[self.ids, col]
        out = pd.Series("", index=self.ids, dtype=object)
        for p in self.P:
            if p["項目"] != col or p["種類"] not in ("答え", "値"): continue
            ii = self.ids[self.B.loc[self.ids, "形"] == p["形"]]
            if not len(ii): continue
            for name in p["元の表"].split("+"):
                t = self.B if name == "@土台" else self.src(name); got = ii[ii.isin(t.index)]; out[got] = t.loc[got, p["列"]]
        if (out == "").all(): raise KeyError(col)
        return out

    def base(self, c): return self.B.loc[self.ids, c]


CHECKS = []


def check(ids, what):
    def deco(f): CHECKS.append((ids, what, f)); return f
    return deco


num = lambda s: pd.to_numeric(s, errors="coerce")


ONESIDED = {"K17": "型の線は、作る時に 20 本以上離れ・触れ 2 回以上の物だけを線にしている(満たさない線は型にならない)", "K02": "発表の時刻が表に無い日は × でなく「分からない」", "K13": "並びを読んだかの記録の列", "K28": "線を 0.3 本分以上外で閉じた足の後だけを場面に選んでいる", "K54": "損切りを線の外 10 pips までに置ける場面だけを数える形に残している",
            "K18": "決め 41:割れた線は比べる相手から外す(所有者 M039)。線を引く時に、割れていない中で一番急な線をもう選んでいるので、× が残らない。下の d40_k18 で、比べた相手の中に割れていない線が残っていない事を毎回見る"}


def both(T, col):
    """○ と × が両方ある。片方しか無いのが当たり前の項目は、理由を上に書いた物だけ通す(増やす時は絵かコードで確かめてから)"""
    v = T(col).value_counts(); miss = [a for a in (OK, NG) if not v.get(a, 0)]
    return [] if not miss or (col in ONESIDED and miss == [NG]) else [f"{col} {v.to_dict()}"]


for d, c in (("D12", "K15"), ("D20", "K36"), ("D26", "K33"), ("D26", "K34"), ("D58", "K34"), ("D63", "K01"), ("D19", "K30"), ("D10", "K23"), ("D18", "K22"), ("D01", "K17"), ("D40", "K18"), ("D57", "K02"), ("D06", "K05"), ("D28", "K13"), ("D62", "K08"), ("D24", "K27"), ("D07", "K39"), ("D42", "K24"), ("D42", "K28"), ("D25", "K20"), ("D25", "K53"), ("D25", "K54")):
    check(d, f"{c} の ○ と × が両方ある")(lambda T, c=c: both(T, c))


@check("D25", "K44 は、指標(平均線・RSI・MACD・ボリンジャー)を呼んだら止まる形で 1 行ずつ作り直して、入る所・損切り・利確が今の表と同じ行だけ ○")
def d25_k44(T):
    """× が 1 つも無いのは、場面の探し方が指標を使わないため。書いた答えでなく、作り直した証拠の表(step_fi2_k44)と今の表を毎回 1 行ずつ照らす"""
    e = T.src("step_fi2_k44"); miss = [i for i in T.ids if i not in e.index]
    if miss: return [f"作り直しの表に無い {len(miss)} 行 {miss[:3]}"]
    e = e.loc[T.ids]; same = (e["今の表と違う列"] == "無し") & (e["向き"] == T.base("向き")) & (e["入る時刻_utc"].str[:16] == T.base("入る時刻_utc").str[:16])
    for c in ("入る値段", "損切り", "利確"): same &= (num(e[c]) - num(T.base(c))).abs() < 1e-6
    return [f"{i} K44={a} だが作り直しと同じ={b}" for i, a, b in zip(T.ids, T("K44"), same) if (a == OK) != b]


@check("D27 D60", "損切りが線(水平の線・谷・斜めの線)の外、要る幅だけ離れている時だけ K53 ○")
def d27(T):
    t = T.src("step_fc2_cols").loc[T.ids]; gap = num(t["K53_外へpips"]) - num(t["K53_要るpips"]); v = T("K53")
    return list(T.ids[(v == OK) & (gap < -.051)]) + list(T.ids[(v == NG) & (gap > .051)])


@check("D67 D69", "損切りの目印の山谷を、入る前に越えていない")
def d69(T):
    f = TAB / "check_s6_broken_dw7_main_by_designer.csv"
    if not f.exists(): return ["check_s6_broken_by_designer.py step_dw7_main.csv.gz をまだ走らせていない"]
    t = pd.read_csv(f, dtype=str, keep_default_na=False); c = "目印" if "目印" in t else None
    if c is None: return [f"列 目印 が無い {list(t)[:6]}"]
    return list(t.loc[t["id"].isin(T.ids) & (t[c] != "越えていない"), "id"])


@check("D40", "K18 ○ の行は、割れていないほかの線が相手に残っていない(× が 0 なのは決め 41 のため)")
def d40_k18(T):
    t = T.src("step_it3_cols").loc[T.ids]; v = T("K18"); ok = t["K18_理由"].str.contains("まだ割れていないほかの線は無い|まだ割れていないほかの線の中で一番急|一番外|より急な線は無い", regex=True)
    return list(T.ids[(v == OK) & ~ok]) + list(T.ids[v != t["K18_新"]])


@check("D50 D31", "K31 ○ は、入る時の値段が戻りの帯の近く(4 時間足の波に戻っている)時だけ")
def d50(T):                                       # 帯は今の表から(名前は step_ck_swap の GB)
    t = T.src(SW("GB")).loc[T.ids]; lo, hi, c = num(t["K31_帯の下端"]), num(t["K31_帯の上端"]), num(T.base("入る値段")); far = pd.concat([lo - c, c - hi], axis=1).max(axis=1).clip(lower=0) * 100
    a = num(T("倍率")) * 0 + far; return list(T.ids[(T("K31") == OK) & ~(a <= 60)])


@check("D39", "4 時間足の波の始点が探す範囲の端で切れた行に、端の印がある")
def d39(T):
    v = T("K31_端").value_counts(); return [] if v.get(OK, 0) else [f"K31_端 {v.to_dict()}"]


@check("D14", "K14 の、抜けた幅が数字で入っている(× の行)")
def d14(T):
    v = T("K14"); w = num(T("K14_抜けた幅pips")); return list(T.ids[(v == NG) & w.isna()])


@check("D32 D68", "利確までの間に、日足・週足の山谷(直前 800 本・200 本)が残っていない")
def d32(T):
    import importlib.util
    s = importlib.util.spec_from_file_location("fdba", F / "code/step_ba_table.py"); A = importlib.util.module_from_spec(s); s.loader.exec_module(A); d = A.load()[2]
    piv = {}
    for tf, k in (("D", 5), ("W", 2)):
        for q, j in ((1, 1), (-1, 2)):
            v = q * d.arr[tf][j]; n = len(v); piv[tf, q] = np.array([i for i in range(k, n - k) if v[i] >= v[i - k:i + k + 1].max()])
    bad = []
    for i in T.ids:
        r = T.B.loc[i]; sg = 1 if r["向き"] == "買い" else -1; t0 = np.datetime64(r["入る時刻_utc"], "ns"); E, G = float(r["入る値段"]), float(r["利確"])
        for tf, k, last in (("D", 5, 800), ("W", 2, 200)):
            N = int(np.searchsorted(d.end[tf], t0, "right"))
            for q in (1, -1):
                p = piv[tf, q]; p = p[(p + k < N) & (p >= N - last + k)]; x = np.round(d.arr[tf][1 if q > 0 else 2][p], 3)
                if ((sg * (x - E) > 5e-4) & (sg * (G - x) > 5e-4)).any(): bad.append(i)
    return sorted(set(bad))


@check("D35", "K40 ○ の行に、足の先から線までの距離が数字で入っている")
def d35(T): return list(T.ids[(T("K40") == OK) & num(T("K40_先からの距離")).isna()])


@check("D40 D48", "K41 ○ の足の名前が、入る向きと同じ側")
def d40(T):
    v, n, s = T("K41"), T("K41_name"), T("向き")
    wrong = [(s[i] == "買い" and re.search("上ヒゲ|上ひげ|陰", n[i]) and not re.search("下ヒゲ|下ひげ|陽", n[i])) or (s[i] == "売り" and re.search("下ヒゲ|下ひげ|陽", n[i]) and not re.search("上ヒゲ|上ひげ|陰", n[i])) for i in T.ids]
    return list(T.ids[(v == OK) & (pd.Series(wrong, index=T.ids).astype(bool) | (n == ""))])


@check("D45 D21", "K24 ○ の線の行は、抜けを確かめた足の後、帯の外で終値が付いて離れ(離れた幅>0)、その後に帯へ戻り、返した足が戻りの始まり以後で入る時刻まで")
def d45(T):                                       # 今の表(step_ck_swap の FR)を読む。離れた幅は step_ck_extra(足から計算し直した別の表。FR が替わったら作り直す)。「離れた」は確かめた足か、その後の足の終値で見る(決め 64)ので、確かめた足も含む幅
    t = T.src(SW("FR")); ii = T.ids[(T.base("形")[T.ids] == "e2") & (T("K24") == OK)]; q = t.reindex(ii).fillna(""); w = num(T.src(SW("EXTRA"))["K24_離れた幅_確かめた足も含むpips"].reindex(ii))
    good = (q["戻りの始まり"] > q["確かめた足"]) & (q["確かめた足"] != "") & (q["K24_時刻"] >= q["戻りの始まり"]) & (q["K24_時刻"].str[:16] <= T.base("入る時刻_utc")[ii].str[:16]) & (w > 0)
    return list(ii[~good.to_numpy()])


@check("D52", "K33 ○ のうち首の型の抜けは、入る値段が首の外側にある")
def d52(T):
    k = T.src("step_dt_k33"); ii = T.ids[T.ids.isin(k.index)]; q = k.loc[ii]; sg = T.base("向き")[ii].map({"買い": 1, "売り": -1}); e = num(T.base("入る値段")[ii])
    return list(ii[(T("K33")[ii] == OK) & (q["K33_main"] == OK) & (num(q["首"]).notna()) & (sg * (e - num(q["首"])) < -1e-6)])


@check("D54", "K25 は、2 本の線の抜け・形の線・上の足の収束のどれかが × なら ×、× が無くて まだ があれば まだ(FIX_HISTORY 257、決め 15)")
def d54(T):                                       # 今の表(step_ck_swap の FS)の理由に書いてある部品の答えから、まとめ直して照らす
    t = T.src(SW("FS")).loc[T.ids]; bad = []
    for i, w, v in zip(T.ids, t["K25_理由"], T("K25")):
        p = re.findall(r"=(○|×|まだ|対象外|分からない)", w); want = NG if NG in p else YET if YET in p else UNK if UNK in p else OK if OK in p else NA
        if not p or v != want: bad.append(i)
    return bad


@check("D55", "急落の印が立つ行は K06 ○ にならない")
def d55(T): return list(T.ids[(T("K06") == OK) & (T.src(SW("TR4")).loc[T.ids, "K06_印"] == "急落")])      # 2027-01-02 今の印(決め 21)を読む


@check("D38", "資料が名前で挙げる指標(FOMC 日銀 ECB 英中銀 CPI PCE 雇用統計 GDP)が、どれも K03 の × の理由に出てくる")
def d38(T):
    t = T.src("step_dw6_k03"); w = " ".join(t.loc[t["K03"] == NG, "K03_理由"]); return [x for x in ("FOMC", "BOJ", "ECB", "BOE", "CPI", "PCE", "NFP", "GDP") if x not in w]


@check("D57", "K02 K05 の「分からない」が、どの 3 か月でも 3 割を超えない(発言の記録が半年分しか無かった時は全部だった)")
def d57(T):
    q = pd.to_datetime(T.base("入る時刻_utc")).dt.to_period("Q").astype(str); return [f"{c} {p} 分からない {r:.0%}" for c in ("K02", "K05") for p, r in (T(c) == UNK).groupby(q).mean().items() if r > .3]


@check("D33", "K31 ○ の行は K09 も ○(戻りの帯は上の足の所)")
def d33(T): return list(T.ids[(T("K31") == OK) & (T("K09") != OK)])


@check("D07", "型がある(K38 ○)行は、K39 を必ず照らしてある。型が無い行は ○ にならない")
def d07(T): return list(T.ids[((T("K38") == OK) & ~T("K39").isin([OK, NG])) | ((T("K38") != OK) & (T("K39") == OK))])


@check("D08", "数えるプログラムが、損切り・利確の封と照らしてから数える")
def d08(T):
    s = (F / "code/royal_count.py").read_text(encoding="utf-8"); m = s[s.index("def main"):]
    return [] if "sealed(" in m and m.index("sealed(") < (m.index("engine") if "engine" in m else len(m)) else ["royal_count.py の main が封を読んでいない"]


@check("D04", "分からない行に理由の言葉がある(K47〜K50 K02 K05 K45)")
def d04(T):
    if T.plan: return None
    return [f"{c}:{i}" for c in ("K02", "K05", "K45", "K47", "K48", "K49", "K50") for i in T.ids[(T(c) == UNK)] if not str(T.X.at[i, f"{c}_理由"]).strip()]


@check("全部", "数える行の 45 項目に空の答えが無い")
def full(T):
    bad = []
    for c in sorted({p["column"] for p in []} or [f"K{n:02d}" for n in (1, 2, 3, 5, 6, 7, 8, 9, 10, 13, 14, 15, 17, 18, 20, 22, 23, 24, 25, 27, 28, 31, 33, 34, 36, 38, 39, 40, 41, 42, 43, 44, 45, 52, 53, 54, 56, 57)] + ([] if T.plan else ["K29", "K30", "K47", "K48", "K49", "K50", "K59"])):
        try: e = T.ids[~T(c).isin([OK, NG, NA, UNK, YET])]
        except KeyError: bad.append(f"{c} の列が無い"); continue
        if len(e): bad.append(f"{c} {len(e)} 行 {list(e[:3])}")
    return bad


def main():
    T = Table("--plan" in sys.argv); print("見る表:", "つなぐ設定の元の列(試し)" if T.plan else "step_ck_items3", "/ 数える行", len(T.ids)); red = 0
    for ids, what, f in CHECKS:
        try: bad = f(T)
        except (KeyError, StopIteration, FileNotFoundError) as e: bad = [f"列か表が無い: {type(e).__name__} {e}"]
        if T.plan and bad and "KeyError" in str(bad[0]) and re.search("'K(29|30|47|48|49|50)'", str(bad[0])): bad = None     # つなぐ時に計算する項目
        if bad is None: print("見ない", ids, what, "(つないだ後だけ)"); continue
        red += bool(bad); print("戻っている" if bad else "よい", ids, what, f"{len(bad)} 件 {[str(b)[:90] for b in bad[:5]]}" if bad else "")
    print("機械では見ない(絵で見る): D13 D22 D23 D29 D30 D34 D36 D37 D41 D43 D44 D46 D47 D51 D53 D56 D59 D66")
    print("戻っている物", red); return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
