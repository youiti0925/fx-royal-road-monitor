"""実験。観測専用 / READY通知不可 / 売買未使用。
v6o: 型の線の入り(tri と retouch を1つに)。抜けの確認(K28)→ 1分足で線へ戻る → 返しを確かめる → 次の1分足の始値。入った後は読まない。
買いで書く(売りは上下を返す)。足は Bid(5分足と同じ)。
python -B v6o.py calc DIR SIZE [budget]  /  cut DIR"""
import sys, time, pickle
from contextlib import contextmanager
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import v6n                                                  # noqa: E402
from v6n import v6m, v6l, v6k, v6j, v6i, v6h, v6, v5, v4, np, pd  # noqa: E402

ATR_X, TOUCH, WALK = 0.3, 0.01, v6i.WALK                     # 0.01 = 1 pip
STOPS = ["CHASE", "K03", "K05", "K06", "K56"]


@contextmanager
def entry_as(km, e, spread):
    """入る値段を1分足の始値にする間だけ、判定が使う entry_at を差し替える。"""
    old = v4.entry_at
    v4.entry_at = lambda c, r, k: (km, e, spread)
    try: yield
    finally: v4.entry_at = old


def line_at(c, x, i):
    """5分足 i の間の線の値(返した向き)。"""
    return x["sg"] * v6h.at(x["ln"], c.n_at(x["ptf"], c.d.end["M5"][i - 1]))


def m1_mir(c, sg):
    m = c.d.m
    return (m["BidHigh"], m["BidLow"], m["BidClose"]) if sg > 0 else (-m["BidLow"], -m["BidHigh"], -m["BidClose"])


def confirm(c, x, end):
    """線の外にいる間、0.3×ATR 以上の足と、終値が進む次の足の最初の組。-> (抜けの足 b or None, 理由, 走りの終わり)"""
    sg = x["sg"]; cl = c.d.c; i = x["k"]; strong = False
    while i + 1 < end:
        d = sg * cl[i] - line_at(c, x, i)
        if d <= 0: break
        if d >= ATR_X * c.d.a[i] - 1e-9:
            strong = True
            if sg * (cl[i + 1] - cl[i]) > 1e-9: return i, "", i + 1
        i += 1
    return None, ("次の足が続かないまま線の内側へ" if strong else "0.3に届かず線の内側へ"), i


def follow(c, x, b, endm):
    """確認の後の1分足。-> dict(why, ...)"""
    sg = x["sg"]; d = c.d; E5 = d.end["M5"]
    H, L_, C = m1_mir(c, sg)
    m0 = d.minute(E5[b + 1])
    if m0 >= endm: return dict(why="期間の終わり", last=b + 1)
    # 戻る前に届いたら取り消す利確1: 確認した時点(次の足の終値)から見た物
    with entry_as(m0, float(d.c[b + 1]), .004):
        tp0 = sg * v6m.target1(c, b + 1, sg, x["det"], x["ptf"], x["size"])["tp1"]
    bar = b + 2; touch = None; m = m0; line = line_at(c, x, b + 2) if b + 2 < len(E5) else None
    while m < endm:
        i = int(np.searchsorted(E5, d.t[m], "right"))
        if i > len(E5): break                                 # len(E5) は、まだ閉じていない今の5分足
        while bar <= i:                                       # 閉じた5分足を順に確かめる
            j = bar - 1
            if j >= b + 2 and sg * d.c[j] - line_at(c, x, j) <= -ATR_X * d.a[j] + 1e-9:
                return dict(why="抜けの失敗(線の内側へ0.3×ATR以上)", last=j, touch=touch)
            if bar - x["k"] > WALK: return dict(why="期限切れ", last=bar, touch=touch)
            line = line_at(c, x, bar); bar += 1
        if touch is None:
            if L_[m] <= line + TOUCH + 1e-9: touch = m
            elif H[m] >= tp0 - 1e-9: return dict(why="戻る前に利確1に届いた", last=i)
        else:
            top = m0 + int(np.argmax(H[m0:touch + 1]))        # 線に触れた戻りの始まり(触れた後に動かさない)
            hi = None
            for j in range(m - 3, top, -1):                   # 左右2本の小さな山(今の足より前に確定)
                if H[j] > H[j - 2:j].max() + 1e-9 and H[j] >= H[j + 1:j + 3].max() - 1e-9: hi = j; break
            kind = "小さな山" if hi is not None else "一番安い足の高値"
            if hi is None: hi = top + int(np.argmin(L_[top:m]))
            if C[m] > H[hi] + 1e-9:
                if m + 1 >= endm: return dict(why="期間の終わり", last=i)
                low = top + int(np.argmin(L_[top:m + 1]))
                return dict(why="", touch=touch, trig=m, hi=hi, kind=kind, low=low, top=top, m0=m0, tp0=round(sg * tp0, 3), last=i)
        m += 1
    return dict(why="期間の終わり", last=bar, touch=touch)


LAST = {}


def one(c, x, b, f):
    """返しが出た回を判定に通す。-> (row or None, 理由)"""
    sg, ptf, size = x["sg"], x["ptf"], x["size"]; d = c.d
    km = f["trig"] + 1
    k = int(np.searchsorted(d.end["M5"], d.t[km], "right")) - 1      # 入る時までに閉じた最後の5分足
    ask, bid = float(d.m["AskOpen"][km]), float(d.m["BidOpen"][km])
    e, spread = (ask if sg > 0 else bid), max(ask - bid, .004)
    n = c.n_at(ptf, d.end["M5"][k]); L = sg * v6h.at(x["ln"], n)
    _, L_, _ = m1_mir(c, sg)
    stop = float(L_[f["low"]]) - spread - v6k.BAR_PAD
    jl = min(int(np.searchsorted(d.end["M5"], d.t[f["low"]], "right")), k)
    y = dict(x, src="retouch", k=k, n=int(n), nk=int(n), b0=int(b), j=jl, L=float(sg * L))
    with entry_as(km, e, spread):
        g = v6i.judge(c, y)
        if g is None: return None, "判定が出ない"
        t = v6m.target1(c, k, sg, y["det"], ptf, size)
        opp = v6l.opp_line(c, k, sg, v6.DTF[size], t["tp1"])
    LAST.update(y=y, g=g, f=f)
    row = dict(g["row"]); risk = sg * e - stop; gain = sg * t["tp1"] - sg * e
    at = pd.Timestamp(d.t[km])
    row.update(t, opp1=opp, source="line", size=size, sg=sg, k=k, k0=int(x["k"]), break_bar=int(b), cid=f"line{'' if size == 'BIG' else 's'}{x['ln'][0]}{'U' if sg > 0 else 'D'}",
               line_a=int(x["ln"][0]), other_a=int((x["det"]["D"] if sg > 0 else x["det"]["U"])[0]), line=round(float(sg * L), 3), entry=round(e, 3),
               time_utc=str(at)[:19], time_jst=str(at + v6.JST)[:16], km=int(km), trig_kind=f["kind"],
               chase=round(100 * (sg * e - L), 1), CHASE=int(abs(sg * e - L) <= .05 + 1e-9), stop=round(sg * stop, 3), stop_pips=round(100 * risk, 1),
               spread_pips=round(100 * spread, 1), t_pips=round(100 * gain, 1), rr=round(gain / risk, 2) if risk > 0 else 0.0,
               K56=int(risk > 0 and gain / risk >= 2.0 - 1e-9), ans_K28="○", K28=1,
               touch_utc=str(pd.Timestamp(d.t[f["touch"]]))[:19], trig_utc=str(pd.Timestamp(d.t[f["trig"]]))[:19])
    row["stopped_by"] = ";".join(a for a in STOPS if not row[a])
    return row, ""


def setup(c, x, end, endm):
    """1本の抜けを最後まで。-> (rec, 次の抜けを数えてよい5分足)"""
    key = dict(size=x["size"], sg=x["sg"], k0=int(x["k"]), line_a=int(x["ln"][0]))
    b, why, last = confirm(c, x, end)
    if b is None: return dict(key, stage="確認できない", why=why), last
    f = follow(c, x, b, endm)
    rec = dict(key, b=int(b), touched=f.get("touch") is not None)
    if f["why"]: return dict(rec, stage="戻った" if rec["touched"] else "確認", why=f["why"]), f["last"]
    row, why = one(c, x, b, f)
    if row is None: return dict(rec, stage="返した", why=why), f["last"]
    return dict(rec, stage="返した", why=row["stopped_by"], row=row), f["last"]


def calc(folder, size, budget=25.0):
    m1, c = v6.load_all()
    a, end = v6h.period(c); endm = c.d.minute(c.d.end["M5"][end - 1])
    p = Path(folder) / f"o_{size}.pkl"
    S = pickle.loads(p.read_bytes()) if p.exists() else dict(next=a, recs=[], busy={})
    start = time.time(); last_save = start
    while S["next"] < end and time.time() - start < budget:
        hi = min(S["next"] + 100, end)
        for x in v6i.breaks(c, S["next"], hi, v6i.PTF[size]):
            x = dict(x, size=size); key = (x["sg"], x["ln"][0])
            if x["k"] <= S["busy"].get(key, -1): continue    # 同じ線の前の回がまだ生きている
            rec, last = setup(c, x, end, endm)
            S["busy"][key] = last; S["recs"].append(rec)
        S["next"] = hi
    p.write_bytes(pickle.dumps(S))
    print(size, S["next"] - a, "/", end - a, "recs", len(S["recs"]), flush=True)


def cut(folder, budget=30.0):
    """入った回を、入る1分足の始値までで切ったデータから作り直して比べる。"""
    m1, c = v6.load_all()
    E = pd.read_csv(HERE / "tables/entries_o_new.csv", comment="#", dtype={"cid": str}).to_dict("records")
    p = Path(folder) / "cut.csv"
    res = pd.read_csv(p).to_dict("records") if p.exists() else []
    start = time.time()
    for q in E[len(res):]:
        at = pd.Timestamp(q["time_utc"])
        part = m1[m1.t <= at].reset_index(drop=True).copy()
        for a in part.columns:                                # 入る分は始値だけ知っている
            if a.endswith(("High", "Low", "Close")): part.loc[part.index[-1], a] = part[a.replace("High", "Open").replace("Low", "Open").replace("Close", "Open")].iat[-1]
        c2 = v5.C(part, at + pd.Timedelta("1min"))
        diff = "出ない"
        for x in v6i.breaks(c2, int(q["k0"]), int(q["k0"]) + 1, v6i.PTF[q["size"]]):
            x = dict(x, size=q["size"])
            if x["sg"] != q["sg"] or x["ln"][0] != q["line_a"]: continue
            r = setup(c2, x, len(c2.d.end["M5"]), len(c2.d.t))[0].get("row")
            diff = "出ない" if r is None else " ".join(a for a in ("time_utc", "entry", "stop", "tp1", "chase", "break_bar") if str(r[a]) != str(q[a]))
        res.append(dict(cid=q["cid"], time_utc=q["time_utc"], same=int(not diff), diff=diff))
        if diff: print(res[-1], flush=True)
        pd.DataFrame(res).to_csv(p, index=False)
        if time.time() - start > budget: break
    print("cut", sum(r["same"] for r in res), "/", len(res), "of", len(E))


if __name__ == "__main__":
    if sys.argv[1] == "calc": calc(sys.argv[2], sys.argv[3], *map(float, sys.argv[4:5]))
    elif sys.argv[1] == "cut": cut(sys.argv[2])
