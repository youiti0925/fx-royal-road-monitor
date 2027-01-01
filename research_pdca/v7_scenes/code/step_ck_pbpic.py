"""実験。観測専用 / 売買未使用。「型の抜け」が前の決まりと違う場面を 1 枚に描く(CK_PB_01)。入る時刻までの足だけ。勝ち負けは読まない。
python -B step_ck_pbpic.py   6 場面 = id の sha256 の順で ×→○ 3・×→まだ 3。名前・点は scratchpad の ck_pb_*.pkl と同じ呼び方で作り直す。"""
import hashlib
import importlib.util
import pickle
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager as fm, pyplot as plt
H = Path(__file__).resolve().parent; HERE = H.parent; TAB = HERE / "tables"
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from picture_gate import headline
F = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"; fm.fontManager.addfont(F); plt.rcParams["font.family"] = fm.FontProperties(fname=F).get_name()
S = Path("/tmp/claude-0/s/297670254253/scratchpad")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, H / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


IN3 = _load("ckp_in3", "step_bm3_inputs.py"); BI = _load("ckp_bi", "step_bi_table.py")
read, np, pd = IN3.read, BI.np, BI.pd
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
base = next(x for x in (TAB / "step_ck_plan3.csv").read_text().splitlines() if x.startswith("土台,")).split(",")[3] + ".csv.gz"
B = rd(base).set_index("id")
new = {}
for k in (0, 1): new.update(pickle.loads((S / f"ck_pb_{k}.pkl").read_bytes()))
why = rd("step_ck_reasons.csv.gz"); why = why[(why["item"] == "K33") & why.id.isin(new)]
old = {i: re.search(r"型の抜け\(M162\)=([^:]+): (.*?)(?: / |$)", t) for i, t in zip(why.id, why.numbers)}
pick = []
for cls in ("○", "まだ"):
    c = [i for i, m in old.items() if m and m.group(1) == "×" and new[i]["pb"] == cls]
    print("×→" + cls, len(c)); pick += sorted(c, key=lambda i: hashlib.sha256(i.encode()).hexdigest())[:3]
src = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
d = BI.F.load(BI.CACHE)
fig, axes = plt.subplots(2, 3, figsize=(21, 12), dpi=75)
for a, i in zip(axes.flat, pick):
    r = B.loc[i]; T_s = r["入る時刻_utc"][:16]; assert T_s < "2024-02-01"; T = np.datetime64(T_s, "ns")
    sg = 1 if r["向き"] == "買い" else -1; tf = src.at[i, "tf"] if src.at[i, "tf"] in ("M15", "M5") else "M15"
    q = read.pattern(d, T, tf); L = read.slants(d, T, tf); read.add_pattern_lines(d, T, tf, L, q)
    # 型の線を作る2本は step_ck_pb と同じ: 型の2本が指定の型は S を空にして足す
    x = dict(R=read.read_data(d, T), d=d, tf=tf, sg=sg)
    BI2 = sys.modules.get("ckp_bi2") or _load("ckp_bi2", "step_bi2_table.py")
    kind = BI2.k38(d, T, tf, q, L, BI.k25_all(x)["k25a_pattern"])["k38_lines"]
    if kind.startswith("型の2本"): L = dict(upper=[], lower=[]); read.add_pattern_lines(d, T, tf, L, q)
    u, l = L["upper"][0], L["lower"][0]
    mine = u if sg > 0 else l
    assert (new[i]["pb"] == "○") == (mine["state"] not in ("抜けていない", "抜け失敗")), (i, mine["state"])
    n = d.n_at(tf, T); o, h, lo, c = d.arr[tf]; end = d.end[tf]; assert end[n - 1] <= T
    a0 = max(0, min(u["ln"][0], l["ln"][0]) - 12); xs = np.arange(a0, n)
    for j in xs:
        col = "#c0392b" if c[j] >= o[j] else "#1f618d"
        a.vlines(j - a0, lo[j], h[j], color=col, lw=.8); a.add_patch(plt.Rectangle((j - a0 - .32, min(o[j], c[j])), .64, max(abs(c[j] - o[j]), .002), color=col))
    for e, col, up, name in ((u, "#8e44ad", True, "上の線"), (l, "#e67e22", False, "下の線")):
        ln = e["ln"]; p0, p1 = int(ln[0]), int(ln[2])
        xx = np.arange(p0, n); a.plot(xx - a0, IN3.BU.v6h.at(ln, xx) if hasattr(IN3.BU, "v6h") else read.v6h.at(ln, xx), color=col, lw=1.6, label=name)
        pts = sorted({p0, p1, *map(int, ln[4])})
        for num, j in enumerate(pts, 1):
            y = h[j] if up else lo[j]
            a.plot(j - a0, y, "o", ms=5, color=col)
            a.annotate(("上" if up else "下") + str(num), (j - a0, y), xytext=(0, 9 if up else -15), textcoords="offset points", ha="center", color=col, fontsize=11)
    if mine["brk_t"]:
        bt = np.datetime64(mine["brk_t"], "ns"); j = int(np.searchsorted(end, bt, "left"))
        lab = "抜けた足" if new[i]["pb"] == "○" else "抜けたが戻った足"
        if j >= n: j, lab = n - 1, lab + "(まだ閉じていない足の中)"
        a.axvspan(j - a0 - .5, j - a0 + .5, color="#f1c40f", alpha=.35, lw=0)
        a.annotate(lab, (j - a0, .03), xycoords=("data", "axes fraction"), ha="center", fontsize=11, color="#7d6608")
    e_, s_, t_ = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
    a.axhline(e_, color="#000", lw=.8, ls="--"); a.annotate(f"値段 {e_:.3f}", (0, e_), fontsize=9, va="bottom")
    a.legend(fontsize=9, loc="upper right" if sg < 0 else "lower right")
    oldname = re.search(r"読みの型=(.*)\)$", old[i].group(2)).group(1)
    mark = "抜けた線は入る向き=" + ("上の線" if sg > 0 else "下の線")
    a.set_title(f"{headline(sg, e_, s_, t_)}\n{i} {r['向き']} {tf} 入る {T_s[5:]}  {mark}\n前: ×(読みの型={oldname})\n今: {new[i]['pb']}(型={new[i]['name']}、状態={mine['state']})", fontsize=11, loc="left")
    step = max(1, len(xs) // 4); a.set_xticks(range(0, len(xs), step), [str(end[j])[5:16].replace("T", " ") for j in xs[::step]], fontsize=8)
    a.set_xlim(-2, len(xs) + 1)
fig.suptitle("型の抜け(M162): 前の決まりと今の決まりが違う場面。上の段=×→○、下の段=×→まだ。入る時刻までの足だけ(UTC。目盛りは足の終わり)。点=線を作る山(上)・谷(下)", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, .96))
p = HERE.parents[1] / "docs/research/v7_scenes/step_ck/CK_PB_01.png"; assert not p.exists(), p
fig.savefig(p); plt.close(fig)
if p.stat().st_size > 300_000:
    from PIL import Image
    Image.open(p).convert("RGB").quantize(64).save(p, optimize=True)
print(p, p.stat().st_size, pick)
