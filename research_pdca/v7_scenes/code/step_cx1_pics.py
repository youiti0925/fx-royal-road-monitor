"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-1: K01 K02 K03 K05 K06 K07 K08 K09 K10 K13 K14 K15 K31 の ○× を目で確かめる絵。
1枚=1場面。足は入る時刻までに閉じた物だけ。入った後は描かない。勝ち負けは計算しない。
python -B step_cx1_pics.py pick            くじで場面を選ぶ -> tables/step_cx1_pick.csv
python -B step_cx1_pics.py tri               三角を2つ足す(11・12) -> step_cx1_tri.csv
python -B step_cx1_pics.py draw 番号…      (1 から)
項目の ○× は ITEMS の表。入る時刻の表(step_ck_items / step_cv_trades)が出たら ITEMS を差し替える。測った数は場面の時刻の表の物。"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(HERE / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import picture_gate as PG

ITEMS = "step_cm_trades.csv.gz"
KS = "K01 K02 K03 K05 K06 K07 K08 K09 K10 K13 K14 K15 K31".split()
OUT = ROOT / "docs/research/v7_scenes/step_cx1"
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False
JST = np.timedelta64(9, "h")
TFS = (("W", "週足", "w", 60), ("D", "日足", "d", 80), ("H4", "4時間足", "h4", 90), ("H1", "1時間足", "h1", 90), ("M15", "15分足", "m15", 80), ("M5", "5分足", "m5", 80))


def rd(f):
    return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def pick():
    X = rd(ITEMS); ban = next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l)
    ban = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", ban)); assert len(ban) == 20
    X = X[(X["形"] == "e2") & ~X.id.isin(ban)].reset_index(drop=True)          # 測った数の表は線の場面だけ。三角は入れていない
    need = {(k, v): min(3, int((X[k] == v).sum())) for k in KS for v in ("○", "×")}
    R = np.random.RandomState(20270122); got = []; have = {k: 0 for k in need}
    while len(got) < 10:
        gain = np.zeros(len(X))
        for (k, v), n in need.items():
            if have[(k, v)] < n: gain += (X[k] == v).values * (1 + 2 * (int((X[k] == v).sum()) < 100))
        gain[X.id.isin(got)] = -1
        if gain.max() <= 0: break
        i = R.choice(np.flatnonzero(gain == gain.max())); got.append(X.id[i])
        for k, v in need: have[(k, v)] += X[k][i] == v
    P = X.set_index("id").loc[got, KS].reset_index(); P.insert(0, "no", range(1, len(P) + 1))
    P.to_csv(TAB / "step_cx1_pick.csv", index=False)
    rows = [dict(item=k, ok=int((P[k] == "○").sum()), ng=int((P[k] == "×").sum()), other=int((~P[k].isin(["○", "×"])).sum()),
                 all_ok=int((X[k] == "○").sum()), all_ng=int((X[k] == "×").sum())) for k in KS]
    print("場面", len(P)); print(pd.DataFrame(rows).to_string(index=False))


class Data:
    def __init__(self):
        sp = importlib.util.spec_from_file_location("v7cx1j", HERE / "code/step_cu_join.py"); J = importlib.util.module_from_spec(sp); sp.loader.exec_module(J)
        self.d = J._load("v7cx1k", "step_bk4_keypoints.py").A.load()[2]
        one = lambda f: rd(f).set_index("id")
        self.X = one(ITEMS); self.J = one("step_cu_join.csv.gz"); self.bi = one("step_bi_table.csv.gz"); self.bh = one("step_bh_table.csv.gz"); self.bg = one("step_bg2_table.csv.gz")
        self.br = one("step_br_check.csv.gz"); self.k9 = one("step_by_k09.csv.gz"); self.c31 = one("step_bi2_table.csv.gz")
        self.ba = pd.concat([rd("step_ba2_halfyear.csv.gz"), rd("step_ba2_2y_extra.csv.gz")]).set_index("id")
        self.it = pd.concat([rd("items45_halfyear.csv.gz"), rd("items45_2y_extra.csv.gz")]).set_index("id")
        self.ann = rd("step_bg2_kainyu_all.csv"); self.k15 = one("step_bf3_table.csv.gz"); self.b3 = one("step_bi3_table.csv.gz")

    def add_tri(self, i):
        """三角の行の右の数を、線の場面の表と同じ列名で足す。元: step_bn_items・step_bn_items2(線の場面と同じ式)と step_cx1_tri.csv(BM2 の作業ファイルの写し)。"""
        b = rd("step_bn_items.csv.gz").set_index("id").loc[i]; b2 = rd("step_bn_items2.csv.gz").set_index("id").loc[i]; t = rd("step_cx1_tri.csv").set_index("id").loc[i]
        def add(name, row):
            T = getattr(self, name); row = pd.DataFrame([row], index=pd.Index([i], name="id"))
            setattr(self, name, pd.concat([T, row.reindex(columns=T.columns).fillna("")]))
        add("bi", {c: b[c] for c in b.index if c.startswith(("k13_", "k14_"))})
        add("bh", {c: b[c] for c in b.index if c.startswith(("k08_", "k01_"))})
        add("bg", dict(K02_2y_why=t.K02_why, K05_2y_why=t.K05_why, announced_event=""))
        add("br", {c: t[c] for c in ("br_fall_atr", "br_rise_atr", "br_K06_fall_after_rise")})
        add("k9", dict(K09_fix_wide_name=t.K09_name, K09_fix_wide_px=t.K09_px, K09_fix_wide_bars_ago=t.K09_bars_ago))
        add("c31", {c: t[c] for c in ("k31C_start_px", "k31C_end_px", "k31C_depth", "k31C_state")})
        add("b3", {c: t[c] for c in ("k31C_depth_fix", "k31C_reach50_fix", "k31C_past618_fix")})
        m = re.search(r"1円が先 ([\d.]+)pips\((.+) ([\d.]+)\)。場面の足のATR×3=([\d.]+)pips", b2.K10_why)
        add("ba", dict(K10s_wall_pips=m[1], K10s_wall_src=m[2], K10s_wall_px=m[3], K10s_atr_tf_pips=str(float(m[4]) / 3)))
        add("it", dict(K01_why=b.K01_why, K03_why=b.K03_why, K15_why=b.K15_why))
        add("k15", dict(K15_shape=b.K15_shape))

    def bars(self, tf, T, count):
        """T までに閉じた足の最後の count 本。-> (始めの番号, o,h,l,c, end)"""
        d = self.d; o, h, l, c = d.arr[tf]; end = d.end[tf]
        n = int(np.searchsorted(end, T, "right")); a = max(n - count, 0)
        return a, o[a:n], h[a:n], l[a:n], c[a:n], end[a:n]


def candles(ax, o, h, l, c, end, fmt):
    for i in range(len(o)):
        col = "#e0524a" if c[i] >= o[i] else "#3b6fd1"; ax.plot([i, i], [l[i], h[i]], color=col, lw=.7, zorder=2)
        ax.add_patch(plt.Rectangle((i - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), 1e-4), color=col, zorder=2))
    tk = list(range(0, len(o), max(1, len(o) // 5))); ax.set_xticks(tk)
    ax.set_xticklabels([str(np.datetime64(end[i] + JST, "m"))[fmt].replace("T", " ") for i in tk], fontsize=8)
    ax.tick_params(axis="y", labelsize=8); ax.ticklabel_format(axis="y", useOffset=False); ax.grid(alpha=.2)


def level(ax, v, word, col, n, ls="-", lw=1.1):
    """横線。図の範囲の外なら線は引かず、端に値段と矢印(↑↓)を書く。"""
    lo, hi = ax.get_ylim(); inside = lo <= v <= hi
    if inside: ax.plot([-1, n], [v, v], color=col, ls=ls, lw=lw, zorder=1.5)
    ax.__dict__.setdefault("_lab", []).append((v, f"{word} {v:.3f}" + ("" if inside else "↑" if v > hi else "↓"), col, n))
    return inside


def labels(ax):
    """右端の文字を値段の順のまま、重ならないように置く。"""
    L = sorted(ax.__dict__.get("_lab", []), key=lambda q: q[0])
    if not L: return
    lo, hi = ax.get_ylim(); gap = (hi - lo) * .07; y = [min(max(q[0], lo), hi) for q in L]
    for i in range(1, len(y)): y[i] = max(y[i], y[i - 1] + gap)
    top = hi
    for i in range(len(y) - 1, -1, -1): y[i] = min(y[i], top); top = y[i] - gap
    for (_v, t, col, n), yy in zip(L, y): ax.text(n + .8, yy, t, color=col, fontsize=8, va="center")


def swings(ax, h, l, text):
    """k13 の山谷(古い>新しい)を、その値段の一番新しい足に印を付ける。-> 見つからない数"""
    m = re.match(r"山([\d.]+)>([\d.]+) 谷([\d.]+)>([\d.]+)", text or ""); lost = 0
    if not m: return 4
    v = [float(x) for x in m.groups()]
    for k, (px, arr, mark, word) in enumerate(((v[0], h, "v", "山1"), (v[1], h, "v", "山2"), (v[2], l, "^", "谷1"), (v[3], l, "^", "谷2"))):
        hit = np.flatnonzero(np.abs(arr - px) < 6e-4)
        if not len(hit): lost += 1; continue
        i = int(hit[-1]); up = mark == "v"
        ax.annotate(word, (i, px), (0, 9 if up else -9), textcoords="offset points", ha="center", va="bottom" if up else "top", fontsize=8, color="#1b5e20")
        ax.plot(i, px, marker=mark, color="#1b5e20", ms=5, zorder=3)
    return lost


def against(bh, sg):
    """流れか形が入る向きと逆の足の名前。"""
    rev = "下" if sg > 0 else "上"; out = []
    for k, w in (("w", "週足"), ("d", "日足"), ("h4", "4時間足"), ("h1", "1時間足")):
        what = [n for n, c in (("流れ", "flow"), ("形", "shape")) if bh[f"k08_{k}_{c}"] == rev]
        if what: out.append(f"{w}は逆({'と'.join(what)})")
    return "、".join(out) or "なし"


def texts(D, i, q, sg):
    """右の列:項目ごとの (○×, 測った数, 決まり)。"""
    x = D.X.loc[i]; bi, bh, bg, br, k9, c31, ba, it = (T.loc[i] for T in (D.bi, D.bh, D.bg, D.br, D.k9, D.c31, D.ba, D.it))
    side = x["向き"]; scene = q.scene_tf
    flows = lambda: " ".join(f"{w}={bh[f'k08_{k}_flow']}(形{bh[f'k08_{k}_shape']})" for k, w in (("w", "週"), ("d", "日"), ("h4", "4時間"), ("h1", "1時間")))
    ann = bg.announced_event
    ids = re.findall(r"R\d{4}", bg.K05_2y_why + " " + ann)
    when = []
    for e in dict.fromkeys(ids):
        a = D.ann[D.ann.event_id == e]
        when.append(f"{e}=大臣会見 {a.date_local.iat[0]} {a.time_start.iat[0]}〜{a.time_end.iat[0]}(日本時間)" if len(a) else f"{e}=日時はこの表に無い")
    ann_txt = " / ".join(when) if when else "介入をした・したと言った会見: この行に当たる物は無い"
    k13 = " ".join(f"{w}={bi[f'k13_{k}']}" for k, w in (("w", "週"), ("d", "日"), ("h4", "4時間"), ("h1", "1時間"), ("m15", "15分"), ("m5", "5分")))
    wall = "壁の数が無い"
    if ba.K10s_wall_pips:
        E0 = float(ba.K10s_wall_px) - sg * float(ba.K10s_wall_pips) / 100; E = float(x["入る値段"]); side_of = "" if sg * (float(ba.K10s_wall_px) - E) > 0 else " ※壁は入る値段より後ろ"
        wall = f"先の壁 {ba.K10s_wall_src} {ba.K10s_wall_px}(測った元の値段 {E0:.3f} から {ba.K10s_wall_pips}pips。入る値段 {E:.3f}){side_of} / 場面の足ATR×3={3 * float(ba.K10s_atr_tf_pips):.1f}pips"
    return [
        ("K01", f"入る向き{side}に 金利={bh.k01_rate} 中銀={bh.k01_cb} 通貨の強さ={bh.k01_fx} リスク={bh.k01_risk}(合う{bh.k01_agree_n}・逆{bh.k01_against_n}・不明{bh.k01_unknown_n})\n{it.K01_why}", "4つのうち合う数が逆より多ければ○"),
        ("K02", bg.K02_2y_why, "指標の予定と発言の記録がその日を覆っていれば○、覆っていなければ分からない"),
        ("K03", it.K03_why, "前後60分に強い指標が無ければ○"),
        ("K05", f"{bg.K05_2y_why}\n{ann_txt}", "円売り(買い)の側で、介入を示す強い言葉か158〜162の帯なら×"),
        ("K06", f"直近の下げ {br.br_fall_atr}×ATR・上げ {br.br_rise_atr}×ATR(4時間足ATR)。上げた後の急落={'はい' if br.br_K06_fall_after_rise.startswith('1') else 'いいえ'}", "買いだけ: 下げが3×ATR以上で上げ以上(急落の中)か、上げた後の急落なら×(3倍はAIの仮)。売りは×にしない"),
        ("K07", flows(), "4つの足の向きに答えがあれば○(記録の項目。○だけ)"),
        ("K08", f"流れ・形 {flows()} / 逆の足: {against(bh, sg)}", "日足がレンジ: 4時間の流れが入る向きで形も逆でなければ○。ほか: 日足・4時間の流れと形が逆でなく、どちらかの流れが入る向きなら○。週・1時間は見ない"),
        ("K09", f"届いた物:{k9.K09_fix_wide_name or 'なし'} {k9.K09_fix_wide_px}({k9.K09_fix_wide_bars_ago or '-'}本前)", "戻りの先から場面の時刻まで、上の足の線か戻りの帯に届いていれば○"),
        ("K10", wall, "日足・週足の線かキリ番が、先の ATR×3 以内にあれば×"),
        ("K13", k13, "6つの足がダウで上げ・下げ・レンジに分けられれば○(記録の項目。○だけ)"),
        ("K14", f"場面の足({scene})の{'押し安値' if sg > 0 else '戻り高値'} {bi.k14_scene_px or '-'}", "その値段が出来た後、終値が一度も割って(超えて)いなければ○"),
        ("K15", f"場面の足({scene})のダウの形={D.k15.K15_shape[i]}(○=入る向き) / {it.K15_why}", "場面の足の流れと形の両方が入る向きなら○"),
        ("K31", f"4時間の波 {c31.k31C_start_px}→{c31.k31C_end_px} 戻り {float(D.b3.k31C_depth_fix[i]) * 100:.1f}%({c31.k31C_state}) 50%に届いた={D.b3.k31C_reach50_fix[i]} 61.8%を超えた={D.b3.k31C_past618_fix[i]}" if D.b3.k31C_depth_fix[i] else f"波が取れない({c31.k31C_state})", "50%に届いて61.8%を超えていなければ○。波の向きが逆などは対象外"),
    ]


def chunks(text, n=60):
    return [text[k:k + n] for k in range(0, len(text), n)] or [""]


def tri():
    """三角の行をくじで 2 つ足す。右の数のうち表に無い物(K06・K09・K31)を作業ファイルから写し、106 行で ○× が表と合うか照らす。"""
    import pickle
    bm2 = Path("/tmp/claude-0/s/297670254253/scratchpad/be/bm2"); T = {}
    for f in bm2.glob("tri_*of2.pkl"): T.update(pickle.loads(f.read_bytes()))
    W = pickle.loads((bm2 / "k09.pkl").read_bytes())
    sp = importlib.util.spec_from_file_location("v7cx1br", HERE / "code/step_br_check.py"); BR = importlib.util.module_from_spec(sp); sp.loader.exec_module(BR)
    mm = BR.minutes(); H1, H4 = BR.bars(mm, "H1"), BR.bars(mm, "H4"); H4["w"] = BR.wilder(H4)
    X = rd(ITEMS).set_index("id"); X = X[X["形"] == "c"]; rows = []; bad = []
    for i, x in X.iterrows():
        t = T[i]; Tm = np.datetime64(t["time_utc"], "ns"); nh = BR.n_at(H1, Tm); last = H1["end"][nh - 1]; a = int(np.searchsorted(H1["end"], last - np.timedelta64(24, "h"), "right"))
        A = H4["w"][BR.n_at(H4, last - np.timedelta64(24, "h")) - 1]; hh, ll = H1["h"][a:nh], H1["l"][a:nh]
        df = np.maximum.accumulate(hh) - ll; ri = hh - np.minimum.accumulate(ll); jf, jr = int(df.argmax()), int(ri.argmax()); fall, rise = float(df[jf]), float(ri[jr])
        after = int(x["向き"] == "買い" and t["K06_fix_after_rise_only"] == "×" and rise >= 3 * A and rise > fall and fall >= 3 * A and jf > jr)
        w = W[i]; o = dict(id=i, br_fall_atr=round(fall / A, 2), br_rise_atr=round(rise / A, 2), br_K06_fall_after_rise=after,
                           K09_name=w["K09_name"] or "", K09_px=w["K09_px"] or "", K09_bars_ago=w["K09_bars_ago"], **{k: t[k] for k in ("k31C_start_px", "k31C_end_px", "k31C_depth", "k31C_state", "k31C_depth_fix", "k31C_reach50_fix", "k31C_past618_fix")})
        rows.append(o)
        for k, v in (("K06", t["K06_fix_after_rise_only"]), ("K09", w["K09"]), ("K14", t["k14_scene_held_fix"]), ("K31", t["k31C_in_zone_fix"])):
            if x[k] != v: bad.append((i, k, x[k], v))
    # K02・K05 の理由は step_bg2_table の今の決まりを三角の時刻で呼び直す(step_bn の理由の文は前の答えの物)
    sp = importlib.util.spec_from_file_location("v7cx1bg", HERE / "code/step_bg2_table.py"); B2 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B2)
    r, w, e, iv, ann = B2.new_data(); gap = B2.T1.mof_gap(pd.read_csv(TAB / "step_bg2_coverage.csv", comment="#", dtype=str)); G = B2.G
    G.FIRST, G.LAST = B2.Y.FIRST, B2.Y.LAST = B2.A, B2.B
    for o in rows:
        x = X.loc[o["id"]]; Tm = pd.Timestamp(T[o["id"]]["time_utc"]); side = x["向き"]
        a_ = G.d05(Tm, r, e); b_ = G.d06(Tm, side, float(x["入る値段"]), w, iv); k02, k02w = a_["k02"], a_["k02_why"]
        if k02 != "×" and any(gap(G.local_date(t_, z)) for t_ in (Tm - G.H1, Tm + G.H1) for z in G.TZ): k02, k02w = "×", "大臣の会見を集めていない日がかかる(step_bg2_coverage.csv)"
        k05, k05w = b_["k05"], b_["k05_why"].split("。財務官の発言")[0]
        if k05 == "○" and side != "売り" and any(gap(d_) for d_ in {G.local_date(Tm - G.H24, "MOF"), G.local_date(Tm, "MOF")}): k05, k05w = "分からない", "大臣の会見を集めていない日が直近24時間にかかる"
        k05, k05w, _ = B2.announced_at(Tm, side, k05, k05w, ann)
        k02w = k02w.split("。覆っていない物")[0]; o.update(k02_2y=k02, K02_why=k02w, K05_why=k05w)
        if k05 != x["K05"]: bad.append((o["id"], "K05", x["K05"], k05))
    print("K02 今の決まりの答え(×=覆っていない)と表の組", pd.crosstab([o["k02_2y"] for o in rows], X.K02.values).to_dict())
    print("三角", len(rows), "行。表の ○× と違う", len(bad), bad[:8])
    pd.DataFrame(rows).to_csv(TAB / "step_cx1_tri.csv", index=False)
    ban = next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l); ban = set(re.findall(r"\bBL\d{4}\b", ban))
    pool = [i for i in X.index if i not in ban]; R = np.random.RandomState(20270123)          # 1つ目は K02 分からない かつ K31 ×、2つ目は K02 分からない(どちらも足りない組)
    got = [R.choice([i for i in pool if X.K02[i] == "分からない" and X.K31[i] == "×"])]
    got.append(R.choice([i for i in pool if X.K02[i] == "分からない" and i != got[0]]))
    P = rd("step_cx1_pick.csv"); P = P[P.no.astype(int) <= 10]; Q = X.loc[got, KS].reset_index(); Q.insert(0, "no", [11, 12])
    pd.concat([P, Q]).to_csv(TAB / "step_cx1_pick.csv", index=False); print(Q.to_string(index=False))


def draw(D, no):
    P = rd("step_cx1_pick.csv"); i = P[P.no == str(no)].id.iat[0]; x = D.X.loc[i]
    if i not in D.bh.index: D.add_tri(i)
    q = D.J.loc[i]
    sg = 1 if x["向き"] == "買い" else -1; Te = np.datetime64(x["入る時刻_utc"], "ns"); Ts = np.datetime64(q.decided_t, "ns")
    E, stop, tp = (float(x[k]) for k in ("入る値段", "損切り", "利確")); line = float(q.line_px_entry); scene = q.scene_tf
    bi, k9, c31, ba, br = (T.loc[i] for T in (D.bi, D.k9, D.c31, D.ba, D.br))
    fig = plt.figure(figsize=(24, 14), dpi=72); lost = {}
    for k, (tf, name, key, count) in enumerate(TFS):
        r, col = divmod(k, 2); ax = fig.add_axes([.027 + col * .305, .675 - r * .315, .245, .25])
        a, o, h, l, c, end = D.bars(tf, Te, count); n = len(o); assert end[-1] <= Te
        candles(ax, o, h, l, c, end, slice(2, 10) if tf in ("W", "D") else slice(5, 16)); ax.set_xlim(-1, n + .5)
        lo, hi = l.min(), h.max(); pad = (hi - lo) * .1; ax.set_ylim(lo - pad, hi + pad)
        if tf in ("M15", "M5"):
            lo2, hi2 = min(lo, stop, E, line), max(hi, stop, E, line); pad = (hi2 - lo2) * .1; ax.set_ylim(lo2 - pad, hi2 + pad)
        lost[tf] = swings(ax, h, l, bi[f"k13_{key}_swings"])
        extra = f"  流れ: {D.bh.loc[i][f'k08_{key}_flow']}・形: {D.bh.loc[i][f'k08_{key}_shape']}" if key in ("w", "d", "h4", "h1") else ""
        title = f"{name}  ダウ: {bi[f'k13_{key}']}{extra}"
        j = int(np.searchsorted(end, Ts, "right"))
        if tf in ("H1", "M15", "M5") and 0 < j < n:
            ax.axvline(j - .5, color="#b35c00", ls=":", lw=1, zorder=1); ax.text(j - .5, .99, "判定", color="#b35c00", fontsize=8, ha="right", va="top", transform=ax.get_xaxis_transform())
        if tf in ("M15", "M5"):
            level(ax, line, "線", "#222222", n)
            level(ax, E, PG.entry_label(sg, E, stop, tp), "#1b5e20", n, "--")
            level(ax, stop, "損切り", "#c62828", n, "-.")
            level(ax, tp, "利確", "#6a1b9a", n, "-.")
        if tf == scene and bi.k14_scene_px:
            level(ax, float(bi.k14_scene_px), "K14 " + ("押し安値" if sg > 0 else "戻り高値"), "#ef6c00", n, "--", 1.4)
        if tf in ("D", "H4") and k9.K09_fix_wide_px and (tf == "D") == ("日足" in k9.K09_fix_wide_name):
            level(ax, float(k9.K09_fix_wide_px), "K09 " + k9.K09_fix_wide_name[:6], "#00838f", n, "--", 1.4)
        if tf == "H4" and c31.k31C_start_px:
            s0, e0 = float(c31.k31C_start_px), float(c31.k31C_end_px); a50, a618 = e0 - .5 * (e0 - s0), e0 - .618 * (e0 - s0)
            ax.axhspan(min(a50, a618), max(a50, a618), color="#fdd835", alpha=.3, zorder=0)
            level(ax, s0, "K31始", "#8d6e00", n, ":"); level(ax, e0, "K31先", "#8d6e00", n, ":")
            y0, y1 = ax.get_ylim()
            title += f"\nK31の帯(黄) {min(a50, a618):.3f}〜{max(a50, a618):.3f}" + ("" if max(a50, a618) > y0 and min(a50, a618) < y1 else "(図の外)")
        if tf in ("H4", "H1", "D") and ba.K10s_wall_px:
            level(ax, float(ba.K10s_wall_px), f"K10 壁{ba.K10s_wall_pips}p", "#ad1457", n, "--")
        if tf == "H1":                                     # step_br_check と同じ窓: 判定の時刻までの直近24時間
            nT = int(np.searchsorted(end, Ts, "right")); s0 = int(np.searchsorted(end[:nT], end[nT - 1] - np.timedelta64(24, "h"), "right"))
            hh, ll = h[s0:nT], l[s0:nT]; df = np.maximum.accumulate(hh) - ll; ri = hh - np.minimum.accumulate(ll); jf, jr = int(df.argmax()), int(ri.argmax())
            i_f, i_r = int(hh[:jf + 1].argmax()), int(ll[:jr + 1].argmin())
            ax.axvspan(s0 - .5, nT - .5, color="#90a4ae", alpha=.15, zorder=0)
            ax.plot([s0 + i_f, s0 + jf], [hh[i_f], ll[jf]], color="#c62828", lw=1.6, ls="--", zorder=1.6)
            ax.plot([s0 + i_r, s0 + jr], [ll[i_r], hh[jr]], color="#ef6c00", lw=1.6, ls=":", zorder=1.6)
            A = [100 * v / float(m) for v, m in ((df[jf], br.br_fall_atr), (ri[jr], br.br_rise_atr)) if float(m) > 0]
            assert max(A) - min(A) < .02 * max(A) + .6, A          # 絵の足と表の倍数が同じ窓か
            title += f"\nK06 灰=直近24時間。下げ(赤){100 * df[jf]:.0f}p・上げ(橙){100 * ri[jr]:.0f}p。4時間ATR {np.mean(A):.0f}p"
        if tf == "D":
            y0, y1 = ax.get_ylim()
            if y1 > 158: ax.axhspan(158, min(162, y1), color="#e57373", alpha=.15, zorder=0); title += "\n赤い帯=K05の158〜162"
        ax.set_title(title, fontsize=10.5, loc="left"); labels(ax)
    # 右の列
    y = .955
    for key, measured, rule in texts(D, i, q, sg):
        v = x[key]; colr = "#1b5e20" if v == "○" else "#c62828" if v == "×" else "#6d4c41"
        body = []
        for part in str(measured).split("\n"):
            body += chunks(part)
        fig.text(.628, y, f"{key} {v}", fontsize=13, color=colr, va="top", fontweight="bold")
        for t in body:
            fig.text(.682, y, t, fontsize=9.5, va="top"); y -= .0118
        for t in chunks("決: " + rule):
            fig.text(.682, y, t, fontsize=9, va="top", color="#555555"); y -= .0112
        y -= .0065
    assert y > 0, y
    jst = lambda t: str(t + JST)[:16].replace("T", " ")
    fig.text(.008, .975, f"CX1_{no:02d}  {i}  {x['向き']}  {q.line_kind}  場面の足 {scene}  入る {jst(Te)}(日本時間) {E:.3f}   {PG.headline(sg, E, stop, tp)}", fontsize=15)
    fig.text(.008, .952, f"足は入る時刻までに閉じた物だけ。測った数は判定の時刻 {jst(Ts)} の物。○×の表: {ITEMS}", fontsize=10, color="#555555")
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"CX1_{no:02d}.png"; fig.savefig(p); plt.close(fig)
    print(p.name, i, p.stat().st_size, "見つからない山谷", {k: v for k, v in lost.items() if v})


if __name__ == "__main__":
    if sys.argv[1] == "pick": pick()
    elif sys.argv[1] == "tri": tri()
    else:
        D = Data()
        for a in sys.argv[2:]: draw(D, int(a))
