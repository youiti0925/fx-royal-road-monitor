"""実験。観測専用 / READY通知不可 / 売買未使用。手順FH2: 2 倍以上の全部の場面(主・重ね・抜けた足の三角 c・流し忘れの 5 場面)を 1 枚 6 場面で見る紙。
1 場面 = 左 場面の足(線・型の元の山谷・入る所・損切り・利確)+ 右 1 時間足(流れ・戻りの帯・利確の壁)。**入る時刻までに閉じた足だけ**。
○×の答え・勝ち負け・入った後の足は描かない。主の表は tables/step_dw8_main.csv.gz。
python3 -B code/step_fh2_sheets.py prep       線と足と帯を控える(scratchpad/fh2。控えが消えたら、また)
python3 -B code/step_fh2_sheets.py plan       並べ方の表 tables/step_fh2_plan.csv と確かめの数
python3 -B code/step_fh2_sheets.py sample     見本 2 枚(新しい名前)
python3 -B code/step_fh2_sheets.py run 秒 [k n] 無い枚を順に描く(k n で n 本に分けて並べて走らせる)(同じ名前は上書きしない。値が変わった枚は _v2…)
python3 -B code/step_fh2_sheets.py lookform   見た記録の空の下書き tables/step_fh2_look_template.csv(書いてある表は上書きしない)
python3 -B code/step_fh2_sheets.py fill       描いた枚の場所と指紋を下書きに入れる(enter・reason は変えない)"""
import hashlib
import os
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(HERE / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate
import numpy as np
import pandas as pd
import step_fh_sheets as FH

rd, JST, MIN, N, NR = FH.rd, FH.JST, FH.MIN, FH.N, FH.NR
OUT = Path(os.environ.get("FH2_OUT", ROOT / "docs/research/v7_scenes/step_fh")); W = Path("/tmp/claude-0/s/297670254253/scratchpad/fh2")
MIN["H4"] = 240                                  # 水平の線が 4 時間足の場面もある
CUT = 30                                          # 時期の境目を動かせる幅(件)。紙の数と、先が見える主の数を比べて選んだ
ADD = [f"X{6850 + k}" for k in range(5)]
DAY = np.timedelta64(1, "D"); GAP = 94 * DAY
TFJ = dict(M5="5分足", M15="15分足", H1="1時間足", H4="4時間足", D="日足", W="週足")


def main_rows():
    m = rd("step_dw8_main"); return m[m["2倍以上"] == "○"].sort_index()


def finals():
    line = next(v for v in (HERE / "FINAL32.md").read_text().split("\n") if v.startswith("- 最後の 20"))
    ids = re.findall(r"\b(?:BL|R|X)\d{4}\b", line.split(":", 1)[1] if ":" in line else line.split("):", 1)[-1])
    assert len(ids) == 20, ids
    return ids


def key_of():
    names = ("step_dw8_main", "step_ea_k36", "step_fs8_names", "step_fs9_scene_names", "step_fo_cols", "step_fr5_brk", "step_bl_tri", "step_cy_trades", "step_bj_pre")
    return hashlib.sha256(b"".join((TAB / f"{n}.csv.gz").read_bytes() for n in names if (TAB / f"{n}.csv.gz").exists())).hexdigest()[:16]


def sheet_key(b, ids):
    """1 枚の中身(表の行と線・名前・帯)の指紋。中身が変わった紙だけ描き直す。"""
    body = [(i, tuple(b.M.loc[i][["向き", "形", "入る時刻_utc", "入る値段", "損切り", "利確", "利確の種類"]]), b.S[i]) for i in ids]
    return hashlib.sha256(pickle.dumps(body, protocol=4)).hexdigest()[:16]


def prep():
    C = FH._load("fh2d65", HERE / "code/step_d65_cols.py"); c = C.Ctx(); d, NS = c.d, C.NS; W.mkdir(parents=True, exist_ok=True)
    K36 = FH._load("fh2k36", HERE / "code/step_cx2_k36.py"); kd = None
    FZ = Path("/tmp/claude-0/s/297670254253/scratchpad/fz/6/mine.pkl"); mine = pickle.loads(FZ.read_bytes())[1]
    G = FH._load("fh2fz6", HERE / "code/step_fz6_line.py")
    days = pd.concat([pd.read_csv(TAB / f"days/{x}_lines.csv", comment="#", dtype=str, keep_default_na=False) for x in ("2023-12-25", "2023-12-26", "2024-01-02")])
    M = main_rows(); _ = c.S; e5 = d.end["M5"]; out = {}
    (W / "bars.tmp").write_bytes(pickle.dumps({tf: (tuple(np.asarray(v) for v in d.arr[tf]), np.asarray(d.end[tf])) for tf in ("M5", "M15", "H1", "H4", "D", "W")})); (W / "bars.tmp").replace(W / "bars.pkl")
    brk = FH.breaks(); band = rd("step_ea_k36"); cy = c.T.set_index("id")["線の種類"]
    three = rd("step_fz8_3days") if (TAB / "step_fz8_3days.csv.gz").exists() else pd.read_csv(TAB / "step_fz8_3days.csv", comment="#", dtype=str, keep_default_na=False)
    for i, r in M.iterrows():
        T = NS(r["入る時刻_utc"]); back = None; name = ""; kind = ""; b_ = brk.get(i, "")
        if r["形"] in ("c", "c_cf"):
            j = i.replace("_cf", ""); q = c.bl.loc[j]; tf = q.tf; fns = [c.tri_fn(j, True), c.tri_fn(j, False)]
            name = f"三角の線({NR.tri(j + '_cf') if j + '_cf' in M.index else q['name']}・上下2本)"; kind = "三角 c" if r["形"] == "c" else "三角"
            anchors = [(q.tf, q[f"{u}_{x}_t"], float(q[f"{u}_{x}_px"])) for u in ("upper", "lower") for x in "ab"]
            b_ = b_ or q.c_break_t
        elif i in ADD:
            hit = three[(three["入る時刻"] == r["入る時刻_utc"]) & (three["向き"] == r["向き"])]; assert len(hit) == 1, i
            scene = hit.iloc[0]["場面の時刻"]; k = [k for k in mine if k[1] == scene and k[2] == r["向き"]]; assert len(k) == 1
            rep = mine[k[0]]["rep"]; tf = rep["tf"]; ln = rep["ln"]
            fns = [lambda n, ln=ln, tf=tf: float(ln[1]) if ln[2] == 0 else float(ln[1] + ln[2] * (G.PREV[tf][n] - ln[0]))]
            z = days[(days.after_back_t == scene) & (days.side == r["向き"]) & (days.tf == tf) & (days.type == str(rep["type"]))]
            z = z[z.after_outcome == "戻って返した"]; assert len(z) >= 1, (i, scene)
            z = z.iloc[0]; name = z["name"]; kind = {"1": "斜め", "2": "首", "3": "首", "4": "水平"}.get(str(rep["type"]), "線")
            back = NS(z.after_touch_t); b_ = z.time_utc
            anchors = [(z.tf, str(t)[:16], float(v)) for t, v in ((z.a_t, z.a_px), (z.b_t, z.b_px)) if str(t) and str(v)]
        else:
            x, Gr, B3 = c.S[i]; s = C.J.scene(d, x, Gr, B3[i]); z = s["r"]; tf = z.tf; fns = [s["fn"]]; back = NS(z.after_touch_t); b_ = b_ or str(z.time_utc)[:16]
            name = cy.get(i, "") or c.pre.at[i, "line_name"]
            if name == "型の線:型なしの線": name = "線(型なし)"
            name = NR.scene(i, name); kind = {"1": "斜め", "2": "首", "3": "首", "4": "水平"}.get(str(z.type), "線")
            anchors = [(z.tf, str(t)[:16], float(v)) for t, v in ((z.a_t, z.a_px), (z.b_t, z.b_px)) if str(t) and str(v)]
        lines = {}
        for t_ in dict.fromkeys((tf, "H1")):
            n_ = d.n_at(t_, T); end = d.end[t_][max(0, n_ - 140):n_]
            lines[t_] = [np.array([float(fn(int(np.searchsorted(e5, t, "right")) - 1)) if t >= e5[0] else np.nan for t in end]) for fn in fns]
        if i in band.index:
            q = band.loc[i]; bd = (float(q.band_lo), float(q.band_hi), q.band_tf) if q.band_lo else None
        else:                                                   # 帯の表に無い行は、その表を作った関数(step_cx2_k36.kept)
            kd = kd or K36.context(); o = K36.kept(kd, T, 1 if r["向き"] == "買い" else -1); rp = o["rp"]
            bd = None if rp is None else (float(rp["lo"]), float(rp["hi"]), rp["tf"])
        out[i] = dict(tf=tf, name=name, kind=kind, back=back, brk=b_, lines=lines, anchors=anchors, band=bd)
        if len(out) % 300 == 0: print(len(out), round(time.time() - T0), "秒", flush=True)
    (W / "scene.tmp").write_bytes(pickle.dumps(dict(key=key_of(), scenes=out))); (W / "scene.tmp").replace(W / "scene.pkl")
    print("prep", len(out), round(time.time() - T0), "秒")


class Book(FH.Book):
    def __init__(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
        fonts = sorted((f for f in font_manager.findSystemFonts() if "ipag" in f.lower() or "NotoSansCJK" in f), key=lambda f: (not f.lower().endswith("ipagp.ttf"), f))
        font_manager.fontManager.addfont(fonts[0]); plt.rcParams["font.family"] = font_manager.FontProperties(fname=fonts[0]).get_name()
        for k in ("text.antialiased", "lines.antialiased", "patch.antialiased"): plt.rcParams[k] = False
        self.mpl, self.plt = matplotlib, plt
        self.bars = pickle.loads((W / "bars.pkl").read_bytes()); z = pickle.loads((W / "scene.pkl").read_bytes())
        if z["key"] != key_of(): sys.exit("控えが今の表と合わない → prep をやり直す")
        self.S = z["scenes"]; self.M = main_rows(); self.hidden = set()
        assert set(self.M.index) == set(self.S)

    def panels(self, i):
        """[(足, 始め, 終わり)] = 左(場面の足)・右(1 時間足)。場面の足が 1・4 時間足の時は左 48 本・右 120 本。"""
        T = np.datetime64(self.M.at[i, "入る時刻_utc"], "ns"); tf = self.S[i]["tf"]; out = []
        for t_, nb in ((tf, 48 if tf in ("H1", "H4") else 72), ("H1", 120 if tf in ("H1", "H4") else 60)):
            n = int(np.searchsorted(self.bars[t_][1], T, "right")); out.append((t_, max(0, n - nb), n))
        return out

    def draw2(self, ax, i, side_no):
        r = self.M.loc[i]; s = self.S[i]; T = np.datetime64(r["入る時刻_utc"], "ns"); sg = 1 if r["向き"] == "買い" else -1
        tf, a, n = self.panels(i)[side_no]; arr, end_all = self.bars[tf]
        o, h, l, cl = (v[a:n] for v in arr); end = end_all[a:n]
        assert end[-1] <= T, (i, tf, "入った後の足が混じる")
        x = np.arange(len(o)); col = np.where(cl >= o, "#d62728", "#1f77b4")
        ax.vlines(x, l, h, color=col, lw=.8, zorder=2); body = np.minimum(o, cl)
        ax.vlines(x, body, body + np.maximum(np.abs(cl - o), 2e-3), color=col, lw=max(1.0, 160 / (len(o) + 2)), zorder=2)
        px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        vals = [h.max(), l.min(), px, stop, tp]; pad = (max(vals) - min(vals)) * .1; lo, hi = min(vals) - pad, max(vals) + pad
        band = s["band"] if side_no == 1 else None
        if band:
            b0, b1 = sorted(band[:2])
            if b1 >= lo and b0 <= hi: ax.axhspan(max(b0, lo), min(max(b1, b0 + (hi - lo) * .004), hi), color="#ffe0b2", zorder=.5)
        for y in s["lines"][tf]:
            y = y[-len(o):]; assert len(y) == len(o), (i, tf, len(y), len(o))
            if side_no == 1 and np.nanmax(y) - np.nanmin(y) > 1e-9:      # 右の段の斜めの線は、元の山谷より昔へは伸ばさない(足の切れ目で曲がって見える)
                y = np.where(end >= min(np.datetime64(t, "ns") for _f, t, _v in s["anchors"]), y, np.nan)
            ax.plot(x, y, color="#ff7f0e", lw=1.6, zorder=3)
        for atf, t, v in s["anchors"]:
            t = np.datetime64(t, "ns"); k = int(np.searchsorted(end, t, "left"))
            if k < len(end) and t > end[0] - np.timedelta64(MIN[tf], "m") and lo <= v <= hi: ax.plot([k], [v], "o", mfc="none", mec="#ff7f0e", mew=1.8, ms=10, zorder=4.5)
        for v, color, word in ((px, "#000000", picture_gate.entry_label(sg, px, stop, tp)), (stop, "#e60000", "損切り"), (tp, "#2ca02c", "利確")):
            ax.axhline(v, color=color, lw=1.2, zorder=1.5)
        if side_no == 0:                                                # 値段の名前は右の外。近い時は上下にずらす
            labs = sorted([[px, "#000000", picture_gate.entry_label(sg, px, stop, tp)], [stop, "#e60000", "損切り"], [tp, "#2ca02c", "利確"]]); at = [v for v, _c, _w in labs]; step = (hi - lo) * .095
            for _ in range(20):
                for k in (0, 1):
                    gap_ = step - (at[k + 1] - at[k])
                    if gap_ > 0: at[k] -= gap_ / 2; at[k + 1] += gap_ / 2
            for (v, color, word), y_ in zip(labs, at):
                ax.text(1.006, y_, f"{word}\n{v:.3f}", color=color, fontsize=8.5, va="center", ha="left", transform=ax.get_yaxis_transform(), linespacing=1.0)
        off = (hi - lo) * .05
        brk = np.datetime64(s["brk"], "ns") if s["brk"] else None
        for t, shape, color in ((brk, "^" if sg > 0 else "v", "#7b2cbf"), (s["back"], "o", "#8c564b")):
            if t is None or t > T or t <= end[0] - np.timedelta64(MIN[tf], "m"): continue
            k = int(np.searchsorted(end, t, "left"))
            if k >= len(end): continue
            y = l[k] - off if sg > 0 else h[k] + off
            if color == "#8c564b": y -= sg * off
            ax.plot([k], [y], shape, color=color, ms=8, zorder=4, ls="none")
        ax.set_ylim(lo, hi); ax.set_xlim(-1, len(o) + .5)
        ticks = [0, len(o) // 2, len(o) - 1]
        ax.set_xticks(ticks); ax.set_xticklabels([pd.Timestamp(end[k] + JST).strftime("%m/%d %H:%M") for k in ticks], fontsize=8)
        for lab, ha in zip(ax.get_xticklabels(), ("left", "center", "right")): lab.set_horizontalalignment(ha)
        ax.tick_params(axis="y", labelsize=8); ax.yaxis.set_major_formatter(self.mpl.ticker.FormatStrFormatter("%.2f"))
        note = TFJ[tf] + ("" if side_no == 0 else ("  帯なし" if not s["band"] else f"  戻りの帯 {min(s['band'][:2]):.2f}〜{max(s['band'][:2]):.2f}" + ("(絵の外)" if max(s["band"][:2]) < lo or min(s["band"][:2]) > hi else "")))
        ax.text(.005, .99, note, transform=ax.transAxes, va="top", ha="left", fontsize=9.5, bbox=dict(fc="white", ec="none", alpha=.75, pad=1))

    def outside2(self, ax, i):
        """右の段: 利確の壁になった山谷(丸。絵より前なら文)。"""
        r = self.M.loc[i]; sg = 1 if r["向き"] == "買い" else -1; tp = float(r["利確"]); _tf, a, n = self.panels(i)[1]
        end = self.bars["H1"][1][a:n]; first = end[0] - np.timedelta64(60, "m"); words = []
        for wtf, t in self.wall_points(i):
            if t is None: continue
            day = pd.Timestamp(t + JST).strftime("%y/%m/%d")
            if t > first: ax.plot([int(np.searchsorted(end, t, "left"))], [tp], "o", mfc="none", mec="#2ca02c", mew=2, ms=10, zorder=5); words.append(f"{TFJ[wtf]} {day}")
            else: words.append(f"◀{TFJ[wtf]} {day}")
        words += ["1円のキリ番"] if "キリ番" in r["利確の種類"] else []
        lo, hi = ax.get_ylim(); y = tp - sg * (hi - lo) * .02
        ax.text(.99, y, "利確の壁: " + "・".join(dict.fromkeys(words)), color="#1a6e1a", fontsize=8.5, ha="right", va="top" if sg > 0 else "bottom", transform=ax.get_yaxis_transform(), bbox=dict(fc="white", ec="none", pad=.5), zorder=6)

    def sheet(self, ids, path, title):
        plt = self.plt; fig = plt.figure(figsize=(22, 14), dpi=90)
        outer = fig.add_gridspec(3, 2, left=.027, right=.993, top=.915, bottom=.025, wspace=.085, hspace=.34)
        for slot, i in enumerate(ids):
            inner = outer[slot].subgridspec(1, 2, width_ratios=[1.15, 1], wspace=.22)
            ax = [fig.add_subplot(inner[k]) for k in (0, 1)]
            r = self.M.loc[i]; s = self.S[i]; sg = 1 if r["向き"] == "買い" else -1; px, stop, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
            self.draw2(ax[0], i, 0); self.draw2(ax[1], i, 1); self.outside2(ax[1], i)
            ok, risk, gain, rr = picture_gate.check(sg, px, stop, tp); assert ok, i
            when = pd.Timestamp(np.datetime64(r["入る時刻_utc"], "ns") + JST).strftime("%Y/%m/%d %H:%M")
            anchors = "・".join(dict.fromkeys(f"{pd.Timestamp(np.datetime64(t, 'ns') + JST).strftime('%m/%d %H:%M')} {v:.2f}" for _f, t, v in s["anchors"]))
            ax[0].set_title(f"{slot + 1}) {i}  {r['向き']}  日本 {when}  損切り {risk} pips / 利確 {gain} pips({rr:.2f}倍)\n"
                            f"{s['kind']}: {s['name']}" + ("  (c=抜けた足で入る)" if r["形"] == "c" else "") + f"\n{'橙の丸(型の山谷)' if s['kind'] == '首' else '橙の線の元(上下)' if len(s['anchors']) > 2 else '橙の線の元'}: {anchors}", fontsize=10, loc="left", linespacing=1.2)
        fig.suptitle(f"実験・観測専用(入ってよいではない)  {title}   橙=線と元の山谷  黒=入る値段  赤=損切り  緑=利確  紫の三角=抜けた足  茶の丸=戻った足  薄橙の帯=戻りの帯(右)  日本時間・入る時刻までの足だけ", fontsize=12, y=.992)
        fig.canvas.draw(); hit = FH.overlaps(self.mpl, fig)
        from PIL import Image
        from PIL.PngImagePlugin import PngInfo
        img = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)
        meta = PngInfo(); meta.add_text("fh_key", sheet_key(self, ids))
        tmp = path.parent / f".tmp_{os.getpid()}.png"
        try:
            img.quantize(palette=palette(), dither=Image.Dither.NONE).save(tmp, optimize=True, pnginfo=meta)
            os.link(tmp, path)                          # 同じ名前が先にあれば FileExistsError(上書きしない)。途中で止めても半端な絵は残らない
        finally:
            tmp.unlink(missing_ok=True)
        return hit


def palette():
    from PIL import Image
    base = ("#000000", "#e60000", "#2ca02c", "#ff7f0e", "#d62728", "#1f77b4", "#7b2cbf", "#8c564b", "#ffe0b2", "#1a6e1a")
    cols = [(g, g, g) for g in range(0, 256, 17)]
    for c in base:
        rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        cols += [tuple(round(255 + (v - 255) * a) for v in rgb) for a in (1, .75, .5, .25)]
    flat = [v for c in cols for v in c]; p = Image.new("P", (1, 1)); p.putpalette(flat + flat[-3:] * (256 - len(cols)))
    return p


def pack(b, ids):
    """1 枚 6 場面まで・同じ紙は 94 日以上離す。時刻の順の番号を紙の数 m で割った余りで分ける。
    m = (場面の数 ÷ 6)と(94 日の中に入る場面の数の最大)の大きい方 = これより少ない枚数では離せない。"""
    T = {i: np.datetime64(b.M.at[i, "入る時刻_utc"], "ns") for i in ids}; ids = sorted(ids, key=lambda i: (T[i], i))
    if not ids: return []
    t = np.array([T[i] for i in ids]); m = max(-(-len(ids) // N), int((np.searchsorted(t, t + GAP, "left") - np.arange(len(t))).max()))
    return [ids[k::m] for k in range(m)]


def chunks(b, ids):
    """離す決まりなし。時刻の順に 6 場面ずつ。"""
    ids = sorted(ids, key=lambda i: (b.M.at[i, "入る時刻_utc"], i))
    return [ids[k:k + N] for k in range(0, len(ids), N)]


def layout(b):
    """並べ方は 入る時刻・組・形・絵に写る足の時刻の範囲だけで決める(値段・勝ち負けは使わない)。最後の 20 も普通の場面。
    主は 6 つの時期を時刻の順に進め、先が写る物だけ外して後ろに詰める。時期の境目は等分の所の前後 CUT 件で時刻の間が一番空いた所。"""
    M = b.M; main = sorted((i for i in M.index if M.at[i, "組_合わせ"] == "主"), key=lambda i: (M.at[i, "入る時刻_utc"], i)); n = len(main)
    T = {i: np.datetime64(M.at[i, "入る時刻_utc"], "ns") for i in main}; t = np.array([T[i] for i in main]); cuts = [0]
    for k in range(1, FH.P):
        c = round(n * k / FH.P); cuts.append(max(range(c - CUT, c + CUT + 1), key=lambda q: (t[q] - t[q - 1], -abs(q - c))))
    per = [main[a:z] for a, z in zip(cuts, cuts[1:] + [n])]; out = set()
    while True:                                        # 94 日が取れない時期は、その紙では待つ(場面は外さない)
        streams = [[i for i in rows if i not in out] for rows in per]; A = []
        while any(streams):
            sh = []
            for q in sorted(streams, key=len, reverse=True):
                if q and all(abs(T[q[0]] - T[j]) >= GAP for j in sh): sh.append(q.pop(0))
            A.append(sh)
        bad = set(FH.seen_by(b, A))
        if not bad: break
        out |= bad
    groups = [("主(先が見えない順)", A), ("主(先が見える)", chunks(b, out)),
              ("重ね", chunks(b, [i for i in M.index if M.at[i, "組_合わせ"] == "重ね"])), ("c", chunks(b, [i for i in M.index if M.at[i, "形"] == "c"]))]
    sheets = [(g, sh) for g, ss in groups for sh in ss]
    assert sorted(i for _g, sh in sheets for i in sh) == sorted(M.index)
    return sheets


def plan():
    b = Book(); S = layout(b); seen = FH.seen_by(b, [sh for _g, sh in S])
    same = {}                                          # 同じ紙の中で、入った後が写る場所(全部)
    for _g, sh in S:
        for slot, j in enumerate(sh, 1):
            for i in sh:
                if i != j and i in FH.seen_by(b, [[i, j]]): same.setdefault(i, []).append(slot)
    for i, v in same.items(): assert i in seen, i
    rows = [dict(紙=no, 場所=slot, id=i, 組=b.M.at[i, "組_合わせ"], 形=b.M.at[i, "形"], 段=g, 先が見える="○" if i in seen else "", 写る紙=seen[i][0] if i in seen else "", 写る場所=seen[i][1] if i in seen else "",
                 同じ紙で写る場所="・".join(map(str, sorted(same.get(i, [])))))
            for no, (g, sh) in enumerate(S, 1) for slot, i in enumerate(sh, 1)]
    X = pd.DataFrame(rows)
    T = pd.to_datetime(b.M.入る時刻_utc)
    spaced = sum(int((T[sh].sort_values().diff().dropna() < pd.Timedelta(days=94)).sum()) for g, sh in S if g == "主(先が見えない順)")
    assert spaced == 0 and X.id.is_unique and len(X) == len(b.M)
    X.to_csv(TAB / "step_fh2_plan.csv", index=False)
    print("場面", len(X), "id の重なり 0 / 表の 2倍以上と同じ", set(X.id) == set(b.M.index), "| 紙", len(S), "| 主(見えない順)で 94日未満", spaced, "| 6未満の紙", sum(len(sh) < N for _g, sh in S))
    print("段ごとの紙", {g: sum(a == g for a, _s in S) for g, _ in S}, "段ごとの場面", X.段.value_counts(sort=False).to_dict())
    print("段ごとの先が見える", X[X.先が見える == "○"].段.value_counts().to_dict(), "| 同じ紙で写る印", int((X.同じ紙で写る場所 != "").sum()))


def plan_rows():
    return pd.read_csv(TAB / "step_fh2_plan.csv", dtype=str, keep_default_na=False)


def sample():
    b = Book(); X = plan_rows(); ban = FH.hidden() | set(finals())
    free = sorted((i for i in X.id if i not in ban and i.replace("_cf", "") not in ban), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    used = set()
    for s, want in ((1, ("水平", "斜め", "首", "三角", "三角 c", "水平")), (2, ("首", "水平", "斜め", "三角 c", "三角", "5"))):
        ids = []
        for w in want:
            i = next(i for i in free if i not in used and (b.S[i]["kind"] == w or (w == "5" and i in ADD))) if w != "5" else next((i for i in ADD if i not in used), None)
            ids.append(i); used.add(i)
        p = OUT / f"FH2_SAMPLE_{s:02d}.png"; k = 2
        while p.exists(): p = OUT / f"FH2_SAMPLE_{s:02d}_v{k}.png"; k += 1
        t = time.time(); pairs, gone = b.sheet(ids, p, f"FH2 見本 {s}")
        print(p.name, p.stat().st_size, "bytes", round(time.time() - t, 1), "秒 重なり", len(pairs), pairs[:4], "はみ出し", gone[:4], "\n  ", [(i, b.S[i]["kind"], b.S[i]["tf"]) for i in ids])


def number_path(b, no, ids):
    from PIL import Image
    p = OUT / f"FH2_{no:04d}.png"; k = 2; key = sheet_key(b, ids)
    while p.exists():
        if Image.open(p).text.get("fh_key") == key: return p, True
        p = OUT / f"FH2_{no:04d}_v{k}.png"; k += 1
    return p, False


def run(sec, k=0, n=1):
    b = Book(); X = plan_rows(); X["紙"] = X.紙.astype(int); total = int(os.environ.get("FH2_UPTO", X.紙.max())); done = 0; lost = 0; bad = []; big = []
    for no, g in X.groupby("紙", sort=True):
        if time.time() - T0 > sec or no > total: break
        if no % n != k: continue
        ids = g.sort_values("場所", key=lambda v: v.astype(int)).id.tolist(); p, have = number_path(b, no, ids)
        if have: continue
        try: pairs, gone = b.sheet(ids, p, f"FH2 {no:04d} / {X.紙.max():04d}")
        except FileExistsError: lost += 1; continue                   # もう 1 本が先に置いた
        done += 1
        if pairs or gone: bad.append(no)
        if p.stat().st_size > 300_000: big.append(no)
    print("描いた", done, "先に置かれた", lost, "字の重なりがある紙", bad[:20], "300KB 超", big, "まだ無い", sum(not (OUT / f"FH2_{m:04d}.png").exists() for m in range(1, total + 1)))


def lookform():
    f = TAB / "step_fh2_look_template.csv"
    if f.exists() and (pd.read_csv(f, dtype=str, keep_default_na=False).enter != "").any(): sys.exit("見た記録が書いてある表があるので上書きしない")
    X = plan_rows()
    X.rename(columns=dict(id="name")).assign(picture="", sha256="", enter="", reason="")[["name", "picture", "sha256", "enter", "reason", "紙", "場所"]].to_csv(f, index=False)
    print("下書き", len(X), "行", f)


def fill():
    f = TAB / "step_fh2_look_template.csv"; X = pd.read_csv(f, dtype=str, keep_default_na=False); got = {}
    for p in sorted(OUT.glob("FH2_[0-9]*.png"), key=lambda q: (q.stem[:8], len(q.stem), q.stem)): got[int(p.stem[4:8])] = p
    for n, r in X.iterrows():
        p = got.get(int(r.紙))
        if p is None or r.enter: continue
        X.at[n, "picture"] = str(p.relative_to(ROOT)); X.at[n, "sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    X.to_csv(f, index=False); print("絵が入った行", int((X.picture != "").sum()), "/", len(X))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); cmd = sys.argv[1]
    if cmd == "run": run(float(sys.argv[2]), *map(int, sys.argv[3:5]))
    else: dict(prep=prep, plan=plan, sample=sample, lookform=lookform, fill=fill)[cmd]()
