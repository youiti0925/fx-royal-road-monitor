"""実験。観測専用 / READY通知不可 / 売買未使用。手順AN(D50の続き)。記録の列と表だけ。K31・K33・K36・items.py・read.py は変えない。勝ち負けは数えない。
A: step_am の表に k31_h_t05 / k31_h_t10(帯の深い側を 4時間足ATR の 0.05倍・0.1倍まで越えた物は帯の中と同じ扱い)を足す。
B: h ○ の波ごとに、最初に h ○ になった行で、今の値段から 4時間足ATR の2倍以内の K36 の候補の線と型の首を全部書き出す。
python -B step_an_table.py"""
import gzip
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


G = _load("v7stepang", HERE / "code/step_ag_table.py")
S, read, np, pd, END, TAB = G.S, G.read, G.np, G.pd, G.END, G.TAB
I = _load("v7stepanitems", HERE.parent / "v7_items/code/items.py")
CACHE = "/tmp/claude-0/s/297670254253/scratchpad/stepl"
EPS = 1e-9
T05 = (("k31_h_t05", .05), ("k31_h_t10", .10))
NEW = ["k31_beyond_pips", "k31_beyond_atr"] + [k for k, _ in T05]
SRC = (("halfyear", "半年分"), ("2y_extra", "追加2年分"), ("131", "131回(直す前のプログラムが見つけた場面)"))


def table_a():
    counts, changed = [], []
    for name, label in SRC:
        A = G.read_tab(TAB / ("step_am_131.csv" if name == "131" else f"step_am_{name}.csv.gz")); assert A.time_utc.max() < END
        rows = []
        for r in A.itertuples():
            o = {k: "" for k in NEW}; w = None
            if r.k31_side == "向こう側":
                lo, hi = float(r.k31_lo), float(r.k31_hi); up = float(r.k31_leg_to_px) > float(r.k31_leg_from_px)
                now = lo - float(r.k31_dist) / 100 if up else hi + float(r.k31_dist) / 100       # 向こう側なら一番近い端=深い側の端
                w = float(r.k31_dist); assert (now < lo + EPS) if up else (now > hi - EPS)
                o.update(k31_beyond_pips=r.k31_dist, k31_beyond_atr=round(w / float(r.k31_h4_atr_pips), 3))
            for key, v in T05:
                o[key] = G.yn(r.k31_h == "○" or (r.k31_g == "○" and w is not None and w <= v * float(r.k31_h4_atr_pips) + EPS))
            rows.append(o)
        R = pd.concat([A, pd.DataFrame(rows, columns=NEW)], axis=1); assert R[A.columns].equals(A)
        head = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AN: 手順AM の列は全部そのまま。足した列は AI の仮の決め方(記録だけ。勝ち負けは計算していない)。\n"
                "# k31_beyond_pips=帯を深い側へ越えた幅(向こう側の行だけ)。k31_beyond_atr=その 4時間足ATR 比。k31_h_t05/t10=k31_h、または k31_g で越えた幅が ATR の 0.05倍/0.1倍以内。\n")
        text = ("# この131行は「直す前のプログラムが見つけた時刻」。\n" if name == "131" else "") + head + R.to_csv(index=False)
        if name == "131": (TAB / "step_an_131.csv").write_text(text)
        else: (TAB / f"step_an_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
        for item in ("k31_h", "k31_h_t05", "k31_h_t10"):
            q = R[R[item] == "○"]; counts.append(dict(source=label, item=item, rows=len(q), waves=len(q.drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"]))))
        for r in R[(R.k31_h == "×") & (R.k31_h_t10 == "○")].itertuples():
            changed.append(dict(source=label, id=r.id, time_utc=r.time_utc, side=r.side, leg_from_t=r.k31_leg_from_t, leg_to_t=r.k31_leg_to_t,
                                beyond_pips=r.k31_beyond_pips, beyond_atr=r.k31_beyond_atr, t05=r.k31_h_t05, t10=r.k31_h_t10))
    pd.DataFrame(counts).to_csv(TAB / "step_an_counts.csv", index=False); pd.DataFrame(changed).to_csv(TAB / "step_an_changed.csv", index=False)
    print(pd.DataFrame(counts).to_string(index=False)); print(pd.DataFrame(changed).drop(columns=["leg_from_t"]).to_string(index=False))


def stages(d, T, q, sg):
    """read.levels の1本の線 q を、入る向き sg の K36 の段ごとに読み直す。-> dict"""
    tf, L = q["tf"], q["px"]; off = d.off.get(tf, 0); n = d.n_at(tf, T); o, h, l, c = (x[off:n] for x in d.arr[tf]); atr = d.X["atr"][tf][:n - off]; m = len(c)
    a = max(0, m - read.LEVEL_LOOK[tf]); i = int(np.searchsorted(d.end[tf][off:n], np.datetime64(q["bar_t"], "ns"), "left"))
    while str(d.end[tf][off + i])[:16] != q["bar_t"]: i += 1
    got, _ = read.v5.touch_events(o, h, l, c, atr, L, a, m); n5 = d.n_at("M5", T)
    o5, _h5, _l5, c5 = d.arr["M5"]; a5 = d.X["atr"]["M5"]; known = d.n_at("M5", d.end[tf][off + i + read.WING[tf]]) - 1; z_of = {}
    for up in (1, -1):
        a0 = max(known + 1, 1)
        if a0 >= n5 - 1: continue
        op, cl = up * o5, up * c5; thr = up * L + read.BREAK_ATR * a5[a0:n5 - 1]
        hit = np.flatnonzero((cl[a0:n5 - 1] >= thr) & (cl[a0:n5 - 1] > op[a0:n5 - 1]) & (cl[a0 + 1:n5] > cl[a0:n5 - 1]) & (cl[a0 - 1:n5 - 2] < thr))
        for z in hit[::-1]:
            z = a0 + int(z)
            if ((up * (c5[z:z + 2] - o5[z:z + 2])) >= read.STRONG * a5[z:z + 2] - EPS).any(): z_of[up] = z; break
    out = dict(breaks=q["breaks"], brk_t="", stops_before=sum(s == -sg for _, s in got), strong=sg in z_of, returned=False,
               later_opposite=False, back=False, wrong_side=False)
    if sg in z_of:
        z = z_of[sg]; mz = d.n_at(tf, d.end["M5"][z - 1]) - off
        out.update(brk_t=str(d.end["M5"][z])[:16], stops_before=sum(k < mz and s == -sg for k, s in got), returned=read.returned(o, h, l, c, atr, L, sg, mz + 1, m) >= 0,
                   later_opposite=-sg in z_of and z_of[-sg] > z, back=bool((sg * c5[z:n5] < sg * L - read.BROKE_BACK - EPS).any()),
                   wrong_side=bool(sg * (float(c5[n5 - 1]) - L) < -read.BROKE_BACK - EPS))
    ok = out["strong"] and out["stops_before"] >= 2 and out["breaks"] < 3 and not (out["back"] or out["wrong_side"] or out["later_opposite"])
    want = "" if not ok else "成立" if out["returned"] else "候補"
    assert (q["role_state"] if q["role"] == sg else "") == want, (q, out)                      # 本体と同じ読みになる事
    return out


def lines_at(d, T, tf, sg):
    """-> (線の行, x, 今の値段, 4時間足ATR pips)"""
    R = read.read_data(d, T); x = dict(R=R, d=d, tf=tf, sg=sg); near = I.atr_h4(x); now = R["close_px"]; raw = []
    for q in R["levels_raw"]:
        dist = 100 * abs(now - q["px"])
        if dist > 2 * near + EPS: continue
        s = stages(d, T, q, sg); role = q["role"] == sg
        ans = "×" if not role or dist > near + EPS else "○" if q["role_state"] == "成立" else "まだ"
        lack = []
        if not s["strong"]: lack.append("強い抜けが無い")
        if s["stops_before"] < 2: lack.append(f"2回止められていない({s['stops_before']}回)")
        if s["strong"] and not s["returned"]: lack.append("反対の役の反応が無い")
        if s["breaks"] >= 3: lack.append(f"抜けが{s['breaks']}回(3回以上)")
        if s["later_opposite"]: lack.append("後で逆向きに強く抜けた")
        if s["back"]: lack.append("抜けた後に終値で戻した")
        elif s["wrong_side"]: lack.append("今は線の反対側")
        if dist > near + EPS: lack.append(f"遠い(ATR1倍より先)")
        steps = int(s["stops_before"] >= 2) + int(s["strong"]) + int(s["returned"])
        raw.append(dict(kind="K36の線", tf=q["tf"], px=round(q["px"], 3), dist_pips=round(dist, 1), dist_atr=round(dist / near, 2), ans=ans, lack="・".join(lack), steps=steps,
                        stops=s["stops_before"], strong="○" if s["strong"] else "×", returned="○" if s["returned"] else "×", pivot_t=q["bar_t"], brk_t=s["brk_t"]))
    raw.sort(key=lambda r: ({"○": 0, "まだ": 1, "×": 2}[r["ans"]], -r["steps"], len(r["lack"].split("・")), {"H4": 0, "H1": 1, "M15": 2}[r["tf"]], r["dist_pips"]))
    out = []; used = [False] * len(raw)
    for i, q in enumerate(raw):                                                # ±3pips は1本に(段が一番進んだ物を残す)
        if used[i]: continue
        cnt = 1
        for j in range(i + 1, len(raw)):
            if not used[j] and abs(raw[j]["px"] - q["px"]) <= read.Z + EPS: used[j] = True; cnt += 1
        out.append(dict(q, merged_n=cnt))
    out.sort(key=lambda r: -r["px"])
    for k, r in enumerate(out, 1): r["no"] = k
    for r in out:                                                              # 本体は ±3pips のまとめで1本だけ残す。残した線が別の値段なら書く
        if r["ans"] == "×" or any(q["role"] == sg and abs(q["px"] - r["px"]) < 6e-4 for q in R["levels"]): continue
        kept = [q for q in R["levels"] if abs(q["px"] - r["px"]) <= (read.Z + EPS)]
        r["lack"] += "・本体は±3pipsのまとめで" + (f"{kept[0]['px']:.3f}({kept[0]['dist_pips']}pips)を残し" if kept else "別の線を残し") + "この線は見ていない"
    necks = []
    pad = {k: (np.concatenate([np.full(d.off.get(k, 0), np.nan), v]) if d.off.get(k, 0) else v) for k, v in d.X["atr"].items()}   # read.necks は前の足の分をずらさずに ATR を引くので、H4・H1 は前を埋めた写しを渡す
    d2 = read.D(d.arr, d.end, pad); d2.memo, d2.off = d.memo, d.off
    for ntf in ("H4", "H1", "M15", "M5"):
        N = read.necks(d2, T, ntf)
        for key, nsg, word in (("tops", -1, "山(売りの型)"), ("bottoms", 1, "底(買いの型)")):
            q = N[key]
            if q["name"] == "なし": continue
            dist = 100 * abs(now - q["neck_px"])
            if dist > 2 * near + EPS: continue
            done = q["kind"] == "成立"; used_by = ntf == tf and nsg == sg
            lack = [] if done else ["首を実体で抜けていない"]
            if q.get("broke"): lack.append("抜けた後に山か底を越えた")
            if nsg != sg: lack.append("逆向きの型")
            if ntf not in ("M15", "M5"): lack.append("K33はこの足を見ていない")
            elif ntf != tf: lack.append("この場面の足ではない")
            if dist > near + EPS: lack.append("ATR1倍より先(K33は距離を見ない)")
            ans = "○" if used_by and done and not q.get("broke") else "×"
            necks.append(dict(kind=f"首:{q['name']}", tf=ntf, px=round(q["neck_px"], 3), dist_pips=round(dist, 1), dist_atr=round(dist / near, 2), ans=ans, lack="・".join(lack),
                              pivot_t=q["b_t"], brk_t=q.get("brk_t", "")))
    for k, r in enumerate(necks, 1): r["no"] = f"首{k}"
    return out + necks, x, now, near


def first_rows():
    """h ○ の行がある波ごとに、最初に h ○ になった行。"""
    got = []
    for name, label in SRC[:2]:
        R = G.read_tab(TAB / f"step_an_{name}.csv.gz"); W = G.source(name).set_index("id")
        q = R[R.k31_h == "○"].sort_values(["time_utc", "side", "id"], kind="stable").drop_duplicates(["k31_leg_from_t", "k31_leg_to_t"])
        got += [(label, r, W.loc[r.id]) for r in q.itertuples()]
    return got


if __name__ == "__main__":
    table_a()
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
    rows, summary = [], []
    for label, r, w in first_rows():
        T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1
        L, x, now, near = lines_at(d, T, r.tf, sg)
        k36, k33 = I.k36(x)[0], I.k33(x)[0]; assert (k36, k33) == (w.K36, w.K33), (r.id, k36, w.K36, k33, w.K33)
        base = dict(source=label, id=r.id, time_utc=r.time_utc, side=r.side, tf_scene=r.tf, leg_from_t=r.k31_leg_from_t, leg_to_t=r.k31_leg_to_t, now=round(now, 3), h4_atr_pips=round(near, 1), K36_now=k36, K33_now=k33)
        rows += [dict(base, **q) for q in L] or [dict(base, kind="候補の線なし", lack="今の値段から4時間足ATR2倍以内に線も首も無い")]
        lv = [q for q in L if q["kind"] == "K36の線"]
        summary.append(dict(source=label, id=r.id, side=r.side, atr=round(near, 1), K36=k36, K33=k33, lines=len(lv), ok=sum(q["ans"] == "○" for q in lv), wait=sum(q["ans"] == "まだ" for q in lv),
                            within1=sum(q["dist_atr"] <= 1 for q in lv), no_strong=sum(q["strong"] == "×" for q in lv), stops_lt2=sum(q["stops"] < 2 for q in lv),
                            two_of_two=sum(q["strong"] == "○" and q["stops"] >= 2 for q in lv), necks=len(L) - len(lv)))
    cols = "source id time_utc side tf_scene leg_from_t leg_to_t now h4_atr_pips K36_now K33_now no kind tf px dist_pips dist_atr ans lack stops strong returned merged_n pivot_t brk_t".split()
    pd.DataFrame(rows).reindex(columns=cols).to_csv(TAB / "step_an_lines.csv", index=False)
    print(pd.DataFrame(summary).to_string(index=False))
