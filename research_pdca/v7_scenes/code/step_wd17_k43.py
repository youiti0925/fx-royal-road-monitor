"""実験。観測専用 / 売買未使用。手順WD17:理由の言葉の表 v8。v7 から K43(決め 87 の測り方の文。全部の行)と、それに引かれる K50 だけを替える。v7 は書き替えない。勝ち負けは読まない。
python3 -B code/step_wd17_k43.py part 秒   … 一番先・戻りの時刻と値段を step_fr8_cols と同じ関数で出す(途中から続き。scratch に置く)
python3 -B code/step_wd17_k43.py got      … つなぎの答えと直す前の理由を scratch に控える(table の前に毎回)
python3 -B code/step_wd17_k43.py table    … 値の表 tables/step_wd17_k43.csv.gz と、言葉の表 v8・その sha を書く
python3 -B code/step_wd17_k43.py check [--break] … 文の数字を読み戻して step_fr8_cols と照らす・K43 と K50 のほかは v7 と同じか
python3 -B code/step_wd17_k43.py truth    … 12 行の時刻と値段を 5 分足から別の書き方で出して文と照らす"""
import collections, gzip, hashlib, importlib.util, pickle, re, sys, time, types
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"
W17 = Path("/tmp/claude-0/s/297670254253/scratchpad/bi_wd17"); W17.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(H / "code"))
import pandas as pd


def L(n):
    s = importlib.util.spec_from_file_location(n, H / "code" / f"{n}.py"); m = importlib.util.module_from_spec(s); sys.modules.setdefault(n, m); s.loader.exec_module(m); return m


rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)
OLD, NEW, VAL = "step_wd_words_v7", "step_wd_words_v8", "step_wd17_k43"
SHA = TAB / f"{NEW}_sha.csv"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
OK, NG, WAIT = "○", "×", "まだ"


def jst(s):
    t = pd.Timestamp(s.replace("T", " ")) + pd.Timedelta(hours=9); return f"{t.month}/{t.day} {t:%H:%M}"


def sentence(r, v):
    """r = step_fr8_cols の 1 行、v = 値の表の 1 行(戻りが無ければ None)。時刻は日本時間。値段は書かない(時刻で足が分かる)。80 字まで。"""
    a = r["K43"]
    if int(r["K43_回数"]) == 0:
        why = r["K43_理由"]
        head = "抜けを確かめる足がまだ無い" if why.startswith("確かめの足(") else "確かめた後、帯からまだ離れていない" if "離れていない" in why else "確かめた後、線の帯へまだ戻っていない"
        assert a == WAIT, (r["id"], a); return f"{head}。戻りはまだ無い(0回)。決まり1〜2回・0.3〜1.0本分→{a}"
    k, d = int(r["K43_回数"]), float(r["K43_深さ"]); deep = "浅すぎ" if d < 0.3 - 1e-9 else "深すぎ" if d > 1.0 + 1e-9 else ""
    assert (a == OK) == (not deep and k <= 2), (r["id"], a, deep, k)
    t1, t2 = jst(v["一番先の時刻_utc"]), jst(v["戻りの時刻_utc"])
    if t1.split()[0] == t2.split()[0]: t2 = t2.split()[1]
    depth = f"。{deep}(決まり0.3〜1.0)" if deep else "(決まり0.3〜1.0)"
    times = f"戻り{k}回で多すぎ(決まり1〜2)" if k > 2 else f"戻り{k}回" if deep else f"戻り{k}回(決まり1〜2)"
    out = f"抜けた後の先 {t1} から戻り {t2} まで{v['pips']}pips={r['K43_深さ']}本分{depth}。{times}(日本時間)→{a}"
    if len(out) <= 80: return out
    out = f"抜け後の先{t1}から戻り{t2}まで{v['pips']}pips={r['K43_深さ']}本分{depth}。{times}(日本時間)→{a}"          # 80 字を超える行は詰める
    if len(out) <= 80: return out
    both = "・".join(x for x in ([f"{deep}(決まり0.3〜1.0)"] if deep else []) + ([f"戻り{k}回で多すぎ"] if k > 2 else [f"戻り{k}回"]))
    out = f"抜け後の先{t1}から戻り{t2}まで{v['pips']}pips={r['K43_深さ']}本分。{both}(日本時間)→{a}"
    if len(out) <= 80: return out
    out = out.replace("(決まり0.3〜1.0)", "(上限1.0)" if d > 1.0 else "(下限0.3)" if deep else "(決まり0.3〜1.0)")
    assert len(out) <= 80, (r["id"], len(out), out)
    return out


def form(s):
    if "(0回)" in s: return "0回"
    deep = "深すぎ" if "深すぎ" in s else "浅すぎ" if "浅すぎ" in s else ""
    return ("回数超えで" + deep if deep else "回数超え") if "多すぎ" in s else deep or "範囲内"


def part(sec):
    S = L("step_fr8_cols"); p = W17 / "part.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    X = rd("step_fr8_cols").set_index("id"); todo = [i for i in X.index if int(X.at[i, "K43_回数"]) and i not in done]
    if todo:
        E = S.F7.env(); t = time.time()
        for i in todo:
            if time.time() - t > float(sec): break
            m = S.measure(E, S.F7.core(E, i), "main"); assert str(m["depth"]) == X.at[i, "K43_深さ"], (i, m["depth"])
            done[i] = dict(id=i, 一番先の時刻_utc=S.F.stamp(E, m["peak"]), 一番先の値段=f"{m['peak_px']:.3f}", 戻りの時刻_utc=S.F.stamp(E, m["deep"]), 戻りの値段=f"{m['deep_px']:.3f}",
                           pips=f"{abs(m['peak_px'] - m['deep_px']) * 100:.1f}", 本分=str(m["depth"]), 回数=X.at[i, "K43_回数"])
        p.write_bytes(pickle.dumps(done))
    print("済", len(done), "/", int((X.K43_回数 != "0").sum()))


def joined():
    """つなぎの答えと、言葉に直す前の理由(言葉の表は通さない)。"""
    J = L("step_ck_join3"); orig = J.module
    J.module = lambda tab, name: types.SimpleNamespace(plain=lambda g, t: ({}, [])) if name == "step_ck_plainwhy" else orig(tab, name)
    return J.build(TAB)[2]


def got_():
    (W17 / "got.pkl").write_bytes(pickle.dumps(joined())); print("つなぎの答えを控えた")


def write(p, head, df):
    p.write_bytes(gzip.compress((head + df.to_csv(index=False)).encode(), mtime=0))


def table():
    done = pickle.loads((W17 / "part.pkl").read_bytes()); X = rd("step_fr8_cols").set_index("id", drop=False)
    assert set(done) == set(X.index[X.K43_回数 != "0"])
    V = pd.DataFrame([done[i] for i in X.index if i in done])
    write(TAB / f"{VAL}.csv.gz", "# 実験。観測専用。勝ち負けは無い。K43 の理由の文の値(一番先・戻り。時刻は UTC の足の終わり、値段は Bid)。作り方 code/step_wd17_k43.py\n", V)
    W = L("step_wd_words"); got = pickle.loads((W17 / "got.pkl").read_bytes()); old = rd(OLD); out = old.copy(); new = {}
    assert all(got["K43"][i] == X.at[i, "K43"] for i in X.index)
    q4 = rd(W.SWAP.K45T if hasattr(W, "SWAP") else L("step_ck_swap").K45T).set_index("id")["問4_新"]      # step_wd6_new の k50 と同じ言い添え
    for i in X.index: new[i, "K43"] = (got["K43"][i], sentence(X.loc[i], done.get(i)))
    for i in X.index:
        c = types.SimpleNamespace(a=lambda k, i=i: got[k][i], why=lambda k, i=i: got.get(k + "_理由", {}).get(i, ""), miss=lambda *a: None)
        s, again = W.F["K50"](c)
        if i in q4.index: s = s.replace("(指標の問は記録だけ)", f"(指標の問4は{q4[i]}で記録だけ)")
        s = W.jst_mark(W.plain(re.sub(r"\s+", " ", s).strip()))
        assert again is None or again == got["K50"][i], (i, again, got["K50"][i])
        new[i, "K50"] = (got["K50"][i], s)
    for n, (i, k) in enumerate(zip(old["id"], old["項目"])):
        if k in ("K43", "K50"): out.at[n, "答え"], out.at[n, "理由_言葉"] = new[i, k]
    head = "# 実験。観測専用 / 売買未使用。手順WD17。v7 から K43(決め 87)と K50 だけを替えた。勝ち負けは無い。作り方 code/step_wd17_k43.py\n"
    write(TAB / f"{NEW}.csv.gz", head, out)
    seen = {}
    for line in (TAB / f"{OLD}_sha.csv").read_text().splitlines()[1:]:
        f, h = line.split(",")
        if sha(H / f) != h: assert f in ("code/step_ck_join3.py", "code/step_ck_swap.py"), f          # この 2 つは K43 の出どころを替えた分
        seen[f] = sha(H / f)
    for f in (f"tables/{OLD}.csv.gz", "tables/step_fr8_cols.csv.gz", f"tables/{VAL}.csv.gz", "code/step_fr8_cols.py", "code/step_wd17_k43.py"): seen[f] = sha(H / f)
    SHA.write_text("file,sha256\n" + "".join(f"{f},{h}\n" for f, h in sorted(seen.items())))
    ch = (out.理由_言葉 != old.理由_言葉) | (out.答え != old.答え)
    print("行", len(out), "替わった行", out[ch].項目.value_counts().to_dict(), "答えが替わった", out[out.答え != old.答え].項目.value_counts().to_dict())
    for k in ("K43", "K50"): q = out[out.項目 == k]; print(k, "長さ 平均", round(q.理由_言葉.str.len().mean()), "最大", q.理由_言葉.str.len().max())
    print("形", dict(collections.Counter(form(s) for s in out[out.項目 == "K43"].理由_言葉)))


def check_sha():
    old = [x.split(",") for x in SHA.read_text().splitlines()[1:]]
    ng = [n for n, h in old if not (H / n).exists() or sha(H / n) != h]
    if ng: sys.exit("止める: v8 を作った後に変わった表・プログラムがある " + " ".join(ng))
    print("sha 一致", len(old), "個")


def check(flag=""):
    X = rd("step_fr8_cols").set_index("id"); V = rd(VAL).set_index("id"); o, w = rd(OLD), rd(NEW)
    assert (o[["id", "項目"]].values == w[["id", "項目"]].values).all()
    oth = ~w.項目.isin(["K43", "K50"]); print("K43・K50 のほか", int(oth.sum()), "行 v7 と違う", int(((o.答え != w.答え) | (o.理由_言葉 != w.理由_言葉))[oth].sum()))
    rows = [list(r) for r in w[w.項目 == "K43"][["id", "答え", "理由_言葉"]].values]
    if flag == "--break":
        n = [j for j, r in enumerate(rows) if "本分" in r[2] and "pips=" in r[2]][:3]
        rows[n[0]][2] = re.sub(r"=[\d.]+本分", "=9.87本分", rows[n[0]][2]); rows[n[1]][2] = re.sub(r"戻り\d+回", "戻り9回", rows[n[1]][2]); rows[n[2]][1] = "まだ"
    bad = []
    for i, ans, s in rows:
        d = re.search(r"=([\d.]+)本分", s); k = re.search(r"戻り(\d+)回", s); got = (d[1] if d else "", k[1] if k else "0" if "(0回)" in s else "?", s.rsplit("→", 1)[1])
        want = (X.at[i, "K43_深さ"], X.at[i, "K43_回数"], X.at[i, "K43"])
        if got != want or ans != X.at[i, "K43"]: bad.append((i, got, want)); continue
        if d:
            q = re.search(r"先 ?(\d+/\d+ \d\d:\d\d) ?から戻り ?((?:\d+/\d+ )?\d\d:\d\d) ?まで([\d.]+)pips", s)
            a, z = jst(V.at[i, "一番先の時刻_utc"]), jst(V.at[i, "戻りの時刻_utc"]); z = z.split()[1] if a.split()[0] == z.split()[0] else z
            if not q or q.groups() != (a, z, V.at[i, "pips"]) or abs(float(q[3]) - abs(float(V.at[i, "一番先の値段"]) - float(V.at[i, "戻りの値段"])) * 100) > 0.11: bad.append((i, "時刻・pips", s))
    print("K43", len(rows), "行 読み戻しの違い", len(bad), bad[:3], "| 最大の字数", max(len(r[2]) for r in rows), "K50", int(w[w.項目 == "K50"].理由_言葉.str.len().max()))


def truth():
    """5 分足(1 分足の Bid から自分で束ねる)と、文の中の時刻・値段を照らす。最後に見る 20 は使わない。"""
    parts = []
    for y in (2022, 2023, 2024):          # step_it2.m1_bid と同じ範囲(2024-02-01 より後は捨てる)。4 本の値を読む
        d = pd.read_csv(H.parents[1] / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); parts.append(d[(d.index >= "2022-02-11") & (d.index < "2024-02-01")])
    m1 = pd.concat(parts).sort_index().rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c")); assert str(m1.index.max()) < "2024-02-01"
    b = m1.resample("5min", label="right", closed="left").agg(dict(o="first", h="max", l="min", c="last")).dropna()
    X = rd("step_fr8_cols").set_index("id"); w = rd(NEW).set_index(["id", "項目"]); M = rd("step_dw7_main").set_index("id")
    ex = set(re.findall(r"(?:BL|R|X)\d{4}", next(l for l in (H / "FINAL32.md").read_text().splitlines() if "最後の 20(直し" in l)))
    ex |= set(re.findall(r"(?:BL|R|X)\d{4}", next(l for l in (H / "FINAL20B.md").read_text().splitlines() if l.startswith("- 20 場面"))))
    order = sorted((i for i in X.index if i not in ex and X.at[i, "K43_回数"] != "0" and M.at[i, "組_合わせ"] == "主"), key=lambda i: hashlib.sha256(("wd17|" + i).encode()).hexdigest())
    fm = lambda i: "回数超え" if form(w.at[(i, "K43"), "理由_言葉"]).startswith("回数超え") else form(w.at[(i, "K43"), "理由_言葉"])
    pick = []
    for side in ("買い", "売り"):
        got = []
        for f in ("浅すぎ", "回数超え", "深すぎ", "範囲内", "回数超え", "深すぎ", "範囲内", "深すぎ", "範囲内"):          # 浅すぎは全体で 2 行。その向きに無ければ次の形で 6 行にする
            i = next((i for i in order if M.at[i, "向き"] == side and fm(i) == f and i not in got), None)
            if i and len(got) < 6: got.append(i)
        pick += got
    bad = []
    for side in ("買い", "売り"):          # 戻り 0 回の形(時刻と値段が無い)は 1 行ずつ別に見る
        i = next(i for i in sorted(X.index, key=lambda i: hashlib.sha256(("wd17|" + i).encode()).hexdigest()) if i not in ex and X.at[i, "K43_回数"] == "0" and M.at[i, "向き"] == side and M.at[i, "組_合わせ"] == "主")
        s = w.at[(i, "K43"), "理由_言葉"]; ok = "(0回)" in s and s.endswith("→まだ") and not X.at[i, "戻りの始まり"]
        print(" ", i, side, "戻り0回", "合う" if ok else "違う"); bad += [] if ok else [i]
    for i in pick:
        sg = 1 if M.at[i, "向き"] == "買い" else -1; s = w.at[(i, "K43"), "理由_言葉"]
        entry = pd.Timestamp(M.at[i, "入る時刻_utc"].replace("T", " "))
        q_ = re.search(r"先 ?(\d+/\d+) (\d\d:\d\d) ?から戻り ?(?:(\d+/\d+) )?(\d\d:\d\d) ?まで([\d.]+)pips", s)
        t1, t2, pips = f"{q_[1]} {q_[2]}", f"{q_[3] or q_[1]} {q_[4]}", float(q_[5])

        def at(t):
            mo, d, h, mi = map(int, re.match(r"(\d+)/(\d+) (\d+):(\d+)", t).groups())
            u = min((pd.Timestamp(year=y, month=mo, day=d, hour=h, minute=mi) - pd.Timedelta(hours=9) for y in (entry.year - 1, entry.year, entry.year + 1)), key=lambda z: abs(z - entry))
            return u
        u1, u2 = at(t1), at(t2)
        start = pd.Timestamp(rd("step_fr8_cols").set_index("id").at[i, "戻りの始まり"].replace("T", " "))
        brk = pd.Timestamp(X.at[i, "抜けの始まり"].replace("T", " "))
        q = b[(b.index >= brk) & (b.index < start)]; far = q.h.max() if sg > 0 else -q.l.min()
        after = b[(b.index >= start - pd.Timedelta(minutes=5)) & (b.index <= entry)]
        stop = len(after) - 1
        for j in range(1, len(after)):
            if sg * after.c.iat[j] > sg * (after.h.iat[j - 1] if sg > 0 else after.l.iat[j - 1]) + 1e-9: stop = j; break
        qq = after.iloc[1:stop + 1]; near = qq.l.min() if sg > 0 else -qq.h.max()
        far_t = (q.h.idxmax() if sg > 0 else q.l.idxmin()); near_t = (qq.l.idxmin() if sg > 0 else qq.h.idxmax())          # 同じ値段が 2 本あれば先の足
        mine = abs(far - near) * 100
        ok = u1 == far_t and u2 == near_t and abs(mine - pips) < 0.051 and u1 <= entry and u2 <= entry
        print(" ", i, M.at[i, "向き"], fm(i), len(s), t1, t2, pips, "合う" if ok else f"違う {far_t} {near_t} {mine:.1f}")
        if not ok: bad.append(i)
    print("時刻と値段", len(pick), "行 + 戻り0回 2 行。違い", len(bad))


if __name__ == "__main__":
    a = sys.argv[1:]; {"part": part, "got": got_, "table": table, "check": check, "sha": check_sha, "truth": truth}[a[0]](*a[1:])
