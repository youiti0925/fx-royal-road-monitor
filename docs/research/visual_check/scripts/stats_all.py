"""checker: 合図の表ぜんぶ (本物・代表行) を数値で点検する。"""
import pickle, sys, json, numpy as np, pandas as pd
sys.path.insert(0, "/tmp/claude-0/s/297670254253/scratchpad/visual_check")
from build import ROOT, SCR, LEVEL, LINE, DATASETS
B = pickle.load(open(SCR / "bundle.pkl", "rb"))
pip = 1e-4
def pct(m): return f"{int(m.sum())}/{len(m)} ({100*m.mean():.0f}%)" if len(m) else "0/0"
def q(x): x = x.dropna(); return "min %.2f / 25%% %.2f / 中央 %.2f / 75%% %.2f / max %.2f" % tuple(np.percentile(x, [0, 25, 50, 75, 100])) if len(x) else "-"
RES = {}
for ds, d, exit_id, tfs in DATASETS[:2]:
    tr = pd.read_csv(ROOT / d / "triggers.csv.gz", low_memory=False)
    tr = tr[(tr.source == "REAL") & tr.dup_of.isna()].copy()
    c = np.empty(len(tr)); h = np.empty(len(tr)); l = np.empty(len(tr)); o = np.empty(len(tr))
    for tf in tfs:
        t_, o_, h_, l_, c_ = B["bars"][(ds, tf)]; m = (tr.tf == tf).values; k = tr.k.values[m]
        assert (t_[k] + {"M5": 300, "M15": 900, "H1": 3600}[tf] == tr.t_close_k.values[m]).all()
        c[m], h[m], l[m], o[m] = c_[k], h_[k], l_[k], o_[k]
    tr["c"], tr["h"], tr["l"], tr["o"] = c, h, l, o
    atr = tr.atr_pips * pip
    tr["close_dist_atr"] = (tr.c - tr.level_price).abs() / atr
    print(f"\n===== {ds}  rows {len(tr)}  ATR pips by tf:", {tf: round(float(tr[tr.tf == tf].atr_pips.median()), 1) for tf in tfs})
    lev = tr[tr.kind.isin(LEVEL)]
    print("-- LEVELS", len(lev))
    print("family share:", (lev.family.value_counts(normalize=True) * 100).round(0).to_dict())
    comp = lev.family.isin(["PP_TRAD", "PP_FIB", "PP_CAM", "FIBR", "FIBE", "ROUND"])
    print("computed-only levels (pivot/fib/round):", pct(comp), " swing:", pct(lev.family.str.startswith("SW")), " prev day/week HL:", pct(lev.family.isin(["PDHL", "PWHL"])))
    for kind in LEVEL:
        g = lev[lev.kind == kind]
        print(f" {kind} n={len(g)} touch_events: 0:{pct(g.t_touch_events==0)} 1:{pct(g.t_touch_events==1)} 2:{pct(g.t_touch_events==2)} >=3:{pct(g.t_touch_events>=3)}")
        print(f"   age<=3bars {pct(g.t_obj_age_bars<=3)} age<=12 {pct(g.t_obj_age_bars<=12)} | cluster>=2 {pct(g.t_cluster_n>=2)} cluster>=4 {pct(g.t_cluster_n>=4)} | close-dist ATR {q(g.close_dist_atr)} | >1ATR {pct(g.close_dist_atr>1)} >2ATR {pct(g.close_dist_atr>2)}")
    print(" touch tolerance pips (0.3ATR or 0.6):", q(np.maximum(0.3 * lev.atr_pips, 0.6)), "by tf", {tf: round(float(np.maximum(0.3 * lev[lev.tf == tf].atr_pips, 0.6).median()), 2) for tf in tfs})
    ln = tr[tr.kind.isin(LINE)]
    print("-- LINES", len(ln), "objects", ln.object_id.str.split("#").str[0].nunique())
    print(" gen:", ln.ln_gen.value_counts().to_dict())
    print(" duration(anchor distance bars):", q(ln.ln_duration), "| <15", pct(ln.ln_duration < 15), "<20", pct(ln.ln_duration < 20), "<30", pct(ln.ln_duration < 30), ">=100", pct(ln.ln_duration >= 100))
    for gen in ("OWNER", "P3"):
        g = ln[ln.ln_gen == gen]
        print(f"  {gen} n={len(g)} duration {q(g.ln_duration)} touches: 2:{pct(g.ln_touches==2)} 3:{pct(g.ln_touches==3)} >=4:{pct(g.ln_touches>=4)} | body_viol>0 {pct(g.ln_body_viol>0)} >=5 {pct(g.ln_body_viol>=5)} >=10 {pct(g.ln_body_viol>=10)} viol/duration>=20% {pct(g.ln_body_viol/g.ln_duration>=0.2)}")
    print(" body_viol:", q(ln.ln_body_viol), "| >0", pct(ln.ln_body_viol > 0), ">=5", pct(ln.ln_body_viol >= 5), ">=10", pct(ln.ln_body_viol >= 10), "viol>=20% of duration", pct(ln.ln_body_viol / ln.ln_duration >= 0.2))
    print(" since last anchor bars:", q(ln.ln_since_anchor), "| >duration", pct(ln.ln_since_anchor > ln.ln_duration), ">2x duration", pct(ln.ln_since_anchor > 2 * ln.ln_duration), ">=100", pct(ln.ln_since_anchor >= 100))
    print(" |slope| ATR/bar:", q(ln.ln_slope_atr.abs()), "| <0.01 (ほぼ水平)", pct(ln.ln_slope_atr.abs() < 0.01), ">0.2", pct(ln.ln_slope_atr.abs() > 0.2))
    print(" t_obj_gen (re-used after break) >=1:", pct(ln.t_obj_gen >= 1), ">=2", pct(ln.t_obj_gen >= 2))
    for kind in LINE:
        g = ln[ln.kind == kind]
        print(f" {kind} n={len(g)} touch_events 0:{pct(g.t_touch_events==0)} 1:{pct(g.t_touch_events==1)} >=3:{pct(g.t_touch_events>=3)} | close-dist ATR {q(g.close_dist_atr)} >1ATR {pct(g.close_dist_atr>1)} >2ATR {pct(g.close_dist_atr>2)}")
    # unique line objects
    u = ln.assign(base=ln.object_id.str.split("#").str[0]).drop_duplicates("base")
    print(" UNIQUE lines:", len(u), "duration<20", pct(u.ln_duration < 20), "<30", pct(u.ln_duration < 30), "viol>0", pct(u.ln_body_viol > 0), "viol>=5", pct(u.ln_body_viol >= 5), "viol>=10", pct(u.ln_body_viol >= 10), "touches==2", pct(u.ln_touches == 2), "touches==3", pct(u.ln_touches == 3))
    cv = tr[tr.kind == "CV_BREAK"]
    print("-- CV", len(cv))
    print(" overlap bars:", q(cv.cv_n_ov), "<30", pct(cv.cv_n_ov < 30), "| ratio", q(cv.cv_ratio), "<0.3", pct(cv.cv_ratio < 0.3), "| width ATR at break", q(cv.cv_width_atr), "<1ATR", pct(cv.cv_width_atr < 1), "<0.5", pct(cv.cv_width_atr < 0.5), ">5ATR", pct(cv.cv_width_atr > 5))
    print(" to_apex bars:", q(cv.cv_to_apex), "| body_viol>0", pct(cv.ln_body_viol > 0), ">=5", pct(cv.ln_body_viol >= 5), "| close-dist ATR", q(cv.close_dist_atr), ">1", pct(cv.close_dist_atr > 1), "| break up", pct(cv.cv_break_up == 1))
    pn = tr[tr.kind == "PN_BREAK"].copy()
    print("-- PN", len(pn), pn.pn_type.value_counts().to_dict())
    print(" width bars:", q(pn.pn_width_bars), "<8", pct(pn.pn_width_bars < 8), "<12", pct(pn.pn_width_bars < 12), "<20", pct(pn.pn_width_bars < 20), ">=100", pct(pn.pn_width_bars >= 100))
    print(" height ATR:", q(pn.pn_height_atr), "<1.5", pct(pn.pn_height_atr < 1.5), "<2", pct(pn.pn_height_atr < 2), "<3", pct(pn.pn_height_atr < 3))
    nh = pn[~pn.pn_type.isin(["HS", "IHS"])]
    print(" (double/triple) peak diff ATR:", q(nh.pn_peak_diff_atr), "| diff/height>=0.25", pct(nh.pn_peak_diff_atr / nh.pn_height_atr >= 0.25), ">=0.33", pct(nh.pn_peak_diff_atr / nh.pn_height_atr >= 0.33))
    print(" late", pct(pn.pn_late == 1), "| since_conf", q(pn.pn_since_conf), "==0", pct(pn.pn_since_conf == 0), ">=24", pct(pn.pn_since_conf >= 24), "| break_thr==0 (わずかな抜け)", pct(pn.pn_break_thr == 0), "| close-dist ATR", q(pn.close_dist_atr), ">1", pct(pn.close_dist_atr > 1))
    # prior trend / is it at an extreme?  + shoulder symmetry (time)
    nott = []; nomove = []
    for r in pn.itertuples():
        t_, o_, h_, l_, c_ = B["bars"][(ds, r.tf)]
        i0, i1 = (int(x) for x in r.object_id.split("|")[1:3])
        top = r.side == "SHORT"; a = max(0, i0 - 100)
        if i0 - a < 20: continue
        if top:
            ext = h_[i0:i1 + 1].max(); nott.append(h_[a:i0].max() > ext)
            nomove.append((ext - l_[a:i0].min()) < 2 * (ext - r.level_price))
        else:
            ext = l_[i0:i1 + 1].min(); nott.append(l_[a:i0].min() < ext)
            nomove.append((h_[a:i0].max() - ext) < 2 * (r.level_price - ext))
    nott = np.array(nott); nomove = np.array(nomove)
    print(" 型の頂点が直前100本の最高値(最安値)でない:", pct(nott), "| 直前100本の上げ幅(下げ幅)が型の高さの2倍未満:", pct(nomove))
    lv = tr[tr.kind == "LEGACY_VOTE"]; print("-- LV", len(lv))
