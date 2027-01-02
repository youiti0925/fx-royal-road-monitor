"""実験。観測専用 / 売買未使用。手順SD(B): 数える道具と、数えた後に動かす道具が読む表を並べ、今の主の表 step_dw7_main と照らす。
勝ち負けは計算しない。値動きの足は読まない。表を 1 つも書き直さない。出す物は tables/step_sd_sources.csv(1 表 1 行)だけ。
読む所は手で書かず、今のプログラムから拾う: 道具と、道具が読み込むプログラムを構文で読み、表の名前(文字列・f 文字列・名前を入れた定数)が出る行を、
呼ばれる関数をたどって集める。区分は 数える1回に効く(royal_count から呼ばれる)→ 数えた後の比べだけに効く → 作る時だけ → 使っていない の順に 1 つ。
python3 -B step_sd_sources.py
比べるのは「表に列がある物」と、列から計算し直せる印だけ。作った時の主の表は、作ったプログラムに書いてある名前(自動)と、読んで確かめた物(BASE)。"""
import ast
import hashlib
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; CODE = HERE / "code"; ROOT = HERE.parents[1]; OUT = TAB / "step_sd_sources.csv"
rd = lambda p: pd.read_csv(p, comment="#", dtype=str, keep_default_na=False)
num = lambda s: pd.to_numeric(s, errors="coerce")
# 数える道具(王道の 1 回の数えと、その後)。読むだけ。
COUNT = ("royal_count.py step_ed_report.py step_ed_engine.py step_ft_judge.py step_go_money.py step_go_need.py step_cost_side.py step_pm_all.py step_pm_prob.py step_pm2_check.py "
         "step_tw_both.py step_tw2_check.py step_ej_before.py step_ej2_check.py step_rc_forms.py step_rc_run.py step_rc_run_r29.py step_rv_tables.py step_rv_lines.py step_rv_m1.py step_rv_pics.py "
         "step_fq_first.py step_fq2.py step_fq_hint_join.py step_fm_casebook.py royal_freeze_by_designer.py check_s6_broken_by_designer.py royal_engine_by_designer.py").split()
# 数えた結果には入らないが、頼まれた一覧にある道具(ヒント・後の研究・似た場面)
SIDE = ("step_rc2_forms.py step_hn_load.py step_hn_build.py step_hn_check.py step_hn_pics.py step_hj_ways.py step_hj_check.py step_hj_pics.py step_ha_build.py step_ha_check.py step_ha_pics.py "
        "step_hb_ways3.py step_hb_check.py step_hb_pics.py step_eb2.py step_eb3.py step_sd_similar.py step_sd_strict.py step_fm_pairs.py step_cw_paths.py step_cw_eval.py step_cw_pics.py step_ej_j5.py step_ej_j5c.py step_ej_j5_blind.py").split()
MORE = ("step_bl_tri step_bn_events step_cx2_tri_confirmed step_ee_line step_rc2_forms step_rc3_s6h step_rc4_both step_tw4_plans step_bj_e2 step_ej_j5c step_hn_ways step_hj_ways2 step_hj_ways "
        "step_hb_ways3 step_hb_after3 step_ha_after step_de_ways step_eb2_new_mats step_eb2_ends step_eb2_similar step_cd_trades step_cq_ways step_cs_words step_d65_lines step_bs_line "
        "step_cost_rates step_go_need step_co_points step_cj_points step_bj_pre step_dw8_main step_dw7_main step_ee_marks2").split()
# 作った時の主の表(読んで確かめた分。ほかは作ったプログラムの中の名前を自動で拾う)
BASE = {"step_ck_items3": "step_dw7_main(step_ck_join3)", "step_dw7_main": "step_dw6_main を直した物(step_fe2)","step_ee_marks": "step_dw5_main(+step_cy_trades・ea_axes・ds_cols・dw5_cols)", "step_ee_marks2": "step_dw7_main(step_ee2_marks)", "step_eb3_ends": "step_dw7_main", "step_eb3_similar": "step_dw7_main", "step_ee_line": "step_dw5_main", "step_hn_ways": "step_dw6_main", "step_hj_ways": "step_hn_ways(=dw6)の行",
        "step_hj_ways2": "step_hj_ways(=dw6)の行", "step_eb2_ends": "step_dw6_main", "step_eb2_similar": "step_dw6_main", "step_eb2_new_mats": "step_dw5_main・step_dw6_main",
        "step_ck_items": "step_cy_trades(損切り・利確が dw7 と違う)", "step_cd_trades": "step_cd_trades(dw より前)", "step_cq_ways": "step_cd_trades の行", "step_cs_words": "step_cd_trades の行",
        "step_dw6_cols": "step_dw6_main(利確 2 行は step_fe_cols で直して読む)", "step_dw6_k10": "step_dw5_main", "step_dw6b_tri": "step_dw6_main の値段", "step_fm_pairs": "step_dw7_main(+dw6 の eb2・cy の de_ways)"}


NOTE = {"step_cy_trades": "線を作る時に開くだけで、値は使わない",
        "step_eb2_ends": "dw6 で作った前の版。今は step_eb3_ends(前の版は残す)", "step_eb2_similar": "dw6 で作った前の版。今は step_eb3_similar(中身の行は同じ)",
        "step_ee_marks": "前の印の表(dw5)。royal_count は step_ee_marks2 を読む", "step_ck_items": "前の 45 項目の表。step_rv_tables は作り物の時だけ読む",
        "step_hn_ways": "dw6 で作った。X0565 の H8 だけ dw7 の利確では替わる(直していない)", "step_ee_line": "dw5 の行で作った。数える時は降り方 B・C・D(並べるだけ)の線の値段"}
NOTE |= {"step_go_need": "報告に出す数の表(ほかのプログラムは読まない)", "step_eb2_diff": "step_eb2 compare の出し物(読むプログラムは無い)"}
ONLY = {"step_ck_items": ("使っていない", "作り物の時だけ開く")}
ENTRY = "royal_count.py"                      # 数える 1 回の入口
BUILD = ("step_hn_build step_hn_load step_hj_ways step_ha_build step_hb_ways3 step_eb2 step_eb3 step_fm_pairs step_cw_paths step_ej_j5 step_ej_j5c step_rc2_forms royal_freeze_by_designer").split()
TESTLIKE = re.compile(r"^(test|check|cut|synth|selftest|sources|lines_check|compare|diff)")   # 点検の命令の関数
CHECKFILE = re.compile(r"check|blind|_pics")   # 点検と絵だけのプログラム
TABLES = {p.name.split(".")[0]: p for p in sorted(TAB.iterdir()) if p.name.endswith((".csv", ".csv.gz", ".npz"))}


class Mod:
    def __init__(self, f):
        self.f = f; self.tree = ast.parse((CODE / f).read_text(encoding="utf-8")); self.funcs, self.alias, self.const, body = {}, {}, {}, []
        for n in self.tree.body:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)): self.funcs[n.name] = n
            elif not (isinstance(n, ast.If) and "__name__" in ast.dump(n.test)) and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)): body.append(n)
        self.funcs["<module>"] = ast.Module(body=body, type_ignores=[])
        self.funcs["<main>"] = ast.Module(body=[n for n in self.tree.body if isinstance(n, ast.If) and "__name__" in ast.dump(n.test)], type_ignores=[])
        for n in ast.walk(self.tree):                         # 読み込んだプログラムの別名
            if isinstance(n, ast.Import):
                for a in n.names:
                    if (CODE / f"{a.name}.py").exists(): self.alias[a.asname or a.name] = f"{a.name}.py"
            if isinstance(n, ast.Assign):
                t = n.targets[0]
                pairs = zip(t.elts, n.value.elts) if isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple) and len(t.elts) == len(n.value.elts) else [(t, n.value)]
                for name, v in pairs:
                    if isinstance(name, ast.NamedExpr): name = name.target
                    if not isinstance(name, ast.Name): continue
                    g = self.loaded(v)
                    if g: self.alias[name.id] = g
                    elif isinstance(v, ast.Call) and getattr(v.func, "attr", "") == "module_from_spec":
                        h = [x for st in ast.walk(self.tree) if isinstance(st, ast.Call) and getattr(st.func, "attr", "") == "spec_from_file_location" for x in self.pyfiles(st)]
                        src = (CODE / f).read_text(encoding="utf-8").splitlines()[n.lineno - 1]
                        near = [x for x in h if x in src]
                        if near: self.alias[name.id] = near[0]
        for n in body:                                         # 表の名前を入れた定数
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    names = [t] if isinstance(t, ast.Name) else [x for x in getattr(t, "elts", []) if isinstance(x, ast.Name)]
                    vals = n.value.elts if isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple) else [n.value] * len(names)
                    for name, v in zip(names, vals):
                        found = {s for s, _l in strings(v)}
                        for x in ast.walk(v):
                            if isinstance(x, ast.Name) and x.id in self.const: found |= self.const[x.id]
                        if found and not self.loaded(v) and not any(isinstance(x, ast.Call) and getattr(x.func, "id", getattr(x.func, "attr", "")) in ("rd", "read", "read_csv", "load") for x in ast.walk(v)):
                            self.const[name.id] = found

    def pyfiles(self, node):
        return [Path(x.value).name for x in ast.walk(node) if isinstance(x, ast.Constant) and isinstance(x.value, str) and x.value.endswith(".py") and (CODE / Path(x.value).name).exists()]

    def loaded(self, v):
        if isinstance(v, ast.NamedExpr): v = v.value
        if isinstance(v, ast.Call) and (getattr(v.func, "id", "") == "_load" or getattr(v.func, "id", "") == "load_module"):
            h = self.pyfiles(v); return h[0] if h else None


def names_of(s):
    m = re.fullmatch(r"(?:[\w.-]*/)*([A-Za-z0-9_]+)(?:\.csv(?:\.gz)?|\.npz)?", s)
    return [m[1]] if m and m[1] in TABLES else []


def strings(node):
    """node の中の、表を指す文字列と f 文字列 -> [(表, 行)]"""
    out = []
    for x in ast.walk(node):
        if isinstance(x, ast.Constant) and isinstance(x.value, str): out += [(s, x.lineno) for s in names_of(x.value)]
        if isinstance(x, ast.JoinedStr):
            rx = "".join(re.escape(v.value) if isinstance(v, ast.Constant) else r"[A-Za-z0-9_]+" for v in x.values)
            head = x.values[0].value if isinstance(x.values[0], ast.Constant) else ""
            if not re.fullmatch(r"(?:.*/)?step_[a-z0-9]+_.*", head) or " " in "".join(v.value for v in x.values if isinstance(v, ast.Constant)): continue
            for stem, p in TABLES.items():
                if re.fullmatch(rx, p.name) or re.fullmatch(rx, stem): out.append((stem, x.lineno))
    return out


MODS = {}


def mod(f):
    if f not in MODS: MODS[f] = Mod(f)
    return MODS[f]


def resolve(m, x):
    """式 x が指す読み込んだプログラム(A.B.C の形もたどる)"""
    if isinstance(x, ast.Name): return m.alias.get(x.id)
    if isinstance(x, ast.Attribute):
        g = resolve(m, x.value); return mod(g).alias.get(x.attr) if g else None


def reach(roots, testlike=False):
    """roots = [(ファイル, 関数)]。呼ばれる所をたどる -> {表: {(ファイル, 行)}}。書くだけ・有る無しを見るだけの行は入れない。"""
    got, seen, todo = {}, set(), list(roots)
    while todo:
        f, name = todo.pop()
        if (f, name) in seen: continue
        seen.add((f, name)); m = mod(f); node = m.funcs.get(name)
        if node is None: continue
        skip = set()
        for x in ast.walk(node):
            if isinstance(x, ast.Call):
                a = getattr(x.func, "attr", getattr(x.func, "id", ""))
                if a in ("write_text", "write_bytes", "exists", "unlink"): skip |= {id(y) for y in ast.walk(x.func)}
                if a in ("to_csv", "savez", "savez_compressed", "put"): skip |= {id(y) for g in x.args for y in ast.walk(g)}
        refs = [(s, l) for y in ast.walk(node) if id(y) not in skip and isinstance(y, (ast.Constant, ast.JoinedStr)) for s, l in strings(y)]
        if name == "<module>":                                   # 定数を置くだけの行は、読む所に数えない
            used = {id(y) for a in node.body if isinstance(a, ast.Assign) and any(isinstance(x, ast.Name) and x.id in m.const for t in a.targets for x in ast.walk(t)) for y in ast.walk(a)}
            refs = [(s, l) for y in ast.walk(node) if id(y) not in used | skip and isinstance(y, (ast.Constant, ast.JoinedStr)) for s, l in strings(y)]
        for y in ast.walk(node):
            if id(y) in skip: continue
            if isinstance(y, ast.Name) and isinstance(y.ctx, ast.Load):
                if y.id in m.const: refs += [(s, y.lineno) for s in m.const[y.id]]
                if y.id in m.funcs and (testlike or not TESTLIKE.match(y.id)): todo.append((f, y.id))
                if y.id in m.alias: todo.append((m.alias[y.id], "<module>"))
            if isinstance(y, ast.Attribute):
                g = resolve(m, y.value)
                if g:
                    todo.append((g, "<module>"))
                    if y.attr in mod(g).funcs: todo.append((g, y.attr))
                    if y.attr in mod(g).const: refs += [(s, y.lineno) for s in mod(g).const[y.attr]]
        if name == "<module>":
            for g in m.alias.values(): todo.append((g, "<module>"))
        for s, l in refs: got.setdefault(s, set()).add((f, l))
    return got


def all_roots(files):
    return [(f, n) for f in files if (CODE / f).exists() for n in mod(f).funcs if not TESTLIKE.match(n) and not (n == "<main>" and "engine" in f)]      # 計算の道具を直に動かすのは点検だけ


def places(refs):
    by = {}
    for f, l in refs: by.setdefault(f, []).append(l)
    return " / ".join(f"{f}:{','.join(map(str, sorted(v)[:3]))}" for f, v in sorted(by.items(), key=lambda kv: (kv[0] != ENTRY, kv[0])))


def scan():
    files = [f for f in dict.fromkeys(COUNT + SIDE) if (CODE / f).exists()]
    stem = lambda f: f[:-3]
    after = [f for f in files if f != ENTRY and stem(f) not in BUILD and not CHECKFILE.search(f) and f != "step_sd_sources.py"]
    builders = [f for f in files if stem(f) in BUILD]
    return dict(count=reach([(ENTRY, "<module>"), (ENTRY, "main")]), after=reach(all_roots(after)), build=reach(all_roots(builders)),
                check=reach([(f, n) for f in files if f != "step_sd_sources.py" for n in mod(f).funcs], testlike=True))


def find(stem):
    return next((p for p in (TAB / f"{stem}.csv.gz", TAB / f"{stem}.csv", TAB / f"{stem}.npz") if p.exists()), None)


def writers(stem):
    pat = re.compile(r"(?<![A-Za-z0-9_])" + stem + r"(?![A-Za-z0-9_])"); out, mains = [], set()
    for p in sorted(CODE.glob("step_*.py")):
        if p.name == Path(__file__).name: continue
        v = p.read_text(encoding="utf-8")
        if not pat.search(v): continue
        names = set(re.findall(r"^\s*([A-Za-z_]\w*)(?:\s*,\s*[A-Za-z_]\w*)*\s*=[^=\n]*?(?<![A-Za-z0-9_])" + stem + r"(?![A-Za-z0-9_])", v, re.M))
        if any(re.search(r"to_csv|write_bytes|gzip\.open|savez|\bput\(", ln) and (pat.search(ln) or any(re.search(r"\b%s\b" % x, ln) for x in names)) for ln in v.splitlines()):
            out.append(p.name); mains |= set(re.findall(r"step_(?:dw\d_main|cy_trades|cd_trades|cv_trades)", v))
    return out, sorted(mains - {stem})


def main():
    D = rd(TAB / "step_dw7_main.csv.gz").set_index("id")
    live = D.index[D["形"].isin(["e2", "c_cf"]) & D["組_合わせ"].isin(["主", "重ね"])]; mainid = D.index[D["形"].isin(["e2", "c_cf"]) & (D["組_合わせ"] == "主")]
    assert len(live) == 2575 and len(mainid) == 1693
    vsp = importlib.util.spec_from_file_location("vt", ROOT / "scripts/verified_tables.py"); V = importlib.util.module_from_spec(vsp); vsp.loader.exec_module(V)
    S = pd.read_csv(TAB / "step_ck_sources3.csv", dtype=str, keep_default_na=False)
    changed = {Path(f).name for f, h in S[["file", "指紋"]].values if not (ROOT / f).is_file() or V.sha((ROOT / f).read_bytes()) != h}
    T = pd.read_csv(HERE / "TABLE_SOURCES.csv", dtype=str, keep_default_na=False)
    T = T[T.source != ""].assign(stem=lambda x: x.source.str.replace(r"^.*/|\.csv(\.gz)?$", "", regex=True))
    stale_src = {s for s, h in T[["source", "sha256"]].drop_duplicates().values if not (ROOT / s).is_file() or hashlib.sha256((ROOT / s).read_bytes()).hexdigest() != h}
    P = pd.read_csv(TAB / "step_ck_plan3.csv", comment="#", dtype=str, keep_default_na=False)
    found = scan(); outputs = {"step_sd_sources", "step_sd_similar", "step_fm_bands"}          # この道具と、後で出す物
    stems = [re.sub(r"^.*/|\.csv(\.gz)?$", "", f) for f in S.file if "/v7_scenes/tables/step_" in f] + MORE
    stems += [x for k in ("count", "after", "build", "check") for x in sorted(found[k])] + sorted(set(T.stem))
    stems += sorted(NOTE)
    stems = [x for x in dict.fromkeys(stems) if x not in outputs]

    # ---- 印の表(royal_count.marks_table が読む step_ee_marks2)を dw7 の値段で計算し直す
    M = rd(TAB / "step_ee_marks2.csv.gz").set_index("id")
    I3 = rd(TAB / "step_ck_items3.csv.gz").set_index("id"); k = live; assert not len(k.difference(M.index)) and not len(k.difference(I3.index))
    m = M.loc[k]; s = pd.Series(np.where(D.loc[k, "向き"] == "買い", 1, -1), k); E, St, Tp = (num(D.loc[k, c]) for c in ("入る値段", "損切り", "利確")); sp = num(m["差_pips"])
    risk, gain = s * (E - St) * 100, s * (Tp - E) * 100; yn = lambda v: pd.Series(np.where(v, "○", "×"), k)
    e2 = rd(TAB / "step_bj_e2.csv.gz").set_index("id"); pre = rd(TAB / "step_bj_pre.csv.gz").set_index("id"); line = D.loc[k, "形"] == "e2"
    inner, t7 = pd.Series("対象外", k), pd.Series("対象外", k)
    for i in k[line]:
        inner[i] = "○" if s[i] * (St[i] - float(e2.at[i, "e2_bottom_px"])) > 1e-9 else "×"
        v = pre.at[i, "target_t7"]
        if v != "": t7[i] = "○" if s[i] * (float(v) - E[i]) * 100 < 2 * risk[i] - 1e-9 else "×"
    bid, ask = E - np.where(s > 0, sp / 100, 0), E + np.where(s < 0, sp / 100, 0)
    want = {"損切りが手数料の3倍に足りない": yn(risk < 3 * sp - 1e-9), "利確100pips超": yn(gain.round(1) > 100), "スプレッドで2倍を割る": yn(gain - sp < 2 * (risk + sp) - 1e-9),
            "入った瞬間に損切りの外": pd.Series(np.where(np.where(s > 0, bid <= St + 1e-9, ask >= St - 1e-9), "○", ""), k), "損切りが直前の底の内側": inner, "キリ番なら2倍に足りない": t7}
    marks_bad = {c: int((w != m[c]).sum()) for c, w in want.items()}
    marks_bad |= {"根拠の数(items3)": int((m["根拠の数"] != I3.loc[k, "axis_n"]).sum()), "K38_name(items3)": int((m["K38_name"] != I3.loc[k, "K38_name"]).sum()), "K48_all8(items3)": int((m["K48_all8"] != I3.loc[k, "K48"]).sum())}
    # ---- ほかの計算し直し
    extra = {}
    f = rd(TAB / "step_fc2_cols.csv.gz").set_index("id").loc[D.index]
    sa = np.where(D["向き"] == "買い", 1, -1)
    extra["step_fc2_cols"] = f"K53_外へpips を dw7 の損切りで計算し直して違う行 {int(((num(f['K53_外へpips']) - 100 * sa * (num(f['K53_線']) - num(D['損切り']))).abs() > .01).sum())}"
    for n in ("step_tr3_cols", "step_fr_cols", "step_tr_k57"):
        t = rd(TAB / f"{n}.csv.gz").set_index("id"); j = t.index.intersection(D.index); px, dp = num(t.loc[j, "K57_近い線の値段"]), num(t.loc[j, "K57_差pips"]); ok = px.notna() & dp.notna()
        extra[n] = f"K57_差pips を dw7 の利確で照らした {int(ok.sum())} 行・合わない {int((((100 * (px - num(D.loc[j, '利確']))).abs() - dp.abs()).abs()[ok] > .06).sum())}"
    base = num(rd(TAB / "step_ee_line.csv.gz").set_index("id")["入る時の値段"])
    for n, c in (("step_d65_lines", "線の値段_入る時"), ("step_bs_line", "line_at_entry"), ("step_bj_e2", "e2_line_px")):
        x = num(rd(find(n)).set_index("id")[c]); j = base.index.intersection(x.index).intersection(live)
        extra[n] = f"線の値段を step_ee_line と照らした {len(j)} 行・違う {int(((base[j] - x[j]).abs() > 6e-4).sum())}"
    w = rd(TAB / "step_de_ways.csv.gz"); w = pd.concat([w[["id", "words5"]], rd(TAB / "step_eb2_new_mats.csv.gz")[["id", "words5"]]])
    rows = []
    for stem in stems:
        p = find(stem)
        if p is None: rows.append(dict(表=stem, 区分="使っていない", 理由="表が無い")); continue
        if p.suffix == ".npz":
            z = np.load(p); ids = pd.Index([str(x) for x in z["ids"]]); t = pd.DataFrame(dict(id=ids))
        else: t = rd(p)
        idc = next((c for c in ("id", "今のid") if c in t), None); lack = None; diffs, labels = [], []
        if idc:
            ids = pd.Index(t[idc]); lack = len(mainid.difference(ids))
            if not ids.duplicated().any():
                u = t.set_index(idc); j = u.index.intersection(D.index); u, d = u.loc[j], D.loc[j]
                for c, ref in (("向き", "向き"), ("入る時刻_utc", "入る時刻_utc"), ("入る値段", "入る値段"), ("損切り", "損切り"), ("利確", "利確"), ("組_合わせ", "組_合わせ"), ("数える組", "組_合わせ"), ("組_三角だけ", "組_三角だけ"), ("e2_px", "入る値段"), ("e2_t", "入る時刻_utc"), ("形", "形")):
                    if c not in u or (stem == "step_tw4_plans" and c == "形"): continue
                    x, y = u[c], d[ref]; on = x != ""
                    if c.startswith("e2_"): on &= d["形"] == "e2"
                    if ref in ("入る値段", "損切り", "利確"): bad = (num(x) - num(y)).abs() > 5e-4
                    elif ref == "入る時刻_utc": bad = x.str[:16].str.replace(" ", "T") != y.str[:16]
                    else: bad = x != y
                    bad &= on; n = int(bad.sum())
                    if not n: continue
                    if c == "形": labels.append(f"形の書き方が違う {n}"); continue
                    diffs.append(f"{c} {n}(主・重ね {int(bad[bad.index.isin(live)].sum())})")
        if stem == "step_rc2_forms" or stem == "step_rc3_s6h":
            diffs = []
            for fm, g in t.groupby("形"):
                g = g.set_index("id"); d = D.loc[g.index]
                n = {c: int(((num(g[c]) - num(d[c])).abs() > 5e-4).sum()) for c in ("入る値段", "損切り", "利確")}
                labels.append(f"{fm}(わざと変える形): " + "・".join(f"{c}{v}" for c, v in n.items() if v))
        wr, mains = writers(stem); base_name = BASE.get(stem) or ("自動(作ったプログラムに出る名前。読んで確かめていない): " + "・".join(mains) if mains else "確かめていない(作ったプログラムに主の表の名前が無い)")
        cols = T[T.stem == stem]; kcols = sorted(set(cols.column))
        pr = P[(P["元の表"] == stem) | (P["上書きの表"] == stem)]; why = P[(P["理由の表"] == stem) | (P["内訳の表"] == stem)]
        via = sorted({r["項目"] for r in pr.to_dict("records") if r["項目"] not in ("土台", "行") and r["項目"] in set(T[T.stem == "step_ck_made"].column)})
        cnt, aft, bld, chk_ = (found[x].get(stem, set()) for x in ("count", "after", "build", "check"))
        into = []
        if kcols: into.append(f"列が step_ck_items3 に写してある: {' '.join(kcols[:10])}{' ほか' if len(kcols) > 10 else ''}")
        if via: into.append(f"step_ck_made の元: {' '.join(via[:10])}{' ほか' if len(via) > 10 else ''}")
        if not into and (len(pr) or len(why) or stem in " ".join(S.file)): into.append("つなぎ step_ck_join3.py が読む(理由の文・内訳・前の回の列)")
        if cnt: kind, why_, where = "数える1回に効く", f"{ENTRY} の数えの中で呼ばれる所が読む", cnt
        elif aft: kind, why_, where = "数えた後の比べだけに効く", "数えた後に動かす道具が読む(royal_count からは呼ばれない)", aft
        elif bld or into: kind, why_, where = "作る時だけ", "ほかの表を作る時に読む。数える時は読まない", bld
        else: kind, why_, where = "使っていない", ("点検か絵の命令だけが開く" if chk_ else "読む所が見つからない"), chk_
        if stem in ONLY: kind, why_ = ONLY[stem]
        reason = [why_] + into + ([NOTE[stem]] if stem in NOTE else [])
        if stem in extra: reason.append(extra[stem])
        if labels: reason.append("、".join(labels))
        if diffs: reason.append("古い主の表の値の列がある(値段・組は step_dw7_main から取る)")
        if idc and lack: reason.append(f"主に無い id は線 {len(mainid[~mainid.str.endswith('_cf')].difference(t[idc]))}・三角 {len(mainid[mainid.str.endswith('_cf')].difference(t[idc]))}(線だけ・三角だけ・一部の行だけの表は作りどおり)")
        if p.name in changed: reason.append("つないだ時の指紋と今の中身が違う")
        if any(x.endswith("/" + p.name) for x in stale_src): reason.append("TABLE_SOURCES の指紋と違う")
        if stem == "step_ee_marks2": reason.append("dw7 の値段で印を計算し直して違う主・重ねの行: " + ("・".join(f"{c} {n}" for c, n in marks_bad.items() if n) or "0"))
        if stem == "step_ck_items3" and V.sha(p.read_bytes()) not in (ROOT / "docs/research/VERIFIED_TABLES.csv").read_text(encoding="utf-8"): reason.append("指紋が控えのどれとも違う")
        rows.append(dict(表=p.name, 区分=kind, 理由="。".join(x for x in reason if x), 読む所=places(where) or ("step_ck_join3.py" if into else ""), 作ったプログラム="・".join(wr[:4]) or "見つからない(名前を変数で作る)", 元の主の表=base_name, 行数=len(t),
                         足りない主のid数="id の列が無い" if lack is None else lack, 値の違う行数と列="; ".join(diffs) or ("照らせる列は同じ" if idc else "照らせる列が無い")))
    if not (TAB / "royal1_frozen.csv").exists(): rows.append(dict(表="royal1_frozen.csv", 区分="数える1回に効く", 理由="数える前に作る封の表。まだ無い", 読む所="royal_count.py(FROZEN)"))
    X = pd.DataFrame(rows); X.to_csv(OUT, index=False, encoding="utf-8")
    print(len(X), "表 ->", OUT); print(X["区分"].value_counts().to_string()); print("印", marks_bad); print(extra); print("指紋違い", sorted(changed), sorted(stale_src))
    assert "step_royal" not in " ".join(stems); print("封の表 royal1_frozen.csv:", "ある" if (TAB / "royal1_frozen.csv").exists() else "まだ無い", "/ LOOKED.csv に無い主・重ね", len(live.difference(rd(HERE / "LOOKED.csv")["name"])))


if __name__ == "__main__":
    main()
