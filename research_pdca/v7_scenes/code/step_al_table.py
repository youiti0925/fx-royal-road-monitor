"""実験。観測専用 / READY通知不可 / 売買未使用。手順AL: step_ak の表に記録の列を足すだけ(元の表は書き換えない)。止める条件は足さない。勝ち負けは数えない。
python -B step_al_table.py"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


G = _load("v7stepalg", HERE / "code/step_ag_table.py")
np, pd, END, TAB = G.np, G.pd, G.END, G.TAB
NEAR = (("025", .25), ("050", .5), ("100", 1.0))
FRESH = (8, 24, 96)
NEW = ["k31_ok_wave1", "k31_ok_wave3"] + [f"k31_near{s}" for s, _ in NEAR] + [f"k31_fresh{n}" for n in FRESH] + ["k31_g"]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AL: 手順AK の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。K31・K29 の答えは変えていない。勝ち負けは計算していない)。\n"
        "# ok_wave1/3=K31○ かつ wave_clean○ かつ wave_bars4h が 1/3 以上 かつ over786×。near025/050/100=dist_over_h4atr(帯の中は0)が 0.25/0.5/1.0 以下。\n"
        "# fresh8/24/96=touch_bars15 が 8/24/96 以下(触れていなければ×)。g=ok_wave1 かつ near050 かつ fresh24。波が無い行の near・fresh は空。\n")
yn = G.yn


def extra(r):
    ok1, ok3 = (r.K31 == "○" and r.k31_wave_clean == "○" and r.k31_over786 == "×" and float(r.k31_wave_bars4h) >= n for n in (1, 3))
    out = dict(k31_ok_wave1=yn(ok1), k31_ok_wave3=yn(ok3))
    wave = r.k31_dist_over_h4atr != ""
    for s, v in NEAR: out[f"k31_near{s}"] = yn(float(r.k31_dist_over_h4atr) <= v + 1e-9) if wave else ""
    for n in FRESH: out[f"k31_fresh{n}"] = yn(r.k31_touch_bars15 != "" and int(r.k31_touch_bars15) <= n) if wave else ""
    out["k31_g"] = yn(ok1 and out["k31_near050"] == "○" and out["k31_fresh24"] == "○")
    return out


if __name__ == "__main__":
    counts = []
    for name, label in (("halfyear", "半年分"), ("2y_extra", "追加2年分"), ("131", "131回(直す前のプログラムが見つけた場面)")):
        A = G.read_tab(TAB / ("step_ak_131.csv" if name == "131" else f"step_ak_{name}.csv.gz")); assert A.time_utc.max() < END
        R = pd.concat([A, pd.DataFrame([extra(r) for r in A.itertuples()], columns=NEW)], axis=1); assert R[A.columns].equals(A) and len(R) == len(A)
        text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + HEAD + R.to_csv(index=False)
        if name == "131": (TAB / "step_al_131.csv").write_text(text)
        else: (TAB / f"step_al_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
        waves = lambda q: len(q[q.k31_leg_from_t != ""].drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"]))
        sets = [(c, R[c] == "○") for c in ["K31"] + NEW[:-1] + ["k31_f", "k31_g"]]
        sets += [("f○g×", (R.k31_f == "○") & (R.k31_g != "○")), ("f×g○", (R.k31_f != "○") & (R.k31_g == "○"))]
        for item, m in sets:
            q, k = R[m], R[m & (R.K31 == "○")]
            counts.append(dict(source=label, item=item, rows=len(q), waves=waves(q), rows_K31o=len(k), waves_K31o=waves(k)))
    C = pd.DataFrame(counts); C.to_csv(TAB / "step_al_counts.csv", index=False); print(C.to_string(index=False))
