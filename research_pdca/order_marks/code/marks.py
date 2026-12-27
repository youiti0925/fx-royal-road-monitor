"""「みんなが待っていそうな値段」の代わりの印(AI の仮定。本物の予約データではない)。
入りの一覧(deck_wave の表)の判断の足ごとに、その時までに閉じた足だけで値段を出し、入る・損切り・利確との位置を記録する。
勝ち負け、利確や損切りに届いたかは計算しない。deck_wave は読むだけ。
使い方: python marks.py"""
import gzip
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[1]
DECK = REPO / "research_pdca/deck_wave"
sys.path.insert(0, str(DECK / "code"))
import numpy as np
import pandas as pd

import data as D  # deck_wave(読むだけ): make, pivots, DATA, LIMIT

CACHE = Path(os.environ.get("OM_CACHE", "/tmp/claude-0/s/297670254253/scratchpad/om"))
PIP = 0.01
# 数字はここだけ。どれも AI の仮定(所有者の M166 の5本を除く)
K = 5                  # 山谷 左右の本数(所有者 M166)
LOOK = 100             # 山谷を探す本数(4時間足・1時間足それぞれ)
ROUND = 0.5            # キリのいい値段の間隔(円)= xx.00 と xx.50
TOKYO = (0, 6)         # 東京時間(UTC 時。日本の 9:00〜15:00)
NEAR = 5               # 「すぐ先・すぐ手前」と「重なり」の幅(pips)
AT_TARGET = 2          # 利確と同じ値段とみなす幅(pips)
KINDS = ("round", "day", "week", "tokyo", "swing4h", "swing1h")
JA = dict(round="キリのいい値段", day="前日の高値・安値", week="先週の高値・安値", tokyo="東京時間の高値・安値",
          swing4h="4時間足の山・谷", swing1h="1時間足の山・谷")
BIG = ("H4>M15", "H1>M15")
SMALL = ("H1>M5", "M15>M5")


def read_m1():
    """2025-07-01 の行が出た所で読むのをやめる(それより後は読まない)。"""
    parts = []
    for y in range(2022, 2026):
        rows = []
        with gzip.open(D.DATA / f"USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            head = f.readline().strip().split(",")
            ix = [head.index(c) for c in ("DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose")]
            for line in f:
                v = line.rstrip("\n").split(",")
                t = v[ix[0]]
                if y == 2025 and int(t[:2]) >= 7:
                    break
                rows.append([v[i] for i in ix])
        d = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c"])
        d["t"] = pd.to_datetime(d.t, format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d.astype(dict(o=float, h=float, l=float, c=float)))
    m = pd.concat(parts).sort_values("t").reset_index(drop=True)
    assert m.t.max() < D.LIMIT
    return m


def entries():
    """点検した合計と同じ組み方(元 + 斜めの戻り first + 三角 first の組A)。M15>M1 は元の表が無いので入れない。
    同じ大きさ・向き・時刻は1件(元を優先)。"""
    use = ["ladder", "side", "time", "entry", "stop", "target"]
    base = pd.read_csv(DECK / "tables/entries_usdjpy.csv", usecols=use + ["method"])
    base = base[base.method.isin(["reversal", "line_htf", "cont_pull"])].assign(source="base")
    sl = pd.read_csv(DECK / "tables/slant_entries.csv", usecols=use + ["group", "period", "reading"])
    sl = sl[(sl.group == "A") & (sl.period == 60) & (sl.reading == "first")].assign(source="slant")
    tri = pd.read_csv(DECK / "tables/tri_slant_entries.csv", usecols=use + ["group", "first_plain"])
    tri = tri[(tri.group == "A") & (tri.first_plain == 1)].assign(source="tri")
    e = pd.concat([x[use + ["source"]] for x in (base, sl, tri)], ignore_index=True)
    e = e[e.ladder.isin(BIG + SMALL)].copy()
    e["size"] = np.where(e.ladder.isin(BIG), "big", "small")
    e["time"] = pd.to_datetime(e.time)
    e = e.drop_duplicates(["size", "side", "time"])
    return e.sort_values(["time", "size", "side"], kind="stable").reset_index(drop=True)


class Levels:
    def __init__(self, m1):
        self.t = m1.t.values.astype("datetime64[ns]")
        self.end = self.t + np.timedelta64(1, "m")
        self.h, self.l = m1.h.values, m1.l.values
        self.bars = {tf: D.make(m1, tf) for tf in ("M5", "M15", "H1", "H4", "D", "W")}
        self.piv = {tf: D.pivots(self.bars[tf].h, self.bars[tf].l, K) for tf in ("H1", "H4")}
        ny = m1.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta("7h")
        self.day = ny.dt.floor("D").values          # 取引の日(NY 17時で切る)
        self.tokyo = ((m1.t.dt.hour >= TOKYO[0]) & (m1.t.dt.hour < TOKYO[1])).values

    def at(self, now):
        """now までに閉じた足だけで (種類, "H"/"L", 値段) の一覧。丸い値段は別。"""
        n = int(np.searchsorted(self.end, now, side="right"))  # 閉じた1分足の数
        out = []
        for kind, tf in (("day", "D"), ("week", "W")):
            b = self.bars[tf]
            j = int(np.searchsorted(b.end, now, side="right")) - 1
            if j >= 0:
                out += [(kind, "H", b.h[j]), (kind, "L", b.l[j])]
        lo = int(np.searchsorted(self.day[:n], self.day[n - 1]))
        m = self.tokyo[lo:n]
        if m.any():
            out += [("tokyo", "H", self.h[lo:n][m].max()), ("tokyo", "L", self.l[lo:n][m].min())]
        for kind, tf in (("swing4h", "H4"), ("swing1h", "H1")):
            b = self.bars[tf]
            last = int(np.searchsorted(b.end, now, side="right")) - 1
            for side, idx, val, beat in (("H", self.piv[tf][0], b.h, self.h), ("L", self.piv[tf][1], b.l, self.l)):
                a, z = np.searchsorted(idx, [last - LOOK, last - K], side="left")[0], np.searchsorted(idx, last - K, side="right")
                for c in idx[a:z]:  # c+K の足が閉じた山谷だけ
                    later = beat[int(np.searchsorted(self.t, b.end[c])):n]
                    # まだ抜かれていない山・谷だけ(AI)
                    if not len(later) or (later.max() <= val[c] if side == "H" else later.min() >= val[c]):
                        out.append((kind, side, val[c]))
        return out


def rounds(lo, hi):
    return [("round", "-", k * ROUND) for k in range(int(np.ceil(lo / ROUND - 1e-9)), int(np.floor(hi / ROUND + 1e-9)) + 1)]


def clusters(levels):
    """NEAR pips 以内に並ぶ値段をまとめる(下から順。まとまりの一番下から NEAR まで)。"""
    out = []
    for kind, side, p in sorted(levels, key=lambda x: x[2]):
        if out and (p - out[-1][0]) / PIP <= NEAR + 1e-6:
            out[-1][1].add(kind)
            out[-1][2].append(p)
        else:
            out.append([p, {kind}, [p]])
    return [(float(np.mean(ps)), ks) for _, ks, ps in out]


def merged(ks):
    return {"swing" if k.startswith("swing") else k for k in ks}


def columns(lv, row):
    now = np.datetime64(row.time, "ns")
    s = 1 if row.side == "long" else -1
    b = lv.bars[row.ladder.split(">")[1]]
    atr = b.a[int(np.searchsorted(b.end, now, side="right")) - 1]
    risk = s * (row.entry - row.stop) / PIP
    reward = s * (row.target - row.entry) / PIP
    fixed = lv.at(now)
    near_rounds = rounds(min(row.entry, row.stop, row.target) - 1.0, max(row.entry, row.stop, row.target) + 1.0)
    every = fixed + near_rounds
    u = [(k, side, p, round(s * (p - row.entry) / PIP, 2)) for k, side, p in every]  # + は利確の側
    r = dict(size=row["size"], ladder=row.ladder, side=row.side, source=row.source, time=str(row.time),
             entry=row.entry, stop=row.stop, target=row.target, atr_pips=round(float(atr / PIP), 2),
             stop_pips=round(risk, 2), target_pips=round(reward, 2))
    for kind in KINDS:
        xs = [x[3] for x in u if x[0] == kind]
        for name, v in (("ahead", min((x for x in xs if x > 0), default=np.nan)),
                        ("behind", min((-x for x in xs if x <= 0), default=np.nan))):
            r[f"{kind}_{name}_pips"] = round(v, 2)
            r[f"{kind}_{name}_atr"] = round(v * PIP / atr, 3)
        r[f"{kind}_to_target"] = int(any(0 < x < reward - AT_TARGET for x in xs))
        r[f"{kind}_at_target"] = int(any(abs(x - reward) <= AT_TARGET for x in xs))
        r[f"{kind}_to_stop"] = int(any(-risk < x < 0 for x in xs))
        # 損切りのすぐ先(損切りが値段の手前)/ すぐ手前に値段(損切りが値段の向こう)
        r[f"{kind}_past_stop"] = int(any(-risk - NEAR <= x <= -risk for x in xs))
        r[f"{kind}_inside_stop"] = int(any(-risk < x <= min(-risk + NEAR, 0) for x in xs))
    zone = [(x[0], x[1], x[2]) for x in u if -risk - NEAR <= x[3] <= max(reward, 20) + NEAR]
    cl = [(round(s * (p - row.entry) / PIP, 2), ks) for p, ks in clusters(zone)]
    for tag, f in (("crowd", lambda ks: ks), ("crowdm", merged)):  # crowdm は1時間と4時間の山谷を1種類に数える
        c = [(x, len(f(ks))) for x, ks in cl if len(f(ks)) >= 2]
        r[f"{tag}_n"] = len(c)
        r[f"{tag}_max_kinds"] = max((n for _, n in c), default=0)
        for d in (5, 10, 20):
            r[f"{tag}_ahead{d}"] = int(any(0 < x <= d for x, _ in c))
        r[f"{tag}_to_target"] = int(any(0 < x < reward - AT_TARGET for x, _ in c))
        r[f"{tag}_to_stop"] = int(any(-risk < x < 0 for x, _ in c))
        r[f"{tag}_past_stop"] = int(any(-risk - NEAR <= x <= -risk for x, _ in c))
    stack = [(len(ks), len(merged(ks))) for _, ks in cl]
    return r, stack


def build(m1, e):
    lv = Levels(m1)
    out = [columns(lv, row) for _, row in e.iterrows()]
    return pd.DataFrame([r for r, _ in out]), [s for _, s in out]


def summary(d, stacks):
    pct = lambda s: (int(s.sum()), round(100 * float(s.mean()), 1))
    near, place, stack = [], [], []
    for size, g in d.groupby("size"):
        n = len(g)
        for kind in (*KINDS, "any", "any_without_round"):
            ks = KINDS if kind == "any" else KINDS[1:] if kind == "any_without_round" else (kind,)
            for dist in (5, 10, 20):
                a = np.logical_or.reduce([(g[f"{k}_ahead_pips"] <= dist).values for k in ks])
                near.append(dict(size=size, kind=kind, within_pips=dist, entries=n, count=int(a.sum()),
                                 percent=round(100 * a.mean(), 1)))
            any_ = lambda col: np.logical_or.reduce([g[f"{k}_{col}"].values == 1 for k in ks])
            row = dict(size=size, kind=kind, entries=n)
            for col in ("to_target", "at_target", "to_stop", "past_stop", "inside_stop"):
                row[col], row[col + "_pct"] = pct(any_(col))
            a, b = any_("past_stop"), any_("inside_stop")
            row.update(only_past=int((a & ~b).sum()), only_inside=int((b & ~a).sum()), both=int((a & b).sum()),
                       neither=int((~a & ~b).sum()))
            place.append(row)
        idx = g.index
        for label, j in (("6 kinds", 0), ("swing4h+swing1h as 1", 1)):
            v = pd.Series([x[j] for i in idx for x in stacks[i]]).value_counts().sort_index()
            for kinds_n, c in v.items():
                stack.append(dict(size=size, counting=label, kinds_at_price=int(kinds_n), prices=int(c)))
    crowd = []
    for size, g in d.groupby("size"):
        for tag, label in (("crowd", "6 kinds"), ("crowdm", "swing4h+swing1h as 1")):
            for col in ("ahead5", "ahead10", "ahead20", "to_target", "to_stop", "past_stop"):
                c, p = pct(g[f"{tag}_{col}"] == 1)
                crowd.append(dict(size=size, counting=label, place=col, entries=len(g), count=c, percent=p))
    dist = []
    for size, g in d.groupby("size"):
        for kind in KINDS:
            for name in ("ahead", "behind"):
                for unit in ("pips", "atr"):
                    x = g[f"{kind}_{name}_{unit}"]
                    dist.append(dict(size=size, kind=kind, direction=name, unit=unit, entries=len(g),
                                     with_level=int(x.notna().sum()), p25=round(x.quantile(.25), 2),
                                     median=round(x.median(), 2), p75=round(x.quantile(.75), 2)))
    return dict(near_ahead=near, placement=place, stack=stack, crowded=crowd, distance=dist)


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    m1 = read_m1()
    m1.to_pickle(CACHE / "m1.pkl")
    e = entries()
    e.to_pickle(CACHE / "entries.pkl")
    d, stacks = build(m1, e)
    d.to_csv(HERE / "tables/marks_entries.csv", index=False, encoding="utf-8-sig")
    for name, rows in summary(d, stacks).items():
        pd.DataFrame(rows).to_csv(HERE / f"tables/{name}.csv", index=False, encoding="utf-8-sig")
    print(len(e), e["size"].value_counts().to_dict(), e.source.value_counts().to_dict(), m1.t.max())
