"""実験。観測専用 / 売買未使用。手順IT2: K18(割れた線は比べない)と K45(トレンドに逆らう向きは平均線を味方にしない)の答え直し、K44 の理由の文。
勝ち負けは読まない・計算しない。入る時刻より後の足は使わない。python -B step_it2.py [出力先フォルダ] [--cut 20]
K18 の場面の線(足・born・窓・2点)は step_it_levels_blind の読み方で決め、今の答えと理由の数字が全部再現できる事を確かめてから使う。"""
import hashlib, gzip, pickle, re, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"
sys.path[:0] = [str(HERE / "code"), str(HERE.parent / "v7_items/code"), str(HERE.parent / "missing_items/code"), str(HERE.parent / "v7_reading/code")]
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/it2")
EPS = 1e-9
SOURCES = ("step_dw7_main", "step_fa2_cols", "step_fa_cols", "step_ck_items", "step_cx2_trirows5", "step_bl_tri", "step_do_k44", "step_do_k44b", "step_fi2_k44")


def src_path(n):
    return next(p for p in (TAB / f"{n}.csv.gz", TAB / f"{n}.csv") if p.exists())


def line_table():
    """K18 の場面の線。step_it_levels_blind.py をそのまま読み、線を控える行を足して全行で回す(元の出力は書き換えない)。"""
    f = WORK / "k18_blind.csv"
    if not f.exists():
        s = (HERE / "code/step_it_levels_blind.py").read_text()
        def sub(a, b):
            nonlocal s
            assert s.count(a) == 1, a; s = s.replace(a, b)
        sub("    _, cmp_ = all_lines(tf, upper, born, N, False)\n", "    _, cmp_ = all_lines(tf, upper, born, N, False)\n    K18L.append(dict(id=rid, tf=tf, upper=int(upper), born=born, N=N, a=a, b=b))\n")
        sub("def put(i, item, ans, why):", "K18L = []\ndef put(i, item, ans, why):")
        sub("main = main[~main.id.str.replace('_cf', '').isin(hold)]", "pass")
        sub("res.to_csv(T_ + 'step_it_levels_blind.csv.gz'", f"pd.DataFrame(K18L).to_csv('{f}', index=False)\nres.to_csv('{WORK}/levels.csv.gz'")
        p = WORK / "levels_k18.py"; p.write_text(s)
        subprocess.run([sys.executable, "-B", str(p)], cwd=HERE, check=True, stdout=subprocess.DEVNULL)
    import pandas as pd
    return pd.read_csv(f).set_index("id")


def m1_bid():
    import pandas as pd
    parts = []
    for y in (2022, 2023, 2024):
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidClose"])
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.index >= "2022-02-11") & (d.index < "2024-02-01")])
    return pd.concat(parts).sort_index()


def closes(m, mins):
    c = m.BidClose.groupby(m.index.floor(f"{mins}min")).last()
    import pandas as pd
    c.index = c.index + pd.Timedelta(minutes=mins)
    return c


def main():
    import numpy as np, pandas as pd
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else TAB
    cut = int(sys.argv[sys.argv.index("--cut") + 1]) if "--cut" in sys.argv else 0
    WORK.mkdir(parents=True, exist_ok=True)
    import step_ck_join3 as J
    import items as I                                   # v7_items: owner_lines(所有者の決まりで引ける線)
    import importlib.util, inspect
    sp = importlib.util.spec_from_file_location("mi", HERE.parent / "missing_items/code/items.py"); MI = importlib.util.module_from_spec(sp); sys.modules["mi"] = MI; sp.loader.exec_module(MI)
    import step_db_tri as DB3
    from v6h import line_of_side
    # 割れたの決まりが、線を引く側(line_of_side)と owner_lines で同じ式である事
    rule = "> y[a] + sl * ("
    assert all(rule in inspect.getsource(g) and ") + .001).any()" in inspect.getsource(g) for g in (line_of_side, I.owner_lines))

    got = J.build(TAB, False)[2]
    main_ = pd.read_csv(src_path("step_dw7_main"), comment="#", dtype=str, keep_default_na=False)
    L = line_table()
    m1, _c, d = DB3.A.load(); assert str(m1.t.max()) < "2024-02-01"
    rows = main_.to_dict("records")
    if cut: rows = [rows[k] for k in np.sort(np.random.RandomState(20).choice(len(rows), cut, replace=False))]

    m = m1_bid(); bars = {tf: closes(m, k) for tf, k in (("M5", 5), ("M15", 15))}
    rd = lambda n: pd.read_csv(src_path(n), comment="#", dtype=str, keep_default_na=False)
    foot = rd("step_fa2_cols").set_index("id")["K14_足"]
    # K44: 指標を止めて作り直した行(同じ時刻・同じ値段か)
    rec = {}
    def add(key, r, name): rec.setdefault(key, []).append((name, r))
    for name in ("step_do_k44", "step_do_k44b"):
        for r in rd(name).to_dict("records"):
            if r["kind"] in ("線", "線の残り"): add((r["id"], "e2"), r, name)
            elif r["kind"] == "三角今の形": add((r["id"], "c"), r, name)
            elif r["kind"] in ("三角446確かめ", "三角確かめ後"): add((r["id"] + "_cf", "c_cf"), r, name)
    for r in rd("step_fi2_k44").to_dict("records"): add((r["id"], r["形"]), r, "step_fi2_k44")

    res, miss44, mism = [], [], []
    for r in rows:
        i, form, sg = r["id"], r["形"], 1 if r["向き"] == "買い" else -1
        T = pd.Timestamp(r["入る時刻_utc"])
        o = dict(id=i, 形=form)
        # ---- K18
        old = got["K18"][i]; why = got.get("K18_理由", {}).get(i, ""); new = old; broken = ""
        if old in ("○", "×"):
            x = L.loc[i]; tf, up, born, N = x.tf, bool(x.upper), int(x.born), int(x.N); a, b = int(x.a), int(x.b)
            assert np.datetime64(d.end[tf][born - 1], "ns") <= np.datetime64(T, "ns"), ("後の足", i)
            s, lines = I.owner_lines(d, tf, up, born, N)
            mine = [q for q in lines if (q["a"], q["b"]) == (a, b)]
            if len(mine) != 1 or mine[0]["cross"] or mine[0]["dead"]: mism.append((i, "場面の線が候補に無いか割れている")); continue
            steep = abs(mine[0]["slope"]); top_all = max(abs(q["slope"]) for q in lines); outer = a == s
            # 今の決まり(割れた線も比べる)で今の答えと理由の数字が出る事
            if ("○" if steep >= top_all - EPS or outer else "×") != old: mism.append((i, "今の答えが再現できない"))
            g = re.search(r"同じ(\d+)本の窓で引ける線は(\d+)本.*場面 ([\d.]+)pips/本、一番急な候補 ([\d.]+)", why)
            if g and (g.group(1), g.group(2), g.group(3), g.group(4)) != (str(N), str(len(lines)), f"{steep * 100:.2f}", f"{top_all * 100:.2f}"): mism.append((i, "今の理由の数字が再現できない"))
            oth = [q for q in lines if (q["a"], q["b"]) != (a, b)]
            live = [q for q in oth if not (q["cross"] or q["dead"])]; broken = len(oth) - len(live)
            top = max((abs(q["slope"]) for q in live), default=None); steepest = top is None or steep >= top - EPS
            new = "○" if steepest or outer else "×"
            peak = "山" if up else "谷"; tail = f"。割れた{broken}本は線にしないので比べない" if broken else ""
            picked = "(線を引く時に、割れていない中で一番急な線をもう選んでいる)"
            if top is None: why = f"同じ{N}本で、まだ割れていないほかの線は無い → ○{picked}{tail}"
            elif steepest: why = f"同じ{N}本で引けて割れていないほかの線は{len(live)}本。場面の線({steep * 100:.2f}pips/本)より急な線は無い → ○{picked}{tail}"
            elif outer: why = f"一番外の{peak}から始まる線 → ○{tail}"
            else: why = f"一番急でも一番外からでもない(場面 {steep * 100:.2f}pips/本、割れていない一番急な線 {top * 100:.2f}) → ×{tail}"
        o.update(K18_新=new, K18_前=old, K18_理由=why, K18_割れた線の本数=broken)  # K18
        # ---- K45
        tf = foot[i]; c = bars[tf]; c = c[c.index <= T].iloc[-1000:]
        x = pd.DataFrame(dict(o=c, h=c, l=c, c=c))          # k45 が使うのは終値だけ
        k = MI.k45(x, sg) if len(x) >= 140 else None; ms = MI.market_state(x); st = ms["state"]
        conv = lambda v: "まだ" if st == "スクイーズ" else {"yes": "○", "no": "×", "unknown": "分からない"}[v]
        was = "分からない" if k is None else conv(k["value"])
        if was != got["K45"][i]: mism.append((i, f"K45 の今の答えが再現できない {was} {got['K45'][i]}"))
        ans = was
        head = f"{dict(M5='5分足', M15='15分足')[tf]}。"; side = "買い" if sg > 0 else "売り"
        if st == "不明" and len(x) < 140: text = head + "足が140本に足りない → 分からない"
        elif st == "スクイーズ": text = head + "ボリンジャーの幅が直近120本の中で狭い(下から20%以内)。狭い間は待つ → まだ"
        elif st == "不明": text = head + "平均線はそろわず、レンジとも言えない(相場の状態が決まらない) → 分からない"
        elif st == "レンジ":
            n = k["n"]; rsi = float(MI.indicators(x)["rsi"].iat[-1])
            if rsi >= 70 or rsi <= 30: text = head + f"レンジ。RSI {rsi:.1f} を逆張りで読むと{side}に{'味方' if ans == '○' else '逆'} → {ans}"
            else: text = head + f"レンジ。RSI は中間なので MACD がシグナルの{side}の側にあるかで読むと{'ある' if ans == '○' else 'ない'} → {ans}"
        else:
            trend = 1 if ms["平均線の並び"] == "上向きにそろう" else -1
            votes = sum(k["n"]["MACDの3点"].values()); ma = bool(k["n"]["平均線が向き"]); word = "上向き" if trend > 0 else "下向き"
            if trend != sg:
                ans = "分からない" if votes >= 2 else "×"
                text = head + f"平均線は{word}のトレンドで、{side}はその逆。平均線は味方に数えない。MACD は3点のうち{votes}点が味方 → {ans}"
            else:
                text = head + f"{word}のトレンドに{side}。終値と20本平均の傾きは{'味方' if ma else '味方でない'}、MACD は3点のうち{votes}点が味方"
                if ma and votes >= 2 and ans == "分からない": text += "。ただし値段は逆側のボリンジャーに沿って動いている"
                text += f" → {ans}"
        o.update(K45_新=ans, K45_前=got["K45"][i], K45_理由=text)
        # ---- K44
        ok = []
        for name, q in rec.get((i, form), []):
            side_ok = {"上": "買い", "下": "売り"}.get(q["向き"], q["向き"]) == r["向き"]
            if q["入る時刻_utc"][:16] == r["入る時刻_utc"][:16] and q["入る値段"] and abs(float(q["入る値段"]) - float(r["入る値段"])) < 1e-6 and side_ok: ok.append(name)
        old44 = got["K44"][i]; text = got.get("K44_理由", {}).get(i, "")
        if ok and old44 == "○":
            part = {"e2": "線の点から先", "c": "三角の線の点から先", "c_cf": "三角の線の点から先(確かめの後に入る足まで)"}[form]
            text = f"平均線・RSI・MACD・ボリンジャーを呼ぶと止まる形で、{part}を作り直しても、同じ時刻・同じ値段で{side}。指標で入っていない → ○"
        else: miss44.append((i, form, old44))
        o.update(K44_前=old44, K44_理由=text)
        res.append(o)
    R = pd.DataFrame(res)
    marks = " ".join(f"{n}={hashlib.sha256(src_path(n).read_bytes()).hexdigest()[:12]}" for n in SOURCES)
    head = f"# 実験。観測専用 / 売買未使用。手順IT2。K18・K45 の答え直しと K44 の理由。勝ち負けは無い。作り方 code/step_it2.py。元の表(sha256 の頭12字): {marks}\n"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "step_it2_cols.csv.gz").write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    grp = main_.set_index("id")["組_合わせ"]
    for k in ("K18", "K45"):
        ch = R[R[f"{k}_新"] != R[f"{k}_前"]]
        print(k, "替わった", len(ch), ch.assign(g=grp[ch.id].values).groupby(["g", f"{k}_前", f"{k}_新"]).size().to_dict(), "新", R[f"{k}_新"].value_counts().to_dict())
    print("行", len(R), "K44 記録なし", len(miss44), miss44[:8], "再現の違い", len(mism), mism[:8])
    print("割れた線があった行", int((pd.to_numeric(R.K18_割れた線の本数) > 0).sum()), "ほかに線が無い行", int(R.K18_理由.str.contains("ほかの線は無い").sum()))


if __name__ == "__main__":
    main()
