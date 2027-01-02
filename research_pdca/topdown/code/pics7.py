"""EXPERIMENT (実験). ../PREREG_v7.md: 12 seeded charts per scale + summary. python -B pics7.py B|S|sum"""
from run7 import *
from pics6 import chart, plt, BANNER, SC

OUT = ROOT / "docs/research/round151/v7"


def one(sc):
    W = World7(sc)
    t = pd.read_csv(TAB7 / f"trades_{sc}.csv")
    keys = {}
    for r in t.itertuples():
        d = keys.setdefault((r.entry_jst, r.side, r.entry_type), dict(vers=set(), crash=set(), head=False, row=r))
        d["vers"].update(r.version.split("+")); d["crash"].add(r.crash)
        d["head"] |= (r.crash, r.filter, r.entry_type, r.version, r.K56, r.exit) == tuple(HEAD[k] for k in ("crash", "filter", "entry", "version", "K56", "exit"))
    ks = sorted(keys)
    pick = np.sort(np.random.default_rng(SEED).choice(len(ks), min(12, len(ks)), replace=False))
    jobs = [(f"{sc}_{n:02d}", ks[q], f"{sc}-{n}") for n, q in enumerate(pick, 1)]
    if sc == "B":   # extra, not part of the random 12: the scene that led to v7
        extra = [k for k in ks if k[0] == "2023-08-24 11:30:00"]
        jobs += [("B_extra", extra[0], "追加（抽選外）")]
    for name, k, title in jobs:
        d = keys[k]; row = d["row"]
        x = find(W, row._replace(crash=sorted(d["crash"])[-1], version="S" if "S" in d["vers"] else "H"))
        note = f"（②まで {(x['T2'] - x['entry']) / (x['entry'] - x['stop']):.1f}）"
        if d["crash"] == {"crash-off"}: note += "　※急変の決まりありでは入らない"
        if d["head"]: note += "　★主役の行"
        path = OUT / f"{name}_{k[0][:10]}_{k[1]}_{k[2][2:]}.png"
        chart(W, x, "・".join(sorted(d["vers"], reverse=True)), path, f"{title}　{SC[sc]}", note=note)
        print(path.name)


def summary():
    fig = plt.figure(figsize=(14, 11), dpi=75)
    fig.text(.5, .985, BANNER, ha="center", va="top", fontsize=15, color="#a00000")
    fig.text(.5, .952, "版7 まとめ　2022-02-11〜2024-01-31 ドル円。合否の判定ではない", ha="center", va="top", fontsize=16)
    y = .9
    for sc in "BS":
        r = pd.read_csv(TAB7 / f"results_{sc}.csv")

        def line(u, big):
            nonlocal y
            et = {"E-break": "抜けの次", "E-retest": "戻り"}[u.entry]
            nm = f"{et} 版{u.version} {u.K56} {'急変の決まりあり' if u.crash == 'crash-v6' else '急変の決まりなし'}"
            txt = f"{nm}：0回" if u.trades == 0 else f"{nm}：{u.trades:.0f}回 {u.wins:.0f}勝{u.losses:.0f}敗 勝率{u.win_pct:.0f}% {u.net_pips:+.0f} pips（{u.yen:+,.0f}円） 上位5回抜き{u.without_best5:+.0f} 週{u.per_week:.2f}回 p={u.p:.2f}"
            fig.text(.02 if big else .03, y, ("★主役　" if big else "") + txt, fontsize=13 if big else 11,
                     color="#555" if u.trades == 0 else "#006600" if u.net_pips > 0 else "#b00000")
            y -= .034 if big else .025

        fig.text(.02, y, SC[sc] + ("　目標：週1回" if sc == "B" else "　目標：1日数回") + "　（全部：上の足の向きに絞る・半分ずつ）", fontsize=14); y -= .036
        line(next(r[r.headline].itertuples()), True)
        for u in r[(r.exit == "x3") & (r["filter"] == "filter") & ~r.headline & (r.K56 != "K56-T1")].itertuples():
            line(u, False)
        y -= .025
    fig.savefig(OUT / "summary.png"); plt.close(fig)


if __name__ == "__main__":
    summary() if sys.argv[1] == "sum" else one(sys.argv[1])
