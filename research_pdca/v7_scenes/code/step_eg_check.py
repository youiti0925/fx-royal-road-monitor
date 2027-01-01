"""実験。観測専用 / READY通知不可 / 売買未使用。手順EG: 前に絵で決まった答え(tables/step_eg_known.csv)に、ある表が戻っていないかを照らす。勝ち負けは読まない。
python -B step_eg_check.py plan            今の主の列(tables/step_ck_plan3.csv の 元の表:列)に照らす
python -B step_eg_check.py <表の道>        つないだ表(列 id・K..。あれば 損切り・利確・組_合わせ)に照らす
出る物: 違う行を1つずつ(id・項目・正しい答え・表の値・決まりが後で変わったか)と、項目ごとの数。表に無い項目・行は「照らせない」に数える。
正しい答えの書き方: ○ × まだ / ○でない / =値段 / ≠値段 / 重ならない:相手のid(組_合わせ が両方「主」でない)。"""
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"
_R = {}


def rd(p):
    p = Path(p)
    if not p.exists():
        p = next((q for q in (TAB / p, TAB / f"{p}.csv.gz", TAB / f"{p}.csv") if q.exists()), None)
    if p is None: return None
    if p not in _R: _R[p] = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
    return _R[p]


def main_table():
    return rd("step_dw5_main").set_index("id")


def from_plan(i, item, form):
    """今の主の列の値。-> (値 か None, 列の名前)。設定の表に無い形・表が無い時は None。"""
    if item in ("利確", "損切り", "組"):
        col = "組_合わせ" if item == "組" else item
        M = main_table()
        return (M.at[i, col] if i in M.index else None), f"step_dw5_main:{col}"
    P = rd("step_ck_plan3")
    q = P[(P.項目 == item) & (P.形 == form) & (P.種類.isin(["答え", "値"]))]
    if q.empty: return None, "設定の表に無い"
    p = q.iloc[0]; name, col = p["元の表"], p["列"]; label = f"{name}:{col}"

    def get(tables, column, cond="", fix=""):
        for n in tables.split("+"):
            t = rd(n)
            if t is None or column not in t: continue
            if cond:
                c, v = cond.split("="); t = t[t[c] == v]
            key = i[:-len(fix.lstrip("+"))] if fix and i.endswith(fix.lstrip("+")) else i
            x = t[t.id == key]
            if len(x): return x.iloc[0][column]
        return None

    v = get(name, col, p["絞り"], p["鍵の直し"])
    if v is not None and p["上書きの表"]:
        b = get(p["上書きの表"], p["上書きの列"]); label += f"(+{p['上書きの表']}:{p['上書きの列']})"
        for rule in p["上書きの規則"].split(";"):
            if not rule: continue
            a, moves = rule.split(">"); moves = dict(x.split("=") for x in moves.split("|"))
            if v == a and b in moves: v = moves[b]; break
    return v, label


def differs(expect, got, other=None):
    if expect.startswith("="): return abs(float(got) - float(expect[1:])) > 5e-4
    if expect.startswith("≠"): return abs(float(got) - float(expect[1:])) <= 5e-4
    if expect == "○でない": return got == "○"
    if expect.startswith("重ならない:"): return got == "主" and other == "主"
    return got != expect


def check(arg):
    """-> (違う行の list, 照らせない list, 照らした数)"""
    K = rd("step_eg_known"); M = main_table(); T = None
    if arg != "plan":
        T = rd(arg); assert T is not None, f"表が無い {arg}"; T = T.set_index("id")
    bad, skip, n = [], [], 0
    for r in K.to_dict("records"):
        i, item, exp = r["id"], r["項目"], r["正しい答え"]
        if i not in M.index: skip.append((i, item, "今の数える表に無い")); continue
        other = None
        if arg == "plan":
            got, label = from_plan(i, item, M.at[i, "形"])
            if exp.startswith("重ならない:"): other = from_plan(exp.split(":")[1], item, "")[0]
        else:
            col = "組_合わせ" if item == "組" else item
            got = T.at[i, col] if col in T.columns and i in T.index else None; label = col
            if exp.startswith("重ならない:"):
                j = exp.split(":")[1]; other = T.at[j, col] if col in T.columns and j in T.index else None
        if got is None or got == "": skip.append((i, item, f"値が無い({label})")); continue
        n += 1
        if differs(exp, got, other): bad.append(dict(id=i, 項目=item, 正しい答え=exp, 表の値=got, 列=label, 決まりが後で変わった=r["決まりが後で変わったか"], 節=r["節か記録の名前"], なぜ=r["なぜ"]))
    return bad, skip, n


if __name__ == "__main__":
    bad, skip, n = check(sys.argv[1])
    for b in bad: print(" | ".join(f"{b[k]}" for k in ("id", "項目", "正しい答え", "表の値", "決まりが後で変わった", "節")))
    print("照らした", n, "違う", len(bad), "照らせない", len(skip))
    print("違いの項目ごと", dict(Counter(b["項目"] for b in bad)))
    print("照らせない理由", dict(Counter(s[2].split("(")[0] for s in skip)))
