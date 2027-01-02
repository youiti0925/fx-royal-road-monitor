"""実験・観測専用。K23 の答えが決め 91 で替わった主の行(と X5528)を、12 場面 1 枚(15 分足)の見直しの絵にする。勝ち負けは読まない。
線は step_sl_k23 と同じ「入る根拠の線」(items45 の rep_line_id を scene_lines で引く)。足は入る時刻までに閉じた物だけ。最後の 20(FINAL20B.md)は描かない。
python3 -B code/step_fy_k23_pics.py 最初の枚 最後の枚"""
import importlib.util, io, re, sys, textwrap
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]; sys.path.insert(0, str(H / "code")); sys.path.insert(0, str(ROOT / "scripts"))
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Rectangle
import picture_gate
def load(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
rd = lambda p: pd.read_csv(T / p, comment="#", dtype=str, keep_default_na=False)
FONT = next((f.name for f in fm.fontManager.ttflist if any(x in f.name for x in ("Gothic", "CJK", "IPA"))), None)
if FONT: plt.rcParams["font.family"] = FONT
F5 = load("fr5", "step_fr5_brk.py"); d = load("gb2", "step_gb2.py").G.data()
it = pd.concat([rd(f"items45_{p}.csv.gz")[["id", "time_utc", "side", "rep_line_id"]] for p in ("halfyear", "2y_extra")]).set_index("id")
COLS = ["after_back_t", "side", "line_id", "type", "tf", "a_t", "a_px", "b_t", "b_px", "line_px"]  # 後の動きの列は読まない
sl = pd.concat([pd.read_csv(T / f"scene_lines_{p}.csv", comment="#", dtype=str, keep_default_na=False, usecols=COLS) for p in ("halfyear", "2y_extra")]).drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"])
C = dict(d=d, it=it, sl=sl)
M = rd("step_dw7_main.csv.gz").set_index("id"); S = rd("step_sl_k23.csv.gz").set_index("id"); O = rd("step_tr5_k23.csv.gz").set_index("id")
NAMES = ("上の足で引ける", "止め3回以上", "キリ番", "抜け3回未満")
line20 = next(l for l in (H / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if l.startswith("- 20 場面:"))
BAN = {x.replace("_cf", "") for x in re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})(?:_cf)?\b", line20)}
assert len(BAN) == 20, BAN
FIRST = ["X0300", "X5528", "X1212", "X5324", "X5599", "R2196"]
want = pd.read_csv("/tmp/claude-0/s/297670254253/scratchpad/k43join/k23_minai.csv", dtype=str)
ids = FIRST + [i for i in want.id[want["組"] == "主"] if i not in FIRST]
banned = [i for i in ids if i.replace("_cf", "") in BAN]; ids = [i for i in ids if i not in banned]
jst = lambda t, f="%m-%d %H:%M": (pd.Timestamp(t) + pd.Timedelta(hours=9)).strftime(f)
def conds(r, head):
    if not r["場面の線_値段"]: return f"{head}: 水平の場面の線は無い"
    return f"{head}: 線{r['場面の線_値段']} " + " ".join(f"{n}{r[f'場面の線_条件{k + 1}']}" for k, n in enumerate(NAMES))
def panel(ax, i):
    m = M.loc[i]; sg = 1 if m["向き"] == "買い" else -1; E = float(m["入る値段"]); t0 = np.datetime64(m["入る時刻_utc"][:16], "ns")
    x = it.loc[i]; q = sl.loc[(x.time_utc, x.side, x.rep_line_id)]; typ, tf, line, ib, px, _q = F5.line_of(C, i)
    kind = {"1": "斜め", "2": "首", "3": "首", "4": "水平"}[str(typ)]; assert kind == S.at[i, "場面の線の種類"], (i, kind, S.at[i, "場面の線の種類"])
    pts = [(np.datetime64(q.b_t[:16], "ns"), float(q.b_px) if kind == "斜め" else px)]
    if kind == "斜め": pts.insert(0, (np.datetime64(q.a_t[:16], "ns"), float(q.a_px)))
    end = d.end["M15"]; n = int((end <= t0).sum()); o, h, l, c = d.arr["M15"]
    first = min(int(np.searchsorted(end, p[0])) for p in pts); a = min(n - 120, first - 8); a = max(0, a, n - 400)
    xs = np.arange(a, n); col = np.where(c[a:n] >= o[a:n], "#2e7d32", "#d32f2f")
    ax.add_collection(LineCollection([[(j, l[j]), (j, h[j])] for j in xs], colors=col, linewidths=.6))
    ax.add_collection(PatchCollection([Rectangle((j - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), .002)) for j in xs], facecolors=col, edgecolors="none", match_original=False))
    e5 = d.end["M5"]; ly = [line(int(np.searchsorted(e5, end[j], "right")) - 1) for j in xs]
    ax.plot(xs, ly, color="#6a1b9a", lw=1.4)
    lo = min(l[a:n].min(), E); hi = max(h[a:n].max(), E); span = hi - lo
    near = [v for v in ly if lo - span * .4 <= v <= hi + span * .4]; lo = min([lo] + near); hi = max([hi] + near)
    off = []
    for t, v in pts:
        j = int(np.searchsorted(end, t))
        if a <= j < n: ax.plot(j, v, "o", ms=9, mfc="none", mec="#e65100", mew=1.8); lo, hi = min(lo, v), max(hi, v)
        else: off.append(f"{jst(t, '%y-%m-%d %H:%M')} {v:.3f}")
    pad = (hi - lo) * .06
    ax.axhline(E, color="black", ls="--", lw=.8)
    ax.annotate(f"{picture_gate.entry_label(sg, E, float(m['損切り']), float(m['利確']))[:3].rstrip('(')} {E:.3f}", (n - 1, E), xytext=(5, 0), textcoords="offset points", fontsize=7, va="center")
    ax.plot(n - 1, E, ">", color="black", ms=6)
    ax.set_xlim(a - 1, n + (n - a) * .16); ax.set_ylim(lo - pad, hi + pad)
    ticks = [a, a + (n - a) // 2, n - 1]; ax.set_xticks(ticks); ax.set_xticklabels([jst(end[j]) for j in ticks], fontsize=7); ax.tick_params(axis="y", labelsize=7)
    ax.set_title(f"{i} {m['向き']}  K23 {S.at[i, 'K23_前']} → {S.at[i, 'K23']}   入る {jst(t0)}\n{picture_gate.headline(sg, E, float(m['損切り']), float(m['利確']))}", fontsize=9, loc="left")
    why = S.at[i, "K23_理由"].replace("場面の線は斜めの線なので、場面の水平の線は無い(決め91)", "入る線が斜め=水平の線は無いので対象外")
    txt = f"入る根拠の線: {kind}の線(紫・{tf})" + (f"。元の点は左の外: {' / '.join(off)}" if off else "") + "\n" + "\n".join(textwrap.wrap(why, 50)[:2])
    if i in FIRST:
        txt += "\n" + conds(O.loc[i], "前の水平の線") + "\n" + conds(S.loc[i], "今の水平の線")
    ax.text(0, -.09, txt, transform=ax.transAxes, fontsize=7.2, va="top")
pages = [ids[k:k + 12] for k in range(0, len(ids), 12)]
if __name__ == "__main__":
    from PIL import Image
    print("場面", len(ids), "枚", len(pages), "描かない(最後の20)", banned)
    for p in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
        page = pages[p - 1]; no = 84 + p; out = Path(sys.argv[3] if len(sys.argv) > 3 else ROOT / "docs/research/v7_scenes/step_fy") / f"FY_L{no}.png"; assert not out.exists(), ("上書きしない", out)
        fig, axs = plt.subplots(4, 3, figsize=(18, 17), dpi=100)
        for ax, i in zip(axs.flat, page): panel(ax, i)
        for ax in list(axs.flat)[len(page):]: ax.axis("off")
        fig.suptitle(f"FY_L{no} K23 の見直し(決め91) {picture_gate.NOTICE}\n15分足・緑=上げ 赤=下げ・日本時間。紫=入る根拠の線、橙の丸=線の元の山谷。右端が入る時(後の足は描かない)", fontsize=12, x=.01, ha="left")
        fig.subplots_adjust(left=.035, right=.985, top=.93, bottom=.075, hspace=.62, wspace=.13)
        buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); buf.seek(0)
        im = Image.open(buf).convert("RGB")
        for colors in (48, 24, 16):
            b2 = io.BytesIO(); im.quantize(colors).save(b2, format="PNG", optimize=True)
            if b2.tell() <= 300000: break
        assert b2.tell() <= 300000, ("300KB を超えた", out, b2.tell())
        out.write_bytes(b2.getvalue()); print(out.name, b2.tell())
        if len(sys.argv) <= 3:
            L = T / "step_fy_k23_list.csv"
            pd.DataFrame([dict(絵=str(out.relative_to(ROOT)), id=i, 前=S.at[i, "K23_前"], 今=S.at[i, "K23"]) for i in page]).to_csv(L, mode="a", header=not L.exists(), index=False)
