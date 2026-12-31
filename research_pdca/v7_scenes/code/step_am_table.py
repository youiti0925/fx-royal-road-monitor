"""実験。観測専用 / READY通知不可 / 売買未使用。手順AM(D50の続き): step_al の表に「帯のどちら側か・返したか」と K29 の3つの記録の列を足すだけ。
K31・K29 の○×は変えない。止める条件は足さない。勝ち負けは数えない。
python -B step_am_table.py"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


G = _load("v7stepamg", HERE / "code/step_ag_table.py")
S, read, np, pd, END, TAB = G.S, G.read, G.np, G.pd, G.END, G.TAB
CACHE = "/tmp/claude-0/s/297670254253/scratchpad/stepl"
MULT = (("025", .25), ("050", .5), ("100", 1.0))
NEW = ("k31_side k31_h k31_h3 k29_fib k29_pattern k29_flip k29_pattern_dist_pips k29_flip_dist_pips k29_h k29_h025 k29_h100").split()
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AM: 手順AL の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。K31・K29 の○×は変えていない。勝ち負けは計算していない)。\n"
        "# k31_side=今の終値が帯の中/手前(帯に届いていない・返して手前側)/向こう側(帯を通り抜けた深い側)。k31_h=k31_g かつ(帯の中 または k31_turned○)。k31_h3=ok_wave3・near050・fresh24 で同じ。\n"
        "# k29_fib=k31_h。k29_pattern=今の K29 の根拠B(首を抜けた=K33○、または型の線を抜けた)。k29_flip=根拠C(K36○=役割が変わった線が成立)。\n"
        "# pattern_dist=今の終値から首の線(首が無ければ抜けた型の線の今の値段)まで。flip_dist=役割の線まで(×でも候補の線があれば書く)。\n"
        "# k29_h=3つとも○で、型と線が 4時間足ATR の0.5倍以内(h025・h100 は0.25倍・1.0倍)。波が無い行の side は空。\n")
yn = G.yn


def extra(d, r):
    out = {k: "" for k in NEW}
    T = np.datetime64(r.time_utc, "ns"); inside = turned = False
    if r.k31_lo != "":
        now = float(d.arr["M5"][3][d.n_at("M5", T) - 1]); lo, hi = float(r.k31_lo), float(r.k31_hi)
        up = float(r.k31_leg_to_px) > float(r.k31_leg_from_px); inside = lo - 1e-9 <= now <= hi + 1e-9; turned = r.k31_turned == "○"
        out["k31_side"] = "帯の中" if inside else "手前" if (now > hi) == up else "向こう側"
        assert inside == (r.k31_turned == "") and not (turned and out["k31_side"] != "手前"), (r.id, now, lo, hi, r.k31_turned)
    back = inside or turned
    h = r.k31_g == "○" and back
    h3 = r.k31_ok_wave3 == "○" and r.k31_near050 == "○" and r.k31_fresh24 == "○" and back
    out.update(k31_h=yn(h), k31_h3=yn(h3), k29_fib=yn(h))
    return out


def k29(out, r, w):
    """w = 元の表(K33・K36 の答えと文)の同じ id の行。"""
    pat = w.K33 == "○" or (w.K33 != "○" and "型の抜け(M162)=○" in w.K33_why); flip = w.K36 == "○"
    assert (r.K29 == "○") == (r.K31 == "○" and pat and flip), (r.id, r.K29, r.K31, pat, flip)
    out.update(k29_pattern=yn(pat), k29_flip=yn(flip), k29_pattern_dist_pips=r.k29_dB, k29_flip_dist_pips=r.k29_dC)
    assert (not pat or r.k29_dB != "") and (not flip or r.k29_dC != ""), (r.id, pat, flip, r.k29_dB, r.k29_dC)
    three = out["k29_fib"] == "○" and pat and flip
    for s, v in MULT:
        key = "k29_h" if s == "050" else f"k29_h{s}"
        out[key] = yn(three and max(float(r.k29_dB), float(r.k29_dC)) <= v * float(r.k31_h4_atr_pips) + 1e-9)


if __name__ == "__main__":
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
    counts = []
    for name, label in (("halfyear", "半年分"), ("2y_extra", "追加2年分"), ("131", "131回(直す前のプログラムが見つけた場面)")):
        A = G.read_tab(TAB / ("step_al_131.csv" if name == "131" else f"step_al_{name}.csv.gz")); assert A.time_utc.max() < END
        W = G.source(name).set_index("id")
        rows = []
        for r in A.itertuples():
            o = extra(d, r); k29(o, r, W.loc[r.id]); rows.append(o)
        R = pd.concat([A, pd.DataFrame(rows, columns=NEW)], axis=1); assert R[A.columns].equals(A) and len(R) == len(A)
        text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD + R.to_csv(index=False)
        if name == "131": (TAB / "step_am_131.csv").write_text(text)
        else: (TAB / f"step_am_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
        o_ = lambda col: R[col] == "○"
        three = o_("k29_fib") & o_("k29_pattern") & o_("k29_flip")
        for item, m in [(k, o_(k)) for k in ("K31", "k31_g", "k31_h", "k31_h3")] + [("g○h×", o_("k31_g") & ~o_("k31_h"))] \
                + [(k, o_(k)) for k in ("K29", "k29_fib", "k29_pattern", "k29_flip")] + [("fib・pattern・flip 3つとも○", three)] + [(k, o_(k)) for k in ("k29_h025", "k29_h", "k29_h100")]:
            q = R[m]; q = q[q.k31_leg_from_t != ""]
            counts.append(dict(source=label, item=item, rows=int(m.sum()), waves=len(q.drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"]))))
        print(label, "side", R.k31_side.value_counts().to_dict(), "g○h×の side", R[o_("k31_g") & ~o_("k31_h")].k31_side.value_counts().to_dict())
        if three.sum(): print(R[three][["id", "k29_pattern_dist_pips", "k29_flip_dist_pips", "k31_h4_atr_pips"]].head(8).to_string(index=False))
    C = pd.DataFrame(counts); C.to_csv(TAB / "step_am_counts.csv", index=False); print(C.to_string(index=False))
