"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負け・到達は計算しない。入る時刻より後の足は使わない。主の列は変えない。
opp : sign2_a_opposite = ○ の根拠が (a)「帯の外で閉じたひげの足」だけで、そのどの足も反対側のひげ > 線の側のひげ(線の行と三角の主)。
ep  : 線の行。K24 の抜けた足の後、終値が線の反対側へ帯の幅 w より深く戻り、最後の深い戻りの後に終値が線の外へ 5分足ATR14×0.3 以上で閉じ直した行を「抜け直し」とする。
      抜け直した足から step_cz_k24t.one で見た答えを K24_episode に足す(ほかの行は K24_sign2 と同じ)。
pics: 答えが変わる行から種を決めて 4 枚。
python -B step_cz_bn3.py opp|ep|pics"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B2 = _load("bn3_b", HERE / "code/step_cz_bn2.py"); N, T, K, np, pd, S, rd, put = B2.N, B2.T, B2.K, B2.np, B2.pd, B2.S, B2.rd, B2.put


def sets():
    m = rd("step_cm_trades.csv.gz"); m = m[m.形 != "c"]
    return set(m.id) | set(rd("step_db_k23_ids.csv").id), set(m.id[m.数える組 == "主"])


def a_opp(b, o, sg):
    if {k for _j, k in o["_signs"]} != {"a"}: return False
    q = []
    for j, _k in o["_signs"]:
        lo = min(b["o"][j], b["c"][j]) - b["l"][j]; up = b["h"][j] - max(b["o"][j], b["c"][j]); w, other = (lo, up) if sg > 0 else (up, lo)
        q.append(other > w + 1e-9)
    return all(q)


def opp():
    ids, main = sets(); J = S.Judge(); F = rd("step_cz_k24t.csv.gz"); F["sign2_a_opposite"] = ""
    for k, r in F[F.id.isin(ids)].iterrows():
        v = False
        if r.K24_sign2 == K.OK:
            o = T.one(J, r.id, r.time_used); assert o["K24_sign2"] == K.OK; v = a_opp(J.b5, o, 1 if J.R[r.id]["ev"]["side"] == "買い" else -1)
        F.at[k, "sign2_a_opposite"] = str(v)
    put(F, "step_cz_k24t.csv.gz")
    for nm, s in (("線の全部", ids), ("線の主", main)):
        z = F[F.id.isin(s)]; print(nm, len(z), "○", int((z.K24_sign2 == K.OK).sum()), "a_opposite", int((z.sign2_a_opposite == "True").sum()))
    A = B2.Tri(); G = rd("step_cz_k24_tri.csv.gz"); G["sign2_a_opposite"] = ""
    for k, r in G[G.組 == "確かめ後"].iterrows():
        v = False
        if r.K24_tri_main == K.OK:
            q = A.row(r); v = a_opp(A.b, q["o"], q["sg"])
        G.at[k, "sign2_a_opposite"] = str(v)
    put(G, "step_cz_k24_tri.csv.gz")
    z = G[G.組 == "確かめ後"]
    for nm, y in (("三角89", z), ("三角の主(今の数える組)", z[z.今の数える組 == "主"])): print(nm, len(y), "○", int((y.K24_tri_main == K.OK).sum()), "a_opposite", int((y.sign2_a_opposite == "True").sum()))
    print("BL0233", G.set_index("id").sign2_a_opposite["BL0233"])


def again(J, i, T_s):
    """-> None(抜けた足が無い) / dict(state, brk1, back, brk2, o2, o1)"""
    o1 = J.one(i, T_s); b = J.b5; sg = 1 if J.R[i]["ev"]["side"] == "買い" else -1
    brk, n, w, line = o1["_brk"], o1["_n"], o1["_w"], o1["_line"]
    if brk >= n: return None
    back = next((j for j in range(n - 1, brk, -1) if sg * (b["c"][j] - line(j)) < -w - 1e-9), None)
    out = dict(state="戻りなし", brk1=brk, back=back, brk2=None, o1=o1, n=n, w=w, line=line, sg=sg)
    if back is None: return out
    out["brk2"] = next((j for j in range(back + 1, n) if sg * (b["c"][j] - line(j)) >= 0.3 * J.atr[j] - 1e-9), None)
    out["state"] = "戻ったまま" if out["brk2"] is None else "抜け直し"
    return out


def judge_from(J, i, T_s, q):
    real = J.one
    J.one = lambda _i, _T: dict(_brk=q["brk2"], _n=q["n"], _w=q["w"], _line=q["line"], _o=dict(K24="まだ"))
    try: return T.one(J, i, T_s)
    finally: del J.one; assert J.one == real


def ep():
    ids, main = sets(); J = S.Judge(); F = rd("step_cz_k24t.csv.gz"); b = J.b5
    F["K24_episode"] = ""; F["episode_state"] = ""; F["episode_brk1_t"] = ""; F["episode_brk2_t"] = ""
    stamp = lambda j: str(b["end"][j])[:16]
    for k, r in F[F.id.isin(ids)].iterrows():
        q = again(J, r.id, r.time_used)
        F.at[k, "K24_episode"] = r.K24_sign2
        if q is None: F.at[k, "episode_state"] = "抜けた足が無い"; continue
        F.at[k, "episode_state"] = q["state"]; F.at[k, "episode_brk1_t"] = stamp(q["brk1"])
        if q["state"] == "抜け直し":
            F.at[k, "episode_brk2_t"] = stamp(q["brk2"]); F.at[k, "K24_episode"] = judge_from(J, r.id, r.time_used, q)["K24_sign2"]
    put(F, "step_cz_k24t.csv.gz")
    for nm, s in (("線の全部", ids), ("線の主", main)):
        z = F[F.id.isin(s)]; c = z[z.K24_episode != z.K24_sign2]
        print(nm, len(z), z.episode_state.value_counts().to_dict(), "答えが変わる", len(c), (c.K24_sign2 + "→" + c.K24_episode).value_counts().to_dict())
    c = F[F.id.isin(main - N.banned()) & (F.K24_episode != F.K24_sign2)]
    got = sorted(np.random.RandomState(20270106).choice(sorted(c.id), min(6, len(c)), replace=False))
    print("例"); print(F.set_index("id").loc[got, ["K24_sign2", "K24_episode", "episode_brk1_t", "episode_brk2_t", "time_used"]].to_string())


def pics():
    ids, main = sets(); J = S.Judge(); F = rd("step_cz_k24t.csv.gz").set_index("id", drop=False); b = J.b5
    M = pd.concat([rd("step_cy_trades.csv.gz"), rd("step_cm_trades.csv.gz")]).drop_duplicates("id", keep="last").set_index("id")
    pool = sorted(F.id[F.id.isin(main - N.banned()) & (F.K24_episode != F.K24_sign2)])
    got = [str(i) for i in np.random.RandomState(20270107).choice(pool, 4, replace=False)]; print("引いた", got, "引く元", len(pool))
    P = _load("bn3_p", HERE / "code/step_cz_pics.py"); plt = P.plt; PG = N.PG
    for i in got:
        r = F.loc[i]; q = again(J, i, r.time_used); o = judge_from(J, i, r.time_used, q); assert o["K24_sign2"] == r.K24_episode
        o0 = T.one(J, i, r.time_used); sg, n, w, line, b1, b2 = (q[k] for k in ("sg", "n", "w", "line", "brk1", "brk2")); x = M.loc[i]
        E, st, tp = (float(x[k]) for k in ("入る値段", "損切り", "利確"))
        a = max(0, b1 - 12); fig, ax = plt.subplots(figsize=(15, 7.5)); N.candles(ax, b["o"], b["h"], b["l"], b["c"], a, n, 520)
        js = range(a, n); xs = [j - a for j in js]
        ax.plot(xs, [line(j) for j in js], color="#ef6c00", ls="--", lw=1.2, label="線")
        ax.fill_between(xs, [line(j) - w for j in js], [line(j) + w for j in js], color="#ffca28", alpha=.25, label=f"線の帯 ±{100 * w:.2f} pips")
        t = lambda j: str(b["end"][j])[5:16].replace("T", " ")
        for j, col, nm in ((b1, "#7b1fa2", "抜けた足 1 つ目"), (q["back"], "#616161", "深く戻った足(最後)"), (b2, "#1e88e5", "抜け直した足")):
            ax.axvspan(j - a - .5, j - a + .5, color=col, alpha=.25, label=f"{nm} {t(j)}")
        lo = min(b["l"][a:n].min(), st, E); hi = max(b["h"][a:n].max(), st, E); pad = (hi - lo) * .1; ax.set_ylim(lo - pad * 1.5, hi + pad * 1.5)
        for k, col, ls, nm in ((E, "#000", "-", "入る"), (st, "#d32f2f", ":", "損切り"), (tp, "#2e7d32", ":", "利確")):
            ax.axhline(k, color=col, ls=ls, lw=1.1, label=f"{nm} {k:.3f}" + ("" if lo - pad <= k <= hi + pad else f"(枠の{'上' if k > hi else '下'})"))
        ax.plot([n - a], [E], "<", color="#000", ms=10, label="入る所(最後の足の次)")
        for obj, mk, col, dy, nm in ((o0, "o", "#d81b60", .4, "今の決まりの反転の足"), (o, "D", "#1e88e5", .9, "抜け直しからの反転の足")):
            marks = sorted({j for j, _k in obj["_signs"]})
            if marks: ax.plot([j - a for j in marks], [(b["l"][j] - pad * dy) if sg > 0 else (b["h"][j] + pad * dy) for j in marks], mk, mfc="none", mec=col, mew=1.5, ms=9, ls="none", label=nm)
        ax.set_xlim(-1, n - a + 2)
        tk = list(range(0, n - a, max(1, (n - a) // 8))); ax.set_xticks(tk); ax.set_xticklabels([str(b["end"][a + k] - np.timedelta64(5, "m"))[5:16].replace("T", " ") for k in tk], fontsize=8); ax.grid(alpha=.15)
        ax.legend(loc="center left", bbox_to_anchor=(1.01, .5), fontsize=9)
        ax.set_title("5分足(入る直前まで)。目盛りは足の始まり、右の印の時刻は足の終わり(UTC)", loc="left", fontsize=11)
        fig.suptitle(f"実験・観測専用・入ってよいではない  {i} {J.R[i]['ev']['side']}  入る時刻 {r.time_used.replace('T', ' ')}(UTC)\n{PG.headline(sg, E, st, tp)}\n"
                     f"K24 今の主: {r.K24_sign2}。抜け直した足から見ると: {r.K24_episode}(比べる列。主は変えない)", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .93)); N.save(plt, fig, N.new_path(f"K24EP_{i}"))


if __name__ == "__main__":
    dict(opp=opp, ep=ep, pics=pics)[sys.argv[1]]()
