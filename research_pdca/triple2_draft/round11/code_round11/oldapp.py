"""round11: 前のアプリ(test_rr)の認識を、そのままのコードで round10 の場面に当てる。
判断の足で閉じた足まで(end <= 判断の時刻)しか渡さない。成績は計算しない。
使い方: PYTHONDONTWRITEBYTECODE=1 python oldapp.py
"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent
os.environ.setdefault("TRIPLE2_CACHE", "/tmp/claude-0/s/297670254253/scratchpad/round10_cache")
sys.path.insert(0, str(HERE.parents[1] / "code_round10"))
sys.path.insert(0, "/home/user/youiti0925/test_rr")   # 前のアプリ(読むだけ)

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

import finder as F
from src.fx.chart_patterns import detect_patterns
from src.fx.chart_reconstruction import SCALES
from src.fx.masterclass_dow import build_dow_structure_review
from src.fx.pattern_shape_review import build_pattern_shape_review
from src.fx.patterns import analyse, detect_swings
from src.fx.risk import atr as old_atr
from src.fx.waveform_encoder import encode_wave_skeleton

TOL = 3          # 同じ山谷とみなす本数(前のアプリの山谷の見る幅と同じ3本。AIの仮定)
NECK_ATR = 0.5   # 首の値段が同じとみなす幅(AIの仮定)
MAXBARS = 1000   # 前のアプリの一番長い窓
BUY_KINDS = ("double_bottom", "inverse_head_and_shoulders")
SELL_KINDS = ("double_top", "head_and_shoulders")
LOWPART = {"double_bottom": ("first_bottom", "second_bottom"), "double_top": ("first_top", "second_top"),
           "inverse_head_and_shoulders": ("head", "right_shoulder"), "head_and_shoulders": ("head", "right_shoulder")}
NECKPART = {"double_bottom": "neckline_peak", "double_top": "neckline_trough",
            "inverse_head_and_shoulders": "neckline_left_peak", "head_and_shoulders": "neckline_left_trough"}


def window(full, t):
    d = full[full.end <= t].tail(MAXBARS)
    w = d[["o", "h", "l", "c"]].rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})
    w.index = pd.DatetimeIndex(d.t).tz_localize("UTC")
    w["volume"] = 0
    return w, int(d.index[0])          # 窓の先頭の、全体での番号


def old_view(w, base):
    a = float(old_atr(w, period=14).iloc[-1])
    hs, ls = detect_swings(w, lookback=3)
    raw = [(base + s.index, s.kind, s.price) for s in hs + ls]
    sk, piv = {}, {}
    for name, n in SCALES.items():
        if len(w) < n:
            continue
        sk[name] = encode_wave_skeleton(w.iloc[-n:], scale=name, atr_value=a)
        off = base + len(w) - n
        piv[name] = [(off + p.index, p.kind, p.price) for p in sk[name].pivots]
    best = build_pattern_shape_review(sk).to_dict().get("best_pattern") or {}
    return a, raw, piv, best


def near(points, i, kind):
    """同じ向き(H/L)で TOL 本以内の前のアプリの点。無ければ None。"""
    c = [p for p in points if p[1] == kind and abs(p[0] - i) <= TOL]
    return min(c, key=lambda p: abs(p[0] - i)) if c else None


def scenes():
    out = []
    for name, n in (("L0", None), ("L1", 30)):
        s = pd.read_csv(OUT.parent / f"round10/scenes_{name}.csv", encoding="utf-8-sig")
        s["time"] = pd.to_datetime(s.time)
        s = s.sort_values(["time", "kind"]).drop_duplicates("scene").reset_index(drop=True)
        if n:
            s = s.iloc[[i * len(s) // n for i in range(n)]]     # 時刻順に等間隔で30
        out += list(s.itertuples())
    return out


def main():
    bars = F.all_bars(F.params())
    rows, pics = [], []
    for r in scenes():
        wave_tf, entry_tf = F.LADDERS[r.ladder][:2]
        t = r.time
        W, E = bars[wave_tf], bars[entry_tf]
        assert int(E.end.searchsorted(t, side="right")) - 1 == r.i     # 判断の足が一致
        ww, wb = window(W, t)
        ew, eb = window(E, t)
        assert ew.index[-1] == pd.Timestamp(E.t.iloc[r.i]).tz_localize("UTC")
        wa, wraw, wpiv, wbest = old_view(ww, wb)
        ea, eraw, epiv, ebest = old_view(ew, eb)
        long = r.side == "long"
        first, second = ("L", "H") if long else ("H", "L")

        trend = build_dow_structure_review(visible_df=ww).get("trend", "UNKNOWN")
        # 波の端は入る足の時刻で決まる。上の足の番号にする
        end_w = int(W.end.searchsorted(E.end.iloc[r.end_i], side="left"))
        we, _ = window(W, min(t, W.end.iloc[min(end_w + 3, len(W) - 1)]))
        trend_end = build_dow_structure_review(visible_df=we).get("trend", "UNKNOWN")
        pts_new = {"wave_start": (r.wave_start_h4, first, r.wave_start, "w"), "wave_end": (end_w, second, r.wave_end, "w"),
                   "low": (r.low_i, first, r.low, "e"), "neck": (r.neck_i, second, r.neck, "e")}
        row = dict(ladder=r.ladder, scene=r.scene, time=str(t), side=r.side, old_dow=trend,
                   dir_same=trend == ("UP" if long else "DOWN"), dir_opposite=trend == ("DOWN" if long else "UP"),
                   dow_at_wave_end=trend_end, has_medium="medium" in wpiv, wave_bars=len(ww), dir_same_at_wave_end=trend_end == ("UP" if long else "DOWN"))
        for key, (i, kind, price, which) in pts_new.items():
            raw, piv = (wraw, wpiv) if which == "w" else (eraw, epiv)
            row[key + "_raw"] = near(raw, i, kind) is not None
            hit = [s for s, p in piv.items() if near(p, i, kind)]
            row[key + "_skel"] = bool(hit)
            row[key + "_skel_scales"] = "/".join(hit)

        for key, (i, kind, price, which) in pts_new.items():
            raw, piv, n_end = (wraw, wpiv, wb + len(ww)) if which == "w" else (eraw, epiv, eb + len(ew))
            span = range(max(n_end - 300, 0), n_end)
            skel = [p for v in piv.values() for p in v]
            row[key + "_chance_raw"] = np.mean([near(raw, j, kind) is not None for j in span])
            row[key + "_chance_skel"] = np.mean([near(skel, j, kind) is not None for j in span])

        # 型(入る足): 前のアプリの「形の照合」の一番
        kind = ebest.get("kind", "")
        row.update(old_kind=kind, old_status=ebest.get("status"), old_scale=ebest.get("scale"),
                   old_score=round(ebest.get("shape_score", 0), 3), old_side=ebest.get("side_bias"))
        row["pat_dir"] = kind in (BUY_KINDS if long else SELL_KINDS)
        part_idx, neck_price, low_place, neck_place = [], None, False, False
        if ebest:
            n = SCALES[ebest["scale"]]
            off = eb + len(ew) - n
            mp = ebest.get("matched_parts") or {}
            part_idx = [(k, off + v) for k, v in mp.items() if v is not None]
            if row["pat_dir"]:
                low_place = any(mp.get(p) is not None and abs(off + mp[p] - r.low_i) <= TOL for p in LOWPART[kind])
                v = mp.get(NECKPART[kind])
                if v is not None:
                    j = off + v
                    neck_price = float(E.l.iloc[j] if not long else E.h.iloc[j])
                    neck_place = abs(neck_price - r.neck) <= NECK_ATR * ea
        row.update(pat_low_place=low_place, pat_neck_place=neck_place, pat_same=row["pat_dir"] and low_place and neck_place)

        # 型(入る足): 前のアプリの patterns.analyse(ダブル/トリプルの規則)
        a = analyse(ew, lookback=3)
        row.update(rule_pattern=a.detected_pattern or "", rule_neck=a.neckline, rule_broken=bool(a.neckline_broken))
        ok_dir = (a.detected_pattern or "").startswith("DOUBLE_BOTTOM" if long else ("DOUBLE_TOP", "TRIPLE_TOP"))
        row["rule_same"] = bool(ok_dir and a.neckline is not None and abs(a.neckline - r.neck) <= NECK_ATR * ea)
        row["rule_dir"] = bool(ok_dir)
        # 型(入る足): もう一つの型探し(chart_patterns。首を抜けた形だけを選ぶ)
        sel = detect_patterns(ew, atr_value=ea, last_close=float(ew.close.iloc[-1])).selected_patterns_top5
        c = sel[0] if sel else None
        row.update(cp_kind=c.kind if c else "", cp_side=c.side_bias if c else "", cp_neck=c.neckline if c else None)
        row["cp_dir"] = bool(c and c.side_bias == ("BUY" if long else "SELL"))
        row["cp_same"] = bool(row["cp_dir"] and c.neckline is not None and abs(c.neckline - r.neck) <= NECK_ATR * ea)
        rows.append(row)
        pics.append(dict(r=r, end_w=end_w, wpiv=wpiv, epiv=epiv, part_idx=part_idx, row=row))
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "oldapp.csv", index=False, encoding="utf-8-sig")
    for lad, g in d.groupby("ladder"):
        print("==", lad, len(g))
        print({c: int(g[c].sum()) for c in g.columns if g[c].dtype == bool})
        print("dow", g.old_dow.value_counts().to_dict())
        print("shape", g.old_kind.value_counts().to_dict(), "status", g.old_status.value_counts().to_dict(), "scale", g.old_scale.value_counts().to_dict())
        print("score min/med", g.old_score.min(), g.old_score.median(), "rule", g.rule_pattern.value_counts().to_dict())
        print("cp", g.cp_kind.value_counts().to_dict(), "side", g.cp_side.value_counts().to_dict())
        print("all4 skel", int((g.wave_start_skel & g.wave_end_skel & g.low_skel & g.neck_skel).sum()))
    ch = [c for c in d.columns if "_chance_" in c]
    print(d.groupby("ladder")[ch].mean().T.round(2).to_string())
    pictures(bars, d, pics)


FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
OLD_C, NEW_C = "#e06000", "#1457c8"


def draw(E, t, lo, old, new, title, sub, fname, freq_label):
    """灰色の足(判断の足まで)。old/new = [(全体の番号, 値段, 名前)]。"""
    hi = int(E.end.searchsorted(t, side="right"))
    d = E.iloc[lo:hi]
    x = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(8, 7), dpi=110)
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.8)
    up = d.c.values >= d.o.values
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values, width=0.7,
           color=np.where(up, "#ffffff", "#b4b4b4"), edgecolor="#999999", lw=0.5)
    for pts, col, mk, size, lab in ((old, OLD_C, "o", 90, "前のアプリ"), (new, NEW_C, "D", 80, "今の探し方")):
        pts = [p for p in pts if p[0] >= lo]
        if not pts:
            continue
        ax.scatter([p[0] - lo for p in pts], [p[1] for p in pts], s=size, marker=mk, color=col, zorder=4, label=lab)
        for i, v, name in pts:
            if name:
                ax.annotate(name, (i - lo, v), textcoords="offset points", xytext=(0, 9 if col == NEW_C else -17),
                            ha="center", color=col, fontsize=13, zorder=5)
    ax.margins(y=0.08)
    ax.set_xticks([])
    fig.suptitle(title, fontsize=24, y=0.975)
    ax.set_title(sub, fontsize=12)
    ax.set_xlabel(f"{freq_label}　右端が判断の時(日本時間 {(t + pd.Timedelta('9h')):%Y-%m-%d %H:%M})", fontsize=11)
    ax.legend(loc="best", fontsize=12)
    fig.tight_layout()
    fig.savefig(OUT / fname)
    plt.close(fig)


def pictures(bars, d, pics):
    font_manager.fontManager.addfont(FONT)
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    used = set()

    def first(cond):     # 決まり: 4時間足の段で、時刻が一番早いもの(同じ場面は使わない)
        for p in pics:
            k = (p["row"]["ladder"], p["row"]["scene"])
            if k[0] == "L0" and k not in used and cond(p["row"]):
                used.add(k)
                return p

    H = bars["H4"]
    # 1 向き
    p = first(lambda x: x["dir_opposite"])
    r, row = p["r"], p["row"]
    ww, wb = window(H, r.time)
    hs, ls = detect_swings(ww)
    sw = sorted(hs + ls, key=lambda s: s.index)[-6:]
    old = [(wb + s.index, s.price, "山" if s.kind == "H" else "谷") for s in sw]
    new = [(r.wave_start_h4, r.wave_start, "波の始め"), (p["end_w"], r.wave_end, "波の終わり")]
    jp = {"UP": "上げ", "DOWN": "下げ"}
    draw(H, r.time, max(r.wave_start_h4 - 30, 0), old, new, "向きが反対",
         f"前のアプリ:{jp[row['old_dow']]}(直近の小さい山と谷)　今:{'上げ' if r.side == 'long' else '下げ'}(大きい波)",
         "oldapp_1_direction.png", "4時間足")
    # 2 山谷
    p = first(lambda x: not x["wave_start_skel"] and x["has_medium"])
    r, row = p["r"], p["row"]
    scale = "medium"
    old = [(i, v, "") for i, _, v in p["wpiv"][scale]]
    new = [(r.wave_start_h4, r.wave_start, "波の始め"), (p["end_w"], r.wave_end, "波の終わり")]
    lo = max(min(r.wave_start_h4, p["wpiv"][scale][0][0]) - 15, 0)
    draw(H, r.time, lo, old, new, "波の始めが無い", "前のアプリは直近の12点だけ残すので、大きい波の始めが消える",
         "oldapp_2_swing.png", "4時間足")
    # 3 型
    p = first(lambda x: x["old_side"] == ("SELL" if x["side"] == "long" else "BUY"))
    r, row = p["r"], p["row"]
    E = bars["M15"]
    ja = {"first_top": "山1", "second_top": "山2", "first_bottom": "谷1", "second_bottom": "谷2", "neckline_trough": "首",
          "neckline_peak": "首", "left_shoulder": "左肩", "head": "頭", "right_shoulder": "右肩", "breakout": "抜け"}
    pv = {i: v for i, _, v in p["epiv"][row["old_scale"]]}
    old, seen = [], {}
    for name, i in p["part_idx"]:
        seen.setdefault(i, []).append(ja.get(name, ""))
    for i, names in seen.items():
        old.append((i, pv[i], "・".join(dict.fromkeys(n for n in names if n))))
    new = [(r.low_i, r.low, "戻りの端" if r.side == "short" else "押しの端"), (r.neck_i, r.neck, "首")]
    lo = max(min([i for i, _, _ in old] + [r.neck_i]) - 25, 0)
    shape = {"double_top": "天井2つ(下げの形)", "double_bottom": "底2つ(上げの形)", "bullish_flag": "上げの旗", "bearish_flag": "下げの旗",
             "rising_wedge": "上向きの先細り(下げの形)", "falling_wedge": "下向きの先細り(上げの形)", "descending_triangle": "下げの三角",
             "ascending_triangle": "上げの三角", "head_and_shoulders": "三尊(下げの形)",
             "inverse_head_and_shoulders": "逆三尊(上げの形)"}[row["old_kind"]]
    draw(E, r.time, lo, old, new, "形の向きが反対",
         f"前のアプリ:{shape}　今:{'売り' if r.side == 'short' else '買い'}", "oldapp_3_pattern.png", "15分足")
    print("pictures", [(k) for k in used])


if __name__ == "__main__":
    main()
