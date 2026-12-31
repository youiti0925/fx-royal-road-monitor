"""実験。観測専用 / READY通知不可 / 売買未使用。
3 段階目の B: scenes.py の探し方で日ごとの表を作り、まとめる列を足す。行は消さない。止める条件は無い(M626・M627: 案は列にして並べる)。
入る値段・損切り・利確は無い。勝ち負けは計算しない。after_ の列だけが後の足で埋まる。
python -B build.py days DIR 2022-09-01 2023-02-28 [何本目 本数] [--max 日数]   日ごとの表 ../tables/days/(出来た日は飛ばす)
python -B build.py five DIR                                                   5日の表を書き直し、前の表(git HEAD)と比べる
python -B build.py half DIR 2022-09-01 2023-02-28                                  半年の表と数"""
import hashlib
import importlib.util
import inspect
import io
import subprocess
import sys
import time
import traceback
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7scenes", HERE / "code/scenes.py")
S = importlib.util.module_from_spec(_sp); sys.modules["v7scenes"] = S; _sp.loader.exec_module(S)
read, np, pd = S.read, S.np, S.pd
DAYDIR = HERE / "tables/days"
GROUP_MIN, GROUP_PIPS = 60, (10, 5, 20)             # group_px(10pips)と別の幅の列(AI の仮定)
FAN_BARS, FAN_SLOPE_PIPS = 10, 5.0                  # 扇: 両端が10本以内、20本分の傾きの差が5pips以内(AI の仮定)
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。新しい読みで探した場面。止める条件は無い。入る値段・損切り・利確は無い。"
        "勝ち負けは計算していない。after_ の列は後の足で埋まる。group_px・fan・any_fresh・min_nth・has_type123 はまとめ・記録の列。\n")
AFTER = ("after_confirm_t", "after_touch_t", "after_back_t", "after_outcome", "after_bars", "after_outcome_m15", "after_back_t_m15")
LINE_COLS = ["time_utc", "time_jst", "side", "type", "kind", "tf", "name", "key", "a_t", "a_px", "b_t", "b_px", "close", "line_px", "nth", "stops", "breaks",
             "expired", "role", "view_h4", "flow_h4_held", "flow_h4_m166", "K06_fall_pips", "K06_fall_atr", "K06_rise_pips", "K06_rise_atr", "K06_state", "K06_buy_only", *AFTER]
CAND_COLS = ["time_utc", "time_jst", "side", "rule", "tf", "name", "a_t", "b_t", "line_px", "view_h4", "flow_h4_held", "flow_h4_m166"]


def item_row(c, e):
    """場面の線1本 -> 表の1行。抜け(種類1〜4)は後を追う。水平は場面の足を M5 と M15 の両方で追って列に並べる。"""
    a = {}
    if e["type"] != 5:
        a = S.follow(c, e)
        if e["type"] == 4:
            b = S.follow(c, e, "M15"); a.update(after_outcome_m15=b["after_outcome"], after_back_t_m15=b["after_back_t"])
    o = dict(time_utc=e["T"], time_jst=S.jst(e["T"]), side=S.SIDE[e["sg"]], type=e["type"], kind=S.TYPES[e["type"]], tf=e["tf"], name=e["name"], key=repr(e["key"]),
             a_t=e["a_t"], a_px=round(e["a_px"], 3), b_t=e["b_t"], b_px=round(e["b_px"], 3), close=round(e["close"], 3), line_px=round(e["line_px"], 3), nth=e["no"],
             stops=e.get("stops", ""), breaks=e.get("breaks", ""), expired=e.get("expired", ""), role=e.get("role", ""),
             view_h4=e["view_h4"], flow_h4_held=e["flow_h4_held"], flow_h4_m166=e["flow_h4_m166"], **{k: e[k] for k in e if k.startswith("K06")}, **a)
    return o


def cand_row(e):
    return dict(time_utc=e["T"], time_jst=S.jst(e["T"]), side=S.SIDE[e["sg"]], rule=f"斜めの返し {e['rule']}" if e["rule"] in ("A", "B") else e["rule"], tf=e["tf"], name=e["name"],
                a_t=e["a_t"], b_t=e["b_t"], line_px=round(e["line_px"], 3), view_h4=e["view_h4"], flow_h4_held=e["flow_h4_held"], flow_h4_m166=e["flow_h4_m166"])


def stamp():
    return hashlib.sha256((S.stamp(S.Track, S.follow, S.at_line) + inspect.getsource(item_row) + inspect.getsource(cand_row)).encode()).hexdigest()[:16]


def save(path, mark, T):
    tmp = path.with_suffix(".tmp"); tmp.write_text(mark); T.to_csv(tmp, mode="a", index=False); tmp.replace(path)


def done(day):
    mark = f"# stamp={stamp()}\n"
    return all(p.exists() and p.open().readline() == mark for p in (DAYDIR / f"{day}_lines.csv", DAYDIR / f"{day}_cand.csv"))


def one_day(c, d, day):
    lines, cand = [], []
    for i in S.day_bars(d, day):
        main, other = S.bar(c, d, i)
        lines += [item_row(c, e) for e in main]; cand += [cand_row(e) for e in other]
    mark = f"# stamp={stamp()}\n"; DAYDIR.mkdir(parents=True, exist_ok=True)
    save(DAYDIR / f"{day}_cand.csv", mark, pd.DataFrame(cand, columns=CAND_COLS)); save(DAYDIR / f"{day}_lines.csv", mark, pd.DataFrame(lines, columns=LINE_COLS))
    return len(S.day_bars(d, day)), len(lines)


def days(folder, a, z, part=0, parts=1, most=999):
    todo = [str(x)[:10] for x in pd.date_range(a, z)][part::parts]
    todo = [x for x in todo if not done(x)]
    if not todo: print("残り 0 日", flush=True); return
    _, c = S.load(folder); d = read.prep(c)
    for day in todo[:most]:
        t = time.time()
        try:
            bars, n = one_day(c, d, day); print(day, "足", bars, "線", n, f"{time.time() - t:.0f}秒", flush=True)
        except Exception:
            (DAYDIR / f"{day}.err").write_text(traceback.format_exc()); print(day, "止まった", flush=True)
    print("残り", len([x for x in todo if not done(x) and not (DAYDIR / f"{x}.err").exists()]), "日", flush=True)


def read_csv(src):
    return pd.read_csv(src, comment="#", keep_default_na=False, dtype=str)


def gather(days_, kind):
    got = [read_csv(DAYDIR / f"{x}_{kind}.csv") for x in days_]
    T = pd.concat(got, ignore_index=True)
    if "after_bars" in T: T["after_bars"] = T.after_bars.str.replace(r"\.0$", "", regex=True)     # 空欄のある列は小数で書かれるので戻す
    return T


def jst_day(t):
    return str(np.datetime64(str(t).replace(" ", "T"), "m") - np.timedelta64(1, "m"))[:10]       # 24:00 はその日


# ---------------- まとめ ----------------
def assemble(L, d, digits):
    """線ごとの表(日ごとの表をつないだ物)-> (場面の行, 線ごとの表)。まとめの列は、その行より前の行だけで決まる(after_ を除く)。"""
    L = L.assign(_sg=L.side.map({"買い": -1, "売り": 1})).sort_values(["time_utc", "_sg", "type", "tf", "key"], kind="stable").drop(columns="_sg").reset_index(drop=True)
    ids = {}
    for k in L.key: ids.setdefault(k, f"L{len(ids) + 1:03d}")
    L.insert(7, "line_id", L.key.map(ids))
    L["fan"], L["fan_share"] = fans(L, d)
    scenes, sid = [], []
    for (t, side), g in L.groupby(["time_utc", "side"], sort=False):
        j = lambda col: " / ".join(str(v) for v in g[col])
        u = lambda col: "+".join(dict.fromkeys(str(v) for v in g[col]))
        first = g.iloc[0]
        o = dict(id=f"S{len(scenes) + 1:0{digits}d}", time_utc=t, time_jst=first.time_jst, side=side, types=u("type"), kinds=u("kind"), tf=u("tf"), n_lines=len(g), names=j("name"), line_ids=j("line_id"),
                 line_ends=" / ".join(f"{r.line_id} {r.a_t} {float(r.a_px):.3f} → {r.b_t} {float(r.b_px):.3f}" for r in g.itertuples()), close=first.close, line_px=j("line_px"), nth=j("nth"),
                 view_h4=first.view_h4, **{k: first[k] for k in g.columns if k.startswith("K06")})
        o.update({k: j(k) for k in AFTER})
        # まとめ・記録の列
        brk = g[g.type != "5"]; back = [x for r in brk.itertuples() if r.after_outcome == "戻って返した" for x in [r.after_back_t]]
        o.update(any_fresh=S.I.yn(((g.type.isin(["1", "2", "3"])) | (g.expired == "0")).any()), any_fresh_level=S.I.yn((g.expired == "0").any()),
                 min_nth=int(g.nth.astype(int).min()), has_type123=S.I.yn(g.type.isin(["1", "2", "3"]).any()),
                 fan="+".join(dict.fromkeys(x for x in g.fan if x)), fan_share="+".join(dict.fromkeys(x for x in g.fan_share if x)),
                 after_flip="" if not len(brk) else S.I.yn(bool(back)), after_flip_t=min(back) if back else "")
        scenes.append(o); sid += [o["id"]] * len(g)
    T = pd.DataFrame(scenes)
    for pips in GROUP_PIPS:
        name = "group_px" if pips == GROUP_PIPS[0] else f"group_px{pips}"
        T[name], T[name + "_no"] = groups(T, pips)
    L.insert(0, "id", sid)
    return T, L.drop(columns="key")


def groups(T, pips):
    """同じ向きで、組の最初の場面から60分以内・終値の差が pips 以内なら同じ組(組の最初と比べる。つなぎ足しはしない)。-> (組の番号, 組の中の順)"""
    open_, out, order, n = {}, [], [], 0
    for r in T.itertuples():
        t = np.datetime64(r.time_utc, "m"); close = float(r.close)
        live = [g for g in open_.get(r.side, []) if t - g[0] <= np.timedelta64(GROUP_MIN, "m")]
        near = [g for g in live if abs(close - g[1]) * 100 <= pips + 1e-6]
        if near:
            g = min(near, key=lambda g: abs(close - g[1])); g[3] += 1
        else:
            n += 1; g = [t, close, n, 1]; live.append(g)
        open_[r.side] = live; out.append(f"G{g[2]:05d}"); order.append(g[3])
    return out, order


def fans(L, d):
    """斜めの線(種類1)だけ。fan = 同じ足・同じ上下で両端と傾きが近い(扇の最初の線と比べる)。fan_share = 片方の端の足が同じ。"""
    seen, near, share, got = {}, {}, {}, {}
    fan, fs = [], []
    for r in L.itertuples():
        if r.type != "1": fan.append(""); fs.append(""); continue
        if r.line_id not in got:
            end = d.end[r.tf]; a, b = (int(np.searchsorted(end, np.datetime64(t, "ns"), "left")) for t in (r.a_t, r.b_t))
            slope = (float(r.b_px) - float(r.a_px)) / (b - a); up = "上の線" in r.name or r.side == "買い"
            K = (r.tf, up)
            f = next((n for x, y, s, n in near.setdefault(K, []) if abs(a - x) <= FAN_BARS and abs(b - y) <= FAN_BARS and abs(slope - s) * 20 * 100 <= FAN_SLOPE_PIPS), None)
            if f is None: f = f"F{sum(map(len, near.values())) + 1:03d}"; near[K].append((a, b, slope, f))
            h = next((n for ends, n in share.setdefault(K, []) if a in ends or b in ends), None)
            if h is None: h = f"H{sum(map(len, share.values())) + 1:03d}"; share[K].append((set(), h))
            next(ends for ends, n in share[K] if n == h).update((a, b))
            got[r.line_id] = (f, h)
        fan.append(got[r.line_id][0]); fs.append(got[r.line_id][1])
    return fan, fs


def write(name, T):
    (HERE / "tables" / name).write_text(HEAD); T.to_csv(HERE / "tables" / name, mode="a", index=False)


def grouped(T, label):
    """組の数(組は最初の場面の日に数える)。組の中に当てはまる行が1つでもあれば数える。"""
    day = T.time_jst.map(jst_day); first = day.groupby(T.group_px).first()
    out = {}
    for name, mask in (("全部", T.time_utc != ""), ("any_fresh", T.any_fresh == "○"), ("any_fresh_level", T.any_fresh_level == "○"), ("has_type123", T.has_type123 == "○"), ("flip", T.after_flip == "○")):
        g = T.group_px[mask].unique(); out[name] = first[g].value_counts().sort_index()
    R = pd.DataFrame(out).fillna(0).astype(int)
    print(label, "組の数"); print(R.to_string() if len(R) <= 10 else R.groupby(R.index.str[:7]).sum().to_string())
    print("組の合計", R.sum().to_dict(), "日数", len(R), "1日あたり", (R.sum() / len(R)).round(1).to_dict())
    print("行の合計", dict(全部=len(T), any_fresh=int((T.any_fresh == "○").sum()), any_fresh_level=int((T.any_fresh_level == "○").sum()), has_type123=int((T.has_type123 == "○").sum()), flip=int((T.after_flip == "○").sum())))
    for pips in GROUP_PIPS[1:]: print(f"組の幅 {pips}pips の組の数", T[f"group_px{pips}"].nunique(), "(10pips は", T.group_px.nunique(), ")")


def build(folder, days_, suffix, digits):
    _, c = S.load(folder); d = read.prep(c)
    sc, L = assemble(gather(days_, "lines"), d, digits)
    write(f"scenes_{suffix}.csv", sc); write(f"scene_lines_{suffix}.csv", L); write(f"candidates_{suffix}.csv", gather(days_, "cand"))
    return sc, L


def five(folder):
    sc, L = build(folder, S.DAYS, "5days", 3)
    for name, new in (("scenes_5days.csv", sc), ("scene_lines_5days.csv", L), ("candidates_5days.csv", gather(S.DAYS, "cand"))):
        old = read_csv(io.StringIO(subprocess.run(["git", "-C", str(HERE), "show", f"HEAD:research_pdca/v7_scenes/tables/{name}"], capture_output=True, text=True, check=True).stdout))
        now = read_csv(HERE / "tables" / name)
        if len(old) != len(now): print(name, "行数が違う", len(old), len(now)); continue
        bad = {k: int((old[k] != now[k]).sum()) for k in old.columns if k not in now.columns or (old[k] != now[k]).any()}
        print(name, "行", len(now), "前の列", len(old.columns), "違う列", bad, "足した列", [k for k in now.columns if k not in old.columns])
    grouped(sc, "5日")
    print("扇", L[L.type == "1"].fan.nunique(), "片端が同じ組", L[L.type == "1"].fan_share.nunique(), "斜めの線", L[L.type == "1"].line_id.nunique())


def half(folder, a, z):
    all_ = [str(x)[:10] for x in pd.date_range(a, z)]
    bad = [x for x in all_ if not done(x)]
    print("止まった日・まだの日", bad)
    sc, L = build(folder, [x for x in all_ if x not in bad], "halfyear", 5)
    m = L.time_jst.map(lambda t: jst_day(t)[:7])
    print("場面の行", len(sc), "線ごと", len(L))
    print("月×種類(線ごと)"); print(pd.crosstab(m, L.type, margins=True).to_string())
    print("月ごとの行", sc.time_jst.map(lambda t: jst_day(t)[:7]).value_counts().sort_index().to_dict())
    day = sc.time_jst.map(jst_day); wd = day[pd.to_datetime(day).dt.dayofweek < 5]
    print("場面のある日", day.nunique(), "うち平日", wd.nunique(), "平日の1日あたりの行", round(len(wd) / wd.nunique(), 1), "線", round(len(L) / day.nunique(), 1))
    grouped(sc, "半年")
    print("flip の行", int((sc.after_flip == "○").sum()), "決着(線ごと、抜け)", L[L.type != "5"].after_outcome.value_counts().to_dict())


if __name__ == "__main__":
    a = sys.argv[1:]; mode = a.pop(0)
    most = int(a[a.index("--max") + 1]) if "--max" in a else 999
    if "--max" in a: del a[a.index("--max"):a.index("--max") + 2]
    if mode == "days": days(a[0], a[1], a[2], *map(int, a[3:5]), most=most)
    elif mode == "five": five(a[0])
    else: half(a[0], a[1], a[2])
