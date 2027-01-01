"""実験・観測専用 / READY通知不可 / 売買未使用。手順GB2 で K30(根拠が2つ以上)の ○× が替わった主の行を、全部、人の目で確かめる絵にする。勝ち負けは読まない。
描く足は入る時刻より前だけ。根拠は step_gb2.out の K30 と同じ 3 つ(戻りの帯・型の線・役割が変わった帯)を表から読み、数が表の答えと合わなければ止まる。
役割が変わった帯は step_fw_k36why.one を前(60本)と新(600本)で呼び直し、表と合わなければ止まる。最後の 20 の場面(_cf も)は選ばない。
nice python -B step_gb2_pics_K30.py calc | draw 下書きのフォルダ | draw docs(上書きしない) | check"""
import importlib.util
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate  # noqa: E402,F401  損切り・利確の見出しの決まり(2 倍に足りない場面は「見送り」)


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("gbp36", "step_gb2_pics_K36.py")
np, pd, PG, rd, jst, candles, xticks, side_labels, BAN = P.np, P.pd, P.PG, P.rd, P.jst, P.candles, P.xticks, P.side_labels, P.BAN
W = Path("/tmp/claude-0/s/297670254253/scratchpad/gb2pic_K30"); CACHE = W / "calc.pkl"
OK, NG = "○", "×"
NAMES = ("戻りの帯", "型の線", "役割が変わった帯")
COL = ("#00796b", "#e67e22", "#6a1b9a")
MARK = ("緑", "橙", "紫")


def pick(write=True):
    X = rd("step_gb2_cols.csv.gz"); X = X[(X.K30_新 != X.K30_前) & (X["組"] == "主")]
    got, log = {}, []
    for old, new in ((NG, OK), (OK, NG)):
        all_ = sorted(X[(X.K30_前 == old) & (X.K30_新 == new)].id); ids = [i for i in all_ if i.replace("_cf", "") not in BAN]
        got[(old, new)] = ids
        log += [dict(替わり方=f"{old}→{new}", 順=j + 1, id=i, 替わった主の行=len(all_), 番号の除外後=len(ids), 種="", 選び方="替わった主の行を全部(id順)") for j, i in enumerate(ids)]
    if write: pd.DataFrame(log).to_csv(TAB / "step_gb2_pic_scenes_K30.csv", index=False)
    return got


def tables():
    T = {n: rd(f"{f}.csv.gz").set_index("id") for n, f in (("X", "step_gb2_cols"), ("B", "step_dw7_main"), ("K31", "step_gb_k31"), ("S11", "step_fs11_cols"), ("S9", "step_fs9_cols"),
                                                             ("EA", "step_ea_axes"), ("K36", "step_fw_k36why"))}
    return T


def calc():
    FW, _m1, d = P.data(); got = pick(); T = tables(); B, X = T["B"], T["X"]; ids = [i for v in got.values() for i in v]; R = {}
    for i in ids: R[i] = dict(old=P.one(FW, d, B.at[i, "入る時刻_utc"][:16], B.at[i, "向き"]))
    G2 = _load("gbp30_gb2", "step_gb2.py"); calls = G2.k36_wrap(SimpleNamespace(K=FW.K, N=FW.N))
    for i in ids:
        R[i]["new"] = P.one(FW, d, B.at[i, "入る時刻_utc"][:16], B.at[i, "向き"]); o, n = R[i]["old"], R[i]["new"]
        print(i, "前", o["turn"], o["tf"], o["lo"], o["hi"], o["why"]); print(i, "新", n["turn"], n["tf"], n["lo"], n["hi"], n["why"], flush=True)
        assert o["turn"] == X.at[i, "K36_前"] and n["turn"] == X.at[i, "K36_新"], ("役割の答えが表と違う", i)
        if n["lo"] is not None: assert (f"{n['lo']:.3f}", f"{n['hi']:.3f}") == (X.at[i, "K36_帯の下端"], X.at[i, "K36_帯の上端"]), ("表と帯が違う", i)
    assert calls[0] > 0
    W.mkdir(parents=True, exist_ok=True); CACHE.write_bytes(pickle.dumps(R))


def gap(lo, hi, E):
    return round(100 * max(lo - E, E - hi, 0.0), 1)


def scene(d, i, T, R):
    m = T["B"].loc[i]; r = T["X"].loc[i]; ts = m["入る時刻_utc"][:16]; t = np.datetime64(ts, "ns"); sg = 1 if m["向き"] == "買い" else -1; E = float(m["入る値段"])
    A = float(T["EA"].at[i, "atr_h1_pips"]); k31 = T["K31"].loc[i]
    S = dict(id=i, m=m, r=r, T=t, sg=sg, E=E, A=A, old=R[i]["old"], new=R[i]["new"])
    ax = []
    # 戻りの帯: 前は step_gb_k31 の答え、新は step_gb2 の答え。距離は両方とも step_gb_k31 の帯まで(表の作り方のとおり)
    lo, hi = float(k31["K31_帯下"]), float(k31["K31_帯上"]); d31 = float(r["軸_戻り距離pips"])
    assert abs(gap(lo, hi, E) - d31) <= .11, ("戻りの帯の距離が合わない", i, gap(lo, hi, E), d31)
    if r["K31_帯の下端"]: assert abs(float(r["K31_帯の下端"]) - lo) < 2e-3 and abs(float(r["K31_帯の上端"]) - hi) < 2e-3, ("戻りの帯が2通り", i)
    near = d31 <= A + 1e-9
    ax.append(dict(old=dict(lo=lo, hi=hi, dist=d31, near=near, state=r["K31_前"], why=k31["K31_main_理由"], count=r["K31_前"] == OK and near),
                   new=dict(lo=lo, hi=hi, dist=d31, near=near, state=r["K31_新"], why=r["K31_理由"], count=r["K31_新"] == OK and near)))
    # 型の線
    q = {}
    for key, tab in (("old", T["S9"]), ("new", T["S11"])):
        s = tab.loc[i]; px = s["軸_型の値段"]; px = None if px in ("", "対象外") else float(px)
        dist = None if px is None else round(100 * abs(px - E), 1); nr = s["軸_型の近さ"] == OK
        if dist is not None: assert abs(dist - float(s["軸_型_距離pips"])) <= .11, ("型の線の距離が合わない", i, key)
        q[key] = dict(lo=px, hi=px, dist=dist, near=None if px is None else nr, state=s["K33_main"], why=s["K33_理由"], count=s["K33_main"] == OK and nr)
    ax.append(q)
    # 役割が変わった帯
    q = {}
    for key, col, fd in (("old", "K36_前", T["EA"].at[i, "flip_dist_pips"]), ("new", "K36_新", r["軸_役割の線距離pips_新"])):
        o = S[key]; lo, hi = o["lo"], o["hi"]; dist = None if lo is None else gap(round(lo, 3), round(hi, 3), E); state = r[col]
        count = state == OK and fd != "" and float(fd) <= A + 1e-9
        if state == OK: assert dist is not None and abs(dist - float(fd)) <= .11, ("役割の帯の距離が合わない", i, key, dist, fd)
        q[key] = dict(lo=lo, hi=hi, dist=dist, near=None if dist is None else dist <= A + 1e-9, state=state, why=o["why"], count=count, tf=o["tf"])
    ax.append(q)
    n0, n1 = (sum(a[k]["count"] for a in ax) for k in ("old", "new"))
    assert (OK if n0 >= 2 else NG) == r["K30_前"] and (OK if n1 >= 2 else NG) == r["K30_新"] and f"{n1} 個" in r["K30_理由"], ("根拠の数が表と違う", i, n0, n1, r["K30_前"], r["K30_新"])
    S.update(ax=ax, n0=n0, n1=n1)
    return S


def same(a, b):
    return (a["lo"] is None and b["lo"] is None) or (a["lo"] is not None and b["lo"] is not None and abs(a["lo"] - b["lo"]) < 2e-3 and abs(a["hi"] - b["hi"]) < 2e-3)


def panel(d, mt, m1, ax, S):
    m, T, sg, E, A = S["m"], S["T"], S["sg"], S["E"], S["A"] / 100
    o, h, l, c, e, part = P.bars(d, mt, m1, "H1", T, 90); n = len(c)
    candles(ax, o, h, l, c, part)
    y0, y1 = min(float(l.min()), E - A), max(float(h.max()), E + A); span = y1 - y0
    for a in S["ax"]:                                  # 足の近くの根拠は絵に入れる。遠すぎる物は端に札だけ
        for k in ("old", "new"):
            q = a[k]
            if q["lo"] is not None and q["hi"] >= y0 - .4 * span and q["lo"] <= y1 + .4 * span: y0, y1 = min(y0, q["lo"]), max(y1, q["hi"])
    pad = .05 * (y1 - y0); y0 -= pad; y1 += 3 * pad
    ax.set_xlim(-1, n + 3.5); ax.set_ylim(y0, y1)
    ax.axhspan(E - A, E + A, color="#757575", alpha=.13, lw=0)
    for v in (E - A, E + A): ax.axhline(v, color="#757575", lw=.6, ls=":")
    ax.axhline(E, color="black", lw=.9, ls="--")
    labels = [(E, f"{PG.entry_label(sg, E, float(m['損切り']), float(m['利確']))} {E:.3f}", "black"), (E + A, f"近い範囲 ±{S['A']:.1f}pips", "#616161")]
    for name, col, a in zip(NAMES, COL, S["ax"]):
        new, old = a["new"], a["old"]; shown = [(new if new["lo"] is not None else old, "", "-")]
        if new["lo"] is not None and old["lo"] is not None and not same(old, new): shown.append((old, "前の", "--"))
        if new["lo"] is None and old["lo"] is not None: shown = [(old, "前の", "--")]
        for q, pre, ls in shown:
            if q["lo"] is None: continue
            mark = "近い○" if q["near"] else "遠い×"
            if q["lo"] == q["hi"]: ax.axhline(q["lo"], color=col, lw=1.8, ls=ls); txt = f"{pre}{name}\n{q['lo']:.3f} {mark}"
            else:
                if not pre: ax.axhspan(q["lo"], q["hi"], color=col, alpha=.14, lw=0)
                for v in (q["lo"], q["hi"]): ax.axhline(v, color=col, lw=1.0, ls=ls)
                txt = f"{pre}{name}\n{q['lo']:.3f}〜{q['hi']:.3f} {mark}"
            mid = (q["lo"] + q["hi"]) / 2
            if q["lo"] > y1: txt += "(絵の上の外)"; mid = y1
            elif q["hi"] < y0: txt += "(絵の下の外)"; mid = y0
            else: mid = min(max(mid, y0), y1)
            labels.append((mid, txt, col))
    xticks(ax, e, 12)
    side_labels(ax, labels)
    gate = PG.headline(sg, E, float(m["損切り"]), float(m["利確"]))
    ax.set_title(f"{S['id']}  {m['向き']}  入る {jst(T)}(日本時間)  1時間足90本   {gate}" + ("   右端の薄い足=作りかけ" if part else ""), fontsize=9, loc="left")


def why_of(k, q):
    """数えない時の理由を人の言葉で(時刻は入れないか日本時間)。"""
    w = q["why"]
    if k == 0:
        if q["state"] != OK:
            return w.replace("波はあるが帯に居ない: ", "戻りが帯に居ない: ").replace("4時間足ATR", "4時間足の普段の値幅")
        return "帯の端まで普段の値幅 1 本分より遠い"
    if k == 1:
        if q["state"] == OK: return "型の線まで普段の値幅 1 本分より遠い"
        if "見る型が無い" in w: return "見る型が無い(三角・旗・首の型のどれも無い)"
        name = w.split("見る型=")[1].split("(")[0] if "見る型=" in w else "型"
        if "まだ抜けていない" in w: return f"{name}はあるが、首をまだ抜けていない"
        if "抜け失敗" in w: return f"{name}の首を抜けた後、中へ戻って閉じた(抜け失敗)"
        if "確かめ前" in w: return f"{name}の首は抜けたが、確かめ前(次の足待ち)"
        raise AssertionError(("型の理由の言い方が無い", w))
    if q["state"] == OK: return "帯の端まで普段の値幅 1 本分より遠い"
    return w


def words(S):
    r = S["r"]
    body = [(f"答え {r['K30_前']} → {r['K30_新']}", 15, "#b71c1c"),
            (f"数える根拠 前 {S['n0']}個 → 新 {S['n1']}個(2個以上で○)\n近い = 入る値段から {S['A']:.1f}pips(1時間足の普段の値幅 1 本分)以内", 8.5, "black")]
    for k, (name, col, a) in enumerate(zip(NAMES, COL, S["ax"])):
        new, old = a["new"], a["old"]
        t = f"{name}({MARK[k]}): 数える 前 {OK if old['count'] else NG} → 新 {OK if new['count'] else NG}\n"
        def line(q, pre):
            if q["lo"] is None: return f"  {pre}{'型の線' if k == 1 else '帯'}が無い"
            far = "帯の中" if q["dist"] == 0 and q["lo"] != q["hi"] else f"{q['dist']:.1f}pips"
            return f"  {pre}入る値段から {far} → {'近い○' if q['near'] else '遠い×'}"
        if same(old, new) and old["dist"] == new["dist"]: t += line(new, "")
        else: t += line(old, "前: ") + "\n" + line(new, "新: ")
        if not old["count"] and not new["count"] and why_of(k, old) == why_of(k, new): t += "\n  数えない訳: " + why_of(k, new)
        else:
            if not old["count"]: t += "\n  前に数えない訳: " + why_of(k, old)
            if not new["count"]: t += "\n  新で数えない訳: " + why_of(k, new)
        body.append((t, 8.5, col))
    return body


def draw(dest):
    _FW, m1, d = P.data(); mt = np.asarray(m1.t, "datetime64[ns]"); got = pick(write=False); R = pickle.loads(CACHE.read_bytes()); T = tables()
    out = ROOT / "docs/research/v7_scenes/step_gb2" if dest == "docs" else Path(dest)
    for key, name in (((NG, OK), "K30_batsu_maru"), ((OK, NG), "K30_maru_batsu")):
        ids = got[key]; pages = [ids[i:i + 4] for i in range(0, len(ids), 4)]
        for p_, page in enumerate(pages, 1):
            scenes = [scene(d, i, T, R) for i in page]
            head = (f"K30  根拠(戻りの帯・型の線・役割が変わった帯)が2つ以上そろうか。替わり方 {key[0]} → {key[1]}"
                    + (f"({p_}/{len(pages)})" if len(pages) > 1 else "") + "。実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。")
            P.put(out, name + (f"_{p_}" if len(pages) > 1 else ""), P.sheet(scenes, head, lambda ax, S: panel(d, mt, m1, ax, S), words, unit=4.8), dest == "docs")


def check():
    """生の1分足と表から別に計算して照らす。"""
    _FW, _m, d = P.data(); q = P.raw_m1(); mt = np.asarray(q.t, "datetime64[ns]"); R = pickle.loads(CACHE.read_bytes()); T = tables(); got = pick(write=False); bad = []
    end = np.asarray(d.end["H1"], "datetime64[ns]")
    # 1時間足の普段の値幅: 閉じた足の TR の平均(14本と指数の2通りを出して表と見比べる)
    for ids in got.values():
        for i in ids:
            S = scene(d, i, T, R); t = S["T"]; E = S["E"]; n = d.n_at("H1", t)
            hlc = []
            for j in range(n - 200, n):
                z = P.raw_bar(q, mt, end[j] - np.timedelta64(1, "h"), end[j]); hlc.append((z[1], z[2], z[3]))
                if max(abs(z[k] - float(d.arr["H1"][k][j])) for k in range(4)) > 2e-3: bad.append((i, "1時間足が1分足と違う", str(end[j])))
            tr = [max(h - l, abs(h - hlc[k - 1][2]), abs(l - hlc[k - 1][2])) for k, (h, l, _c) in enumerate(hlc) if k]
            a14 = round(100 * float(np.mean(tr[-14:])), 1)
            w = tr[0]
            for v in tr[1:]: w += (v - w) / 14
            if min(abs(a14 - S["A"]), abs(round(100 * w, 1) - S["A"])) > .2: bad.append((i, "普段の値幅が違う", a14, round(100 * w, 1), S["A"]))
            j = np.searchsorted(mt, t, "left"); last = float(q.BidClose.iloc[j - 1])
            part = P.raw_bar(q, mt, end[n - 1], t)
            line = [i, "入る", E, "直前の1分足の終値", last, "普段の値幅 表", S["A"], "別計算 14本平均", a14, "ならし", round(100 * w, 1), "作りかけ", None if part is None else part[:4]]
            for name, a in zip(NAMES, S["ax"]):
                for k in ("old", "new"):
                    z = a[k]
                    if z["lo"] is None: line += [name, k, "無し"]; continue
                    dist = round(100 * max(z["lo"] - E, E - z["hi"], 0.0), 1)
                    if abs(dist - z["dist"]) > .11: bad.append((i, name, k, "距離が違う", dist, z["dist"]))
                    line += [name, k, f"{z['lo']:.3f}-{z['hi']:.3f}", dist, "数える" if z["count"] else "数えない"]
            # 戻りの帯 = 波の始まりと端の 50%〜61.8%
            k31 = T["K31"].loc[i]; s0, f = float(k31["K31_始点"]), float(k31["K31_端の値段"]); st = 1 if f > s0 else -1
            b = sorted([f - st * .5 * abs(f - s0), f - st * .618 * abs(f - s0)])
            if max(abs(b[0] - float(k31["K31_帯下"])), abs(b[1] - float(k31["K31_帯上"]))) > 1.5e-3: bad.append((i, "戻りの帯の計算が違う", b))
            for key, px in (("端", f), ("始点", s0)):
                z = q.iloc[np.searchsorted(mt, np.datetime64(k31[f"K31_{key}_t"][:16], "ns") - np.timedelta64(5, "m"), "left"):np.searchsorted(mt, np.datetime64(k31[f"K31_{key}_t"][:16], "ns"), "left")]
                if not len(z) or min(abs(float(z.BidHigh.max()) - px), abs(float(z.BidLow.min()) - px)) > 2e-3: bad.append((i, f"波の{key}の値段が足に無い", px, k31[f"K31_{key}_t"]))
            print(*line, "波", s0, k31["K31_始点_t"], "→", f, k31["K31_端_t"], flush=True)
    print("違い", len(bad), bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "calc": calc()
    elif a[0] == "draw": draw(a[1])
    elif a[0] == "check": check()
