"""実験。観測専用 / READY通知不可 / 売買未使用。手順CK 3回目: 設定の表 tables/step_ck_plan3.csv だけを見てつなぐ。勝ち負けは読まない。
python -B step_ck_join3.py            点検だけ(問題を全部並べる。何も書かない)
python -B step_ck_join3.py --join     問題が0の時だけ step_ck_items3.csv.gz と step_ck_diff3.csv を書く
python -B step_ck_join3.py --selftest 理由・内訳が ○× と別の元だと止まる事などを、仮の小さい表で確かめる
表の名前・列の名前はこのプログラムに書かない(設定の表の列の見出しと id だけを知っている)。"""
import gzip
import sys
import tempfile
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
TAB = Path(__file__).resolve().parents[1] / "tables"
PLAN = "step_ck_plan3.csv"


def load(tab, name):
    p = next((q for q in (tab / f"{name}.csv.gz", tab / f"{name}.csv") if q.exists()), None)
    return None if p is None else pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)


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


def build(tab):
    P = pd.read_csv(tab / PLAN, comment="#", dtype=str, keep_default_na=False).to_dict("records")
    bad, cache, ids = [], {}, {}
    for p in (x for x in P if x["種類"] == "行"):
        t = pick(tab, p, [], bad, "元", cache)
        if t is not None: ids[p["形"]] = list(t.index)
    got, moved = {}, {}
    for p in (x for x in P if x["種類"] != "行"):
        k, shape = p["項目"], p["形"]
        if shape not in ids: continue
        need = ids[shape]
        if "?" in p["列"]: bad.append(f"{k}/{shape}: 列が未定({p['元の表']})"); continue
        t = pick(tab, p, need, bad, "元", cache)
        if t is None: continue
        if p["列"] not in t: bad.append(f"{k}/{shape}: 列が無い {p['元の表']}:{p['列']}"); continue
        v = t.loc[need, p["列"]].tolist()
        if p["上書きの表"]:
            u = pick(tab, p, need, bad, "上書き", cache)
            if u is None: continue
            R = rules_of(p["上書きの規則"]); v = [R.get(a, {}).get(b, a) for a, b in zip(v, u.loc[need, p["上書きの列"]])]
        if p["種類"] == "答え":
            allow = set(p["許す言葉"].split("|")); other = sorted({a for a in v if a not in allow})
            if other: bad.append(f"{k}/{shape}: 許していない言葉 {other} {sum(a not in allow for a in v)}行")
        got.setdefault(k, {}).update(zip(need, v))
        moved[k, shape] = "|".join((p["元の表"], p["列"], p["上書きの表"], p["上書きの列"], p["上書きの規則"]))
        # 理由・内訳は、○× と同じ元から来ている事を確かめる: 同じ表の列か、答えの列が付いた表(行ごとに一致)
        for what in ("理由", "内訳"):
            name = p[what + "の表"]
            if not name: continue
            s = t if name == p["元の表"] else None
            if s is None:
                if "?" in name: bad.append(f"{k}/{shape} {what}: 表が未定"); continue
                s = load(tab, name)
                if s is None: bad.append(f"{k}/{shape} {what}: 表が無い {name}"); continue
                if "item" in s: s = s[s["item"] == k]
                s = s.set_index("id", drop=False); ans = p[what + "の答えの列"]
                if ans not in s: bad.append(f"{k}/{shape} {what}: 答えの列が無い({name}) ので同じ元か確かめられない"); continue
                d = [i for i, a in zip(need, v) if i not in s.index or s.at[i, ans] != a]
                if d: bad.append(f"{k}/{shape} {what}: ○× と違う元 {name} {len(d)}行 {d[:3]}"); continue
            col = p[what + "の列"]
            if col and col not in s: bad.append(f"{k}/{shape} {what}: 列が無い {name}:{col}"); continue
            if col: got.setdefault(f"{k}_{what}", {}).update(zip(need, s.loc[need, col]))
    return P, ids, got, moved, bad


def diff(tab, P, ids, got):
    """前の回との違いを項目ごとに「元を替えた」「それ以外」に分ける。"""
    out = []
    for p in (x for x in P if x["種類"] == "答え" and x["前の回の列"] and x["項目"] in got and x["形"] in ids):
        tname, col = p["前の回の列"].split(":"); old = load(tab, tname).set_index("id")
        now = "|".join((p["元の表"], p["列"], p["上書きの表"], p["上書きの列"], p["上書きの規則"])); changed_src = now != p["前の回の元"]
        d = [i for i in ids[p["形"]] if i in old.index and old.at[i, col] != got[p["項目"]][i]]
        out.append(dict(項目=p["項目"], 形=p["形"], 元を替えた=len(d) if changed_src else 0, それ以外=0 if changed_src else len(d), 新しい行=sum(i not in old.index for i in ids[p["形"]]), 例=" ".join(d[:3])))
    return pd.DataFrame(out)


def run(tab, join):
    P, ids, got, moved, bad = build(tab)
    D = diff(tab, P, ids, got)
    if len(D) and D["それ以外"].sum(): bad.append(f"元を替えていないのに変わった行 {int(D['それ以外'].sum())}: " + str(D[D['それ以外'] > 0][["項目", "形", "それ以外", "例"]].values.tolist()[:5]))
    if not join or bad: return bad
    rows = [dict(id=i, 形=s) for s in ("e2", "c", "c_cf") for i in ids.get(s, [])]
    for r in rows: r.update({k: v.get(r["id"], "") for k, v in got.items()})
    X = pd.DataFrame(rows); assert X.id.is_unique
    head = "# 実験。観測専用 / 売買未使用。手順CK 3回目。作り方 code/step_ck_join3.py と tables/step_ck_plan3.csv。勝ち負けは読んでいない。\n"
    (tab / "step_ck_items3.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    D.to_csv(tab / "step_ck_diff3.csv", index=False)
    print("書いた行", len(X))
    return bad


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
        W("why", dict(id=["1", "2"], ans=["○", "○"], t=["p", "q"])); assert any("違う元" in b for b in go()), "理由が別の元なのに止まらない"
        assert any("違う元" in b for b in go(理由の表="", 内訳の表="why", 内訳の列="t", 内訳の答えの列="ans")), "内訳が別の元なのに止まらない"
        assert any("表が無い" in b for b in go(元の表="nai")) and any("許していない" in b for b in go(理由の表="", 許す言葉="×"))
        W("a", dict(id=["1"], x=["○"])); W("a2", dict(id=["1", "2"], x=["○", "○"]))
        assert any("行が足りない" in b for b in go(元の表="a+a2")) or any("重なる" in b for b in go(元の表="a+a2"))
        W("a", dict(id=["1", "2"], x=["○", "○"])); assert any("元を替えていない" in b for b in go(理由の表="", 上書きの表="", 上書きの列="", 上書きの規則="")), "それ以外の違いで止まらない"
    print("selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    else:
        bad = run(TAB, "--join" in sys.argv)
        print("問題", len(bad)); print("\n".join(bad))
        sys.exit(1 if bad else 0)
