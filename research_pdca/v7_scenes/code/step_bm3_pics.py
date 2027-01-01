"""実験。観測専用 / READY通知不可 / 売買未使用。手順BM3: FINAL32 の「先に見る12」の絵。A=チャート、B=45項目の○×と元の数。入る時刻より前に閉じた足だけ。勝ち負けは出さない。
最後の20は読まない。python -B step_bm3_pics.py DIR(三角の pickle) [id ...]"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("bm2pr", HERE / "code/step_be_rows.py")
TB = _load("bm2pt", HERE / "code/step_be_table.py")
BU = _load("bm2pbu", HERE / "code/step_bu_neck.py")
K3 = _load("bm3pk3", HERE / "code/step_bi3_table.py")
S, read, np, pd, M, I = B.S, B.read, B.np, B.pd, B.M, B.I
TAB = HERE / "tables"
OUT = ROOT / "docs/research/v7_scenes/step_bm3"
IDS = "X1664 X0407 R0317 X0601 X1684 R0622 X3268 X0551 X4932 X6354 BL0023 BL0234".split()      # FINAL32 の先に見る12
JST = np.timedelta64(9, "h")
TFN = dict(D="日足", H4="4時間足", H1="1時間足", M15="15分足", M5="5分足", M1="1分足")
TFID = {"5分足": "M5", "15分足": "M15", "1時間足": "H1"}


def table(name):
    return pd.read_csv(TAB / name.replace("{p}", "halfyear"), comment="#", dtype=str, keep_default_na=False)


def rows_of(i, names):
    out = {}
    for n in names:
        for f in ([n.replace("{p}", p) for p in ("halfyear", "2y_extra")] if "{p}" in n else [n]):
            t = table(f)
            g = t[t.id == i]
            if len(g): out.update({k: v for k, v in g.iloc[0].to_dict().items() if v != "" or k not in out})
    return out


LINE_FILES = ["items45_{p}.csv.gz", "step_be_{p}.csv.gz", "step_bh_table.csv.gz", "step_bg2_table.csv.gz", "step_bs_k06.csv.gz", "step_ba2_{p}.csv.gz", "step_ba3_{p}.csv.gz", "step_ba5_t10.csv.gz",
              "step_bf3_table.csv.gz", "step_bf5_table.csv.gz", "step_bd_table.csv.gz", "step_bd3_table.csv.gz", "step_bb6_rows.csv.gz", "step_bi_table.csv.gz", "step_bi2_table.csv.gz",
              "step_bi3_table.csv.gz", "step_bt_k14.csv.gz", "step_bs_k40.csv.gz", "step_bu_neck.csv.gz", "step_bm_derived.csv.gz", "step_bm2_derived.csv.gz", "step_bm2_items.csv.gz", "step_bm3_derived.csv.gz", "step_bm3_items.csv.gz"]


def sources(i, folder):
    if not i.startswith("BL"): return rows_of(i, LINE_FILES)
    v = rows_of(i, ["step_bn_items.csv.gz", "step_bn_items2.csv.gz"])
    X = {}
    for f in Path(folder).glob("tri_*of2.pkl"): X.update(pickle.loads(f.read_bytes()))
    x = X[i]; v.update({k: str(q) for k, q in x.items() if k not in ("facts", "run1")})
    v.update(rows_of(i, ["step_bm2_items_tri.csv.gz", "step_bl_tri.csv.gz", "step_bm3_items_tri.csv.gz"]))
    t = table("step_bl_tri.csv.gz"); v.update({"tri_" + k: q for k, q in t[t.id == i].iloc[0].to_dict().items()})
    v["_facts"] = x["facts"]
    return v


OK_ = "○"


def notes(v, tri, e):
    """項目 -> 元の数を短く。v = 元の表の列を1つにした dict。"""
    g = lambda k, d="-": v.get(k) or d
    why = lambda k, n=70: (v.get(k + "_why") or "")[:n]
    q = {}
    q["K01"] = f"金利{g('k01_rate')} 中銀{g('k01_cb')} 為替{g('k01_fx')} リスク{g('k01_risk')}" if "k01_rate" in v else why("K01")
    q["K02"] = "指標・発言の予定に重ならないか(直した列 K02_2y)"; q["K03"] = why("K03", 60)
    q["K05"] = f"K05_2y={g('K05_2y')} 発言の列={g('K05_announced')}"
    q["K06"] = g("K06_text")
    q["K07"] = why("K07"); q["K08"] = f"日足の流れ{g('k08_d_flow')}形{g('k08_d_shape')} 4時間の流れ{g('k08_h4_flow')}形{g('k08_h4_shape')}" if "k08_d_flow" in v else why("K08")
    q["K09"] = f"届いた線 {g('K09_name')} {g('K09_px', '')} ({g('K09_bars_ago')}本前の5分足)" if v.get("K09_name") else "戻りの先から今までに、上の足の線にも帯にも届いていない"
    q["K10"] = f"先の壁まで{g('K10s_wall_pips')}pips({g('K10s_wall_src')} {g('K10s_wall_px')}) 場面の足ATR{g('K10s_atr_tf_pips')}×3以内なら×" if "K10s_wall_pips" in v else why("K10")
    q["K13"] = "週{} 日{} 4h{} 1h{} 15分{} 5分{}".format(*(g("k13_" + k) for k in ("w", "d", "h4", "h1", "m15", "m5")))
    q["K14"] = f"場面の足の押し安値/戻り高値{g('k14_scene_px')} 終値で{g('k14_scene_dist_pips')}pips手前" if v.get("k14_scene_dist_pips") else f"場面の足の押し安値/戻り高値{g('k14_scene_px')}(終値で割ったら×)"
    q["K15"] = f"形{g('K15_shape')} 一区切り{g('K15_leg')}(5分足の流れ)"
    q["K17"] = g("K17_text")[:78] if v.get("K17") == OK_ else why("K17", 60)
    q["K18"] = why("K18", 60)
    q["K20"] = f"足した条件で消える線 {g('k20_lost_true')}本(絵の薄い灰色)"
    q["K22"] = f"{g('K22_by', 'どちらでもない')}で{g('K22')}。斜め{g('k22_slant_dist_atr5', '線なし')}ATR 水平{g('k22_horizontal_dist_atr5')}ATR(斜めは2ATR以内)"
    q["K23"] = (why("K23", 66) or "抜けた側が平らな三角の時だけ")
    q["K24"] = (f"【照らし中BV】戻り{g('k24_touch_t')[11:16]} 反転の足{g('k24_reject3_wick05_first_t')[11:16] if v.get('k24_reject3_wick05_first_t') else 'なし'}(UTC)" if not tri else "【照らし中BV】" + why("K24", 50))
    q["K25"] = f"型の名前(高さの10%以内だけ平ら)={g('pattern_name', 'なし')}" + ("" if tri else "。入る向きの線が抜けたか")
    q["K27"] = f"ため比{g('k27_squeeze_ratio_10')}(実体の比{g('k27_squeeze_body_10_ratio')}) 他の損切り{g('k27_stops_other_n')} 上の足の向き{g('k27_dir_brk')} そろい{g('k27_n10')}/3"
    q["K28"] = "【照らし中BV】" + why("K28", 58)
    q["K29"] = f"帯・型・役割の線がそろうか(近い版={g('k29_now_h4')})" if not tri else why("K29", 60)
    nbc = f"型と役割の軸{g('k30_BC')}個 + " if "k30_BC" in v else ""
    q["K30"] = f"{nbc}戻り50%到達{g('k31C_reach50_fix')} = {g('k30C_n')}個(2個以上○)"
    q["K31"] = f"流れ{g('k31C_start_px')}→{g('k31C_end_px')} 戻り{g('k31C_depth_fix')} ({g('k31C_state')})。0.50〜0.618で○"
    q["K33"] = ("三角の線を終値で抜けた" if tri or g("K25_own_tri", "") else f"首の型={g('neck_name', 'なし')} はっきりした形(端={g('neck_extreme')} 頭={g('neck_head')}) 前={g('K33_name_only')}")
    q["K34"] = f"横ばいの実体{g('k34_mid_body_atr')}ATR 本数{g('k34_mid_bars')}"
    q["K36"] = f"役割の線 帯{g('C_lo', 'なし')}〜{g('C_hi', '')}" if not tri else why("K36", 60)
    q["K38"] = f"名前={g('K38_name', g('pattern_name', 'なし'))} 首の型: 一番高い/安い={g('neck_is_extreme')} 頭の出={g('neck_head_out')} 前の名前={g('K38_name_prev')}"
    q["K39"] = "線引きが未決(付けられない)"
    q["K40"] = (f"{g('K40_candle_tf')}{g('K40_candle_t')[11:16]}UTC {g('K40_candle_name')} 帯={g('K40_zone_kind')}{g('K40_zone_lo')}〜{g('K40_zone_hi')}" if v.get("K40_candle_t") else "上の足の帯に重なる反転の足が無い")
    q["K41"] = f"{g('K41_source')}: {g('K41_name')}"
    q["K42"] = f"確認の足の実体 最大{g('k42_max_body_atr')}ATR(抜け以後。1ATR以上で○)"
    q["K43"] = "【照らし中BV】" + why("K43", 60)
    q["K44"] = why("K44", 60); q["K45"] = f"直した読み={g('k45_state_verdict')} MACDゼロ{g('k45_macd_zero')}交差{g('k45_macd_cross')}棒{g('k45_macd_hist')}"
    if tri:
        f = v["_facts"]["facts"]
    q["K52"] = f"損切り s6 {g('s6_px', g('BL_stop_px'))}・利確 t10 {g('t10_px', g('target_t10', g('BL_t10_px')))} が両方ある"
    q["K53"] = f"【照らし中BV】印:損切りが直近の一番{'高い' if e['side'] == '売り' else '安い'}値{g('stop_recent_ext')}より内側={g('stop_inside_recent')}"
    q["K54"] = f"【照らし中BV】使った山谷 {g('K54_swing_px')} の外に置く"
    q["K56"] = f"行の値段の倍率{g('rr_s6_t10')} / 入る値段の倍率{e['倍率']}(2倍以上)" if not tri else why("K56", 70)
    q["K57"] = f"利確の根拠={g('t10_src', e.get('t10_src', 'チャートの線か1円'))}"
    q["K59"] = "数えた後"
    q["K29"] = f"帯が近い(K31)・首(はっきりした形)か型の線・役割の帯が近いの3つ。前の答え={g('K29_bm2')}"
    q["K36"] = f"別の読み(比べる列): 場面の線だけ={g('K36_bz', 'なし')} 離れた物も○={g('K36_flip_only', 'なし')}"
    q["K56"] = f"2倍以上か。スプレッド込みの印={g('K56_spread', '主の行でない')}"
    if not tri:
        u = rows_of(v["id"], ["step_bb6_rows.csv.gz", "step_ba3_" + v["period"] + ".csv.gz"])
        q["K43"] = f"戻り{u['k43_returns']}回 深さ{u['k43_depth_atr_movepre_scene']}ATR(1〜2回かつ0.3〜1.0で○)。前={g('K43_returned')} 別の係={g('K43_bv')}"
        q["K53"] = (f"二つの山・底: 損切りが直近の5分足の山谷{u['s6_swing_px']}の外か。前={g('K53_second')}" if v.get("rep_type") == "2" else q.get("K53", "").split("】")[-1].split("印:")[0] or "損切りの置き方(s6。外に置けるか)")
        q["K53"] += f" / 印:直近より内側={g('stop_inside_recent')}({g('stop_recent_ext')})"
    for k in ("K24", "K28", "K43", "K53", "K54"):
        q[k] = q.get(k, "").replace("【照らし中BV】", "【照らし中CC】" if k == "K24" else "")
    if not tri: q["K28"] = f"線の足で見る別の答え={g('K28_bv')}。" + q["K28"]
    q["K36"] = (why("K36", 40) + "。" if not tri else "") + q["K36"].replace("別の読み(比べる列): ", "別の読み ")
    return q


def table_picture(i, v, e, MAP, tri, path):
    q = notes(v, tri, e)
    fig = plt.figure(figsize=(15.4, 15.6))
    sg = 1 if e["side"] == "買い" else -1
    fig.text(.01, .985, f"{i} の45項目(実験・観測専用・入ってよいではない)。{picture_gate.headline(sg, float(e['入る値段']), float(e['損切り']), float(e['利確']))}", fontsize=16, va="top")
    fig.text(.01, .968, "答えは行の時刻の表(K47の損切りの位置は入る値段)。時刻の表示でUTCと書いた物は日本時間−9時間。【照らし中】は別の係が確認中。", fontsize=13, va="top")
    y = .948
    for item in MAP["item"]:
        ans = "数えた後" if item == "K59" else v.get(item, "")
        color = {"○": "#006400", "×": "#b00000"}.get(ans, "#444444")
        fig.text(.012, y, item, fontsize=13.5, va="top"); fig.text(.055, y, ans, fontsize=13.5, va="top", color=color)
        txt = q.get(item, "")
        if item == "K47": txt = " ".join(f"{k}{v.get('K47_' + k, '')}" for k in TB.C.EIGHT)
        if item == "K48": txt = "×の項目: " + ("、".join(k for k in TB.C.EIGHT if v.get("K47_" + k) == "×") or "なし") + " / 分からない: " + ("、".join(k for k in TB.C.EIGHT if v.get("K47_" + k) == "分からない") or "なし")
        if item == "K49": txt = " ".join(f"{k}{v.get('K49_' + k, '')}" for k in TB.C.AXES) + "(○3つ以上で○)" + (f" / 比べる列 別の線もある={v['K49_line2']}" if v.get("K49_line2") else "")
        if item == "K50": txt = " ".join(f"問{k[0]}{v.get('K50_' + k, '')}" for k in TB.C.QS) or why50(v)
        if tri and item == "K52": txt = (v.get("K52_why") or "") + "。損切りと利確の値段はある"
        fig.text(.14, y, txt[:80], fontsize=13.5, va="top")
        y -= .0208
    fig.savefig(path, dpi=80); plt.close(fig); shrink(path)


def shrink(path):
    from PIL import Image
    Image.open(path).convert("RGB").quantize(colors=48, dither=Image.Dither.NONE).save(path, optimize=True)


def why50(v):
    return (v.get("K50_why") or "")[:70]


def candles(ax, bars, title):
    end, o, h, l, c = bars; x = np.arange(len(o)); up = c >= o
    col = np.where(up, "#c0392b", "#1a5fb4")
    ax.vlines(x, l, h, color=col, lw=.8)
    ax.bar(x, np.maximum(np.abs(c - o), 1e-3), bottom=np.minimum(o, c), width=.65, color=np.where(up, "#ffffff", "#1a5fb4"), edgecolor=col, lw=.8)
    step = max(1, len(o) // 6)
    fmt = (lambda t: str(np.datetime64(t, "m") + JST)[2:10]) if title == "日足" else (lambda t: str(np.datetime64(t, "m") + JST)[5:16].replace("T", " "))
    ax.set_xticks(x[::step]); ax.set_xticklabels([fmt(end[k]) for k in x[::step]], fontsize=9)
    ax.tick_params(axis="y", labelsize=9); ax.set_xlim(-1, len(o) + len(o) * .16)
    ax.set_ylim(l.min() - (h.max() - l.min()) * .08, h.max() + (h.max() - l.min()) * .08)
    ax.set_title(title + "(日本時間)", fontsize=12, loc="left")


def label(ax, side, y, text, color, size=9):
    """線の名前。同じ側の名前と重ならない高さにずらす(線は動かさない)。side: 0=左 1=右"""
    lo, hi = ax.get_ylim(); gap = (hi - lo) * .052
    used = ax.__dict__.setdefault("_used", {0: [], 1: []})[side]
    y0 = min(max(y, lo), hi - gap)
    for k in range(40):
        t = y0 + ((k + 1) // 2) * gap * (1 if k % 2 else -1)
        if lo <= t <= hi - gap * .7 and all(abs(t - u) >= gap for u in used): break
    else: t = y0
    used.append(t)
    ax.text(ax.get_xlim()[side], t, text, fontsize=size, color=color, ha="left" if side == 0 else "right", va="bottom", zorder=6, bbox=dict(fc="white", ec="none", alpha=.75, pad=0))


def hline(ax, px, color, text, ls="-", lw=1.1, pos=1.0):
    lo, hi = ax.get_ylim()
    if not lo < px < hi: return False
    ax.axhline(px, color=color, ls=ls, lw=lw)
    label(ax, 0 if pos == 0 else 1, px, f"{text} {px:.3f}", color)
    return True


def idx(end, t):
    """時刻 t で閉じる足(か t を含む足)の番号。範囲の外は None。"""
    k = int(np.searchsorted(end, np.datetime64(t, "ns"), "left"))
    return None if k >= len(end) or t < str(end[0]) else k


def chart_picture(i, v, e, d, m1, path):
    T = np.datetime64(e["入る時刻_utc"], "ns"); Tr = np.datetime64(v["time_utc"], "ns"); sg = 1 if e["side"] == "買い" else -1
    E, stop, tp = (float(e[k]) for k in ("入る値段", "損切り", "利確"))
    bars = {}
    for tf, n in (("D", 110), ("H4", 120), ("H1", 130), ("M15", 130), ("M5", 110)):
        b = d.n_at(tf, T); a = max(d.off.get(tf, 0), b - n)
        bars[tf] = (d.end[tf][a:b], *(q[a:b] for q in d.arr[tf]))
    g = m1[(m1.t < pd.Timestamp(T))].tail(90)
    mid = lambda k: ((g["Bid" + k] + g["Ask" + k]) / 2).values if "Ask" + k in g else g["Bid" + k].values
    bars["M1"] = ((g.t + pd.Timedelta("1min")).values.astype("datetime64[ns]"), mid("Open"), mid("High"), mid("Low"), mid("Close"))
    fig, axes = plt.subplots(3, 2, figsize=(18, 15.5))
    ax = dict(zip(("D", "H4", "H1", "M15", "M5", "M1"), axes.flat))
    for tf, a in ax.items(): candles(a, bars[tf], TFN[tf])
    # 4時間・日の水平の線(事実の表)
    facts = v["_facts"]["facts"] if "_facts" in v else TB.load_facts("halfyear" if i.startswith("R") else "2y_extra")[i]["facts"]
    for tf in ("D", "H4"):
        for key, color, name in (("d_lines", "#8d6e63", "日足の線"), ("h4_lines", "#2e7d32", "4時間の線")):
            lo, hi = ax[tf].get_ylim()
            near = sorted((float(p["px"] if isinstance(p, dict) else p) for p in facts[key]), key=lambda p: abs(p - E))
            got = [p for p in near if lo < p < hi][:3]
            for p in got: ax[tf].axhline(p, color=color, ls="-.", lw=.7)
            if got: label(ax[tf], 0, got[0], f"{name} " + "・".join(f"{p:.2f}" for p in sorted(got)), color, 8.5)
    # 戻りの帯(K31 の流れ C)
    if v.get("k31C_start_px") and v.get("k31C_end_px"):
        s0, s1 = float(v["k31C_start_px"]), float(v["k31C_end_px"]); z = sorted(s1 - (s1 - s0) * r for r in (.5, .618))
        for tf in ("D", "H4", "H1"):
            lo, hi = ax[tf].get_ylim()
            if z[0] < hi and z[1] > lo:
                ax[tf].axhspan(z[0], z[1], color="#29b6f6", alpha=.18); ax[tf].set_ylim(lo, hi)
                label(ax[tf], 0, z[0], f"水色=K31の戻りの帯 {z[0]:.2f}〜{z[1]:.2f}", "#01579b")
        for px, name in ((s0, "流れの始め"), (s1, "流れの端")):
            for tf in ("D", "H4"): hline(ax[tf], px, "#0277bd", "K31 " + name, ":", .9, 0)
    # 場面の線
    intraday = ("H1", "M15", "M5", "M1")
    if i.startswith("BL"):
        ltf = v["tri_tf"]
        for side in ("upper", "lower"):
            a_t, b_t = np.datetime64(v[f"tri_{side}_a_t"], "ns"), np.datetime64(v[f"tri_{side}_b_t"], "ns"); pa, pb = float(v[f"tri_{side}_a_px"]), float(v[f"tri_{side}_b_px"])
            na, nb = d.n_at(ltf, a_t), d.n_at(ltf, b_t)
            for tf in intraday:
                en = bars[tf][0]; ys = np.array([pa + (pb - pa) * (d.n_at(ltf, t) - na) / max(nb - na, 1) for t in en]); ys[en < a_t] = np.nan
                ax[tf].plot(np.arange(len(en)), ys, color="#8e24aa", lw=1.4, scaley=False)
        for tf in intraday: label(ax[tf], 0, ax[tf].get_ylim()[1], f"紫=三角の上下の線({v.get("pattern_name") or "名前なし"})", "#8e24aa")
        brk = v["tri_c_break_t"]
    else:
        T0, groups = B.table("halfyear" if i.startswith("R") else "2y_extra"); r = next(T0[T0.id == i].itertuples(index=False)); rep = B.rep_line(groups, r)
        en_, _w, ltf = M.row_line(d, Tr, rep, sg)
        xl = dict(R=read.read_data(d, Tr), d=d, tf=ltf, sg=sg, given=(en_, _w), flat=None if rep.type == "1" else M.CLS[rep.type])
        _k, _n, fn = I._after_break(xl, en_)
        a_t = np.datetime64(rep.a_t.replace(" ", "T"), "ns") if getattr(rep, "a_t", "") else None
        for tf in intraday:
            en = bars[tf][0]; ys = np.array([float(fn(d.n_at("M5", t) - 1)) for t in en])
            if rep.type == "1" and a_t is not None: ys[en < a_t] = np.nan
            ax[tf].plot(np.arange(len(en)), ys, color="#8e24aa", lw=1.4, scaley=False)
            k = len(en) - 1; lo, hi = ax[tf].get_ylim()
            if lo < ys[k] < hi: label(ax[tf], 0, ys[k], f"紫=場面の線({M.CLS[rep.type]}) 今{ys[k]:.3f}", "#8e24aa")
        brk = en_.get("brk_t")
    # K14 の押し安値/戻り高値(場面の足)
    if v.get("k14_scene_px"): hline(ax["M15"], float(v["k14_scene_px"]), "#6d4c41", "K14 押し安値/戻り高値", "--", .9, 0)
    # 型の山谷
    notes_ = []
    nm = v.get("k38_name", "").split("(")[0]
    if not i.startswith("BL") and nm in BU.NECK:
        s = BU.neck_shape(d, dict(id=i, time_utc=v["time_utc"], tf=v["tf"], k38_name=v["k38_name"]))
        tf = s["tf"]; en = bars[tf][0]
        for p in s["pts"]:
            k = idx(en, str(d.end[tf][p]))
            if k is not None: ax[tf].plot(k, d.arr[tf][1 if s["top"] else 2][p], marker="v" if s["top"] else "^", ms=11, color="#ff8f00")
        hline(ax[tf], s["neck_px"], "#ff8f00", f"K38 {nm}の首", "--", 1.0, 0)
        label(ax[tf], 0, ax[tf].get_ylim()[1], f"橙の印=K38が読んだ{nm}の山谷", "#e65100")
    # K20 で消えた線(薄い灰色)と K22 の一番近い斜めの線(青緑)。行の足
    rtf = v.get("tf") or "M15"; Tm = np.datetime64(v["time_utc"], "ns") if "time_utc" in v else np.datetime64(v["tri_c_break_t"], "ns")
    brk20 = np.datetime64(v["tri_c_break_t"] if i.startswith("BL") else v["brk_event"], "ns"); ref = d.n_at(rtf, brk20 - np.timedelta64(5, "m")); up = sg > 0
    got = {}
    for N in K3.I.v6h.WINDOWS:
        for k, q_ in K3.owner(d, rtf, up, ref, N).items(): got.setdefault(k, q_)
    lost = [q_ for q_ in got.values() if (q_["touches"] < 2 and q_["within"] >= 2) or (q_["touches"] >= 2 and q_["cross"])]
    assert str(len(lost)) == v["k20_lost_true"], (i, len(lost), v["k20_lost_true"])
    a = ax[rtf]; en = bars[rtf][0]; nb = d.n_at(rtf, en[-1]); first = nb - len(en); px = d.arr[rtf][1 if up else 2]
    for q_ in lost:
        idxs = np.arange(max(q_["a"], first), nb); ys = px[q_["a"]] + (1 if up else -1) * q_["slope"] * (idxs - q_["a"])
        a.plot(idxs - first, ys, color="#9e9e9e", lw=.8, alpha=.7, scaley=False)
    label(a, 1, a.get_ylim()[1], f"灰色=K20で消えた線{len(lost)}本", "#616161")
    Ls = read.slants(d, Tm, rtf); read.add_pattern_lines(d, Tm, rtf, Ls, read.pattern(d, Tm, rtf))
    near = Ls["upper"] + Ls["lower"]
    if near:
        now = float(d.arr["M5"][3][d.n_at("M5", Tm) - 1]); A5 = float(d.X["atr"]["M5"][d.n_at("M5", Tm) - 1]); nT = d.n_at(rtf, Tm)
        best = min(near, key=lambda e_: abs(K3.I.v6h.at(e_["ln"], nT) - now)); dist = abs(K3.I.v6h.at(best["ln"], nT) - now) / A5
        idxs = np.arange(max(int(best["ln"][0]), first), nb); ys = np.array([float(K3.I.v6h.at(best["ln"], k)) for k in idxs])
        a.plot(idxs - first, ys, color="#00897b", lw=1.6, ls="-.", scaley=False)
        label(a, 0, a.get_ylim()[0], f"青緑の点線=K22の一番近い斜めの線({dist:.2f}ATR)", "#00695c")

    # 抜けた足・行の時刻
    for tf in ("M15", "M5", "M1"):
        en = bars[tf][0]
        if brk:
            k = idx(en, str(np.datetime64(brk, "ns")))
            if k is not None: ax[tf].axvline(k, color="#757575", ls=":", lw=.9); ax[tf].text(k, ax[tf].get_ylim()[0], "抜け ", fontsize=9, va="bottom", ha="right")
        k = idx(en, str(Tr))
        if k is not None: ax[tf].axvline(k, color="#000000", ls="--", lw=.7); ax[tf].text(k, ax[tf].get_ylim()[0], " 行の時刻", fontsize=9, va="bottom", ha="left")
    # K40 の足と帯、K24 の反転の足
    if v.get("K40_candle_t"):
        tf = TFID[v["K40_candle_tf"]]; en = bars[tf][0]; k = idx(en, v["K40_candle_t"])
        lo, hi = float(v["K40_zone_lo"]), float(v["K40_zone_hi"])
        for t2 in ("M15", "M5"):
            yl = ax[t2].get_ylim(); ax[t2].axhspan(lo, hi, color="#fdd835", alpha=.25); ax[t2].set_ylim(yl)
        if k is not None: ax[tf].annotate(f"K40の足 {v['K40_candle_name']}", (k, bars[tf][2 if sg < 0 else 3][k]), (k * .45, ax[tf].get_ylim()[1 if sg < 0 else 0]),
                                          fontsize=10, va="top" if sg < 0 else "bottom", arrowprops=dict(arrowstyle="->", lw=1))
        notes_.append(f"黄色=K40の帯({v['K40_zone_kind']})")
    t24 = v.get("k24_reject3_wick05_first_t")
    if t24:
        k = idx(bars["M5"][0], t24)
        if k is not None:
            a = ax["M5"]; y0 = bars["M5"][3 if sg > 0 else 2][k]
            a.plot(k, y0, marker="o", ms=13, mfc="none", mec="#00897b", mew=2); a.text(k, y0, "K24の反転の足", fontsize=10, color="#00695c", va="top" if sg > 0 else "bottom", ha="center")
    # 入る・損切り・利確
    for tf in intraday:
        a = ax[tf]
        if tf in ("M5", "M15", "H1"):
            lo, hi = a.get_ylim(); pad = (hi - lo) * .03
            a.set_ylim(min(lo, min(stop, tp, E) - pad), max(hi, max(stop, tp, E) + pad))
        out = [n for n, px, c_, ls in (("入る", E, "#000000", "-"), ("損切り", stop, "#d50000", "--"), ("利確", tp, "#00c853", "--")) if not hline(a, px, c_, n, ls, 1.2)]
        if out: a.text(1.0, -0.13, "画面の外: " + " ".join(f"{n}{dict(入る=E, 損切り=stop, 利確=tp)[n]:.3f}" for n in out), transform=a.transAxes, fontsize=9, ha="right")
    head = picture_gate.headline(sg, E, stop, tp)
    fig.suptitle(f"{i} {str(np.datetime64(T, 'm') + JST).replace('T', ' ')}(日本時間)に {e['side']}で入る形({e['形']})  {head}\n実験・観測専用・入ってよいではない。入る前に閉じた足だけ。紫=場面の線 " + " ".join(notes_), fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, .95)); fig.savefig(path, dpi=80); plt.close(fig); shrink(path)


def main(folder, ids):
    assert set(ids) <= set(IDS)
    MAP = pd.read_csv(TAB / "step_bm3_map.csv", dtype=str, keep_default_na=False)
    _m1, c = S.load(B.I and "/tmp/claude-0/s/297670254253/scratchpad/be"); d = read.prep(c); B.fast_dtw("/tmp/claude-0/s/297670254253/scratchpad/be")
    main_ = table("step_bp_main.csv").set_index("id"); flags = table("step_bp_main_flags.csv").set_index("id")
    OUT.mkdir(parents=True, exist_ok=True)
    for i in ids:
        v = sources(i, folder)
        if not i.startswith("BL"): v["brk_event"] = rows_of(i, ["step_bn_events.csv.gz"])["brk_t"]
        e = dict(main_.loc[i].to_dict(), t10_src=flags.at[i, "t10_src"] if i in flags.index else "チャートの線か1円")
        chart_picture(i, v, e, d, _m1, OUT / f"{i}_A.png"); table_picture(i, v, e, MAP, i.startswith("BL"), OUT / f"{i}_B.png")
        print(i, (OUT / f"{i}_A.png").stat().st_size // 1024, (OUT / f"{i}_B.png").stat().st_size // 1024, "KB", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or IDS)
