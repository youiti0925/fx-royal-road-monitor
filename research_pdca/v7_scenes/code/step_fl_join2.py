"""手順FL: つなぐ表の「別の人の計算」。step_ck_build・step_ck_stage2・step_ck_join3 は読み込まない。
1段目は tables/step_ck_plan3.csv の 項目・形・元の表・列・絞り(と種類)だけで引く。二段は RULES_STAGE2_BY_DESIGNER.md から。K33・K34・K38・K39 は step_fs6_cols。
値: 材料待ち = 表か列か行がまだ無い。未決 = 文から 1 つに決まらない。勝ち負けは読まない。
使い方: python3 -B step_fl_join2.py            -> tables/step_fl_items.csv.gz
        python3 -B step_fl_join2.py --compare  -> tables/step_ck_items3.csv.gz との違い
"""
import csv, io, os, sys, collections
import pandas as pd

T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tables")
WAIT, UND, DK = "材料待ち", "未決", "分からない"
_c = {}
# 項目 -> (表, 列)。表と列がある時だけ差し替える。列の名前が違っていたらここを直す
SWAP = {"K42": ("step_fr5_brk", "K42"), "K27": ("step_fr5_brk", "K27")}
DROP = ("支え抵抗_三角の線も数える",)      # 比べる列。要らない(手順 FS5)


def load(n):
    if n not in _c:
        _c[n] = None
        for s in (".csv.gz", ".csv"):
            p = f"{T}/{n}{s}"
            if os.path.exists(p):
                _c[n] = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
                break
        add = f"{T}/step_dw6_add4__{n}.csv"                      # 増えた 4 行の分(表ごとの追い足し)
        if _c[n] is not None and os.path.exists(add):
            y = pd.read_csv(add, comment="#", dtype=str, keep_default_na=False)
            _c[n] = pd.concat([_c[n], y[~y.id.isin(_c[n].id)]], ignore_index=True).fillna("")
    return _c[n]


def plan():
    L = [l for l in open(f"{T}/step_ck_plan3.csv", encoding="utf-8") if not l.startswith("#")]
    keys = ("項目", "種類", "形", "元の表", "列", "絞り")
    return [{k: r[k] for k in keys} for r in csv.DictReader(io.StringIO("".join(L)))]


def lookup(tables, col, cond):
    """id -> 値。表を + でつないだ時は先の表が先。"""
    out = {}
    for n in tables.split("+"):
        x = load(n)
        if x is None or col not in x.columns:
            continue
        if cond:
            k, v = cond.split("=", 1)
            if k != "形" and k in x.columns:
                x = x[x[k] == v]
        for i, v in zip(x.id, x[col]):
            out.setdefault(i, v)
    return out


def first_stage():
    P = plan()
    alias = {r["項目"]: r["元の表"] for r in P if r["種類"] == "別名"}
    base_name = next(r["元の表"] for r in P if r["種類"] == "土台")
    M = load(base_name)
    rows = {i: {"id": i, "形": f} for i, f in zip(M.id, M["形"])}
    base = M.set_index("id").to_dict("index")
    items = []
    for r in P:
        if r["種類"] not in ("答え", "値"):
            continue
        item, f = r["項目"], r["形"]
        t, col = r["元の表"].replace("step_fs3_cols", "step_fs6_cols").replace("step_fs4_cols", "step_fs6_cols"), r["列"]
        t = base_name if t == "@土台" else alias.get(t, t)
        if item == "軸_型の近さ":                      # 軸B の近さは見る型の値段で測り直した列(手順 FS5)
            t, col = "step_fs6_cols", "軸_型の近さ"
        if item in SWAP and load(SWAP[item][0]) is not None and SWAP[item][1] in load(SWAP[item][0]).columns:
            t, col = SWAP[item]                        # 抜けた足が遅い行の直し(BI)。表が出たら差し替わる
        look = lookup(t, col, r["絞り"])
        if item not in items:
            items.append(item)
        for i, x in rows.items():
            if x["形"] == f:
                x[item] = look.get(i, WAIT)
    return rows, base, items


def agree(v, yes="○", no="×"):
    if v == WAIT:
        return WAIT
    return "○" if v == yes else "×" if v == no else "分からない"


def f(v):
    try: return float(v)
    except ValueError: return None


def two_ok(v1, v2):
    """どちらかが × なら ×、両方 ○ なら ○、ほかは 分からない。"""
    return "×" if "×" in (v1, v2) else "○" if v1 == v2 == "○" else WAIT if WAIT in (v1, v2) else DK


def second_stage(x, base, fa2, fk):
    """決まりは RULES_STAGE2_BY_DESIGNER.md。"""
    i = x["id"]
    a = lambda k: x.get(k, WAIT)          # 1段目で表の指定どおりに引いた値
    o = {}
    A = f(a("軸_ATRpips")); near = lambda k: (d := f(a(k))) is not None and A is not None and d <= A + 1e-9
    o["ax_fib"] = "○" if a("K31") == "○" and near("軸_戻り距離pips") else "×"
    o["ax_pat_m162"] = "○" if a("K33") == "○" and a("軸_型の近さ") == "○" else "×"
    o["ax_flip"] = "○" if a("K36") == "○" and near("軸_役割の線距離pips") else "×"
    n = [o["ax_fib"], o["ax_pat_m162"], o["ax_flip"]].count("○")
    o["axis_n"] = str(n); o["K29"] = "○" if n == 3 else "×"; o["K30"] = "○" if n >= 2 else "×"
    o["item_n"] = str([a("K31"), a("K33"), a("K36")].count("○"))
    reach = fa2.get(i, {}).get("K09_main_届いた物", WAIT)
    o["届いた線"] = WAIT if reach == WAIT else "○" if "の線" in reach else "×"
    gy = load("step_fb7_gyaku").set_index("id").K33_逆向きの型の抜け
    o["逆の型"] = gy.get(i, WAIT)
    nb = (WAIT if a("線を終値で抜けた") == WAIT else "×" if a("線を終値で抜けた") == "○" else DK)
    o["線なしの答え"] = WAIT if o["届いた線"] == WAIT else "" if o["届いた線"] == "○" else nb
    sr = "○" if "○" in (o["届いた線"], a("K36")) else WAIT if WAIT in (o["届いた線"], a("K36")) else nb
    # 8 項目
    k08, same = a("K08"), a("上の同じ向き")
    r = fk.get(i, {}); opp = r.get("K47_上の逆", WAIT)
    if k08 == "×":
        up = "×" if opp == "有" else DK if opp == "無" else WAIT
    else:
        up = WAIT if WAIT in (k08, same) else "○" if k08 == same == "○" else DK
    dow = agree(a("ダウ"))
    pro = "○" in (a("K33"), a("型の抜け")); con = o["逆の型"] == "○"
    kata = "○" if pro and not con else "×" if con and not pro else DK
    pro = "○" in (a("K40"), a("K42")); con = a("逆向きの足") not in ("無し", "分からない", "", WAIT)
    candle = WAIT if WAIT in (a("K40"), a("K42"), a("逆向きの足")) else "○" if pro and not con else "×" if con and not pro else DK
    k45 = a("K45"); ind = k45 if k45 in ("○", "×", WAIT) else DK
    m, y = f(r.get("K01_逆の数", "")), f(r.get("K01_味方の数", ""))
    fund = WAIT if m is None or y is None else "○" if y > m else "×" if m > y else DK
    k53, two = a("K53"), base[i]["2倍以上"]
    loss = WAIT if k53 == WAIT else "○" if k53 == "○" and two == "○" else "×"
    o["損切りの位置"] = loss
    eight = [up, dow, sr, kata, candle, ind, fund, loss]
    for k, v in zip(["K47_上の足の向き", "K47_ダウの形", "K47_支え・抵抗", "K47_型", "K47_ローソク足", "K47_指標",
                     "K47_ファンダ", "K47_損切りの位置"], eight):
        o[k] = v
    o["K47"] = WAIT if WAIT in eight else "○"
    o["K47_賛成の数"], o["K47_反対の数"], o["K47_分からない数"] = (WAIT if WAIT in eight else str(eight.count(v)) for v in ("○", "×", DK))
    o["K48_反対が0"] = WAIT if WAIT in eight else "○" if "×" not in eight else "×"
    o["K48"] = "×" if "×" in eight else WAIT if WAIT in eight else DK if DK in eight else "○"
    # K49: 5 軸
    osc = a("オシレーター"); osc = osc if osc in ("○", "×", WAIT) else DK
    five = [two_ok(dow, up), "○", agree(a("平均線")), osc, candle]
    def k49(v):                           # 後から ○ になり得るのは 材料が無い・まだ決まらない 軸だけ。「どちらでもない」は足さない
        yes = v.count("○"); rest = sum(e == WAIT or "まだ" in e for e in v)
        return "○" if yes >= 3 else "×" if yes + rest < 3 else DK
    osc_raw = a("オシレーター"); five[3] = osc_raw
    o["K49"] = k49(five)
    o["K49_ダウ場面だけ"] = a("ダウ")
    o["K49_line2"] = k49([five[0], o["届いた線"]] + five[2:])
    # K50
    k43 = a("K43")
    q2 = "○" if "○" in (sr, k43) else DK if a("戻りの先") == "×" else "まだ" if k43 == "まだ" else WAIT if WAIT in (sr, k43, a("戻りの先")) else "×"
    q3 = two_ok(up, a("K15"))
    q5 = "○" if "○" in (a("K36"), candle) else WAIT if WAIT in (a("K36"), candle) else "×"
    qs = [a("問1"), q2, q3, q5, k53]
    o["K50"] = "×" if "×" in qs else WAIT if WAIT in qs else "まだ" if "まだ" in qs else DK if any(q != "○" for q in qs) else "○"
    return o


def build():
    rows, base, items = first_stage()
    fa2 = load("step_fa2_cols").set_index("id").to_dict("index")
    fk = load("step_k47_facts").set_index("id").to_dict("index")
    two_items = [r["項目"] for r in plan() if r["種類"] == "二段" and r["形"] == "e2" and r["項目"] not in DROP]
    for i, x in rows.items():
        o = second_stage(x, base, fa2, fk)
        miss = [k for k in two_items if k not in o]
        assert not miss, miss
        x.update({k: o[k] for k in two_items + ["K49_line2"]})
    cols = ["id", "形"] + items + [k for k in two_items if k not in items]
    D = pd.DataFrame([rows[i] for i in rows])[cols].fillna(WAIT)
    D.to_csv(f"{T}/step_fl_items.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    P = plan()
    kind = {r["項目"]: r["種類"] for r in P if r["種類"] in ("答え", "値", "二段")}
    print("行", len(D), "項目", len(cols) - 2, "差し替え", {k: load(v[0]) is not None and v[1] in load(v[0]).columns for k, v in SWAP.items()})
    for s in ("答え", "値", "二段"):
        ks = [k for k in cols[2:] if kind[k] == s]
        w = {k: int((D[k] == WAIT).sum()) for k in ks}
        u = {k: int((D[k] == UND).sum()) for k in ks}
        print(s, len(ks), "材料待ちセル", sum(w.values()), "未決セル", sum(u.values()))
        print("  待ち全行:", [k for k in ks if w[k] == len(D)])
        print("  待ち一部:", {k: v for k, v in w.items() if 0 < v < len(D)})
        print("  未決:", {k: v for k, v in u.items() if v})


def compare():
    other = load("step_ck_items3")
    if other is None:
        print("step_ck_items3 はまだ無い(照らせない)")
        return
    D = load("step_fl_items").set_index("id")
    O = other.set_index("id")
    both = D.index.intersection(O.index)
    print("行 自分", len(D), "相手", len(O), "両方", len(both))
    print("相手に無い項目", [c for c in D.columns if c not in O.columns])
    base = load("step_dw7_main").set_index("id")
    F = load("step_ck_facts_all").set_index("id")
    mats = [c for c in ("K08", "K09", "K31", "K33", "K36", "K41", "K53", "逆向きの足") if c in D.columns]
    for c in D.columns:
        if c == "形" or c not in O.columns:
            continue
        a, b = D.loc[both, c], O.loc[both, c]
        d = both[(a != b).values]
        if len(d) == 0:
            continue
        print(c, "違い", len(d), dict(collections.Counter(zip(a[d], b[d])).most_common(4)))
        for i in list(d)[:5]:
            m = {k: (D.at[i, k], O.at[i, k] if k in O.columns else "-") for k in mats}
            f = F.loc[i].to_dict() if i in F.index else {}
            print("  ", i, "自分/相手", (D.at[i, c], O.at[i, c]), m, {k: v for k, v in f.items() if v and k != "形"},
                  "2倍以上", base.at[i, "2倍以上"])


if __name__ == "__main__":
    compare() if "--compare" in sys.argv else build()
