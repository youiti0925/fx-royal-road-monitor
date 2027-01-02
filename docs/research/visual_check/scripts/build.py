"""目視確認パックを作る。repo は読むだけ。出力は docs/research/visual_check/ と scratch だけ。"""
import sys, pickle
from pathlib import Path
from datetime import datetime, timezone, timedelta
import numpy as np, pandas as pd

ROOT = Path("/home/user/fx-royal-road-monitor")
OUT = ROOT / "docs/research/visual_check"
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad/visual_check")
sys.path.insert(0, str(ROOT / "src"))

from fx_monitor.market.bars import load_ohlc_csv
from fx_monitor.market.event_coverage import load_covered_calendar
from fx_monitor.research import splits, context, triggers as T1
from fx_monitor.research import level_objects as LO
from fx_monitor.research.c2 import line_machine as LM
from fx_monitor.research.c2.profiles import PROFILES, build_context_c2, build_store_c2, truncate_for_split
from fx_monitor.research.c2.triggers_c2 import _bar_triggers_c2, _converging_attrs
from fx_monitor.research.c2.channels import channels_cached
from fx_monitor.research.c2.patterns_c2 import get_pattern_book
from fx_monitor.research.c2.legacy_vote import legacy_indicators, legacy_triggers
from fx_monitor.structure.asof import build_store
from fx_monitor.structure.waves import wave_pivots_asof

M5CSV = ROOT / "data/ohlc/yf_eurusd_m5_60d_20261222.csv"
H1CSV = ROOT / "data/ohlc/yf_eurusd_h1_730d_20261222.csv"
LEVEL = ["B1_TOUCH", "T3_REJECTION", "B2_BREAK", "T2_BREAK_CONFIRM", "T1_BREAK_RETEST"]
LINE = ["LB1_TOUCH", "LT3_REJECTION", "LB2_BREAK", "LT2_BREAK_CONFIRM", "LT1_BREAK_RETEST"]
ORDER = LEVEL + LINE + ["CV_BREAK", "PN_BREAK", "LEGACY_VOTE"]
# dataset key, discovery dir, primary exit, timeframes
DATASETS = [("c2_p_h1", "research_state/c2/p_h1/discovery", "X_H20_20", ("H1",)),
            ("c2_p_m5", "research_state/c2/p_m5/discovery", "X_P10_10", ("M5", "M15")),
            ("c1", "research_state/c1/discovery", "X_P10_10", ("M5", "M15"))]

def sample():
    rng = np.random.RandomState(20261223)
    out = []
    for ds, d, exit_id, tfs in DATASETS:
        tr = pd.read_csv(ROOT / d / "triggers.csv.gz", low_memory=False,
                         usecols=["id", "kind", "tf", "side", "source", "k", "t_close_k", "dup_of",
                                  "object_id", "level_price", "stop"])
        tr = tr[(tr.source == "REAL") & tr.dup_of.isna()]
        oc = pd.read_csv(ROOT / d / "outcomes.csv.gz", low_memory=False)
        oc = oc[(oc.exit_id == exit_id) & (oc.cost_tag == "x1")
                & oc.outcome.isin(["TARGET", "STOP", "TIMEOUT", "WEEKEND"])]
        j = tr.merge(oc.rename(columns={"stop": "exit_stop"}), left_on="id", right_on="trigger_id")
        for kind in ORDER:
            for tf in tfs:
                g = j[(j.kind == kind) & (j.tf == tf)].sort_values("id")
                if not len(g):
                    continue
                for win in (True, False):
                    p = g[(g.r > 0) == win]
                    n = min(3, len(p))
                    if n:
                        pick = p.iloc[rng.choice(len(p), n, replace=False)].sort_values("t_close_k")
                        for _, r in pick.iterrows():
                            out.append(dict(r, dataset=ds, win=win))
                print(ds, kind, tf, "pool", len(g), flush=True)
    return pd.DataFrame(out).reset_index(drop=True)

def make_ctx(ds, m5, h1):
    if ds == "c1":
        return context.build_context(build_store(m5, h1)), None
    prof = PROFILES["P_H1" if ds == "c2_p_h1" else "P_M5"]
    cal = load_covered_calendar(ROOT / "owner_inputs")
    store = build_store_c2(prof, m5=m5, h1=h1)
    return build_context_c2(prof, store, calendar=cal), prof

def load(ds):
    h1 = load_ohlc_csv(H1CSV, "H1"); m5 = load_ohlc_csv(M5CSV, "M5")
    if ds == "c1":
        return splits.truncate_for_discovery(m5, h1)
    prof = PROFILES["P_H1" if ds == "c2_p_h1" else "P_M5"]
    h1 = truncate_for_split(prof, "DISCOVERY", h1)
    m5 = truncate_for_split(prof, "DISCOVERY", m5) if prof.base_tf == "M5" else None
    return m5, h1

def geometry(ds, ctx, prof, tf, rows):
    """rows: このデータと時間足の抽出行。id -> 描く物の情報。"""
    geo = {}
    bars = ctx.store.tfs[tf].bars
    by_k = {}
    for r in rows:
        by_k.setdefault(int(r["k"]), []).append(r)
    kinds = {r["kind"] for r in rows}
    # 水平線
    want = {k: [r for r in v if r["kind"] in LEVEL] for k, v in by_k.items()}
    want = {k: v for k, v in want.items() if v}
    if want:
        book = LO.LevelBook(ctx, tf)
        for k in range(max(want) + 1):
            found = book.step(k)
            if k in want:
                made = (T1._bar_triggers(ctx, tf, k, found) if prof is None
                        else _bar_triggers_c2(ctx, prof, tf, k, found))
                ids = {t.id: t for t in made}
                objs = {(o.object_id, e.kind, e.side): o for o, e in found}
                for r in want[k]:
                    t = ids[r["id"]]; o = objs[(t.object_id, t.kind, t.side)]
                    geo[r["id"]] = dict(type="level", price=t.level_price, stop_struct=t.stop,
                        level_type=t.level_type, anchor=o.level.anchor_key, created_k=o.created_k,
                        side_sr=o.side, tol=o.tol, b1_k=o.b1_k, break_k=o.break_k,
                        retest_k=o.first_retest_k, cluster=dict(t.attrs)["t_cluster_n"],
                        confirm=dict(t.attrs).get("t_confirm_kind"))
    # 斜め線とチャネル
    if kinds & set(LINE + ["CV_BREAK"]):
        snap = {}
        orig = LM.step_line
        def rec(lo, o, h, l, c, atr, k, pip):
            out = orig(lo, o, h, l, c, atr, k, pip)
            for e in out:
                snap[(k, e.lo_id, e.kind, e.side)] = (e, lo.obj.side, lo.obj.break_k,
                    lo.obj.first_retest_k, lo.obj.b1_k, lo.obj.tol, lo.obj.created_k,
                    dict(e.attrs).get("t_confirm_kind"))
            return out
        LM.step_line = rec
        book = LM.LineBook(ctx, prof, tf)
        kmax = max(int(r["k"]) for r in rows if r["kind"] in LINE + ["CV_BREAK"])
        for k in range(kmax + 1):
            book.step(k)
        LM.step_line = orig
        for r in rows:
            if r["kind"] not in LINE + ["CV_BREAK"]:
                continue
            k = int(r["k"]); key = "LB2_BREAK" if r["kind"] == "CV_BREAK" else r["kind"]
            e, sr, bk, rk, b1, tol, ck, conf = snap[(k, r["object_id"], key,
                                                     r["side"])]
            ln = e.line
            assert abs(e.price_k - r["level_price"]) < 1e-7 and abs(e.stop - r["stop"]) < 1e-7, r["id"]
            g = dict(type="line", gen=ln.gen, kind=ln.kind, i0=ln.i0, i1=ln.i1, i_ref=ln.i_ref,
                     p_ref=ln.p_ref, slope=ln.slope, touches=ln.n_touches, made_k=ln.created_k,
                     body_viol=ln.body_viol, side_sr=sr, break_k=bk, retest_k=rk, b1_k=b1,
                     tol=tol, confirm=conf, price=e.price_k)
            if r["kind"] == "CV_BREAK":
                for ch in channels_cached(ctx, book, k - 1):
                    if (ch.ch_type == "CONVERGING" and ch.source == ln.source
                            and ln.line_id in (ch.upper.line_id, ch.lower.line_id)):
                        g["channel"] = dict(a=ch.a, ratio=ch.ratio, lines=[
                            (x.i_ref, x.p_ref, x.slope, x.i0, x.i1) for x in (ch.upper, ch.lower)])
                        break
                assert "channel" in g, r["id"]
            geo[r["id"]] = g
    # 型
    if "PN_BREAK" in kinds:
        book = get_pattern_book(ctx, prof, tf)
        ws = ctx.store.tfs[tf].waves
        for r in rows:
            if r["kind"] != "PN_BREAK":
                continue
            k = int(r["k"])
            ev = next(e for e in book.events[k] if e.obj.pn_id == r["object_id"])
            obj = ev.obj
            assert abs(obj.neckline - r["level_price"]) < 1e-7, r["id"]
            piv = [p for p in wave_pivots_asof(ws, obj.conf_k, 0) if not p.warmup]
            top = obj.side == "SHORT"
            peaks = [(p.i, p.price) for p in piv if p.i in obj.ext_i and p.kind == ("H" if top else "L")]
            val = [(p.i, p.price) for p in piv
                   if obj.ext_i[0] < p.i < obj.ext_i[-1] and p.kind == ("L" if top else "H")]
            geo[r["id"]] = dict(type="pattern", pn_type=obj.pn_type, neck=obj.neckline,
                                peaks=peaks, valleys=val, conf_k=obj.conf_k,
                                late=dict(ev.attrs)["pn_late"])
    # 多数決
    if "LEGACY_VOTE" in kinds:
        made = {t.id: t for t in legacy_triggers(ctx, prof, tf)}
        ind = legacy_indicators(bars.c)
        for r in rows:
            if r["kind"] != "LEGACY_VOTE":
                continue
            k = int(r["k"]); assert r["id"] in made
            geo[r["id"]] = dict(type="vote", votes=dict(made[r["id"]].attrs),
                                vals={n: float(v[k]) for n, v in ind.items()})
    return geo

def main():
    s = sample()
    print("sampled", len(s), flush=True)
    bundle = {"samples": s, "geo": {}, "bars": {}}
    for ds, _, _, tfs in DATASETS:
        ctx, prof = make_ctx(ds, *load(ds))
        for tf in tfs:
            rows = s[(s.dataset == ds) & (s.tf == tf)].to_dict("records")
            b = ctx.store.tfs[tf].bars
            for r in rows:
                assert int(b.t_close[int(r["k"])]) == int(r["t_close_k"])
            g = geometry(ds, ctx, prof, tf, rows)
            for key, v in g.items():
                bundle["geo"][(ds, key)] = v
            bundle["bars"][(ds, tf)] = (b.t.copy(), b.o.copy(), b.h.copy(), b.l.copy(), b.c.copy())
            print(ds, tf, "geometry ok", len(g), "/", len(rows), flush=True)
    pickle.dump(bundle, open(SCR / "bundle.pkl", "wb"))

if __name__ == "__main__":
    main()
