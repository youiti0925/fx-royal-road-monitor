"""実験・観測専用 / 売買未使用。step_tr_k57 の別係の確かめ。決めの文(決め6・決め20)と今の主(step_fr_cols)から自分の書き方で数え直して照らす。
山谷・越えた・週足の壁は自分で書く(借りるのは足の読み込みと n_at だけ)。入る時刻より後の足は使わない。勝ち負けは読まない。
python3 -B code/step_tr_k57_check.py part 秒 | compare | cut"""
import importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"; W = Path("/tmp/claude-0/s/297670254253/scratchpad/tr_k57_check")
s = importlib.util.spec_from_file_location("ba_ld", H / "code/step_ba_table.py"); BA = importlib.util.module_from_spec(s); s.loader.exec_module(BA)
np, pd = BA.np, BA.pd
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
NAMES = ("週足の山谷", "日足の山谷", "4時間足の山谷", "1円の節目")
PIP, BAND, E9 = .01, .03, 1e-9


def swing(x, k, strict_left):
    """x の山(大きい方)の番号。左右 k 本がそろう物だけ。右は同じ値でもよい。"""
    n = len(x)
    if n < 2 * k + 1: return np.array([], int)
    v = np.lib.stride_tricks.sliding_window_view(x, 2 * k + 1)
    mid = v[:, k:k + 1]
    left = (mid > v[:, :k]) if strict_left else (mid >= v[:, :k])
    return np.flatnonzero(left.all(1) & (mid >= v[:, k + 1:]).all(1)) + k


def closed_beyond(d, T, sg, tf, j, px):
    """(自分の足の終値(+今の足の中の5分足)で 1pip より先, 山谷の後の5分足(昔は1時間足)の終値で 1pip 以上先)"""
    n = d.n_at(tf, T); own = d.arr[tf][3][j + 1:n]; tail = d.arr["M5"][3][d.n_at("M5", d.end[tf][n - 1]):d.n_at("M5", T)]
    a = any(len(q) and (sg * (q - px)).max() > PIP + E9 for q in (own, tail))
    t0 = d.end[tf][j]
    i0 = int(np.searchsorted(d.end["M5"], t0, "right")); i1 = d.n_at("M5", T); m5 = d.arr["M5"][3][i0:i1]
    start = d.end["M5"][0]; h0 = int(np.searchsorted(d.end["H1"], t0, "right")); h1 = int(np.searchsorted(d.end["H1"], start, "right"))
    h1 = min(h1, d.n_at("H1", T)); old = d.arr["H1"][3][h0:h1]
    b = any(len(q) and (sg * (q - px)).max() >= PIP - E9 for q in (m5, old))
    return a, b


def walls(d, T, sg, E, r6=True, r20=True, ahead20=True):
    """-> (数える壁 [(値段, 種類)], 外した壁 [(値段, 種類, 決め)])"""
    col = 1 if sg > 0 else 2; out, cut = [], []
    for tf, src in (("H4", "4時間足の山谷"), ("D", "日足の山谷")):
        n = d.n_at(tf, T); x = d.arr[tf][col][:n]
        for j in swing(sg * x, 5, True):
            p = float(x[j])
            if tf == "H4":
                if j < n - 600: continue
                a, b = closed_beyond(d, T, sg, tf, int(j), p)
                if a: continue
                if r6 and b: cut.append((p, src, "6")); continue
            elif r20 and j < n - 800:
                if ahead20 and not sg * (p - E) > E9: cut.append((p, src, "20")); continue
                a, b = closed_beyond(d, T, sg, tf, int(j), p)
                if a or b: cut.append((p, src, "20")); continue
            out.append((p, src))
    for tf, src, k, last in (("D", "日足の山谷", 5, 800), ("W", "週足の山谷", 2, 200)):
        n = d.n_at(tf, T); a0 = max(0, n - last); hi = d.arr[tf][1][a0:n]; lo = d.arr[tf][2][a0:n]
        out += [(float(hi[j]), src) for j in swing(hi, k, False)] + [(float(lo[j]), src) for j in swing(-lo, k, False)]
    n = d.n_at("W", T); x = d.arr["W"][col][:n]
    for j in swing(sg * x, 5, True):
        p = float(x[j])
        if j < n - 200 and sg * (p - E) > E9 and not closed_beyond(d, T, sg, "W", int(j), p)[0]: out.append((p, "週足の山谷"))
    return [(round(p, 3), s) for p, s in out], [(round(p, 3), s, k) for p, s, k in cut]


def near(ws, tp):
    got = [(round(abs(p - tp) * 100, 1), NAMES.index(s), p) for p, s in ws if abs(p - tp) <= BAND + E9]
    y = float(int(tp + .5))
    if abs(y - tp) <= BAND + E9: got.append((round(abs(y - tp) * 100, 1), 3, y))
    return sorted(got)


def cols(got, tp, sg):
    if not got: return dict(種類="", 値段="", 差pips="", 線の側="", 全部="")
    dist, k, p = got[0]
    return dict(種類=NAMES[k], 値段=f"{p:.3f}", 差pips=str(dist), 線の側="同じ" if dist <= .06 else "利確が線の手前" if sg * (p - tp) > 0 else "利確が線を越えた先",
                全部=" / ".join(dict.fromkeys(f"{NAMES[k]} {p:.3f}" for _d, k, p in got)))


def inputs():
    M = rd("step_dw7_main.csv.gz"); a = rd("step_dw6_cols.csv.gz").set_index("id").K57.to_dict(); t = rd("step_dw6b_tri.csv.gz").set_index("id").K57.to_dict()
    a.update(t); return M, {i: a.get(i, "") for i in M.id}


def one(d, r, base):
    T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if r["向き"] == "買い" else -1; E = float(r["入る値段"]); tp = float(r["利確"])
    o = {}
    for key, kw in (("new", {}), ("old", dict(r6=False, r20=False)), ("only6", dict(r20=False)), ("only20", dict(r6=False)), ("noahead", dict(ahead20=False))):
        ws, cut = walls(d, T, sg, E, **kw); got = near(ws, tp); c = cols(got, tp, sg)
        c["答え"] = "○" if base == "○" or got else base
        if key == "new": c["外した"] = sorted({(p, s, k) for p, s, k in cut if abs(p - tp) <= BAND + E9})
        o[key] = c
    return o


def part(sec):
    t0 = time.time(); W.mkdir(parents=True, exist_ok=True); p = W / "part.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    M, base = inputs(); d = BA.load()[2]
    for r in M.to_dict("records"):
        if r["id"] in done: continue
        if time.time() - t0 > sec: break
        done[r["id"]] = one(d, r, base[r["id"]])
    p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(M))


KEYS = ("種類", "値段", "差pips", "線の側", "全部")


def same(c, a, b):
    if c == "全部": return set(a.split(" / ")) == set(b.split(" / "))
    if c in ("差pips", "値段") and a and b: return abs(float(a) - float(b)) < 1e-6
    return a == b


def compare():
    done = pickle.loads((W / "part.pkl").read_bytes()); M, base = inputs(); X = rd("step_tr_k57.csv.gz").set_index("id")
    F = rd("step_fr_cols.csv.gz").set_index("id")
    assert len(M) == 2892 and len(done) == 2892 and list(X.index) == list(M.id), "行がそろわない"
    bad = {}
    def miss(c, i, theirs, mine): bad.setdefault(c, []).append((i, theirs, mine))
    for r in M.to_dict("records"):
        i = r["id"]; o = done[i]; x = X.loc[i]; f = F.loc[i]
        if x.K57 != o["new"]["答え"]: miss("K57", i, x.K57, o["new"]["答え"])
        if x.K57_前 != f.K57_main: miss("K57_前=step_fr", i, x.K57_前, f.K57_main)
        if o["old"]["答え"] != f.K57_main: miss("今の主の作り直し 答え", i, f.K57_main, o["old"]["答え"])
        for c in KEYS:
            col = "K57_線の側" if c == "線の側" else "K57_差pips" if c == "差pips" else f"K57_近い線の{c}"
            if not same(c, x[col], o["new"][c]): miss(col, i, x[col], o["new"][c])
            if not same(c, x[col + "_前"], f[col]): miss(col + "_前=step_fr", i, x[col + "_前"], f[col])
            if not same(c, f[col], o["old"][c]): miss("今の主の作り直し " + col, i, f[col], o["old"][c])
        moved = lambda k: o[k]["答え"] != o["old"]["答え"] or any(not same(c, o[k][c], o["old"][c]) for c in KEYS)
        mine = []
        if moved("new"):
            mine = [n for n, k in (("6", "only6"), ("20", "only20")) if moved(k)]
        theirs = [v for v in ("6", "20") if v in x.変わった決め]
        if mine != theirs: miss("変わった決め", i, x.変わった決め, "・".join(mine))
        # 理由: 型と、書き足した「数えない線」
        head = x.K57_理由.split("抜かれていて数えない線")[0].rstrip("。、 /;")
        n = o["new"]; tp = float(r["利確"])
        want = ("前から○" if base[i] == "○" else f"利確 {tp:.3f} から {x.K57_差pips}pips に {x.K57_近い線の種類} {x.K57_近い線の値段}({x.K57_線の側})" if n["種類"]
                else f"利確 {tp:.3f} の前後3pipsに日足・週足・4時間足の山谷も1円の節目も無い")
        if head != want: miss("K57_理由 本文", i, head, want)
        tail = x.K57_理由[len(head):]
        if tail:
            import re
            got = {round(float(v), 3) for v in re.findall(r"\d+\.\d{3}", tail)}; my = {p for p, _s, _k in n["外した"]}
            if got != my: miss("K57_理由 数えない線の値段", i, sorted(got), sorted(my))
        elif moved("new") and n["外した"]: miss("K57_理由 数えない線の書き足し無し", i, "", n["外した"])
    for c, v in bad.items(): print("違い", c, len(v), v[:8])
    print("違いの列の数", len(bad))
    main = [r["id"] for r in M.to_dict("records") if r["組_合わせ"] == "主"]
    for nm, ids in (("全部", list(M.id)), ("主", main)):
        for k in ("old", "new"): print(nm, k, "○", sum(done[i][k]["答え"] == "○" for i in ids), "×", sum(done[i][k]["答え"] == "×" for i in ids), "他", sum(done[i][k]["答え"] not in "○×" for i in ids))
    for k in ("only6", "only20", "new", "noahead"):
        ch = [i for i in M.id if done[i][k]["答え"] != done[i]["old"]["答え"]]
        wl = [i for i in M.id if done[i][k]["答え"] != done[i]["old"]["答え"] or any(not same(c, done[i][k][c], done[i]["old"][c]) for c in KEYS)]
        print(k, "答えが変わる", len(ch), ch, "列が変わる", len(wl), "主", len(set(wl) & set(main)))
    print("入る向きの先の絞りの有る無しで違う行", [i for i in M.id if done[i]["new"] != done[i]["noahead"] and any(done[i]["new"][c] != done[i]["noahead"][c] for c in KEYS + ("答え",))])
    print("入る時刻の最後", max(M.入る時刻_utc))


def cut():
    done = pickle.loads((W / "part.pkl").read_bytes()); M, base = inputs(); d = BA.load()[2]
    ch = [i for i in M.id if done[i]["new"]["答え"] != done[i]["old"]["答え"]]
    ids = ch + list(M[~M.id.isin(ch)].id.sample(60 - len(ch), random_state=7)); bad = []; n = 0
    for r in M[M.id.isin(ids)].to_dict("records"):
        T = np.datetime64(r["入る時刻_utc"][:16], "ns")
        end = {t: d.end[t][:d.n_at(t, T)] for t in d.arr}; arr = {t: tuple(v[:len(end[t])] for v in d.arr[t]) for t in d.arr}
        assert all(len(e) == 0 or e[-1] <= T for e in end.values())
        x = BA.read.D(arr, end, d.X["atr"]); n += 1
        if one(x, r, base[r["id"]]) != done[r["id"]]: bad.append(r["id"])
    print("後の足を消した", n, "行 違う", len(bad), bad)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "part": part(float(sys.argv[2]))
    elif c == "compare": compare()
    elif c == "cut": cut()
