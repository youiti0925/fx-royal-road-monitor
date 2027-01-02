"""実験。観測専用 / READY通知不可 / 売買未使用。決め50(止まりの数え直し)で変わった K36 と、変わらず ○ の出入り 3 回以上を目で確かめる絵。勝ち負けは読まない。入る時刻より後の足は描かない。
python -B code/step_gb2_pics4.py"""
import sys, importlib.util, random, pickle
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import picture_gate  # noqa: E402,F401  見送りの赤字(step_gb2_pics3 の verdict が使う)


def load(n, f):
    s = importlib.util.spec_from_file_location(n, HERE / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


P = load("gb2p4", "step_gb2_pics3.py"); C = load("gb2p4c", "step_gb2_k36_check.py"); B, np, pd, plt, d, M, Y = P.B, P.np, P.pd, P.plt, P.d, P.M, P.Y
SEED = 20270152; x = pickle.loads((B.W / "k36b_v4.pkl").read_bytes()); OLD = x[1] if isinstance(x, tuple) else x
V4 = B.rd("step_gb2_cols_v4.csv.gz").set_index("id"); NEW = dict(P.K)


def restart_of(i, k):
    """帯 k(控えの行)の数え始めの足と、数え直した止まりの時刻。"""
    r = M[i]; T, sg = B.TS(r), B.SG(r); tf = k["band_tf"]; n = C.n_at(tf, T); atr = float(d.X["atr"][tf][n - 1 - d.off[tf]])
    zs, a = C.zones(tf, n, 600 if tf == "H4" else 240, atr); lo, hi, first = next(z for z in zs if abs(z[0] - k["band_lo"]) < .0006 and abs(z[1] - k["band_hi"]) < .0006)
    br = C.breaks(T, tf, lo, hi, first, sg); t = np.datetime64(k["draw"]["brk_t"], "m")                     # 絵の帯が使っている抜け
    e = d.end["H1"]; bi = int(np.searchsorted(e, t.astype("datetime64[ns]"), "left")); f = C.again_from(T, sg, lo, hi, br, bi)
    i0 = max(1, int(np.searchsorted(e, d.end[tf][a], "left")))
    return f, [str(e[j])[:16] for j in C.stops(T, sg, lo, hi, max(i0, f), bi)]


def panel(ax, i, k, tail, dropped):
    f, new = restart_of(i, k); old = k["draw"]["stop_t"] if dropped is None else dropped
    P.K[i] = dict(k, draw=dict(k["draw"], stop_t=new if dropped is not None else k["draw"]["stop_t"]))
    P.k36_panel(ax, i)
    head = ax.get_title(loc="left").split("\n"); tf = "H1" if "絵は1時間" in head[0] else "H4"
    head[1] = head[1].split("  → ")[0] + "  → " + tail
    ax.set_title("\n".join(head), fontsize=9, loc="left", pad=16)
    if f:
        t0 = min([P.TF(k["draw"]["first"])] + [P.TF(t) for t in P.K[i]["draw"]["stop_t"]]); a = max(0, int(np.searchsorted(d.end[tf], t0, "left")) - (24 if tf == "H1" else 8))
        j = int(np.searchsorted(d.end[tf], d.end["H1"][f - 1], "left")) - a; y0, y1 = ax.get_ylim(); x0, _x1 = ax.get_xlim()
        if j >= x0:
            ax.axvline(j, color="#555", ls="--", lw=1.1); ax.text(j, y0 + .2 * (y1 - y0), "戻り。この後から数える", fontsize=9, color="#333", ha="center", bbox=dict(fc="white", ec="#555", pad=1))
        else: ax.text(.01, .02, f"数え始め(戻り)は左の外 {str(d.end['H1'][f - 1])[:10]}", transform=ax.transAxes, fontsize=9)
    gone = [t for t in old if t not in new]
    if dropped is not None and gone:
        y0, y1 = ax.get_ylim()
        for t in gone:
            j = int(np.searchsorted(d.end[tf], P.TF(t), "left"))
            t0 = min([P.TF(k["draw"]["first"])] + [P.TF(s) for s in P.K[i]["draw"]["stop_t"]]); a = max(0, int(np.searchsorted(d.end[tf], t0, "left")) - (24 if tf == "H1" else 8))
            if j - a >= 0: ax.plot([j - a], [(k["band_lo"] + k["band_hi"]) / 2], "x", color="#555", ms=8)
    return len(new)


def main():
    main_ = [i for i in Y.index if Y.at[i, "組"] == "主"]
    done = set(pd.read_csv(B.TAB / "step_gb2_pics3_scenes.csv").id); skip = P.skip | done
    g1 = [i for i in main_ if V4.at[i, "K36_新"] == B.OK and Y.at[i, "K36_新"] == B.NG]
    g2 = [i for i in main_ if V4.at[i, "K36_新"] == B.OK and Y.at[i, "K36_新"] == B.OK and int(Y.at[i, "K36_抜け前の出入り回数"]) >= 3]
    W = B.W / "pics4"; W.mkdir(exist_ok=True); rows = []
    for name, ids, ttl in (("K36_k50_maru_batsu", g1, "数え直しで ○→× になった"), ("K36_k50_maru3", g2, "数え直しても ○(抜け前の出入り 3 回以上)")):
        pool = sorted(i for i in ids if i not in skip); sel = random.Random(SEED).sample(pool, min(4, len(pool)))
        rows += [dict(絵=name + ".png", 順=j + 1, id=i, 母数=len(ids), 番号を除いた後=len(pool), 種=SEED) for j, i in enumerate(sel)]
        fig, axs = plt.subplots(2, 2, figsize=(17, 10.5))
        for ax, i in zip(axs.flat, sel):
            if name.endswith("batsu"):
                k = OLD[i]; k = dict(k, draw=dict(k["draw"], first=min([k["draw"]["first"]] + k["draw"]["stop_t"])))    # 数えなくなった止まりも絵に入れる
                print(i, "前の止まり", len(k["draw"]["stop_t"])); n = panel(ax, i, k, "×(2回に足りない)", k["draw"]["stop_t"]); assert n < 2, (i, n)
            else:
                n = panel(ax, i, NEW[i], "○", None); assert n >= 2, (i, n)
        for ax in list(axs.flat)[len(sel):]: ax.axis("off")
        fig.suptitle(f"役割が変わった帯({ttl})  同じ向きに一度抜けて戻っていたら、戻った後の止まりだけ数える(数字=数える止まり、×印=数えなくなった止まり)", fontsize=12) if name.endswith("batsu") else fig.suptitle(f"役割が変わった帯({ttl})  帯の一番早い山谷より前の抜けは今の決まりでは見ないので、古い止まりも数に残る", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .97)); p = W / f"{name}.png"; fig.savefig(p, dpi=70); plt.close(fig); print(name, sel, len(ids), len(pool), p.stat().st_size // 1024, "KB")
    pd.DataFrame(rows).to_csv(W / "step_gb2_pics4_scenes.csv", index=False)


if __name__ == "__main__":
    main()
