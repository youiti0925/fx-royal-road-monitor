"""実験・観測専用 / READY通知不可 / 売買未使用。手順FY: 項目ごとに ○2・×2 の場面を 1 枚の絵にする(45 項目の最後の確かめ用の道具)。
勝ち負けは読まない。足は入る時刻までに閉じた物だけ。軸と印は日本時間。場面は主の行から sha256(種|項目|id)の小さい順(前に見た場面は後回し。FINAL32 と確かめに使った12行は除く)。
python3 -B code/step_fy_pics.py --plan K01 K09 ...   (つなぐ設定 step_ck_plan3 の元の列で試す。名前は TRY_)
python3 -B code/step_fy_pics.py K01 ... / all         (本番: step_ck_items3)
python3 -B code/step_fy_pics.py --plan --fake 下書きのフォルダ   (にせの行で全部の描き方が落ちないか)"""
import ast
import hashlib
import importlib.util
import io
import re
import sys
import textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate as PG


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


DB = _load("fy_db", "step_db_tri.py"); np, pd = DB.np, DB.pd
J3 = _load("fy_j3", "step_ck_join3.py")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image
for _f in fm.findSystemFonts():
    if "gothic" in _f.lower() or "cjk" in _f.lower():
        fm.fontManager.addfont(_f); plt.rcParams["font.family"] = fm.FontProperties(fname=_f).get_name(); break

SEED = 20270133
ITEMS = "K01 K02 K03 K05 K06 K07 K08 K09 K10 K13 K14 K15 K17 K18 K20 K22 K23 K24 K25 K27 K28 K29 K30 K31 K33 K34 K36 K38 K39 K40 K41 K42 K43 K44 K45 K47 K48 K49 K50 K52 K53 K54 K56 K57 K59".split()
NO_NG = "K02 K07 K13 K17 K28 K44 K52 K54 K56".split()
TEXT_ONLY = "K01 K02 K03 K05 K07 K13 K44 K45 K47 K48 K49 K50 K52 K54 K59".split()          # 字が主。足は位置を見るための小さい絵
TFJ = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足", "D": "日足", "W": "週足"}
rd = lambda name: J3.load(TAB, name)
yen = re.compile(r"(?<![\d.])(1[0-9]{2}\.\d{1,3})(?![\d])")
iso = re.compile(r"20\d\d-\d\d-\d\d[T ]\d\d:\d\d")

# 項目ごとの描き方: tf=足 / px=値段の列(表, 列, 名前) / t=時刻の列 / val=横に字で出す列(表, [列]) / parse=理由の文の値段も線にする
def S(tf="M5", px=(), t=(), val=(), parse=True, span=120):
    return dict(tf=tf, px=list(px), t=list(t), val=list(val), parse=parse, span=span)


SPEC = {
    "K01": S("H1", val=[("step_k47_facts", "K01_金利 K01_中銀 K01_通貨の強さ K01_リスク K01_味方の数 K01_逆の数".split())], parse=False),
    "K02": S("H1", parse=False), "K03": S("M15", val=[("step_dw6_k03", "K03_前 K03_発表だけ K03_発表とFOMC会見".split())], parse=False), "K05": S("H1", parse=False),
    "K06": S("H1", val=[("step_fa_cols", "K06_下げATR K06_上げATR".split())], parse=False, span=72), "K07": S("D", parse=False), "K08": S("D", val=[("step_k47_facts", "日_流れ 日_形 4時間_流れ 4時間_形".split())], parse=False),
    "K09": S("H4", px=[("step_fa2_cols", "K09_main_届いた値段", "届いた線")], val=[("step_fa2_cols", "K09_main_届いた物 K09_前は帯だけ".split())], parse=False, span=100),
    "K10": S("D", px=[("step_dw6_k10", "K10_壁", "手前の壁")], val=[("step_dw6_k10", "K10_壁の種類 K10_壁の日付 K10_距離pips K10_距離ATR".split())], parse=False),
    "K13": S("H1", parse=False),
    "K14": S("@K14_足", px=[("step_fa2_cols", "K14_main_値段", "押し安値/戻り高値")], t=[("step_fa2_cols", "K14_main_山谷の足", "その山谷の足"), ("step_fa2_cols", "K14_main_割った足", "終値で抜けた足")],
             val=[("step_fa2_cols", "K14_足 K14_足の決め方 K14_抜けた幅pips".split())], parse=False),
    "K15": S("H4", parse=False), "K17": S("@tf"), "K18": S("@tf"), "K20": S("@tf", val=[("step_fc_cols", "K20_k28 K20_k28_理由".split())]),
    "K22": S("@tf"), "K23": S("H1", val=[("step_cz_k23", "a_px a_n d_px d_n dist_atr".split())]),
    "K24": S("M5", t=[("step_fd_cols", "K24_start_t", "戻りの始まり"), ("step_fd_cols", "K24_bar_t", "返した足"), ("step_fd_cols", "K24_dec_t", "抜けを確かめた足")]),
    "K25": S("@K25足", parse=False, val=[("step_fa_cols", "K25_from K25_state K25_抜けの時刻".split())]),
    "K27": S("@tf", t=[("step_fo_cols", "K27_抜けた足", "抜けた足")], val=[("step_fo_cols", "K27_値幅の比 K27_値幅が縮んだ K27_線の向こうに注文 K27_上の足と同じ向き K27_step10".split())]),
    "K28": S("@tf", t=[("step_fd_cols", "k28_out_t", "線の外へ出た足"), ("step_fd_cols", "k28_dec_t", "状態を決めた足")], val=[("step_fd_cols", "k28_gap_pips k28_gap_atr".split())]),
    "K29": S("H4"), "K30": S("H4"),
    "K31": S("H4", val=[("step_fa2_cols", ["K31_端"])], parse=False, span=120),
    "K33": S("@tf", t=[("step_dt_k33", "抜けた足_外へ出た", "抜けた足"), ("step_dt_k33", "抜けた足_決めた", "決めた足")], px=[("step_dt_k33", "首", "首の線")], val=[("step_dt_k33", "型 型の足 抜け幅_pips 抜け幅_ATR 状態".split())]),
    "K34": S("@tf"), "K36": S("@K36足", px=[("step_ea_k36", "band_lo", "帯の下"), ("step_ea_k36", "band_hi", "帯の上")], val=[("step_ea_k36", "band_tf 出入り_全部 回_数えた".split())]),
    "K38": S("@tf", parse=False), "K39": S("@tf"),
    "K40": S("@K40足", px=[("step_fg_k40", "線の値段", "支えの線"), ("step_fg_k40", "帯_下", "帯の下"), ("step_fg_k40", "帯_上", "帯の上")], t=[("step_fg_k40", "足の時刻", "反転の足")],
             val=[("step_fg_k40", "足の分足 足の種類 帯の名前 先からの距離_pips".split())], parse=False),
    "K41": S("M5", t=[("step_fd_cols", "K41_bar_t", "数えた足")], val=[("step_fd_cols", "K41_source K41_name K41_本数 K41_ひげ対実体".split())]),
    "K42": S("M5", t=[("step_fo_cols", "K42_確認の足の時刻", "確認の足"), ("step_fo_cols", "K42_戻った足", "線へ戻った足"), ("step_fo_cols", "K27_抜けた足", "抜けた足")]),
    "K43": S("M5"), "K44": S("H1", parse=False), "K45": S("H1", parse=False),
    "K47": S("M15", val=[("step_k47_facts", ["K47_上の逆", "逆の足"])], parse=False), "K48": S("M15", parse=False), "K49": S("M15", parse=False), "K50": S("M15", parse=False),
    "K52": S("M5", parse=False), "K53": S("M5", px=[("step_fc2_cols", "K53_線", "損切りが越える線")], val=[("step_fc2_cols", "K53_外へpips K53_要るpips K53_線の種類".split())]),
    "K54": S("M5", parse=False), "K56": S("M5", parse=False),
    "K57": S("H4", val=[("step_fr_cols", "K57_近い線の種類 K57_近い線の値段 K57_差pips K57_線の側 K57_近い線の抜け".split())], span=150),
    "K59": S("M15", parse=False),
}
assert set(SPEC) == set(ITEMS) and len(ITEMS) == 45
jst = lambda t: str(np.datetime64(str(t)[:16].replace(" ", "T"), "m") + np.timedelta64(9, "h"))[5:16].replace("T", " ")


# 理由の文の列の名前・英語を読める言葉に(画面だけ。表の文は変えない)
WORDS = [("no_change", "変更なし"), ("tightening_step", "引き締めへ一歩"), ("easing_kept", "緩和を続ける"), (" hike ", " 利上げ "), (" cut ", " 利下げ "), (" hold ", " 据え置き ")]
TFW = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足", "D": "日足"}
HOW = {"K25_fix": "調べ方A", "K25_line": "調べ方B(型の線)"}
K25RE = re.compile(r"(K25_fix|K25_line)=([○×])\(足=(M5|M15|H1|H4)、形=([^、]*)、(?:状態=([^、]*)、)?線 上([\d.]*)・下([\d.]*)\)")



def human(k, why):
    def k25(m):
        vals = f"入る時の値段は 上の線 {m[6]}・下の線 {m[7]}" if m[6] or m[7] else "上下の線の値段は無い"
        return (f"{HOW[m[1]]}: {TFW[m[3]]}、形の名前={m[4] or '付けていない'}{'、状態=' + m[5] if m[5] else ''}。{vals}。"
                f"→ {'三角やくさびの中ではない(○)' if m[2] == '○' else '三角やくさびの中にいる(×)'}")
    why = K25RE.sub(k25, why)
    for a, b in WORDS: why = why.replace(a, b)
    why = re.sub(r"(\d+)bp", r"\1bp(0.01%きざみ)", why)
    why = re.sub(r"(?<![A-Za-z_])(M15|M5|H1|H4)(?![A-Za-z0-9_])", lambda m: TFW[m[1]], why)
    return why


# 絵に字で出す列(ここに無い列は出さない)
LABEL = {"K01_金利": "金利", "K01_中銀": "中央銀行の姿勢", "K01_通貨の強さ": "通貨の強さ", "K01_リスク": "リスクの向き", "K01_味方の数": "味方の数", "K01_逆の数": "逆の数",
         "K06_下げATR": "直近の下げ(4時間足の値幅の何本分)", "K06_上げATR": "直近の上げ(4時間足の値幅の何本分)", "日_流れ": "日足の流れ", "日_形": "日足の形", "4時間_流れ": "4時間足の流れ", "4時間_形": "4時間足の形",
         "K09_main_届いた物": "届いた物", "K10_壁の種類": "手前の壁", "K10_壁の日付": "壁の日付", "K10_距離pips": "壁まで(pips)", "K14_足": "見た足", "K14_抜けた幅pips": "線から出た幅(pips。負は手前)",
         "a_n": "後ろの線で止まった回数", "d_n": "前の線で止まった回数", "dist_atr": "前の線まで(1時間足の値幅の何倍)", "K25_state": "形の状態",
         "K27_値幅の比": "抜ける前10本の値幅÷その前の10本", "K27_値幅が縮んだ": "値幅が縮んだ", "K27_線の向こうに注文": "線の向こうに注文がありそう", "K27_上の足と同じ向き": "上の足と同じ向き",
         "k28_gap_pips": "抜けた足の終値が線から出た幅(pips)", "k28_gap_atr": "同じ幅(5分足の値幅の何倍)", "型": "型", "型の足": "型の足", "抜け幅_pips": "抜けた幅(pips)", "状態": "今の状態",
         "band_tf": "帯の足", "回_数えた": "数えた回数", "K38_name": "型の名前", "足の分足": "反転の足を見た足", "足の種類": "反転の足の形", "帯の名前": "支えの名前", "先からの距離_pips": "波の先からの距離(pips)",
         "K41_name": "足の形", "K41_本数": "型に当たる足の本数", "K41_ひげ対実体": "ひげ÷実体", "K47_上の逆": "上の足に逆向きがある", "逆の足": "逆向きの足",
         "K53_外へpips": "損切りが線の外へ出た幅(pips)", "K53_要るpips": "要る幅(pips)", "K53_線の種類": "線の種類", "K57_近い線の種類": "近い線", "K57_近い線の値段": "その値段", "K57_差pips": "利確との差(pips)", "K57_線の側": "位置"}
SCENE_LINE = "K17 K18 K20 K22 K27 K28 K42 K43".split()
NO_WORDS = "(この行の理由は、まだ人の言葉になっていない)"


def plain(t):
    """画面の字からプログラム・表の名前と置き場を消す。"""
    for _ in range(3): t = re.sub(r"[((][^()()]*(?:\.py|\.csv|step_|v7_scenes)[^()()]*[))]", "", t)
    t = re.sub(r"[((]?[A-Za-z0-9_./]*(?:step_|v7_scenes|\.py|\.csv)[A-Za-z0-9_.:/]*[))]?", "", t)
    return re.sub(r"\s+([/。、])", r"\1", t).strip(" /・、")


SHAPE = re.compile(r"見る型=([^((]+)[((](M5|M15|H1|H4)足[))] (山|底|線の点) ((?:\d\d-\d\d \d\d:\d\d \d+\.\d+・?)+)")


def clean(t):
    """出どころの表の名前・列の名前・記号だけの字を画面から外す。"""
    t = re.sub(r"\{.*?(\}|$)", "", t)
    t = re.sub(r"step_[A-Za-z0-9_]+(\.csv(\.gz)?)?(\s*\+\s*step_[A-Za-z0-9_]+(\.csv(\.gz)?)?)*(\s*の\s*[A-Za-z0-9_]+)?(\([^)]*\))?", "", t)
    t = re.sub(r"\((k\d+|step[^)]*)\)", "", t)
    t = re.sub(r"K\d\d_[A-Za-z0-9_]+(=)?", "", t).strip(" :/、。")
    return "" if re.fullmatch(r"[\d\s/.\-:()=○×]*", t) else t


class Tool:
    def __init__(self, plan):
        self.plan_mode = plan; self.d = DB.A.load()[2]; self.B = rd("step_dw7_main").set_index("id")
        self.P = J3.plan(TAB); self.cache = {}
        if not plan: self.I3 = rd("step_ck_items3"); assert self.I3 is not None, "つないだ後の表 step_ck_items3 がまだ無い(--plan で試す)"; self.I3 = self.I3.set_index("id")
        b = rd("step_bm_items"); self.tf = dict(zip(b.id, b.tf))
        t = rd("step_db_tri_both"); self.tf.update({k + "_cf": v for k, v in zip(t.id, t.tf)})
        txt = (HERE / "FINAL32.md").read_text(encoding="utf-8"); ban = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", txt)); assert len(ban) >= 32
        ban |= set(rd("step_bj_used_for_check").id); self.ban = ban | {i + "_cf" for i in ban}
        self.seen = set(rd("step_fr4_cover")["場面"])
        w = rd("step_wd_words"); self.words = {} if w is None else {(r["id"], r["項目"]): (r["理由_言葉"], r["答え"]) for r in w.to_dict("records")}
        self.I = _load("fy_ba", "step_ba_table.py").M.I; self.ck = None; self.sc = {}
        self.names = {}                                      # 三角・ウェッジの新しい名前(step_fs8_names。○× は変わらない)
        t = rd("step_fs8_names")
        for r in ([] if t is None else t.to_dict("records")):
            if r["前の名前"] and r["新しい名前"]: self.names.setdefault((r["id"], r["型を見る項目"][:3]), {})[r["前の名前"]] = r["新しい名前"]
        tree = ast.parse((HERE / "code/check_fixed_defects_by_designer.py").read_text(encoding="utf-8"))
        self.onesided = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ONESIDED")

    def table(self, name):
        if name not in self.cache:
            parts = [rd(n) for n in name.split("+")]; t = None if any(p is None for p in parts) else pd.concat(parts)
            self.cache[name] = None if t is None else t
        return self.cache[name]

    def cell(self, name, i, col, item=None):
        t = self.table(name)
        if t is None or col not in t.columns: return ""
        key = (name, item)
        if key not in self.cache:
            s = t
            for long in ("item", "項目"):
                if long in s.columns and item: s = s[s[long] == item]
            self.cache[key] = s.drop_duplicates("id").set_index("id")
        s = self.cache[key]
        return str(s.at[i, col]) if i in s.index else ""

    def answers(self, k):
        """-> {id: (答え, 理由)}"""
        if not self.plan_mode:
            return {i: (a, w) for i, a, w in zip(self.I3.index, self.I3[k], self.I3[f"{k}_理由"] if f"{k}_理由" in self.I3 else [""] * len(self.I3))}
        out = {}
        for p in (x for x in self.P if x["項目"] == k and x["種類"] == "答え"):
            src = p["元の表"]; why_tab = p["理由の表"]
            if k in ("K33", "K34", "K38", "K39") and rd("step_fs6_cols") is not None: src = src.replace("step_fs4_cols", "step_fs6_cols"); why_tab = why_tab.replace("step_fs4_cols", "step_fs6_cols")
            ids = self.B.index[self.B["形"] == p["形"]]; t = self.table(src).drop_duplicates("id").set_index("id", drop=False)
            if p["絞り"]: c, v = p["絞り"].split("="); t = t[t[c] == v]
            if p["鍵の直し"]: t = t.set_axis(t.id + p["鍵の直し"].lstrip("+"))
            u = self.table(p["上書きの表"]).drop_duplicates("id").set_index("id") if p["上書きの表"] else None; R = J3.rules_of(p["上書きの規則"]) if u is not None else {}
            for i in ids:
                if i not in t.index: continue
                a = t.at[i, p["列"]]
                if u is not None and i in u.index: a = R.get(a, {}).get(u.at[i, p["上書きの列"]], a)
                name = why_tab; why = ""
                if name and p["理由の列"]: why = " / ".join(x for x in (self.cell(name, i, c, k) for c in p["理由の列"].split("+")) if x)
                out[i] = (a, why)
        return out

    def pick(self, k, ans):
        order = lambda ids: sorted(ids, key=lambda i: (i in self.seen, hashlib.sha256(f"{SEED}|{k}|{i}".encode()).hexdigest()))
        ok_ids = [i for i in ans if i in self.B.index and i not in self.ban]
        main = [i for i in ok_ids if self.B.at[i, "組_合わせ"] == "主"]
        ok = order([i for i in main if ans[i][0] == "○"]); ng = order([i for i in main if ans[i][0] == "×"]); rest = order([i for i in main if ans[i][0] not in ("○", "×")])
        note = ""
        if ng:
            got = ok[:2] + ng[:2] + (rest[:2 - len(ng[:2])] if len(ng) < 2 else [])
            if len(got) < 4: got += [i for i in ok[2:] + ng[2:] + rest if i not in got][:4 - len(got)]
        elif k in NO_NG:
            other = order([i for i in ok_ids if ans[i][0] == "×"])
            got = ok[:4] + other[:1]
            why = []
            t = self.table("step_rh2_one_answer")
            if t is not None:
                why = list(dict.fromkeys(re.sub(r"^[^:]*:\s*", "", r) for r in t[t["column"] == k]["one_answer_reason"]))[:1]
            why = why[0] if why else self.onesided.get(k, "理由の記録が無い")
            note = f"主に × が 1 行も無い。なぜ出ないか: {why}" + ("" if other else " 主でない行にも × の例は無い。")
        else:
            got = ok[:2] + rest[:2]; note = f"主に × が無い(答えの数: ○{len(ok)}・ほか{len(rest)})。代わりに まだ/対象外 を出す。"
        return got, note

    def rename(self, i, k, text):
        keys = {"K25": ("K25",), "K38": ("場面の", "見る型"), "K33": ("見る型",), "K34": ("見る型",), "K39": ("見る型",)}.get(k, ())
        m = {}
        for key in keys: m.update(self.names.get((i, key), {}))
        return re.sub("|".join(map(re.escape, sorted(m, key=len, reverse=True))), lambda q: m[q[0]], text) if m else text

    # ---- 場面の線(答えを作った線) ----
    def scene_line(self, i):
        """-> dict(tf, ln=(a, 値段, b, 傾き, ..), e) / None。線の行は step_bi_table.setup(今の作りの入口)の行の線、三角の行は step_bl_tri の2点。"""
        if i in self.sc: return self.sc[i]
        m = self.B.loc[i]; sg = 1 if m["向き"] == "買い" else -1; out = None
        if m["形"] == "e2":
            if self.ck is None:
                self.ck = _load("fy_ck", "step_ck_build.py"); self.C = self.ck.context(); BI = self.ck.BI

                def f(C, i_, T_s): return BI.setup(C["d"], dict(src=C["src"][i_], time_utc=T_s, side=C["it"].loc[i_].side))
                self.setup = self.ck.keyed(2)(f)
            s = self.setup(self.C, i, m["入る時刻_utc"][:16]); e = s["xl"]["given"][0]
            if e is not None: out = dict(tf=s["line_tf"], ln=e["ln"], e=e, base=s["tf"], x=s["xl"])
            else: out = dict(tf=None, ln=None, e=None, base=s["tf"], x=s["xl"])
        else:
            D = DB; y = rd("step_bl_tri").set_index("id", drop=False).loc[i.replace("_cf", "")]
            out = dict(tf=y.tf, ln=D.line(self.d, y, "upper" if sg > 0 else "lower"), e=None, base=y.tf, x=None)
        self.sc[i] = out
        return out

    def item_lines(self, k, i, a, why, T, sg):
        """-> (斜めの線 [(足, ln, 色, 太さ, 名前)], 平らな線 [(値段, 名前, 太い)], 時刻 [(t, 名前)], 注 [])"""
        sl, flat, times, notes = [], [], [], []
        if k == "K23":
            for t_ in ("step_cz_k23", "step_cz_k23_add"):
                if rd(t_) is None: continue
                for key, lab in (("a", "後ろの線"), ("d", "前の線")):
                    v, cnt = self.cell(t_, i, f"{key}_px"), self.cell(t_, i, f"{key}_n")
                    if v and not any(q[1].startswith(lab) for q in flat): flat.append((float(v), f"{lab}(止まり{cnt}回)", True))
            notes.append("帯の幅は表に無いので線だけ描く" if flat else "近い線が無い(表に線の値段が無い)")
            return sl, flat, times, notes
        if k not in SCENE_LINE: return sl, flat, times, notes
        L = self.scene_line(i); end_of = lambda tf: np.asarray(self.d.end[tf], "datetime64[ns]")
        if k == "K20":
            t_ = "step_dq2_k20_tri" if i.endswith("_cf") else "step_dq2_k20"
            t1, p1, t2, p2 = (self.cell(t_, i, c) for c in ("端1_t", "端1", "端2_t", "端2"))
            if iso.match(t1) and iso.match(t2):
                tf = {"5分足": "M5", "15分足": "M15"}.get(self.cell(t_, i, "線の足"), self.cell(t_, i, "線の足")) or L["base"]
                ia, ib = (int(np.searchsorted(end_of(tf), np.datetime64(v[:16].replace(" ", "T"), "ns"), "left")) for v in (t1, t2))
                sl.append((tf, (ia, float(p1), ib, (float(p2) - float(p1)) / (ib - ia)), "#c62828", 2.2, "条件だけで消えた線"))
                notes.append("赤い線=数えた線(条件だけで消えた、そばの線)。紫=場面の線")
            else: notes.append("そばに、条件だけで消えた線は無い")
        if k == "K22":
            tf = L["base"]
            if tf in ("M5", "M15"):
                read_ = DB.CY.read; q = read_.pattern(self.d, T, tf); S_ = read_.slants(self.d, T, tf); read_.add_pattern_lines(self.d, T, tf, S_, q)
                n = self.d.n_at(tf, T); n5 = self.d.n_at("M5", T); now = float(self.d.arr["M5"][3][n5 - 1]); A = float(self.d.X["atr"]["M5"][n5 - 1]); near = 0
                for e in S_["upper"] + S_["lower"]:
                    hit = abs(DB.CY.read.v6h.at(e["ln"], n) - now) / A <= 2 + 1e-9; near += hit
                    sl.append((tf, e["ln"], "#c62828" if hit else "#b39ddb", 2.2 if hit else .9, "今の値段の近くの線" if hit else ""))
                notes.append(f"斜めの線 {len(S_['upper']) + len(S_['lower'])}本。赤=今の値段の5分足の値幅2本分以内 {near}本" if near else "近い斜めの線が無い(5分足の値幅2本分以内)")
                if (near > 0) != (a == "○"): notes.append("注意: この引き直しは表の答えと合わない")
            return sl, flat, times, notes
        if L["ln"] is None: notes.append("場面の線が無い"); return sl, flat, times, notes
        tf, ln = L["tf"], L["ln"]; sl.append((tf, ln, "#6a1b9a", 2.2, "場面の線" if k in ("K17", "K18", "K20") else "抜けた線"))
        e = L["e"]
        m_ = re.search(r"(20\d\d-\d\d-\d\dT\d\d:\d\d)〜(20\d\d-\d\d-\d\dT\d\d:\d\d)", why)
        if m_ and e is not None:
            same = (str(e.get("a_t", ""))[:16], str(e.get("b_t", ""))[:16]) == (m_[1], m_[2])
            notes.append("線の両端の時刻は理由の文と同じ" if same else "注意: 描いた線の両端の時刻が理由の文と違う")
        if k in ("K27", "K28", "K42", "K43"):
            t = (e or {}).get("brk_t") or ""
            for tab, col in (("step_fo_cols", "K27_抜けた足"), ("step_fd_cols", "k28_out_t")):
                if not t: t = self.cell(tab, i, col)
            if iso.match(str(t)): times.append((np.datetime64(str(t)[:16].replace(" ", "T"), "ns"), "抜けた足"))
        if k == "K18" and e is not None and e.get("N") and tf in ("M5", "M15"):
            for q in self.I.owner_lines(self.d, tf, sg > 0, e["born"], e["N"])[1]:
                px = self.d.arr[tf][1 if sg > 0 else 2]
                sl.append((tf, (q["a"], float(px[q["a"]]), q["b"], sg * q["slope"]), "#bdbdbd", .8, ""))
            notes.append("灰色の線=同じ窓で引ける、ほかの線")
        return sl, flat, times, notes

    def forming(self, tf, T):
        """入る時刻より前に閉じた 1 分足だけで作る、作りかけの足。"""
        n = self.d.n_at(tf, T); e1 = np.asarray(self.d.end["M1"], "datetime64[ns]")
        i0 = int(np.searchsorted(e1, np.asarray(self.d.end[tf], "datetime64[ns]")[n - 1], "right")); i1 = int(np.searchsorted(e1, T, "right"))
        if i1 <= i0: return None
        o, h, l, c = self.d.arr["M1"]
        return float(o[i0]), float(h[i0:i1].max()), float(l[i0:i1].min()), float(c[i1 - 1])

    # ---- 足の決め方 ----
    def tf_of(self, spec, i, why):
        t = spec["tf"]
        if not t.startswith("@"): return t
        base = self.tf.get(i, "M5")
        if t == "@K14_足": v = self.cell("step_fa2_cols", i, "K14_足")
        elif t == "@K25足": m = re.search(r"足=(M5|M15|H1|H4)", why); v = m[1] if m else base
        elif t == "@K36足": v = self.cell("step_ea_k36", i, "band_tf")
        elif t == "@K40足": v = self.cell("step_fg_k40", i, "足の分足")
        else: v = base
        v = {"5分足": "M5", "15分足": "M15", "1時間足": "H1", "4時間足": "H4"}.get(v, v)
        return v if v in TFJ else (base if base in TFJ else "M5")

    def panel(self, ax, tx, k, i, a, why):
        spec = SPEC[k]; m = self.B.loc[i]; sg = 1 if m["向き"] == "買い" else -1; T = np.datetime64(m["入る時刻_utc"][:16], "ns")
        num = lambda s: float(s) if re.fullmatch(r"-?\d+(\.\d+)?", str(s).strip()) else None
        E, st, tp = (num(m[c]) for c in ("入る値段", "損切り", "利確"))
        tf = self.tf_of(spec, i, why)
        slines, flat, times2, notes2 = self.item_lines(k, i, a, why, T, sg)
        if slines: tf = slines[0][0] if k != "K22" else self.scene_line(i)["base"]
        o, h, l, c = self.d.arr[tf]; end = np.asarray(self.d.end[tf], "datetime64[ns]"); n = self.d.n_at(tf, T)
        lines, times, notes = list(flat), list(times2), list(notes2)
        for name, col, lab in spec["px"]:
            v = num(self.cell(name, i, col))
            if v is not None: lines.append((v, lab, True))
        for name, col, lab in spec["t"]:
            v = self.cell(name, i, col)
            if iso.match(v): times.append((np.datetime64(v[:16].replace(" ", "T"), "ns"), lab))
        if spec["parse"] and E is not None:
            for s in dict.fromkeys(yen.findall(why)):
                v = float(s)
                if abs(v - E) < 2 and all(abs(v - q[0]) > .0015 for q in lines) and min(abs(v - x) for x in (E, st or E, tp or E)) > .0015 and len(lines) < 6: lines.append((v, "理由の文の値段", False))
        use_gb = k == "K31" and rd("step_gb_k31") is not None and (not self.plan_mode or any("step_gb_k31" in x["元の表"] for x in self.P if x["項目"] == "K31"))
        if use_gb:
            g_ = lambda c_: self.cell("step_gb_k31", i, c_)
            if not self.plan_mode: assert g_("K31_main") == a, ("K31: 波の表の答えが、つないだ表と違う", i, a, g_("K31_main"))
            for c_, lab in (("K31_帯下", "戻りの帯の下"), ("K31_帯上", "戻りの帯の上")):
                if num(g_(c_)) is not None: lines.append((num(g_(c_)), lab, False))
            for tc, vc, lab in (("K31_始点_t", "K31_始点", "波の始点"), ("K31_端_t", "K31_端の値段", "波の先(戻りを測る端)")):
                if iso.match(g_(tc)): times.append((np.datetime64(g_(tc)[:16], "ns"), f"{lab} {num(g_(vc)):.3f}"))
        elif k == "K31" or (k == "K09" and tf == "H4"):
            w = DB.CY.read.wave_big(self.d, "H4", T)
            if w.get("ok"):
                half = w["end_px"] - .5 * (w["end_px"] - w["start_px"])
                for v in (w["band_lo_px"], w["band_hi_px"]): lines.append((v, "戻りの帯 50%" if abs(v - half) < .002 else "戻りの帯 61.8%", False))
                times += [(np.datetime64(w["start_t"], "ns"), f"波の始点 {w['start_px']:.3f}"), (np.datetime64(w["end_t"], "ns"), f"波の先(戻りを測る端) {w['end_px']:.3f}")]
                notes.append(f"4時間足の波: 向き{'上' if w['dir'] > 0 else '下'} 幅{w['pips']}pips 今の戻り{100 * w['now_ret']:.0f}% 一番深い戻り{100 * w['depth']:.0f}%")
            else: notes.append("4時間足の波が取れない")
        shape = []
        if k == "K25" and tf in ("M5", "M15"):
            q = DB.CY.read.pattern(self.d, T, tf)
            said = K25RE.search(why); vals = (said[6], said[7]) if said and said[6] and said[7] else None
            if vals:                                     # 答えを作った線と同じかを値段で確かめる。合わなければ描かずに止まる
                assert q["name"] != "なし", ("K25: 理由の文に線の値段があるのに、引き直すと線が無い", i, vals)
                gap = min(max(100 * abs(ln[1] + ln[3] * (j - ln[0]) - float(v)) for ln, v in zip((q["U"], q["Dn"]), vals)) for j in (n - 1, n))
                assert gap <= .1 + 1e-6, ("K25: 引き直した線が理由の文の値段と合わない", i, vals, round(gap, 2))
                shape = [(q["U"], "上の線"), (q["Dn"], "下の線")]
                notes.append(f"紫の斜め線=答えを作った2本の線(丸が線を決めた2点。右端の値段が理由の文と{gap:.1f}pips以内)。型の名前: {self.rename(i, 'K25', q['name'])}")
            else: notes.append("理由の文に上下の線の値段が無いので、線は描かない")
        marks, neck = [], None
        if k == "K38" and (m_ := SHAPE.search(why)):
            tf = m_[2]; o, h, l, c = self.d.arr[tf]; end = np.asarray(self.d.end[tf], "datetime64[ns]"); n = self.d.n_at(tf, T)
            for md, hm_, v in re.findall(r"(\d\d-\d\d) (\d\d:\d\d) (\d+\.\d+)", m_[4]):
                v = float(v); ts = np.datetime64(f"{T.astype('datetime64[Y]')}-{md}T{hm_}", "ns")
                if ts > T: ts = np.datetime64(f"{T.astype('datetime64[Y]').astype(int) + 1969}-{md}T{hm_}", "ns")
                j0 = int(np.searchsorted(end, ts, "left")); near = [(min(abs(h[j] - v), abs(l[j] - v)), abs(j - j0), j) for j in range(max(0, j0 - 2), min(n, j0 + 3))]
                if near and min(near)[0] <= .0015: marks.append((min(near)[2], v))
                else: notes.append(f"点 {v:.3f} の足が見つからない")
            low = m_[3] == "底" or "底" in m_[1] or m_[1] == "逆三尊"
            if m_[3] != "線の点" and len(marks) >= 2:
                px = h if low else l; f_ = np.argmax if low else np.argmin
                mids = [(a_ + int(f_(px[a_:b_ + 1])), float(px[a_ + int(f_(px[a_:b_ + 1]))])) for (a_, _v), (b_, _w) in zip(marks, marks[1:])]
                neck = mids if "三尊" in m_[1] and len(mids) == 2 else [(mids[0][0], (max if low else min)(v for _j, v in mids))]
                t_ = self.table("step_dt_k33"); same = ""
                if t_ is not None and self.cell("step_dt_k33", i, "型") == m_[1] and self.cell("step_dt_k33", i, "首"):
                    d_ = 100 * min(abs(v - float(self.cell("step_dt_k33", i, "首"))) for _j, v in neck); same = f"。表の首の値段との差 {d_:.1f}pips"
                notes.append("緑の点線=首(点と点の間の一番外を絵で取った値)" + same)
            elif m_[3] == "線の点": notes.append("丸=型の線を決めた点(三角・ウェッジは首の線が無い)")
        broke = None
        if shape:
            first = max(int(ln[2]) for ln, _n in shape) + 1
            for j in range(first, n):
                u_, d_ = (ln[1] + ln[3] * (j - ln[0]) for ln, _n in shape)
                if c[j] > u_ + 1e-9 or c[j] < d_ - 1e-9: broke = j; break
            if broke is None: notes.append("まだ 2 本の線の間(終値で抜けた足は無い)")
            else:
                times.append((end[broke], "線を抜けた足")); notes.append(f"緑=終値が初めて2本の線の外に出た足 {jst(end[broke])}")
        a0 = max(0, n - spec["span"])
        for j, _v in marks: a0 = max(0, min(a0, j - 5))
        for ln, _n in shape: a0 = max(0, min(a0, max(int(ln[0]) - 3, n - 260)))
        for t, _lab in times:
            j = int(np.searchsorted(end, t, "left"))
            if j < n and n - j < 400: a0 = max(0, min(a0, j - 8))
        slines = [q for q in slines if q[0] == tf]
        for q in slines:
            if q[3] >= 2: a0 = max(0, min(a0, max(int(q[1][0]) - 3, n - 260)))
        xs = np.arange(a0, n); fb = self.forming(tf, T); nx = len(xs) + (1 if fb else 0)
        if k == "K57" and tp is not None: ax.axhspan(tp - .03, tp + .03, color="#2471a3", alpha=.15)
        for p, j in enumerate(xs):
            col = "#d32f2f" if c[j] >= o[j] else "#1565c0"; ax.plot([p, p], [l[j], h[j]], color=col, lw=.7)
            ax.add_patch(Rectangle((p - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), (h[a0:n].max() - l[a0:n].min()) / 600 if n > a0 else .001), color=col))
        lo = float(l[a0:n].min()) if n > a0 else (E or 100) - .5; hi = float(h[a0:n].max()) if n > a0 else (E or 100) + .5; rng = max(hi - lo, .05)
        if fb:
            fo, fh, fl, fc = fb; p = len(xs); col = "#ef9a9a" if fc >= fo else "#90caf9"
            ax.plot([p, p], [fl, fh], color=col, lw=1); ax.add_patch(Rectangle((p - .35, min(fo, fc)), .7, max(abs(fc - fo), (hi - lo) / 600), color=col))
            lo, hi = min(lo, fl), max(hi, fh); rng = max(hi - lo, .05)
        shown = [v for v in [E, st if k in ("K20", "K28", "K52", "K53", "K54", "K56") else None, tp if k in ("K10", "K56", "K57", "K52") else None] if v is not None] + [q[0] for q in lines]
        for v in shown:
            if lo - 1.5 * rng < v < hi + 1.5 * rng: lo, hi = min(lo, v), max(hi, v)
        pad = .08 * max(hi - lo, .05); lo, hi = lo - pad, hi + pad; right = len(xs) + .8
        for ln, _n in shape:
            end_y = ln[1] + ln[3] * (n - ln[0]); m_ = .04 * (hi - lo); lo, hi = min(lo, end_y - m_), max(hi, end_y + m_)
        if times: hi += .42 * (hi - lo)          # 矢印の札を置く上の空き
        labels = []

        for _tf, ln, color, lw, name in slines:
            j0 = max(int(ln[0]), a0); jj = np.arange(j0, n + 1); yy = ln[1] + ln[3] * (jj - ln[0])
            if not len(jj): continue
            ax.plot(jj - a0, yy, color=color, lw=lw, zorder=1.5 if lw < 2 else 3)
            if lw >= 2:
                for j in (ln[0], ln[2]):
                    if j >= a0: ax.plot([j - a0], [ln[1] + ln[3] * (j - ln[0])], "o", color=color, ms=5)
                if lo < yy[-1] < hi and name: labels.append([(yy[-1] - lo) / (hi - lo), f"{name} {yy[-1]:.3f}", color])

        def hline(v, lab, color, lw, ls):
            if lo < v < hi:
                ax.axhline(v, color=color, lw=lw, ls=ls); labels.append([(v - lo) / (hi - lo), f"{lab} {v:.3f}", color])
            else: notes.append(f"{lab} {v:.3f} は絵の外")
        for ln, name in shape:
            j0 = max(int(ln[0]), a0); jj = np.arange(j0, n + 1); yy = ln[1] + ln[3] * (jj - ln[0])
            ax.plot(jj - a0, yy, color="#6a1b9a", lw=1.8)
            for j in (ln[0], ln[2]):
                if j >= a0: ax.plot([j - a0], [ln[1] + ln[3] * (j - ln[0])], "o", color="#6a1b9a", ms=6)
            if lo < yy[-1] < hi: labels.append([(yy[-1] - lo) / (hi - lo), f"{name}(右端) {yy[-1]:.3f}", "#6a1b9a"])
        if k == "K25" and not shape and a == "○": ax.text(.5, .95, "狭くなる形(三角・くさび)が無い", transform=ax.transAxes, ha="center", va="top", fontsize=13, color="#6a1b9a")
        if E is not None: hline(E, "入る", "black", .9, "--")
        if st is not None and k in ("K20", "K28", "K47", "K52", "K53", "K54", "K56"): hline(st, "損切り", "#6a1b9a", 1.4, ":")
        if tp is not None and k in ("K10", "K47", "K52", "K56", "K57"): hline(tp, "利確", "#2471a3", 1.4, "--")
        for r_, (j, v) in enumerate(marks):
            if j >= a0:
                up = abs(h[j] - v) <= abs(l[j] - v); ax.plot([j - a0], [v], "o", ms=11, mfc="none", mec="#e65100", mew=1.8, zorder=4)
                ax.annotate(str(r_ + 1), (j - a0, v), (0, 9 if up else -15), textcoords="offset points", fontsize=10, color="#e65100", ha="center", bbox=dict(fc="white", ec="none", pad=.1))
                lo, hi = min(lo, v - .06 * (hi - lo)), max(hi, v + .06 * (hi - lo))
        if neck:
            if len(neck) == 2:
                (j1, v1), (j2, v2) = neck; slope = (v2 - v1) / (j2 - j1); jj = np.array([j1, n]); yy = v1 + slope * (jj - j1)
                ax.plot(jj - a0, yy, color="#2e7d32", lw=1.8, ls="--")
                if lo < yy[-1] < hi: labels.append([(yy[-1] - lo) / (hi - lo), f"首の線(右端) {yy[-1]:.3f}", "#2e7d32"])
            else: hline(neck[0][1], "首の線", "#2e7d32", 1.8, "--")
        for v, lab, bold in lines: hline(v, lab, "#e67e22" if bold else "#8d6e63", 2.4 if bold else 1.3, "-")
        gap = .072; labels.sort(); ys = [max(0.0, q[0]) for q in labels]
        for q in range(1, len(ys)): ys[q] = max(ys[q], ys[q - 1] + gap)
        if ys and ys[-1] > 1:
            ys[-1] = 1.0
            for q in range(len(ys) - 2, -1, -1): ys[q] = min(ys[q], ys[q + 1] - gap)
        for (y0, text, color), y in zip(labels, ys):
            ax.annotate(text, (1.0, y0), (1.015, y), xycoords="axes fraction", textcoords="axes fraction", fontsize=7.5, color=color, va="center", annotation_clip=False,
                        arrowprops=dict(arrowstyle="-", color=color, lw=.6, shrinkA=0, shrinkB=0))
        rows_used = [[], [], [], []]
        for t, lab in sorted(times):
            j = int(np.searchsorted(end, t, "left"))
            if a0 <= j < n:
                p = j - a0; ax.axvspan(p - .5, p + .5, color="#43a047", alpha=.25)
                m_ = re.search(r"\d{3}\.\d{3}", lab); ref = float(m_[0]) if m_ else next((v for v, _l, bd in lines if bd), None)
                y_ = h[j] if ref is None or abs(h[j] - ref) <= abs(l[j] - ref) else l[j]           # その値段に近い方の先を指す
                text = f"{lab}\n{jst(end[j])}"; wd = max(len(lab), 11) * .0125 + .01
                x0 = min(max((p + .5) / max(nx, 1) - wd / 2, .005), .995 - wd)
                row = next((r for r, used in enumerate(rows_used) if all(x0 + wd < u0 or x0 > u1 for u0, u1 in used)), 3)
                rows_used[row].append((x0, x0 + wd))
                ax.annotate(text, (p, y_), (x0, .99 - .095 * row), textcoords="axes fraction", fontsize=7.5, color="#1b5e20", va="top",
                            bbox=dict(fc="white", ec="#1b5e20", lw=.5, pad=1.5), arrowprops=dict(arrowstyle="->", color="#1b5e20", lw=.8))
            else: notes.append(f"{lab} {jst(t)} は絵の外")
        ax.set_xlim(-1, nx + .5); ax.set_ylim(lo, hi)
        if k == "K57" and tp is not None and len(xs):                       # 利確の前後を大きく(右の字の下)
            z = tx.inset_axes([0, 0, .8, .4])
            o5, h5, l5, c5 = self.d.arr["M5"]; n5 = self.d.n_at("M5", T); q = np.arange(max(0, n5 - 36), n5)
            half = max(.15, float(max(h5[q].max() - tp, tp - l5[q].min())) * 1.05) if len(q) else .15
            z.axhspan(tp - .03, tp + .03, color="#2471a3", alpha=.2); z.axhline(tp, color="#2471a3", lw=1.2, ls="--")
            for p, j in enumerate(q):
                col = "#d32f2f" if c5[j] >= o5[j] else "#1565c0"; z.plot([p, p], [l5[j], h5[j]], color=col, lw=.7); z.plot([p, p], [o5[j], c5[j]], color=col, lw=2.4)
            for v, lab, _b in lines:
                if abs(v - tp) <= half: z.axhline(v, color="#e67e22", lw=1.2); z.text(0, v, f"{v:.3f}", fontsize=7, color="#a04000", va="bottom")
            z.set_ylim(tp - half, tp + half); z.set_xticks([]); z.tick_params(labelsize=7)
            z.set_title("入る前3時間の5分足。帯=利確±3pips", fontsize=7.5)
        step = max(1, len(xs) // 6); ax.set_xticks(range(0, len(xs), step))
        fmt = (lambda t: jst(t)[:5]) if tf in ("D", "W") else jst
        ax.set_xticklabels([fmt(end[a0 + p]) for p in range(0, len(xs), step)], fontsize=7.5); ax.tick_params(axis="y", labelsize=8)
        gate = PG.headline(sg, E, st, tp) if None not in (E, st, tp) else "値段の欄が空"
        ax.set_title(f"{i}  {m['向き']}  入る {jst(T)}(日本時間)  {TFJ[tf]}   {gate}" + ("   右端の薄い足=作りかけ" if fb else ""), fontsize=9, loc="left")
        # 右の字
        measured = [f"入る値段から{lab}まで {100 * sg * (v - E):+.1f}pips" for v, lab, bold in lines if bold and E is not None]
        self.text(tx, k, i, a, why, measured, notes)

    def text(self, tx, k, i, a, why, measured=(), notes=()):
        spec = SPEC[k]; wrap = lambda s, w=34: "\n".join(textwrap.wrap(s, w, break_long_words=True, break_on_hyphens=False)) or s
        word = lambda v: TFW.get(v, HOW.get(v, human(k, v)))
        vals = [f"{LABEL[col]}: {self.rename(i, k, word(self.cell(name, i, col)))}" for name, cols in spec["val"] for col in cols if col in LABEL and self.cell(name, i, col)]
        w_ = self.words.get((i, k)); said = (w_[0] if w_ and w_[1] == a else "") or clean(human(k, why)) or NO_WORDS
        if k == "K38" and (m_ := SHAPE.search(why)): vals.insert(0, f"型の名前: {self.rename(i, k, m_[1])}")
        body = [("答え " + a, 15, {"○": "#1b5e20", "×": "#b71c1c"}.get(a, "#6d4c41")), ("理由(文の中の時刻は UTC=日本時間−9時間):", 8, "gray"), (wrap(plain(self.rename(i, k, said))), 9, "black")]
        if vals: body.append(("\n".join(wrap(v) for v in vals), 8.5, "#263238"))
        if measured or notes: body.append(("\n".join(wrap(plain(v)) for v in list(measured) + list(notes)), 8.5, "#4a148c"))
        tx.axis("off"); y = 1.04
        hpt = tx.get_position().height * tx.figure.get_figheight() * 72
        total = sum((s.count("\n") + 1) * z * 1.35 + 5 for s, z, _c in body)
        scale = min(1.0, hpt * (.62 if k == "K57" else 1.06) / total)
        for s, z, col in body:
            tx.text(0, y, s, transform=tx.transAxes, fontsize=z * scale, va="top", color=col, linespacing=1.25); y -= ((s.count("\n") + 1) * z * 1.35 + 5) * scale / hpt

    def six(self, cell, tx, k, i, a, why):
        m = self.B.loc[i]; T = np.datetime64(m["入る時刻_utc"][:16], "ns"); sub = cell.subgridspec(2, 3, hspace=.45, wspace=.22); found, total = 0, 0
        for q, tf in enumerate(("W", "D", "H4", "H1", "M15", "M5")):
            ax = cell.get_gridspec().figure.add_subplot(sub[q // 3, q % 3]); o, h, l, c = self.d.arr[tf]; n = self.d.n_at(tf, T); end = np.asarray(self.d.end[tf], "datetime64[ns]")
            H = self.I.confirmed(self.d, tf, True, n)[-2:]; L = self.I.confirmed(self.d, tf, False, n)[-2:]
            a0 = max(0, min([n - 60] + [j - 3 for j in H + L]))
            fb = self.forming(tf, T); bars = [(o[j], h[j], l[j], c[j], 1.0) for j in range(a0, n)] + ([(*fb, .4)] if fb else [])
            for p, (bo, bh, bl, bc, al) in enumerate(bars):
                col = "#d32f2f" if bc >= bo else "#1565c0"; ax.plot([p, p], [bl, bh], color=col, lw=.6, alpha=al); ax.plot([p, p], [bo, bc], color=col, lw=1.8, alpha=al)
            for js, px, col, name in ((H, h, "#e65100", "山"), (L, l, "#1b5e20", "谷")):
                for r, j in enumerate(js):
                    ax.plot([j - a0], [px[j]], "o", ms=9, mfc="none", mec=col, mew=1.6)
                    ax.annotate(f"{name}{r + 1} {px[j]:.3f}", (j - a0, px[j]), (0, 7 if name == "山" else -13), textcoords="offset points", fontsize=7, color=col, ha="center", bbox=dict(fc="white", ec="none", pad=.2))
                    total += 1; found += f"{px[j]:.3f}" in why
            ax.margins(y=.16); ax.set_title(f"{TFJ[tf]}", fontsize=8.5, loc="left"); ax.tick_params(labelsize=6.5)
            ax.set_xticks([0, len(bars) - 1]); ax.set_xticklabels([jst(end[a0])[:5], jst(end[n - 1])[:5]], fontsize=6.5)
        sg = 1 if m["向き"] == "買い" else -1; num = lambda v: float(v) if v else None
        box = cell.get_position(cell.get_gridspec().figure); fig = cell.get_gridspec().figure
        fig.text(box.x0, box.y1 + .3 / fig.get_figheight(), f"{i}  {m['向き']}  入る {jst(T)}(日本時間)  {PG.headline(sg, num(m['入る値段']), num(m['損切り']), num(m['利確']))}", fontsize=10)
        notes = ["丸=確定した山2つ(橙)・谷2つ(緑)。山1・谷1が古い方。右端の薄い足は作りかけ"]
        if yen.search(why): notes.append(f"理由の文に同じ値段がある丸 {found}/{total}")
        self.text(tx, k, i, a, why, (), notes)

    def draw(self, k, rows, note, path):
        six = k in ("K13", "K15"); rows = [rows[0], rows[2] if k == "K15" and len(rows) > 2 else rows[-1]] if six and len(rows) > 2 else rows
        nr = max(len(rows), 1); H = (6.4 if six else 4.1) * nr + 1.2
        fig = plt.figure(figsize=(15, H), dpi=88); g = fig.add_gridspec(nr, 3, width_ratios=[2.0, .4, 1], left=.045, right=.985, top=1 - 1.0 / H, bottom=.35 / H, hspace=.2 if six else .32, wspace=.02)
        for r, (i, a, why) in enumerate(rows):
            if six: self.six(g[r, 0:2], fig.add_subplot(g[r, 2]), k, i, a, why)
            else: self.panel(fig.add_subplot(g[r, 0]), fig.add_subplot(g[r, 2]), k, i, a, why)
        fig.text(.045, 1 - .22 / H, f"{k}  実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。" + ("試し: つなぐ前の元の列" if self.plan_mode else "つないだ後の表 step_ck_items3"), fontsize=12, va="top")
        if note: fig.text(.045, 1 - .52 / H, "\n".join(textwrap.wrap(plain(note), 105)[:2]), fontsize=9, color="#b71c1c", va="top")
        buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); data = buf.getvalue(); q = 256
        while len(data) > 300000 and q >= 8:
            t = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(t, "PNG", optimize=True); data = t.getvalue(); q //= 2
        if len(data) > 300000:
            im = Image.open(io.BytesIO(buf.getvalue())).convert("RGB"); im = im.resize((int(im.width * .85), int(im.height * .85)), Image.LANCZOS); t = io.BytesIO(); im.quantize(64).save(t, "PNG", optimize=True); data = t.getvalue()
        p = path; v = 1
        while p.exists(): v += 1; p = path.with_name(f"{path.stem}_v{v}.png")
        p.write_bytes(data); return p, len(data)

    def one(self, k, out):
        ans = self.answers(k); got, note = self.pick(k, ans)
        rows = [(i, ans[i][0], ans[i][1]) for i in got]
        p, size = self.draw(k, rows, note, out / (f"TRY_{k}.png" if self.plan_mode else f"FY_{k}.png"))
        print(p.name, [(i, a, "見た" if i in self.seen else "") for i, a, _w in rows], size, flush=True)

    def fake(self, out):
        """にせの行(空の値・おかしな文)で全部の描き方が落ちないか。列は実際の表から読むので FAKE の id は空になる。"""
        out.mkdir(parents=True, exist_ok=True)
        base = dict(self.B.iloc[0]); base.update({"向き": "買い", "入る時刻_utc": "2023-03-01T10:00", "入る値段": "136.000", "損切り": "135.900", "利確": "136.300"})
        empty = dict(base, **{"損切り": "", "利確": ""})
        self.B = pd.concat([self.B, pd.DataFrame([base, empty], index=["FAKE1", "FAKE2"])])
        long = "長い文の試し 2023-02-28T09:00 136.100 と 135.950 " * 8
        bad = []
        for k in ITEMS:
            try: self.draw(k, [("FAKE1", "○", long), ("FAKE2", "×", "")], "にせの行", out / f"fake_{k}.png")
            except Exception as e: bad.append((k, type(e).__name__, str(e)[:100]))
        print("にせの行で描いた", len(ITEMS) - len(bad), "/", len(ITEMS), "落ちた", bad)


def main(a):
    plan = "--plan" in a; fake = "--fake" in a; a = [x for x in a if x not in ("--plan", "--fake")]
    tool = Tool(plan)
    if fake: return tool.fake(Path(a[0]))
    out = ROOT / "docs/research/v7_scenes/step_fy"; out.mkdir(parents=True, exist_ok=True)
    for k in (ITEMS if a == ["all"] else a): tool.one(k, out)


if __name__ == "__main__":
    main(sys.argv[1:])
