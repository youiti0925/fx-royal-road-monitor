"""実験。観測専用 / READY通知不可 / 売買未使用。手順AH(D50の続き): 案c の別の形の列 k31_c4・k31_c8・k31_c16 を足す。K31・K29 の答えの列は変えない。止める条件は足さない。勝ち負けは数えない。
python -B step_ah_table.py DIR"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
TAB = HERE / "tables"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


G = _load("v7stepahg", HERE / "code/step_ag_table.py")
S, read, np, pd, END, CACHE = G.S, G.read, G.np, G.pd, G.END, G.CACHE
NS = (4, 8, 16)
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AH: 手順AG の列は全部そのまま。足した列 k31_c4/c8/c16 は AI の仮の決め方(記録だけ。K31・K29 の答えは変えていない。勝ち負けは計算していない)。\n"
        "# k31_cN=直近 N 本の15分足(今の時刻までの作りかけを含む)のどれかが帯に触れ、今の終値が帯の外の、入る向きの側(買いは上の端より上・売りは下の端より下)。波の向き・失効は見ない。帯が無い行は空。\n")


def cn(d, r):
    """-> {列: ○×} 帯が無ければ空。"""
    if r.k31_lo == "": return {f"k31_c{n}": "" for n in NS}
    T = np.datetime64(r.time_utc, "ns"); _o, h, l, c, _e = G.bars(d, "M15", T); lo, hi = float(r.k31_lo), float(r.k31_hi); now = float(c[-1])
    out = now > hi if r.side == "買い" else now < lo
    return {f"k31_c{n}": G.yn(out and bool(((l[-n:] <= hi + 1e-9) & (h[-n:] >= lo - 1e-9)).any())) for n in NS}


if __name__ == "__main__":
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
    counts = []
    for name in ("halfyear", "2y_extra", "131"):
        p = TAB / ("step_ag_131.csv" if name == "131" else f"step_ag_{name}.csv.gz")
        A = G.read_tab(p); assert A.time_utc.max() < END
        R = pd.concat([A, pd.DataFrame([cn(d, r) for r in A.itertuples()])], axis=1)
        assert R[A.columns].equals(A)
        text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD + R.to_csv(index=False)
        if name == "131": (TAB / "step_ah_131.csv").write_text(text)
        else: (TAB / f"step_ah_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
        q = R.K31 == "○"
        counts.append(dict(source=name, rows=len(R), K31_maru=int(q.sum()), **{f"k31_c{n}": int((R[f"k31_c{n}"] == "○").sum()) for n in NS}, **{f"k31_c{n}_and_K31": int((q & (R[f"k31_c{n}"] == "○")).sum()) for n in NS}))
        print(name, "行", len(R), {f"c{n}": (int((R[f"k31_c{n}"] == "○").sum()), "K31○の中", int((q & (R[f"k31_c{n}"] == "○")).sum())) for n in NS})
        if name == "halfyear":
            r = R[R.id == "R0372"].iloc[0]; print("  AG01 の c4/c8/c16", r.k31_c4, r.k31_c8, r.k31_c16)
            r = R[R.id == "R0372"].iloc[0]; o, h, l, cl, _e = G.bars(d, "M15", np.datetime64(r.time_utc, "ns"))
            print("  AG01 R0372 今の15分足 始値", round(float(o[-1]), 3), "終値", round(float(cl[-1]), 3), "帯", r.k31_lo, r.k31_hi, "触れ", r.k31_last_touch_bars, "本前")
    pd.DataFrame(counts).to_csv(TAB / "step_ah_counts.csv", index=False)
