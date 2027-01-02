"""実験。観測専用。新しい表から作った文を読み戻して、表の値と照らす(数・時刻・向き・最後の○×)。勝ち負けは読まない。
python -B step_wd7_readback.py          … 照らす
python -B step_wd7_readback.py --break  … 文を 3 行わざとこわして、3 行とも見つかる事を見る(表は書き替えない)"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def load(n):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f"{n}.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


N = load("step_wd6_new"); W = load("step_wd_words")
W.check()                                                              # 古い表で作った文なら、ここで止まる
pd = W.pd
rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)
T = N.load(TAB); main = {r["id"]: r for r in rd("step_dw7_main").to_dict("records")}
words = rd("step_wd_words_v3")
COL = {k: (key, col) for key, (_n, cols) in N.TABLES.items() for k, col in cols.items()}
NUM = re.compile(r"\d+/\d+ \d\d:\d\d|-?\d+(?:\.\d+)?")
# 文の決まりの言葉に出る数(表の値ではない)。項目ごと
FIXED = dict(K06="24", K09="4", K20="23", K22="2 1 5", K23="4 1", K24="0.3", K25="2 5 15 1", K28="0.3", K29="3", K30="3 2",
             K31="50 61.8 78.6 4 15 24 1", K33="20 2 15 5 1 4", K34="2 0.5 1.5 15 5 1 4", K36="2 1 4", K38="20 2 15 5 1 4", K39="4 3 15 5 1",
             K40="4 5 15 1", K41="1", K43="1 2 0.3 1.0", K45="15 5 120 2 20 3 140 1", K47="8", K48="8 3", K57="3 1 4 5", K42="1")


def allowed(k, i, key):
    """その行の表の値に出る数と時刻(日本時間に直した物)"""
    out_n, out_t = [], set()
    srcs = [T[key][i], main[i]] + ([T["fs11"][i]] if k in ("K29", "K30") else [])
    for r in srcs:
        for v in r.values():
            s = str(v)
            for m in re.finditer(r"(?:(\d{4})-)?(\d\d-\d\d)[ T](\d\d:\d\d)", s):
                t = pd.Timestamp(f"{m[1] or '2022'}-{m[2]} {m[3]}") + pd.Timedelta(hours=0 if "日本時間" in s else 9)
                out_t.add(f"{t.month}/{t.day} {t:%H:%M}")
            out_n += [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", s)]
    return out_n, out_t


def read(rows):
    bad = []
    for i, k, ans, s in rows:
        if k not in COL or k == "K44" or s.startswith("作れない"): continue
        key, col = COL[k]
        if i not in T[key]: bad.append((i, k, "表に行が無い")); continue
        truth = T[key][i][col]
        if ans != truth or not s.endswith("→" + truth): bad.append((i, k, f"最後の答えが表の {truth} と違う")); continue
        side = main[i]["向き"]; other = "売り" if side == "買い" else "買い"
        if other in s and "逆" not in s: bad.append((i, k, f"向きが表の {side} と違う")); continue
        body = re.sub(r"ほか\d+つ?", "", s)
        if k == "K01":                                                  # 文の「味方」「逆」を材料ごとに数え直す
            got = tuple(len(re.findall(r"(?:金利|中銀|通貨の強さ|リスク)" + w, s)) for w in ("味方", "逆"))
            m = re.search(r"味方(\d)・逆(\d)→", s); want = (int(T[key][i]["K01_味方の数"]), int(T[key][i]["K01_逆の数"]))
            if got != want or not m or (int(m[1]), int(m[2])) != want: bad.append((i, k, "味方・逆の数が表と違う"))
            continue
        if k in ("K29", "K30"):
            axes = [T["gb2"][i]["ax_fib_新"] == "○", T["fs11"][i]["K33_main"] == "○" and T["fs11"][i]["軸_型の近さ"] == "○", T["gb2"][i]["ax_flip_新"] == "○"]
            m = re.search(r"戻りの帯(○|×)・型(○|×)・役割の線(○|×)で(\d)/3", s)
            if m and ([x == "○" for x in m.groups()[:3]] != axes or int(m[4]) != sum(axes)): bad.append((i, k, "軸の○×か数が表と違う"))
            continue
        if k == "K25": body = re.sub(r"\d+本の線", "", body)
        nums, times = allowed(k, i, key); fixed = [float(x) for x in FIXED.get(k, "").split()]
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
    for k, f in (("K43", lambda s: re.sub(r"深さ[\d.]+", "深さ9.87", s)), ("K33", lambda s: s[:-1] + ("×" if s[-1] != "×" else "○")),
                 ("K45", lambda s: s.replace("買い", "＿").replace("売り", "買い").replace("＿", "売り"))):
        n = next(n for n, r in enumerate(rows) if r[1] == k and f(r[3]) != r[3] and "逆" not in r[3]); i, k_, a, s = rows[n]
        rows[n] = (i, k_, a, f(s)); pick.append((i, k_))
    hit = {(b[0], b[1]) for b in read(rows)} & set(pick)
    print("こわした 3 行", pick, "見つかった", len(hit)); sys.exit(0 if len(hit) == 3 else 1)
bad = read(rows)
print("照らした行", sum(r[1] in COL and r[1] != "K44" for r in rows), "違い", len(bad), "作れない", cant)
c = {}
for i, k, why in bad: c.setdefault(k, []).append((i, why))
for k, v in sorted(c.items()): print(" ", k, len(v), v[:3])
