"""round5 の 24 場面の「入る所」を、判断の足までの値だけで測る。勝ち負けは計算しない(判断の足より後の足は読まない)。
使い方: python research_pdca/entry_research/measure_our_scenes.py  → our_measures.csv
"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "research_pdca/triple2/code"))
sys.path.insert(0, str(REPO / "research_pdca/triple2_draft/code_round5"))
import pandas as pd
from common import Params, load_bars

P = Params()
B = load_bars(P)
M5, H4 = B["M5"], B["H4"]
pic = pd.read_csv(REPO / "research_pdca/triple2_draft/round5/pictures.csv", encoding="utf-8-sig")
sc = pd.read_csv(REPO / "research_pdca/triple2_draft/round4/ai_off_scenes.csv", encoding="utf-8-sig").set_index("scene_id")
rows = []
for _, p in pic.iterrows():
    r = sc.loc[p.scene_id]
    t = int(r.decision_i); short = r.side == "short"; sg = -1 if short else 1
    pts, nk = json.loads(r.points), json.loads(r.neck_points)
    allp = pts + nk
    i0, i1 = min(i for i, _ in allp), max(i for i, _ in allp)
    ext = max(v for _, v in pts) if short else min(v for _, v in pts)      # 型の一番外
    inner = min(v for _, v in nk) if short else max(v for _, v in nk)
    pat = abs(ext - inner) * 100
    wave = abs(r.fib_start - r.fib_end) * 100
    b50 = (r.fib_382 + r.fib_618) / 2
    blo, bhi = sorted([b50, r.fib_618])
    e = r.entry
    dband = 0 if blo <= e <= bhi else min(abs(e - blo), abs(e - bhi)) * 100
    side_band = "中" if blo <= e <= bhi else ("帯に届く前" if (e < blo if short else e > bhi) else "帯を越えた")
    neck_t = r.neck_y0 + r.neck_slope * (t - r.neck_x0)
    past = (neck_t - e) * 100 if short else (e - neck_t) * 100            # +は線を抜けた先
    # 型の前の5分足(絵と同じ窓、型の最初の点より前 105 本まで)
    first = min(t - 119, i0 - 15)
    pre = M5.iloc[first:i0]
    win = M5.iloc[first:t + 1]
    prior_ext = pre.h.max() if short else pre.l.min()
    gap_prior = (prior_ext - ext) * 100 if short else (ext - prior_ext) * 100   # +は型より外に前の山(谷)がある
    leg0 = pre.l.min() if short else pre.h.max()
    leg = abs(ext - leg0) * 100                                             # 型に入る前の5分足の動き
    d = M5.iloc[t]
    body = abs(d.c - d.o) * 100; rng = (d.h - d.l) * 100
    stop_in = (r.stop < ext) if short else (r.stop > ext)
    # 4時間足(確定した足だけ h4_j まで)
    j = int(r.h4_j)
    h = H4.iloc[int(r.fib_end_h4):j + 1]
    inband = int(((h.c >= blo) & (h.c <= bhi)).sum())
    last3 = (H4.c.iloc[j] - H4.c.iloc[j - 3]) * 100 * (-sg)                 # +は建てる向きと逆へ動いた
    retr_ext = h.h.max() if short else h.l.min()
    ext_age = j - int((h.h.idxmax() if short else h.l.idxmin()))            # 戻りの一番深い所から何本たったか
    retr_max = abs(retr_ext - r.fib_end) / abs(r.fib_start - r.fib_end) * 100
    jst = pd.Timestamp(r.decision_close_utc) + pd.Timedelta("9h")
    rows.append(dict(
        number=p.number, scene_id=p.scene_id, stream=p.stream, kind=r.entry_kind, side=p.side, pattern=r.pattern,
        time_japan=jst.strftime("%Y-%m-%d %H:%M"), weekday=jst.day_name()[:3],
        entry=e, stop=r.stop, target=r.target,
        pattern_pips=round(pat, 1), pattern_bars=i1 - i0, pattern_minutes=(i1 - i0) * 5,
        wave_pips=round(wave), wave_h4_bars=int(r.fib_end_h4 - r.fib_start_h4),
        pattern_over_wave_pct=round(pat / wave * 100, 1), pattern_over_atr4=round(pat / r.atr4_pips, 2),
        atr5_pips=r.atr5_pips, atr4_pips=r.atr4_pips,
        pre_leg_5m_pips=round(leg, 1), pattern_over_pre_leg_pct=round(pat / leg * 100) if leg > 0 else None,
        prior_extreme_beyond_pattern_pips=round(gap_prior, 1),
        bars_break_to_entry=t - int(r.break_i), entry_past_neck_pips=round(past, 1),
        entry_past_neck_over_pattern_pct=round(past / pat * 100),
        entry_bar_range_pips=round(rng, 1), entry_bar_body_over_atr5=round(body / r.atr5_pips, 2),
        retrace_at_entry_pct=round(abs(e - r.fib_end) / abs(r.fib_start - r.fib_end) * 100, 1),
        band_lo=round(blo, 3), band_hi=round(bhi, 3), band_width_pips=round((bhi - blo) * 100, 1),
        entry_to_band_pips=round(dband, 1), entry_vs_band=side_band,
        retrace_deepest_pct=round(retr_max, 1), h4_bars_since_deepest=ext_age,
        h4_closes_in_band=inband, h4_last3_against_pips=round(last3, 1),
        h4_last3_against_over_atr4=round(last3 / r.atr4_pips, 2),
        stop_pips=round(abs(r.stop - e) * 100, 1), stop_over_atr5=round(abs(r.stop - e) * 100 / r.atr5_pips, 1),
        stop_inside_pattern=bool(stop_in), pattern_extreme=ext,
        target_pips=round(abs(r.target - e) * 100, 1), target_over_stop=round(abs(r.target - e) / abs(r.stop - e), 1),
        target_over_pattern=round(abs(r.target - e) * 100 / pat, 1),
        target_in_picture=bool(p.target_line_in_picture),
        flip_lo=r.flip_lo, flip_hi=r.flip_hi,
        entry_to_flip_pips=None if pd.isna(r.flip_lo) else (0 if r.flip_lo <= e <= r.flip_hi else round(min(abs(e - r.flip_lo), abs(e - r.flip_hi)) * 100, 1)),
        csv_reason_flip=bool(r.reason_flip), csv_combo=r.combo))
out = pd.DataFrame(rows)
out.to_csv(HERE / "our_measures.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 400); pd.set_option("display.max_columns", 60); pd.set_option("display.max_rows", 100)
print(out[["number","kind","side","time_japan","weekday","pattern_pips","pattern_bars","pattern_over_wave_pct","wave_pips","wave_h4_bars","pre_leg_5m_pips","pattern_over_pre_leg_pct","prior_extreme_beyond_pattern_pips"]].to_string(index=False))
print(out[["number","bars_break_to_entry","entry_past_neck_pips","entry_past_neck_over_pattern_pct","entry_bar_range_pips","entry_bar_body_over_atr5","retrace_at_entry_pct","band_width_pips","entry_to_band_pips","entry_vs_band","retrace_deepest_pct","h4_bars_since_deepest","h4_closes_in_band","h4_last3_against_pips","h4_last3_against_over_atr4"]].to_string(index=False))
print(out[["number","stop_pips","stop_over_atr5","stop_inside_pattern","target_pips","target_over_stop","target_over_pattern","target_in_picture","entry_to_flip_pips","csv_reason_flip","csv_combo"]].to_string(index=False))
