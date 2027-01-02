"""実験・観測専用 / READY通知不可 / 売買未使用。手順FY: 項目ごとに ○2・×2 の場面を 1 枚の絵にする(45 項目の最後の確かめ用の道具)。
勝ち負けは読まない。足は入る時刻までに閉じた物だけ。軸と印は日本時間。場面は主の行から sha256(種|項目|id)の小さい順(前に見た場面は後回し。FINAL32 と確かめに使った12行は除く)。
python3 -B code/step_fy_pics.py --plan K01 K09 ...   (つなぐ設定 step_ck_plan3 の元の列で試す。名前は TRY_)
python3 -B code/step_fy_pics.py K01 ... / all         (本番: step_ck_items3)
python3 -B code/step_fy_pics.py --plan --fake 下書きのフォルダ   (にせの行で全部の描き方が落ちないか)"""
import os, pickle, ast
import hashlib
import subprocess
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
import traceback
import matplotlib
import matplotlib.text
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image
for _f in fm.findSystemFonts():
    if "gothic" in _f.lower() or "cjk" in _f.lower():
        fm.fontManager.addfont(_f); plt.rcParams["font.family"] = fm.FontProperties(fname=_f).get_name(); break

SEED = 20270133
STAGE = Path("/tmp/claude-0/s/297670254253/scratchpad/fy_stage")      # 全部描いて置いておく所。docs へは 48 枚ずつ写す
ITEMS = "K01 K02 K03 K05 K06 K07 K08 K09 K10 K13 K14 K15 K17 K18 K20 K22 K23 K24 K25 K27 K28 K29 K30 K31 K33 K34 K36 K38 K39 K40 K41 K42 K43 K44 K45 K47 K48 K49 K50 K52 K53 K54 K56 K57 K59".split()
NO_NG = "K02 K07 K13 K17 K28 K44 K52 K54 K56".split()
TEXT_ONLY = "K01 K02 K03 K05 K07 K13 K44 K45 K47 K48 K49 K50 K52 K54 K59".split()          # 字が主。足は位置を見るための小さい絵
TFJ = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足", "D": "日足", "W": "週足"}
rd = lambda name: J3.load(TAB, name)
yen = re.compile(r"(?<![\d.])(1[0-9]{2}\.\d{1,3})(?![\d])")
iso = re.compile(r"20\d\d-\d\d-\d\d[T ]\d\d:\d\d")

# ---- 表の名前はここだけ。項目の出どころは「つなぎの設定(plan3)+ NEXT」、つないだ後は TABLE_SOURCES.csv。"@K24" = K24 の出どころの表 ----
def plan_sources():
    P = J3.plan(TAB); now = {p["項目"]: p["元の表"] for p in P if p["種類"] == "答え" and p["形"] == "e2"}
    for tab, (ans, _t, _v) in J3.NEXT.items():
        tab = "step_it3_cols" if tab == "step_it2_cols" else tab
        if (TAB / f"{tab}.csv.gz").exists(): now.update({k: tab for k in ans + _t})
    now.setdefault("K47", "step_tr_k06k01"); now.setdefault("K48", "step_tr_k06k01")   # 2 段の項目(つなぎの中で作る)。つなぐ前の試しだけで使う
    return now


def joined_sources(f):
    t = pd.read_csv(f, dtype=str, keep_default_na=False); out = {}
    for r in t.to_dict("records"):
        n = Path(r["source"]).name.split(".csv")[0]
        if r["where"] in ("形=e2", "形=c") and n and n != "step_ck_made": out.setdefault(r["column"], n)
    return out


NOW = plan_sources()
AUX = {"k20_line": "step_dq2_k20", "k20_line_tri": "step_dq2_k20_tri", "tri": "step_bl_tri",
       "words": J3.SW.WORDS}   # 理由の言葉の表。名前を決める所は step_ck_swap.py だけ


# 項目ごとの描き方: tf=足 / px=値段の列(表, 列, 名前) / t=時刻の列 / val=横に字で出す列(表, [列]) / parse=理由の文の値段も線にする
def S(tf="M5", px=(), t=(), val=(), parse=True, span=120):
    return dict(tf=tf, px=list(px), t=list(t), val=list(val), parse=parse, span=span)


SPEC = {
    "K01": S("H1", parse=False),
    "K02": S("H1", parse=False), "K03": S("M15", val=[("@K03", "K03_前 K03_発表だけ K03_発表とFOMC会見".split())], parse=False), "K05": S("H1", parse=False),
    "K06": S("H1", parse=False, span=72), "K07": S("D", parse=False), "K08": S("D", parse=False),
    "K09": S("H4", parse=False, span=100),
    "K10": S("D", px=[("@K10", "K10_壁", "手前の壁")], val=[("@K10", "K10_壁の種類 K10_壁の日付 K10_距離pips K10_距離ATR".split())], parse=False),
    "K13": S("H1", parse=False),
    "K14": S("@K14_足", px=[("@K14", "K14_main_値段", "押し安値/戻り高値")], t=[("@K14", "K14_main_山谷の足", "その山谷の足"), ("@K14", "K14_main_割った足", "終値で抜けた足")],
             val=[("@K14", "K14_足 K14_足の決め方 K14_抜けた幅pips".split())], parse=False),
    "K15": S("H4", parse=False), "K17": S("@tf"), "K18": S("@tf"), "K20": S("@tf", val=[]),
    "K22": S("@tf"), "K23": S("H1"),
    "K24": S("M5"),
    "K25": S("@K25足", parse=False, val=[]),
    "K27": S("@tf"),
    "K28": S("@tf"),
    "K29": S("H4"), "K30": S("H4"),
    "K31": S("H4", parse=False, span=120),
    "K33": S("@tf"),
    "K34": S("@tf"), "K36": S("@K36足"),
    "K38": S("@tf", parse=False), "K39": S("@tf"),
    "K40": S("@K40足", parse=False),
    "K41": S("M5"),
    "K42": S("M5"),
    "K43": S("M5"), "K44": S("H1", parse=False), "K45": S("H1", parse=False),
    "K47": S("M15", parse=False), "K48": S("M15", parse=False), "K49": S("M15", parse=False), "K50": S("M15", parse=False),
    "K52": S("M5", parse=False), "K53": S("M5", px=[("@K53", "K53_線", "損切りが越える線")], val=[("@K53", "K53_外へpips K53_要るpips K53_線の種類".split())]),
    "K54": S("M5", parse=False), "K56": S("M5", parse=False),
    "K57": S("H4", span=150),
    "K59": S("M15", parse=False),
}
assert set(SPEC) == set(ITEMS) and len(ITEMS) == 45
jst = lambda t: str(np.datetime64(str(t)[:16].replace(" ", "T"), "m") + np.timedelta64(9, "h"))[5:16].replace("T", " ")


# 理由の文の列の名前・英語を読める言葉に(画面だけ。表の文は変えない)
WORDS = [("no_change", "変更なし"), ("tightening_step", "引き締めへ一歩"), ("easing_kept", "緩和を続ける"), (" hike ", " 利上げ "), (" cut ", " 利下げ "), (" hold ", " 据え置き ")]
TFW = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足", "D": "日足"}
K25NEW = re.compile(r"(?:足=|2本の線 |2 本の線 )(M5|M15|H1|H4)")
K25PLAIN = re.compile(r"(5分足|15分足|1時間足)の(上昇三角|下降三角|対称三角|上昇ウェッジ|下降ウェッジ)")          # 今の理由の文の形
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
    why = re.sub(r"(?<![A-Za-z_])(M15|M5|H1|H4)足?(?![A-Za-z0-9_])", lambda m: TFW[m[1]], why)
    return why


# 絵に字で出す列(ここに無い列は出さない)
LABEL = {"K01_金利": "金利", "K01_中銀": "中央銀行の姿勢", "K01_通貨の強さ": "通貨の強さ", "K01_リスク": "リスクの向き", "K01_味方の数": "味方の数", "K01_逆の数": "逆の数",
         "K06_下げATR": "直近の下げ(4時間足の値幅の何本分)", "K06_上げATR": "直近の上げ(4時間足の値幅の何本分)", "日_流れ": "日足の流れ", "日_形": "日足の形", "4時間_流れ": "4時間足の流れ", "4時間_形": "4時間足の形",
         "K09_main_届いた物": "届いた物", "K10_壁の種類": "手前の壁", "K10_壁の日付": "壁の日付", "K10_距離pips": "壁まで(pips)", "K14_足": "見た足", "K14_抜けた幅pips": "線から出た幅(pips。負は手前)",
         "dist_atr": "入る値段から役割が変わった線まで(1時間足の値幅の何倍)", "K25_state": "形の状態(収束の形の見方の欄)",
         "K27_値幅の比": "抜ける前10本の値幅÷その前の10本", "K27_値幅が縮んだ": "値幅が縮んだ", "K27_線の向こうに注文": "線の向こうに注文がありそう", "K27_上の足と同じ向き": "上の足と同じ向き",
         "k28_gap_pips": "抜けた足の終値が線から出た幅(pips)", "k28_gap_atr": "同じ幅(5分足の値幅の何倍)", "型": "型", "型の足": "型の足", "抜け幅_pips": "抜けた幅(pips)", "状態": "今の状態",
         "band_tf": "帯の足", "回_数えた": "数えた回数", "K38_name": "型の名前", "足の分足": "反転の足を見た足", "足の種類": "反転の足の形", "帯の名前": "支えの名前", "先からの距離_pips": "波の先からの距離(pips)",
         "K41_name": "足の形", "K41_本数": "型に当たる足の本数", "K41_ひげ対実体": "ひげ÷実体", "K47_上の逆": "上の足に逆向きがある", "逆の足": "逆向きの足",
         "K53_外へpips": "損切りが線の外へ出た幅(pips)", "K53_要るpips": "要る幅(pips)", "K53_線の種類": "線の種類", "K57_近い線の種類": "近い線", "K57_近い線の値段": "その値段", "K57_差pips": "利確との差(pips)", "K57_線の側": "位置"}
NEED = "K09 K10 K14 K17 K18 K20 K22 K23 K24 K25 K27 K28 K31 K33 K34 K36 K38 K39 K40 K41 K42 K43 K53 K57".split()
EIGHT = "上の足の向き ダウの形 支え・抵抗 型 ローソク足 指標 ファンダ 損切りの位置".split()
SCENE_LINE = "K17 K18 K20 K22 K27 K28 K42 K43".split()
NO_WORDS = "(この行の理由は、まだ人の言葉になっていない)"


def wrap_ja(s, w=34):
    """数字と単位(2本・3.5pips)や英字の途中で折らない。"""
    s = re.sub(r"(\d) (本|pips|回)", r"\1\2", s); out, line, used = [], "", 0.0
    for t in re.findall(r"\d+(?:\.\d+)?(?:本分|本|pips|回)?|[A-Za-z]+|\n|.", s):
        wd = sum(1.0 if ord(c) > 255 else .6 for c in t)
        if t == "\n" or (used + wd > w and line and t not in "。、)】→"):
            out.append(line); line, used = "", 0.0
            if t == "\n": continue
        line += t; used += wd
    return "\n".join(out + [line])


def reach(h, l, j, v, what):
    """丸を置く足が、その値段から 3pips 以内に届いているか。違えば絵を置かずに止まる。"""
    d_ = max(float(l[j]) - v, v - float(h[j]), 0.0)
    assert d_ <= .03 + 1e-9, ("丸の足が値段に届いていない", what, round(v, 3), "離れ pips", round(100 * d_, 1))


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


# 項目ごとの答え・理由の列の名前(表の名前は NOW)
SRC = {"K27": ("@K27", "K27_main", None), "K42": ("@K42", "K42_main", None)}
SRC.update({k: (f"@{k}", k, "K28_文" if k == "K28" else f"{k}_理由") for k in "K20 K24 K28 K41 K43".split()})
SRC.update({k: (f"@{k}", f"{k}_新", f"{k}_理由") for k in "K09 K31 K40 K36 K29 K30 K22".split()})
SRC["K23"] = ("@K23", "K23", "K23_理由")
SRC.update({k: (f"@{k}", f"{k}_main", f"{k}_理由") for k in "K25 K33 K34 K38 K39".split()})
SRC.update({"K57": ("@K57", "K57", "K57_理由")})
SRC.update({k: (f"@{k}", f"{k}_新", f"{k}_理由") for k in "K06 K01 K47 K48".split()})
COMPOSE = {"K27": "K27の足 抜けの始まり K27_step10 K27_値幅の比 K27_値幅が縮んだ K27_線の向こうに注文 K27_上の足と同じ向き".split(), "K42": "抜けの始まり K42_確認の足の時刻".split()}


def _own(k, val=(), t=(), px=()):
    tab = SRC[k][0]; o = SPEC[k]
    o["val"] = [(tab, list(val))] if val else []; o["t"] = [(tab, c, n) for c, n in t]; o["px"] = [(tab, c, n) for c, n in px]


_own("K27", "K27_値幅の比 K27_値幅が縮んだ K27_線の向こうに注文 K27_上の足と同じ向き K27_step10".split(), [("抜けの始まり", "抜けの始まり")])
_own("K42", (), [("抜けの始まり", "抜けの始まり"), ("K42_確認の足の時刻", "確認の足")])
assert NOW.get("K24") == J3.SW.WK and NOW.get("K41") == J3.SW.WK, ("K24・K41 の出どころが WK の表になっていない", NOW.get("K24"), NOW.get("K41"))
_own("K20"); _own("K28", (), [("抜けの始まり", "抜けの始まり")]); _own("K24", (), [("抜けの始まり", "抜けの始まり"), ("確かめた足", "抜けを確かめた足"), ("戻りの始まり", "戻りの始まり"), ("K24_時刻", "返した足")])
SPEC["K24"]["t"] = [(J3.SW.FR, c, n) if c != "K24_時刻" else (tab_, c, n) for tab_, c, n in SPEC["K24"]["t"]]
_own("K41", (), [("K41_足の時刻", "数えた足")]); _own("K43", "K43_回数 K43_深さ".split(), [("抜けの始まり", "抜けの始まり")])
_own("K09", ["K09_届いた物_新"]); _own("K31"); _own("K36", px=[("K36_帯の下", "帯の下"), ("K36_帯の上", "帯の上")]); _own("K29"); _own("K30")
_own("K40", "K40_足の分足 K40_足の種類 K40_帯の名前".split(), [("K40_足の時刻", "反転の足")], [("K40_帯_下", "帯の下"), ("K40_帯_上", "帯の上")])
_own("K57", "K57_近い線の種類 K57_近い線の値段 K57_差pips K57_線の側".split(), px=[("K57_近い線の値段", "近い節目")])
_own("K25", ["K25_state"])
for _k in "K25 K33 K34 K38 K39".split(): SPEC[_k]["parse"] = False
_own("K22", ["K22_距離_入る値段から"])
assert NOW.get("K23") == J3.SW.K23T, ("K23 の出どころが決め 70 の表になっていない", NOW.get("K23"))
_own("K23"); SPEC["K23"]["val"] = [(J3.SW.K23T, "場面の線_値段 場面の線_条件数 役割の帯_下 役割の帯_上 役割の帯_条件数 K23_○の帯の本数".split())]
LABEL.update({"K22_距離_入る値段から": "一番近い斜めの線まで(5分足の値幅の何倍)", "場面の線_値段": "場面の線", "場面の線_条件数": "場面の線が満たす条件(4つのうち)",
              "役割の帯_下": "役割が変わった帯(代表)の下", "役割の帯_上": "役割が変わった帯(代表)の上", "役割の帯_条件数": "代表の帯が満たす条件(4つのうち)", "K23_○の帯の本数": "○の帯の本数"})
_own("K06", ["K06_下げATR", "K06_上げATR"]); _own("K01", ["K01_味方の数", "K01_逆の数"]); _own("K47", "K47_賛成の数 K47_反対の数 K47_分からない数".split()); _own("K48")
LABEL.update({"K09_届いた物_新": "届いた物", "K40_足の分足": "反転の足を見た足", "K40_足の種類": "反転の足の形", "K40_帯の名前": "支えの名前", "K43_回数": "帯へ戻った回数", "K43_深さ": "深さ(普段の値幅の何本分)",
              "K47_賛成の数": "味方の数", "K47_反対の数": "逆の数", "K47_分からない数": "分からない数"})
# 理由の文の中の数字 = 欄の数字 の確かめ(列 -> 文からの取り方)
NUMS = {"K06": {"K06_下げATR": r"下げ([\d.]+)本分", "K06_上げATR": r"上げ([\d.]+)本分"},
        "K01": {"K01_味方の数": ("→ 入る向きに味方",), "K01_逆の数": ("→ 入る向きに逆",)},
        "K43": {"K43_回数": r"戻り(\d+)回", "K43_深さ": r"=([\d.]+)本分"},
        "K47": {"K47_賛成の数": r"○(\d+)", "K47_反対の数": r"×(\d+) ", "K47_分からない数": r"分からない(\d+)"},
        "K57": {"K57_近い線の値段": r"節目 ([\d.]+)"},
        "K23": {"場面の線_値段": r"場面の線 ([\d.]+)", "役割の帯_下": r"役割が変わった帯 ([\d.]+)", "役割の帯_上": r"役割が変わった帯 [\d.]+〜([\d.]+)"}}


REASON_REV = "e2dde4f"          # 線・印を読み取る理由の文の版(その後、表の理由の文は普通の言葉に書き直された。画面の「理由」は今の言葉の表)
_OLD = []


def old_reasons():
    if not _OLD:
        raw = subprocess.run(["git", "-C", str(ROOT), "show", f"{REASON_REV}:research_pdca/v7_scenes/tables/step_ck_items3.csv.gz"], capture_output=True, check=True).stdout
        o = pd.read_csv(io.BytesIO(raw), compression="gzip", dtype=str, keep_default_na=False, comment="#").set_index("id", drop=False)
        now = rd("step_ck_items3").set_index("id", drop=False)          # 決め87 で答えが替わった 2 項目だけ今の表の文にする(ほかの項目は下の answers() が古い版と照らして止める)
        for c in ("K23", "K23_理由", "K43", "K43_理由", "K50", "K50_理由"): o.loc[now.index, c] = now[c]
        _OLD.append(o)
    return _OLD[0]


class Tool:
    def __init__(self, plan):
        self.plan_mode = plan; self.d = DB.A.load()[2]; self.B = rd("step_dw7_main").set_index("id")
        self.P = J3.plan(TAB); self.cache = {}; self.now = dict(NOW); self.drawn = {}
        if not plan and (HERE / "TABLE_SOURCES.csv").exists(): self.now.update(joined_sources(HERE / "TABLE_SOURCES.csv"))
        if not plan: self.I3 = rd("step_ck_items3"); assert self.I3 is not None, "つないだ後の表 step_ck_items3 がまだ無い(--plan で試す)"; self.I3 = self.I3.set_index("id")
        b = rd("step_bm_items"); self.tf = dict(zip(b.id, b.tf))
        t = rd("step_db_tri_both"); self.tf.update({k + "_cf": v for k, v in zip(t.id, t.tf)})
        # 弾くのは今の「最後の 20」(FINAL20B.md の「- 20 場面:」の行)。前の 20(FINAL32.md)はふつうの場面(FINAL20B.md に固定)
        line = next(l for l in (HERE / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if l.startswith("- 20 場面:"))
        ban = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})(?:_cf)?\b", line)); assert len(ban) == 20, ("FINAL20B.md の場面が 20 でない", len(ban))
        ban |= {i.replace("_cf", "") for i in ban} | set(rd("step_bj_used_for_check").id); self.ban = ban | {i + "_cf" for i in ban}
        self.seen = set(rd("step_fr4_cover")["場面"])
        w = rd(AUX["words"]); assert w is not None, ("言葉の表が無い(step_ck_swap.WORDS)", AUX["words"])
        self.words = {} if w is None else {(r["id"], r["項目"]): (r["理由_言葉"], r["答え"]) for r in w.to_dict("records")}
        self.I = _load("fy_ba", "step_ba_table.py").M.I; self.ind = _load("fy_mi", "../../missing_items/code/items.py"); self.ck = None; self.sc = {}; self.cz = None; self.need = set(); self.dropped = {}
        self.mixed, self.rownote = False, ""
        self.shown, self.flags, self.times_bad = [], set(), []
        self.names = {}                                      # 三角・ウェッジの新しい名前(step_fs8_names。○× は変わらない)
        t = rd("step_fs8_names")
        for r in ([] if t is None else t.to_dict("records")):
            if r["前の名前"] and r["新しい名前"]: self.names.setdefault((r["id"], r["型を見る項目"][:3]), {})[r["前の名前"]] = r["新しい名前"]
        tree = ast.parse((HERE / "code/check_fixed_defects_by_designer.py").read_text(encoding="utf-8"))
        self.onesided = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ONESIDED")

    def real(self, name):
        return self.now[name[1:]] if name.startswith("@") else name

    def table(self, name):
        name = self.real(name)
        if name not in self.cache:
            parts = [rd(n) for n in name.split("+")]; t = None if any(p is None for p in parts) else pd.concat(parts)
            self.cache[name] = None if t is None else t
        return self.cache[name]

    def cell(self, name, i, col, item=None):
        """つないだ後は、つないだ表にある列はそこから。無い列(線・帯・時刻)は項目の出どころの表から直接。"""
        if not self.plan_mode and col.endswith("_理由") and col in old_reasons().columns: return str(old_reasons().at[i, col]) if i in self.I3.index else ""
        if not self.plan_mode and col in self.I3.columns: return str(self.I3.at[i, col]) if i in self.I3.index else ""
        name = self.real(name)
        t = self.table(name)
        if t is None or col not in t.columns:
            if not self.plan_mode: self.need.add(col)
            return ""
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
            old = old_reasons(); assert (old.loc[self.I3.index, k] == self.I3[k]).all(), ("理由の文を読む版と今の表で答えが違う", k)
            return {i: (a, w) for i, a, w in zip(self.I3.index, self.I3[k], old.loc[self.I3.index, f"{k}_理由"] if f"{k}_理由" in old else [""] * len(self.I3))}
        out = {}
        if k in SRC:
            tab, ac, wc = SRC[k]; t = self.table(tab).drop_duplicates("id").set_index("id")
            for i in self.B.index:
                if i not in t.index: continue
                if wc: why = t.at[i, wc]
                else: why = " / ".join(f"{c.replace('_', 'の') if c.startswith('K') is False else c[4:]}={jst(t.at[i, c]) + '(日本時間)' if iso.match(t.at[i, c]) else t.at[i, c]}" for c in COMPOSE[k] if t.at[i, c])
                out[i] = (t.at[i, ac], why)
            return out
        for p in (x for x in self.P if x["項目"] == k and x["種類"] == "答え"):
            src = p["元の表"]; why_tab = p["理由の表"]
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

    def wall(self, i):
        """利確の値段に置いてある壁の種類(今の K52 の理由の文から)。"""
        if not hasattr(self, "k52_"): self.k52_ = {j: w for j, (_a, w) in self.answers("K52").items()}
        m = re.search(r"利確の壁の種類=([^ /]+)", self.k52_.get(i, ""))
        return m[1] if m else ""

    def said(self, k, i, a, why):
        """画面に出す理由の文。元の表が決まった項目は表の文。表の文が出どころの名前だけの項目は言葉の表(答えが同じ時だけ)。"""
        if not self.plan_mode:                               # つないだ後は言葉の表(日本時間)の文だけ。無い・答えが違う行は止まる
            if k == "K05": return self.k05_said(i, a)
            w_ = self.words.get((i, k))
            return w_[0] if w_ and w_[1] == a else NO_WORDS
        own = clean(human(k, why))
        if k == "K05":
            t_ = self.k05_said(i, a)
            return own or t_ if t_ == NO_WORDS else t_
        if k == "K57" and why.startswith("前から"):
            g = lambda c: self.cell("@K57", i, c)
            if g("K57_近い線の値段") and g("K57_差pips"):
                return f"利確 {float(self.B.at[i, '利確']):.3f} から {g('K57_差pips')}pips に {g('K57_近い線の種類')} {g('K57_近い線の値段')}({g('K57_線の側')})。→ {a}"
            kind = self.wall(i)
            if kind: return f"利確 {float(self.B.at[i, '利確']):.3f} は、{kind} の値段に置いてある(前の決めで○の行はそのまま)。→ {a}"
        if k == "K52" and self.wall(i): return f"利確の壁の値段は {float(self.B.at[i, '利確']):.3f}。壁の種類は {self.wall(i)}。→ {a}"
        if k == "K52" and (m_ := re.fullmatch(r"(\d+\.\d+) */ *(.+)", own or why)): return f"利確の壁の値段は {m_[1]}。壁の種類は {m_[2]}。→ {a}"
        if k in ("K27", "K42"):                              # 表の欄の名前は絵に出さない。言葉の文を、表の欄と合う時だけ使う
            w_ = self.words.get((i, k)); g = lambda c: self.cell("@K27", i, c)
            if not w_ or w_[1] != a: return own or NO_WORDS     # 言葉の文が古い行は、今の表の理由の文
            if k == "K27":
                q = re.search(r"切[上下]げ([○×]).*?値幅比([\d.]+)", w_[0])
                ok = q and q[1] == g("K27_step10") and abs(float(q[2].rstrip(".")) - float(g("K27_値幅の比") or "nan")) < .0015
            else:
                q = re.search(r"(\d+)/(\d+) (\d\d:\d\d)の足が確認の足", w_[0]); tc = g("K42_確認の足の時刻")
                ok = (q and iso.match(tc) and jst(tc) == f"{int(q[1]):02d}-{int(q[2]):02d} {q[3]}") if a == "○" else True
            return w_[0] if ok else own or NO_WORDS
        if k == "K53":
            g = lambda c: self.cell("@K53", i, c)
            out_, need_ = g("K53_外へpips"), g("K53_要るpips")
            if g("K53_線の種類") and re.fullmatch(r"-?[\d.]+", out_):
                v_ = float(out_); where = f"{g('K53_線の種類')}の外へ {v_:.1f}pips" if v_ >= 0 else f"{g('K53_線の種類')}の内側へ {-v_:.1f}pips(外に出ていない)"
                n_ = float(need_) if re.fullmatch(r"[\d.]+", need_) else 0
                tail = (f"要る幅は {n_:.1f}pips" if n_ > 0 else "線の外ならよい")
                return f"損切りは{where}。{tail}。→ {a}"
        if k == "K54":
            w_ = self.words.get((i, k)); st_ = self.B.at[i, "損切り"]
            m_ = w_ and re.search(r"損切り(\d+\.\d+)は(\d+)/(\d+) (\d\d:\d\d)の山谷(\d+\.\d+)の(外|内)", w_[0])
            return w_[0] if m_ and w_[1] == a and abs(float(m_[1]) - float(st_)) < .0015 else own or NO_WORDS
        w_ = None if k in SRC and self.plan_mode else self.words.get((i, k))
        if w_ and w_[1] == a:
            have = [float(x) for x in yen.findall(why)]
            if not own or not self.plan_mode and all(any(abs(float(x) - y_) < .0015 for y_ in have) or not have for x in yen.findall(w_[0])) or all(any(abs(float(x) - y_) < .0015 for y_ in have) for x in yen.findall(w_[0])): return w_[0]
        return own or NO_WORDS                       # 言葉の文が無い・古い行は、今の表の理由の文

    def k05_events(self):
        """介入を公表した会見・強い言葉の会見。-> [(始まり UTC, id, 札)]、理由の表、会見の表、発言の文の表"""
        if not hasattr(self, "k05_"):
            rd_ = lambda p_: pd.read_csv(p_, dtype=str, comment="#").fillna("")
            rp = TAB.parents[1] / "official_remarks" / "data"
            rem = rd_(rp / "remarks.csv").set_index("event_id"); words = rd_(rp / "fx_words.csv")
            rem2 = rd_(TAB / "step_bg2_remarks.csv").set_index("event_id")
            ev = []
            for t_, tab_ in (("介入を公表した会見", "step_bg2_kainyu_all"), ("強い言葉の会見", "step_bg2_strong")):
                x = rd_(TAB / f"{tab_}.csv")
                if "picked" in x: x = x[x["picked"] == "1"]
                for r in x.to_dict("records"):
                    src = rem if r["event_id"] in rem.index else rem2
                    u = src.at[r["event_id"], "datetime_utc"] if r["event_id"] in src.index else ""
                    if u: ev.append((np.datetime64(u.replace(" ", "T"), "ns"), r["event_id"], f"{t_}({r['word']})" if "word" in r else t_))
            tab_k05 = rd_(TAB / "step_bg2_table.csv.gz").drop_duplicates("id").set_index("id")
            for w_ in sorted(set(tab_k05["K05_announced_why"])):           # 答えの理由に挙がった会見も入れる
                for r_ in re.findall(r"R\d{4}", w_):
                    if r_ in rem.index:
                        word = next((q for q in ("断固", "スタンバイ", "最後の警告", "退避勧告", "憂慮") if q in w_), "")
                        ev.append((np.datetime64(rem.at[r_, "datetime_utc"].replace(" ", "T"), "ns"), r_, "介入を公表した会見" if "介入を実施" in w_ else f"強い言葉の会見({word})"))
            uniq = {}
            for e in sorted(ev): uniq.setdefault((e[0], e[2][:4]), e)
            self.k05_ = (sorted(uniq.values()), tab_k05, rem, words)
        return self.k05_

    def k05_said(self, i, a):
        w_ = self.words.get((i, "K05"))
        if not w_ or w_[1] != a: return NO_WORDS
        ev, tab, rem, words = self.k05_events()
        m = self.B.loc[i]; T = np.datetime64(m["入る時刻_utc"][:16], "ns"); E = float(m["入る値段"])
        why = tab.at[i, "K05_announced_why"] if i in tab.index else ""
        hours = lambda t_: (T - t_) / np.timedelta64(1, "h")
        out = [w_[0]]
        ids = re.findall(r"R\d{4}", why)
        for r_ in ids:
            assert r_ in rem.index, ("K05: 会見の記録が無い", i, r_)
            x = rem.loc[r_]; t_ = np.datetime64(x["datetime_utc"].replace(" ", "T"), "ns"); d_ = x["date_local"]
            end = f"〜{x['time_end_local']}" if x["time_end_local"] else ""
            when = f"{int(d_[5:7])}/{int(d_[8:])} {x['time_local']}{end}(日本時間)" if x["time_local"] else f"{int(d_[5:7])}/{int(d_[8:])}(時刻不明)"
            ago = f"、入る {hours(t_):.1f}時間前に始まった" if x["time_local"] else ""
            if "発言:" in why: quote = why.split("発言:", 1)[1].strip()
            else:
                word = next((q for q in ("断固", "スタンバイ", "最後の警告", "退避勧告", "憂慮") if q in why), "")
                sen = words[(words["event_id"] == r_) & words["quote_ja"].str.contains(word or "。", regex=False)]
                quote = sen["quote_ja"].iloc[0] if len(sen) and word else f"(「{word}」を含む発言)"
            quote = quote if len(quote) <= 90 else quote[:89] + "…"
            out.append(f"会見: {when} {x['speaker'][:20]}{ago}。中身: 「{quote}」")
        if not ids:
            out.append("入る前24時間の大臣会見の記録で、理由になる発言・介入の公表は挙がっていない。")
            past = [e for e in ev if e[0] <= T]
            if past: t_, _r, lab = past[-1]; out.append(f"その前で一番新しいもの: {jst(str(t_)[:16])}(日本時間) {lab}、{hours(t_) / 24:.1f}日前。")
        if m["向き"] == "売り": out.append("売りなので 158〜162円の帯は関係しない。")
        elif E < 158: out.append(f"158〜162円の帯の下端 158.000 まで {158 - E:.3f}円。")
        else: out.append(f"入る値段 {E:.3f} は 158円以上。")
        out.append("この項目で見るのは大臣会見の言葉(日銀の発言は答えに使っていない)。")
        return "\n".join(out)

    def numbers(self, k, i, why):
        """欄の数字と理由の文の数字。-> [(列, 欄, 文の数字, "同じ"/"違う"/"文に無い")]"""
        out = []
        tabs = (SRC.get(k, ("",))[0],)
        for col, pat in NUMS.get(k, {}).items():
            v = next((x for x in (self.cell(t_, i, col) for t_ in tabs if not self.plan_mode or rd(self.real(t_)) is not None) if x), "")
            if not v: continue
            if isinstance(pat, tuple): got = [str(why.count(pat[0]))] if "→ 入る向き" in why else []
            else: got = [x.rstrip(".") for x in re.findall(pat, why)]
            if not got: out.append((col, v, "", "文に無い")); continue
            dec = lambda x: len(x.split(".")[1]) if "." in x else 0
            same = any(abs(float(g) - float(v)) <= .51 * 10 ** -min(dec(g), dec(v)) for g in got)
            out.append((col, v, got[0], "同じ" if same else "違う"))
        if k in ("K24", "K41"):
            tc, vc = (("K24_時刻", jst) if k == "K24" else ("K41_足の時刻", lambda t: t[:16]))
            v = self.cell(SRC[k][0], i, tc)
            if iso.match(v): out.append((tc, v, "", "同じ" if vc(v) in why else "違う"))
        return out

    def count(self):
        """全項目 x 全行の、欄と理由の文の数字の違い。"""
        for k in ITEMS:
            ans = self.answers(k); c = {}
            for i, (a, why) in ans.items():
                if i not in self.B.index: continue
                for col, _v, _g, st in self.numbers(k, i, self.said(k, i, a, why) if k == "K23" else why): c.setdefault(col, {"同じ": 0, "違う": 0, "文に無い": 0})[st] += 1
                if k == "K25" and self.k25_mismatch(i, a, why): c.setdefault("K25_state", {"違う": 0})["違う"] += 1
            if c: print(k, len(ans), "行", c, flush=True)

    def same_table_only(self, k):
        if k in SRC or k in ("K23",) or not self.plan_mode: return
        use = {f"@{k}"} | {t for p in self.P if p["項目"] == k and p["種類"] == "答え" for t in (p["元の表"] + "+" + p["理由の表"]).split("+")}
        o = SPEC[k]
        for key in ("val", "t", "px"):
            drop = [q[0] for q in o[key] if q[0] not in use]
            if drop: self.dropped[k] = sorted(set(self.dropped.get(k, []) + drop))
            o[key] = [q for q in o[key] if q[0] in use]

    def pick(self, k, ans):
        order = lambda ids: sorted(ids, key=lambda i: (i in self.seen, hashlib.sha256(f"{SEED}|{k}|{i}".encode()).hexdigest()))
        ok_ids = [i for i in ans if i in self.B.index and i not in self.ban]
        main = [i for i in ok_ids if self.B.at[i, "組_合わせ"] == "主"]
        ok = order([i for i in main if ans[i][0] == "○"]); ng = order([i for i in main if ans[i][0] == "×"]); rest = order([i for i in main if ans[i][0] not in ("○", "×")])
        note = ""
        if ng:
            got = ok[:2] + ng[:2] + (rest[:2 - len(ng[:2])] if len(ng) < 2 else [])
            if len(got) < 4: got += [i for i in ok[2:] + ng[2:] + rest if i not in got][:4 - len(got)]
            if not ok: note = "主に ○ の場面が無い。ある方だけ描く"
        elif k in NO_NG:
            other = order([i for i in ok_ids if ans[i][0] == "×"])
            got = ok[:4] + other[:1]
            why = []
            t = self.table("step_rh2_one_answer")
            if t is not None:
                why = list(dict.fromkeys(re.sub(r"^[^:]*:\s*", "", r) for r in t[t["column"] == k]["one_answer_reason"]))[:1]
            why = "主は 2 倍以上の場面だけを選んだ組" if k == "K56" else why[0] if why else self.onesided.get(k, "理由の記録が無い")
            note = f"主に × が 1 行も無い。なぜ出ないか: {why}" + ("" if other else " 主でない行にも × の例は無い。")
        elif not rest:
            side = [i for i in ok_ids if ans[i][0] == "×"]; got = ok[:4] + order(side)[:1]
            note = f"主に × の場面が無い(主でない行の × は {len(side)})。ある方(○)だけ描く"
        elif not ok:
            got = rest[:4]; note = "主に ○ か × の場面が無い(○ も × も 0)。ある答えだけ描く"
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
            D = DB; y = rd(AUX["tri"]).set_index("id", drop=False).loc[i.replace("_cf", "")]
            out = dict(tf=y.tf, ln=D.line(self.d, y, "upper" if sg > 0 else "lower"), e=None, base=y.tf, x=None)
        self.sc[i] = out
        return out

    def k23(self, i):
        """表(step_cz_k23)と同じ読み方で線を引き直し、止まった足の組を返す。-> {"a"/"d": dict(px, met, tf, stops[(足の終わり, 終わり)])}"""
        if self.cz is None:
            m = _load("fy_cz", "step_cz_k23.py"); B5, AU = m.mods(); self.cz = (B5, AU, m.scene_rows(B5), B5.B.load())
        B5, AU, recs, d = self.cz; r = self.B.loc[i]
        if r["形"] == "c" or i not in recs: return {}
        T_s = r["入る時刻_utc"][:16]; sg = 1 if r["向き"] == "買い" else -1; N = B5.N; pd = B5.pd
        T = np.datetime64(T_s, "ns"); new7 = AU.A.read_all(d, T, sg)[0]; k8 = AU.read_all(d, T, sg)[0]["k36_v8"]
        got = {c: new7[c] for c in ("k36v7_tf", "k36v7_lo", "k36v7_hi", "k36v7_brk_t")}; got["k36_v8"] = k8
        mv = DB.CY.read.__class__ and __import__("types").SimpleNamespace(**pd.read_csv(io.StringIO(pd.DataFrame([got]).to_csv(index=False)), dtype=str, keep_default_na=False).iloc[0].to_dict())
        rr = next(pd.DataFrame([dict(recs[i], time_utc=T_s)]).itertuples(index=False)); L = N.lines2(d, T, sg, rr, mv); stf = L["a"][0] if "a" in L else None; out = {}
        for key in ("a", "d"):
            if key not in L: continue
            tf, lv, lt = L[key][:3]; o, info = B5.count5(d, T, tf, lv, lt, sg, stf or tf); end = np.asarray(d.end[tf], "datetime64[ns]")
            out[key] = dict(px=float(lv), met=str(o["n_1_k05"]), tf=tf, stops=[(end[g[0]["first"] - 1], end[g[-1]["last"]]) for g in info[("1", "k05")][0]])
        return {"a": out["a"]} if "a" in out else {}          # 役割の側は決め 70 で帯になった(丸は場面の線だけ)

    def held_key(self, tf, T):
        """保っている向き(+1/-1/0)と、それを決めた押し安値・戻り高値の足。read.flow_series と同じ手順をたどり直し、向きが同じ事を確かめる。
        4時間足の「日足と同じ向きを保つ」決まりで向きが違う時は、足の代わりに始点を返す。"""
        R = DB.CY.read; i = self.d.n_at(tf, T) - 1; o, h, l, c = self.d.arr[tf]; k = R.WING[tf]; Tp, Lp = R.pivots(self.d, tf)
        z = []; st, e = 0, -1
        for x in range(i + 1):
            j = x - k; sides = ((1, Tp, h), (-1, Lp, -l))
            if j in Tp and j in Lp: sides = sides[::-1] if c[j] > o[j] else sides if c[j] < o[j] else ()
            for kind, P, p_ in sides:
                if j in P:
                    if z and z[-1][0] == kind:
                        if p_[j] > p_[z[-1][1]]: z[-1] = (kind, j)
                    else: z.append((kind, j))
            if st == 0:
                H = next((q for t, q in reversed(z) if t == 1), None); Lo = next((q for t, q in reversed(z) if t == -1), None)
                if H is not None and c[x] > h[H]: st, e = 1, x
                elif Lo is not None and c[x] < l[Lo]: st, e = -1, x
            else:
                if (h[x] > h[e]) if st == 1 else (l[x] < l[e]): e = x
                q = next((q for t, q in reversed(z) if t == -st and q < e), None)
                if q is not None and (c[x] < l[q] if st == 1 else c[x] > h[q]):
                    e += int(np.argmin(l[e:x + 1]) if st == 1 else np.argmax(h[e:x + 1])); st = -st
        assert st == int(R.flow_series(self.d, tf)[0][i]), ("K08: たどり直した向きが読みの向きと違う", tf, str(T))
        q = next((q for t, q in reversed(z) if t == -st and q < e), None) if st else None
        if tf == "H4":
            S, G = R.h4_held(self.d)
            if int(S[i]) != st: return int(S[i]), None, (int(G[i]) if G[i] >= 0 else None)
        return st, q, None

    def bands(self, i):
        """K36 が ○ の帯の全部(K23 の表に並べてある)。-> [(下, 上, 代表か, 足)]"""
        g = lambda c: self.cell(J3.SW.K23T, i, c); raw = g("K23_役割の帯_全部")
        if not raw: return []
        out = []
        for q in raw.split(" / "):
            m_ = re.match(r"(\w+) (\d+\.\d+)〜(\d+\.\d+)", q); assert m_, ("帯の書き方が読めない", i, q)
            lo, hi = float(m_[2]), float(m_[3])
            rep_ = abs(lo - float(g("役割の帯_下"))) < 5e-4 and abs(hi - float(g("役割の帯_上"))) < 5e-4 and m_[1] == g("役割の帯_足")
            out.append((lo, hi, rep_, m_[1]))
        assert len(out) == int(g("K23_○の帯の本数")) and sum(q[2] for q in out) == 1, ("帯の本数か代表が合わない", i, raw)
        return out

    def item_lines(self, k, i, a, why, T, sg):
        """-> (斜めの線 [(足, ln, 色, 太さ, 名前)], 平らな線 [(値段, 名前, 太い)], 時刻 [(t, 名前)], 注 [])"""
        sl, flat, times, notes = [], [], [], []
        if k == "K57" and why.startswith("前から") and not self.cell("@K57", i, "K57_近い線の値段"):
            if "に置いた" in self.said(k, i, a, why): flat.append((float(self.B.at[i, "利確"]), "利確の値段にある山谷", True))
            if "の値段に置いてある" in self.said(k, i, a, why): flat.append((float(self.B.at[i, "利確"]), "利確の値段にある山谷", True))
            return sl, flat, times, notes
        if k == "K05":
            for t_, _r, lab in self.k05_events()[0]:
                if T - np.timedelta64(7, "D") <= t_ <= T: times.append((t_, lab))
            return sl, flat, times, notes
        if k == "K09":
            cols = [self.cell("@K09", i, f"K09_届いた物_{x}") for x in ("種類", "足", "下端", "上端")]
            if cols[0]:
                parts = [q.split("、") for q in cols]; assert len({len(q) for q in parts}) == 1, ("K09: 届いた物の欄の数がそろわない", i, cols)
                for kind, tf_, lo_, hi_ in zip(*parts):
                    lo_, hi_ = float(lo_), float(hi_)
                    if hi_ - lo_ < 5e-4: flat.append((lo_, kind, True))
                    else: self.zones.append((lo_, hi_, kind))
            return sl, flat, times, notes
        if k in ("K29", "K30"):
            names_, vals_ = (self.cell("@K29", i, c) for c in ("K29K30_根拠", "K29K30_根拠の値段"))
            for lab, q in zip(names_.split("、"), vals_.split("、")):
                if not lab: continue
                v = [float(x) for x in q.split("〜")]
                flat += [(x, f"{lab}{'の端' if len(v) > 1 else ''}", len(v) == 1) for x in v]
            if not names_: notes.append("根拠の線・帯は無い")
            if "型の線" in names_.split("、"):
                px_ = float(vals_.split("、")[names_.split("、").index("型の線")]); f_ = rd("step_fs13_cols").drop_duplicates("id").set_index("id").loc[i]
                m_ = re.search(r"見る型=([^(（]+)[(（](M5|M15|H1|H4)足", f_["K33_理由"])
                assert m_ and abs(float(f_["軸_型の値段"]) - px_) < .0015, ("K29/K30: 型の線の値段が型の表と違う", i, px_, f_["軸_型の値段"], f_["K33_理由"][:80])
                kind_ = "首の線" if re.search(r"首 \d+\.\d+", f_["K33_理由"]) else "抜けた線(型の2本の線のうち入る向き)"
                notes.append(f"型の線 {px_:.3f} = {self.rename(i, 'K33', m_[1])}({TFW.get(m_[2], m_[2])})の{kind_}"); self.flags.add((k, i, "⑤"))
            return sl, flat, times, notes
        if k == "K08":
            for tf_, word_ in (("D", "日足"), ("H4", "4時間足")):
                state, q, org = self.held_key(tf_, T)
                said8 = re.search(("日" if tf_ == "D" else "4時間") + "(上|下)", why)          # 表の理由が上・下と言う足は、印の向きも同じ
                assert not said8 or state == (1 if said8[1] == "上" else -1), ("K08: 印の向きが表の理由と違う", i, tf_, said8[1], state)
                o_, h_, l_, c_ = self.d.arr[tf_]; end_ = np.asarray(self.d.end[tf_], "datetime64[ns]")
                if q is not None:
                    px_ = float((l_ if state > 0 else h_)[q]); lab = f"{word_}の{'押し安値' if state > 0 else '戻り高値'}"
                    flat.append((px_, lab, tf_ == "D")); times.append((end_[q], lab))
                    notes.append(f"{word_}は{'上' if state > 0 else '下'}向きを保つ。{lab} {px_:.3f} を終値で越えるまで変えない")
                elif state and org is not None:
                    px_ = float((l_ if state > 0 else h_)[org]); lab = f"{word_}の今の向きの始点"
                    flat.append((px_, lab, False)); times.append((end_[org], lab))
                    notes.append(f"{word_}は日足と同じ{'上' if state > 0 else '下'}向きを保つ(始点 {px_:.3f} からの波の 61.8% を戻すまで)")
                else: notes.append(f"{word_}は向きが決まる山・谷がまだ無い")
        if k == "K23":
            g = lambda c: self.cell(J3.SW.K23T, i, c); v = g("場面の線_値段"); got = self.k23(i)
            if v:
                flat.append((float(v), "場面の線", True)); notes.append(f"場面の線(抜けて戻った線): 4条件のうち {g('場面の線_条件数')} 個を満たす")
                if "a" in got:
                    g_ = got["a"]; assert abs(g_["px"] - float(v)) < 2e-3, ("K23: 引き直した線が表と違う", i, g_["px"], v)
                    notes.append(f"場面の線: 止まった回数 {len(g_['stops'])}回(丸Aと番号。{TFW.get(g_['tf'], g_['tf'])}で数えた)")
                else: notes.append("場面の線: 止まった足は引き直せないので丸なし")
            if not v and not g("K23_役割の帯_全部"): notes.append("近い線も帯も無い(表に値段が無い)")
            return sl, flat, times, notes
        if k not in SCENE_LINE: return sl, flat, times, notes
        L = self.scene_line(i); end_of = lambda tf: np.asarray(self.d.end[tf], "datetime64[ns]")
        if k == "K20":
            t_ = AUX["k20_line_tri" if i.endswith("_cf") else "k20_line"]
            t1, p1, t2, p2 = (self.cell(t_, i, c) for c in ("端1_t", "端1", "端2_t", "端2"))
            old_ = self.table(t_).drop_duplicates("id").set_index("id")["K20_need"].get(i, "") if self.table(t_) is not None else ""
            if old_ != a: notes.append("青い線は描かない(線の端がある古い表の答えが、今の答えと違う)")
            elif iso.match(t1) and iso.match(t2):
                tf = {"5分足": "M5", "15分足": "M15"}.get(self.cell(t_, i, "線の足"), self.cell(t_, i, "線の足")) or L["base"]
                ia, ib = (int(np.searchsorted(end_of(tf), np.datetime64(v[:16].replace(" ", "T"), "ns"), "left")) for v in (t1, t2))
                sl.append((tf, (ia, float(p1), ib, (float(p2) - float(p1)) / (ib - ia)), "#0d47a1", 2.2, "条件だけで消えた線"))
                notes.append("青い線=数えた線(条件だけで消えた、そばの線)。紫=場面の線")
            else: notes.append("そばに、条件だけで消えた線は無い")
        if k == "K22":
            g = lambda c: self.cell("@K22", i, c)
            m = self.B.loc[i]; E = float(m["入る値段"]); side = lambda v: "損切りの側" if sg * (v - E) < 0 else "利確の側"
            tf = g("K22_場面の足") or L["base"]
            if g("K22_形で足りる") == "True":
                assert L["ln"] is not None, ("K22: 場面の斜めの線が引き直せない", i)
                v = L["ln"][1] + L["ln"][3] * (self.d.n_at(L["tf"], T) - L["ln"][0])
                sl.append((L["tf"], L["ln"], "#0d47a1", 2.2, "場面の線")); notes.append(f"場面の線(斜め・三角)は入る値段の{side(v)}")
                return sl, flat, times, notes
            if tf in ("M5", "M15"):
                read_ = DB.CY.read; q = read_.pattern(self.d, T, tf); S_ = read_.slants(self.d, T, tf); read_.add_pattern_lines(self.d, T, tf, S_, q)
                n = self.d.n_at(tf, T); n5 = self.d.n_at("M5", T); A = float(self.d.X["atr"]["M5"][n5 - 1]); all_ = S_["upper"] + S_["lower"]
                if not all_: notes.append("斜めの線が無い"); return sl, flat, times, notes
                at_ = [DB.CY.read.v6h.at(e["ln"], n) for e in all_]; best = min(range(len(all_)), key=lambda j: abs(at_[j] - E)); dist = abs(at_[best] - E) / A
                said = g("K22_距離_入る値段から"); assert not said or abs(dist - float(said)) <= .011, ("K22: 引き直した一番近い線の距離が表と違う", i, round(dist, 3), said)
                assert (dist <= 2 + 1e-9) == (a == "○"), ("K22: 引き直した線の距離が表の答えと合わない", i, round(dist, 3), a)
                for j, e in enumerate(all_):
                    sl.append((tf, e["ln"], "#0d47a1" if j == best else "#b39ddb", 2.2 if j == best else .9, "一番近い斜めの線" if j == best else ""))
                notes.append(f"斜めの線 {len(all_)}本。青=入る値段に一番近い線({dist:.2f}本分)。その線は入る値段の{side(at_[best])}")
            return sl, flat, times, notes
        if L["ln"] is None: notes.append("場面の線が無い"); return sl, flat, times, notes
        tf, ln = L["tf"], L["ln"]; sl.append((tf, ln, "#6a1b9a", 2.2, "場面の線" if k in ("K17", "K18", "K20") else "抜けた線"))
        e = L["e"]
        m_ = re.search(r"(20\d\d-\d\d-\d\dT\d\d:\d\d)〜(20\d\d-\d\d-\d\dT\d\d:\d\d)", why)
        if m_ and e is not None:
            same = (str(e.get("a_t", ""))[:16], str(e.get("b_t", ""))[:16]) == (m_[1], m_[2])
            notes.append("線の両端の時刻は理由の文と同じ" if same else "注意: 描いた線の両端の時刻が理由の文と違う")
        if k == "K18" and e is not None and e.get("N") and tf in ("M5", "M15"):
            px = self.d.arr[tf][1 if sg > 0 else 2]; live = broke = 0; slopes = []
            for q in self.I.owner_lines(self.d, tf, sg > 0, e["born"], e["N"])[1]:
                if (q["a"], q["b"]) == (int(ln[0]), int(ln[2])): continue          # 場面の線
                bad_ = q["cross"] or q["dead"]; broke += bad_; live += not bad_
                sl.append((tf, (q["a"], float(px[q["a"]]), q["b"], sg * q["slope"]), "#c4c4c4" if bad_ else "#00b0ff", .6 if bad_ else 1.8, ""))
                if not bad_: slopes.append(f"{100 * abs(q['slope']):.2f}"); self.flags.add((k, i, "⑥"))
            m18 = re.search(r"割れた(\d+)本", why); assert not m18 or int(m18[1]) == broke, ("K18: 割れた線の数が理由の文と違う", i, broke, m18[1])
            notes.append(f"水色の点線(紫の上に重ねた)=割れていないほかの線 {live}本(これと比べる)" + (f"。傾き 相手 {'・'.join(slopes)} / 場面の線 {100 * abs(ln[3]):.2f}(pips/本)" if slopes else ""))
            notes.append(f"ごく薄い点線=割れた線 {broke}本。割れた {broke} 本は比べない")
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
        if t == "@K14_足": v = self.cell("@K14", i, "K14_足")
        elif t == "@K25足": m = K25NEW.search(why) or K25PLAIN.search(why); v = {"5分足": "M5", "15分足": "M15", "1時間足": "H1"}.get(m[1], m[1]) if m else base
        elif t == "@K36足": v = self.cell(SRC["K36"][0], i, "K36_帯の足")
        elif t == "@K40足": v = self.cell(SRC["K40"][0], i, "K40_足の分足")
        else: v = base
        v = {"5分足": "M5", "15分足": "M15", "1時間足": "H1", "4時間足": "H4"}.get(v, v)
        return v if v in TFJ else (base if base in TFJ else "M5")

    def panel(self, ax, tx, k, i, a, why):
        spec = SPEC[k]; m = self.B.loc[i]; sg = 1 if m["向き"] == "買い" else -1; T = np.datetime64(m["入る時刻_utc"][:16], "ns")
        num = lambda s: float(s) if re.fullmatch(r"-?\d+(\.\d+)?", str(s).strip()) else None
        E, st, tp = (num(m[c]) for c in ("入る値段", "損切り", "利確"))
        tf = self.tf_of(spec, i, why)
        self.zones, self.noline, vlines = [], False, []
        slines, flat, times2, notes2 = self.item_lines(k, i, a, why, T, sg)
        if slines: tf = slines[0][0]
        k23 = self.k23(i) if k == "K23" else {}
        if k == "K23" and not self.cell(J3.SW.K23T, i, "場面の線_値段"): k23.pop("a", None)          # 決め91:斜めの線の場面に水平の場面の線は無い。前の線の点は描かない
        if k23:
            first = min((t_[0] for g_ in k23.values() for t_ in g_["stops"]), default=T)
            for tf in ([q["tf"] for q in k23.values()][:1] + ["H1", "H4", "D"]):
                if tf in TFJ and self.d.n_at(tf, T) - int(np.searchsorted(np.asarray(self.d.end[tf], "datetime64[ns]"), first, "left")) <= 500: break
        o, h, l, c = self.d.arr[tf]; end = np.asarray(self.d.end[tf], "datetime64[ns]"); n = self.d.n_at(tf, T)
        lines, times, notes = list(flat), list(times2), list(notes2)
        for name, col, lab in spec["px"]:
            v = num(self.cell(name, i, col))
            if v is not None: lines.append((v, lab, True))
        for name, col, lab in spec["t"]:
            v = self.cell(name, i, col)
            if iso.match(v): times.append((np.datetime64(v[:16].replace(" ", "T"), "ns"), lab))
        if k == "K28":
            for lab, t_ in re.findall(r"(外へ出た足|決めた足) (\d{4}-\d\d-\d\dT\d\d:\d\d)", why): times.append((np.datetime64(t_, "ns"), lab))
        if spec["parse"] and E is not None:
            # 線にするのは、絵に出す文にある値段だけ(表の理由にしか無い値段は、読む人には出どころが分からない)
            for s in dict.fromkeys(yen.findall(why if self.plan_mode else self.said(k, i, a, why))):
                v = float(s)
                if abs(v - E) < 2 and all(abs(v - q[0]) > .0015 for q in lines) and min(abs(v - x) for x in (E, st or E, tp or E)) > .0015 and len(lines) < 6: lines.append((v, "理由の文の値段", False))
        use_gb = k == "K31"
        if use_gb:                                           # 今の表(step_gb2_cols)の帯と波
            g_ = lambda c_: self.cell(SRC["K31"][0], i, c_)
            for c_, lab in (("K31_帯の下端", "戻りの帯の下"), ("K31_帯の上端", "戻りの帯の上")):
                if num(g_(c_)) is not None: lines.append((num(g_(c_)), lab, False))
            for tc, vc, lab in (("K31_波の始まりの時刻", "K31_波の始まりの値段", "波の始点"), ("K31_波の終わりの時刻", "K31_波の終わりの値段", "波の先(戻りを測る端)")):
                if iso.match(g_(tc)) and num(g_(vc)) is not None: times.append((np.datetime64(g_(tc)[:16], "ns"), f"{lab} {num(g_(vc)):.3f}"))
        elif False:
            w = DB.CY.read.wave_big(self.d, "H4", T)
            if w.get("ok"):
                half = w["end_px"] - .5 * (w["end_px"] - w["start_px"])
                for v in (w["band_lo_px"], w["band_hi_px"]): lines.append((v, "戻りの帯 50%" if abs(v - half) < .002 else "戻りの帯 61.8%", False))
                times += [(np.datetime64(w["start_t"], "ns"), f"波の始点 {w['start_px']:.3f}"), (np.datetime64(w["end_t"], "ns"), f"波の先(戻りを測る端) {w['end_px']:.3f}")]
                notes.append(f"4時間足の波: 向き{'上' if w['dir'] > 0 else '下'} 幅{w['pips']}pips 今の戻り{100 * w['now_ret']:.0f}% 一番深い戻り{100 * w['depth']:.0f}%")
            else: notes.append("4時間足の波が取れない")
        shape, shape33 = [], []
        if k == "K25" and (("2本の線" in why or "2 本の線" in why) or re.search(r"形=(?!なし)", why) or K25PLAIN.search(why)):
            q = DB.CY.read.pattern(self.d, T, tf) if tf in ("M5", "M15") else {}; said_ = re.search(r"形=([^、]*)、", why) or ((None, m_[2]) if (m_ := K25PLAIN.search(why)) else None)
            if q.get("U") is None or q.get("Dn") is None:
                self.noline = True; notes.append(f"線が無い(理由: {TFW.get(tf, tf)}の形の 2 本の線は、この絵の道具では引き直せない)")
            else:
                if said_ and said_[1] not in ("なし",):
                    names = (q["name"], self.rename(i, "K25", q["name"]))
                    assert said_[1] in names or (said_[1].startswith("線の抜けだけ") and q["name"] == "なし"), ("K25: 引き直した形の名前が理由の文と違う", i, names, said_[1])
                shape = [(q["U"], "上の線"), (q["Dn"], "下の線")]
                notes.append("紫の斜め線=2本の線(丸が線を決めた2点)")
                for hm_ in re.findall(r"\((\d\d-\d\d \d\d:\d\d)\)", why):
                    times.append((np.datetime64(f"{T.astype('datetime64[Y]')}-{hm_.replace(' ', 'T')}", "ns"), "抜けた足"))
                for mo_, dd_, hm_ in re.findall(r"(\d{1,2})/(\d{1,2}) (\d\d:\d\d)抜け", why):          # 今の文の時刻は日本時間
                    times.append((np.datetime64(f"{str(T)[:4]}-{int(mo_):02d}-{int(dd_):02d}T{hm_}", "ns") - np.timedelta64(9, "h"), "抜けた足"))
                    self.flags.add((k, i, "②"))
        if k == "K25":
            views = [m_ for q_ in why.split(" / ") if (m_ := re.match(r"(.+?)=(○|×|まだ)(.*)", q_))]
            for n_, m_ in enumerate(views, 1):
                name_ = "抜けの見方" if m_[1].startswith("抜け") else "収束の形の見方"
                year_ = str(T)[:4]
                tail_ = re.sub(r"(\d\d)-(\d\d) (\d\d:\d\d)", lambda t_: jst(np.datetime64(f"{year_}-{t_[1]}-{t_[2]}T{t_[3]}", "ns")), m_[3])
                if tail_ != m_[3]: self.flags.add((k, i, "②")); tail_ += "(日本時間)"
                notes.append(self.rename(i, k, f"見方{n_} {name_}={m_[2]}{tail_}"))   # 形の名前は理由の文と同じ直し方
            if len(views) > 1: notes.append(f"上の答え {a} は、この {len(views)} つの見方を合わせた物")
            w_ = rd("step_wd12_k25")
            for r_ in (w_[w_["id"] == i].to_dict("records") if w_ is not None else []):
                notes.append(f"読み直し: {r_['形']}は「{r_['分け']}」(入る時の上の線 {r_['上']}・下の線 {r_['下']})")
        h1_ = re.search(r"1時間足の(上昇三角|下降三角|対称三角|上昇ウェッジ|下降ウェッジ)", self.said(k, i, a, why)) if k == "K25" else None
        if h1_:
            self.flags.add((k, i, "③")); self.noline = False; shape = []; notes = [q for q in notes if not q.startswith("線が無い")]
            if not hasattr(self, "_d2"): self._d2 = _load("fy_dn", "step_dn_cols.py").load()[1]
            d2 = self._d2; q = DB.CY.read.pattern(d2, T, "H1")
            assert q.get("name") and (h1_[1] in (q["name"], self.rename(i, "K25", q["name"]))), ("K25: 1時間足の形の名前が理由の文と違う", i, q.get("name"), h1_[1])
            tf = "H1"; e2_ = np.asarray(d2.end["H1"], "datetime64[ns]"); e1_ = np.asarray(self.d.end["H1"], "datetime64[ns]")
            for ln_, nm_ in ((q["U"], "上の線"), (q["Dn"], "下の線")):
                ia, ib = int(ln_[0]), int(ln_[2]); ja, jb = (int(np.searchsorted(e1_, e2_[m_], "left")) for m_ in (ia, ib))
                assert e1_[ja] == e2_[ia] and e1_[jb] == e2_[ib], ("K25: 1時間足の足の時刻が合わない", i)
                shape.append(((ja, ln_[1], jb, ln_[3] * (ib - ia) / (jb - ja), ln_[4] if len(ln_) > 4 else []), nm_))
            self.noline = False; notes.append(f"紫の斜め線=1時間足の{h1_[1]}の2本の線(丸が線を決めた2点)")
        marks, neck = [], None
        if k in ("K33", "K34", "K38", "K39") and (m_ := SHAPE.search(why)):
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
                assert all(b_ - a_ > 1 for (a_, _v), (b_, _w) in zip(marks, marks[1:])), ("型の点の間に足が無い", i)
                mids = [(a_ + 1 + int(f_(px[a_ + 1:b_])), float(px[a_ + 1 + int(f_(px[a_ + 1:b_]))])) for (a_, _v), (b_, _w) in zip(marks, marks[1:])]
                neck = mids if "三尊" in m_[1] and len(mids) == 2 else [(mids[0][0], (max if low else min)(v for _j, v in mids))]
                refs = []
                q33 = re.search(r"首 (\d+\.\d+)", self.cell("@K33", i, "K33_理由"))
                if q33 and m_[1] in self.cell("@K33", i, "K33_理由"): refs.append(("K33の理由の首", float(q33[1])))
                for lab_, ref_ in refs:
                    d_ = 100 * min(abs(v - ref_) for _j, v in neck)
                    assert d_ <= .1 + 1e-6, ("首の線が表の首と違う", i, lab_, ref_, [v for _j, v in neck], round(d_, 1))
                notes.append("紫の点線=首(点と点の間の一番外。端の足は含めない)" + ("" if refs else "。表に首の値段が無いので照らしていない"))
            elif m_[3] == "線の点": notes.append("丸=型の線を決めた点(三角・ウェッジは首の線が無い)")
        if k in ("K33", "K34", "K38", "K39") and (m_ := SHAPE.search(why)) and m_[3] == "線の点":
            pts_ = [float(x[2]) for x in re.findall(r"(\d\d-\d\d) (\d\d:\d\d) (\d+\.\d+)", m_[4])]
            if i.endswith("_cf"):
                y_ = self.table(AUX["tri"]).set_index("id", drop=False).loc[i[:-3]]; two = [DB.line(self.d, y_, "upper"), DB.line(self.d, y_, "lower")]
            else:
                pat = DB.CY.read.pattern(self.d, T, tf); two = [pat.get("U"), pat.get("Dn")]
                if any(ln is None for ln in two):           # 型の名前が無い時は、狭くなる斜めの線の組(型を見る側と同じ読み方)
                    r_ = DB.CY.read; L2 = dict(upper=[], lower=[]) if pat["name"] != "なし" else r_.slants(self.d, T, tf); r_.add_pattern_lines(self.d, T, tf, L2, pat)
                    two = [L2[q_][0]["ln"] if L2[q_] else None for q_ in ("upper", "lower")]
            assert all(ln is not None for ln in two), ("型の 2 本の線が引き直せない", i)
            for ln in two:
                for j_ in (ln[0], ln[2]):
                    v_ = ln[1] + ln[3] * (j_ - ln[0]); assert min(abs(v_ - x) for x in pts_) <= .0015, ("型の線の点が理由の文の点に無い", i, round(v_, 3), pts_)
            shape33 += [(two[0], "上の線"), (two[1], "下の線")]
            if q_ := re.search(r"入る向きの線\(今の値段 (\d+\.\d+)\)", why):
                ln = two[0 if sg > 0 else 1]; gap = 100 * abs(ln[1] + ln[3] * (self.d.n_at(tf, T) - ln[0]) - float(q_[1]))
                assert gap <= .1 + 1e-6, ("入る向きの線の今の値段が理由の文と違う", i, round(gap, 2))
            notes.append("紫の斜め線=型の2本の線(丸が線を決めた2点)。番号の丸=理由の文の点")
        if k == "K33":
            for s_, lab in re.findall(r"(\d\d-\d\d \d\d:\d\d) (?:に(抜け))", why) + [(x, "抜け") for x in re.findall(r"抜け失敗\((\d\d-\d\d \d\d:\d\d)", why)]:
                times.append((np.datetime64(f"{T.astype('datetime64[Y]')}-{s_.replace(' ', 'T')}", "ns"), "抜けた足"))
        if k == "K54":
            m_ = re.search(r"(\d+)/(\d+) (\d\d:\d\d)の山谷(\d+\.\d+)", self.said(k, i, a, why))
            assert m_, ("K54: 損切りを置いた山・谷が文に無い", i)
            ts = np.datetime64(f"{T.astype('datetime64[Y]')}-{int(m_[1]):02d}-{int(m_[2]):02d}T{m_[3]}", "ns") - np.timedelta64(9, "h"); v = float(m_[4])
            j0 = int(np.searchsorted(end, ts, "left")); near = [(min(abs(h[j] - v), abs(l[j] - v)), abs(j - j0), j) for j in range(max(0, j0 - 12), min(n, j0 + 13))]
            assert near and min(near)[0] <= .0015, ("K54: 文の時刻の近くに、その値段の山・谷の足が無い", i, v)
            marks.append((min(near)[2], v))
            notes.append(f"丸=損切りを置いた山・谷 {v:.3f}({jst(end[min(near)[2]])})。損切り {st:.3f} はそこから{'下へ' if st < v else '上へ'} {100 * abs(st - v):.1f}pips")
        if k == "K53" and "斜め" in self.cell("@K53", i, "K53_線の種類"):
            v = float(self.cell("@K53", i, "K53_線")); cand = []
            L_ = self.scene_line(i)
            if L_["ln"] is not None: cand.append((L_["tf"], L_["ln"]))
            for tf_ in ("M5", "M15"):
                S_ = DB.CY.read.slants(self.d, T, tf_); q_ = DB.CY.read.pattern(self.d, T, tf_)
                DB.CY.read.add_pattern_lines(self.d, T, tf_, S_, q_)
                cand += [(tf_, e_["ln"]) for e_ in S_["upper"] + S_["lower"]]
            hit = [(100 * abs(ln[1] + ln[3] * (self.d.n_at(tf_, T) - o_ - ln[0]) - v), tf_, ln) for tf_, ln in cand for o_ in (0, 1)]
            hit = [q for q in hit if q[0] <= .1 + 1e-6]
            assert hit, ("K53: 値段が合う斜めの線が引き直せない", i, v)
            _d, tf_, ln = min(hit, key=lambda q: q[0])
            tf = tf_; o, h, l, c = self.d.arr[tf]; end = np.asarray(self.d.end[tf], "datetime64[ns]"); n = self.d.n_at(tf, T)
            slines = [(tf, ln, "#e67e22", 2.4, "損切りが越える斜めの線")]; lines = [q_ for q_ in lines if q_[1] != "損切りが越える線"]
        broke = None
        if shape:
            first = max(int(ln[2]) for ln, _n in shape) + 1
            for j in range(first, n):
                u_, d_ = (ln[1] + ln[3] * (j - ln[0]) for ln, _n in shape)
                if c[j] > u_ + 1e-9 or c[j] < d_ - 1e-9: broke = j; break
            if broke is None: notes.append("まだ 2 本の線の間(終値で抜けた足は無い)")
            else:
                times.append((end[broke], "線を抜けた足")); notes.append(f"薄い青の帯=終値が初めて2本の線の外に出た足 {jst(end[broke])}")
        a0 = max(0, n - spec["span"])
        for j, _v in marks: a0 = max(0, min(a0, j - 5))
        stops = []
        for key, g_ in k23.items():
            for q, (t0, _t1) in enumerate(g_["stops"]):
                j0_ = int(np.searchsorted(end, t0, "right")); j1_ = max(min(int(np.searchsorted(end, _t1, "left")), n - 1), j0_)
                if j0_ < n:          # その足の時間の中で、線に一番近く届いた足
                    j = min(range(j0_, j1_ + 1), key=lambda j_: (max(l[j_] - g_["px"], g_["px"] - h[j_], 0), min(abs(h[j_] - g_["px"]), abs(l[j_] - g_["px"]))))
                    reach(h, l, j, g_["px"], f"K23 {i} {'A' if key == 'a' else 'B'}{q + 1}"); stops.append((j, g_["px"], f"{'A' if key == 'a' else 'B'}{q + 1}", "#e65100" if key == "a" else "#0d47a1", key)); a0 = max(0, min(a0, j - 3))
        for ln, _n in shape: a0 = max(0, min(a0, max(int(ln[0]) - 3, n - 260)))
        dropped = []
        if k == "K24":          # ひげが短くて数えなかった足。(足の番号, ひげの先, 時刻, pips, 普段の値幅の何本分)
            for q in dict.fromkeys(x for x in self.cell("@K24", i, "K24_ひげで落とした足").split(";") if x):
                t_, pp, ratio = q.split(" "); t_ = np.datetime64(t_, "ns"); j = int(np.searchsorted(end, t_, "left"))
                assert j < n and end[j] == t_, ("K24: 落とした足の時刻の足が無い", i, q, tf)
                wick = min(o[j], c[j]) - l[j] if sg > 0 else h[j] - max(o[j], c[j])
                assert abs(100 * wick - float(pp[:-4])) < .051, ("K24: 落とした足のひげの長さが表と違う", i, q, round(100 * float(wick), 2))
                dropped.append((j, float(l[j] if sg > 0 else h[j]), t_, pp[:-4], ratio))
                if n - j < 400: a0 = max(0, min(a0, j - 8))
        for t, _lab in times:
            j = int(np.searchsorted(end, t, "left"))
            if j < n and n - j < 400: a0 = max(0, min(a0, j - 8))
        conv_ = []
        for q in slines:
            if q[0] == tf: conv_.append(q); continue
            src = np.asarray(self.d.end[q[0]], "datetime64[ns]"); ln_ = q[1]; last = self.d.n_at(q[0], T) - 1
            ia = int(ln_[0]); ib = max(last, ia + 1); va, vb = ln_[1], ln_[1] + ln_[3] * (ib - ia)
            ja = int(np.searchsorted(end, src[ia], "left")); jb = max(int(np.searchsorted(end, src[min(ib, len(src) - 1)], "left")), ja + 1)
            conv_.append((tf, (ja, va, jb, (vb - va) / (jb - ja)), q[2], 1.99, q[4] + f"({TFW.get(q[0], q[0])}の線)" if q[4] else ""))          # 太さ 1.99 = 点の丸は付けない
            self.flags.add((k, i, "④"))
        slines = conv_
        for q in slines:
            if q[3] >= 2: a0 = max(0, min(a0, max(int(q[1][0]) - 3, n - 260)))
        pts27, boxes = [], []
        if k in ("K27", "K42"):
            brk = self.cell("@K27", i, "抜けの始まり")
            if iso.match(brk):
                tb = np.datetime64(brk[:16], "ns"); jb = int(np.searchsorted(end, tb, "left")); a0 = max(0, jb - 60)
                e27 = self.cell("@K27", i, "K27の足")
                if k == "K27" and e27 in TFJ:
                    e_ = np.asarray(self.d.end[e27], "datetime64[ns]"); H_, L_ = self.d.arr[e27][1], self.d.arr[e27][2]
                    ref = self.d.n_at(e27, tb - np.timedelta64(5, "m")); px_ = L_ if sg > 0 else H_; f_ = np.argmin if sg > 0 else np.argmax
                    i0, i1 = ref - 20 + int(f_(px_[ref - 20:ref - 10])), ref - 10 + int(f_(px_[ref - 10:ref])); gap = round(100 * sg * float(px_[i1] - px_[i0]), 1)
                    tab_ = num(self.cell("@K27", i, "K27_step10_差pips")) if not self.plan_mode else None
                    assert tab_ is None or abs(gap - tab_) < .051, ("K27: 比べた点が表と違う", i, gap, tab_)
                    word_ = "安値" if sg > 0 else "高値"
                    pts27 = [(e_[j], float(px_[j]), f"{word_}{q + 1}") for q, j in enumerate((i0, i1))]
                    notes.append(f"青の丸=比べた2つの{word_}(抜けた足の前10本と、その前の10本): {px_[i0]:.3f} → {px_[i1]:.3f}、2つ目は1つ目の{'上へ' if px_[i1] > px_[i0] else '下へ'} {abs(gap):.1f}pips({'切り上げ' if sg > 0 else '切り下げ'}{'あり' if gap > 0 else '無し'})")
                    w = []
                    for x0, x1 in ((ref - 20, ref - 10), (ref - 10, ref)):
                        top, bot = float(H_[x0:x1].max()), float(L_[x0:x1].min()); w.append(top - bot); boxes.append((e_[x0], e_[x1 - 1], bot, top))
                    ratio = num(self.cell("@K27", i, "K27_値幅の比"))
                    assert (gap > 0) == (self.cell("@K27", i, "K27_step10") == "○"), ("K27: 切り上げ/下げの○×が表と違う", i, gap)
                    assert ratio is None or abs(w[1] / w[0] - ratio) < .0015, ("K27: 値幅の比が表と違う", i, w, ratio)
                    notes.append(f"青の点線の箱=値幅を比べた10本ずつ: {100 * w[0]:.1f}pips → {100 * w[1]:.1f}pips")
                    a0 = max(0, min(a0, int(np.searchsorted(end, e_[ref - 20], "left")) - 3))
                if k == "K42":
                    tc = self.cell("@K27", i, "K42_確認の足の時刻"); n5 = self.d.n_at("M5", T)
                    first = self.d.n_at("M5", tb) - 1; bars = self.I._m5(dict(d=self.d), first, n5)
                    if iso.match(tc):
                        q = self.d.n_at("M5", np.datetime64(tc[:16], "ns")) - 1
                        notes.append(f"確かめの足(5分足 {jst(tc)} に閉じた足)の実体は、普段の値幅の {bars[q - first]['body']:.2f}本分")
                    else:
                        same = [b["body"] for b in bars if b["colour"] == sg]
                        notes.append(f"入るまでに確かめの足は無い。向きが同じ足の一番大きい実体は普段の値幅の {max(same):.2f}本分" if same else "抜けた向きの色の足が無い")
        if k == "K50":
            a0, n50 = self.q1_marks(i, tf, T, a0, marks50 := [], lines)
            notes += n50
        near_, tipbar = [], None
        if a == "×" and (k == "K09" and not self.zones and not lines or k == "K40" or k == "K36" and not self.bands(i) and "帯が無い" in why):
            near_, tipbar = self.near(k, i, T, sg, why, notes)
        away = self.away24(i, T, sg) if k == "K24" and tf == "M5" else None
        if away: a0 = max(0, min(a0, away[0] - 8))
        slant = self.slant_line(i, T, end, why) if k in ("K24", "K27", "K28", "K41", "K42", "K43") else None
        if slant:
            self.flags.add((k, i, "①"))
            lines = [q for q in lines if q[1] != "理由の文の値段"]
        km = self.k43_marks(i) if k in ("K43", "K50") else None
        if km: a0 = max(0, min(a0, int(np.searchsorted(end, km["peak"][0], "left")) - 6, *([int(np.searchsorted(end, km["line"][0][0], "left")) - 12] if k == "K50" else [])))
        if km and k == "K43" and getattr(self, "zoom43", False): a0 = max(0, int(np.searchsorted(end, km["line"][0][0], "left")) - 36)          # 抜けの 3 時間前から
        xs = np.arange(a0, n); fb = self.forming(tf, T); nx = len(xs) + (1 if fb else 0)
        if k == "K57" and tp is not None: ax.axhspan(tp - .03, tp + .03, color="#2471a3", alpha=.15)
        for p, j in enumerate(xs):
            col = "#2e7d32" if c[j] >= o[j] else "#d32f2f"; ax.plot([p, p], [l[j], h[j]], color=col, lw=.7)
            ax.add_patch(Rectangle((p - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), (h[a0:n].max() - l[a0:n].min()) / 600 if n > a0 else .001), color=col))
        lo = float(l[a0:n].min()) if n > a0 else (E or 100) - .5; hi = float(h[a0:n].max()) if n > a0 else (E or 100) + .5; rng = max(hi - lo, .05)
        if fb:
            fo, fh, fl, fc = fb; p = len(xs); col = "#a5d6a7" if fc >= fo else "#ef9a9a"
            ax.plot([p, p], [fl, fh], color=col, lw=1); ax.add_patch(Rectangle((p - .35, min(fo, fc)), .7, max(abs(fc - fo), (hi - lo) / 600), color=col))
            lo, hi = min(lo, fl), max(hi, fh); rng = max(hi - lo, .05)
        bands_ = self.bands(i) if k in ("K36", "K23") else []
        if bands_: lines = [q for q in lines if q[1] not in ("帯の下", "帯の上")]
        for lo_, hi_, _r, _t in bands_:          # 帯は端まで絵に入れる
            lo, hi = min(lo, lo_), max(hi, hi_)
        for lo_, hi_, _n in self.zones: lo, hi = min(lo, lo_), max(hi, hi_)
        shown = [v for v in [E, st if k in ("K20", "K28", "K52", "K53", "K54", "K56") else None, tp if k in ("K10", "K56", "K57", "K52") else None] if v is not None] + [q[0] for q in lines]
        for v in shown:
            if lo - 1.5 * rng < v < hi + 1.5 * rng: lo, hi = min(lo, v), max(hi, v)
        for lo_, hi_, _n in near_:
            lo, hi = min(lo, lo_), max(hi, hi_)
        pad = .08 * max(hi - lo, .05); lo, hi = lo - pad, hi + pad; right = len(xs) + .8
        for ln, _n in shape:
            end_y = ln[1] + ln[3] * (n - ln[0]); m_ = .04 * (hi - lo); lo, hi = min(lo, end_y - m_), max(hi, end_y + m_)
        if times: hi += .42 * (hi - lo)          # 矢印の札を置く上の空き
        labels = []

        for _tf, ln, color, lw, name in slines:
            j0 = max(int(ln[0]), a0); jj = np.arange(j0, n + 1); yy = ln[1] + ln[3] * (jj - ln[0])
            if not len(jj): continue
            ax.plot(jj - a0, yy, color=color, lw=lw, ls=":" if color == "#c4c4c4" else (0, (3, 3)) if color == "#00b0ff" else "-", zorder=1.2 if color == "#c4c4c4" else 4 if color == "#00b0ff" else 2 if lw < 2 else 3)
            if lw >= 2:
                for j in (ln[0], ln[2]) if abs(ln[3]) > 1e-12 else ():          # 水平の線の両端は触れた点ではないので丸を置かない
                    if j >= a0: v_ = ln[1] + ln[3] * (j - ln[0]); reach(h, l, int(j), v_, f"{k} {i} 斜めの線の点"); ax.plot([j - a0], [v_], "o", color=color, ms=5)
                if lo < yy[-1] < hi and name: labels.append([(yy[-1] - lo) / (hi - lo), f"{name} {yy[-1]:.3f}", color])

        def hline(v, lab, color, lw, ls):
            if lo < v < hi:
                ax.axhline(v, color=color, lw=lw, ls=ls); labels.append([(v - lo) / (hi - lo), f"{lab} {v:.3f}", color])
            else: notes.append(f"{lab} {v:.3f} は絵の外")
        for ln, name in shape + shape33:
            j0 = max(int(ln[0]), a0); jj = np.arange(j0, n + 1); yy = ln[1] + ln[3] * (jj - ln[0])
            ax.plot(jj - a0, yy, color="#6a1b9a", lw=1.8)
            for j in (ln[0], ln[2]):
                if j >= a0: v_ = ln[1] + ln[3] * (j - ln[0]); reach(h, l, int(j), v_, f"{k} {i} {name}の点"); ax.plot([j - a0], [v_], "o", color="#6a1b9a", ms=6)
            if lo < yy[-1] < hi: labels.append([(yy[-1] - lo) / (hi - lo), f"{name}(右端) {yy[-1]:.3f}", "#6a1b9a"])
        if k == "K25" and not shape and a == "○": ax.text(.5, .95, "狭くなる形(三角・くさび)が無い", transform=ax.transAxes, ha="center", va="top", fontsize=13, color="#6a1b9a")
        if E is not None: hline(E, "入る", "black", .9, "--")
        for j, v, _t, _p, _r in dropped:
            if j >= a0: ax.plot([j - a0], [v], "x", ms=9, mew=2, color="#d500f9", zorder=6)
        if dropped: notes.append(f"紫の×=ひげが短くて数えなかった足 {len(dropped)}本(日本時間): " + "、".join(f"{jst(t_)[-5:]}(ひげ{pp}pips={r_}本分)" for _j, _v, t_, pp, r_ in dropped[:6]) + ("ほか" if len(dropped) > 6 else "") + "。数えた足は青の帯")
        if st is not None and k in ("K20", "K28", "K47", "K52", "K53", "K54", "K56"): hline(st, "損切り", "#6a1b9a", 1.4, ":")
        if tp is not None and k in ("K10", "K47", "K52", "K56", "K57"): hline(tp, "利確", "#2471a3", 1.4, "--")
        for r_, (j, v) in enumerate(marks):
            if j >= a0:
                reach(h, l, j, v, f"{k} {i} 型の点"); up = abs(h[j] - v) <= abs(l[j] - v); ax.plot([j - a0], [v], "o", ms=11, mfc="none", mec="#e65100", mew=1.8, zorder=4)
                ax.annotate(str(r_ + 1), (j - a0, v), (0, 9 if up else -15), textcoords="offset points", fontsize=10, color="#e65100", ha="center", bbox=dict(fc="white", ec="none", pad=.1))
                lo, hi = min(lo, v - .06 * (hi - lo)), max(hi, v + .06 * (hi - lo))
        for j, v, lab, col, key in stops:
            if j >= a0:
                y_ = v; ax.plot([j - a0], [y_], "o", ms=10, mfc="none", mec=col, mew=1.8, zorder=5)
                ax.annotate(lab, (j - a0, y_), (0, 9 if key == "a" else -15), textcoords="offset points", fontsize=8, color=col, ha="center", bbox=dict(fc="white", ec="none", pad=.1), zorder=6)
        if neck:
            if len(neck) == 2:
                (j1, v1), (j2, v2) = neck; slope = (v2 - v1) / (j2 - j1); jj = np.array([j1, n]); yy = v1 + slope * (jj - j1)
                ax.plot(jj - a0, yy, color="#6a1b9a", lw=1.8, ls="--")
                if lo < yy[-1] < hi: labels.append([(yy[-1] - lo) / (hi - lo), f"首の線(右端) {yy[-1]:.3f}", "#6a1b9a"])
            else: hline(neck[0][1], "首の線", "#6a1b9a", 1.8, "--")
        if k == "K50":
            merged = {}
            for j, v, lab in marks50: merged.setdefault((j, round(v, 3)), []).append(lab)          # 同じ足の印は札を 1 つに
            for (j, v), labs in merged.items():
                lab = "・".join(labs)
                if j >= a0:
                    top = lab[0] == "山"; ax.plot([j - a0], [v], "o", ms=10, mfc="none", mec="#e65100" if top else "#0d47a1", mew=1.8, zorder=5)
                    ax.annotate(lab, (j - a0, v), (0, 9 if top else -15), textcoords="offset points", fontsize=8.5, color="#e65100" if top else "#0d47a1", ha="center", bbox=dict(fc="white", ec="none", pad=.1), zorder=6)
        for lo_, hi_, lab in near_:
            if hi_ - lo_ < 5e-4: hline(lo_, lab, "#a1887f", 1.1, "-.")
            else:
                ax.axhspan(lo_, hi_, color="#a1887f", alpha=.13, zorder=.5); labels.append([((lo_ + hi_) / 2 - lo) / (hi - lo), f"{lab} {lo_:.3f}〜{hi_:.3f}", "#8d6e63"])
        if tipbar is not None:
            j = int(np.searchsorted(end, tipbar[0], "left"))
            if a0 <= j <= n:
                ax.plot([j - a0], [tipbar[1]], "^" if sg > 0 else "v", ms=9, color="#000000", zorder=7)
                ax.annotate("戻りの端" if k != "K36" else "今", (j - a0, tipbar[1]), (0, -16 if sg > 0 else 9), textcoords="offset points", ha="center", fontsize=8, bbox=dict(fc="white", ec="none", pad=.1))
        if away:
            far, back_, turn, gap_, w_ = away; c5 = c
            for j, y_, lab, col, mk in ((far, c[far], "一番離れた終値", "#00838f", "D"), (back_, l[back_] if sg > 0 else h[back_], "戻った足", "#0d47a1", "s"), (turn, l[turn] if sg > 0 else h[turn], "返した足", "#c2185b", "^" if sg > 0 else "v")):
                if j is not None and a0 <= j < n:
                    ax.plot([j - a0], [y_], mk, ms=8, mfc="none", mec=col, mew=2, zorder=7)
                    up_ = (sg > 0) == (lab == "一番離れた終値"); ax.annotate(lab, (j - a0, y_), (-14 if lab == "戻った足" else 14 if lab == "返した足" else 0, 10 if up_ else -16 if lab != "返した足" else -27), textcoords="offset points", ha="center", fontsize=8, color=col, bbox=dict(fc="white", ec="none", pad=.1), zorder=8)
            notes.append(f"一番離れた終値は線から外へ {gap_ + w_:.1f}pips(帯の端からは {gap_:.1f}pips。帯は線の±{w_:.1f}pips)")
        if k == "K40" and a == "○":
            g40 = lambda c_: self.cell(J3.SW.GB, i, c_); t_, sub = g40("K40_足の時刻"), {"5分足": "M5", "15分足": "M15"}.get(g40("K40_足の分足"))
            if iso.match(t_) and sub:
                t_ = np.datetime64(t_[:16], "ns"); e_ = np.asarray(self.d.end[sub], "datetime64[ns]"); q = int(np.searchsorted(e_, t_, "left")); assert e_[q] == t_, ("K40: 反転の足が無い", i)
                tip_ = float(self.d.arr[sub][2 if sg > 0 else 1][q]); d_ = 100 * max(float(g40("K40_帯_下")) - tip_, tip_ - float(g40("K40_帯_上")), 0.0)
                assert abs(d_ - float(rd("step_ck_extra").set_index("id").at[i, "K40_先からの距離"])) < .11, ("K40: 先からの距離が表と違う", i, d_)
                j = int(np.searchsorted(end, t_, "left"))
                if a0 <= j <= n:
                    ax.plot([j - a0], [tip_], "x", ms=10, mew=2.2, color="#c2185b", zorder=7)
                    ax.annotate(f"反転の足の先 {tip_:.3f}", (j - a0, tip_), (-30, -15 if sg > 0 else 8), textcoords="offset points", ha="center", fontsize=8, color="#c2185b", bbox=dict(fc="white", ec="none", pad=.1), zorder=8)
                notes.append(f"反転の足の先 {tip_:.3f} から帯まで {d_:.1f}pips(帯の中は 0)")
        if slant:
            val, w_, tf_ = slant; jj = np.arange(max(a0, 1), n + 1); yy = np.array([val(j) for j in jj])
            if w_ is not None and k in ("K24", "K41"): ax.fill_between(jj - a0, yy - w_, yy + w_, color="#6a1b9a", alpha=.16, zorder=1, lw=0)
            if not any(q[4].startswith(("抜けた線", "場面の線")) for q in slines): ax.plot(jj - a0, yy, color="#6a1b9a", lw=1.6, zorder=2.5)
            if lo < yy[-1] < hi: labels.append([(yy[-1] - lo) / (hi - lo), f"抜けた線(斜め・右端) {yy[-1]:.3f}", "#6a1b9a"])
            notes.append(f"紫の斜め線=抜けた線({TFW.get(tf_, tf_)}の線)" + (f"。薄い紫の帯=戻りの帯(線の±{100 * w_:.1f}pips)" if w_ is not None and k in ("K24", "K41") else ""))
        for v, lab, bold in lines: hline(v, lab, "#e67e22" if bold else "#8d6e63", 2.4 if bold else 1.3, "-")
        for lo_, hi_, rep_, tf_ in bands_:          # ○ の帯は全部。代表は濃く、ほかは薄く
            ax.axhspan(lo_, hi_, color="#ff9800", alpha=.38 if rep_ else .10, zorder=.6)
            for v_ in (lo_, hi_): ax.axhline(v_, color="#e65100" if rep_ else "#8d6e63", lw=1.6 if rep_ else .7, zorder=.7)
            if lo < (lo_ + hi_) / 2 < hi: labels.append([((lo_ + hi_) / 2 - lo) / (hi - lo), f"○の帯{'(代表)' if rep_ else ''} {TFW.get(tf_, tf_)} {lo_:.3f}〜{hi_:.3f}", "#e65100" if rep_ else "#8d6e63"])
        for lo_, hi_, name_ in self.zones:
            ax.axhspan(lo_, hi_, color="#ff9800", alpha=.16, zorder=.6)
            for v_ in (lo_, hi_): ax.axhline(v_, color="#e65100", lw=1.0, zorder=.7)
            labels.append([(min(max((lo_ + hi_) / 2, lo), hi) - lo) / (hi - lo), f"{name_} {lo_:.3f}〜{hi_:.3f}", "#e65100"])
        if self.zones: notes.append("橙の帯=届いた帯(幅のある物)")
        if bands_: notes.append(f"橙の帯=役割が変わった帯で○のもの {len(bands_)}本(濃い=代表)")
        x_of = lambda t_: (lambda j_: j_ - a0 - .5 + float((t_ - (end[j_] - (end[j_] - end[j_ - 1] if j_ else np.timedelta64(0, "ns")))) / max(end[j_] - end[j_ - 1], np.timedelta64(1, "ns"))))(min(int(np.searchsorted(end, t_, "right")), n - 1))
        if k == "K03":
            said_ = self.said(k, i, a, why); year = str(T + np.timedelta64(9, "h"))[:4]
            evs = re.findall(r"(?:。|^)([^。]*?)が(\d{1,2})/(\d{1,2}) (\d\d:\d\d)", said_)
            assert a != "×" or evs, ("K03: × なのに理由の文から発表の時刻が読めない", i, said_)
            for name_, mm, dd, hm in evs:
                t_ = np.datetime64(f"{year}-{int(mm):02d}-{int(dd):02d}T{hm}", "ns") - np.timedelta64(9, "h")
                if t_ > T: notes.append(f"{name_} {int(mm)}/{int(dd)} {hm} は入る時より後なので絵の右の外"); continue
                j_ = int(np.searchsorted(end, t_, "right"))
                if not a0 <= j_ < n: notes.append(f"{name_} {int(mm)}/{int(dd)} {hm} は絵の外"); continue
                x_ = x_of(t_); ax.axvline(x_, color="#d500f9", lw=1.8, zorder=4); vlines.append(x_)
                ax.annotate(f"{name_}\n{int(mm)}/{int(dd)} {hm}", (x_, .98), xycoords=("data", "axes fraction"), xytext=(-4, 0), textcoords="offset points", ha="right", va="top", fontsize=7.5, color="#8e00b0", bbox=dict(fc="white", ec="#d500f9", lw=.5, pad=1.5))
        if k == "K06":
            g6 = lambda c_: self.cell(J3.SW.TR4, i, c_); t0 = np.datetime64(g6("K06_窓の始まり"), "ns"); hour = np.timedelta64(1, "h")
            j0_ = int(np.searchsorted(end, t0 + hour, "left")); assert tf == "H1" and j0_ < n and end[j0_] == t0 + hour, ("K06: 窓の始まりの足が無い", i, t0)
            ax.axvspan(max(j0_ - a0, 0) - .5, n - a0 - .5 + (1 if fb else 0), color="#90a4ae", alpha=.16, zorder=0); vlines.append(j0_ - a0)
            notes.append("灰色の範囲=急な動きを見ている取引のある1時間足 24本(右端の作りかけを含む)")
            why6 = g6("K06_理由"); year = int(str(T)[:4])
            def bar_at(md, hm):
                mm, dd = md.split("/"); t_ = np.datetime64(f"{year}-{mm}-{dd}T{hm}", "ns")
                if t_ > T: t_ = np.datetime64(f"{year - 1}-{mm}-{dd}T{hm}", "ns")
                j_ = int(np.searchsorted(end, t_ + hour, "left")); assert end[min(j_, n)] == t_ + hour, ("K06: その足が無い", i, md, hm); return j_
            for word_, col_, lw_ in (("下げ", "#0d47a1", 2.2), ("上げ", "#6a1b9a", 1.2)):
                m_ = re.search(rf"いちばん大きい{word_} ([\d.]+)pips\([\d.]+本分、(\d\d/\d\d) (\d\d:\d\d) の足→(\d\d/\d\d) (\d\d:\d\d) の足", why6)
                if not m_: notes.append(f"一番大きい{word_}の足は理由の文に無い"); continue
                j1, j2 = bar_at(m_[2], m_[3]), bar_at(m_[4], m_[5])
                if j2 >= n: notes.append(f"一番大きい{word_}は作りかけの足を含むので印なし({m_[1]}pips)"); continue
                y1, y2 = (h[j1], l[j2]) if word_ == "下げ" else (l[j1], h[j2])
                assert abs(100 * abs(y1 - y2) - float(m_[1])) < .11, ("K06: 足の値段の幅が理由の文と違う", i, word_, round(float(100 * abs(y1 - y2)), 2), m_[1])
                if j1 < a0: notes.append(f"一番大きい{word_}は絵の外"); continue
                x1, x2 = j1 - a0, j2 - a0
                ax.annotate("", (x2, y2), (x1 - (.35 if j1 == j2 else 0), y1), arrowprops=dict(arrowstyle="->", color=col_, lw=lw_), zorder=5); vlines.append(x1)
                ax.annotate(f"一番大きい{word_} {m_[1]}pips", (x2, y2), xytext=(0, -11 if word_ == "下げ" else 7), textcoords="offset points", ha="center", fontsize=7.5, color=col_, bbox=dict(fc="white", ec="none", pad=.5), zorder=6)
        fig_ = ax.figure; room = (tx.get_position().x0 - ax.get_position().x1) * fig_.get_figwidth() * 72 - .015 * ax.get_position().width * fig_.get_figwidth() * 72 - 8
        width = lambda s_: sum(1.0 if ord(ch) > 255 else .6 for ch in s_) * 7.5

        def fit(text):                                        # 右の文の列にはみ出さないように折る
            if width(text) <= room: return text
            m_ = re.fullmatch(r"(.*\S) (\d+\.\d+)", text); name, val = (m_[1], m_[2]) if m_ else (text, "")
            return "\n".join(textwrap.wrap(name, max(6, int(room / 7.5)), break_on_hyphens=False) + ([val] if val else []))
        labels.sort(); labels = [[q[0], fit(q[1]), q[2]] for q in labels]; H_ = [.036 + .036 * (q[1].count("\n") + 1) for q in labels]
        ys = [max(0.0, q[0]) for q in labels]; step_ = lambda a_, b_: (H_[a_] + H_[b_]) / 2
        for q in range(1, len(ys)): ys[q] = max(ys[q], ys[q - 1] + step_(q - 1, q))
        if ys and ys[-1] > 1:
            ys[-1] = 1.0
            for q in range(len(ys) - 2, -1, -1): ys[q] = min(ys[q], ys[q + 1] - step_(q, q + 1))
        made = [ax.annotate(text, (1.0, y0), (1.015, y), xycoords="axes fraction", textcoords="axes fraction", fontsize=7.5, color=color, va="center", annotation_clip=False,
                            arrowprops=dict(arrowstyle="-", color=color, lw=.6, shrinkA=0, shrinkB=0)) for (y0, text, color), y in zip(labels, ys)]
        r_ = fig_.canvas.get_renderer(); edge = tx.get_window_extent(r_).x0
        for an in made:                                       # 置いた札の幅を実際に測る
            fz = 7.5
            while matplotlib.text.Text.get_window_extent(an, r_).x1 > edge - 2 and fz > 5: fz -= .5; an.set_fontsize(fz)
            assert matplotlib.text.Text.get_window_extent(an, r_).x1 <= edge - 2, ("札が右の文にはみ出す", i, k, an.get_text())
        for e0, e1, bot, top in boxes:
            p0, p1 = (int(np.searchsorted(end, t_, "left")) - a0 for t_ in (e0, e1))
            ax.add_patch(Rectangle((p0 - .5, bot), p1 - p0 + 1, top - bot, fill=False, ec="#1565c0", lw=1, ls=":", zorder=4))
        for t_, v, lab in pts27:
            p_ = int(np.searchsorted(end, t_, "left")) - a0
            if p_ >= 0:
                reach(h, l, p_ + a0, v, f"{k} {i} 比べた点") if tf == e27 else None
                ax.plot([p_], [v], "o", ms=10, mfc="none", mec="#0d47a1", mew=1.8, zorder=5)
                ax.annotate(f"{lab} {v:.3f}", (p_, v), (0, -14 if sg > 0 else 9), textcoords="offset points", fontsize=7.5, color="#0d47a1", ha="center", bbox=dict(fc="white", ec="none", pad=.1))
                lo, hi = min(lo, v - .07 * (hi - lo)), max(hi, v + .07 * (hi - lo))
        rows_used = [[], [], [], []]
        for t, lab in sorted(set(times)):
            j = int(np.searchsorted(end, t, "left"))
            if a0 <= j < n:
                p = j - a0; ax.axvspan(p - .5, p + .5, color="#5c6bc0", alpha=.25)
                m_ = re.search(r"\d{3}\.\d{3}", lab); ref = float(m_[0]) if m_ else next((v for v, _l, bd in lines if bd), None)
                y_ = h[j] if ref is None or abs(h[j] - ref) <= abs(l[j] - ref) else l[j]           # その値段に近い方の先を指す
                text = f"{lab}\n{jst(t if k in ('K05', 'K27', 'K42') else end[j])}"; wd = max(len(lab), 11) * .0125 + .01
                x0 = min(max((p + .5) / max(nx, 1) - wd / 2, .005), .995 - wd)
                row = next((r for r, used in enumerate(rows_used) if all(x0 + wd < u0 or x0 > u1 for u0, u1 in used)), 3)
                rows_used[row].append((x0, x0 + wd))
                ax.annotate(text, (p, y_), (x0, .99 - .095 * row), textcoords="axes fraction", fontsize=7.5, color="#0d47a1", va="top",
                            bbox=dict(fc="white", ec="#0d47a1", lw=.5, pad=1.5), arrowprops=dict(arrowstyle="->", color="#0d47a1", lw=.8))
            else: notes.append(f"{lab} {jst(t)} は絵の外")
        self.drawn[(k, i)] = dict(線=len(lines) + len(slines) + len(shape) + len(shape33), 印=len(vlines) + len(stops) + len(marks) + len(times) + len(pts27))
        if k in NEED and not (k == "K25" and a == "○"):
            have_ = len(self.zones) + len(lines) + len(slines) + len(shape) + len(shape33) + len(stops) + len(marks) + len(times) + len(pts27) + len(bands_)
            assert have_ or (a != "○" and (self.noline or k == "K40" or re.search("無い|引けない|届いていない", self.said(k, i, a, why)))), ("項目を決めている線・帯・足が絵に 1 つも無い", i, a)
            if not have_ and k == "K40": notes.append("支えの帯に触れて返した反転の足が無いので、帯と足の値段は表に無い")
        if km:          # K43 = 支える線の問: 抜けた後の一番先と、入る直前の戻りの一番深い所(code/step_fr8_cols.measure)
            X = lambda t_: int(np.searchsorted(end, t_, "left")) - a0
            if k == "K50":
                lx = [(X(t_), v_) for t_, v_ in km["line"] if X(t_) >= 0]; ax.plot([p_ for p_, _v in lx], [v_ for _p, v_ in lx], color="#6a1b9a", lw=1.6, ls="--", zorder=2.5)
            (tp_, vp), (td, vd) = km["peak"], km["deep"]
            for v_ in (vp, vd): lo, hi = min(lo, v_ - .07 * (hi - lo)), max(hi, v_ + .07 * (hi - lo))
            ax.plot([X(tp_), X(td)], [vp, vd], color="#00838f", lw=1.4, ls=":", zorder=5)
            for (t_, v_), lab, up, dx in (((tp_, vp), f"抜けた後の一番先 {vp:.3f}", sg > 0, -46), ((td, vd), f"戻りの一番深い所 {vd:.3f}", sg < 0, -40)):
                ax.plot([X(t_)], [v_], "o", ms=12, mfc="none", mec="#00838f", mew=2.2, zorder=7)
                if k == "K43": ax.annotate(lab, (X(t_), v_), (dx - 30, 11 if up else -18), textcoords="offset points", fontsize=8.5, color="#00838f", ha="center", bbox=dict(fc="white", ec="none", pad=.1), zorder=8)
            if k == "K50": notes.append(f"青緑の丸と紫の破線=支える線の問(K43。下の段の 5 分足に大きく描いた)。支える線の問: {self.cell('step_ck_items3', i, '問2_理由')}")
        ax.set_xlim(-1, nx + .5); ax.set_ylim(lo, hi)
        if k == "K57" and tp is not None and len(xs):                       # 利確の前後を大きく(右の字の下)
            z = tx.inset_axes([0, 0, .8, .4])
            o5, h5, l5, c5 = self.d.arr["M5"]; n5 = self.d.n_at("M5", T); q = np.arange(max(0, n5 - 36), n5)
            half = max(.15, float(max(h5[q].max() - tp, tp - l5[q].min())) * 1.05) if len(q) else .15
            z.axhspan(tp - .03, tp + .03, color="#2471a3", alpha=.2); z.axhline(tp, color="#2471a3", lw=1.2, ls="--")
            for p, j in enumerate(q):
                col = "#2e7d32" if c5[j] >= o5[j] else "#d32f2f"; z.plot([p, p], [l5[j], h5[j]], color=col, lw=.7); z.plot([p, p], [o5[j], c5[j]], color=col, lw=2.4)
            for v, lab, _b in lines:
                if abs(v - tp) <= half: z.axhline(v, color="#e67e22", lw=1.2); z.text(0, v, f"{v:.3f}", fontsize=7, color="#a04000", va="bottom")
            z.set_ylim(tp - half, tp + half); z.set_xticks([]); z.tick_params(labelsize=7)
            z.set_title("入る前3時間の5分足。帯=利確±3pips", fontsize=7.5)
        step = max(1, len(xs) // 6); ax.set_xticks(range(0, len(xs), step))
        fmt = (lambda t: jst(t)[:5]) if tf in ("D", "W") else jst
        ax.set_xticklabels([fmt(end[a0 + p]) for p in range(0, len(xs), step)], fontsize=7.5); ax.tick_params(axis="y", labelsize=8)
        gate = PG.headline(sg, E, st, tp) if None not in (E, st, tp) else "値段の欄が空"
        ax.set_title((f"[{k}] " if self.mixed else "") + f"{i}  {m['向き']}  入る {jst(T)}(日本時間)  {TFJ[tf]}   {gate}" + ("   右端の薄い足=作りかけ" if fb else ""), fontsize=9, loc="left")
        if k == "K09" and not self.zones and not lines: notes.append("届いた線・帯は無いと表にある。薄い鎖線は一番近い線(届いてはいない)")
        if k == "K38": self.touches38(ax, i, a0, n, tf, T, why, marks, shape or shape33, notes)
        if k == "K31": self.wave250(tx, i, T, notes)
        if k == "K50": notes.append("左の丸と橙の線=表の問1 の材料(場面の足)。右下=4時間足の大きい波(参考)"); self.wave50(tx, i, T, notes)
        # 右の字
        measured = [f"{lab}は入る値段の{'上へ' if v >= E else '下へ'} {100 * abs(v - E):.1f}pips" for v, lab, bold in lines if bold and E is not None]
        self.text(tx, k, i, a, why, measured, notes)

    def k43_marks(self, i):
        """今の表の K43 と同じ測り方(決め 87)の一番先・戻り・線。戻りが無ければ None。表の深さと違えば止まる。"""
        if not hasattr(self, "fr8"): self.fr8 = _load("fy_fr8", "step_fr8_cols.py"); self.fr8_env = self.fr8.F7.env()
        S, E = self.fr8, self.fr8_env; p = S.F7.core(E, i); m = S.measure(E, p, "main")
        t = self.I3.loc[i]; assert (m["ans"] if m else "まだ") == t["K43"], ("K43: 絵の道具の作り直しが表と違う", i)
        if not m: return None
        assert f"={m['depth']}本分" in t["K43_理由"], ("K43: 深さが理由の文と違う", i, m["depth"])
        end = np.asarray(E["J"].b5["end"], "datetime64[ns]")
        return dict(ans=t["K43"], peak=(end[m["peak"]], m["peak_px"]), deep=(end[m["deep"]], m["deep_px"]), line=[(end[j], float(p["line"](j))) for j in range(p["brk"], p["n"])])

    def q1_marks(self, i, tf_unused, T, a0, out, lines):
        """K50 の問1 の材料: 場面の足の確定した山2つ・谷2つ(形)と、保っている押し安値・戻り高値(流れ)。表 step_q1_flow と照らす。"""
        t = rd("step_q1_flow"); assert t is not None, "K50 の問1 の材料の表が無い"
        r = t.set_index("id").loc[i]; tf = {v: k for k, v in TFJ.items()}[r["場面の足"]]
        o, h, l, c = self.d.arr[tf]; n = self.d.n_at(tf, T); H_ = self.I.confirmed(self.d, tf, True, n)[-2:]; L_ = self.I.confirmed(self.d, tf, False, n)[-2:]
        st, q, g = self.held_key(tf, T)
        flow = r["場面の足の流れ"]; assert flow == {1: "上", -1: "下"}.get(st, flow), ("K50 問1: 流れが表と違う", i, st, flow)
        up = len(H_) == 2 and len(L_) == 2 and h[H_[1]] > h[H_[0]] and l[L_[1]] > l[L_[0]]; dn = len(H_) == 2 and len(L_) == 2 and h[H_[1]] < h[H_[0]] and l[L_[1]] < l[L_[0]]
        shape = r["場面の足の形"]; assert (shape == "上") == bool(up) and (shape == "下") == bool(dn), ("K50 問1: 形が山谷と違う", i, shape, bool(up), bool(dn))
        for js, px, w in ((H_, h, "山"), (L_, l, "谷")): out.extend((j, float(px[j]), f"{w}{m + 1}") for m, j in enumerate(js))
        j_ = q if q is not None else g
        if j_ is not None:
            px = l if st > 0 else h; lines.append((float(px[j_]), ("押し安値" if st > 0 else "戻り高値") if q is not None else "流れの始点", True)); out.append((j_, float(px[j_]), ("谷" if st > 0 else "山") + "(流れの元)"))
        a0 = max(0, min([a0] + [j - 3 for j, _v, _l in out]))
        tf_ = r["場面の足"]
        return a0, [f"問1: {tf_}の流れ={flow}(太い橙の線=流れを決めた値段)・形={shape}(丸=確定した山2つ・谷2つ: 山 " + " → ".join(f"{h[j]:.3f}" for j in H_) + "、谷 " + " → ".join(f"{l[j]:.3f}" for j in L_) + f")→ 流れと形が同じ上か下かで、問1 は{r['問1']}"]

    def touches38(self, ax, i, a0, n, tf, T, why, marks, shape, notes):
        """K38: 「線がそろった後の点が上N・下M」の点。step_ds_cols.loose と同じ数え方で足を出し、数が文と合う時だけ印を付ける。"""
        m_ = re.search(r"そろった後の点が?上 ?(\d+)(?: 点)?・下 ?(\d+)", self.said("K38", i, self.I3.at[i, "K38"], why) if not self.plan_mode else why)
        if not m_ or not marks: return
        want = (int(m_[1]), int(m_[2])); R = DB.CY.read; o, h, l, c = self.d.arr[tf]; got = None
        if len(shape) == 2:
            tol = .5 * float(self.d.X["atr"][tf][self.d.n_at(tf, T) - 1]); mid = lambda j: (R.v6h.at(shape[0][0], j) + R.v6h.at(shape[1][0], j)) / 2
            used = [[j for j, v in marks if (v >= mid(j)) == up] for up in (True, False)]
            ups = [sh for sh in shape if "上" in sh[1]] or shape[:1]; dns = [sh for sh in shape if "下" in sh[1]] or shape[1:]
            extra = []
            for ln, up, u in ((ups[0][0], True, used[0]), (dns[0][0], False, used[1])):
                px = h if up else l; add = []
                for j in R.v6h.local(self.d, tf, up):
                    j = int(j)
                    if ln[0] + 4 <= j <= ln[2] - 4 and abs(px[j] - R.v6h.at(ln, j)) <= tol and all(abs(j - q) >= 4 for q in u + add): add.append(j)
                extra.append(add)
            if used[0] and used[1]:
                start = max(min(used[0]), min(used[1])); got = tuple(sum(j >= start for j in u + x) for u, x in zip(used, extra))
        if got != want:
            notes.append(f"理由の「上{want[0]}・下{want[1]}」の点は、この絵の道具で同じ数に数え直せないので印を付けていない(丸は線を決めた点)"); return
        for up, u, x in ((True, used[0], extra[0]), (False, used[1], extra[1])):
            for q, j in enumerate(sorted(j for j in u + x if j >= start)):
                if j >= a0: ax.plot([j - a0], [h[j] if up else l[j]], "v" if up else "^", ms=7, color="#00838f", zorder=7)
        notes.append(f"青緑の三角={'2 本の線がそろった後の点'}(上{want[0]}・下{want[1]}。理由の文の数と同じ)")

    def gbrow(self, i):
        """gb5 の計算の控え(戻りの窓・近いと数える幅・帯)。"""
        if not hasattr(self, "_gb"): self._gb = pickle.loads(Path("/tmp/claude-0/s/297670254253/scratchpad/bd_gb5/v2/W/row.pkl").read_bytes())
        return self._gb[i]

    def swing_lines(self, T):
        """4時間足(600本)・日足(800本)の山谷のうち、終値で割れていない物。step_gb2 の lines4・linesD・broken と同じ決まり。"""
        R = DB.CY.read; out = []
        def broke(tf, v, s_, q):
            c = self.d.arr[tf][3][q + 1:self.d.n_at(tf, T)]; return bool(len(c) and (s_ * (c - v)).max() >= .01 - 1e-6)
        n = self.d.n_at("H4", T)
        for P, s_ in zip(R.pivots(self.d, "H4"), (1, -1)):
            for q in sorted(P):
                v = float(self.d.arr["H4"][1 if s_ > 0 else 2][q])
                if n - 600 <= q and q + R.WING["H4"] <= n - 1 and not broke("H4", v, s_, q): out.append((v, v, "4時間足の線"))
        nd = self.d.n_at("D", T); a = max(0, nd - 800); _o, h, l, _c = (x[a:nd] for x in self.d.arr["D"])
        for m in range(5, len(h) - 5):
            if h[m] >= h[m - 5:m + 6].max() and not broke("D", float(h[m]), 1, a + m): out.append((float(h[m]), float(h[m]), "日足の線"))
            if l[m] <= l[m - 5:m + 6].min() and not broke("D", float(l[m]), -1, a + m): out.append((float(l[m]), float(l[m]), "日足の線"))
        return out

    def near(self, k, i, T, sg, why, notes):
        """× で「無い」とだけ書く行: 一番近い線・帯を 2 本まで返す。-> (線 [(下,上,札)], 戻りの端 (足の時刻, 値段) か None)"""
        o = self.gbrow(i); end5 = np.asarray(self.d.end["M5"], "datetime64[ns]"); n5 = self.d.n_at("M5", T); close = float(self.d.arr["M5"][3][n5 - 1])
        low, high = self.d.arr["M5"][2], self.d.arr["M5"][1]; tip = None; a5 = None
        if k == "K09":
            wl, wh, _ = o["win"]; width = o["tol"]
            if wl is not None:
                tip = wl if sg > 0 else wh; arr = low if sg > 0 else high
                hit = np.flatnonzero(np.abs(arr[max(0, n5 - 6000):n5] - tip) < 1e-9); a5 = None if not len(hit) else max(0, n5 - 6000) + int(hit[-1])
            cand = self.swing_lines(T); kind = "4時間足の普段の値幅の4分の1"
        elif k == "K40":
            start = self.cell(SRC["K40"][0] if "K40" in SRC else J3.SW.GB, i, "K40_戻りの始まり") or self.cell(J3.SW.GB, i, "K40_戻りの始まり"); width = .03; kind = "線の前後3pips"
            if iso.match(start):
                a_ = int(np.searchsorted(end5, np.datetime64(start[:16], "ns"), "left"))
                if a_ < n5:
                    seg = (low if sg > 0 else high)[a_:n5]; j_ = int(np.argmin(seg) if sg > 0 else np.argmax(seg)); tip, a5 = float(seg[j_]), a_ + j_
            cand = self.swing_lines(T)
            cand += [(o[q]["lo"], o[q]["hi"], nm) for q, nm in (("h4", "4時間足の戻りの帯"), ("d", "日足の戻りの帯")) if o[q]["use"]]
            cand += [(lo_, hi_, "役割が変わった帯") for lo_, hi_, _r, tf_ in self.bands(i) if tf_ in ("H4", "D")]
        else:                                                        # K36 帯が無い
            R = DB.CY.read; width = 4 * o["tol"]; kind = "4時間足の普段の値幅1本分"; tip = close; cand = []
            for tf, look, nm in (("H4", 60, "4時間足の山谷"), ("H1", 240, "1時間足の山谷")):
                n = self.d.n_at(tf, T)
                for P, ix in zip(R.pivots(self.d, tf), (1, 2)):
                    cand += [(float(self.d.arr[tf][ix][q]), float(self.d.arr[tf][ix][q]), nm) for q in P if n - look <= q and q + R.WING[tf] <= n - 1]
        if tip is None: notes.append("戻り(戻りの先)が無いので、線との距離は数えられない"); return [], None
        mid = close
        side = [c_ for c_ in cand if k == "K36" or sg * (mid - (c_[0] if sg > 0 else c_[1])) >= -1e-6]          # 入る向きで数える側
        gap = lambda c_: max(c_[0] - tip, tip - c_[1], 0.0)
        best = []
        for c_ in sorted(side, key=lambda c_: (gap(c_), abs(tip - (c_[0] + c_[1]) / 2))):
            if all(abs(c_[0] - b_[0]) > .005 for b_ in best): best.append(c_)
            if len(best) == 2: break
        where = "今の値段" if k == "K36" else "戻りの端"
        if k == "K09":
            wl, wh, _ = o["win"]
            reached = [c_ for c_ in side if (wl <= c_[0] + 1e-6 and wh >= c_[0] - 1e-6) or abs(tip - c_[0]) <= width + 1e-6]
            assert not reached, ("K09: ×なのに届いた線がある", i, [round(c_[0], 3) for c_ in reached[:4]])
        if not best: notes.append(f"入る向きで数える線が 1 本も無い({where} {tip:.3f})")
        for n_, c_ in enumerate(best, 1):
            v = f"{c_[0]:.3f}" if c_[1] - c_[0] < 5e-4 else f"{c_[0]:.3f}〜{c_[1]:.3f}"
            notes.append(f"{'一番' if n_ == 1 else '2番目に'}近い{c_[2]} {v} まで、{where} {tip:.3f} から {100 * gap(c_):.1f}pips(近いと数える幅 {100 * width:.1f}pips={kind})")
        if best:
            inside = gap(best[0]) <= width + 1e-6
            if k == "K40": notes.append(("戻りの値段は届くが、反転の形の足は届いていないと表にある(足の形はこの絵では照らしていない)" if inside else "戻り全体が届いていない") if "触れない" in why else "表の理由は足の形(反転の足が無い)。線との距離は参考")
            if k == "K36" and inside: notes.append("幅の中に山谷はあるが、帯(山谷の重なり)にはなっていないと表にある(重なりはこの絵では照らしていない)")
        bar = None if a5 is None else (end5[a5], tip)
        return [(c_[0], c_[1], f"近い線{n_}") for n_, c_ in enumerate(best, 1)], bar

    def away24(self, i, T, sg):
        """K24: 確かめた足の後〜戻りの前で、線から一番離れた終値の 5 分足・戻った足・返した足。step_ck_extra と同じ数え方。"""
        g = lambda c_: self.cell(J3.SW.FR, i, c_); x = rd("step_ck_extra").set_index("id"); want = x.at[i, "K24_離れた幅pips"]
        if not want or not g("戻りの始まり"): return None
        if not hasattr(self, "_ln"):
            self._ln = (pd.concat([rd(f"items45_{q}") for q in ("halfyear", "2y_extra")]).set_index("id"),
                        pd.concat([rd(f"scene_lines_{q}") if rd(f"scene_lines_{q}") is not None else pd.read_csv(TAB / f"scene_lines_{q}.csv", dtype=str, comment="#") for q in ("halfyear", "2y_extra")]).drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"]))
        it, sl = self._ln; r = self.B.loc[i]; end = np.asarray(self.d.end["M5"], "datetime64[ns]"); c5 = self.d.arr["M5"][3]
        if r["形"] == "e2":
            x_ = it.loc[i]; q = sl.loc[(x_.time_utc, x_.side, x_.rep_line_id)]; tf = q.tf
            if str(q["type"]) != "1": line = lambda k_: float(q.line_px)
            else: ends = (q.a_t, q.a_px, q.b_t, q.b_px)
            flat = str(q["type"]) != "1"
        else:
            tri = rd("step_bl_tri").set_index("id"); y = tri.loc[rd("step_cx2_trirows5").set_index("id").at[i, "元のid"] if i.endswith("_cf") else i]; tf = y.tf; tag = "upper" if r["向き"] == "買い" else "lower"
            ends = tuple(y[f"{tag}_{m}"] for m in ("a_t", "a_px", "b_t", "b_px")); flat = False
        if not flat:
            E = np.asarray(self.d.end[tf], "datetime64[ns]"); ia, ib = (int(np.searchsorted(E, np.datetime64(t[:16], "ns"), "left")) for t in (ends[0], ends[2])); pa, pb = float(ends[1]), float(ends[3]); sp = (pb - pa) / (ib - ia)
            line = lambda k_: pa + sp * (int(np.searchsorted(E, end[k_ - 1], "right")) - ia)
        w = float(g("帯の幅_pips")) / 100; conf, start = (np.datetime64(g(c_)[:16], "ns") for c_ in ("確かめた足", "戻りの始まり"))
        k0 = int(np.searchsorted(end, conf, "right")); k1 = int(np.searchsorted(end, start, "left"))
        far = max(range(k0, k1), key=lambda k_: sg * (c5[k_] - line(k_))); got = 100 * (sg * (c5[far] - line(far)) - w)
        assert abs(got - float(want)) < .11, ("K24: 離れた幅が表と違う", i, round(float(got), 2), want)
        back = self.cell("@K24", i, "K24_時刻")
        return far, k1, int(np.searchsorted(end, np.datetime64(back[:16], "ns"), "left")) if iso.match(back) else None, float(want), 100 * w

    def slant_line(self, i, T, end, why):
        """抜けた線が斜めの行 -> (絵の足の番号→線の値, 帯の半分の幅 or None, 線の足)。水平・線が無い行は None。"""
        L = self.scene_line(i)
        if L["ln"] is None or abs(L["ln"][3]) < 1e-12: return None
        E = np.asarray(self.d.end[L["tf"]], "datetime64[ns]"); ia, pa, sp = int(L["ln"][0]), L["ln"][1], L["ln"][3]
        val = lambda j: pa + sp * (int(np.searchsorted(E, end[j - 1], "right")) - ia)          # step_ck_extra と同じ数え方
        w = self.cell(J3.SW.FR, i, "帯の幅_pips"); b = self.cell(J3.SW.FR, i, "抜けの始まり")
        if iso.match(b):                                                   # 抜けの始まりの線の値が表と合うか
            br = rd("step_fr5_brk"); v0 = br.set_index("id")["始まりの足の線の値"].get(i, "") if br is not None else ""
            e5 = np.asarray(self.d.end["M5"], "datetime64[ns]"); k0 = int(np.searchsorted(e5, np.datetime64(b[:16], "ns"), "left"))
            got = pa + sp * (int(np.searchsorted(E, e5[k0 - 1], "right")) - ia)
            assert not v0 or abs(got - float(v0)) < .006, ("斜めの線の値が抜けの表と違う", i, round(float(got), 3), v0)
        return val, (float(w) / 100 if re.fullmatch(r"[\d.]+", w) else None), L["tf"]

    def wave50(self, tx, i, T, notes):
        """K50: 4 時間足の大きい波と、保っている押し安値・戻り高値。"""
        o, h, l, c = self.d.arr["H4"]; n = self.d.n_at("H4", T); end = np.asarray(self.d.end["H4"], "datetime64[ns]")
        w = DB.CY.read.wave_big(self.d, "H4", T); st, q, g = self.held_key("H4", T); j = q if q is not None else g
        pts = [(int(np.searchsorted(end, np.datetime64(w[f"{e}_t"], "ns"), "left")), float(w[f"{e}_px"]), lab) for e, lab in (("start", "波の始点"), ("end", "波の先"))] if w.get("ok") else []
        a0 = max(0, min([n - 120] + [p_ - 5 for p_, _v, _l in pts] + ([j - 5] if j is not None else [])))
        z = tx.inset_axes([0.02, 0.03, .96, .3]); p = np.arange(a0, n)
        z.vlines(p, l[a0:n], h[a0:n], color=["#2e7d32" if c[m] >= o[m] else "#d32f2f" for m in p], lw=.8)
        for x, v, lab in pts: z.plot([x], [v], "o", ms=8, mfc="none", mec="#6a1b9a", mew=1.8); z.annotate(lab, (x, v), (0, 6), textcoords="offset points", ha="center", fontsize=7.5, color="#6a1b9a", bbox=dict(fc="white", ec="none", pad=.1))
        if pts: z.plot([pts[0][0], pts[1][0]], [pts[0][1], pts[1][1]], color="#6a1b9a", lw=1, ls=":")
        word = "押し安値" if st > 0 else "戻り高値"
        if j is not None and st:
            v = float((l if st > 0 else h)[j]); z.axhline(v, color="#e67e22", lw=1.8); z.text(a0, v, f"{word if q is not None else '流れの始点'} {v:.3f}", fontsize=7.5, color="#a04000", va="bottom")
        z.set_xlim(a0 - 2, n + 4); z.margins(y=.34); z.set_xticks([a0, n - 1]); z.set_xticklabels([jst(end[a0])[:5], jst(end[n - 1])[:5]], fontsize=6.5); z.tick_params(labelsize=6.5)
        z.set_title("参考: 4時間足の大きい波(紫)と" + word + "(橙)", fontsize=7.5)
        notes.append(f"4時間足の保っている向き={ {1: '上', -1: '下'}.get(st, 'なし') }" + (f"、大きい波の向き={'上' if w['dir'] > 0 else '下'}" if w.get("ok") else "、大きい波は取れない"))

    def wave250(self, tx, i, T, notes):
        """K31: 波の始点を探す範囲(4時間足で端から前へ 250 本)と始点・端。"""
        g = lambda c_: self.cell(SRC["K31"][0], i, c_); t0, t1 = g("K31_波の始まりの時刻"), g("K31_波の終わりの時刻")
        if not (iso.match(t0) and iso.match(t1)): notes.append("波が取れていないので、250本の範囲の絵は無い"); return
        end = np.asarray(self.d.end["H4"], "datetime64[ns]"); o, h, l, c = self.d.arr["H4"]; n = self.d.n_at("H4", T)
        j0, j1 = (int(np.searchsorted(end, np.datetime64(v[:16], "ns"), "left")) for v in (t0, t1))
        lo_ = j1 - 250; assert lo_ <= j0 <= j1 < len(end), ("K31: 始点が端の前250本の外", i, j0, j1)
        a0 = max(0, lo_ - 20); z = tx.inset_axes([0.02, 0.03, .96, .3]); p = np.arange(a0, n)
        z.vlines(p, l[a0:n], h[a0:n], color=["#2e7d32" if c[j] >= o[j] else "#d32f2f" for j in p], lw=.8)
        z.axvspan(max(lo_, a0), j1, color="#90a4ae", alpha=.15); z.axvline(max(lo_, a0), color="#455a64", lw=1.4, ls="--")
        for j, v, lab in ((j0, g("K31_波の始まりの値段"), "始点"), (j1, g("K31_波の終わりの値段"), "端")):
            v = float(v); z.plot([j], [v], "o", ms=8, mfc="none", mec="#6a1b9a", mew=1.8); z.annotate(lab, (j, v), (0, 6), textcoords="offset points", ha="center", fontsize=7.5, color="#6a1b9a", bbox=dict(fc="white", ec="none", pad=.1))
        z.set_xlim(a0 - 2, n + 4); z.margins(y=.34); z.set_xticks([max(lo_, a0), n - 1]); z.set_xticklabels([jst(end[max(lo_, a0)])[:5], jst(end[n - 1])[:5]], fontsize=6.5); z.tick_params(labelsize=6.5)
        z.set_title("4時間足。灰=始点を探す範囲(端から前へ250本)", fontsize=7.5)
        notes.append(f"波の始点は端の {j1 - j0}本前(範囲は250本)" + ("。範囲の左端はデータの初め" if lo_ < 0 else ""))

    def text(self, tx, k, i, a, why, measured=(), notes=()):
        spec = SPEC[k]; wrap = wrap_ja
        word = lambda v: TFW.get(v, HOW.get(v, human(k, v)))
        vals = [f"{LABEL[col]}: {self.rename(i, k, word(self.cell(name, i, col)))}" for name, cols in spec["val"] for col in cols if col in LABEL and self.cell(name, i, col)]
        said = self.said(k, i, a, why)
        assert said != NO_WORDS, ("理由が人の言葉になっていない", i)

        if k in ("K33", "K34", "K38", "K39") and (m_ := SHAPE.search(why)): vals.insert(0, f"型の名前: {self.rename(i, k, m_[1])}")
        body = [((f"{k}  " if self.mixed else "") + "答え " + a, 15, {"○": "#1b5e20", "×": "#b71c1c"}.get(a, "#6d4c41")), ("理由(時刻は「日本時間」と書いた物のほかは UTC=−9時間):" if self.plan_mode else "理由:", 8, "gray"), (wrap(plain(self.rename(i, k, said))), 9, "black")]
        if vals: body.append(("\n".join(wrap(v) for v in vals), 8.5, "#263238"))
        if self.rownote: notes = list(notes) + ["見る所: " + self.rownote]
        if measured or notes: body.append(("\n".join(wrap(plain(v)) for v in list(measured) + list(notes)), 8.5, "#4a148c"))
        if k == "K49":
            w49 = self.cell("@K49", i, "K49_理由"); axes = []
            for x in ("ダウ", "線", "平均線", "オシレーター", "値動き"):
                m_ = re.search(rf"(?:^|。| ){x}(○|×|分からない)", w49); assert m_, ("K49: 軸の ○× が理由の欄に無い", i, x, w49[:80])
                axes.append((f"│ {x.ljust(6, '　')} │ {m_[1]}", 10, {"○": "#1b5e20", "×": "#b71c1c"}.get(m_[1], "#6d4c41")))
            body = body[:1] + [("5つの軸", 8, "gray")] + axes + body[1:]
        if k in ("K47", "K48"):
            body = body[:1] + [(f"{x}: {v}", 10, "#b71c1c" if v == "×" else "black") for x in EIGHT for v in [self.cell("", i, f"K47_{x}")]]
        tx.axis("off"); y = 1.04
        hpt = tx.get_position().height * tx.figure.get_figheight() * 72
        total = sum((s.count("\n") + 1) * z * 1.35 + 5 for s, z, _c in body)
        scale = min(1.0, hpt * (.62 if k in ("K57", "K31", "K50") else 1.06) / total)
        for s, z, col in body:
            tx.text(0, y, s, transform=tx.transAxes, fontsize=z * scale, va="top", color=col, linespacing=1.25); y -= ((s.count("\n") + 1) * z * 1.35 + 5) * scale / hpt

    def six(self, cell, tx, k, i, a, why):
        m = self.B.loc[i]; T = np.datetime64(m["入る時刻_utc"][:16], "ns"); sub = cell.subgridspec(2, 3, hspace=.62, wspace=.22); found, total = 0, 0
        for q, tf in enumerate(("W", "D", "H4", "H1", "M15", "M5")):
            ax = cell.get_gridspec().figure.add_subplot(sub[q // 3, q % 3]); o, h, l, c = self.d.arr[tf]; n = self.d.n_at(tf, T); end = np.asarray(self.d.end[tf], "datetime64[ns]")
            H = self.I.confirmed(self.d, tf, True, n)[-2:]; L = self.I.confirmed(self.d, tf, False, n)[-2:]
            a0 = max(0, min([n - 60] + [j - 3 for j in H + L]))
            fb = self.forming(tf, T); bars = [(o[j], h[j], l[j], c[j], 1.0) for j in range(a0, n)] + ([(*fb, .4)] if fb else [])
            for p, (bo, bh, bl, bc, al) in enumerate(bars):
                col = "#2e7d32" if bc >= bo else "#d32f2f"; ax.plot([p, p], [bl, bh], color=col, lw=.6, alpha=al); ax.plot([p, p], [bo, bc], color=col, lw=1.8, alpha=al)
            listed = []
            for js, px, col, name in ((H, h, "#e65100", "山"), (L, l, "#0d47a1", "谷")):
                close = len(js) == 2 and js[1] - js[0] < 9
                for r, j in enumerate(js):
                    ax.plot([j - a0], [px[j]], "o", ms=9, mfc="none", mec=col, mew=1.6)
                    dx = (-9 if r == 0 else 9) if close else 0
                    ax.annotate(f"{name}{r + 1}", (j - a0, px[j]), (dx, 7 if name == "山" else -13), textcoords="offset points", fontsize=7, color=col, ha="center", bbox=dict(fc="white", ec="none", pad=.2))
                    total += 1; found += f"{px[j]:.3f}" in why
                listed.append(" ".join(f"{name}{r + 1} {px[j]:.3f}" for r, j in enumerate(js)))
            ax.set_xlabel("\n".join(listed), fontsize=6.8, labelpad=1)
            ax.margins(y=.16); used = k == "K15" and tf == self.tf.get(i)
            ax.set_title(TFJ[tf] + (" ← 答えに使う足(場面の足)" if used else ""), fontsize=8.5, loc="left", color="#b71c1c" if used else "black"); ax.tick_params(labelsize=6.5)
            ax.set_xticks([0, len(bars) - 1]); ax.set_xticklabels([jst(end[a0])[:5], jst(end[n - 1])[:5]], fontsize=6.5)
        sg = 1 if m["向き"] == "買い" else -1; num = lambda v: float(v) if v else None
        box = cell.get_position(cell.get_gridspec().figure); fig = cell.get_gridspec().figure
        fig.text(box.x0, box.y1 + .3 / fig.get_figheight(), (f"[{k}] " if self.mixed else "") + f"{i}  {m['向き']}  入る {jst(T)}(日本時間)  {PG.headline(sg, num(m['入る値段']), num(m['損切り']), num(m['利確']))}", fontsize=10)
        notes = ["丸=確定した山2つ(橙)・谷2つ(緑)。山1・谷1が古い方。右端の薄い足は作りかけ"]
        if yen.search(why): notes.append(f"理由の文に同じ値段がある丸 {found}/{total}")
        self.text(tx, k, i, a, why, (), notes)

    def k45(self, cell, tx, fig, k, i, a, why):
        m = self.B.loc[i]; T = np.datetime64(m["入る時刻_utc"][:16], "ns"); tf = self.tf.get(i, "M5"); n = self.d.n_at(tf, T); a0k = max(0, n - 1000)
        o, h, l, c = self.d.arr[tf]; end = np.asarray(self.d.end[tf], "datetime64[ns]")
        x = pd.DataFrame(dict(o=o[a0k:n], h=h[a0k:n], l=l[a0k:n], c=c[a0k:n])); Q = self.ind.indicators(x); said = self.said(k, i, a, why)
        checked = []
        for name, key in (("RSI", "rsi"), ("MACD", "mac")):
            for v in re.findall(name + r"([+\-]?\d+\.\d+)", said):
                got = float(Q[key].iat[-1]); assert abs(got - float(v)) <= .1 + 1e-9, ("K45: 文の数字と絵の右端の値が違う", i, name, v, round(got, 3))
                checked.append(f"{name} 文 {v} / 絵の右端 {got:.3f}")
        if not checked: checked.append("理由の文に RSI・MACD の数字が無いので、数字は照らしていない")
        N_ = min(120, len(x)); cut = slice(len(x) - N_, len(x)); p_ = np.arange(N_); sub = cell.subgridspec(3, 1, height_ratios=[2.2, 1, 1], hspace=.08)
        ax, am, ar = (fig.add_subplot(sub[q]) for q in range(3))
        for q, j in enumerate(range(n - N_, n)):
            col = "#2e7d32" if c[j] >= o[j] else "#d32f2f"; ax.plot([q, q], [l[j], h[j]], color=col, lw=.7); ax.plot([q, q], [o[j], c[j]], color=col, lw=2.6)
        for key, lab, col in (("up", "ボリンジャー上", "#6a1b9a"), ("s20", "中", "#e67e22"), ("dn", "下", "#6a1b9a")):
            ax.plot(p_, Q[key].iloc[cut].values, color=col, lw=1); ax.annotate(f"{lab} {Q[key].iat[-1]:.3f}", (N_, Q[key].iat[-1]), fontsize=7, color=col, va="center", annotation_clip=False)
        am.bar(p_, Q["his"].iloc[cut].values, color="#90a4ae"); am.plot(p_, Q["mac"].iloc[cut].values, color="#0d47a1", lw=1); am.plot(p_, Q["sig"].iloc[cut].values, color="#e65100", lw=1)
        am.axhline(0, color="black", lw=.8); am.set_title(f"MACD {Q['mac'].iat[-1]:+.3f}(青) シグナル {Q['sig'].iat[-1]:+.3f}(橙) 灰=差", fontsize=7.5, loc="left", y=.84)
        ar.plot(p_, Q["rsi"].iloc[cut].values, color="#1565c0", lw=1); ar.set_ylim(0, 100); ar.set_yticks([30, 50, 70])
        for v in (30, 50, 70): ar.axhline(v, color="gray", lw=.7, ls="--")
        ar.set_title(f"RSI {Q['rsi'].iat[-1]:.1f}", fontsize=7.5, loc="left", y=.84)
        for q in (ax, am, ar): q.set_xlim(-1, N_ + 14); q.tick_params(labelsize=7)
        ax.set_xticks([]); am.set_xticks([]); ar.set_xticks(range(0, N_, 20)); ar.set_xticklabels([jst(end[n - N_ + q]) for q in range(0, N_, 20)], fontsize=7)
        sg = 1 if m["向き"] == "買い" else -1; num = lambda v: float(v) if v else None
        ax.set_title((f"[{k}] " if self.mixed else "") + f"{i}  {m['向き']}  入る {jst(T)}(日本時間)  {TFJ[tf]}(閉じた足だけ)  {PG.headline(sg, num(m['入る値段']), num(m['損切り']), num(m['利確']))}", fontsize=9, loc="left")
        self.text(tx, k, i, a, why, (), checked)

    def extra(self, k, ans, out):
        """tables/step_fx_look_scenes.csv(不具合,項目,id,見る所)があれば、その場面を別の絵(4 場面ずつ)にする。"""
        t = rd("step_fx_look_scenes")
        if t is None: return
        x = t[t["項目"].str[:3] == k]
        want = list(dict.fromkeys(x["id"]))
        skip = [i for i in want if i in self.ban or i not in self.B.index or i not in ans]
        if skip: print(k, "見る場面のうち描かない(32 場面・確かめに使った行・表に無い):", skip, flush=True)
        want = [i for i in want if i not in skip]
        for n in range(0, len(want), 4):
            part = want[n:n + 4]
            note = " / ".join(f"{r['id']}: {r['見る所']}" for r in x.to_dict("records") if r["id"] in part)
            try:
                p, size = self.draw(k, [(i, *ans[i]) for i in part], note, out / f"FY_{k}_look{n // 4 + 1}.png", pad4=False)
                print(p.name, part, size, flush=True)
            except Exception:                                  # 1 場面が落ちたら 1 つずつ描き、落ちる場面を名前で出す
                plt.close("all")
                for i in part:
                    try:
                        p, size = self.draw(k, [(i, *ans[i])], note, out / f"FY_{k}_look{n // 4 + 1}_{i}.png", pad4=False); print(p.name, size, flush=True)
                    except Exception as e: plt.close("all"); print(k, "の見る場面は描けない:", i, type(e).__name__, str(e)[:160], flush=True)

    def draw(self, k, rows, note, path, pad4=True):
        assert rows, ("場面が 0 個。絵を置かない", k)
        assert not [i for i, _a, _w in rows if i in self.ban], ("最後の 20(FINAL20B)の場面が混じった", k)
        six = k in ("K13", "K15"); rows = [rows[0], rows[2] if k == "K15" and len(rows) > 2 else rows[-1]] if six and pad4 and len(rows) > 2 else rows
        nr = max(len(rows), 1); H = (6.4 if six else 5.4 if k == "K45" else 4.1) * nr + 1.2
        fig = plt.figure(figsize=(15, H), dpi=88); g = fig.add_gridspec(nr, 3, width_ratios=[2.0, .4, 1], left=.045, right=.985, top=1 - 1.0 / H, bottom=(1.3 if note else .75) / H, hspace=.2 if six else .32, wspace=.02)
        for r, (i, a, why) in enumerate(rows):
            if six: self.six(g[r, 0:2], fig.add_subplot(g[r, 2]), k, i, a, why)
            elif k == "K45": self.k45(g[r, 0], fig.add_subplot(g[r, 2]), fig, k, i, a, why)
            else: self.panel(fig.add_subplot(g[r, 0]), fig.add_subplot(g[r, 2]), k, i, a, why)
        fig.text(.045, 1 - .22 / H, f"{k}  実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。" + ("試し: つなぐ前の元の列" if self.plan_mode else "つないだ後の表 step_ck_items3"), fontsize=12, va="top")
        fig.text(.045, (.62 if note else .08) / H, "緑=上げ・赤=下げ。時刻は日本時間(足の終わりの時刻" + ("。右の理由の文で UTC と断った所は除く" if self.plan_mode else "") + ")。\n入る値段は、買いは買値(Ask)・売りは売値(Bid)。足と線は売値(Bid)。", fontsize=8.5, color="#37474f", va="bottom")
        if note: fig.text(.045, .08 / H, "\n".join(textwrap.wrap(plain(note), 110)[:2]), fontsize=9, color="#b71c1c", va="bottom")
        buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); data = buf.getvalue(); q = 256
        while len(data) > 300000 and q >= 8:
            t = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(t, "PNG", optimize=True); data = t.getvalue(); q //= 2
        if len(data) > 300000:
            im = Image.open(io.BytesIO(buf.getvalue())).convert("RGB"); im = im.resize((int(im.width * .85), int(im.height * .85)), Image.LANCZOS); t = io.BytesIO(); im.quantize(64).save(t, "PNG", optimize=True); data = t.getvalue()
        p = path; v = 1
        while p.exists(): v += 1; p = path.with_name(f"{path.stem}_v{v}.png")
        p.write_bytes(data); return p, len(data)

    def encode(self, fig):
        buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); data = buf.getvalue(); q = 256
        while len(data) > 300000 and q >= 8:
            t = io.BytesIO(); Image.open(io.BytesIO(buf.getvalue())).convert("RGB").quantize(q).save(t, "PNG", optimize=True); data = t.getvalue(); q //= 2
        if len(data) > 300000:
            im = Image.open(io.BytesIO(buf.getvalue())).convert("RGB"); im = im.resize((int(im.width * .85), int(im.height * .85)), Image.LANCZOS); t = io.BytesIO(); im.quantize(64).save(t, "PNG", optimize=True); data = t.getvalue()
        return data

    def page(self, rows, name, path):
        """まぜた紙。rows=[(項目, id, 答え, 理由, 見る所)]。"""
        assert rows and not [r for r in rows if r[1] in self.ban], ("空か、最後の 20(FINAL20B)の場面が混じった", name)
        hs = [6.4 if r[0] in ("K13", "K15") else 5.4 if r[0] == "K45" else 4.1 for r in rows]; H = sum(hs) + 1.2
        fig = plt.figure(figsize=(15, H), dpi=88); g = fig.add_gridspec(len(rows), 3, width_ratios=[2.0, .4, 1], height_ratios=hs, left=.045, right=.985, top=1 - 1.0 / H, bottom=.75 / H, hspace=.32, wspace=.02)
        self.mixed = True; txs = []
        try:
            for r, (k, i, a, why, note) in enumerate(rows):
                self.rownote = note; before = len(fig.axes); tx = fig.add_subplot(g[r, 2]); txs.append((k, i, tx))
                if k in ("K13", "K15"): self.six(g[r, 0:2], tx, k, i, a, why)
                elif k == "K45": self.k45(g[r, 0], tx, fig, k, i, a, why)
                else: self.panel(fig.add_subplot(g[r, 0]), tx, k, i, a, why)
                self.scan(k, i, why, fig.axes[before:])
            self.shown = [(k, i, tx.texts[0].get_text()) for k, i, tx in txs]
        except Exception:
            plt.close("all"); raise
        finally:
            self.mixed, self.rownote = False, ""
        fig.text(.045, 1 - .22 / H, f"{name}  実験・観測専用(入ってよいではない)。右端が入る時(後の足は描かない)。行ごとに [項目] が違う", fontsize=12, va="top")
        fig.text(.045, .08 / H, "緑=上げ・赤=下げ。時刻は日本時間(足の終わりの時刻)。\n入る値段は、買いは買値(Ask)・売りは売値(Bid)。足と線は売値(Bid)。", fontsize=8.5, color="#37474f", va="bottom")
        data = self.encode(fig); assert len(data) <= 300000
        assert not path.exists(), ("上書きしない", path)
        path.write_bytes(data); return len(data)

    def scan(self, k, i, why, axes):
        """絵の字の時刻を調べる: 入る時刻より後 / 表の理由の UTC の時刻がそのまま出ている。"""
        T = np.datetime64(self.B.at[i, "入る時刻_utc"][:16], "ns"); limit = jst(T); year = str(T)[:4]
        texts = []
        for ax in axes:
            for a_ in [ax] + list(getattr(ax, "child_axes", [])):
                texts += [t.get_text() for t in a_.texts] + [a_.get_title(), a_.get_title("left"), a_.get_xlabel()]
        pat = re.compile(r"(?<![\d.])(\d{1,2})[-/](\d{1,2})[ T](\d\d:\d\d)")
        norm = lambda m_: f"{int(m_[1]):02d}-{int(m_[2]):02d} {m_[3]}"
        shown = {norm(m_) for t in texts for m_ in pat.finditer(t)}
        later = sorted(v for v in shown if v > limit and not (limit[:2] == "01" and v[:2] == "12"))
        utc = set() if "日本時間" in why else {norm(m_) for m_ in pat.finditer(why)}
        raw = sorted(v for v in utc & shown if jst(np.datetime64(f"{year}-{v[:5]}T{v[6:]}", "ns")) not in shown)
        if later or raw: self.times_bad.append((k, i, "後" if later else "", later[:3], "UTC" if raw else "", raw[:3]))

    def wanted(self):
        """描く物 {(項目, id): [理由の印 (a)〜(d), 見る所]}。(a) step_fy_list_v2 (b) step_fx_recheck_check (c) step_fx_d15_need (d) step_fx_defects の D61・D65 の ×。"""
        want, lost = {}, []
        ans = lambda k: self.cache.setdefault(("ans", k), self.answers(k))
        def add(k, i, tag, note):
            if k not in ITEMS: return
            if i in self.ban or i not in self.B.index or i not in ans(k): lost.append(f"{tag}{k}:{i}"); return
            w = want.setdefault((k, i), [set(), ""]); w[0].add(tag); w[1] = w[1] or note
        for r in rd("step_fy_list_v2").to_dict("records"):
            for i in str(r["id"]).split():
                if i != "nan": add(r["項目"], i, "a", "")
        for r in rd("step_fx_recheck_check").to_dict("records"): add(r["項目"], r["id"], "b", f"前に見た時の答え {r['見た時の答え']} → 今 {r['今の答え']}")
        for r in rd("step_fx_d15_need").to_dict("records"):
            k = r["項目"]
            for x in ("○", "×"):
                need = int(r["足りない" + x] or 0)
                order = sorted([i for i in ans(k) if i in self.B.index and self.B.at[i, "組_合わせ"] == "主" and i not in self.ban and ans(k)[i][0] == x], key=lambda i: ((k, i) in want, i in self.seen, hashlib.sha256(f"{SEED}|{k}|{i}".encode()).hexdigest())) if need else []
                for i in order[:need]: add(k, i, "c", f"答え {x} が絵と合うか")
        d = rd("step_fx_defects"); bad = d[d["不具合"].isin(["D61", "D65"]) & (d["結果"] == "×")]
        print("(d) D61・D65 の × の行(場面の id があれば足す):", [(r["不具合"], r["行の数"], str(r["例"])) for r in bad.to_dict("records")], flush=True)
        for r in bad.to_dict("records"):
            for m_ in re.finditer(r"\b((?:R|X|BL)\d{4}(?:_cf)?):(K\d\d)", str(r["例"])): add(m_[2], m_[1], "d", r["条件"])
        if lost: print("描かない(最後の 20・確かめに使った行・表に無い):", len(lost), lost, flush=True)
        return want

    @staticmethod
    def pages(keys):
        """同じ場面の行は同じ紙に(1 枚 4 行まで)。紙の数が少なくなる順に詰める。"""
        by = {}
        for k, i in sorted(keys): by.setdefault(i, []).append(k)
        groups = [[(k, i) for k in ks[n:n + 4]] for i, ks in sorted(by.items()) for n in range(0, len(ks), 4)]
        out = []
        for g_ in sorted(groups, key=lambda g_: (-len(g_), g_[0])):
            for p in out:
                if len(p) + len(g_) <= 4: p.extend(g_); break
            else: out.append(list(g_))
        return sorted(out, key=min)

    def batch(self, a):
        """list: 一覧 tables/step_fy_list_v3.csv を作り(あればその紙の割り方のまま)、紙を置き場(scratchpad)に描き、docs に置く。
        --pages 番号,.. = その紙だけ置く(最初の 6 枚)。指定なし = まだ置いていない次の 48 枚。前に置いた紙が開かれていなければ置かない。"""
        opt = dict(zip(a[::2], a[1::2])); rec = TAB / "step_fy_list_v3.csv"; cols = ["紙", "絵", "場面", "項目", "今の答え", "入れた理由"]
        old = pd.read_csv(rec, dtype=str, keep_default_na=False) if rec.exists() else None
        if old is None or "--rebuild" in opt:
            assert old is None or not (old["絵"] != "").any(), "もう絵を置いた一覧は作り直さない"
            want = self.wanted(); pages = self.pages(want)
            old = pd.DataFrame([(str(n), "", i, k, self.cache[("ans", k)][i][0], "".join(f"({t})" for t in sorted(want[k, i][0]))) for n, p in enumerate(pages, 1) for k, i in p], columns=cols)
            notes = {f"{k}:{i}": v[1] for (k, i), v in want.items()}
            old.to_csv(rec, index=False); (STAGE.parent / "fy_notes.pkl").write_bytes(pickle.dumps(notes))
        notes = pickle.loads((STAGE.parent / "fy_notes.pkl").read_bytes()) if (STAGE.parent / "fy_notes.pkl").exists() else {}
        extra_ = rd("step_fx_need_scenes"); new_ = {}
        for r in [] if extra_ is None else extra_.to_dict("records"):
            k, i = r["項目"], r["場面"]; notes[f"{k}:{i}"] = r["なぜ"]
            if ((old["項目"] == k) & (old["場面"] == i)).any():
                m_ = (old["項目"] == k) & (old["場面"] == i)
                if "(d)" not in old.loc[m_, "入れた理由"].iloc[0]: old.loc[m_, "入れた理由"] += "(d)"
            elif i in self.ban or i not in self.B.index: print("(d) で描かない", k, i)
            else: new_[k, i] = r["今の答え"]
        if new_:
            top = old["紙"].astype(int).max()
            old = pd.concat([old, pd.DataFrame([(str(top + n), "", i, k, new_[k, i], "(d)") for n, p_ in enumerate(self.pages(new_), 1) for k, i in p_], columns=cols)], ignore_index=True)
        old.to_csv(rec, index=False); (STAGE.parent / "fy_notes.pkl").write_bytes(pickle.dumps(notes))
        pages = {int(n): list(zip(g_["項目"], g_["場面"])) for n, g_ in old.groupby("紙")}
        ans = {k: self.answers(k) for k in sorted(set(old["項目"]))}
        moved = [(r.項目, r.場面) for r in old.itertuples() if ans[r.項目][r.場面][0] != r.今の答え]
        assert not moved, ("一覧の答えと表が違う(表が変わった)", len(moved), moved[:8])
        print("紙", len(pages), "行", len(old), "場面", old["場面"].nunique(), "理由ごと", {t: int(old["入れた理由"].str.contains(t, regex=False).sum()) for t in ("(a)", "(b)", "(c)", "(d)")}, flush=True)
        if "--list" in opt:
            for n, p in pages.items(): print(n, " ".join(f"{k}:{i}" for k, i in p))
            return
        if "--fix" in opt: return self.fix(old, pages, ans, notes, rec, opt)
        placed = set(int(x) for x in old.紙[old["絵"] != ""])
        ps = _load("fy_ps", "../../../scripts/pic_seen.py"); seen = ps.load()
        unopened = [p for p in sorted(set(old["絵"]) - {""}) if (ROOT / p).exists() and ps.sha(ROOT / p) not in seen.get(p, ())]
        redo = [int(x) for x in opt["--redo"].split(",")] if "--redo" in opt else []          # 置いた紙の直し(_v2 で置く)
        first = sorted({int(x) for x in old.紙[old["入れた理由"] == "(d)"]})
        nums = [int(x) for x in opt["--pages"].split(",")] if "--pages" in opt else [n for n in first + sorted(set(pages) - set(first)) if n not in placed][:48]
        nums = redo + [n for n in nums if n not in placed]
        if unopened: print("次は置かない。前に置いた絵でまだ開かれていない物", len(unopened), "枚:", unopened[:6]); return
        out = ROOT / "docs/research/v7_scenes/step_fy"; out.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha256(old[["紙", "場面", "項目", "今の答え"]].to_csv().encode() + Path(__file__).read_bytes()).hexdigest()[:10]
        stage = STAGE / key; stage.mkdir(parents=True, exist_ok=True); done = 0; bad = []
        fresh = pd.read_csv(TAB / "step_ck_items3.csv.gz", dtype=str, keep_default_na=False, comment="#").set_index("id")          # 照らし用に別に読む
        for n in nums:
            rows = [(k, i, *ans[k][i], notes.get(f"{k}:{i}", "")) for k, i in pages[n]]; path = stage / f"FY_L{n:02d}.png"; self.shown = []
            if path.exists(): path.unlink()                                  # 置き場(scratchpad)の下書きだけ描き直す
            try: size = self.page(rows, path.stem, path)
            except Exception as e:
                plt.close("all"); bad.append((n, type(e).__name__, str(e)[:200])); print("描けない紙", bad[-1], flush=True); continue
            wrong = [(k, i, t) for k, i, t in self.shown if t != f"{k}  答え {fresh.at[i, k]}"]
            assert not wrong and sorted((k, i) for k, i, _t in self.shown) == sorted(pages[n]), ("絵の中の答えと表が違う", n, wrong)
            dst = out / f"FY_L{n:02d}.png"; v = 1
            while dst.exists(): v += 1; dst = out / f"FY_L{n:02d}_v{v}.png"
            dst.write_bytes(path.read_bytes()); done += 1; old.loc[old.紙 == str(n), "絵"] = str(dst.relative_to(ROOT)); old.to_csv(rec, index=False)
            print(dst.name, len(rows), size, "答えの照らし", len(self.shown), "違い 0", flush=True)
        print("置いた", done, "枚。まだ置いていない紙", len(pages) - len(set(old.紙[old["絵"] != ""])), "描けない", bad)

    def fix(self, old, pages, ans, notes, rec, opt):
        """全部の紙を置き場に描き直し、直した所がある置いた紙(_v2)と、まだ置いていない紙を docs に置く。前の絵は消さない。"""
        stage = STAGE / ("fix_" + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:10]); stage.mkdir(parents=True, exist_ok=True)
        fresh = pd.read_csv(TAB / "step_ck_items3.csv.gz", dtype=str, keep_default_na=False, comment="#").set_index("id")
        changed, tags, bad = [], {}, []
        for n in sorted(pages):
            rows = [(k, i, *ans[k][i], notes.get(f"{k}:{i}", "")) for k, i in pages[n]]; path = stage / f"FY_L{n:02d}.png"; self.shown, self.flags = [], set()
            if path.exists(): path.unlink()
            try: size = self.page(rows, path.stem, path)
            except Exception as e: plt.close("all"); bad.append((n, type(e).__name__, str(e)[:200])); print("描けない紙", bad[-1], flush=True); continue
            wrong = [(k, i, t) for k, i, t in self.shown if t != f"{k}  答え {fresh.at[i, k]}"]
            assert not wrong and len(self.shown) == len(pages[n]), ("絵の中の答えと表が違う", n, wrong)
            for f_ in self.flags: tags.setdefault(f_[2], set()).add((f_[0], f_[1]))
            placed = (old.紙 == str(n)) & (old["絵"] != "")
            if self.flags or not placed.any(): changed.append(n)
            print(path.name, "".join(sorted({f_[2] for f_ in self.flags})), size, flush=True)
        print("直しが当たったマス", {t: len(v) for t, v in sorted(tags.items())}, "時刻の疑い", len(self.times_bad), self.times_bad[:20], "描けない", bad)
        pickle.dump((changed, tags, self.times_bad, bad, str(stage)), open(stage / "done.pkl", "wb"))

    def put(self, stage, nums):
        rec = TAB / "step_fy_list_v3.csv"; old = pd.read_csv(rec, dtype=str, keep_default_na=False); out = ROOT / "docs/research/v7_scenes/step_fy"; done = []
        for n in nums:
            src = Path(stage) / f"FY_L{n:02d}.png"; dst = out / f"FY_L{n:02d}.png"; v = 1
            while dst.exists(): v += 1; dst = out / f"FY_L{n:02d}_v{v}.png"
            dst.write_bytes(src.read_bytes()); old.loc[old.紙 == str(n), "絵"] = str(dst.relative_to(ROOT)); old.to_csv(rec, index=False); done.append(dst.name)
        return done

    def k25_mismatch(self, i, a, why):
        """理由の文の「状態=」と、同じ表の欄 K25_state が違うか。"""
        col = self.cell(SRC["K25"][0], i, "K25_state"); said = re.findall(r"状態=([^)、]+)", why)
        return bool(col and said and col not in said)

    def one(self, k, out):
        self.same_table_only(k); ans = self.answers(k)
        if k == "K25":
            main = [i for i in ans if i in self.B.index and self.B.at[i, "組_合わせ"] == "主"]
            bad = [i for i in main if self.k25_mismatch(i, *ans[i])]
            print("K25 欄と理由の文が違う主の行", len(bad), "/", len(main), bad[:12], flush=True)
        got, note = self.pick(k, ans)
        rows = [(i, ans[i][0], ans[i][1]) for i in got]
        if k == "K28":
            for i, _a, w in rows:
                t_ = dict(re.findall(r"(外へ出た足|決めた足) (\d{4}-\d\d-\d\dT\d\d:\d\d)", w))
                assert len(t_) < 2 or t_["決めた足"] > t_["外へ出た足"], ("K28: 決めた足が外へ出た足と同じ(元の表の付け方。直し待ち)", i, t_)
        if k in ("K47", "K48"): assert all(f"K47_{x}" in (self.I3.columns if not self.plan_mode else []) for x in EIGHT), ("8 つの答えの列がつないだ表にまだ無い",)
        if k == "K36": assert "K36_帯の下" in self.table(SRC[k][0]).columns, ("K36: 帯の値段と 3 つの時刻の列がまだ表に無い",)
        diff = [(i, col, v, g) for i, a, w in rows for col, v, g, st in self.numbers(k, i, self.said(k, i, a, w) if k == "K23" else w) if st == "違う"]
        if diff: print(k, "は描かずに止めた。欄と理由の文の数字が違う(id, 列, 欄, 文):", diff); return
        if k == "K25" and (stop := [i for i, a, w in rows if self.k25_mismatch(i, a, w)]):
            print("K25 は描かずに止めた。選ばれた場面で欄と文が違う:", stop); return
        p, size = self.draw(k, rows, note, out / (f"TRY_{k}.png" if self.plan_mode else f"FY_{k}.png"))
        print(p.name, [(i, a, "見た" if i in self.seen else "") for i, a, _w in rows], size, flush=True)
        self.extra(k, ans, out)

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
    if a and a[0] == "list": return Tool(False).batch([y for x in a[1:] for y in ((x, "1") if x in ("--list", "--rebuild", "--fix") else (x,))])
    plan = "--plan" in a; fake = "--fake" in a; a = [x for x in a if x not in ("--plan", "--fake")]
    tool = Tool(plan)
    if fake: return tool.fake(Path(a[0]))
    if a == ["count"]: return tool.count()
    out = ROOT / "docs/research/v7_scenes/step_fy"; out.mkdir(parents=True, exist_ok=True)
    for k in (ITEMS if a == ["all"] else a):
        try: tool.one(k, out)
        except AssertionError as e: plt.close("all"); print(k, "は絵を置かずに止めた:", e, flush=True)
        except Exception as e:                                # 1 項目で落ちても残りは描く。落ちた所は出す
            plt.close("all"); t_ = traceback.extract_tb(e.__traceback__); print(k, "は落ちた:", type(e).__name__, str(e)[:200], [f"{Path(f.filename).name}:{f.lineno}" for f in t_][-4:], flush=True)
    if tool.dropped: print("別の表なので出していない欄・印:", tool.dropped)
    if tool.need: print("つないだ表に無い列:", sorted(tool.need))


if __name__ == "__main__":
    main(sys.argv[1:])
