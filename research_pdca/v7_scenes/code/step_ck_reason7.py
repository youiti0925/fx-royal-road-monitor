"""実験。観測専用 / 売買未使用。45 項目の理由の文の出どころを step_wd_words_v7 の 1 つにする(設計者の決め 2027-01-02)。K59 は今のまま。
つないだ表の K??_理由 44 列だけを書き換える。ほかの列・行の順・1 行目の印は変えない。勝ち負けは読まない。
使い方: python3 -B step_ck_reason7.py 下書きの置き場 [--replace]  3 つの照らしが 0 の時だけ --replace で同じ名前に置き換える。
置き換えた時は、指紋の控え step_ck_sources3.csv のつないだ表の行と、TABLE_SOURCES.csv の出どころの行も直す。"""
import csv, gzip, hashlib, importlib.util, io, os, re, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
TAB = HERE / "tables"
WORDS = "step_wd_words_v7"


def read(text):
    return pd.read_csv(io.StringIO(text), comment="#", dtype=str, keep_default_na=False)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(out, replace):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    J = TAB / "step_ck_items3.csv.gz"
    text = gzip.decompress(J.read_bytes()).decode()
    head = text[:text.index("\n") + 1]; assert head.startswith("#")
    X = read(text)
    assert head + X.to_csv(index=False) == text, "読んで書き直すだけで中身が変わる"
    w = pd.read_csv(TAB / f"{WORDS}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    ans = w.pivot(index="id", columns="項目", values="答え"); words = w.pivot(index="id", columns="項目", values="理由_言葉")
    items = [c[:-3] for c in X.columns if re.fullmatch(r"K\d\d_理由", c) and c != "K59_理由"]
    assert len(items) == 44 and set(X.id) <= set(words.index), len(items)
    Y = X.copy()
    for k in items:
        assert (ans.loc[X.id, k].values == X[k].values).all(), (k, "言葉の表の答えがつないだ答えと違う")
        Y[k + "_理由"] = words.loc[X.id, k].values
    new = head + Y.to_csv(index=False)
    tmp = out / J.name; tmp.write_bytes(gzip.compress(new.encode(), mtime=0))
    Z = read(gzip.decompress(tmp.read_bytes()).decode())
    cols = [k + "_理由" for k in items]
    a = int((Z.drop(columns=cols) != X.drop(columns=cols)).values.sum()) + int(list(Z.columns) != list(X.columns)) + int(new.split("\n", 1)[0] + "\n" != head)
    b = sum(int((Z[k + "_理由"].values != words.loc[Z.id, k].values).sum()) for k in items)
    c = sum(int(sum((m := re.findall(r"→\s*(○|×|まだ|対象外|分からない|数えない)", s)) == [] or m[-1] != v for s, v in zip(Z[k + "_理由"], Z[k]))) for k in items)
    changed = int((Z[cols] != X[cols]).values.sum())
    print("理由の列", len(items), "替わったマス", changed, "| (a) ほかのマス", a, "(b) v7 と違う", b, "(c) 答えの言葉が合わない", c)
    if a or b or c: sys.exit("止める: 違いがある")
    if not replace: return
    os.replace(tmp, J)
    # 指紋の控え(つないだ表の行だけ)
    p = TAB / "step_ck_sources3.csv"; rows = list(csv.reader(open(p, encoding="utf-8", newline="")))
    n = 0
    for r in rows[1:]:
        if r[0].endswith("tables/step_ck_items3.csv.gz"): r[1] = sha(J)[:len(r[1])]; n += 1
    assert n == 1
    p.write_bytes(p.read_bytes().split(b"\n")[0] + b"\n" + "".join(",".join(r) + "\n" for r in rows[1:]).encode())
    # 出どころの行。末尾に足すだけ
    p = HERE / "TABLE_SOURCES.csv"; S = pd.read_csv(p, dtype=str, keep_default_na=False)
    S = S[~S.column.str.endswith(("_理由", "_内訳"))]
    sp = importlib.util.spec_from_file_location("pw", HERE / "code/step_ck_plainwhy.py"); W = importlib.util.module_from_spec(sp); sp.loader.exec_module(W)
    add = W.source_rows(TAB, list(Z.columns), ROOT)
    pd.concat([S, pd.DataFrame(add)]).to_csv(p, index=False)
    print("置き換えた。指紋", sha(J)[:16], "TABLE_SOURCES に足した行", len(add))


if __name__ == "__main__":
    main(sys.argv[1], "--replace" in sys.argv)
