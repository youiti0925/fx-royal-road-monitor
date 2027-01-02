"""実験。観測専用。言葉の表の K41 の理由の材料を作る(step_wd_words.py が毎回呼ぶ)。勝ち負けは読まない。
K41 が × の行で、K41 が見た足のうち、ひげが短くて数えなかった一番長いもの(表 step_wd9_k41wick)。step_wk1 の計算をそのまま使い、表の答えと合わなければ止まる。"""
import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"; sys.path.insert(0, str(H / "code"))
import pandas as pd


def L(n):
    s = importlib.util.spec_from_file_location(n, H / "code" / f"{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def save(name, rows):
    pd.DataFrame(rows).to_csv(TAB / f"{name}.csv.gz", index=False, compression=dict(method="gzip", mtime=0)); print(name, len(rows))


SW = L("step_ck_swap"); rows = []
new = SW.WK.startswith("step_wk2")                     # 決め76: wk2 の時は wk2 の足の形で読む
if new: R = L("step_wk2"); E = R.env(); W = R.W1
else: W = L("step_wk1"); E = W.env()
wk = pd.read_csv(TAB / f"{SW.WK}.csv.gz", comment="#", dtype=str, keep_default_na=False)
for r in wk[wk.K41 == "×"].itertuples():
    if new:                                            # step_wk2.one と同じ差し替え
        E["FD"].signs_from = R.signs_from; E["bars"].rule = True; E["src"] = E["src_new"]; W.against, W.after_return = R.against, R.after_return
    p = W.F7.core(E, r.id); st = W.F.stamp(E, p["runs"][-1][0]) if p["runs"] else ""
    E["bars"].floor = W.FLOOR; E["bars"].seen = []
    got = W.F7.k41_cols(E, E["src"], r.id, dict(向き=r.向き, 入る時刻_utc=r.入る時刻_utc, K24=r.K24, 戻りの始まり=st))
    assert got["K41"] == r.K41 and got["K41_理由"] == r.K41_理由, (r.id, got["K41_理由"], r.K41_理由)
    short = [z for z in E["bars"].seen if z[3] < W.FLOOR - 1e-9]
    if new:                                            # 長さが足りれば数える形だった足だけ(実体より長く、反対側は長くない)
        def shape_but_short(tf, j):
            df, atr = E["bars"].tf(tf); o, h, l, c = (float(df[q].iat[j]) for q in "ohlc"); sg = 1 if r.向き == "買い" else -1
            w, other, b, half = W.wick(o, h, l, c, sg), W.wick(o, h, l, c, -sg), abs(W.px(c) - W.px(o)), .5 * float(atr[j]) * 10000 - 1e-6
            return w > b and not (other > b and other >= half)
        short = [z for z in short if shape_but_short(z[0], z[1])]
    if not short: continue
    z = max(short, key=lambda z: z[3]); rows.append(dict(id=r.id, pips=f"{z[2] / 100:.1f}", 本分=f"{z[3]:.2f}"))
save("step_wd9_k41wick", rows)
