"""実験。観測専用 / READY通知不可 / 売買未使用。手順 RV(3): 入った後の最初の 5・15・30 分の 1 分足の進み方(M559)。1 回 1 行。勝ちと負けで並べるのは数えた後。
  進んだ・戻した = 出る側の値段(買いは Bid、売りは Ask)で、入る値段から一番得の側・損の側へ動いた幅 ÷ 損切り幅。位置 = N 分目の終値。
  線の元の側へ戻った = N 分の中に、1 分足の終値(Bid)が抜けた線の元の側で終わった足がある。結果が付いた = N 分の中で損切りか利確に着いた(その後の足も入る)。
  python3 -B step_rv_m1.py --作り物 | --許し 王道を1回数えた後"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import step_rv_tables as R
import step_rv_lines as L

WINDOWS = (5, 15, 30)


def measure(r, m, line):
    """r = 結果の行、m = 入る足からの 1 分足、line(時刻) = 抜けた線の値段"""
    s = 1 if r["向き"] == "買い" else -1; E = float(r["入る値段"]); w = abs(E - float(r["損切り"])); side = "Bid" if s > 0 else "Ask"
    out = {"name": r["id"]}; start = pd.Timestamp(r["入る時刻"])
    for n in WINDOWS:
        z = m[m.t < start + pd.Timedelta(minutes=n)]
        good = (z[side + ("High" if s > 0 else "Low")] - E) * s; bad = (z[side + ("Low" if s > 0 else "High")] - E) * s
        back = [s * (c - line(t)) < 0 for t, c in zip(z.t, z.BidClose)]
        out |= {f"{n}分_足の数": len(z), f"{n}分_進んだ": round(max(0.0, float(good.max())) / w, 3), f"{n}分_戻した": round(max(0.0, float(-bad.min())) / w, 3),
                f"{n}分_位置": round(float((z[side + "Close"].iat[-1] - E) * s) / w, 3), f"{n}分_線の元の側へ戻った": "○" if any(back) else "×",
                f"{n}分_結果が付いた": "○" if r["出た時刻"] and pd.Timestamp(r["出た時刻"]) < start + pd.Timedelta(minutes=n) else "×"}
    return out


def main():
    # 本番の門は打ったプログラムの名前も調べる。require を書いてあるプログラムだけが PREREG に並ぶ(step_ok_pack.programs)
    a = R.mode()
    if not a.fake: import study_gate; study_gate.require(R.FOLDER.parent / "oudo1")
    T, paths = R.trades(a.fake); S = L.Scenes(list(T.id), a.fake)
    o = pd.DataFrame([measure(r, paths[r["id"]], S.line(r["id"])) for r in T.to_dict("records")]); o.insert(1, "数える組の名前", list(T["数える組の名前"]))
    out = R.RH.out(a.place, "step_rv_m1.csv") if a.place else R.SCRATCH / "rv_m1_fake.csv" if a.fake else R.TAB / "step_rv_m1_real.csv"
    if not a.fake and out.exists(): sys.exit(f"止まる: もうある {out}")
    out.parent.mkdir(parents=True, exist_ok=True); o.to_csv(out, index=False, encoding="utf-8"); print(out, o.shape); print(o.head(3).T.to_string())


if __name__ == "__main__":
    main()
