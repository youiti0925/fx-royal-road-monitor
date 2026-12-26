"""round41: なぜ回数が少ないかを数える。round36 の部品を読んで使う(既存のファイルは書き換えない)。
どの値も判断の足まで。勝ち負け、利確や損切りに届いたかは計算しない(判断の足より後の足は読まない)。"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = HERE.parents[2]
OUT = ROOT / "round41"
SCR = Path(os.environ.get("R41_SCR", "/tmp/claude-0/s/297670254253/scratchpad/r41"))
os.environ.setdefault("R36_SCR", str(SCR / "r36"))
os.environ.setdefault("R34_SCR", str(SCR / "r34"))
sys.path.insert(0, str(ROOT / "code_round36"))
import lib36 as L

import numpy as np
import pandas as pd

Q, Z, R = L.Q, L.Z, L.R
# 段: (波の足, 入る足, 上の足=4時間足, 中くらいの足)。P15/P05 は今回の依頼で足した組(上の足は今の式のまま4時間足)
NEW = {"S3": ("M15", "M1", "H4", "M5"), "P15": ("M15", "M5", "H4", "M15"), "P05": ("M5", "M1", "H4", "M5")}
for k, v in NEW.items():
    L.B.LADDERS[k] = L.W.LADDERS[k] = v
PAIRS = {"S1": "1h->5m", "S4": "1h->1m", "S2": "30m->5m", "P15": "15m->5m", "S3": "15m->1m", "P05": "5m->1m", "S6": "1h->15m"}
MAIN6 = ["S1", "S4", "S2", "P15", "S3", "P05"]
R39 = ["S1", "S6", "S4", "S2", "S3"]
FROM = "2022-01-07"
L.EXT = ()                              # 基本は「広げない(250本まで)」= round39 の 1.5回/月 の版
# 変えて作り直す版(作り方の数字)。base 以外は「その1つだけ」変える
WALKS = ("base", "die_off", "kwave3", "look_ext", "leg")


def setup(walk):
    if walk == "die_off":
        L.DIE = 1.0                      # 始まりまで戻り切るまで波を持つ(無限にすると古い波を持ち続けて別の数え方になる)
    if walk == "kwave3":
        L.K_WAVE = 3
    if walk == "look_ext":
        L.EXT = (500, 1000, 2000)


def book(name, walk):
    setup(walk)
    return L.Book([name], "leg" if walk == "leg" else "whole")


_make_row = Z.make_row


def make_row_keep(*a, **k):
    """損切りに先に届いた印を残したまま、落とさない(後で表の中で外す・外さないを選ぶ)。"""
    r = _make_row(*a, **k)
    if r:
        r["dead0"], r["dead"] = r["dead"], False
    return r


def next_bar(Ld, r):
    """s34.next_bar の写し。落とさずに印にする: cont = 次の足が続いた / dead0 = その前に損切りの値段に届いた。"""
    s = 1 if r["side"] == "long" else -1
    D = Ld.X.D[s]
    t, n = r["i"], r["i"] + 1
    if n >= len(D.c) or not (D.c[n] > D.c[t] and D.c[n] > D.o[n]):
        return None
    entry, stop = D.c[n], D.l[r["ref_i"]] - L.B.STOP * D.a[n]
    if not entry > stop:
        return None
    rv = lambda v: round(float(s * v), 3)
    dead = bool(r["dead0"] or (D.l[r["ref_i"] + 1:n + 1] <= stop).any())
    return dict(r, i=n, time=str(pd.Timestamp(D.tend[n])), entry=rv(entry), stop=rv(stop),
                stop_pips=round(float((entry - stop) * 100), 1), dead0=dead, data_hole=Z.spans_hole(Ld, r["start_i"], n))


def generate(K, name, walk):
    """戻り値: {集まり: 行}。brk=抜けた足で入る / nxt=次の足で入る(K28) / ret=戻り。base には戻りと抜けの数え方を変えた版も。"""
    Ld = K.lad[name]
    Z.make_row = make_row_keep
    out = {}

    def breaks():
        rows = [r for r in Q.breaks(Ld) if r["time"] >= FROM]
        for r in rows:
            r["brk_time"] = r["time"]
        return rows

    def rets(brk, **kw):
        t = {(r["side"], r["i"], r["form"]): r["time"] for r in brk}
        return [dict(x, brk_time=t[x["side"], x["break_i"], x["form"]]) for x in L.retests(Ld, brk, **kw) if x["time"] >= FROM]

    brk = breaks()
    out["brk"] = brk
    out["nxt"] = [x for x in (next_bar(Ld, r) for r in brk) if x]
    out["ret"] = rets(brk)
    if walk == "base":
        out["ret_noleave"] = rets(brk, away=None)
        out["ret_turnhigh"] = rets(brk, turn="high")
    # 波・押しの数(帯を問わない)
    waves = []
    if walk in ("base",):
        for s in (1, -1):
            D = Ld.X.D[s]
            if not isinstance(Ld, L.Whole):
                continue
            last, rec = None, None
            for t, j, i0, s0, e5, low, ret, start, end in Ld.side_w[s].walk():
                if str(pd.Timestamp(D.tend[t])) < FROM:
                    continue
                key = (i0, e5)
                if key != last:
                    if rec:
                        waves.append(rec)
                    last, rec = key, dict(side=s, i0=i0, e5=e5, deepest=ret, t_first=D.tend[t], t38=None)
                rec["deepest"] = max(rec["deepest"], ret)
                if rec["t38"] is None and ret >= 0.382:
                    rec["t38"] = D.tend[t]
            if rec:
                waves.append(rec)
    Z.make_row = _make_row
    return out, waves


def fkey(r):
    return tuple(r.get(k) for k in ("side", "i", "form", "etype", "low_i", "ref_i", "end_i", "low3_i", "a1", "level", "stop",
                                    "wave_start", "wave_end", "s_i", "b_i"))


KEEPF = ("k03", "k05", "k06", "wk", "dy", "wall", "conv", "reversal", "confirm", "rev_z38", "rev_z786", "rev_z50", "bu", "h4",
         "axis_a", "axis_b", "axis_c", "axes_all", "line_all", "pa_all", "five_all", "h1_zig")


def features(C, r):
    f = C.fair(r)
    o = {k: f[k] for k in KEEPF}
    s = 1 if r["side"] == "long" else -1
    D = C.K.lad[r["ladder"]].X.D[s]
    px = D.l[r["ref_i"]]
    end, start = s * r["wave_end"], s * r["wave_start"]
    o["pattern_frac"] = float((end - px) / (end - start))
    return o


def independent(d, hours=4):
    """lib36.independent と同じ数(同じ向きで、同じ押し、または hours 以内なら1つ。つながりは順に伸びる)。速い版。"""
    n = len(d)
    if not n:
        return 0
    side = d.side.values
    t = pd.to_datetime(d.time).values
    par = list(range(n))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    order = np.lexsort((t, side))
    for a, b in zip(order[:-1], order[1:]):
        if side[a] == side[b] and t[b] - t[a] <= np.timedelta64(hours, "h"):
            par[find(a)] = find(b)
    first = {}
    for i, k in enumerate(zip(side, d.start_p.values, d.pull_end.astype(str).values)):
        if k in first:
            par[find(i)] = find(first[k])
        else:
            first[k] = i
    return len({find(i) for i in range(n)})


def spaced(d, hours=4):
    """同じ向きで hours より離れた入りを、前から順に取った数。行が増えれば減ることがない(上限に使う)。"""
    n = 0
    for _, g in d.groupby("side"):
        last = None
        for t in np.sort(pd.to_datetime(g.time).values):
            if last is None or t - last > np.timedelta64(hours, "h"):
                n, last = n + 1, t
    return n
