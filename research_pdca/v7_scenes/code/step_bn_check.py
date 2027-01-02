"""実験。観測専用。手順BN の別書き確かめ: name_b・組(30分)・この一覧の回数(斜め)・持っている間(同じ向き)を、表と1分足から書き直して比べる。勝ち負けは書き出さない。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bnchk", HERE / "code/step_bn_events.py")
E = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(E)
np, pd, A = E.np, E.pd, E.A
m1, c, d = A.load()
rd = E.read_tab
# name_b
R = rd("step_bl_tri.csv.gz"); N = rd("step_bn_names.csv.gz").set_index("id"); bad = []
for r in R.to_dict("records"):
    tf = r["tf"]; atr = pd.Series(d.X["atr"][tf], index=d.end[tf][d.off.get(tf, 0):]).loc[:pd.Timestamp(r["found_t"])].iat[-1]
    f = []
    for k in ("upper", "lower"):
        v = float(r[f"{k}_b_px"]) - float(r[f"{k}_a_px"]); f.append("平" if abs(v) <= atr / 4 + 1e-9 else "上" if v > 0 else "下")
    want = {"平上": "上昇三角", "下平": "下降三角", "下上": "対称三角", "上上": "上昇くさび", "下下": "下降くさび"}.get("".join(f))
    if want != N.name_b[r["id"]]: bad.append((r["id"], want, N.name_b[r["id"]]))
print("name_b 446 違い", len(bad), bad[:3])
U = rd("step_bn_events.csv.gz"); U["T"] = pd.to_datetime(U.t); U["E"] = pd.to_datetime(U.entry_t); U["px"] = U.line_px.astype(float)
atr5 = pd.Series(d.X["atr"]["M5"], index=d.end["M5"][len(d.end["M5"]) - len(d.X["atr"]["M5"]):])
order = U.assign(r=U.line_tf.map(E.TFRANK)).sort_values(["T", "r", "brk_t", "id"])
A5 = atr5.reindex(order["T"].values, method="ffill").values
groups = {"買い": [], "売り": []}; got = {}
for (i, r), a in zip(order.iterrows(), A5):
    live = [g for g in groups[r.side] if r["T"] - g[0] <= pd.Timedelta("30min") and abs(r.px - g[1]) <= a / 4 + 1e-9]
    if live: got[r.id] = min(live, key=lambda g: abs(r.px - g[1]))[2]
    else: got[r.id] = r.id; groups[r.side].append((r["T"], r.px, r.id))
a = U.assign(g=U.id.map(got)); print("組30分 違い(組の分け方)", int((a.groupby("event_id_30").g.nunique() > 1).sum() + (a.groupby("g").event_id_30.nunique() > 1).sum()))
# 斜めの回数
s = U[U.line_type == "1"]; bad = 0
for _k, g in s.groupby(["line_tf", "side", "a_t", "b_t"]):
    for r in g.itertuples():
        bad += int(r.nth_same_line) != g[(g["T"] <= r.T) & (g.brk_t <= r.brk_t)].brk_t.nunique()
print("斜めの回数", len(s), "違い", bad)
# 持っている間(同じ向き)。入った分の損切り・利確に届いた時刻を pandas で
e2 = rd("step_bj_e2.csv.gz").set_index("id"); t10 = rd("step_ba5_t10.csv.gz").set_index("id")
S6 = pd.concat([pd.read_csv(E.TAB / f"step_ba3_{n}.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "s6_px", "s6_ok"]) for n in A.NAMES]).set_index("id")
M1 = m1.set_index("t")
order = U.assign(r=U.line_tf.map(E.TFRANK)).sort_values(["E", "r", "brk_t", "id"])
open_ = {"買い": [], "売り": []}; bad = []; n = 0
for r in order.itertuples():
    open_[r.side] = [x for x in open_[r.side] if x is None or x > r.E]
    held = "○" if open_[r.side] else "×"
    if held != r.held_same_side: bad.append((r.id, held, r.held_same_side))
    if r.src != "行" or e2.e2_status[r.id] not in ("入る", "e0 の前にそろっていた") or held == "○" or S6.s6_ok[r.id] != "置ける" or not t10.t10_px[r.id]: continue
    sg = 1 if r.side == "買い" else -1; px = float(e2.e2_px[r.id]); st, tp = float(S6.s6_px[r.id]), float(t10.t10_px[r.id])
    risk, gain = sg * (px - st), sg * (tp - px)
    if not (risk > 1e-9 and gain > 1e-9 and gain >= 2 * risk - 1e-9): continue
    after = M1.loc[r.E:]; n += 1
    hit = (after.BidLow <= st + 1e-9) | (after.BidHigh >= tp - 1e-9) if sg > 0 else (after.AskHigh >= st - 1e-9) | (after.AskLow <= tp + 1e-9)
    v = hit.values; open_[r.side].append(after.index[int(v.argmax())] + pd.Timedelta("1min") if v.any() else None)
print("持っている間(同じ向き)", len(U), "違い", len(bad), bad[:5], "持った回の数", n)
