"""実験。観測専用。新しい表から作った文を読み戻して、表の値と照らす(数・時刻・向き・最後の○×)。勝ち負けは読まない。
python -B step_wd7_readback.py          … 照らす
python -B step_wd7_readback.py --break  … 文を 3 行わざとこわして、3 行とも見つかる事を見る(表は書き替えない)"""
import collections
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def load(n):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f"{n}.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N = load("step_wd6_new"); W = load("step_wd_words")
V17 = load("step_wd17_k43"); assert N.SWAP.WORDS == "step_wd_words_v9"
pd = W.pd
rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)
# 古い表で作った文なら、ここで止まる: 言葉の表は照らした指紋の物で、K43・K50 の行は v8 のまま(K43 の値の表 step_wd17_k43 がそのまま使える)。K43 の元の表は v8 を作った時のまま
VS = importlib.util.spec_from_file_location("vt", HERE.parents[1] / "scripts/verified_tables.py"); VT = importlib.util.module_from_spec(VS); VS.loader.exec_module(VT)
_f = f"research_pdca/v7_scenes/tables/{N.SWAP.WORDS}.csv.gz"; assert VT.sha((HERE.parents[1] / _f).read_bytes()) == VT.load()[_f]["sha"], "言葉の表が照らした指紋と違う"
_r = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)
_q = [x[x.項目.isin(["K43", "K50"])].set_index(["id", "項目"]).sort_index() for x in (_r(V17.NEW), _r(N.SWAP.WORDS))]; assert _q[0].equals(_q[1]), "K43・K50 の行が v8 と違う"
_s = dict(x.split(",") for x in V17.SHA.read_text().splitlines()[1:])
# 見るのは文の元の値の表。code/step_fr8_cols.py は後で注記「# K43」が 1 か所足されただけ(c42f371)なので入れない
for _n in ("tables/step_fr8_cols.csv.gz", "tables/step_wd17_k43.csv.gz", "code/step_wd17_k43.py"): assert V17.sha(HERE / _n) == _s[_n], ("v8 を作った後に替わった", _n)
got, _bad = W.load([]); T = N.load(TAB, W.PLAN, got); main = {r["id"]: r for r in rd("step_dw7_main").to_dict("records")}
words = rd(N.SWAP.WORDS); V43 = {r["id"]: r for r in rd("step_wd17_k43").to_dict("records")}          # K43 の文の一番先・戻りの時刻と値段
COL = N.FIELDS
NUM = re.compile(r"\d+/\d+ \d\d:\d\d|-?\d+(?:\.\d+)?")
# 文の決まりの言葉に出る数(表の値ではない)。項目ごと
FIXED = dict(K06="24", K09="4", K20="23", K22="2 1 5", K23="4 3 1", K24="0.3 0.50", K25="2 5 15 1", K28="0.3", K29="3", K30="3 2",
             K31="50 61.8 78.6 4 15 24 1", K33="20 2 15 5 1 4", K34="2 0.5 1.5 15 5 1 4", K36="2 1 4", K38="20 2 15 5 1 4", K39="4 3 15 5 1",
             K40="4 5 15 1", K41="1 0.50", K43="0 1 2 0.3 1.0", K45="15 5 120 2 20 3 140 1", K47="8", K48="8 3", K57="3 1 4 5", K42="1")


def allowed(k, i):
    """その行の表の値に出る数と時刻(日本時間に直した物)"""
    out_n, out_t = [], set()
    srcs = [T[k][i], main[i]] + ([T["K33"][i]] if k in ("K29", "K30") else []) + ([T["wick"].get(i, {})] if k == "K41" else []) + ([T["k25w"].get(i, {})] if k == "K25" else []) + ([T["k24c"].get(i, {})] if k == "K40" else []) + T["once"].get((i, k), []) + ([V43.get(i, {})] if k == "K43" else [])
    for x in T["once"].get((i, k), []) if k == "K09" else []:   # 決め83: 戻りの先と線の差(pips)を別に出し直す
        for p in T[k][i]["K09_届いた物_値段"].split("、"): srcs.append(dict(d=f"{abs(float(p) - float(x['値段'])) * 100:.1f}"))
    if k == "K09":                                       # 日足の帯の端から入る値段までの距離(文の pips)を別に出し直す
        px = float(main[i]["入る値段"])
        for lo, hi in re.findall(r"日足の戻りの帯\(([\d.]+)〜([\d.]+)\)", T[k][i]["K09_理由"]): srcs.append(dict(d=f"{max(float(lo) - px, px - float(hi), 0) * 100:.0f}"))
    for r in srcs:
        for name, v in r.items():
            s = str(v)
            for m in re.finditer(r"(?:(\d{4})-)?(\d\d-\d\d)[ T](\d\d:\d\d)", s):
                t = pd.Timestamp(f"{m[1] or '2022'}-{m[2]} {m[3]}") + pd.Timedelta(hours=0 if "日本時間" in s or name == "K24_理由" else 9)            # K24 の元の文は日本時間(step_wk1)
                out_t.add(f"{t.month}/{t.day} {t:%H:%M}")
            out_n += [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", s)]
    return out_n, out_t


def read(rows):
    bad = []
    for i, k, ans, s in rows:
        if k not in COL or k == "K44" or s.startswith("作れない"): continue
        if i not in T[k]: bad.append((i, k, "表に行が無い")); continue
        truth = got[k][i]
        if ans != truth or not s.endswith("→" + truth): bad.append((i, k, f"最後の答えが表の {truth} と違う")); continue
        side = main[i]["向き"]; other = "売り" if side == "買い" else "買い"
        if other in s and "逆" not in s: bad.append((i, k, f"向きが表の {side} と違う")); continue
        body = re.sub(r"ほか\d+つ?|(?<![A-Za-z])(?:BL|R|X)\d{4}", "", s)          # 場面・三角の番号は値ではない
        if k == "K01":                                                  # 文の「味方」「逆」を材料ごとに数え直す
            cnt = tuple(len(re.findall(r"(?:金利|中銀|通貨の強さ|リスク)" + w, s)) for w in ("味方", "逆"))
            m = re.search(r"味方(\d)・逆(\d)→", s); want = (int(T[k][i]["K01_味方の数"]), int(T[k][i]["K01_逆の数"]))
            if cnt != want or not m or (int(m[1]), int(m[2])) != want: bad.append((i, k, "味方・逆の数が表と違う"))
            continue
        if k in ("K29", "K30"):
            axes = [got["ax_fib"][i] == "○", got["K33"][i] == "○" and T["K33"][i]["軸_型の近さ"] == "○", got["ax_flip"][i] == "○"]
            m = re.search(r"戻りの帯(○|×)・型(○|×)・役割の線(○|×)で(\d)/3", s)
            if m and ([x == "○" for x in m.groups()[:3]] != axes or int(m[4]) != sum(axes)): bad.append((i, k, "軸の○×か数が表と違う"))
            continue
        if k == "K25": body = re.sub(r"\d+本の線", "", body)
        if k == "K43": body = re.sub(r"(先 ?(\d+/\d+) \d\d:\d\d ?から戻り ?)(\d\d:\d\d)", r"\1\2 \3", body)          # 同じ日は日付を 1 回だけ書く
        nums, times = allowed(k, i); fixed = [float(x) for x in FIXED.get(k, "").split()]
        for x in NUM.findall(body):
            if " " in x:
                if x not in times: bad.append((i, k, f"時刻 {x} が表に無い")); break
                continue
            d = len(x.split(".")[1]) if "." in x else 0
            if float(x) not in fixed and not any(abs(float(x) - y) <= .5 * 10 ** -d + 1e-9 for y in nums): bad.append((i, k, f"数 {x} が表に無い")); break
    return bad


rows = list(words[["id", "項目", "答え", "理由_言葉"]].itertuples(index=False, name=None))
cant = words[words.理由_言葉.str.startswith("作れない") | words.理由_言葉.str.contains("。→|理由も書けない|まだ空")].項目.value_counts().to_dict()   # 中身の無い文も数える
if "--break" in sys.argv:
    pick = []
    for k, f in (("K43", lambda s: re.sub(r"=[\d.]+本分", "=9.87本分", s)), ("K33", lambda s: s[:-1] + ("×" if s[-1] != "×" else "○")),
                 ("K45", lambda s: s.replace("買い", "＿").replace("売り", "買い").replace("＿", "売り"))):
        n = next(n for n, r in enumerate(rows) if r[1] == k and f(r[3]) != r[3] and "逆" not in r[3]); i, k_, a, s = rows[n]
        rows[n] = (i, k_, a, f(s)); pick.append((i, k_))
    hit = {(b[0], b[1]) for b in read(rows)} & set(pick)
    print("こわした 3 行", pick, "見つかった", len(hit)); sys.exit(0 if len(hit) == 3 else 1)
bad = read(rows)
rd_ = {(i, k): s for i, k, _a, s in rows}; band = lambda s: re.findall(r"帯(\d+\.\d{3})〜(\d+\.\d{3})", s)
g36 = {r["id"]: r for r in rd(N.SWAP.GB).to_dict("records")}; t23 = {r["id"]: r for r in rd(N.SWAP.K23T).to_dict("records")}
n36 = collections.Counter()
for i, r in t23.items():                                 # K23 の役割の帯は K36 と同じ帯(決め70): 本数と値段
    if int(r["K23_○の帯の本数"]) != int(g36[i]["K36_○の帯の本数"] or 0): n36["帯の本数が K36 と違う"] += 1
    a, b = band(rd_[i, "K23"]), band(rd_[i, "K36"])
    allb = [(f"{float(x):.3f}", f"{float(y):.3f}") for x, y in re.findall(r" ([\d.]+)〜([\d.]+) 抜け", r["K23_役割の帯_全部"])]
    if a and a[0] not in allb: n36["K23 の文の帯が表の帯に無い"] += 1
    if g36[i]["K36_新"] == "○" and b:
        n36["K36=○ を照らした"] += 1
        if b[0] not in allb: n36["K36 の文の帯が K23 の帯に無い"] += 1
print("K23とK36の帯", dict(n36))
print("照らした行", sum(r[1] in COL and r[1] != "K44" for r in rows), "違い", len(bad), "作れない", cant)
c = {}
for i, k, why in bad: c.setdefault(k, []).append((i, why))
for k, v in sorted(c.items()): print(" ", k, len(v), v[:3])
