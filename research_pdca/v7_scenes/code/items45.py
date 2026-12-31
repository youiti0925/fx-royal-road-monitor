"""実験。観測専用 / READY通知不可 / 売買未使用。「戻って返した」の時刻に45項目の○×を付ける(記録だけ。行は消さない・止めない)。
勝ち負け・入る値段・損切り・利確は作らない。項目のコードは直さず呼ぶ。場面の線だけは、行の線を外から渡す(読みの斜めの線にある物だけ)。
python -B items45.py run DIR 5days [秒]  /  python -B items45.py report DIR 5days   (DIR は scenes.py と同じ)"""
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("v7build", HERE / "code/build.py")
S, read, np, pd = B.S, B.read, B.np, B.pd
C = _load("v7checks_ro", RP / "v7_checks/code/checks.py")
I = C.I                                                      # v7_items の items.py(checks が読み込んだ物と同じ)
ST = _load("v7stops_ro", RP / "v7_stops/code/stops.py")
G = _load("v7guard_ro", RP / "v7_guard/code/d05_06.py")
OK, NG, WAIT, UNK, NA, CANNOT = "○", "×", "まだ", "分からない", "対象外", "付けられない"
NAMES = dict(pd.read_csv(HERE / "items45.csv").values)
OWNER = "K08 K03 K05 K06 K56 K30".split()
ORDER = OWNER + [k for k in NAMES if k not in OWNER]
NEED_LINE = "K17 K18 K20 K22 K24 K27 K28 K40 K41 K43".split()
FIXED = dict(K10=(WAIT, "入る値段が無い(壁までの幅は入る値段から測る)"), K52=(WAIT, "入る値段・損切り・利確が無い"), K53=(WAIT, "損切りが無い"),
             K54=(WAIT, "損切りが無い"), K56=(WAIT, "入る値段・損切り・利確が無い"), K57=(WAIT, "利確が無い"), K59=(WAIT, "結果を見ていない"),
             K39=(CANNOT, "前のアプリと並べるコード(d07)は決まった12場面の比べで、時刻ごとの答えを出す関数が無い"),
             K44=(CANNOT, "今のコード(k44_rule)は131の場面の作り方の道だけを調べる。新しい場面の作り方の道は調べない"))
CUR = [(None, "")]
I.scene_line = lambda x: CUR[0]                              # ファイルは直さない。場面の線を外から渡すだけ
_DATA = {}


def data():
    if not _DATA:
        r, w, e, iv, _b = G.load()
        _DATA.update(daily=C.load_daily(), events=ST.events(), r=r, w=w, e=e, iv=iv)
    return _DATA


def targets(suffix):
    """「戻って返した」の行を、同じ時刻・同じ向きで1行に。"""
    L = B.read_csv(HERE / f"tables/scene_lines_{suffix}.csv"); q = L[L.after_outcome == "戻って返した"]
    return [(t, side, g) for (t, side), g in q.groupby(["after_back_t", "side"], sort=True)]


def slant_entry(R, g, sg):
    """行の線のうち、読みの斜めの線(今の時刻)にある物。-> (行, その線) か (None, None)"""
    for r in g[g.type == "1"].sort_values("line_id").itertuples():
        for e in R["slant"].get(r.tf, {}).get(I.side_of(sg), []):
            if (e["a_t"], e["b_t"]) == (r.a_t, r.b_t): return r, e
    return None, None


def one(d, t, side, g):
    D = data(); T = np.datetime64(t, "ns"); sg = 1 if side == "買い" else -1; R = read.read_data(d, T)
    rep, e = slant_entry(R, g, sg)
    if rep is None:                                                   # 斜めの線が無い: 首、次に水平の線を代表にする
        order = g.assign(k=g.type.map({"2": 0, "3": 0, "4": 1, "5": 1, "1": 2})).sort_values(["k", "line_id"])
        rep = next(order.itertuples())
    tf = rep.tf if rep.tf in ("M15", "M5") else "M15"                  # 読みの型・斜めの線は15分と5分だけ(AI の仮定)
    x = dict(R=R, d=d, tf=tf, sg=sg)
    CUR[0] = (None, "") if e is None else (I.fix_back(x, e), I.line_word(x, e))
    why_line = "" if e is not None else ("読みの今の斜めの線に、行の線が無い(引き直されたか消えた)" if (g.type == "1").any()
                                        else "行の線が水平の線・首の線。場面の線を使う関数は読みの斜めの線の形しか受け取れない")
    A = {}
    for k, f in {**I.FUNCS, **I.FUNCS2}.items():
        A[k] = (CANNOT, why_line) if e is None and k in NEED_LINE else f(x)
    facts = C.facts(d, str(t).replace("T", " "), sg, tf, D["daily"])
    other = {}
    for k in ("K08", "K15", "K17", "K31", "K31_A", "K33", "K36", "K40", "K42", "K43"):
        a, why = I.k31_a(x) if k == "K31_A" else A[k]
        if a != CANNOT: other[k], other[f"{k}_why"] = a, why
    other["pattern_break"] = I._pattern_break(x)[0]
    o = C.assemble(facts, other)
    missing = [k for k in ("K17", "K40", "K43") if k not in other] + ["K53"]
    for k in ("K01", "K09", "K45", "K47", "K48", "K49", "K50"):
        A[k] = (o[k], o[f"{k}_why"] + (f" 〔渡せていない項目: {'、'.join(missing)}〕" if k in ("K47", "K48", "K49", "K50") else ""))
    A["K03"] = ST.k03(dict(R=R, events=D["events"]))
    p = pd.Timestamp(T); got = G.d05(p, D["r"], D["e"]); A["K02"] = (got["k02"], got["k02_why"])
    got = G.d06(p, side, float(R["close_px"]), D["w"], D["iv"]); A["K05"] = (got["k05"], got["k05_why"])
    s = g.K06_state.iat[0]; blocked = (s == "急落" and sg > 0) or (s == "急騰" and sg < 0)
    A["K06"] = (NG if blocked else OK, f"表の値 K06_state={s}(抜けの時刻の物)。急落の買い・急騰の売りが×")
    A.update(FIXED)
    st = "" if e is None else CUR[0][0]["state"]
    return dict(time_utc=t, time_jst=str(np.datetime64(t, "m") + np.timedelta64(9, "h")).replace("T", " "), side=side, tf=tf,
                rep_line_id=rep.line_id, rep_type=rep.type, line_ids=" ".join(sorted(set(g.line_id))), line_kinds="+".join(sorted(set(g.type))),
                scene_ids=" ".join(sorted(set(g.id))), line_given="○" if e is not None else "×", line_read_state=st,
                A={k: A[k] for k in ORDER}, K06_buy_only=g.K06_buy_only.iat[0])


def flat(rows):
    out = []
    for n, r in enumerate(rows, 1):
        o = dict(id=f"R{n:04d}", **{k: v for k, v in r.items() if k not in ("A", "K06_buy_only")})
        for k in OWNER:
            o[k] = r["A"][k][0]
            if k == "K06": o["K06_buy_only"] = r["K06_buy_only"]
        o.update({k: r["A"][k][0] for k in ORDER if k not in OWNER}); o.update({f"{k}_why": r["A"][k][1] for k in ORDER})
        out.append(o)
    return pd.DataFrame(out)


HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。「戻って返した」の時刻の45項目(記録だけ。止める条件は無い)。勝ち負けは計算していない。"
        "入る値段・損切り・利確は無い。付けられない=今のコードでは新しい場面に付けられない。\n")


def keep(folder, suffix):
    p = Path(folder) / f"items45_{suffix}.pkl"
    return p, pickle.loads(p.read_bytes()) if p.exists() else {}


def run(folder, suffix, budget):
    p, K = keep(folder, suffix); Q = targets(suffix); start = time.time()
    _, c = S.load(folder); d = read.prep(c)
    for t, side, g in Q:
        if (t, side) in K: continue
        if time.time() - start > budget: break
        K[(t, side)] = one(d, t, side, g)
    p.write_bytes(pickle.dumps(K)); print(len(K), "/", len(Q), flush=True)


def report(folder, suffix):
    _, K = keep(folder, suffix); Q = targets(suffix)
    if len(K) != len(Q): raise SystemExit("途中。先に run")
    T = flat([K[(t, side)] for t, side, _ in Q])
    for name, table in ((f"items45_{suffix}.csv", T),):
        out = HERE / "tables" / name; out.write_text(HEAD); table.to_csv(out, mode="a", index=False)
    rows = []
    for k in ORDER + ["K06_buy_only"]:
        n = {a: int((T[k] == a).sum()) for a in (OK, NG, WAIT, UNK, NA, CANNOT)}
        got = T[k][T[k] != CANNOT]
        mark = "置いただけ(材料が無い)" if k in FIXED else "全部同じ" if len(got) and got.nunique() == 1 else ""
        rows.append(dict(item=k, name=NAMES.get(k, "K06 の買いだけ止める案"), **n, mark=mark))
    out = HERE / "tables" / f"items45_{suffix}_summary.csv"; out.write_text(HEAD); pd.DataFrame(rows).to_csv(out, mode="a", index=False)
    print(pd.DataFrame(rows).drop(columns="name").to_string(index=False))
    print("行", len(T), "線を渡せた", int((T.line_given == "○").sum()), "代表の線の種類", T.rep_type.value_counts().to_dict())
    print("渡せた行の読みの状態", T[T.line_given == "○"].line_read_state.value_counts().to_dict())
    print("渡せなかった理由(K17)", T[T.line_given == "×"].K17_why.value_counts().to_dict())


if __name__ == "__main__":
    cmd, folder, suffix = sys.argv[1:4]
    if cmd == "run": run(folder, suffix, float(sys.argv[4]) if len(sys.argv) > 4 else 50.0)
    else: report(folder, suffix)
