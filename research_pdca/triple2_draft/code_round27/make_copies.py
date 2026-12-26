"""round27: 元のコードを写し、通貨と条件外しに対応させる。変えた所は全部この一覧(置き換えの数も確かめる)。
python make_copies.py"""
from pathlib import Path
HERE = Path(__file__).resolve().parent
D = HERE.parent
LOG = []


def copy(src, dst, reps):
    s = Path(src).read_text(encoding="utf-8")
    for item in reps:
        old, new, n, why = item
        got = s.count(old)
        assert got == n, (str(dst), old, got, n)
        s = s.replace(old, new)
        LOG.append((str(dst.relative_to(HERE)), why, n))
    dst.parent.mkdir(exist_ok=True)
    dst.write_text(s, encoding="utf-8")


FILE = ('f"USDJPY_m1_{year}.csv.gz"', 'f"{PR.PAIR}_m1_{year}.csv.gz"', 1, "ファイル名")
CUTLINE = "df = df[(df.t >= P.start) & (df.t < P.end)]"
# ---- 共通(round7)
copy(D / "code_round7/common.py", HERE / "common.py", [
    ("import numpy as np\n", "import pair as PR\nimport numpy as np\n", 1, "通貨の設定を先に読む(キャッシュの場所は通貨ごと)"),
    FILE,
    (CUTLINE + '.sort_values("t")\n', CUTLINE + '.sort_values("t")\n    if PR.CUT:\n        df = df[df.t < PR.CUT]\n', 1, "打ち切り試験"),
    ('    bars = {}\n    for tf in ("M5", "H1", "H4", "D"):', '    parts = [p for p in parts if len(p["M5"])]\n    bars = {}\n    for tf in ("M5", "H1", "H4", "D"):', 1, "打ち切りで空になった年は飛ばす"),
])
copy(D / "code_round7/find_scenes.py", HERE / "find_scenes.py", [])

M1 = [FILE,
      (CUTLINE + '.sort_values("t").reset_index(drop=True)\n', CUTLINE + '.sort_values("t").reset_index(drop=True)\n    if PR.CUT:\n        df = df[df.t < PR.CUT].reset_index(drop=True)\n', 1, "打ち切り試験"),
      ('m1 = pd.concat([m1_year(y, P) for y in range(int(P.start[:4]), int(P.end[:4]) + 1)])',
       'm1 = pd.concat([x for x in (m1_year(y, P) for y in range(int(P.start[:4]), int(P.end[:4]) + 1)) if len(x)])', 1, "打ち切りで空になった年は飛ばす")]
HEAD = ('from common import CACHE, DATA, Params', 'import pair as PR\nfrom common import CACHE, DATA, Params', 1, "通貨の設定")
PATH7 = ('sys.path.insert(0, str(HERE.parent / "code_round7"))', 'sys.path.insert(0, str(HERE.parent))', 1, "写した common を読む")

# ---- 大きい波(round16)
copy(D / "code_round16/finder.py", HERE / "big/finder.py", M1 + [PATH7, HEAD,
    ('OUT = HERE.parent / "round16"', 'OUT = HERE.parent.parent / "round27"', 1, "出力先"),
    ("rv = lambda x: round(float(sign * x), 3)", "rv = lambda x: round(float(sign * x), PR.DEC)", 1, "値段の丸め 3桁 -> 通貨の桁"),
    ("round(float((entry - stop) * 100), 1)", "round(float((entry - stop) * PR.SCALE), 1)", 1, "pips(*100)"),
    ("if np.nanmax(np.r_[cm[j0:t], -np.inf]) >= neck:", 'if "first" not in PR.OFF and np.nanmax(np.r_[cm[j0:t], -np.inf]) >= neck:', 1, "条件外し: 最初の抜けだけ"),
    ('                record("late" if late else "A", neck, nb, q)     # late は数えるだけ(場面にしない)\n',
     """                if SW["R3"] and wopen[t] >= 0 and tend[t] - times[wopen[t]] <= R3_WAIT:
                    brk = None
                elif SW["R2"] and (h[t] - l[t] > R2_RANGE * a[t - 1] or c[t] - neck > R2_BEYOND * a[t - 1]):
                    pass
                elif SW["W1"] and t - L < SW["W1"]:
                    brk["early"], te = True, t
                else:
                    record("late" if late else "A", neck, nb, q)     # late は数えるだけ(場面にしない)
""", 1, "形の条件を外した時も R3・R2・27本は当てる(元の決まりの道では通らない)"),
    ('brk["n"] and c[t] > h[t - 1] and', 'brk["n"] and ("bounce" in PR.OFF or c[t] > h[t - 1]) and', 1, "条件外し: 反発の足"),
    ('d = ev[~ev.daily_bad & ~ev.gap_bad & (ev.retrace >= lo) & (ev.retrace <= hi) & ev.kind.isin(kinds)]',
     'm = ev.kind.isin(kinds)\n    if "daily" not in PR.OFF:\n        m &= ~ev.daily_bad\n    if "gap" not in PR.OFF:\n        m &= ~ev.gap_bad\n    if "zone" not in PR.OFF:\n        m &= (ev.retrace >= lo) & (ev.retrace <= hi)\n    d = ev[m]', 1, "条件外し: 日足・週末・帯"),
])
copy(D / "code_round16/run16.py", HERE / "big/run16.py", [
    ("import finder as F\n", "import finder as F\nPR = F.PR\n", 1, "通貨の設定"),
    ('((ev.entry - ev.stop).abs() * 100).round(1)', '((ev.entry - ev.stop).abs() * PR.SCALE).round(1)', 1, "pips(*100)"),
    ('((d.g1 - d.entry).abs() * 100).round(1)', '((d.g1 - d.entry).abs() * PR.SCALE).round(1)', 1, "pips(*100)"),
    ('    assert (((ev.entry - ev.stop) > 0) == (ev.side == "long")).all()\n',
     """    bad = ((ev.entry - ev.stop) > 0) != (ev.side == "long")
    assert PR.OFF or F.OFFRUN or not bad.any()
    ev = ev[~bad].copy()     # 条件を外すと損切りが入る値の向こう側に来る行が出る: 取引にならないので除く
""", 1, "条件外しの時: 損切りが逆側の行を除く(元の決まりでは0行)"),
    ('ev = ev[~(ev.same_bar | (ev.one_bar > 0.5))].copy()', 'ev = ev.copy() if "onebar" in PR.OFF else ev[~(ev.same_bar | (ev.one_bar > 0.5))].copy()', 1, "条件外し: 1本の波"),
    ('d = full[full.rr1 >= 2]', 'd = full if "rr" in PR.OFF else full[full.rr1 >= 2]', 1, "条件外し: 利確2倍"),
])

# ---- 細かい版(round25 = entry25 <- entry22 <- entry21 <- round20/legwave <- round17/finder)
copy(D / "code_round17/finder.py", HERE / "small/finder.py", M1 + [PATH7, HEAD,
    ("rv = lambda x: round(float(sign * x), 3)", "rv = lambda x: round(float(sign * x), PR.DEC)", 1, "値段の丸め(この道では使わない所)"),
    ("round(float((entry - stop) * 100), 1)", "round(float((entry - stop) * PR.SCALE), 1)", 1, "pips(この道では使わない所)"),
])
copy(D / "code_round20/legwave.py", HERE / "small/legwave.py", [
    ('sys.path.insert(0, str(HERE.parent / "code_round17"))\nsys.path.insert(0, str(HERE.parent / "code_round7"))',
     'sys.path.insert(0, str(HERE.parent))\nsys.path.insert(0, str(HERE))', 1, "写した finder / common を読む"),
    ("import finder as F\n", "import finder as F\nPR = F.PR\n", 1, "通貨の設定"),
    ("FLOOR = 0.05 ", "FLOOR = 5 * PR.PIP ", 1, "0.05円 = 5pips(この道では使わない stage2)"),
    ("rv = lambda x: round(float(sign * x), 3)", "rv = lambda x: round(float(sign * x), PR.DEC)", 1, "値段の丸め(使わない stage2)"),
    ("* 100), 1)", "* PR.SCALE), 1)", 4, "pips(使わない stage2)"),
])
copy(D / "code_round25/entry21.py", HERE / "small/entry21.py", [
    ('os.environ.setdefault("TRIPLE2_CACHE", SCRATCH + "/round22_cache")\nsys.path.insert(0, str(HERE.parent / "code_round20"))',
     'sys.path.insert(0, str(HERE))', 1, "写した legwave を読む。キャッシュは pair.py"),
    ("F = W.F\n", "F = W.F\nPR = F.PR\n", 1, "通貨の設定"),
    ('            dead = bool((c[i0 + 1:t + 1] < wl[p]).any())\n', '            dead = "dead" not in PR.OFF and bool((c[i0 + 1:t + 1] < wl[p]).any())\n', 1, "条件外し: 脚の始まり割れ"),
    ('            if c[t] < wl[p]:\n                dead = True', '            if c[t] < wl[p] and "dead" not in PR.OFF:\n                dead = True', 1, "条件外し: 脚の始まり割れ"),
    ('if not (end - start >= W.TALL * wa[j] and wtrend[j] == 1 and ju[t] >= 0 and utrend[ju[t]] != -1):',
     'if not (("tall" in PR.OFF or end - start >= W.TALL * wa[j]) and ("h1dow" in PR.OFF or wtrend[j] == 1)\n                and ju[t] >= 0 and ("h4" in PR.OFF or utrend[ju[t]] != -1)):', 1, "条件外し: 脚の高さ・1時間足・4時間足"),
    ("if shares[key] > ONE_BAR:", 'if shares[key] > ONE_BAR and "onebar" not in PR.OFF:', 1, "条件外し: 脚の中の1本"),
    ("if 0.382 <= ret <= 0.786:", 'if "zone" in PR.OFF or 0.382 <= ret <= 0.786:', 1, "条件外し: 帯"),
    ("rv = lambda x: round(float(s * x), 3)", "rv = lambda x: round(float(s * x), PR.DEC)", 1, "値段の丸め"),
    ("* 100), 1)", "* PR.SCALE), 1)", 3, "pips(*100)"),
])
copy(D / "code_round25/entry22.py", HERE / "small/entry22.py", [
    ("W, F = B.W, B.F\n", "W, F = B.W, B.F\nPR = F.PR\n", 1, "通貨の設定"),
    ('if not entry > stop or (tgt - entry) / (entry - stop) < B.RR - 1e-9:', 'if not entry > stop or ("rr" not in PR.OFF and (tgt - entry) / (entry - stop) < B.RR - 1e-9):', 1, "条件外し: 利確2倍"),
    ("rv = lambda v: round(float(s * v), 3)", "rv = lambda v: round(float(s * v), PR.DEC)", 1, "値段の丸め"),
    ("* 100), 1)", "* PR.SCALE), 1)", 2, "pips(*100)"),
    ("abs(row[\"stop\"] - q.stop) < 0.002 and abs(row[\"entry\"] - q.entry) < 0.002",
     "abs(row[\"stop\"] - q.stop) < 0.2 * PR.PIP and abs(row[\"entry\"] - q.entry) < 0.2 * PR.PIP", 1, "0.002円の一致の幅(この道では使わない)"),
])
copy(D / "code_round25/entry25.py", HERE / "small/entry25.py", [
    ('os.environ.setdefault("TRIPLE2_CACHE", SCRATCH + "/round25_cache")\n', '', 1, "キャッシュは pair.py"),
    ("B, W, F = E.B, E.W, E.F\n", "B, W, F = E.B, E.W, E.F\nPR = F.PR\n", 1, "通貨の設定"),
    ("if D.l[i] > D.l[L] and i >= L + 2 and D.h[L + 1:i].max() - D.l[L] >= BOUNCE * D.a[t]:",
     'if D.l[i] > D.l[L] and i >= L + 2 and ("bounce" in PR.OFF or D.h[L + 1:i].max() - D.l[L] >= BOUNCE * D.a[t]):', 1, "条件外し: 戻りの高さ"),
    ("if not D.c[t] > level or (D.c[m + 3:t] > level).any():", 'if not D.c[t] > level or ("first" not in PR.OFF and (D.c[m + 3:t] > level).any()):', 1, "条件外し: 最初の抜け(C3)"),
    ("if t - L < 6:", 'if t - L < 6 and "c2bars" not in PR.OFF:', 1, "条件外し: C2の6本"),
    ("if not D.c[t] > level or (D.c[L + 1:t] > level).any():", 'if not D.c[t] > level or ("first" not in PR.OFF and (D.c[L + 1:t] > level).any()):', 1, "条件外し: 最初の抜け(C2)"),
    ("if ret > HI or ret < LO:", 'if "zone" not in PR.OFF and (ret > HI or ret < LO):', 1, "条件外し: 帯"),
    ("if D.wopen[t] >= 0 and D.tend[t] - D.times[D.wopen[t]] <= W.R3_WAIT:", 'if "r3" not in PR.OFF and D.wopen[t] >= 0 and D.tend[t] - D.times[D.wopen[t]] <= W.R3_WAIT:', 1, "条件外し: 週の始まり6時間"),
    ('if not (mk["adj_old"] and mk["adj_new"]):', 'if "gap" in PR.OFF or not (mk["adj_old"] and mk["adj_new"]):', 1, "条件外し: 週末のすきま"),
    ('if not m2["adj_new"]:', 'if "gap" in PR.OFF or not m2["adj_new"]:', 1, "条件外し: 週末のすきま"),
    ("d = d[~(d.adj_new if f1 else d.adj_old)]", 'if "gap" not in PR.OFF:\n        d = d[~(d.adj_new if f1 else d.adj_old)]', 1, "条件外し: 週末のすきま"),
    ("if f1:\n        d = d[~d.span_hole]", 'if f1 and "hole" not in PR.OFF:\n        d = d[~d.span_hole]', 1, "条件外し: データの抜け"),
    ("d = d[(d.wbars >= MINBARS) & (d.one_share <= f3 + 1e-9)]",
     'if "wbars" not in PR.OFF:\n            d = d[d.wbars >= MINBARS]\n        if "onebar" not in PR.OFF:\n            d = d[d.one_share <= f3 + 1e-9]', 1, "条件外し: 脚6本・脚の中の1本"),
])
# ---- 周期・MSA の A(3回目)
MSA = D.parent / "cycle_research/msa_build3/code/core.py"
copy(MSA, HERE / "msa/core.py", [
    ("ROOT = Path(__file__).resolve().parents[4]\nBUILD = Path(__file__).resolve().parents[1]\n",
     "import pair as PR\nROOT = PR.REPO\n", 1, "通貨の設定"),
    ('d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz")', 'd = pd.read_csv(PR.DATA / f"{PR.PAIR}_m1_{y}.csv.gz")', 1, "ファイル名"),
    ("d = d[(d.index >= START) & (d.index < END)]\n",
     "d = d[(d.index >= START) & (d.index < END)]\n        if PR.CUT:\n            d = d[d.index < PR.CUT]\n        if not len(d):\n            continue\n", 1, "打ち切り試験"),
    ("sd, td = (entry - stop) * 100, (target - entry) * 100", "sd, td = (entry - stop) * PR.SCALE, (target - entry) * PR.SCALE", 1, "pips(*100)。10pips の下限はこの値に当てる"),
    ("if c - top < N5 or i < c + LOW_K or (top, c) in done:", 'if c - top < (1 if "push16" in PR.OFF else N5) or i < c + (1 if "low3" in PR.OFF else LOW_K) or (top, c) in done:', 1, "条件外し: 押し16本・底の確定3本"),
    ("if not low_flag[c]:                 # 左の3本より低いことも要る",
     'if "lowleft" not in PR.OFF and not (lo[c] < lo[max(c - LOW_K, 0):c].min(initial=np.inf) if "low3" in PR.OFF else low_flag[c]):', 1,
     "条件外し: 底は左3本より低い。底の確定を外す時は左の足だけで見る(後の足を使わない)"),
    ("if not cl[i] > level or (cl[c + LOW_K:i] > level).any():",
     'if not cl[i] > level or ("first" not in PR.OFF and (cl[c + (1 if "low3" in PR.OFF else LOW_K):i] > level).any()):', 1, "条件外し: 最初の抜けだけ"),
])
for name, why, n in LOG:
    print(name, "|", why, "|", n)
