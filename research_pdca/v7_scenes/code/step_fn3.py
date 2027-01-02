"""実験。観測専用 / READY通知不可 / 売買未使用。手順FN3: AI が決めた数字を 1 つ変えると、主の ○× が何行変わるかだけを数える。勝ち負けは読まない。元の表は変えない。
python -B step_fn3.py eng k43|k06|k57|k20|k40|k41|k09   足の値段が要る物(1 つずつ数分。控えは scratchpad/v_*.csv)
python -B step_fn3.py table                     控えと元の表から tables/step_fn3_variants.csv を作る
「今の形」も同じ部品で作り直して、変えた形と比べる。作り直しが今の答えと違う行の数は別の欄に出す。"""
import importlib.util
import sys
import time
import traceback
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; CODE = HERE / "code"; ROOT = HERE.parents[1]
S = Path("/tmp/claude-0/s/297670254253/scratchpad")
OK, NG, NA = "○", "×", "対象外"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)


def L(n, f):
    s = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def current():
    """つないだ表があればそれ、無ければ試しの表(scratchpad)。"""
    p = TAB / "step_ck_items3.csv.gz"
    t = rd(p.name) if p.exists() else pd.read_csv(S / "trial_items3.csv", dtype=str, keep_default_na=False)
    return t.set_index("id", drop=False)


def context():
    cur = current(); M = rd("step_dw7_main.csv.gz").set_index("id", drop=False)
    return cur, M, [i for i in cur.index if cur.at[i, "数える組"] == "主"], time.time()


def save(name, rows, t0):
    pd.DataFrame(rows).to_csv(S / f"v_{name}.csv", index=False); print(name, len(rows), int(time.time() - t0), "秒", flush=True)


def k06():
    cur, M, main, t0 = context()
    F=L('j_fa','step_fa_cols.py'); H1,H4,_=F.IN3.load(); src=(CODE / 'step_fa_cols.py').read_text()
    fns={}
    for m in (2,3,4):
        ns=dict(F.__dict__); a=src.index('def k06_state'); b=src.index('def swing'); exec(src[a:b].replace('3 * Aw',f'{m} * Aw'),ns); fns[m]=ns['k06_state']
    out=[]
    for i in main:
        T=np.datetime64(M.at[i,'入る時刻_utc'][:16],'ns'); r=dict(id=i,buy=M.at[i,'向き']=='買い')
        for m,f in fns.items():
            st,fa,ri=f(H1,H4,T); r[f'st{m}']=st; r[f'fall{m}']=fa
        out.append(r)
    save('k06', out, t0)


def k57():
    cur, M, main, t0 = context()
    F=L('j_fr','step_fr_cols.py'); M_,prev=F.inputs(); d=F.CY.A.load()[2]; out=[]
    for r in M_.to_dict('records'):
        if r['id'] not in set(main): continue
        a=F.one(d,r,prev[r['id']])['K57_main']; F.TOL=.05; b=F.one(d,r,prev[r['id']])['K57_main']; F.TOL=F.read.Z
        out.append(dict(id=r['id'],base=a,alt=b))
    save('k57', out, t0)


def k20():
    cur, M, main, t0 = context()
    Q=L('j_dq','step_dq2_k20.py'); X=Q.C(); out=[]
    for i in X.main.id:
        if i not in set(main): continue
        q,mm=X.cands(i); r=dict(id=i)
        for f in (1,2,3):
            near=[z for z in q if z['dist_atr']<=f and z['why_tf'] in ('ア','イ','両方','端の後だけ浅い')]
            r[f'a{f}']='対象外' if not q else '×' if near else '○'
        out.append(r)
    save('k20', out, t0)


def k40():
    cur, M, main, t0 = context()
    F=L('j_fg','step_fg_k40.py'); Mm=F.rd('step_dw7_main.csv.gz') if hasattr(F,'rd') else M
    rows=[r for r in M.to_dict('records') if r['id'] in set(main)]
    env=F.env_of(sorted({r['形'] for r in rows})); d=env.get('d')
    if d is None: d=F.F.load(F.BI.CACHE)
    Z0=F.read.Z; out=[]
    for r in rows:
        a=F.one(d,r,env)['K40_side']; F.read.Z=.05; b=F.one(d,r,env)['K40_side']; F.read.Z=Z0
        out.append(dict(id=r['id'],base=a,alt=b))
        if len(out)%200==0: save('k40', out, t0)
    save('k40', out, t0)


def k43():
    """決め 87 の深さ(抜けた後の一番先→入る直前の戻り)で、分母だけを変える。戻り 1〜2 回の決まりは同じ。"""
    cur, M, main, t0 = context()
    G = L("j_fr8", "step_fr8_cols.py"); E = G.F7.env(); b = E["J"].b5; d = E["C"]["d"]; out = []
    for i in main:
        p = G.F7.core(E, i); m = G.measure(E, p, "main")
        if not m: continue
        sg, brk = p["sg"], p["brk"]; depth = sg * (m["peak_px"] - m["deep_px"])
        a5 = float(G.F5.read.atr_i(d, "M5", d.n_at("M5", b["end"][m["back"]]) - 1 - d.off.get("M5", 0)))
        height = sg * (m["peak_px"] - p["line"](brk)); after = sg * (m["peak_px"] - float(b["c"][brk]))
        ans = lambda den: OK if 1 <= len(p["runs"]) <= 2 and den > 0 and .3 - 1e-9 <= depth / den <= 1 + 1e-9 else NG
        out.append(dict(id=i, base=m["ans"], a_height=ans(height), a_after=ans(after), a_m5=ans(a5)))
    save("k43", out, t0)


def k41():
    """ゆるい決め: ヒゲが実体より短くても、反対のヒゲより長ければ「片側のヒゲ」と数える。"""
    cur, M, main, t0 = context()
    F = L("j_fd", "step_fd_cols.py"); _m, _c, d = L("j_db", "step_db_tri.py").A.load(); bars = F.Bars(d)
    fd = rd("step_fd_cols.csv.gz").set_index("id"); G = F.rd(F.K40_TABLE).set_index("id"); out = []
    for i in (i for i in main if i in fd.index):
        sg = 1 if M.at[i, "向き"] == "買い" else -1; T = np.datetime64(M.at[i, "入る時刻_utc"][:16], "ns"); src = fd.at[i, "K41_source"]; end = d.end
        n = int(np.searchsorted(end["M5"], T, "right"))
        if src == "K40の足": tf = F.JT[G.at[i, "足の分足"]]; js = [int(np.searchsorted(end[tf], np.datetime64(G.at[i, "足の時刻"], "ns"), "left"))]
        else: tf = "M5"; js = list(range(n - int(fd.at[i, "K41_見た本数"]), n)) if src == "K24の戻りの足" else [n - 1]
        base = loose = False
        for j in js:
            names, _r = bars.shapes(tf, j, sg); o, h, l, c = (float(d.arr[tf][q][j]) for q in range(4))
            wick, other = (min(o, c) - l, h - max(o, c)) if sg > 0 else (h - max(o, c), min(o, c) - l)
            base |= bool(names); loose |= bool(names) or round(wick * 1000) > round(other * 1000)
        out.append(dict(id=i, base=OK if base else NG, alt=OK if loose else NG))
    save("k41", out, t0)


def k09():
    """届いたの幅だけを変えて K09 の答えを作り直す。K31 が○の場面は今の決まりどおり○のまま。"""
    cur, M, main, t0 = context()
    F = L("j_fo", "step_fo_cols.py"); d, C = F.setup(); D5 = F.D5; src = (CODE / "step_by_k09.py").read_text(); a = src.index("def answer(c, on):"); b = src.find("\ndef ", a + 5)
    fns = {}
    for m in (.15, .25, .5):
        ns = dict(D5.BY.__dict__); body = src[a:] if b < 0 else src[a:b]; assert 'tol = .25 * f["atr4"]' in body; exec(body.replace('tol = .25 * f["atr4"]', f'tol = {m} * f["atr4"]'), ns); fns[m] = ns["answer"]
    out = []
    for i in main:
        T_s = M.at[i, "入る時刻_utc"][:16]; Te = F.ns(T_s); side = M.at[i, "向き"]; sg = 1 if side == "買い" else -1
        k31, b31 = D5.D5.k31_of(d, Te, sg) if hasattr(D5, "D5") else D5.k31_of(d, Te, sg); f = D5.facts(d, Te, sg, k31, b31)
        q = D5.read.pull(d, Te, sg) if hasattr(D5, "read") else F.read.pull(d, Te, sg); px, pt, _b, _o = D5.CK.base_point(d, Te, sg, q)
        FT = {i: dict(sg=sg, extreme=None if px is None else float(px), extreme_t=None if pt is None else str(pt), close=f["close"], atr4=f["atr4"], h4_lines=f["h4_lines"], d_lines=f["d_lines"], dwave=f["dwave"])}
        cx = D5.BY.context(*C["BP"], FT, dict(id=i, time_utc=T_s, side=side, K31=k31)); r = dict(id=i)
        for m, fn in fns.items():
            v = fn(cx, set("acdef") | {"b"})[0]; r[f"w{m}"] = OK if cur.at[i, "K31"] == OK else v
        out.append(r)
        if len(out) % 200 == 0: save("k09", out, t0)
    save("k09", out, t0)


def table():
    cur, M, main, _ = context(); out = []

    def add(item, now, alt, base, var, how):
        """base = 今の数字で作り直した答え、var = 変えた数字の答え(どちらも id -> 言葉)。"""
        ids = [i for i in main if i in base and i in var]
        mism = sum(base[i] != cur.at[i, item] for i in ids)
        up = sum(base[i] == NG and var[i] == OK for i in ids); down = sum(base[i] == OK and var[i] == NG for i in ids)
        out.append({"項目": item, "決めた数字": now, "変えた数字": alt, "主の×→○": up, "主の○→×": down, "そのほかの変化": sum(base[i] != var[i] for i in ids) - up - down,
                    "比べた主": len(ids), "作り直しが今の答えと違う行": mism, "どう数えたか": how,
                    "印": f"古い控え(作り直しが今の表と {mism} 行違う。紙に出さない)" if mism else ""})

    def skip(item, now, alt, why):
        out.append({"項目": item, "決めた数字": now, "変えた数字": alt, "主の×→○": "", "主の○→×": "", "そのほかの変化": "", "比べた主": "", "作り直しが今の答えと違う行": "", "どう数えたか": "数えていない: " + why})

    v = lambda n: pd.read_csv(S / f"v_{n}.csv", dtype=str, keep_default_na=False) if (S / f"v_{n}.csv").exists() else None
    # K43(決め 87)
    q = v("k43"); now = "戻りの深さ(抜けた後の一番先から入る直前の戻りの一番深い所まで)÷場面の足のATR が0.3〜1.0倍・戻り1〜2回"
    if q is None: skip("K43", now, "3通り", "控えが無い")
    else:
        q = q.set_index("id"); base = q["base"].to_dict()
        add("K43", now, "同じ深さ÷抜けた動きの高さ(線から一番先まで)が0.3〜1.0倍", base, q["a_height"].to_dict(), "code/step_fr8_cols.measure の先と戻り。分母だけ違う。戻りがある行だけ")
        add("K43", now, "同じ深さ÷抜けた後に進んだ幅(抜けた足の終値から一番先まで)が0.3〜1.0倍", base, q["a_after"].to_dict(), "同上。分母だけ違う")
        add("K43", now, "同じ深さ÷5分足のATR が0.3〜1.0倍(場面の足のATRは今の形そのもの)", base, q["a_m5"].to_dict(), "同上。分母だけ違う")
    # K03
    K = L("j_k03", "step_dw6_k03_by_designer.py"); W = K.windows()
    def k03(mins):
        H = pd.Timedelta(minutes=mins)
        return {i: NG if any(a - H <= pd.Timestamp(M.at[i, "入る時刻_utc"][:16]) <= b + H for _k, _n, a, b in W) else OK for i in main}
    add("K03", "前後60分", "前後30分", k03(60), k03(30), "step_dw6_k03 の窓の幅だけ変えた")
    # K06
    q = v("k06")
    if q is None: skip("K06", "3倍", "2倍・4倍", "控えが無い")
    else:
        q = q.set_index("id")
        def k06(m):
            hit = lambda i: q.at[i, f"st{m}"] == "急落" or (q.at[i, "buy"] == "True" and q.at[i, f"st{m}"] == "急騰" and float(q.at[i, f"fall{m}"]) >= m)
            return {i: NG if hit(i) else OK for i in q.index}
        for m in (2, 4): add("K06", "4時間足ATRの3倍(24時間)", f"{m}倍", k06(3), k06(m), "step_fa_cols.k06_state の倍率だけ。入る時刻で作り直し。前の段の印(返した時刻の物)は入れていない")
    # K01
    fo = cur                                                              # 味方と逆の数は今の表(前は step_fo_cols の古い控えで 1 行ずれた)
    base = {i: cur.at[i, "K01"] for i in main if i in fo.index}
    add("K01", "味方と逆が同じ数は×", "同じ数は○", base, {i: OK if a == NG and fo.at[i, "K01_味方の数"] == fo.at[i, "K01_逆の数"] and fo.at[i, "K01_味方の数"] not in ("", "0") else a for i, a in base.items()}, "今の表の味方の数・逆の数(0と0は数えない)")
    # K10
    t = rd("step_dw6_k10.csv.gz").set_index("id"); ids = [i for i in main if i in t.index]
    d = {i: float(t.at[i, "K10_距離pips"]) for i in ids}; a = {i: float(t.at[i, "K10_ATR_pips"]) for i in ids}
    k10 = lambda m: {i: NG if d[i] <= m * a[i] + 1e-6 else OK for i in ids}
    for m in (2, 4): add("K10", "ATRの3倍", f"{m}倍", k10(3), k10(m), "step_dw6_k10 の壁までの幅と ATR(0.1pips に丸めた値)")
    def half(i):
        E = float(M.at[i, "入る値段"]); sg = 1 if M.at[i, "向き"] == "買い" else -1
        h = (np.floor(E * 2 + 1e-6) + 1) / 2 if sg > 0 else (np.ceil(E * 2 - 1e-6) - 1) / 2
        return 100 * abs(h - E)
    add("K10", "キリ番は1円刻み", "50銭刻み", k10(3), {i: NG if k10(3)[i] == NG or half(i) <= 3 * a[i] + 1e-6 else OK for i in ids}, "今の壁に、先の一番近い50銭の値段を足した")
    # K09
    q = v("k09")
    if q is None: skip("K09", "線の幅=4時間足ATRの0.25倍", "0.15・0.5倍", "控えが無い")
    else:
        q = q.set_index("id")
        for m in (.15, .5): add("K09", "線の幅=4時間足ATRの0.25倍", f"{m}倍", q["w0.25"].to_dict(), q[f"w{m}"].to_dict(), "step_by_k09.answer の幅の倍率だけ。K31 が○の場面は○のまま")
    # K22
    dl = rd("step_dl2_detail.csv.gz").set_index("id"); why = rd("step_ck_reasons.csv.gz"); why = why[why["item"] == "K22"].set_index("id").numbers
    ids = [i for i in main if i in dl.index and i in why.index]
    typ = {i: why[i].split("場面の線の種類=")[1][0] if "場面の線の種類=" in why[i] else "" for i in ids}
    k22 = lambda m: {i: OK if typ[i] == "1" or (dl.at[i, "K22_斜めの線_距離_5分ATR"] != "" and float(dl.at[i, "K22_斜めの線_距離_5分ATR"]) <= m + 1e-9) else NG for i in ids}
    for m in (1, 3): add("K22", "5分足ATRの2倍", f"{m}倍", k22(2), k22(m), "step_dl2_detail の斜めの線までの距離(首の線・三角の条件は入れていない)")
    # K23
    z = pd.concat([rd("step_cz_k23.csv.gz"), rd("step_cz_k23_add.csv.gz")]).drop_duplicates("id").set_index("id"); ids = [i for i in main if i in z.index and M.at[i, "形"] == "e2"]
    def k23(m):
        o = {}
        for i in ids:
            near = z.at[i, "dist_atr"] != "" and float(z.at[i, "dist_atr"]) < m - 1e-9
            o[i] = NA if not z.at[i, "a_n"] and not near else OK if z.at[i, "a_n"] == "4" or (near and z.at[i, "d_n"] == "4") else NG
        return o
    for m in (.5, 2): add("K23", "役割の線の近さ=1時間足ATRの1倍", f"{m}倍", k23(1), k23(m), "step_cz_k23 の距離。線の場面だけ")
    # K41
    q = v("k41")
    if q is None: skip("K41", "長いひげ=実体より長い", "ゆるい決め", "控えが無い")
    else:
        q = q.set_index("id"); add("K41", "片側のひげは実体より長い物だけ", "反対のひげより長ければよい", q["base"].to_dict(), q["alt"].to_dict(), "step_fd_cols の足の型。見た足は同じ")
    for item, now, alt, n in (("K57", "利確の前後3pips", "5pips", "k57"), ("K40", "線の前後3pips", "5pips", "k40"), ("K20", "そば=5分足ATRの2倍", "1倍・3倍", "k20")):
        q = v(n)
        if q is None: skip(item, now, alt, "控えが無い(足の値段が要る)")
        elif n == "k20":
            q = q.set_index("id")
            for m in (1, 3): add(item, now, f"{m}倍", q["a2"].to_dict(), q[f"a{m}"].to_dict(), "step_dq2_k20 の線の一覧で近さだけ変えた。前の主の表にある行だけ")
        else:
            q = q.set_index("id"); add(item, now, alt, q["base"].to_dict(), q["alt"].to_dict(), "元のプログラムの幅の値だけを読み込んだ後に差し替えた")
    for x in (("K17", "触れの幅0.25倍", "0.15・0.5倍"), ("K18", "触れの幅0.25倍", "0.15・0.5倍")): skip(*x, "型の線を引く部品ごと作り直す必要があり、この回は作っていない")
    X = pd.DataFrame(out); X.to_csv(TAB / "step_fn3_variants.csv", index=False)
    print(X.drop(columns="どう数えたか").to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1] == "table": table()
    else: {"k43": k43, "k06": k06, "k57": k57, "k20": k20, "k40": k40, "k41": k41, "k09": k09}[sys.argv[2]]()
