"""今の一覧(小さい波 遠い線・近い線、大きい波 版1・版2)の1件ごとに、判断の足で5つの根拠・6項目の確認・8枚目の型の高さの利確。
成績は計算しない。判断の足より後の足は読まない。
    python lists.py <head_rows.py が作った head_small.pkl / head_big.pkl のフォルダ>
入りの行は、HEAD の small_wave・big_wave のコードで作り直した物(round55 と同じ数: 321 / 200 / 12 / 9)。"""
import io
import pickle
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

import five as F

TABLES = F.HERE / "tables"
TABLES.mkdir(exist_ok=True)
WAVE = dict(S1="H1", S6="H1", S4="H1", S2="M30", P15="M15", S3="M15", P05="M5")
ENTRY = dict(S1="M5", S6="M15", S4="M1", S2="M5", P15="M5", S3="M1", P05="M1")
NAMES = ("ダウ", "線", "移動平均", "オシレーター", "値動き")
CHECKS = ("1目線が明確", "2線が引ける", "3上位と下位が一致", "4移動平均が支持", "5レジサポ転換かピンバー等", "6損切りがある")


def entries(folder):
    small = pickle.loads((folder / "head_small.pkl").read_bytes())
    big = pickle.loads((folder / "head_big.pkl").read_bytes())
    out = []
    for key, name in (("far", "小さい波 遠い線"), ("near", "小さい波 近い線")):
        for r in small[key].to_dict("records"):
            out.append(dict(list=name, tf=r["bar_tf"], htf=WAVE[r["ladder"]], side=r["side"], form=r["form"], etype=r["etype"],
                            time=pd.Timestamp(r["time"]), low_i=int(r["low_i"]), entry=r["entry"], stop=r["stop"],
                            neck=r["level"], goal=r["goal"], bottom=r["bottom"]))
    for key, name in (("ver1", "大きい波 版1"), ("ver2", "大きい波 版2")):
        for r in big[key].to_dict("records"):
            out.append(dict(list=name, tf="M5", htf="H4", side=r["side"], form=r["kind"], etype="",
                            time=pd.Timestamp(r["time"]), low_i=int(r["low_i"]), entry=r["entry"], stop=r["stop"],
                            neck=r["neck"], goal=r["g1"], bottom=r["bottom"]))
    # 53回目の作り(HEAD の data/pool.csv)
    text = subprocess.run(["git", "-C", str(F.REPO), "show", "HEAD:research_pdca/small_wave/data/pool.csv"], capture_output=True, check=True).stdout
    for r in pd.read_csv(io.BytesIO(text), encoding="utf-8-sig").to_dict("records"):
        out.append(dict(list="(古い)pool.csv " + ("遠い線" if r["target"] == "far" else "近い線"), tf=ENTRY[r["ladder"]], htf=WAVE[r["ladder"]],
                        side=r["side"], form=r["form"], etype=r["etype"], time=pd.Timestamp(r["time"]), low_i=int(r["low_i"]),
                        entry=r["entry"], stop=r["stop"], neck=r["level"], goal=r["goal"], bottom=str(r.get("bottom", r["low_i"]))))
    return out


def evaluate(book, e, change=None, point="low", tf=None, htf=None):
    """1件の根拠。point: low = 押しの一番深い足、w = 直近 w 本の一番の端。tf を変えると、その足で読み直す。"""
    P = dict(F.BASE, **(change or {}))
    s = 1 if e["side"] == "long" else -1
    T = np.datetime64(e["time"])
    own = tf is None or tf == e["tf"]
    D = book.side(e["tf"] if own else tf, s, P)
    i = int(np.searchsorted(D.end, T, side="right")) - 1
    if own:
        assert D.end[i] == T and abs(s * D.c[i] - e["entry"]) < 1e-3, (e["list"], e["time"], e["entry"], s * D.c[i])
        p = e["low_i"]
    else:                               # 別の足: 元の端の足を含む足
        base = book.side(e["tf"], s, P)
        p = max(int(np.searchsorted(D.t, base.t[e["low_i"]], side="right")) - 1, 0)
    p = min(p, i)
    if point == "w":
        p = i - P["w"] + 1 + int(np.argmin(D.l[i - P["w"] + 1:i + 1]))
    g = F.grounds(D, p, i, P)
    htf = htf or e["htf"]
    g1 = book.state(htf, T) == s
    low_same = int(book.dow(tf or e["tf"])[0][i]) == s
    five = [g1, g["g2_flip"], g["g3_ma"], g["g4_osc"], g["g5_pa"]]
    check = [g1, g["c2_line"], g1 and low_same, g["c4_ma"], g["g2_flip"] or g["g5_pa"], s * e["stop"] < s * e["entry"]]
    entry, stop = s * e["entry"], s * e["stop"]
    base = book.side(e["tf"], s, P)
    neck, bottom = s * e["neck"], base.l[e["low_i"]]
    pattern = neck + (neck - bottom)
    risk = entry - stop
    return dict(根拠の数=sum(five), **{n: int(v) for n, v in zip(NAMES, five)}, **{n: int(v) for n, v in zip(CHECKS, check)},
                落ちた項目=" / ".join(n for n, v in zip(CHECKS, check) if not v), 型の高さの利確=round(s * pattern, 3),
                比_型の高さ=round((pattern - entry) / risk, 2) if risk > 0 else np.nan,
                比_今の利確=round((s * e["goal"] - entry) / risk, 2) if risk > 0 else np.nan)


def summarise(x, nd, nw, **meta):
    rows = []
    for name, d in x.groupby("list", sort=False):
        def add(label, m):
            sub = d[m]
            op = len(sub.drop_duplicates(["side", "bottom"]))
            rows.append(dict(**meta, 一覧=name, 条件=label, 入り=len(sub), 別々の機会=op, 入り_一日=round(len(sub) / nd, 3),
                             入り_週=round(len(sub) / nw, 2), 機会_一日=round(op / nd, 3), 機会_週=round(op / nw, 2)))
        every = np.ones(len(d), bool)
        add("全部", every)
        for n in (5, 4, 3, 2, 1, 0):
            add(f"根拠ちょうど{n}", d.根拠の数 == n)
        add("根拠4つ以上", d.根拠の数 >= 4)
        add("根拠3つ以上", d.根拠の数 >= 3)
        for n in NAMES:
            add(f"根拠 {n} がある", d[n] == 1)
        for n in CHECKS:
            add(f"確認で落ちる {n}", d[n] == 0)
        add("確認6項目ぜんぶ通る", d[list(CHECKS)].sum(axis=1) == 6)
        add("今の利確で2倍以上", d.比_今の利確 >= 2)
        add("型の高さで2倍以上", d.比_型の高さ >= 2)
        add("型の高さで2倍以上(三尊の行だけ)", (d.比_型の高さ >= 2) & d.form.isin(["HS", "hs"]))
        add("三尊の行", d.form.isin(["HS", "hs"]))
        add("型の高さで2倍以上 かつ 根拠3つ以上", (d.比_型の高さ >= 2) & (d.根拠の数 >= 3))
        add("型の高さで2倍以上 かつ 根拠4つ以上", (d.比_型の高さ >= 2) & (d.根拠の数 >= 4))
    return rows


def main(folder):
    m1 = F.load_m1()
    book = F.Book(m1)
    nd, nw = F.calendar(m1)
    es = entries(folder)
    base = pd.DataFrame([dict(e, **evaluate(book, e)) for e in es])
    picks = []
    for f, col in (("picks_small.csv", "decision_utc"), ("picks_big.csv", "time")):
        q = pd.read_csv(F.REPO / "research_pdca/triple2_draft/round55" / f, encoding="utf-8-sig")
        picks += list(zip(pd.to_datetime(q[col]), q.side, q.entry.round(3)))
    base["picks"] = [int((r.time, r.side, round(r.entry, 3)) in set(picks)) for r in base.itertuples()]
    base.drop(columns=["low_i"]).to_csv(TABLES / "lists_entries.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(summarise(base, nd, nw)).to_csv(TABLES / "lists_summary.csv", index=False, encoding="utf-8-sig")
    current = [e for e in es if not e["list"].startswith("(")]
    variants = [("元の値", {})] + [(f"幅={v}ATR", dict(change=dict(tol=v))) for v in (0.1, 0.5, 1.0)] + [
        ("点=直近5本の端", dict(point="w")), ("オシレーター=MACDの交差", dict(change=dict(osc="cross"))), ("値動き=ピンバーだけ", dict(change=dict(pa="pin"))),
        ("EMA20", dict(change=dict(ema=20))), ("谷を探す本数=30", dict(change=dict(div=30))), ("谷を探す本数=120", dict(change=dict(div=120))),
        ("線を探す本数=500", dict(change=dict(look=500))), ("根拠2〜5を15分足で読む", dict(tf="M15")), ("根拠2〜5を5分足で読む", dict(tf="M5")),
        ("上位足=4時間足", dict(htf="H4"))]
    rows = []
    for name, kw in variants:
        x = pd.DataFrame([dict(e, **evaluate(book, e, **kw)) for e in current])
        for n, d in x.groupby("list", sort=False):
            rows.append(dict(変えた値=name, 一覧=n, 全部=len(d), **{f"根拠{k}": int((d.根拠の数 == k).sum()) for k in range(6)},
                             **{a: int(d[a].sum()) for a in NAMES}, 確認ぜんぶ通る=int((d[list(CHECKS)].sum(axis=1) == 6).sum()),
                             型の高さで2倍以上=int((d.比_型の高さ >= 2).sum())))
    pd.DataFrame(rows).to_csv(TABLES / "lists_variants.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).iloc[:4].to_string())
    print("picks matched", int(base[~base["list"].str.startswith("(")].picks.sum()), "of", len(picks))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
