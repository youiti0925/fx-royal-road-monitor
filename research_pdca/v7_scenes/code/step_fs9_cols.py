"""実験。観測専用 / READY通知不可 / 売買未使用。手順FS9: FS8 の新しい名前を理由の文と値の列に入れる。答えの列は変えない。
元の表は変えない。入る時刻までの足だけ。勝ち負けは読まない。
python -B step_fs9_cols.py scene(場面の線の名前) | edge(途中から続き) | cols"""
import collections
import gzip
import pickle
import re
import sys
import time
import step_fs8_names as N
C, np, pd, read = N.C, N.np, N.pd, N.read
WD = C.WORK.parent / "fs9"
TYPE = "上昇三角|下降三角|対称三角|上昇ウェッジ|下降ウェッジ"
HEAD = "# 実験。観測専用 / 売買未使用。手順FS9(code/step_fs9_cols.py)。{}勝ち負けは無い。\n"


def save(name, Z, note):
    b = (HEAD.format(note) + Z.to_csv(index=False)).encode()
    (C.TAB / name).write_bytes(gzip.compress(b, mtime=0) if name.endswith(".gz") else b)


def scene():
    """場面の線の呼び名「型の線:上昇三角」の新しい名前。同じ2点の線が FS8 にあればその名前、無ければ場面の時刻で引き直す。"""
    c, d, d2, x = N.setup(); done = pickle.loads((N.WD / "run.pkl").read_bytes())
    sl = pd.concat([C.tab("scene_lines_halfyear"), C.tab("scene_lines_2y_extra")]).drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"]).sort_index()
    rec = []
    for r in c["M"].to_dict("records"):
        i = r["id"]
        if r["形"] != "e2" or i not in x["it"].index: continue
        y = x["it"].loc[i]; q = sl.loc[(y.time_utc, y.side, y.rep_line_id)]
        m = re.search(TYPE, str(q["name"]))
        if not m: continue
        tf = q.tf; xd = d2 if tf == "H1" else d; end = xd.end[tf].astype("datetime64[ns]")
        a, b = (int(np.searchsorted(end, np.datetime64(str(t)[:16], "ns"))) for t in (q.a_t, q.b_t))
        same = lambda k: {a, b} in ({k[1], k[2]}, {k[3], k[4]})
        hit = [v for v in done[i] if "key" in v and v["key"][0] == tf and same(v["key"]) and v["前の名前"].split("(")[0] == m[0]]
        new, src = (hit[0]["新しい名前"], "FS8の同じ線") if hit else ("", "引き直せない")
        if not hit:
            for t in (y.time_utc, q.time_utc):
                p = read.pattern(xd, np.datetime64(str(t)[:16], "ns"), tf)
                if p["name"].split("(")[0] != m[0]: continue
                U, Dn = p["U"], p["Dn"]
                if not ({a, b} == {int(U[0]), int(U[2])} or {a, b} == {int(Dn[0]), int(Dn[2])}): continue
                new, src = N.name_of(r, c, d, d2, tf, U, Dn, m[0])["新しい名前"], "場面の時刻で引き直し"; break
        rec.append(dict(id=i, 組_合わせ=r["組_合わせ"], 足=tf, 前の名前=m[0], 新しい名前=new or m[0], 出どころ=src))
    Z = pd.DataFrame(rec); save("step_fs9_scene_names.csv.gz", Z, "場面の線の呼び名。引き直せない行は前の名前のまま。")
    print("場面の線に型の名前", len(Z), Z.出どころ.value_counts().to_dict(), "名前が変わる", int((Z.前の名前 != Z.新しい名前).sum()))


def edge(budget=40):
    c, d, d2, x = N.setup(); t0 = time.time(); p = WD / "edge.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    M = c["M"].to_dict("records")
    for r in M:
        i = r["id"]
        if i in done: continue
        memo = {}
        for place, old, tf, U, Dn in N.refs(r, c, d, d2, x):
            k = N.key(tf, U, Dn)
            if k in memo or "フラッグ" in old: continue
            o = x["run"].get(i)
            v = dict(H=o["H"], mu=o["mu"], md=o["md"], 新しい名前=o["新しい名前"]) if o and N.key(o["tf"], o["U"], o["Dn"]) == k else N.name_of(r, c, d, d2, tf, U, Dn, old)
            memo[k] = dict(id=i, 型を見る項目=place, 型の足=tf, H=v["H"], mu=v["mu"], md=v["md"], 名前=v["新しい名前"])
        done[i] = list(memo.values())
        if time.time() - t0 > budget: break
    WD.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done)); print(len(done), "/", len(M))
    if len(done) < len(M): return
    G = c["G"]; Z = pd.DataFrame([v for z in done.values() for v in z]); Z = Z[Z.H > 0].copy()
    Z["上の割合"], Z["下の割合"] = Z.mu.abs() / Z.H, Z.md.abs() / Z.H
    band = lambda s: (s >= .08 - 1e-9) & (s <= .12 + 1e-9)
    E = Z[band(Z.上の割合) | band(Z.下の割合)].copy(); E.insert(1, "組_合わせ", [G.at[i, "組_合わせ"] for i in E.id])
    for k in ("上の割合", "下の割合"): E[k] = E[k].map("{:.4f}".format)
    save("step_fs9_edge.csv", E.drop(columns=["H", "mu", "md"]), "上か下の線の動き÷幅が 8〜12% の線。")
    seen = E[E.型を見る項目.str.startswith(("見る型", "場面の型"))]
    print("線", len(Z), "境目の線", len(E), "id", E.id.nunique(), "主の id", E.id[E.組_合わせ == "主"].nunique(), "見る型・場面の型の線の id", seen.id.nunique())


def cols():
    F = C.tab("step_fs6_cols").astype(str); Z = C.tab("step_fs8_names")
    seen = Z[Z.型を見る項目.str.startswith("見る型")].set_index("id"); own = Z[Z.型を見る項目.str.startswith("場面の型")].set_index("id")
    out = F.copy(); TXT = [k for k in F.columns if k.endswith(("_理由", "_根拠"))]
    for j, i in enumerate(F.id):
        if i in seen.index and seen.前の名前[i] != seen.新しい名前[i]:
            for k in TXT: out.at[out.index[j], k] = F.at[F.index[j], k].replace(seen.前の名前[i], seen.新しい名前[i])
    mask = lambda s: re.sub(TYPE, "型", s)
    changed = {k: int((F[k] != out[k]).sum()) for k in F.columns if (F[k] != out[k]).any()}
    other = sum(int((F[k].map(mask) != out[k].map(mask)).sum()) for k in F.columns)
    ans = sum(int((F[k] != out[k]).sum()) for k in F.columns if k not in TXT)
    src = dict(K38_name=("step_dl2d_k38", "K38_name"), K38_型の向き=("step_fb_cols", "K38_型の向き"), K38_入る向きと型の向きが同じ=("step_fb_cols", "K38_入る向きと型の向きが同じ"), K38_dir=("step_ee_marks", "K38_dir"))
    way = C.tab("step_dw7_main").set_index("id").向き
    import step_fb_b as B
    names = out.K38_理由.str.extract(r"^見る型=([^(]+)\(")[0].fillna("")                    # 名前の欄は全部の行で理由の文の型から作る
    assert ((names != "") | out.K38_理由.str.startswith("見る型が無い")).all()
    dr = ["買い" if n in B.UP else "売り" if n in B.DOWN else "" for n in names]; d_ = [way[i] for i in out.id]
    val = dict(K38_name=list(names),
               K38_型の向き=["型が無い" if not n else "なし" if n == "対称三角" else x or f"向きを決めていない型({n})" for n, x in zip(names, dr)],
               K38_入る向きと型の向きが同じ=[("○" if x == w else "×") if x else "向き無し" if n == "対称三角" else "型が無い" if not n else "" for n, x, w in zip(names, dr, d_)],
               K38_dir=[("○" if x == w else "×") if x else "対象外" for x, w in zip(dr, d_)])
    for col, (tab, name) in src.items():
        out[col], out[col + "_前"] = val[col], out.id.map(C.tab(tab).set_index("id")[name]).fillna("")
    # 型の名前の欄が変わった行を分ける: 同じ2本の線の名前替え / 型そのものが違う
    Z2 = Z[Z.型を見る項目.str.startswith(("見る型", "場面の型"))]
    one_line = {i for i, z in Z2.groupby("id") if len(z) == 2 and z.線の番号.nunique() == 1}
    base = out.K38_name_前.str.split("(", regex=False).str[0]; is_line = lambda n: bool(re.fullmatch(TYPE + "|上昇フラッグ|下降フラッグ", n))
    kind = ["同じ" if o == n and o == f else "崩れの注記だけ落ちた" if o == n else "同じ線の名前替え" if is_line(o) and is_line(n) and i in one_line else
            "型の有無が違う" if not o or not n else "型そのものが違う" for i, o, n, f in zip(out.id, base, out.K38_name, out.K38_name_前)]
    G = C.tab("step_dw7_main").set_index("id").組_合わせ; main = [G[i] == "主" for i in out.id]
    for col in src:
        ch = out[col] != out[col + "_前"]
        print(col, "変わる", int(ch.sum()), "主", int((ch & pd.Series(main, index=out.index)).sum()), collections.Counter(k for k, c_ in zip(kind, ch) if c_))
    print("名前の欄と理由の型が違う行", int((out.K38_name != names).sum()), "型の名前の分け", collections.Counter(kind), "主", collections.Counter(k for k, m in zip(kind, main) if m))
    assert list(out.columns[:len(F.columns)]) == list(F.columns) and list(out.id) == list(F.id)
    save("step_fs9_cols.csv.gz", out, "step_fs6_cols の理由の文の型の名前を FS8 の名前にし、値の4列を足した。_前 は元の値。答えの列は変えていない。")
    print("行", len(out), "文の変わった欄", changed, "型の名前以外の違い", other, "理由・根拠以外の列の違い", ans)


if __name__ == "__main__":
    {"scene": scene, "edge": edge, "cols": cols}[sys.argv[1]]()
