"""実験。観測専用 / 売買未使用。手順BB join3(step_bb_join2 の写し + 決め 92〜97 の新しい表と決め 95): つなぎの「別の書き方」。step_ck_join3・step_ck_build・step_ck_stage2 のコードは使わない。
1段目 = step_ck_plan3.csv の 項目・形・元の表・列・絞り、その上に新しい表(下の NEW)。2段目 = RULES_STAGE2_BY_DESIGNER.md と決めの表の文から。
出力は scratchpad/bb_join3/ だけ。勝ち負けは読まない。
python3 -B step_bb_join3.py [照らす表の道]"""
import importlib.util
import collections, csv, io, os, re, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
TAB = Path(os.environ.get("BB_TAB") or HERE / "tables")          # 稽古と同じ入力で照らす時だけ BB_TAB
SC = Path("/tmp/claude-0/s/297670254253/scratchpad")
OUT = SC / "bb_join3"
WAIT, DK, OK, NG, YET = "材料待ち", "分からない", "○", "×", "まだ"
_c = {}


def load(n):
    if n not in _c:
        p = next((TAB / f"{n}{s}" for s in (".csv.gz", ".csv") if (TAB / f"{n}{s}").exists()), None)
        x = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False) if p else None
        add = TAB / f"step_dw6_add4__{n}.csv"
        if x is not None and add.exists():
            y = pd.read_csv(add, comment="#", dtype=str, keep_default_na=False)
            x = pd.concat([x, y[~y.id.isin(x.id)]], ignore_index=True).fillna("")
        if x is not None and n == "step_fa_cols":            # 増えた 4 行の列は step_fa2_add4(その表の 1 行目の文。設定の表には無い)
            y = load("step_fa2_add4").set_index("id")
            for k in set(y.columns) & set(x.columns):
                m = x.id.isin(y.index) & (x[k] == ""); x.loc[m, k] = x.id[m].map(y[k])
        _c[n] = x
    return _c[n]


def col(n, c):
    x = load(n)
    assert x is not None and c in x.columns, (n, c)
    return dict(zip(x.id, x[c]))


# 新しい表(step_ck_swap の名前)と、後の決めで答え直した表。項目 -> (表, 列)。全部の形に当てる
NEW = {**{k: ("step_gb4_cols", f"{k}_新") for k in ("K09", "K31", "K36", "K40")},
       "K09_main_届いた物": ("step_gb4_cols", "K09_届いた物_新"), "軸_戻り距離pips": ("step_gb4_cols", "軸_戻り距離pips"), "軸_役割の線距離pips": ("step_gb4_cols", "軸_役割の線距離pips_新"),
       **{k: ("step_fs12_cols", f"{k}_main") for k in ("K25", "K33", "K34", "K38", "K39")},
       **{k: ("step_fs12_cols", k) for k in ("K25_内訳", "K25_state", "K38_name", "K38_side", "K38_kind", "K38_型の向き", "K38_入る向きと型の向きが同じ", "型の線までATR", "K33_main_状態", "軸_型の近さ")},
       "K38_main": ("step_fs12_cols", "K38_main"),
       **{k: ("step_fr7_cols", k) for k in ("K24", "K28", "K41")}, "K43": ("step_fr8_cols", "K43"),
       "K20": ("step_tr3_cols", "K20"), "K23": ("step_tr3_cols", "K23_新"), "K57": ("step_tr3_cols", "K57"),
       "K06": ("step_tr4_k06k01", "K06_新"), "K01": ("step_tr4_k06k01", "K01_新"), "K01_味方の数": ("step_tr4_k06k01", "K01_味方の数"), "K01_逆の数": ("step_tr4_k06k01", "K01_逆の数"),
       "K18": ("step_it3_cols", "K18_新"), "K45": ("step_it3_cols", "K45_新"), "平均線": ("step_it3_cols", "平均線_新"), "問4": ("step_it3_cols", "問4_新"),
       "K27": ("step_fr5_brk", "K27_main"), "K42": ("step_fr5_brk", "K42_main"), "K22": ("step_tr_k23k22", "K22_新"),
       "K41_name": ("step_fr7_cols", "K41_name"), "K24_cross": ("step_fr7_cols", "K24_cross"), "K40_先からの距離": ("step_ck_extra", "K40_先からの距離")}
# 決め 68(step_fa4_k14・step_it4_k45)・決め 69(step_wk1_cols)。表の 1 行目の文が言う差し替え
NEW.update({"K14": ("step_fa4_k14", "K14_main"), "K14_抜けた幅pips": ("step_fa4_k14", "K14_抜けた幅pips"), "K45": ("step_it4_k45", "K45_新"), "K18": ("step_it4_k45", "K18_新"),
            "平均線": ("step_it4_k45", "平均線_新"), "問4": ("step_it4_k45", "問4_新"), "K24": ("step_wk1_cols", "K24"), "K41": ("step_wk1_cols", "K41"),
            "K41_name": ("step_wk1_cols", "K41_name"), "K24_cross": ("step_wk1_cols", "K24_cross"), "逆向きの足": ("step_wk1_cols", "逆向きの足_新")})


# 決め 69 の後の表(つないだ時の TABLE_SOURCES.csv の出どころに合わせた。2026-01-02)
NEW = {k: (("step_gb5_cols", c) if t == "step_gb4_cols" else ("step_fs13_cols", c) if t == "step_fs12_cols" else ("step_wk2_cols", c) if t == "step_wk1_cols" else (t, c)) for k, (t, c) in NEW.items()}
NEW.update({"K23": ("step_sl_k23", "K23"), "K41_足の時刻": ("step_wk2_cols", "K41_足の時刻"), "線を終値で抜けた": ("step_gb5_cols", "線を終値で抜けた_新"),
            "逆向きの足_line_理由": ("step_wk2_cols", "逆向きの足_理由")})

# 決め 92・93・94・96・97 の新しい表。表がある物だけ当てる(列が無い物は前の表のまま)
def _has(n): return (TAB / f"{n}.csv.gz").exists()


_gs = importlib.util.spec_from_file_location("bb_gbname", HERE / "code/step_ck_gbname.py"); GN = importlib.util.module_from_spec(_gs); _gs.loader.exec_module(GN)
if _has(GN.GB): NEW = {k: ((GN.GB, c) if t == "step_gb5_cols" else (t, c)) for k, (t, c) in NEW.items()}
if _has(GN.GB) and "K08_新" in pd.read_csv(TAB / f"{GN.GB}.csv.gz", comment="#", nrows=0).columns: NEW["K08"] = (GN.GB, "K08_新")
_ren = {"step_fr7_cols": GN.FR, "step_fr8_cols": GN.K43T, "step_wk2_cols": GN.WK}
NEW = {k: (_ren.get(t, t), c) for k, (t, c) in NEW.items()}
if GN.GB != "step_gb5_cols" and _has("step_ck_extra4"): NEW["K40_先からの距離"] = ("step_ck_extra4", "K40_先からの距離")
if _has("step_bi39_cols"): NEW["K39"] = ("step_bi39_cols", "K39_main")
if _has("step_bi57_cols"): NEW["K57"] = ("step_bi57_cols", "K57")
if _has("step_bi27_cols"): NEW["K27"] = ("step_bi27_cols", "K27_main")
if _has("step_bi25_cols"): NEW.update({"K25": ("step_bi25_cols", "K25_main"), "K25_内訳": ("step_bi25_cols", "K25_内訳"), "K25_state": ("step_bi25_cols", "K25_state")})
if _has("step_sl_k23b"): NEW["K23"] = ("step_sl_k23b", "K23")

# 記録の列: つなぐ側と同じ元に(答えと同じ表の理由・決め 44 / K31 を決めた表)
NEW.update({"問4_理由": (NEW["問4"][0], "問4_理由"), "K31_端": ("step_gb_k31", "K31_端")})
# K31 の内訳の列は決め 92・93 の波で作り直した表から(列の対応は つなぐ側と同じ)
if GN.K31D != "step_gb_k31":
    NEW.update({k: (GN.K31D, c) for k, c in (("K31_端", "K31_端"), ("K31_始点", "K31_始点"), ("K31_帯下", "K31_帯下"), ("K31_帯上", "K31_帯上"),
                ("K31_深さ_入る時刻", "K31_深さ_入る時刻"), ("K31_61_8超_入る時刻", "K31_61_8超"), ("K31_78_6超_入る時刻", "K31_78_6超"))})


def rename_types(D):
    """型の抜けの理由(記録の列)の型の名前を step_fs8_names の新しい名前に(初めに出る名前だけ)。"""
    t = pd.read_csv(TAB / "step_fs8_names.csv.gz", comment="#", dtype=str, keep_default_na=False)
    at = {}
    for i, a, b in zip(t["id"], t["前の名前"], t["新しい名前"]): at.setdefault((i, a), b)
    def one(i, v):
        m = re.search("上昇三角|下降三角|対称三角|上昇ウェッジ|下降ウェッジ", v)
        return v[:m.start()] + at.get((i, m[0]), m[0]) + v[m.end():] if m else v
    D["型の抜けの理由"] = [one(i, v) for i, v in zip(D["id"], D["型の抜けの理由"])]


def first_stage():
    L = [l for l in open(TAB / "step_ck_plan3.csv", encoding="utf-8") if not l.startswith("#")]
    P = list(csv.DictReader(io.StringIO("".join(L))))
    alias = {r["項目"]: r["元の表"] for r in P if r["種類"] == "別名"}
    base_name = next(r["元の表"] for r in P if r["種類"] == "土台")
    M = load(base_name); base = M.set_index("id").to_dict("index")
    rows = {i: {"id": i, "形": f} for i, f in zip(M.id, M["形"])}
    src = {}
    for r in P:
        if r["種類"] not in ("答え", "値"):
            continue
        item, f, t, c, cond = r["項目"], r["形"], r["元の表"], r["列"], r["絞り"]
        t = base_name if t == "@土台" else alias.get(t, t)
        if item in NEW:
            t, c, cond = *NEW[item], ""
        look = {}
        for n in t.split("+"):
            x = load(n)
            if x is None or c not in x.columns: continue
            if cond:
                k, v = cond.split("=", 1)
                if k != "形" and k in x.columns: x = x[x[k] == v]
            for i, v in zip(x.id, x[c]): look.setdefault(i, v)
        src.setdefault(item, set()).add(f"{t}:{c}")
        for i, x in rows.items():
            if x["形"] == f: x[item] = look.get(i, WAIT)
    for i, x in rows.items():
        for k, (n, c) in NEW.items():                       # 設定の表に行の無い項目・列
            if k not in x: x[k] = col(n, c).get(i, WAIT)
    rh = load("step_rh3_tri4")                              # 手順RH3: 三角で調べずに ○ だった K22・K52・K54(決まりの文は無い)
    diff = collections.Counter()
    for i, k, v in zip(rh.id, rh["項目"], rh["答え"]):
        if rows[i].get(k) != v:
            diff[k] += 1
            if k != "K22": rows[i][k] = v
    print("RH3 の表と今の値の違い", dict(diff), "(K22 は後の決め 18 の表を使う)")
    return rows, base, P, src


def f(v):
    try: return float(v)
    except (ValueError, TypeError): return None


def agree(v):
    return v if v in (OK, NG, WAIT) else DK


def both_ok(a, b):
    return NG if NG in (a, b) else OK if a == b == OK else WAIT if WAIT in (a, b) else DK


def second_stage(x, base, T):
    i = x["id"]; a = lambda k: x.get(k, WAIT); o = {}
    A = f(T["atr"].get(i, ""))
    def near(k):
        d = f(a(k)); return d is not None and A is not None and abs(d) <= A + 1e-9
    o["ax_fib"] = OK if a("K31") == OK and near("軸_戻り距離pips") else NG
    o["ax_pat_m162"] = OK if a("K33") == OK and a("軸_型の近さ") == OK else NG
    o["ax_flip"] = OK if a("K36") == OK and near("軸_役割の線距離pips") else NG
    n = [o["ax_fib"], o["ax_pat_m162"], o["ax_flip"]].count(OK)
    o["axis_n"] = str(n); o["K29"] = OK if n == 3 else NG; o["K30"] = OK if n >= 2 else NG
    o["item_n"] = str([a("K31"), a("K33"), a("K36")].count(OK))
    reach = a("K09_main_届いた物")
    o["届いた線"] = WAIT if reach == WAIT else OK if any(x and "戻りの帯" not in x for x in reach.split("、")) else NG      # 決め 95: 戻りの帯のほかは全部、支え・抵抗
    o["逆の型"] = T["gyaku"].get(i, WAIT)
    nl = NG if a("線を終値で抜けた") == OK else DK
    nomat = a("戻りの先") == NG and a("線を終値で抜けた") != OK
    o["線なしの答え"] = "" if o["届いた線"] == OK else nl
    sr = OK if OK in (o["届いた線"], a("K36")) else nl
    k08, same = a("K08"), a("上の同じ向き"); opp = T["opp"].get(i, WAIT)
    if k08 == NG: up = NG if opp == "有" else DK
    else: up = OK if k08 == same == OK else DK
    k15 = a("K15"); dow = agree(k15)
    gy = o["逆の型"] == OK
    kata = OK if a("K33") == OK and not gy else NG if gy and a("K33") != OK else DK
    pro = OK in (a("K40"), a("K42")); con = a("逆向きの足") not in ("無し", DK, "", WAIT)
    candle = OK if pro and not con else NG if con and not pro else DK
    k45 = a("K45"); ind = k45 if k45 in (OK, NG) else DK
    y, m = f(a("K01_味方の数")), f(a("K01_逆の数"))
    fund = OK if y > m else NG if m > y else DK
    k53 = a("K53"); loss = OK if k53 == OK and base[i]["2倍以上"] == OK else NG
    o["損切りの位置"] = loss
    eight = [up, dow, sr, kata, candle, ind, fund, loss]
    for k, v in zip(["K47_上の足の向き", "K47_ダウの形", "K47_支え・抵抗", "K47_型", "K47_ローソク足", "K47_指標", "K47_ファンダ", "K47_損切りの位置"], eight):
        o[k] = v
    o["K47"] = OK if all(v != "" for v in eight) else WAIT
    o["K47_賛成の数"], o["K47_反対の数"], o["K47_分からない数"] = (str(eight.count(v)) for v in (OK, NG, DK))
    o["K48_反対が0"] = OK if NG not in eight else NG
    o["K48"] = NG if NG in eight else DK if any(v != OK for v in eight) else OK
    osc_raw = a("オシレーター"); osc = osc_raw if osc_raw in (OK, NG) else DK
    five = [both_ok(dow, up), OK, agree(a("平均線")), osc, candle]

    def k49(v, raw_osc):
        yes = v.count(OK); rest = sum(YET in e or e == WAIT for e in v[:3] + [raw_osc] + v[4:])
        return OK if yes >= 3 else NG if yes + rest < 3 else DK
    o["K49"] = k49(five, osc_raw)
    o["K49_ダウ場面だけ"] = a("ダウ")
    o["K49_line2_文の形"] = k49([five[0], o["届いた線"]] + five[2:], osc_raw)
    k43 = a("K43")
    q1 = OK if T["flow"][i] == T["shape"][i] and T["flow"][i] in ("上", "下") else NG
    q2 = OK if OK in (sr, k43) else DK if nomat else YET if k43 == YET else NG
    q3 = both_ok(up, dow)
    q5 = OK if OK in (a("K36"), candle) else NG
    qs = [q1, q2, q3, q5, k53]
    o["K50_問1"] = q1
    o["K50"] = NG if NG in qs else YET if YET in qs else DK if any(q != OK for q in qs) else OK
    return o


def k08_feet(rows, opp):
    """決め 99 の向き(戻りの帯の表の K08_理由)で 上の同じ向き・K47_上の逆 を作り直す(つなぐ側と別の読み方: 字の位置で切る)。表に K08_理由 が無ければ何もしない。"""
    if not _has(GN.GB) or "K08_理由" not in pd.read_csv(TAB / f"{GN.GB}.csv.gz", comment="#", nrows=0).columns: return
    t = pd.read_csv(TAB / f"{GN.GB}.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "向き", "K08_理由"])
    for i, side, why in zip(t["id"], t["向き"], t["K08_理由"]):
        day = why.split("日足=", 1)[1].split("・4時間足=")[0]
        h4 = why.split("4時間足=", 1)[1].split("・1時間足=")[0]
        want, bad = ("上", "下") if side == "買い" else ("下", "上")
        up = "有" if any(v.startswith(bad) or f"(形{bad})" in v for v in (day, h4)) else "無"
        opp[i] = up
        x = rows[i]
        if x.get("K47_上の逆"): x["K47_上の逆"] = up
        if x.get("上の同じ向き"): x["上の同じ向き"] = "○" if day.startswith(want) or h4.startswith(want) else "×"


def build():
    rows, base, P, src = first_stage()
    k08_feet(rows, T_opp := {})
    fa = load("step_ck_facts_all")
    T = dict(atr=col("step_ea_axes", "atr_h1_pips"), gyaku=col("step_fs13_cols", "逆の型_main"), opp=col("step_k47_facts", "K47_上の逆"),
             flow=col("step_q1_flow", "場面の足の流れ"), shape=col("step_q1_flow", "場面の足の形"))
    T["opp"] = {**T["opp"], **T_opp}
    made = None
    for i, x in rows.items():
        o = second_stage(x, base, T)
        made = made or list(o)
        x.update(o)
    D = pd.DataFrame(list(rows.values())); D[[c for c in D.columns if c.startswith("K49_line2")]] = D[[c for c in D.columns if c.startswith("K49_line2")]].fillna(""); D = D.fillna(WAIT).replace({"K49_line2": {WAIT: ""}})
    rename_types(D)
    OUT.mkdir(exist_ok=True)
    D.to_csv(OUT / os.environ.get("BB_OUT", "bb_items.csv.gz"), index=False, compression={"method": "gzip", "mtime": 0})
    return D, P, src, made


def compare(D, P, path):
    O = pd.read_csv(path, comment="#", dtype=str, keep_default_na=False).set_index("id"); D = D.set_index("id")
    F32 = set(re.findall(r"\b(?:BL|R|X)\d{4}(?:_cf)?\b", (HERE / "FINAL32.md").read_text()))
    last = {b.replace("_cf", "") for b in F32}
    assert set(D.index) == set(O.index), (len(D), len(O))
    O = O.loc[D.index]
    items = [k for k in dict.fromkeys(r["項目"] for r in P if r["種類"] in ("答え", "値", "二段")) if re.fullmatch(r"K\d\d", k)]
    kinds = {"45項目": items, "ほかの列": [c for c in D.columns if c in O.columns and c not in items and c != "形"]}
    print("項目数", len(items), "相手に無い項目", [k for k in items if k not in O.columns], "自分に無い", [k for k in items if k not in D.columns])
    main = O.index.to_series().map(lambda i: i.replace("_cf", "") not in last)
    for name, ks in kinds.items():
        res = []
        for k in ks:
            d = (D[k] != O[k]) & main
            n32 = int(((D[k] != O[k]) & ~main).sum())
            if d.any() or n32:
                res.append(k)
                print(name, k, "違い", int(d.sum()), "最後の20", n32, dict(collections.Counter(zip(D[k][d], O[k][d])).most_common(4)), list(d[d].index[:3]))
        print(name, "違いのある列", len(res), "/", len(ks))


if __name__ == "__main__":
    D, P, src, made = build()
    compare(D, P, sys.argv[1] if len(sys.argv) > 1 else SC / "repocopy/research_pdca/v7_scenes/tables/step_ck_items3.csv.gz")
