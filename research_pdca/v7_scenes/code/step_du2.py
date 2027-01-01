"""実験。観測専用 / READY通知不可 / 売買未使用。手順DU2: 手順DUと同じ流れで、抜けの決め方だけを「5分足の終値が線の外へ 0.3 本分より多く出た最初の足」にする(本分 = 線の足の ATR。その時までに閉じた足)。
戻り・触れ・入る所は、その抜けの後から同じ決まりで取り直す。線の見つけ方は DU と同じ。前の形(step_du_*)は残す。勝ち負けは読まない。
python -B step_du2.py scan 控え 秒 / follow 控え A Z 秒 / stages 控え A Z 秒 / table 控え / compare 控え / cut 控え 秒 / pics 控え   (控えは DU と別の場所。c.pkl はリンク)"""
import importlib.util
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("du2_b", HERE / "code/step_du_build.py"); U = importlib.util.module_from_spec(sp); sp.loader.exec_module(U)
SC, S, read, np, pd, v6h, TAB, OK, NG, NS = U.SC, U.S, U.read, U.np, U.pd, U.v6h, U.TAB, U.OK, U.NG, U.NS
assert U.IT.read is read and U.V.A.read is read and U.IT.I.read is read and U.V.A.M.read is read       # 抜けの見方の差し替えが全部に効くか
TH = SC.TH


def state_of(d, T, tf, ln, sg, born):
    """read.state_of と同じ。違いは抜けの始まりの行だけ: 線の外へ 0.3 本分より多く(線の足の ATR)。"""
    n5 = d.n_at("M5", T); o, h, l, c = d.arr["M5"]; a5 = d.X["atr"]["M5"]
    z0 = d.n_at("M5", d.end[tf][born - 1])
    none = dict(brk_t="", touch_t="", back_t="", dec_t="", reached=0)
    if z0 >= n5: return dict(none, state="抜けていない", brk_no=0)
    idx = np.arange(z0, n5); m = np.array([d.n_at(tf, read.prev5(d, i)) for i in idx]); line = v6h.at(ln, m)
    dist = sg * (c[idx] - line); N = len(idx)
    k = np.searchsorted(d.end[tf], d.end["M5"][idx], "right") - 1 - d.off.get(tf, 0); assert k.min() >= 0
    th = TH * d.X["atr"][tf][k]
    near = l if sg > 0 else h
    last = dict(none, state="抜けていない", brk_no=0); i = 0; no = 0
    while i < N:
        if not dist[i] > th[i]: i += 1; continue                   # 抜けは帯の外で閉じた足から
        no += 1; got = dict(none, brk_t=str(d.end["M5"][idx[i]])[:16], brk_no=no)
        conf = None; wait = False; reach = None
        while i < N and dist[i] > 0:
            if dist[i] >= read.BREAK_ATR * a5[idx[i]] - read.EPS:
                reach = i
                if i + 1 >= N: wait = True
                elif sg * (c[idx[i + 1]] - c[idx[i]]) > read.EPS: conf = i + 1; break
            i += 1
        got.update(dec_t=str(d.end["M5"][idx[reach if reach is not None else i - 1]])[:16], reached=int(reach is not None))
        if conf is None:
            if wait: return dict(got, state="次の足待ち")
            if i >= N: return dict(got, state="終値で抜けた")
            last = dict(got, state="抜け失敗"); continue
        touched = False; res = "はっきり抜けた"; failed = False
        for i in range(conf + 1, N):
            j = idx[i]
            if dist[i] <= -read.BREAK_ATR * a5[j] + read.EPS: failed = True; break
            if not touched:
                if sg * (near[j] - line[i]) <= read.TOUCH + read.EPS: touched, res = True, "抜けた後に線へ戻った"; got["touch_t"] = str(d.end["M5"][j])[:16]
            elif not got["back_t"] and sg * c[j] > sg * (h if sg > 0 else l)[j - 1] + read.EPS: res = "戻って返した"; got["back_t"] = str(d.end["M5"][j])[:16]
        if not failed: return dict(got, state=res)
        last = dict(got, state="抜け失敗")
    return last


read.state_of = state_of


# ---------------- 損切りの直し: 目印の 5分足の山谷を、入る前にもう越えていたら、越えた先の一番端の 1pip 外 ----------------
_stop_at, _one_entry = U.V.stop_at, U.one_entry
CUR = {}


def stop_at(d, x, G, B3, T):
    s, px, sw, p = _stop_at(d, x, G, B3, T)
    if px is None: return s, px, sw, p
    m = CUR["m"]; sg = s["sg"]; i0 = int(np.searchsorted(m["t"], d.end["M5"][p] - np.timedelta64(5, "m"), "left")); i1 = int(np.searchsorted(m["t"], T, "left"))
    assert i1 > i0 and m["t"][i1 - 1] < T                       # 入る足は読まない
    ext = float((m["bl"] if sg > 0 else m["bh"])[i0:i1].min() if sg > 0 else m["bh"][i0:i1].max())
    new = round(ext - sg * .01, 3) if sg * (sw - ext) > .0005 else px
    CUR["old"] = px
    return s, new, sw, p


def one_entry(d, m, m_cols, back_t, side, g):
    CUR.clear(); CUR["m"] = m
    o = _one_entry(d, m, m_cols, back_t, side, g)
    if "old" in CUR:
        o["stop_old"] = CUR["old"]
        if "tp" in o:
            sg = 1 if side == "買い" else -1; risk, gain, rr = U.V.ratio(sg, o["e2_px"], CUR["old"], o["tp"])
            o["stage_old"] = "2倍以上" if risk > 0 and rr >= 2 - 1e-9 else "2倍に足りない"
    return o


U.V.stop_at, U.one_entry = stop_at, one_entry
_put, _rd = U.put, U.rd


def put(df, f, what):
    if f in ("step_du_trades.csv.gz", "step_du_scenes.csv.gz"):       # 前の損切りの列を残す
        E = pickle.loads((Path(CUR["folder"]) / "du_entry.pkl").read_bytes())
        if f == "step_du_scenes.csv.gz": df = df.assign(stop_old=[E[(r.back_t, r.side)].get("stop_old", "") for r in df.itertuples()])
        else:
            by = {(o["e2_t"], o["side"], o["stop"]): o for o in E.values() if o["stage"] == "2倍以上"}
            df = df.assign(損切り_old=[by[(r.入る時刻_utc, r.向き, r.損切り)]["stop_old"] for r in df.itertuples()])
    if "id" in df: df = df.assign(id=df.id.str.replace(r"^DU(\d)", r"DU2-\1", regex=True))
    _put(df, f.replace("step_du_", "step_du2_"), "2(抜けは 0.3 本分より多く外)。" + what)


U.put = put
U.rd = lambda f: _rd(f.replace("step_du_", "step_du2_"))


def compare(folder):
    old = _rd("step_du_scenes.csv.gz"); new = _rd("step_du2_scenes.csv.gz")
    line = lambda q: list(zip(q.side, q.tf, q.a_t, q.b_t))
    for nm, o, w in (("新しい場面", old, new), ("2倍以上の行", old[old.id != ""], new[new.id != ""])):
        key = lambda q: list(zip(q.side, q.tf, q.a_t, q.b_t, q.back_t, q.e2_t))
        same = set(key(o)) & set(key(w)); ro = o[[k not in same for k in key(o)]]; rw = w[[k not in same for k in key(w)]]
        both = set(line(ro)) & set(line(rw))
        print(nm, "DU", len(o), "→ DU2", len(w), "/ 同じ", len(same), "変わった(同じ線)", sum(k in both for k in line(rw)), "消えた", sum(k not in both for k in line(ro)), "増えた", sum(k not in both for k in line(rw)))
    t = _rd("step_du_trades.csv.gz"); t2 = _rd("step_du2_trades.csv.gz")
    print("主の候補 DU", int((t.数える組 == "主の候補").sum()), "→ DU2", int((t2.数える組 == "主の候補").sum()), "重ね", int((t.数える組 == "重ね").sum()), "→", int((t2.数える組 == "重ね").sum()))
    L = U.lines_now(); L = L[L.type == "1"]; have = set(zip(L.side, L.tf, L.a_t, L.b_t))
    main = set(t2.id[t2.数える組 == "主の候補"])
    print("DU2 の主の候補のうち、線が今の場面の表にもある(抜けの時刻だけ違う)", sum(k in have for k, i in zip(line(new), new.id) if i in main), "DU では", sum(k in have for k, i in zip(line(old), old.id) if i in set(t.id[t.数える組 == "主の候補"])))


def stopfix(folder):
    E = pickle.loads((Path(folder) / "du_entry.pkl").read_bytes()).values()
    ch = [o for o in E if "stop_old" in o and "stop" in o and abs(o["stop"] - o["stop_old"]) > 1e-6]
    print("e2で入る", sum(o["e2_status"] in U.E2.ENTER for o in E), "うち損切りを直した", len(ch), "→ 直す前は2倍以上", sum(o["stage_old"] == "2倍以上" for o in ch),
          "直して2倍に届かない", sum(o["stage_old"] == "2倍以上" and o["stage"] != "2倍以上" for o in ch), "2倍以上のまま", sum(o["stage"] == "2倍以上" for o in ch))


def pics(folder):
    v6h.line_of_side = SC.line_of_side_th
    R = U.rd("step_du_trades.csv.gz").set_index("id"); Sc = U.rd("step_du_scenes.csv.gz"); Sc = Sc[Sc.id != ""].set_index("id")
    N = U._load("du_n", "step_cz_bn.py"); P = U._load("du_p", "step_cz_pics.py"); plt = P.plt; PG = N.PG; I = U.IT.I
    pool = sorted(i for i in R.index[R.数える組 == "主の候補"] if int(Sc.at[i, "浅い割れの足"]) > 0 and i not in N.banned())
    got = [str(i) for i in np.random.RandomState(20270116).choice(pool, 4, replace=False)]; print("引く元", len(pool), got)
    out = HERE.parents[1] / "docs/research/v7_scenes/step_du"; out.mkdir(parents=True, exist_ok=True)
    m1, c, d = U.load_all()
    for i in got:
        o = dict(Sc.loc[i]); y = R.loc[i]; tf = o["tf"]; sg = 1 if y.向き == "買い" else -1
        hit, a, b_, n, val = U.pokes(d, o); o_, h, l, cl = d.arr[tf]
        jb = int(np.searchsorted(d.end["M5"], NS(o["break_t"]), "left")); kb = int(np.searchsorted(d.end[tf], NS(o["break_t"]), "left"))
        lo0 = max(0, min(a - 10, n - 60))
        fig, ax = plt.subplots(figsize=(15, 7.5)); N.candles(ax, o_, h, l, cl, lo0, n, 600)
        kk = np.arange(a, n + 1); off = d.off.get(tf, 0); atr = d.X["atr"][tf][np.minimum(kk, n - 1) - off]
        ax.fill_between(kk - lo0, val(kk), val(kk) + sg * TH * atr, color="#ffb74d", alpha=.3, lw=0, label="線の外 0.3 本分の帯(ここで閉じても抜けではない)")
        ax.plot(kk - lo0, val(kk), "-", color="#1565c0", lw=1.5, label=f"場面の線 {o['name']}")
        px = h if sg > 0 else l; dy = (h[lo0:n].max() - l[lo0:n].min()) * .03 * sg
        ax.plot([a - lo0, b_ - lo0], [px[a] + dy, px[b_] + dy], "o", mfc="none", mec="#000", ms=15, mew=1.8, ls="none", label="線の両端")
        hit = [k for k in hit if k < kb]
        ax.plot([k - lo0 for k in hit], [cl[k] for k in hit], "x", color="#000", ms=10, mew=2, ls="none", label=f"浅い割れの足(帯の中で閉じた){len(hit)} 本")
        bc = float(d.arr["M5"][3][jb]); m_ = d.n_at(tf, read.prev5(d, jb)); lv = float(val(m_))
        ka = int(np.searchsorted(d.end[tf], NS(o["break_t"]), "right")) - 1 - off; over = sg * (bc - lv) / float(d.X["atr"][tf][ka])
        ax.plot([kb - lo0], [bc], "*", color="#6a1b9a", ms=19, label=f"抜けた5分足の終値 {bc:.3f}(線 {lv:.3f} の外 {over:.2f} 本分)")
        ax.axvline(kb - lo0, color="#6a1b9a", lw=.9, ls=":")
        E, st, tp = float(y.入る値段), float(y.損切り), float(y.利確)
        lo = min(l[lo0:n].min(), E, st); hi = max(h[lo0:n].max(), E, st); pad = (hi - lo) * .14; ax.set_ylim(lo - pad, hi + pad)
        ax.annotate("抜けた足", (kb - lo0, bc), xytext=(0, 55 * sg), textcoords="offset points", ha="center", fontsize=12, fontweight="bold",
                    arrowprops=dict(arrowstyle="->", lw=1.2, color="#6a1b9a"), bbox=dict(fc="#fff", ec="#6a1b9a", alpha=.9))
        for k, col, ls, nm in ((E, "#000", "-", "入る"), (st, "#d32f2f", "--", "損切り"), (tp, "#2e7d32", "--", "利確")):
            ax.axhline(k, color=col, ls=ls, lw=.9, label=f"{nm} {k:.3f}" + ("" if lo - pad <= k <= hi + pad else f"(枠の{'上' if k > hi else '下'})"))
        ax.plot([n - lo0], [E], "<", color="#000", ms=10, label="入る所")
        ax.set_xlim(-1, n - lo0 + 2); tk = list(range(0, n - lo0, max(1, (n - lo0) // 7)))
        ax.set_xticks(tk); ax.set_xticklabels([str(d.end[tf][lo0 + k])[5:16].replace("T", " ") for k in tk], fontsize=8); ax.grid(alpha=.15)
        ax.legend(loc="upper center", bbox_to_anchor=(.5, -.07), ncol=3, fontsize=9)
        ax.set_title(f"{I.TFJ[tf]}足(入る時までに閉じた足。時刻は足の終わり、UTC)。抜けた5分足 {o['break_t'][5:].replace('T', ' ')}、戻って返した {o['back_t'][5:].replace('T', ' ')}", loc="left", fontsize=11)
        fig.suptitle(f"実験・観測専用・入ってよいではない  DU2 抜けは帯の外で閉じた足  {i} {y.向き}  入る時刻 {y.入る時刻_utc.replace('T', ' ')}\n{PG.headline(sg, E, st, tp)}", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .94)); f = out / f"{i.replace('-', '_')}.png"; k = 2
        while f.exists(): f = out / f"{i.replace('-', '_')}_v{k}.png"; k += 1
        N.save(plt, fig, f)


if __name__ == "__main__":
    mode, folder = sys.argv[1], sys.argv[2]; a = sys.argv[3:]; CUR["folder"] = folder
    if mode == "scan": SC.run(folder, "th", float(a[0]))
    elif mode == "follow": U.follow(folder, a[0], a[1], float(a[2]))
    elif mode == "stages": U.stages(folder, a[0], a[1], float(a[2]))
    elif mode == "table": U.table(folder)
    elif mode == "compare": compare(folder)
    elif mode == "stopfix": stopfix(folder)
    elif mode == "cut": U.cut(folder, float(a[0]))
    elif mode == "pics": pics(folder)
