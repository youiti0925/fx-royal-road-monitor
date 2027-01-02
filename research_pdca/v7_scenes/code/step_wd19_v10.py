"""実験。観測専用 / 売買未使用。手順WD19: 理由の言葉の表 v10 = v9 のうち K31 K27 K57 K09 K40 K25 K47 K50(決め 92〜97 で替わる項目)の行だけを、
step_ck_join4 のつなぎ(step_ck_swap4 の新しい表)から作り直した物。文の部品は step_wd_words・step_wd6_new のまま(名前の所だけ join4・swap4 に読み替える)。
K25 は「2 本の線を入る向きへ抜けた」の後に同じ足の「収束の形なし」が続く文の後半を「抜けた 2 本のほかに、収束の形は無い」にし、3 つの材料の答えと矛盾しないかを全行照らす(step_wd6_new は書き換えない)。
K54・K41 の材料の表は作り直さない。v9 は書き替えない。勝ち負けは読まない。
python3 -B code/step_wd19_v10.py            作って tables/step_wd_words_v10.csv.gz に書く(新しい表が足りないと止まる。稽古の写しだけは今の表で通る)
python3 -B code/step_wd19_v10.py --check-k25 表の道   その言葉の表の K25 を今の材料と照らすだけ"""
import collections, gzip, importlib.util, re, sys, types
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
sys.path.insert(0, str(H / "code"))
import pandas as pd

ITEMS = ("K31", "K27", "K57", "K09", "K40", "K25", "K47", "K50", "K29", "K30", "K36", "K39", "K08", "K41", "K49")
OK, NG, WAIT = "○", "×", "まだ"
TFS = ("5分足", "15分足", "1時間足", "4時間足")


def load(name, file):
    """部品を読み込む。つなぎと表の名前の所だけ join4・swap4 にする(元のファイルは書き替えない)。"""
    p = H / "code" / file; src = p.read_text(encoding="utf-8").replace('"code/step_ck_join3.py"', '"code/step_ck_join4.py"').replace('"step_ck_swap.py"', '"step_ck_swap4.py"')
    m = types.ModuleType(name); m.__file__ = str(p); sys.modules[name] = m; exec(compile(src, str(p), "exec"), m.__dict__); return m


MORE = "抜けた2本のほかに、収束の形は無い"


def now_shape(s):
    """「その足の 2 本の線を入る向きへ抜けた」(○ の根拠)の後に同じ足の「収束の形なし」が続く文: 後半を「抜けた 2 本のほかに」にする。足が違う文はそのまま。"""
    for tf in TFS:
        s = re.sub(rf"((?:。){tf}の2本の線を入る向きへ[^。]*抜けた。){tf}に収束の形なし", rf"\g<1>{MORE}", s)
    return s


def not_conv(why):
    """決め 96: 収束する形でない 2 本(旗)の行の文。step_wd6_new の型に無い書き方なので、ここで作る。当てはまらなければ None。"""
    m = re.fullmatch(r"抜け\(2本の線 (M5|M15|H1)足\)=対象外: 2 本の線の間にいるが、収束する形ではない\((.+?)\)ので見ない\(決め96\) / 収束の線=○\(足=(M5|M15|H1)、形=(.+?)、状態=収束なし\)", why)
    if not m: return None
    tf = {"M5": "5分足", "M15": "15分足", "H1": "1時間足"}
    return f"収束の中は入らず抜けた方へ入る決まり。{tf[m[1]]}の2本の線は収束する形でないので見ない。{tf[m[3]]}の{m[4]}はすぼまる型でないので数えない→○"


def said(clause):
    """文の一節が言っている答え。言い切れない一節は None。"""
    if "収束する形でないので見ない" in clause: return "対象外"
    if "収束の形なし" in clause or "収束の形は無い" in clause or "数えない" in clause: return OK
    if "逆の線を" in clause or "逆へ抜けた" in clause: return NG
    if "入る向きへ" in clause or "抜けは確かめ済み" in clause: return OK
    if "確かめ前" in clause: return WAIT
    if "間にいる" in clause or "まだ線の間" in clause or "まだ抜けず" in clause: return NG
    if "線の外にいるだけ" in clause: return None
    return None


def check_k25(rows):
    """rows = [(id, 答え, 文, K25_理由)]。-> (違いの一覧, 言い切れず照らせない一節の数)。材料の =○×まだ と文の一節を順に照らし、全体の答えも照らす。"""
    bad, unsure = [], 0
    for i, a, s, why in rows:
        parts = why.split(" / "); want = [m[1] for p in parts if (m := re.search(r"=(○|×|まだ|対象外)", p))]
        body = s.split("決まり。", 1)[-1].rsplit("→", 1)[0].replace("(日本時間)", ""); cl = [c for c in body.split("。") if c]
        if len(want) != len(parts) or len(cl) != len(want): bad.append((i, "材料の数と文の数が違う", len(want), len(cl))); continue
        for w, c in zip(want, cl):
            g = said(c)
            if g is None: unsure += 1
            elif g != w: bad.append((i, "一節と材料の答えが違う", c, w))
        total = NG if NG in want else WAIT if WAIT in want else OK
        if total != a or not s.endswith("→" + a): bad.append((i, "全体の答えが違う", total, a))
        for tf in TFS:
            if re.search(rf"{tf}の2本の線を入る向きへ[^。]*抜けた。{tf}に収束の形なし", body): bad.append((i, "抜けた線と形なしが並んだまま", tf))
    return bad, unsure


def build():
    W, N = load("wd19_words", "step_wd_words.py"), load("wd19_new", "step_wd6_new.py")
    got, bad = W.load([]); assert not bad, ("つなぎが止まる", bad[:5])
    newT = N.load(TAB, W.PLAN, got); N.register(W.F, W)
    X = dict({k: W.rd(n) for k, n in W.SRC.items()}, v={})
    for key, (item, col) in W.FROM_PLAN.items():
        names = {p[col] for p in W.PLAN if p["項目"] == item and p["種類"] == "答え"}; assert len(names) == 1, (item, names)
        X[key] = W.rd(names.pop())
    X["new"] = newT
    X["k54add"] = {r["id"]: r for r in pd.read_csv(TAB / "step_wd3_k54add.csv", comment="#", dtype=str, keep_default_na=False).to_dict("records")}
    for r in pd.read_csv(TAB / "step_wd2_values.csv.gz", comment="#", dtype=str, keep_default_na=False).itertuples():
        X["v"].setdefault((r.id, r.項目), {})[r.値の名前] = r.値
    for key, fn in (("k54mark", "step_wd4_k54mark.csv"), ("k54close", "step_wd11_mark.csv")):
        X[key] = {r["id"]: r for r in pd.read_csv(TAB / fn, comment="#", dtype=str, keep_default_na=False).to_dict("records")}
    sp = importlib.util.spec_from_file_location("wd_fs9", H / "code/step_fs9_read.py"); sp.loader.exec_module(importlib.util.module_from_spec(sp))
    rows, off, cant = {}, collections.defaultdict(list), collections.Counter()
    sl, W18 = {}, None
    if (TAB / "step_sl_k23b.csv.gz").exists():               # K36 が替わって K23 を作り直した時は K23 の文も(斜めの線の行は step_wd18_v9.slope)
        sp = importlib.util.spec_from_file_location("wd19_w18", H / "code/step_wd18_v9.py"); W18 = importlib.util.module_from_spec(sp); sp.loader.exec_module(W18)
        sl = {r["id"]: r for r in pd.read_csv(TAB / "step_sl_k23b.csv.gz", comment="#", dtype=str, keep_default_na=False).to_dict("records")}
    for i in got["K01"]:
        if got.get("K08_理由", {}).get(i): got["K08_理由"][i] = re.sub(r"(週|日足|4時間足|1時間足)=", r"\1", got["K08_理由"][i])   # 決め99 の表の書き方を言葉の部品の型に
        c = W.C(i, got, X)
        for k in ITEMS:
            if not got.get(k, {}).get(i): continue
            t = not_conv(newT["K25"][i]["K25_理由"]) if k == "K25" else None
            s, again = (t, got[k][i]) if t else W.F[k](c)
            s = W.plain(re.sub(r"\s+", " ", s).strip())
            if k == "K25": s = now_shape(s)
            s = W.jst_mark(s)
            if len(s) > W.LIMIT and "。" in s: s = s.split("。", 1)[1]
            rows[i, k] = (got[k][i], s)
            if again is None: cant[k] += 1
            elif again != got[k][i]: off[k].append(i)
    if sl:                                                   # K23 は WD18 と同じ: 事実の列が前の作り(step_sl_k23)と違う行だけ、WD18 の部品で文を作る
        old = {r["id"]: r for r in pd.read_csv(TAB / "step_sl_k23.csv.gz", comment="#", dtype=str, keep_default_na=False).to_dict("records")}
        for i, n in sl.items():
            if all(old[i][x] == n[x] for x in W18.FACT): continue
            t = W18.slope(n) if n["形"] == "e2" and n["場面の線の種類"] == "斜め" else W18.k23(n)
            assert t and got["K23"][i] == n["K23"], ("K23 の文が作れないか答えが違う", i, n["K23"], got["K23"].get(i))
            rows[i, "K23"] = (n["K23"], t)
    return W, got, newT, rows, off, cant


def main():
    v9 = pd.read_csv(TAB / "step_wd_words_v9.csv.gz", comment="#", dtype=str, keep_default_na=False)
    W, got, newT, rows, off, cant = build()
    why = {i: r["K25_理由"] for i, r in newT["K25"].items()}
    bad, unsure = check_k25([(i, a, s, why[i]) for (i, k), (a, s) in rows.items() if k == "K25"])
    long_ = [(i, k) for (i, k), (_a, s) in rows.items() if len(s) > W.LIMIT]
    print("K25 の照らし: 違い", len(bad), bad[:4], "/ 言い切れない一節", unsure, "| 作り直した答えが表と違う", {k: len(v) for k, v in off.items()}, "| 作れない", dict(cant), "| 80字超", len(long_))
    out = v9.copy(); pos = {(i, k): p for p, (i, k) in enumerate(zip(v9["id"], v9["項目"]))}; n = collections.Counter(); add = []
    for (i, k), (a, s) in rows.items():
        if (i, k) in pos:
            p = pos[i, k]
            if (out.at[p, "答え"], out.at[p, "理由_言葉"]) != (a, s): out.at[p, "答え"], out.at[p, "理由_言葉"] = a, s; n[k] += 1
        else: add.append(dict(id=i, 項目=k, 答え=a, 理由_言葉=s)); n[k] += 1
    out = pd.concat([out, pd.DataFrame(add)], ignore_index=True) if add else out
    TIE = load("wd19_tie", "step_ck_tie.py"); at = {(i, k): p for p, (i, k) in enumerate(zip(out["id"], out["項目"]))}
    for (i, k), (a, v) in TIE.read(TAB).items():
        p = at[i, k]; assert out.at[p, "答え"] == a, ("答えが違う", i, k)
        t = TIE.sentence(k, v, out.at[p, "理由_言葉"]); assert len(t) <= W.LIMIT, (i, k, len(t))
        if t != out.at[p, "理由_言葉"]: out.at[p, "理由_言葉"] = t; n[k] += 1
    head = "# 実験。観測専用 / 売買未使用。手順WD19(v10)。v9 の K31・K27・K57・K09・K40・K25・K47・K50 の行を決め 92〜97 の表から作り直した。勝ち負けは無い。作り方 code/step_wd19_v10.py\n"
    (TAB / "step_wd_words_v10.csv.gz").write_bytes(gzip.compress((head + out.to_csv(index=False)).encode(), mtime=0))
    k = [(i, s) for (i, k), (_a, s) in rows.items() if k == "K25" and MORE in s]
    print("K25 の後半を替えた行", len(k), "組ごと", dict(collections.Counter(pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id").loc[[i for i, _ in k], "組_合わせ"])))
    print("v9 と違う行", dict(n), "足した行", len(add), "行数", len(out))
    sys.exit(1 if bad or long_ else 0)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check-k25"]:
        v = pd.read_csv(sys.argv[2], comment="#", dtype=str, keep_default_na=False); v = v[v.項目 == "K25"]
        W = load("wd19_words", "step_wd_words.py"); got, _b = W.load([]); N = load("wd19_new", "step_wd6_new.py"); T = N.load(TAB, W.PLAN, got)
        bad, unsure = check_k25([(i, a, s, T["K25"][i]["K25_理由"]) for i, a, s in zip(v.id, v.答え, v.理由_言葉)])
        print("K25 の照らし: 違い", len(bad), collections.Counter(b[1] for b in bad), bad[:3], "/ 言い切れない一節", unsure)
    else: main()
