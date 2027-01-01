"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2 の分け B: K28 K33 K34 K36 K38 K39 K42 K43 の ○× を目で確かめる絵。
並べ方は step_cx1 と同じ(左に 6 つの足、右に 項目・○×・数・決まり)。足は入る時刻までに閉じた物だけ。勝ち負けは計算しない。
python3 -B step_cx2_facts.py id..  のあと  python3 -B step_cx2_pics_b.py id..
K39 は行ごとの○×ではなく、今の読みの山谷と前のアプリの波の点を重ねて見せる(FIX_HISTORY 1513 行目の決め)。"""
import importlib.util
import pickle
import re
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
for p in ("v7_reading/code", "v6/code", "v5/code"): sys.path.append(str(ROOT / "research_pdca" / p))


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG
CX = _load("cx2bcx1", "step_cx1_pics.py"); FX = _load("cx2bfx", "step_cx2_facts.py")
np, pd, plt, rd, JST = CX.np, CX.pd, CX.plt, CX.rd, CX.JST
AU = _load("cx2bau", "step_au_table.py")                   # K36 の帯は表と同じ関数で読む(作り直さない)
K36F = _load("cx2bk36", "step_cx2_k36.py")                  # 抜け返しの直し(K36_kept)
OUT = ROOT / "docs/research/v7_scenes/step_cx2"
OLD_BARS = dict(micro=30, short=100, medium=300, long=1000)          # 前のアプリ chart_reconstruction.SCALES
KS = "K28 K33 K34 K36 K38 K39 K42 K43".split()


def jst(t):
    return str(np.datetime64(t, "m") + JST)[5:].replace("T", " ")


def panel(ax, d, tf, T, count, fmt):
    o, h, l, c = d.arr[tf]; end = d.end[tf]; n = int(np.searchsorted(end, T, "right")); a = max(n - count, 0); assert end[n - 1] <= T
    CX.candles(ax, o[a:n], h[a:n], l[a:n], c[a:n], end[a:n], fmt); ax.set_xlim(-1, n - a + max(8, (n - a) // 5))
    return a, n


def idx(d, tf, t):
    return int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))


CK_necks = lambda d, T, tf: AU.read.necks(d, T, tf)
CK_prev5 = lambda d, j: AU.read.prev5(d, j)


def k36_info(d, T, sg):
    """表の k36_v8 と同じ関数で帯を読み、どの段で答えが決まったかの名前と、止め・抜け・戻り(・割れ)の1時間足を返す。"""
    kp = K36F.kept(d, T, sg); new, rp = dict(k36_v8=kp["v8"]), kp["rp"]
    if rp is None: return dict(ans=new["k36_v8"], kept="×", stage="帯の候補なし", text=("今の値段の下" if sg > 0 else "今の値段の上") + "で、4時間足ATR1本以内に帯が無い", marks=[], band=None)
    v = rp["v6"]; lo, hi = rp["lo"], rp["hi"]; atr4 = 100 * AU.read.atr_i(d, "H4", d.n_at("H4", T) - 1 - d.off.get("H4", 0))
    _o, h, l, c = d.arr["H1"]; n1 = d.n_at("H1", T); e1 = d.end["H1"]; Z, EPS = AU.Z, AU.EPS; bi = v["bi"]
    # 止めの足(step_aq_table.answer と同じ数え方。3本以内の続きは1回)
    i0 = max(1, int(np.searchsorted(e1, d.end[rp["tf"]][rp["a"]], "left"))); end = n1 if bi is None else min(bi, n1)
    near = lambda q: (q >= lo - Z - EPS) & (q <= hi + Z + EPS)
    q = (near(l[i0:end]) & (c[i0:end] > hi + EPS)) if sg < 0 else (near(h[i0:end]) & (c[i0:end] < lo - EPS))
    ix = np.flatnonzero(q) + i0; stops = [int(j) for k, j in enumerate(ix) if k == 0 or j - ix[k - 1] >= 3]
    assert len(stops) == v["stops"], ("止めの数が合わない", len(stops), v["stops"])
    marks = [(j, f"止{k}", "stop") for k, j in enumerate(stops, 1)]
    if bi is not None and bi < n1: marks.append((bi, "抜け", "brk"))
    if v["kr"] is not None: marks.append((int(v["kr"]), "戻り", "ret"))
    width = (hi - lo) * 100 / atr4; broke_at = None
    if bi is not None and bi + 1 < n1:
        a = (v["kr"] + 1) if v["kr"] is not None else bi + 1
        back = np.flatnonzero((c[a:n1] > hi + Z + EPS) if sg < 0 else (c[a:n1] < lo - Z - EPS))
        if len(back): broke_at = a + int(back[0])
    if bi is None: stage, text = "抜けの段(強い抜けが無い)", "一番後で帯の反対側にいた後に、強く抜けた足が無い(それより前の抜けは数えない)"
    elif v["stops"] < 2: stage, text = "止め2回の段", f"抜ける前の止めが {v['stops']} 回"
    elif v["cross_zone"] >= 4:                                  # MOMI=4 / WIDE=1(step_ar_table と同じ)
        stage, text = "もみ合いの段", f"直近120本で帯±1時間足ATRの外から外へ {v['cross_zone']} 回往復(4回以上で×)"
    elif width > 1.0 + EPS: stage, text = "帯の幅の段", f"帯の幅 = 4時間足ATRの {width:.2f} 倍(1倍を超えると×)"
    elif v["base"] == "割れた": stage, text = "逆に割れた段", "戻りの後に終値が帯の逆側へ出た(または今の値段が逆側)"
    elif v["base"] == "まだ": stage, text = "戻りの段(まだ)", "抜けた後、帯まで戻って止まった足がまだ無い"
    elif new["k36_v8"] != "○": stage, text = "帯からの距離の段", f"戻りはあるが今の値段が帯から1時間足ATR1本より離れた({v['dist_now']}pips)"
    else: stage, text = "全部通った", f"止め{v['stops']}回→抜け→戻り"
    word = K36F.table_word(kp["kept"])
    if kp["rev"] is not None:
        marks.append((kp["rev"][0], "抜け返し", "broke")); g = kp["again"]
        if g is not None:
            marks += [(g["bi"], "再抜け", "brk")] + [(j, f"再止{k}", "stop") for k, j in enumerate(g["stops"], 1)]
            if g["kr"] is not None: marks.append((int(g["kr"]), "再戻", "ret"))
        stage = "抜け返された段" if word == "×" else "抜け返された後、もう一度そろった"
        text = f"抜けた後 {jst(kp['rev'][1])} に帯の反対側へ抜け返された(抜けと同じ決まり:{kp['rev'][2]})" + ("" if g is None else f"。その後の抜けは {jst(g['t'])}、止め{len(g['stops'])}回、戻り={g['base']}")
    text += f"。今の答え K36_v8={new['k36_v8']} → 直した K36_kept={word}"
    if stage == "逆に割れた段" and broke_at is not None: marks.append((broke_at, "割れ", "broke"))
    return dict(ans=new["k36_v8"], kept=word, stage=stage, text=text, marks=marks, band=(rp["tf"], float(lo), float(hi)), stops=len(stops))


def neck_outer(d, v, nm):
    """首の型で「型より外の値段」を出した足(step_bu_neck.neck_cols と同じ範囲: 型の初めの20本前〜型の終わり)。-> (足の番号, 値段) か None"""
    if nm["name"] == "なし" or "neck_extreme_excess_atr" not in v["neckc"]: return None
    ex = float(v["neckc"]["neck_extreme_excess_atr"])
    if ex <= 0: return None
    tf = v["stf"]; top = nm["name"].split("(")[0] in ("二つの山", "三尊"); sg = 1 if top else -1
    a, b = idx(d, tf, nm["a_t"]), idx(d, tf, nm["b_t"]); a0 = max(0, a - 20); w = d.arr[tf][1 if top else 2][a0:b + 1]
    j = a0 + int(np.argmax(sg * w)); y = float(d.arr[tf][1 if top else 2][j])
    n = d.n_at(tf, np.datetime64(v["T"], "ns")); ext = max(sg * float(nm["a_px"]), sg * float(nm["b_px"]))
    got = (sg * y - ext) / float(d.X["atr"][tf][n - 1])
    assert abs(got - ex) < .02, ("型より外の値段が合わない", got, ex)
    return j, y


def k36_marks(ax, d, k36, a, sg):
    """K36 の止め・抜け・戻り・抜け返し(1時間足の絵)。"""
    _o, h1, l1, c1 = d.arr["H1"]; out_left = []
    for j, word, kind in k36["marks"]:
        if j < a: out_left.append(word); continue
        up = (sg > 0) == (kind in ("stop", "brk"))          # 買い: 止めは上から抑えた足、戻りは下で支えた足
        y = {"brk": c1[j], "broke": c1[j]}.get(kind, h1[j] if up else l1[j])
        mk = {"stop": "v" if up else "^", "brk": "*", "ret": "^" if not up else "v", "broke": "X"}[kind]
        ax.plot(j - a, y, mk, ms=12 if kind == "brk" else 8, mfc="#6c3483", mec="white", zorder=6)
        ax.annotate(word, (j - a, y), textcoords="offset points", xytext=(0, 9 if up else -16), ha="center", fontsize=9, color="#4a235a", fontweight="bold", zorder=7)
    if out_left: ax.text(.01, .02, "絵の左の外: " + "・".join(out_left), transform=ax.transAxes, fontsize=9, color="#4a235a")


def text_rows(v, x, k36):
    """-> [(項目, ○×, 測った数, 決まり)]。○× は表(x)の値。数は facts の控え。"""
    wy, F, neck, k39 = v["wy"], v["F"], v["neckc"], v["k39"]; one = F["one"]
    m = re.search(r"抜け幅([\d.]+)pips=5分ATRの([\d.]+)倍.*?次の足は(同じ向き|逆)[((]([+\-\d.]+)pips", one.get("K28_why", ""))
    n28 = f"抜けの足の実体が線の外へ {m[1]}pips = 5分ATRの {m[2]} 倍。次の足は{m[3]}({m[4]}pips)" if m else one.get("K28_why", "")
    nm = v["necks"]["bottoms" if v["side"] == "買い" else "tops"]
    n33 = (f"首の型={nm['name']}、首 {nm['neck_px']:.3f}。首がはっきり={'○' if neck.get('neck_is_extreme') == '○' and neck.get('neck_head_out') != '×' else '×'}"
           f"(型より外の値段が {neck.get('neck_extreme_excess_atr')}ATR ある。0 以下なら一番外)") if nm["name"] != "なし" else "入る向きの二つの山(底)・三尊が無い"
    if x["K33"] == "まだ": n33 += "。首をまだ実体で抜けていないので「まだ」"
    bf = F.get("bf5", {})
    m = re.search(r"差([\d.]+)pips=.*?の([\d.]+)倍", one.get("K34_why", ""))
    n34 = f"2つの高さの差 {m[1]}pips = ATRの {m[2]} 倍。間の振れ(実体の端から)= ATRの {bf.get('k34_mid_body_atr')} 倍" if m else "二つの山(底)が無い"
    n36 = ((f"帯 {k36['band'][0]} {k36['band'][1]:.3f}〜{k36['band'][2]:.3f}。" if k36["band"] else "") + f"決まった段=「{k36['stage']}」: {k36['text']}。" + ("左の1時間足の絵に止め・抜け・戻りの印" if k36["band"] else ""))
    n38 = wy.get("K38", "") + (f"。首の型は首がはっきりの時だけ○(型より外 {neck.get('neck_extreme_excess_atr')}ATR)" if neck else "")
    if neck and float(neck.get("neck_extreme_excess_atr", 0)) > 0: n33 += "。その外の足は「型を見る足」の絵の赤い×"
    n39 = (f"数えたのは前のアプリが見た範囲の中だけ(橙の薄い色。直近{OLD_BARS.get(k39['scale'], '?')}本の中の、前のアプリの一番古い点から後): 同じ点 {k39['same']}・前のアプリだけ {k39['old_only']}・今の読みだけ {k39['new_only']}。前のアプリの型={k39['best'].get('kind', 'なし')}"
           f"({'まだ候補' if k39['best'].get('status') == 'forming' else k39['best'].get('status', '')})、今の型={nm['name']}")
    k42 = F.get("k42", {})
    n42 = f"抜けた足から入るまでの、入る向きの一番大きい実体 = ATRの {k42.get('k42_max_body_atr')} 倍"
    w = one.get("K43_why", "")
    d1 = re.search(r"深さ([\d.]+)ATR", w); d2 = re.search(r"戻り(\d+)回", w); d3 = re.search(r"返しの幅[^ ]*?([\d.]+)pips", w)
    b3 = F.get("bb3", {}); b3 = b3[0] if isinstance(b3, tuple) else b3
    n43 = (f"戻りの回数 {d2[1] if d2 else '?'} 回。戻りの深さ = 抜けた後に進んだ幅から {b3.get('k43_depth_atr_movepre_scene')}ATR"
           f"(進んだ幅 {b3.get('k43_movepre_pips')}pips)")
    return [
        ("K28 終値の実体で抜けた", x["K28"], n28, "実体の終値で ATR×0.3 以上外へ+次の足も同じ向き"),
        ("K33 下の足の反転の型", x["K33"], n33, "二つの山(底)・三尊が首を実体で抜けて成立。首がはっきりしない型は×(AIの仮)"),
        ("K34 二つの山(底)の高さ", x["K34"], n34, "高さの差 ATR×0.5 以内、かつ間の振れ ATR×0.5 以上(後はAIの仮)"),
        ("K36 役割が変わった線", x["K36"], n36, "2回抑えられ、強く抜け、逆の役になった帯で入る"),
        ("K38 どの型か認識した", x["K38"], n38, "型の名前が付き、形がはっきりしている"),
        ("K39 波の形(○×なし)", "—", n39, "型の点を1つずつ絵で示す。「型を見る足」の絵:●今の読み ◇前のアプリ"),
        ("K42 実体がATR1倍以上", x["K42"], n42, "抜けの向きに実体 ATR×1.0 以上の足"),
        ("K43 戻って返した", x["K43"], n43, "線まで戻り、深さ ATR×0.3〜1.0、戻り1〜2回"),
    ]


def draw(d, i, v, x, no):
    entry = FX.TIME == "entry"
    if entry and not FX.ITEMS:                                     # CK の表が出るまで: ○× は入る時刻で作り直した値
        x = x.copy()
        for k in KS: x[k] = v["A"].get(k, x[k])
    T = np.datetime64(v["T"], "ns"); sg = 1 if v["side"] == "買い" else -1; stf, ltf = v["stf"], v["ltf"]
    fig = plt.figure(figsize=(21, 12.5)); gs = fig.add_gridspec(3, 3, width_ratios=[1, 1, 1.15], hspace=.22, wspace=.16, left=.035, right=.99, top=.92, bottom=.04)
    k36 = k36_info(d, T, sg); wy_band = k36["band"]; x = x.copy(); x["K36"] = k36["kept"]
    nm = v["necks"]["bottoms" if sg > 0 else "tops"]; outer = neck_outer(d, v, nm)
    for k, (tf, name, _key, count) in enumerate(CX.TFS):
        ax = fig.add_subplot(gs[k // 2, k % 2])
        if tf == "M5":
            starts = [idx(d, "M5", v["ev"].get("a_t") or v["T"])]
            count = int(min(max(int(np.searchsorted(d.end["M5"], T, "right")) - min(starts) + 5, 60), 170))
        need = [j for j, _w, _k in k36["marks"]] if tf == "H1" else []
        if tf == v["stf"]:
            if nm["name"] != "なし": need.append(idx(d, tf, nm["a_t"]))
            if outer: need.append(outer[0])
        if need: count = int(min(max(count, int(np.searchsorted(d.end[tf], T, "right")) - min(need) + 5), 400))
        a, n = panel(ax, d, tf, T, count, slice(5, 10) if tf in ("W", "D") else slice(5, 16))
        ax.set_title(name + ("(場面の線の足)" if tf == ltf else "") + ("(型を見る足)" if tf == stf else ""), fontsize=11, loc="left")
        lo, hi = ax.get_ylim()
        if wy_band:
            b0, b1 = wy_band[1], wy_band[2]
            if b1 >= lo and b0 <= hi:
                ax.axhspan(max(b0, lo), min(b1, hi), color="#8e44ad", alpha=.16, zorder=0); ax.text(0, min(b1, hi), "役割の帯(K36)", fontsize=8, color="#6c3483", va="top")
        if tf == "H1" and k36["marks"]: k36_marks(ax, d, k36, a, sg)
        if tf == ltf and v["ln"] is not None:                      # 場面の線と触れた点
            ia, pa, ib, sl, tc = v["ln"]; xs = np.arange(max(ia, a), n)
            ax.plot(xs - a, pa + sl * (xs - ia), color="#b8860b", lw=1.6, zorder=3)
            for p, word in [(ia, "線の端"), (ib, "線の端")] + [(int(t), "触れ") for t in tc]:
                if a <= p < n:
                    y = pa + sl * (p - ia); ax.plot(p - a, y, "o", ms=8, mfc="none", mec="#b8860b", mew=1.6, zorder=4)
                    ax.annotate(word, (p - a, y), textcoords="offset points", xytext=(0, -14 if sg > 0 else 8), ha="center", fontsize=8, color="#7d6608")
        if tf == "M5":
            lo, hi = ax.get_ylim(); ax.set_ylim(lo - (hi - lo) * .10, hi); lo2 = lo - (hi - lo) * .10
            width = ax.get_xlim()[1] - ax.get_xlim()[0]; last = -1e9
            marks = [(idx(d, "M5", t), w) for t, w in ((v["ev"].get("brk_t"), "①"), (v["ev"].get("dec_t"), "②"), (v["ev"].get("touch_t"), "③"), (v["ev"].get("back_t"), "④")) if t]
            for j, w in sorted(marks):                             # 番号は下の端に横に並べる(線は出来事の足)
                if not a <= j < n: continue
                tx = max(j - a, last + width * .04); last = tx; y = lo2 + (hi - lo2) * .025
                ax.axvline(j - a, color="#2e7d32", ls=":", lw=1, zorder=1)
                ax.plot([j - a, tx], [lo2 + (hi - lo2) * .09, lo2 + (hi - lo2) * .06], color="#2e7d32", lw=.8)
                ax.text(tx, y, w, fontsize=11, color="#1b5e20", ha="center", va="bottom")
            CX.level(ax, float(x["入る値段"]), PG.entry_label(sg, float(x["入る値段"]), float(x["損切り"]), float(x["利確"])), "black", n - a, lw=.9)
            CX.level(ax, float(x["損切り"]), "損切り", "#c0392b", n - a, "--"); CX.level(ax, float(x["利確"]), "利確", "#2471a3", n - a, "--")
        if tf == stf:                                              # 型の点と首、K39 の重ね
            o_, h, l, c = d.arr[tf]; k39 = v["k39"]
            for pts, mk, col, ms, off in ((k39["new"], "o", "black", 4, 0), (k39["old"], "D", "#e67e22", 8, 0)):
                for p, s in pts:
                    if a <= p < n:
                        y = h[p] if s == "H" else l[p]
                        ax.plot(p - a, y, mk, ms=ms, mfc="none" if mk == "D" else col, mec=col, mew=1.4, zorder=5)
            if nm["name"] != "なし":
                for no_, key in ((1, "a"), (2, "b")):
                    j = idx(d, tf, nm[f"{key}_t"])
                    if a <= j < n:
                        ax.annotate(f"型{no_}", (j - a, nm[f"{key}_px"]), textcoords="offset points", xytext=(0, -24 if sg > 0 else 16), ha="center", fontsize=10, color="#6c3483", fontweight="bold")
                CX.level(ax, float(nm["neck_px"]), f"首({nm['name']})", "#6c3483", n - a, "--")
            if outer and a <= outer[0] < n:
                j, y = outer; up = nm["name"].split("(")[0] in ("二つの山", "三尊")
                ax.plot(j - a, y, "x", ms=11, mew=2.6, color="#c0392b", zorder=7)
                ax.annotate("型より外の足", (j - a, y), textcoords="offset points", xytext=(0, 9 if up else -17), ha="center", fontsize=9, color="#c0392b", fontweight="bold", zorder=7)
            if k39["old"]:
                first = min(p for p, _ in k39["old"])
                ax.axvspan(max(first - a, 0) - .5, n - a - .5, color="#e67e22", alpha=.10, zorder=0)
                ax.text(max(first - a, 0), .17, "点を数えた範囲(K39)", transform=ax.get_xaxis_transform(), fontsize=8, color="#a04000", va="bottom")
        CX.labels(ax)
    axt = fig.add_subplot(gs[:, 2]); axt.axis("off"); y = 1.0
    for item, mark, num, rule in text_rows(v, x, k36):
        col = {"○": "#1e8449", "×": "#c0392b"}.get(mark, "#555555")
        axt.text(0, y, f"{mark}  {item}", fontsize=13, fontweight="bold", color=col, va="top"); y -= .024
        for line in textwrap.wrap("数: " + num, 47):
            axt.text(.02, y, line, fontsize=10.5, va="top"); y -= .0185
        for line in textwrap.wrap("決まり: " + rule, 47):
            axt.text(.02, y, line, fontsize=10, va="top", color="#555555"); y -= .0178
        y -= .012
    diff = [k for k in KS if k not in ("K36", "K39") and v["A"].get(k) != x[k]]
    if f"k36_v8={k36['ans']})" not in v["wy"].get("K36", ""):
        print("K36 控えと違う", i, k36["ans"], v["wy"].get("K36"))
    if diff: axt.text(0, y, "作り直した答えが表と違う: " + " ".join(f"{k}={v['A'].get(k)}" for k in diff), fontsize=11, color="#c0392b", va="top")
    head = PG.headline(sg, float(x["入る値段"]), float(x["損切り"]), float(x["利確"]))
    note = "" if not entry else ("○×は CK の表" if FX.ITEMS else "○×は入る時刻で作り直した値(CK の表はまだ)") + "。K36 は直した K36_kept。"
    fig.suptitle(f"実験・観測専用   {note}{i}  {v['side']}  入る {jst(v['T'])}(日本時間)   {head}\n足は入る時刻までに閉じた物だけ。緑の点線=5分足の出来事(①外へ出た ②抜けた ③戻った ④返した)、金色=場面の線と触れた点、紫=首と役割の帯", fontsize=13)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"CX2_B{'K' if entry else ''}_{no:02d}.png"; fig.savefig(p, dpi=85); plt.close(fig)
    if p.stat().st_size > 500_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(colors=96).save(p, optimize=True)
    print(p.name, i, p.stat().st_size, "表と違う", diff)


def pick(first=("X1684", "X0407")):
    """各項目の○と×が3つ(無ければある分)そろうまで、くじで場面を足す。最後の20は使わない。"""
    X = rd(FX.TRADES); ban = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l))); assert len(ban) == 20
    X = X[~X.id.isin(ban) & (X["形"] == "e2")].reset_index(drop=True); ks = [k for k in KS if k != "K39"]
    need = {(k, m): min(3, int((X[k] == m).sum())) for k in ks for m in ("○", "×")}
    R = np.random.RandomState(20270123); got = list(first)
    have = {key: int((X[X.id.isin(got)][key[0]] == key[1]).sum()) for key in need}
    while any(have[key] < need[key] for key in need):
        gain = np.zeros(len(X))
        for (k, m), n in need.items():
            if have[(k, m)] < n: gain += (X[k] == m).values * (1 + 2 * (int((X[k] == m).sum()) < 100))
        gain[X.id.isin(got)] = -1
        i = int(R.choice(np.flatnonzero(gain == gain.max()))); got.append(X.id[i])
        for k, m in need: have[(k, m)] += int(X[k][i] == m)
    for key in need: print(key, have[key], "表の中の数", int((X[key[0]] == key[1]).sum()))
    print("場面", len(got), " ".join(got))


def pick_k36():
    """K36 が直しで変わる行から 3、変わらない○から 2 をくじで。X3540 は必ず入れる。最後の 20 は使わない。線の場面だけ。"""
    R = rd("step_cx2_k36.csv.gz"); ban = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l))); assert len(ban) == 20
    R = R[(R["形"] == "e2") & ~R.id.isin(ban | {"X3540"})]; r = np.random.RandomState(20270124)
    ch = R[(R.K36_v8 == "○") & (R.K36_kept == "×")].id.tolist(); same = R[(R.K36_v8 == "○") & (R.K36_kept == "○")].id.tolist()
    got = ["X3540"] + [str(i) for i in r.choice(ch, 3, replace=False)] + [str(i) for i in r.choice(same, 2, replace=False)]
    print("変わる", len(ch), "変わらない○", len(same), "引いた", " ".join(got))


def main(ids):
    store = pickle.loads(FX.cache().read_bytes()); X = FX.table(); d = CX.Data().d
    ban = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", next(l for l in (HERE / "FINAL32.md").read_text().splitlines() if "最後の 20(" in l))); assert len(ban) == 20
    for no, i in enumerate(ids, 1):
        assert i not in ban; draw(d, i, store[i], X.loc[i], no)


if __name__ == "__main__":
    pick() if sys.argv[1:] == ["pick"] else pick_k36() if sys.argv[1:] == ["pick_k36"] else main(sys.argv[1:])
