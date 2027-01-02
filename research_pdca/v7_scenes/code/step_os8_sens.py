"""実験。観測専用 / 売買未使用。手順OS8: 短い紙の「別の決め方にすると」のうち K43(戻りの深さの測り方)を今の表で数え直す。勝ち負けは読まない。
今の決め = 深さ÷場面の足の普段の値幅が 0.3〜1.0。別の決め = 深さ÷抜けて進んだ高さ(抜けた所の線から一番離れた所まで)が 0.3〜1.0。
戻りの探し方と深さの測り方は今のプログラム(step_fr8_cols。決め 87)のまま。今の決めで作り直した答えが今の表と 1 行でも違えば書かずに止まる。
python3 -B code/step_os8_sens.py   -> draft_count/SENS_K43_v2.csv"""
import hashlib
import importlib.util
import sys
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location("os8_fr7", H / "code/step_fr8_cols.py"); G = importlib.util.module_from_spec(s); s.loader.exec_module(G)

if __name__ == "__main__":
    E = G.F7.env(); F = G.F7.F
    M = E["M"]; main = M[M["組_合わせ"] == "主"]
    p_table = H / "tables/step_ck_items3.csv.gz"
    table = F.rd(p_table.name).set_index("id")
    diff, up, down = [], 0, 0
    for i in main.index:
        p = G.F7.core(E, i); m = G.measure(E, p, "main"); now = m["ans"] if m else "まだ"          # 戻りが 0 回の行
        if now != table.at[i, "K43"]: diff.append((i, now, table.at[i, "K43"])); continue
        if now not in ("○", "×") or not p["runs"]: continue
        sg = p["sg"]
        height = sg * (m["peak_px"] - p["line"](p["brk"])); depth = sg * (m["peak_px"] - m["deep_px"])
        ok = 1 <= len(p["runs"]) <= 2 and height > 0 and 0.3 - 1e-9 <= depth / height <= 1.0 + 1e-9
        up += ok and now == "×"; down += (not ok) and now == "○"
    print("主", len(main), "| 今の決めの作り直しと表の違い", len(diff), diff[:5], "| 別の決めで ×→○", up, "○→×", down)
    assert not diff, "今の答えを作り直せないので書かない"
    pd.DataFrame([dict(主=len(main), 変わる行=up + down, 不合格から合格=up, 合格から不合格=down,
                       表の指紋=hashlib.sha256(p_table.read_bytes()).hexdigest()[:16])]).to_csv(H / "draft_count/SENS_K43_v2.csv", index=False)
