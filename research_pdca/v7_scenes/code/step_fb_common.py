"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB の共通の読み込み。勝ち負けは読まない。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; CODE = HERE / "code"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/fb")


def load(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


J = load("fbj", "step_ck_join3.py")
DN = load("fbdn", "step_dn_cols.py")
read, np, pd = DN.read, DN.np, DN.pd
OK, NG, NA, WAIT = "○", "×", "対象外", "まだ"
CLEAR = ("はっきり抜けた", "抜けた後に線へ戻った", "戻って返した")
CAND = ("次の足待ち", "終値で抜けた")


def tab(name):
    return J.load(TAB, name)


def main_rows():
    M = tab("step_dw6_main"); assert M["入る時刻_utc"].max() < "2024-02-01"; return M


def tfs():
    """id -> 場面の足(items45 の tf)。三角は型の足。"""
    it = pd.concat([pd.read_csv(TAB / f"items45_{p}.csv.gz", comment="#", dtype=str, keep_default_na=False, usecols=["id", "tf"]) for p in ("halfyear", "2y_extra")]).set_index("id").tf.to_dict()
    bl = pd.read_csv(TAB / "step_bl_tri.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id").tf.to_dict()
    it.update(bl); it.update({k + "_cf": v for k, v in bl.items()})
    return it


def when(r):
    return np.datetime64(r["入る時刻_utc"][:16], "ns"), (1 if r["向き"] == "買い" else -1)


def flat_name(U, Dn):
    """step_bu_neck.flat_name と同じ名前の付け方(平ら = 2点の差が型の高さの10%以内)。"""
    left = max(U[0], Dn[0]); H = read.v6h.at(U, left) - read.v6h.at(Dn, left)
    if not H > 0: return "高さが出ない"
    u, v = (0 if abs(ln[3] * (ln[2] - ln[0])) <= .1 * H + 1e-9 else 1 if ln[3] > 0 else -1 for ln in (U, Dn))
    return {(0, 1): "上昇三角", (-1, 0): "下降三角", (-1, 1): "対称三角", (1, 1): "上昇ウェッジ", (-1, -1): "下降ウェッジ",
            (0, 0): "両方平ら(三角でない)", (0, -1): "広がる(型でない)", (1, 0): "広がる(型でない)", (1, -1): "広がる(型でない)"}[(u, v)]


def isline(name):
    return name.endswith(("ウェッジ", "三角", "フラッグ")) and name != "両方平ら(三角でない)"


def pattern_lines(d, T, tf):
    """step_ck_pb(step_bi2.k38 → step_bu_neck.flat_name → step_bm3_inputs.line_pattern)と同じ2本と名前。
    型があれば型の2本、無ければ斜めの線の上下1本ずつで幅が75%以下に狭くなる組。-> (名前, 上の線の項目, 下の線の項目) か (名前, None, None)"""
    q = read.pattern(d, T, tf)
    L = dict(upper=[], lower=[]) if q["name"] != "なし" else read.slants(d, T, tf)
    read.add_pattern_lines(d, T, tf, L, q)
    if not (L["upper"] and L["lower"]): return "", None, None
    u, l = L["upper"][0], L["lower"][0]
    if "フラッグ" in q["name"]: return q["name"], u, l
    if q["name"] == "なし":
        a, b = u["ln"], l["ln"]; left = max(a[0], b[0]); n = d.n_at(tf, T)
        w0 = read.v6h.at(a, left) - read.v6h.at(b, left); wn = read.v6h.at(a, n) - read.v6h.at(b, n)
        if not (w0 > 0 and wn <= .75 * w0 + 1e-9): return "", None, None
    return flat_name(u["ln"], l["ln"]), u, l
