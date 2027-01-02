"""実験。観測専用 / 売買未使用。手順WD18: 理由の言葉の表 v9 = v8 + step_q2_text の直し(問2・K22・K17)+ K23 の作り直し(step_sl_k23 の答えと数。決め 91)。
K23 の文は v8 と同じ部品(step_wd6_new の k23)。先に、前の表(step_tr5_k23)から同じ部品で作ると v8 の K23 の文と全行同じになる事を確かめる(違えば止まる)。
K23 の事実(答え・場面の線の値段と 4 条件・役割の帯)が同じ行は v8 の文のまま。v8 は書き替えない。勝ち負けは読まない。
python3 -B code/step_wd18_v9.py"""
import gzip, importlib.util, re, sys, types
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
sys.path.insert(0, str(H / "code"))
import pandas as pd


def L(n):
    s = importlib.util.spec_from_file_location(n, H / "code" / f"{n}.py"); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m


W, N = L("step_wd_words"), L("step_wd6_new"); F = W.F; N.register(F, W)
rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)
FACT = ["K23", "場面の線_値段", *(f"場面の線_条件{k}" for k in "1234"), "場面の線_条件数", "K23_役割の帯_全部"]


def k23(r):
    i = r["id"]; c = types.SimpleNamespace(i=i, X={"new": {"K23": {i: r}}}, a=lambda k: r["K23"])
    s = F["K23"](c)[0]
    return None if s == N.CANT else W.jst_mark(W.plain(re.sub(r"\s+", " ", s).strip()))


def slope(r):
    """入る根拠の線が斜めの行。水平の場面の線は無いので、役割が変わった帯だけで決める(決め 91)。"""
    a = r["K23"]; head = "入る理由の線が斜めの線なので、水平の線の条件は当てない。"
    if not r["役割の帯_下"]: return f"{head}役割が変わった帯も無い→{a}"
    lo, hi = float(r["役割の帯_下"]), float(r["役割の帯_上"]); n = r["役割の帯_条件数"]
    lack = "・".join(x for k, x in enumerate(("上位足", "3回", "節目", "割れ"), 1) if r[f"役割の帯_条件{k}"] != "○")
    far = "" if r["役割の帯_近い"] == "○" else "で遠く数えない"
    head = "理由の線は斜めなので役割の帯で見る。"
    s = f"{head}帯{lo:.3f}〜{hi:.3f}は4条件中{n}" + (f"(欠け:{lack})" if lack else "") + f"{far}→{a}"
    return s if len(s) <= W.LIMIT else f"{head}帯{lo:.3f}〜{hi:.3f}は4条件中{n}{far}→{a}"


def main():
    v8 = rd("step_wd_words_v8"); I = rd("step_ck_items3").set_index("id")
    old = {r["id"]: r for r in rd("step_tr5_k23").to_dict("records")}; new = {r["id"]: r for r in rd("step_sl_k23").to_dict("records")}
    col = v8.set_index(["id", "項目"])
    bad = [i for i, r in old.items() if k23(r) != col.at[(i, "K23"), "理由_言葉"]]
    print("同じ部品で v8 の K23 の文を作り直して違う行", len(bad)); assert not bad, bad[:5]
    K = {}
    for i, r in old.items():
        n = new[i]
        if all(r[c] == n[c] for c in FACT): continue
        t = slope(n) if n["形"] == "e2" and n["場面の線の種類"] == "斜め" else k23(n)
        assert t, (i, n["K23_理由"]); K[i] = (n["K23"], t)
    out = v8.copy(); pos = {(i, k): p for p, (i, k) in enumerate(zip(v8["id"], v8["項目"]))}; done, add = {}, []

    def put(i, k, a, t):
        if (i, k) in pos:
            p = pos[i, k]
            if (out.at[p, "答え"], out.at[p, "理由_言葉"]) == (a, t): return
            out.at[p, "答え"], out.at[p, "理由_言葉"] = a, t
        elif t == I.at[i, f"{k}_理由"]: return
        else: add.append(dict(id=i, 項目=k, 答え=a, 理由_言葉=t))
        done.setdefault(k, set()).add(i)
    for i, (a, t) in K.items(): put(i, "K23", a, t)
    for r in rd("step_q2_text").itertuples():
        assert r.答え == I.at[r.id, r.項目], ("q2 の答えが今の表と違う", r.id, r.項目)
        put(r.id, r.項目, r.答え, r.理由)
    out = pd.concat([out, pd.DataFrame(add)], ignore_index=True)
    head = "# 実験。観測専用 / 売買未使用。手順WD18(v9)。v8 に step_q2_text(問2・K22・K17)と step_sl_k23(決め91)の K23 の文を入れた。勝ち負けは無い。作り方 code/step_wd18_v9.py\n"
    (TAB / "step_wd_words_v9.csv.gz").write_bytes(gzip.compress((head + out.to_csv(index=False)).encode(), mtime=0))
    a = v8.set_index(["id", "項目"]); b = rd("step_wd_words_v9").set_index(["id", "項目"])
    diff = set(a.index[(a != b.loc[a.index]).any(axis=1)]) | set(b.index.difference(a.index)); want = {(i, k) for k, v in done.items() for i in v}
    print("行", len(b), "v8 と違う行", len(diff), "直しの行", len(want), "直し以外", len(diff - want), "消えた行", len(a.index.difference(b.index)), {k: len(v) for k, v in done.items()})
    assert diff == want
    k = done.get("K23", set()); ch = sum(a.at[(i, "K23"), "答え"] != K[i][0] for i in k)
    print("K23: 答えが替わる", ch, "答えは同じで数・値段の文が替わる", len(k) - ch, "直した行の字数の最大", {x: max(len(b.at[(i, x), "理由_言葉"]) for i in v) for x, v in done.items()})
    for i in ["R0072", "X0078"] + [i for i in sorted(k) if new[i]["場面の線の種類"] == "斜め" and new[i]["役割の帯_下"]][:2]:
        print(i, b.at[(i, "K23"), "理由_言葉"])


if __name__ == "__main__": main()
