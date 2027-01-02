"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB7: K33_fb2 と同じ読みを向きだけ逆にした「逆向きの型の抜け」。step_fb2_cols は変えない。勝ち負けは読まない。
首の型 = items._neck_answer → step_dt_k33.one(K28)→ 首がはっきり(step_cc_neck.neck_cols。線の場面だけ)。三つの山・底 = step_dn3_build.triple。
三角・ウェッジ・旗の線 = step_fb_a.one(線の場面)、step_db_tri の線を read.state_of(三角の行)。線が交わった後の抜けは数えない(旗は別)。
向き s をそのまま渡すと今の K33 の読み(確かめ)、-s を渡すと逆向き。
python -B step_fb7.py run(途中から続き) | table | cut | pics"""
import gzip
import pickle
import sys
import time
import step_fb_common as C
import step_fb_a as A
import step_fb2 as F
np, pd, read = C.np, C.pd, C.read
OK, NG, WAIT, CLEAR, CAND = C.OK, C.NG, C.WAIT, C.CLEAR, C.CAND
WD = C.WORK.parent / "fb7"
sys.path.insert(0, str(C.HERE.parent / "v7_reading" / "code"))
IT = C.load("fb7it", "../../v7_items/code/items.py")
DT = C.load("fb7dt", "step_dt_k33.py")
D3 = C.load("fb7d3", "step_dn3_build.py")
CC = C.load("fb7cc", "step_cc_neck.py")
TRI = {}


def context():
    d, _ = C.DN.load(); M = C.main_rows(); TF = C.tfs()
    K = C.tab("step_dn3_k33").set_index("id")
    if not TRI: TRI["v"] = F.tri_lines()
    return d, M, TF, K.足.to_dict()


def neck(d, r, s, tf):
    """首の型を向き s で。-> dict(ans, name, brk, note)"""
    T, _ = C.when(r); q = read.necks(d, T, tf)
    why = IT._neck_answer(dict(R=dict(neck={tf: q}), tf=tf, sg=s))[1]
    o = DT.one(d, r["id"], "e2" if r["形"] == "e2" else "c", T, why, [])
    ans, name, note = o["K33_k28"], o["型"], o["状態"]
    if r["形"] == "e2" and DT.OWN.match(why) and "(成立)" in why.split(" 首")[0]:    # 首がはっきりは抜けた首(成立)にだけ当てる(step_ck_reasons の K33 の文は候補では空)
        full = q["bottoms" if s > 0 else "tops"]["name"]
        n = CC.neck_cols(d, T, tf, full)
        if not (n["neck_is_extreme"] == OK and n["neck_head_out"] != NG):
            ans, note = NG, "首がはっきりしない(一番外でない・頭が出ていない)"
    return dict(ans=ans, name=name, brk=o["抜けた足_外へ出た"] if ans != NG else "", note=note)


def tri3(d, r, s, tf):
    T, _ = C.when(r); t = D3.triple(d, T, tf, s); brk = ""
    if t["K33_tri3"] != NG:
        te = D3.CG.triple(d, T, tf, -s)
        brk = DT.judge(d, T, tf, dict(neck_px=te["neck_px"], b_t=te["pts_t"][2]), s < 0, tf)["brk_t"]
    return dict(ans=t["K33_tri3"], name=t["tri_name"], brk=brk, note=t["tri_状態"])


def line(d, r, s, tf):
    """三角・ウェッジ・旗の線(向き s の側)の、入る時刻の状態。"""
    T, _ = C.when(r); o = dict(ans=NG, name="", brk="", note="型の線が無い", after=False)
    if r["形"] == "e2":
        p = A.one(d, dict(r, 向き="買い" if s > 0 else "売り"), tf if tf in ("M15", "M5") else "M15")
        if not p["state"]: return o
        name, st, brk, tf2 = p["pat"], p["state"], p["brk_t"], p["tf"]
        up, dn = (p["ln"], p["other_ln"]) if s > 0 else (p["other_ln"], p["ln"])
    else:
        D, bl, cf = TRI["v"]; i = r["id"]; y = bl.loc[i[:-3] if r["形"] == "c_cf" else i]; tf2 = y.tf; name = y["name"]
        up, dn = D.line(d, y, "upper"), D.line(d, y, "lower")
        ln = up if s > 0 else dn
        e = read.state_of(d, T, tf2, ln, s, int(ln[2]) + read.WING[tf2] + 1)
        st, brk = e["state"], e["brk_t"]
    o.update(name=name, note=st)
    if st in CLEAR + CAND and brk:
        o["after"] = "フラッグ" not in name and F.crossed(d, tf2, up, dn, F.ix(d, "M5", brk))
        o["brk"] = brk
        if o["after"]: o["note"] = "2本が交わった後の抜け(数えない)"
        else: o["ans"] = OK if st in CLEAR else WAIT
    return o


def read_side(d, r, s, tf, tf3):
    """-> dict(ans, 首, 三つ, 線)"""
    q = dict(三つ=tri3(d, r, s, tf3), 線=line(d, r, s, tf))
    if r["形"] != "c_cf": q["首"] = neck(d, r, s, tf)
    a = [v["ans"] for v in q.values()]
    q["ans"] = OK if OK in a else WAIT if WAIT in a else NG
    return q


def run(budget=45):
    t0 = time.time(); d, M, TF, T3 = context(); p = WD / "run.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for r in M.to_dict("records"):
        i = r["id"]
        if i in done: continue
        s = 1 if r["向き"] == "買い" else -1; tf3 = T3.get(i, TF[i])
        done[i] = dict(rev=read_side(d, r, -s, TF[i], tf3), fwd=read_side(d, r, s, TF[i], tf3))
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done))
    print(len(done), "/", len(M), f"{time.time() - t0:.0f}秒")


WORD = dict(首="首の型", 三つ="三つの山・底", 線="三角・くさび・旗の線")


def row(i, q):
    ans = q["ans"]; src = [k for k in ("線", "首", "三つ") if k in q and q[k]["ans"] == ans and ans != NG]
    why = "・".join(f"{WORD[k]}={q[k]['ans']}({q[k]['note']})" for k in ("首", "三つ", "線") if k in q)
    return dict(id=i, K33_逆向きの型の抜け=ans, K33_逆向きの型の理由=why, 型の名前=" / ".join(dict.fromkeys(q[k]["name"] for k in src if q[k]["name"])),
                抜けた足の時刻=next((q[k]["brk"] for k in src if q[k]["brk"]), ""))


def old_split(r, q, k):
    """前の逆の型(step_ck_facts)との違いの理由。"""
    new = q["ans"]
    if k == OK and new != OK:
        if "首" not in q: return "三角の確かめ後は首の型を読まない"
        n = q["首"]
        if "はっきりしない" in n["note"]: return "逆の首の型はあるが首がはっきりしない"
        if new == WAIT: return "型はあるがまだ抜けていない・抜け確かめ前(前は型があるだけで○)"
        return "前は型の有無・抜け失敗の語で○、今は生きている抜けが無い"
    if k != OK and new == OK:
        if q["線"]["ans"] == OK: return "三角・くさび・旗の逆の線の抜け(前は数えない)"
        if q.get("首", {}).get("ans") == OK: return "入る向きの型もあって前は逆を見なかった"
        return "三つの山・底の逆(前は数えない)"
    return ""


def table():
    d, M, TF, _ = context(); done = pickle.loads((WD / "run.pkl").read_bytes()); assert len(done) == len(M) == 2892
    Y = pd.DataFrame([row(i, done[i]["rev"]) for i in M.id])
    head = "# 実験。観測専用 / 売買未使用。手順FB7(code/step_fb7.py)。K33_fb2 の読みを向きだけ逆にした物。○=生きている抜け まだ=型はあるが確かめ前 ×=無い。勝ち負けは無い。\n"
    (C.TAB / "step_fb7_gyaku.csv.gz").write_bytes(gzip.compress((head + Y.to_csv(index=False)).encode(), mtime=0))
    X = C.tab("step_fb2_cols").set_index("id"); G = M.set_index("id"); main = G["組_合わせ"] == "主"
    print("逆向き 全部", Y.K33_逆向きの型の抜け.value_counts().to_dict(), "主", Y.K33_逆向きの型の抜け[main.reindex(Y.id).values].value_counts().to_dict())
    fwd = pd.Series({i: done[i]["fwd"]["ans"] for i in M.id}); old = X.K33_fb2.reindex(fwd.index)
    for f, z in (("線の場面", G["形"] == "e2"), ("三角", G["形"] != "e2")):
        z = z.reindex(fwd.index); bad = fwd[z][fwd[z] != old[z]]
        print("同じ向きで K33_fb2 を再現", f, int(z.sum()), "違い", len(bad), (old[bad.index] + "→" + bad).value_counts().to_dict(), "○かどうかの違い", int(((fwd[z] == OK) != (old[z] == OK)).sum()), list(bad.index[:6]))
    K = C.tab("step_ck_facts").set_index("id").逆の型.to_dict(); m = []
    for i in M.id:
        k, new = K.get(i), done[i]["rev"]["ans"]
        if k is None: m.append((i, "前の表に行が無い", "")); continue
        if (k == OK) != (new == OK): m.append((i, old_split(G.loc[i], done[i]["rev"], k), f"{k}→{new}"))
    z = pd.DataFrame(m, columns=["id", "理由", "前後"])
    z["主"] = main.reindex(z.id).values
    print("前の逆の型との違い", len(z)); print(z.groupby(["前後", "理由"]).agg(全部=("id", "size"), 主=("主", "sum")).to_string())
    (WD / "diff.pkl").write_bytes(pickle.dumps(z))


def cut():
    """後の足を消した 30 行。"""
    d, M, TF, T3 = context(); done = pickle.loads((WD / "run.pkl").read_bytes())
    m1, _c = DT.K.AU.S.load(DT.K.AU.CACHE); ids = list(M.id); pick = [i for i in ids if done[i]["rev"]["ans"] != NG]
    rng = np.random.RandomState(707); pick = list(rng.choice(pick, 24, replace=False)) + list(rng.choice([i for i in ids if i not in pick], 6, replace=False))
    G = M.set_index("id", drop=False); p = WD / "cut.pkl"; got = pickle.loads(p.read_bytes()) if p.exists() else {}; t0 = time.time()
    for i in map(str, pick):
        if i in got: continue
        r = G.loc[i].to_dict(); T, s = C.when(r); t = pd.Timestamp(T)
        d2 = read.prep(read.v5.C(m1[m1.t < t].reset_index(drop=True), t))
        got[i] = row(i, read_side(d2, r, -s, TF[i], T3.get(i, TF[i]))) != row(i, done[i]["rev"])
        if time.time() - t0 > 40: break
    p.write_bytes(pickle.dumps(got)); print("後を消した行", len(got), "/ 30 違い", sum(got.values()), [i for i, v in got.items() if v])


def pics():
    """違いが出た主の行から 6 場面(理由ごとに順に 1 つずつ。乱数 seed=707)。入る時刻まで。"""
    import importlib.util
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from PIL import Image
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]
    root = C.HERE.parents[1]; sp = importlib.util.spec_from_file_location("picture_gate", root / "scripts/picture_gate.py"); gate = importlib.util.module_from_spec(sp); sp.loader.exec_module(gate)
    d, M, TF, T3 = context(); done = pickle.loads((WD / "run.pkl").read_bytes()); z = pickle.loads((WD / "diff.pkl").read_bytes())
    z = z[z.主 & (z.前後 != "")].sample(frac=1, random_state=707)
    z = z.assign(rank=z.groupby(["前後", "理由"]).cumcount(), size=z.groupby(["前後", "理由"]).id.transform("size")).sort_values(["rank", "size"], ascending=[True, False])
    ids = list(z.id[:6]); G = M.set_index("id", drop=False)
    fig = plt.figure(figsize=(18, 15), dpi=75)
    for k, i in enumerate(ids):
        r = G.loc[i].to_dict(); T, s = C.when(r); E, sl, tp = (float(r[c]) for c in ("入る値段", "損切り", "利確")); q = done[i]["rev"]; w = row(i, q); old = z.set_index("id").loc[i]
        tf = TF[i]; tf = tf if tf in ("M5", "M15") else "M15"
        if r["形"] != "e2": tf = TRI["v"][1].loc[i[:-3] if r["形"] == "c_cf" else i].tf
        n = d.n_at(tf, T); lo = n - 110; ax = fig.add_axes([.04 + .5 * (k % 2), .69 - .32 * (k // 2), .39, .19])
        op, h, l, c = (v[lo:n] for v in d.arr[tf]); ends = d.end[tf][lo:n]; N = n - lo; xs = np.arange(lo, n)
        assert ends[-1] <= T, (i, ends[-1], T)
        for j, (oo, hh, ll, cc) in enumerate(zip(op, h, l, c)):
            col = "#e0524a" if cc >= oo else "#3b6fd1"
            ax.plot([j, j], [ll, hh], color=col, lw=.7); ax.add_patch(plt.Rectangle((j - .32, min(oo, cc)), .64, max(abs(cc - oo), .002), color=col))
        ys = list(l) + list(h) + [E]; y0, y1 = min(ys), max(ys); pad = .15 * (y1 - y0); y0 -= pad; y1 += pad
        neck_q = read.necks(d, T, TF[i])["bottoms" if -s > 0 else "tops"]; said = []
        if neck_q["name"] != "なし":
            ax.axhline(neck_q["neck_px"], color="#7b2fbf", lw=1.4); said.append(f"紫=逆の型の首 {neck_q['name']}({TF[i]}) {neck_q['neck_px']:.3f}")
            for t_, px in ((neck_q["a_t"], neck_q["a_px"]), (neck_q["b_t"], neck_q["b_px"])):
                j = int(np.searchsorted(d.end[tf], np.datetime64(t_, "ns"), "left")) - lo
                if 0 <= j < N: ax.plot([j], [px], "o", mfc="none", mec="#7b2fbf", ms=10, mew=1.6)
        if q["線"]["name"]:
            if r["形"] == "e2":
                p = A.one(d, dict(r, 向き="買い" if -s > 0 else "売り"), tf); lines = [p["ln"], p["other_ln"]] if p["ln"] is not None else []
            else:
                D, bl, _cf = TRI["v"]; y = bl.loc[i[:-3] if r["形"] == "c_cf" else i]; up, dn = D.line(d, y, "upper"), D.line(d, y, "lower"); lines = [up, dn] if -s > 0 else [dn, up]
            for ln, sty in zip(lines, ("-", ":")): ax.plot(range(N), np.where(xs >= int(ln[0]), read.v6h.at(ln, xs), np.nan), color="#b26b00", lw=1.2, ls=sty)
            if lines: said.append(f"茶={q['線']['name']}の線(実線=逆向きに抜ける側)")
        if w["抜けた足の時刻"]:
            i5 = F.ix(d, "M5", w["抜けた足の時刻"]); b = d.n_at(tf, read.prev5(d, i5)) - lo
            if 0 <= b <= N: ax.plot([b], [d.arr["M5"][3][i5]], "D", mfc="none", mec="black", ms=11, mew=1.8); said.append(f"黒ひし形=抜けた足 {w['抜けた足の時刻'][5:].replace('T', ' ')}")
        for v, label, col in ((E, gate.entry_label(s, E, sl, tp), "black"), (sl, "損切り", "#c62828"), (tp, "利確", "#2e7d32")):
            if y0 <= v <= y1: ax.axhline(v, color=col, lw=.9, ls="--"); ax.text(N + 2, v, f"{label} {v:.3f}", color=col, va="bottom", fontsize=8)
            else: ax.text(N + 2, y1 if v > y1 else y0, f"{label} {v:.3f}(枠の外)", color=col, va="top" if v > y1 else "bottom", fontsize=8)
        ax.set_ylim(y0, y1); ax.set_xlim(-1, N * 1.24)
        ticks = sorted({int(v) for v in np.linspace(0, N - 1, 5)}); ax.set_xticks(ticks); ax.set_xticklabels([str(ends[v])[5:16].replace("T", " ") for v in ticks], fontsize=8)
        x = .01 + .5 * (k % 2); y = .69 - .32 * (k // 2)
        fig.text(x, y + .262, f"{i} {r['向き']}({tf}足) 前の逆の型→新 {old.前後}  {old.理由}", fontsize=10)
        fig.text(x, y + .245, "  ".join(said) or "逆の型は無い", fontsize=8)
        fig.text(x, y + .228, f"首={q['首']['note'] if '首' in q else '読まない'} / 三つ={q['三つ']['note']} / 線={q['線']['note']}", fontsize=8)
        fig.text(x, y + .211, gate.headline(s, E, sl, tp), fontsize=8)
        fig.text(x, y + .196, f"入る {str(T)[5:16].replace('T', ' ')}UTC(その先は描かない)", fontsize=8)
    fig.text(.01, .99, "手順FB7 入る向きと逆の型の抜け  実験・観測専用・入ってよいではない", fontsize=12)
    path = root / "docs/research/v7_scenes/step_fb/FB7_GYAKU_01.png"; assert not path.exists(), path
    fig.savefig(path); plt.close(fig); Image.open(path).convert("RGB").quantize(64).save(path, optimize=True)
    print(path.name, path.stat().st_size // 1000, "KB", ids)


if __name__ == "__main__":
    {"run": run, "table": table, "cut": cut, "pics": pics}[sys.argv[1]]()
