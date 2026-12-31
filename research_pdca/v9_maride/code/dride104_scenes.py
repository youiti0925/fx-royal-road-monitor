"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは research_pdca/v9_maride/PREREG_dride104.md(AI の仮の決め方)。
dride104 の場面。G: 開いた絵(dride93〜103b、E001〜E006、F001〜F048)に写り込まず、互いにも写り込まない場面。
48 は取れないので、互いの写り込み 0 組で取れる最大の数(早く終わる順に取る)を全部使う。H: 作りの確かめ用 6(G より後)。勝ち負けは見ない。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride103b_pics as b  # noqa: E402

p, sc, H = b.p, b.sc, b.H


def opened():
    f = pd.read_csv(sc.TAB / "dride103b_entries.csv", comment="#", usecols=["name", "touch_utc"], parse_dates=["touch_utc"])
    assert len(f) == 48
    return b.opened() + list(f.touch_utc)


def work(x, m1, one):
    """45 日前(帯を離れた時がもっと前ならその 5 日前)〜6 時間後だけを渡して形 A を作る。"""
    start = min(x.touch_utc - 45 * 24 * H, x.gone_utc - 5 * 24 * H)
    i, j = m1.index.searchsorted([start, x.touch_utc + 6 * H])
    q = x.copy()
    q["name"] = x.get("name", "x")
    r, a, _b, _c = p.p98.work(q, m1.iloc[i:j], one.iloc[i:j])
    return r, a, (a["entry_utc"] if a else r["end_utc"])


def leaks(later_s, earlier_E, hours):
    """時刻 later_s で終わる絵の 1時間足 96 本に、earlier_E の後 4 時間が入るか。"""
    return b.first_bar(hours, later_s) < earlier_E + 4 * H


def pick_g(m1, one, hours):
    old, u = opened(), b.scenes()
    pool = []
    for _, x in u.iterrows():
        T = x.touch_utc
        if any(abs(T - s) <= 8 * H for s in old) or any(s > T and leaks(s, T, hours) for s in old):  # E は触れた時刻より後
            continue
        _r, _a, E = work(x, m1, one)
        if not any(s > T and leaks(s, E, hours) for s in old):
            pool.append((E, x))
    pool.sort(key=lambda v: (v[0], v[1].touch_utc, v[1].wave))
    got = []
    for E, x in pool:
        if not got or (x.touch_utc - got[-1][1].touch_utc > 8 * H and not leaks(E, got[-1][0], hours)):
            got.append((E, x))
    return got, len(pool), len(old)


def pick_h(m1, one, hours, last_g_E):
    """G の後で、H の絵に G の後 4 時間が写らない場面のうち、形 A が入る物から、買い 3・売り 3 を同じ間隔で(両方の向きの線を確かめるため)。時刻順に並べる。"""
    u = b.scenes()
    u = u[[not leaks(t, last_g_E, hours) for t in u.touch_utc]]
    pool = []
    for _, x in u.iterrows():
        _r, a, E = work(x, m1, one)
        if a is not None:
            pool.append((E, x))
    got = []
    for side in ("買い", "売り"):
        v = [e for e in pool if e[1].side == side]
        for i in np.round(np.linspace(0, len(v) - 1, 3)).astype(int):
            j, step = int(i), -1 if i == len(v) - 1 else 1
            while any(abs(v[j][1].touch_utc - x.touch_utc) <= 8 * H for _, x in got):
                j += step
            got.append(v[j])
    return sorted(got, key=lambda e: e[1].touch_utc), len(pool)


def frame(got, letter):
    q = pd.DataFrame([x for _, x in got]).reset_index(drop=True)
    q["name"] = [f"{letter}{i + 1:03d}" for i in range(len(q))]
    return q


def scenes():
    m1, one, hours = b.data()
    g, n_pool, n_old = pick_g(m1, one, hours)
    hh, n_h = pick_h(m1, one, hours, max(E for E, _ in g))
    G, Hq = frame(g, "G"), frame(hh, "H")
    # 確かめ: 全部の組(順番の近い組だけでなく)で数える
    ends = [E for E, _ in g] + [E for E, _ in hh]
    names = list(G["name"]) + list(Hq["name"])
    pairs = [(names[i], names[j]) for i in range(len(ends)) for j in range(len(ends))
             if i != j and ends[j] > ends[i] and leaks(ends[j], ends[i], hours) and (names[i][0] == "G" or names[j][0] == "G")]
    old = opened()
    from_old = [n for n, E, x in zip(names, ends, [x for _, x in g] ) if any(s > x.touch_utc and leaks(s, E, hours) for s in old)]
    print("opened", n_old, "clean pool", n_pool, "G", len(G), "H", len(Hq), "H pool", n_h)
    print("leak pairs among G and G-H", len(pairs), pairs, "| G visible in opened pictures", len(from_old))
    print("G", G.touch_utc.min(), "to", G.touch_utc.max(), "| H", Hq.touch_utc.min(), "to", Hq.touch_utc.max())
    return m1, one, hours, G, Hq


if __name__ == "__main__":
    scenes()
