"""実験。観測専用 / READY通知不可 / 売買未使用。手順CV(a): 増えた261行の45項目の付け直しに要る元の値(線・抜け・入る所)を1つの表にする。勝ち負けなし。
python -B step_cv_materials.py [cy]  (cy = 手順CYで増えた55行)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("cvm", HERE / "code/step_cv_build.py"); V = importlib.util.module_from_spec(sp); sp.loader.exec_module(V)
np, pd, rd, NS = V.np, V.pd, V.rd, V.NS


def main(cy=False):
    m1, c, d = V.A.load(); e2, S = V.scenes(); t = rd("step_cy_trades.csv.gz" if cy else "step_cv_trades.csv.gz").set_index("id")
    ev = rd("step_bn_events.csv.gz").set_index("id"); pre = rd("step_bj_pre.csv.gz").set_index("id"); st = rd("step_cv_stops.csv.gz").set_index("id")
    out = []
    for i in t.index[t["CY" if cy else "CV"] == "増えた"]:
        x, G, B3 = S[i]; s = V.J.scene(d, x, G, B3[x.id]); r = s["r"]
        at = lambda T: round(float(s["fn"](d.n_at("M5", NS(T)) - 1)), 3)
        v, q, y = ev.loc[i], e2.loc[i], pre.loc[i]
        out.append(dict(id=i, side=y.side, line_name=y.line_name, line_tf=v.line_tf, line_type=v.line_type, line_a_t=v.a_t, line_b_t=v.b_t, line_px_break=v.line_px,
                        break_t=v.brk_t, after_touch_t=r.after_touch_t, scene_t=y.time_utc, scene_px=y.e0_px, e2_break_t=q.e2_break_t, e2_line_px=q.e2_line_px,
                        entry_t=q.e2_t, entry_px=q.e2_px, line_at_scene=at(y.time_utc), line_at_entry=at(q.e2_t), stop=st.stop_s6[i], stop_swing_t=st.swing_t[i],
                        stop_swing_px=st.swing_px[i], stop_old=y.stop_s6, target_t10=t["利確"][i], event_id=v.event_id))
    R = pd.DataFrame(out)
    if cy:
        for k in ("利確_old", "利確の種類", "前の利確を過ぎた_pips", "前の利確を過ぎた_ATR", "利確_またぎ回数24h"): R[k] = [t[k][i] for i in R.id]
    V.put(R, "step_cy_added_materials.csv.gz" if cy else "step_cv_added_materials.csv.gz", "増えた行の元の値(線の値段・抜けの時刻・入る所)。作り方 code/step_cv_materials.py。")
    print(len(R), (R == "").sum()[(R == "").sum() > 0].to_dict())


if __name__ == "__main__":
    main("cy" in sys.argv[1:])
