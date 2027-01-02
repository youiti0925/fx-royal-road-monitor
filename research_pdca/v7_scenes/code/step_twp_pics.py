"""実験。観測専用 / READY通知不可 / 売買未使用。手順TW の数える前の絵: 当たった側のある計画を全部、1 枚 4 場面(15分足と5分足)。
当たった 1 分の始まりまでに閉じた足だけ。勝ち負け・出た時刻は作らない。run()・outcome()・place() は呼ばない。
(place は門の後の入口専用なので、同じ部品 window / first_hit / live_bars を同じ順で使って当たった側と時刻だけを出す)
python3 -B step_twp_pics.py list                      -> 場面の数と、look_names の形との確かめ
python3 -B step_twp_pics.py draw 始め 終わり [出す所]  -> TWP_001.png …(同じ名前は上書きしない)。終わりの番号の絵も描く
python3 -B step_twp_pics.py check                     -> 表 tables/step_twp_pics.csv を書き、足の時刻・線の値段・名前を確かめる"""
import importlib.util
import os
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"; CODE = HERE / "code"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

OUT = ROOT / "docs/research/v7_scenes/step_twp"
CSV = TAB / "step_twp_pics.csv"
SIDE_WORD = {"up": "上の買い", "down": "下の売り"}


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


TW = _load("twp_tw", "step_tw_both.py")
R = _load("twp_rc4", "step_rc4_both.py")
at = R.at
NS = lambda s: np.datetime64(str(s)[:16], "ns")
jst = lambda t: (pd.Timestamp(t) + pd.Timedelta("9h")).strftime("%Y/%m/%d %H:%M")


def setup():
    """-> (場面の一覧, 足 d, 三角の線の表)。場面 = (計画の行, 当たった側, 当たった時刻, 本体か, 2倍の側だけの形か)"""
    plans, d = TW.plans_real()
    m1 = _load("twp_eng", "royal_engine_by_designer.py").load()[0]; assert str(m1.t.max()) < "2024-02-01"
    assert not TW.plan_problems(plans)
    TW.check_slots(plans, m1, d)
    b = TW._bars(m1); t = b.t.astype("datetime64[s]").astype(np.int64)
    scenes = []
    for r in plans.to_dict("records"):
        assert r["id"] not in TW.EXCLUDE20
        P = int(np.datetime64(r["計画の時刻"][:16], "s").astype(np.int64))
        i0, i1, _end, _done = TW.window(t, TW.TF_SEC[r["線の足"]], P, TW.live_bars(r["交わるまでの本数"]))
        E = {p: float(r[f"{p}_計画_線"]) for p, _s in TW.SIDES}
        got = {}
        for form, placed in (("本体", ["up", "down"]), ("片", [p for p, _s in TW.SIDES if r[f"{p}_計画_2倍以上"] == TW.OK])):
            if not placed: continue
            side, k = TW.first_hit(b, i0, i1, {p: E[p] for p in placed})
            if side in E:
                got.setdefault(side, [np.datetime64(b.t[k], "ns"), set()])[1].add(form)
        for side, (hit, forms) in sorted(got.items(), key=lambda v: v[1][0]):
            scenes.append((r, side, hit, "本体" in forms, "片" in forms))
    scenes.sort(key=lambda s: (s[0]["計画の時刻"], s[0]["id"], s[2]))
    bl = R.rd("step_bl_tri.csv.gz").set_index("id", drop=False)
    return scenes, d, bl


def names(scenes):
    return [f"TW_{r['id']}_{side}" for r, side, _h, _a, _b in scenes]


def candles(ax, o, h, l, c):
    x = np.arange(len(c)); up = c >= o; col = np.where(up, "#d04040", "#3060c0")
    ax.vlines(x, l, h, color=col, linewidth=.8)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .66, bottom=np.minimum(o, c), color=col, linewidth=0)


def draw(axes, d, bl, scene):
    """-> 確かめの控え(足の最後の時刻・描いた値段)"""
    r, side, hit, _a, _b = scene
    P = NS(r["計画の時刻"]); ltf, U, D, P2, _name = R.lines(d, ("bl", bl.loc[r["id"]].to_dict())); assert P2 == P and ltf == r["線の足"]
    n_plan = d.n_at(ltf, P)
    px = {p: {k: float(r[f"{p}_計画_{k}"]) for k in ("線", "損切り", "利確")} for p, _s in TW.SIDES}
    rec = dict(ends=[], levels=[], slant=[float(at(U, n_plan)), float(at(D, n_plan))])
    for ax, tf, base, cap in zip(axes, ("M15", "M5"), (90, 80), (200, 220)):
        end_all = d.end[tf]
        n = int(np.searchsorted(end_all, hit, "right"))
        ip = int(np.searchsorted(end_all, P, "right"))            # 計画の時刻までに閉じた本数
        first_pt = d.end[ltf][min(U[0], D[0])]
        want = max(base, n - int(np.searchsorted(end_all, first_pt)) + 8, n - ip + 40)
        a = n - min(want, max(cap, n - ip + 40))
        o, h, l, c = (v[a:n] for v in d.arr[tf]); end = end_all[a:n]; N = len(c)
        rec["ends"].append(end[-1])
        candles(ax, o, h, l, c)
        right = N * .34                                           # 右の余白(値段の名前を書く所)
        # 斜めの線。足の終わりの時刻 -> 線の足の番号(描く足の先は 1 本ずつ延ばす)
        xs = np.arange(0, N + int(N * .06) + 1)
        ext = np.array([end[i] if i < N else end[-1] + (i - N + 1) * np.timedelta64(TW.TF_SEC[tf], "s") for i in xs])
        k = np.searchsorted(d.end[ltf], ext, "left")
        for ln in (U, D):
            ys = np.where(k >= ln[0], [float(at(ln, int(j))) for j in k], np.nan)
            ax.plot(xs, ys, color="#ff8800", linewidth=1.7)
            for pt in (ln[0], ln[2]):
                w = int(np.searchsorted(end, d.end[ltf][pt], "left"))
                if 0 <= w < N and d.end[ltf][pt] >= end[0]: ax.plot([w], [float(at(ln, pt))], "o", color="#ff8800", markersize=4)
        lo = float(min(l.min(), *(px[p]["損切り"] for p in px), *(px[p]["線"] for p in px)))
        hi = float(max(h.max(), *(px[p]["損切り"] for p in px), *(px[p]["線"] for p in px)))
        rng = hi - lo
        inside = {p: lo - rng * .8 <= px[p]["利確"] <= hi + rng * .8 for p in px}
        for p in px:
            if inside[p]: lo, hi = min(lo, px[p]["利確"]), max(hi, px[p]["利確"])
        pad = (hi - lo) * .09; ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(-1, N + right)
        xp = ip - a - .5                                          # 計画の時刻
        ax.axvline(xp, color="#606060", linewidth=1, linestyle=":")
        ax.axvline(N - .5, color="#8020c0", linewidth=.8)
        ax.text(xp - .5, lo - pad * .85, "計画", color="#404040", fontsize=8, ha="right")
        labels = []
        for p, _s in TW.SIDES:
            ls = "-" if p == "up" else (0, (5, 3)); half = "上" if p == "up" else "下"
            for key, word, col in (("線", SIDE_WORD[p], "black"), ("損切り", f"{half}の損切り", "#d00000"), ("利確", f"{half}の利確", "#008000")):
                v = px[p][key]
                rec["levels"].append((p, key, v))
                if key == "利確" and not inside[p]:
                    ax.text(.70, .98 if p == "up" else .02, f"{'↑' if p == 'up' else '↓'}{word} {v:.3f}(枠の外)", transform=ax.transAxes,
                            ha="right", va="top" if p == "up" else "bottom", color=col, fontsize=8)
                    continue
                ax.hlines(v, min(xp, N * .74), N + right * .12, color=col, linewidth=1.1, linestyle=ls)
                labels.append((v, f"{word} {v:.3f}", col))
        labels.sort(); y0, y1 = ax.get_ylim(); gap = (y1 - y0) * .054
        ys = [v for v, _w, _c in labels]
        for i in range(1, len(ys)): ys[i] = max(ys[i], ys[i - 1] + gap)
        over = ys[-1] - (y1 - gap * .6) if ys else 0
        if over > 0:
            ys[-1] -= over
            for i in range(len(ys) - 2, -1, -1): ys[i] = min(ys[i], ys[i + 1] - gap)
        for (v, word, col), y in zip(labels, ys):
            ax.plot([N + right * .12, N + right * .17], [v, y], color=col, linewidth=.7)
            ax.text(N + right * .18, y, word, color=col, fontsize=8, va="center")
        ax.text(N - 1, hi + pad * .25, f"当たった({SIDE_WORD[side]})", color="#8020c0", fontsize=8, ha="right")
        step = max(N // 4, 1); ticks = np.arange(0, N, step)
        ax.set_xticks(ticks); ax.set_xticklabels([pd.Timestamp(end[i] + np.timedelta64(9, "h")).strftime("%d日%H:%M") for i in ticks], fontsize=7)
        ax.tick_params(axis="y", labelsize=7); ax.grid(alpha=.2)
        ax.yaxis.get_major_formatter().set_useOffset(False)
        ax.text(.01, .98, {"M15": "15分足", "M5": "5分足"}[tf], transform=ax.transAxes, va="top", fontsize=9, bbox=dict(fc="white", ec="none", alpha=.8))
    return rec


def figure(d, bl, scenes, s):
    """s = 絵の番号(0 から)。-> (fig, 控えの一覧)"""
    part = scenes[s * 4:s * 4 + 4]; total = (len(scenes) + 3) // 4
    fig = plt.figure(figsize=(24, 14), dpi=80)
    outer = fig.add_gridspec(2, 2, left=.024, right=.995, top=.885, bottom=.025, wspace=.07, hspace=.28)
    recs = []
    for slot, scene in enumerate(part):
        r, side, hit, main_form, one_form = scene
        inner = outer[slot].subgridspec(1, 2, wspace=.13)
        axes = [fig.add_subplot(inner[0, k]) for k in range(2)]
        recs.append(draw(axes, d, bl, scene))
        pos = outer[slot].get_position(fig)
        note = "" if main_form and one_form else "(両側を置く形だけ)" if main_form else "(2倍の側だけ置く形だけ)"
        tfw = {"M5": "5分足", "M15": "15分足"}[r["線の足"]]
        fig.text(pos.x0, pos.y1 + .056, f"{s * 4 + slot + 1}) {r['id']}  {r['形']}  線の足 {tfw}  計画 日本 {jst(r['計画の時刻'])}  当たった {jst(hit)}", fontsize=11)
        fig.text(pos.x0, pos.y1 + .033, f"当たった側: {SIDE_WORD[side]}{note}", fontsize=11, color="#8020c0")
        for j, (p, sg) in enumerate(TW.SIDES):
            v = [float(r[f"{p}_計画_{k}"]) for k in ("線", "損切り", "利確")]
            ok = picture_gate.check(sg, *v)[0]
            fig.text(pos.x0 + j * (pos.width / 2), pos.y1 + .01, f"{SIDE_WORD[p]}: {picture_gate.headline(sg, *v)}", fontsize=10, color="black" if ok else "#d00000")
    fig.suptitle(f"実験・観測専用。{picture_gate.NOTICE}  TWP {s + 1}/{total}   橙=三角の上と下の線  黒=置く値段(計画の時の値のまま横)  赤=損切り  緑=利確  実線=上の買い / 点線=下の売り  "
                 f"灰の縦点線=計画の時刻\n紫の縦線=当たった時刻  日本時間・当たった1分の前に閉じた足だけ・足は売値(買いは買値で当たる)", fontsize=11.5, y=.99)
    return fig, recs


def save(fig, path):
    fig.canvas.draw()
    img = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)
    tmp = path.parent / f".tmp_{os.getpid()}.png"
    try:
        for colors in (64, 32, 16):
            img.quantize(colors=colors, dither=Image.Dither.NONE).save(tmp, optimize=True)
            if tmp.stat().st_size <= 300_000: break
        if tmp.stat().st_size > 300_000:
            img.resize((1600, 933), Image.Resampling.LANCZOS).quantize(colors=16, dither=Image.Dither.NONE).save(tmp, optimize=True)
        assert tmp.stat().st_size <= 300_000, path.name
        os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main(argv):
    plt.rcParams["font.family"] = "IPAGothic"
    for k in ("text.antialiased", "lines.antialiased", "patch.antialiased"): plt.rcParams[k] = False
    scenes, d, bl = setup(); total = (len(scenes) + 3) // 4
    if argv[0] == "list":
        P = pd.DataFrame([{"id": r["id"], "当たった側": s if a else "", "片_当たった側": s if b else ""} for r, s, _h, a, b in scenes])
        want = set(TW.look_names(P))
        print("場面", len(scenes), "絵", total, "名前の重なり", len(names(scenes)) - len(set(names(scenes))), "look_names と過不足", len(want ^ set(names(scenes))),
              "両側の形だけ", sum(a and not b for *_x, a, b in scenes), "2倍の側だけの形だけ", sum(b and not a for *_x, a, b in scenes))
    elif argv[0] == "draw":
        out = Path(argv[3]) if len(argv) > 3 else OUT; out.mkdir(parents=True, exist_ok=True)
        for s in range(int(argv[1]) - 1, min(int(argv[2]), total)):
            path = out / f"TWP_{s + 1:03d}.png"
            if path.exists(): continue
            save(figure(d, bl, scenes, s)[0], path)
        print("ある絵", len(list(out.glob("TWP_*.png"))), "/", total)
    elif argv[0] == "check":
        rows = [(f"TWP_{i // 4 + 1:03d}.png", i % 4 + 1, r["id"], side, f"TW_{r['id']}_{side}") for i, (r, side, *_x) in enumerate(scenes)]
        X = pd.DataFrame(rows, columns=["picture", "番", "id", "当たった側", "look_name"])
        if not CSV.exists(): X.to_csv(CSV, index=False)
        Y = pd.read_csv(CSV, dtype=str); assert Y.equals(X.astype(str)), "表が場面と違う"
        table = pd.read_csv(TAB / TW.PLANS, comment="#", dtype=str, keep_default_na=False).set_index("id")
        late = diff = nlev = 0
        for s in range(total):
            fig, recs = figure(d, bl, scenes, s)
            for j, (scene, rec) in enumerate(zip(scenes[s * 4:s * 4 + 4], recs)):
                r, _side, hit = scene[:3]; q = table.loc[r["id"]]
                late += sum(e > hit for e in rec["ends"])
                for p, key, v in rec["levels"]: nlev += 1; diff += abs(v - float(q[f"{p}_計画_{key}"])) > 1e-9
                for p, v in zip(("up", "down"), rec["slant"]): nlev += 1; diff += round(v, 3) != float(q[f"{p}_計画_線"])
                for ax in fig.axes[j * 2:j * 2 + 2]:           # 描かれた横線そのものの値段
                    want = {float(q[f"{p}_計画_{k}"]) for p in ("up", "down") for k in ("線", "損切り", "利確")}
                    for c in ax.collections:
                        seg = c.get_segments() if hasattr(c, "get_segments") else []
                        for g in seg:
                            if g[0][1] == g[1][1] and g[1][0] - g[0][0] > 3: nlev += 1; diff += float(g[0][1]) not in want
            plt.close(fig)
        have = {p.name for p in OUT.glob("TWP_*.png")}
        print("足が当たった時刻より後", late, "値段の照らし", nlev, "件 違い", diff, "絵の過不足", len(have ^ set(X.picture)), "300KB超", sum(p.stat().st_size > 300_000 for p in OUT.glob("TWP_*.png")))
        # 最後の 20 場面の時刻の後 5 日の足が写る場面(KB の絵が外した物と同じ決まり)
        KB = _load("twp_kb", "step_kb_pics.py")
        res = [np.datetime64(t, "ns") for t in KB.reserved_times()]
        hits = [x[0] for x, (r, _s, h, *_y) in zip(rows, scenes) if any(a - np.timedelta64(1, "h") <= h <= a + np.timedelta64(5, "D") for a in res)]
        print("20場面の前1時間〜後5日に当たる場面", len(hits), "絵", sorted(set(hits)))


if __name__ == "__main__":
    main(sys.argv[1:])
