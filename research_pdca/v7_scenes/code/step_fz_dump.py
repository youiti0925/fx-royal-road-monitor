"""実験。観測専用。手順FZ の材料: 場面の一覧(向き・場面の時刻・触れた足・線の値段)だけを控える。勝ち負けは読まない。表は書かない(控えは scratchpad)。"""
import importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time(); H = Path(__file__).resolve().parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/fz"); W.mkdir(parents=True, exist_ok=True)
sp = importlib.util.spec_from_file_location("fz_d65", H / "code/step_d65_cols.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
np = C.np
c = C.Ctx(); d = c.d; e5 = d.end["M5"]; M = C.rd("step_dw7_main.csv.gz"); M = M[M["組_合わせ"].isin(["主", "重ね"])]; S = c.S; out = {}
for r in M[M["形"] == "e2"].itertuples():
    x, G, B3 = S[r.id]; s = C.J.scene(d, x, G, B3[r.id]); T = np.datetime64(x.time_utc, "ns"); tc = np.datetime64(s["r"].after_touch_t, "ns")
    a = int(np.searchsorted(e5, tc, "left")) - 60; b = int(np.searchsorted(e5, T, "left")) + 100
    out[r.id] = dict(side=x.side, T=T, touch=tc, a=a, line=np.array([float(s["fn"](j)) for j in range(a, min(b, len(e5)))]))
(W / "scenes.pkl").write_bytes(pickle.dumps(out))
m1 = C.A.load()[0]
(W / "m1.pkl").write_bytes(pickle.dumps({k: m1[k].values for k in m1.columns}))
(W / "bars.pkl").write_bytes(pickle.dumps(dict(arr={tf: tuple(np.asarray(v) for v in d.arr[tf]) for tf in ("M5", "M15", "H1", "H4", "D", "W")}, end={tf: np.asarray(d.end[tf]) for tf in ("M5", "M15", "H1", "H4", "D", "W")}, atr5=np.asarray(d.X["atr"]["M5"]))))
print("scenes", len(out), "m1", list(m1.columns), round(time.time() - T0), "秒")
