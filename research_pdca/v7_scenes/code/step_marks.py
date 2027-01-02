"""実験。観測専用 / 売買未使用。元の表の「使った列だけ」の印。表まるごとの印だと、列を足すたびに gb2 と fr6 が互いに古くなるため。

使い方(作る側):
    import step_marks as M
    line = M.write_head(TAB, [("step_fr6_cols", ["戻りの始まり"]), ("step_fs11_cols", ["K33_main", "軸_型の近さ"])])
    # line を表の 1 行目("# " で始まる)に書く。続けて別の説明を書いてよい。
使う側: M.check(表の道, TAB) -> 今の印と違う物の一覧 [(表名, [列])]。1 行目に印が無ければ None。
python3 -B code/step_marks.py  : 作り物の表の試験"""
import hashlib, re, sys, tempfile
from pathlib import Path
import pandas as pd

HEAD = re.compile(r"(step_\w+)\[([^\]]*)\]=([0-9a-f]{12}|無い)")


def _path(table):
    p = Path(table)
    return p if p.exists() else next((q for q in (Path(f"{table}.csv.gz"), Path(f"{table}.csv")) if q.exists()), p)


def mark(table, columns):
    """id 順に並べた id+columns の中身の sha256 の頭 12 字。table は表の道(拡張子は省ける)か DataFrame。列が無ければ「無い」。"""
    t = table if isinstance(table, pd.DataFrame) else pd.read_csv(_path(table), comment="#", dtype=str, keep_default_na=False)
    cols = ["id", *[c for c in columns if c != "id"]]
    if any(c not in t.columns for c in cols): return "無い"
    body = t[cols].astype(str).sort_values(cols).to_csv(index=False, lineterminator="\n")
    return hashlib.sha256(body.encode()).hexdigest()[:12]


def write_head(tab, used):
    """used = [(表名, 列の並び)] -> 1 行目の文(改行なし)。表や列が無ければ止まる。"""
    out = []
    for name, cols in used:
        m = mark(Path(tab) / name, cols)
        if m == "無い" or not cols: raise ValueError(f"印を作れない: {name} {list(cols)}")
        out.append(f"{name}[{','.join(cols)}]={m}")
    return "# 使った列の印: " + " ".join(out)


def read_head(path):
    """-> [(表名, [列], 印)]。1 行目に無ければ空。"""
    p = _path(path)
    if p.suffix == ".gz":
        import gzip
        with gzip.open(p, "rt", encoding="utf-8") as h: line = h.readline()
    else:
        with open(p, encoding="utf-8") as h: line = h.readline()
    return [(n, c.split(","), m) for n, c, m in HEAD.findall(line)] if line.startswith("#") else []


def check(path, tab):
    """今の表の印と違う物 [(表名, [列])]。印が無ければ None。"""
    head = read_head(path)
    if not head: return None
    return [(n, c) for n, c, m in head if not _path(Path(tab) / n).exists() or mark(Path(tab) / n, c) != m]


def selftest():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); W = lambda n, t, head="": (d / f"{n}.csv").write_text(head + ("\n" if head else "") + pd.DataFrame(t).to_csv(index=False), encoding="utf-8")
        a = dict(id=["2", "1"], 戻りの始まり=["q", "p"], x=["1", "2"])
        W("step_a", a); W("step_b", dict(id=["1"], y=["○"]), write_head(d, [("step_a", ["戻りの始まり"])]))
        assert check(d / "step_b", d) == []
        W("step_a", dict(id=["1", "2"], 戻りの始まり=["p", "q"], x=["9", "9"], 足した列=["z", "z"])); assert check(d / "step_b", d) == [], "使わない列と行の順で変わった"
        W("step_a", dict(id=["1", "2"], 戻りの始まり=["p", "r"])); assert check(d / "step_b", d) == [("step_a", ["戻りの始まり"])], "使う列を替えても変わらない"
        W("step_a", dict(id=["1", "2"], x=["9", "9"])); assert check(d / "step_b", d) == [("step_a", ["戻りの始まり"])], "列が消えても止まらない"
        assert check(d / "step_a", d) is None
        try: write_head(d, [("step_a", ["無い列"])]); raise SystemExit("無い列で止まらない")
        except ValueError: pass
    print("selftest OK")


if __name__ == "__main__":
    selftest()
