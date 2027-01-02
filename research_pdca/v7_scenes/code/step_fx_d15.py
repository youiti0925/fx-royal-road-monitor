"""実験・観測専用。手順FX3: D15(項目ごとに、見て合った絵)の数え直し。勝ち負けは読まない。python3 -B code/step_fx_d15.py
見た記録の読み方・場面の id の取り方・絵を見た時の答えは step_fj_cover.py の前半と、step_fr4_cover.py の FR の絵のマスを同じ物を使う。
足した条件: 絵が今もあり、中身の指紋が PIC_SEEN にある(見た後に描き替わっていない)。DEFECT_LOOK_BY_DESIGNER.csv の場面(id がある物)も入れる。
今の答え = step_fx_defects の --plan の列。数える場面は主の行。出力 tables/step_fx_d15.csv(項目×絵)・step_fx_d15_need.csv(項目ごと)"""
import csv, hashlib, importlib.util, re, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; T = H / "tables"; ROOT = H.parents[1]
CACHE = Path("/tmp/claude-0/s/297670254253/scratchpad/fx3/git")
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def looked(answers):
    src = (H / "code/step_fj_cover.py").read_text(encoding="utf-8"); src = src[:src.index("# ---- 今の決まり")]
    old_v = '"name_match", "eye")'; assert old_v in src; src = src.replace(old_v, '"name_match", "eye", "合うか")')
    fr4 = (H / "code/step_fr4_cover.py").read_text(encoding="utf-8"); extra = fr4[fr4.index("EXTRA = '''") + len("EXTRA = '''"):]; extra = extra[:extra.index("'''")]
    src = src.replace("L = pd.DataFrame(looks, columns=", extra + "\nL = pd.DataFrame(looks, columns=", 1).replace('.drop_duplicates(["item", "id"], keep="last")', "")
    src = src.replace("def git(*a): return subprocess.run", "def _git(*a): return subprocess.run")
    src = src.replace("kids = lambda s:", 'def git(*a):\n    if a[0] != "show": return _git(*a)\n    f = CACHE / hashlib.sha256(repr(a).encode()).hexdigest()[:24]\n    if not f.exists(): f.write_bytes(_git(*a))\n    return f.read_bytes()\nkids = lambda s:', 1)
    has = 'if path("step_ck_items3") is not None:'; assert has in src; src = src.replace(has, "if False:")     # 今の答えは、渡した x の列(つないだ表を直に読まない)
    assert "got = J.build(T)[2]" in src; src = src.replace("got = J.build(T)[2]", "got = GOT")
    g = {"GOT": answers, "CACHE": CACHE, "hashlib": hashlib, "time": time, "csv": csv, "__name__": "fxd15", "__file__": str(H / "code/step_fj_cover.py")}
    exec(compile(src, "step_fj_cover(前半)", "exec"), g)
    return g

def run(x=None, mode="plan"):
    F = load("fxd", H / "code/step_fx_defects.py")
    if x is None: x = F.context(mode)
    ans = {k: x[k].to_dict() for k in x["項目一覧"]}; g = looked(ans)
    pd, L, ITEMS, stem, ID = g["pd"], g["L"], g["ITEMS"], g["stem"], g["ID"]
    main = set(x["main"].index[x["主"]]); ps = load("ps", ROOT / "scripts/pic_seen.py"); seen = ps.load()
    # 絵の名前 -> ファイル(見た記録に道があればそれ、無ければ docs の下で同じ名前)
    path_of, png = {}, {}
    for p in (ROOT / "docs").rglob("*.png"): png.setdefault(p.stem, []).append(str(p.relative_to(ROOT)))
    for f in T.glob("LOOK_*BY_DESIGNER*.csv"):
        name = re.sub(r"^LOOK_(STEP_)?|_BY_DESIGNER.*$", "", f.name)
        for r in csv.reader(f.open(encoding="utf-8")):
            if r and r[0].startswith("docs/"): path_of[name, stem(r[0])] = r[0]
    rows = [(r.item, r.id, r.v, r.t, r.set, r.base, r.then, r.now) for r in L.itertuples()]
    sc = F.rd("step_fx_pic_scenes.csv"); now_t = int(time.time())          # FX の絵: 場面と見せた答えは控えた表から(文からは拾わない)
    rows = [r for r in rows if r[5] not in {stem(v) for v in sc.絵}]
    verdict = {r.picture: r.match for r in F.rd("LOOK_STEP_FX_BY_DESIGNER.csv").itertuples()}
    per = {(r.picture, k): r.match for r in F.rd("DEFECT_LOOK_BY_DESIGNER.csv").itertuples() for k in r.item.split()}
    for z in sc.itertuples():
        v = per.get((z.絵, z.項目), verdict.get(z.絵))
        if v is None or z.項目 not in x["項目一覧"]: continue
        base = stem(z.絵); path_of["FXPIC", base] = z.絵; rows.append((z.項目, z.id, v, now_t, "FXPIC", base, z.見せた答え, x[z.項目].get(z.id, "")))
    # 手順 FY の絵: 1 マスずつの記録(絵・項目・場面・見せた答え・yes/half)。half/no はそのマスだけ落ちる。後の行(描き直し _v2)が勝つ
    fy = F.rd("LOOK_STEP_FY3_BY_DESIGNER.csv"); rows = [r for r in rows if r[5] not in {stem(v) for v in fy.picture}]
    for z in fy.itertuples():
        if z.item not in x["項目一覧"]: continue
        base = stem(z.picture); path_of["FY3", base] = z.picture; rows.append((z.item, z.id, z.match, now_t, "FY3", base, z.answer, x[z.item].get(z.id, "")))
    D = pd.DataFrame(rows, columns=["item", "id", "v", "t", "set", "base", "then", "now"]).sort_values("t", kind="stable")
    # 見た時の答えの読み違い(絵に前の答えも書いてある)は控えで直す。絵と見た記録(LOOK_*)は触らない
    for z in F.rd("step_fx_seen_fix.csv").itertuples():
        hit = (D.base == stem(z.絵)) & (D["item"] == z.項目) & (D.id == z.id)
        assert hit.any(), ("step_fx_seen_fix の行が記録に無い", z.絵, z.id)
        D.loc[hit, "then"] = z.見た時の答え
    def file_ok(s, b):
        cands = [path_of[s, b]] if (s, b) in path_of else png.get(b, [])
        if len(cands) != 1: return ("", "絵が無い" if not cands else "同じ名前の絵が複数")
        p = ROOT / cands[0]
        if not p.exists(): return (cands[0], "絵が無い")
        return (cands[0], "" if ps.sha(p) in seen.get(cands[0], ()) else "指紋が今の絵と違う/無い")
    cache = {}
    D["pic"], D["why"] = zip(*[cache.setdefault((s, b), file_ok(s, b)) for s, b in zip(D.set, D.base)])
    D["主"] = D.id.isin(main); D["same"] = (D["then"] == D["now"]) & D["now"].isin(["○", "×"])
    D["合う"] = (D.v == "yes") & (D.why == "") & D.same; D["good"] = D["合う"] & D.主
    newest = D.drop_duplicates(["item", "id"], keep="last"); bad_later = set(zip(newest.item[newest.v != "yes"], newest.id[newest.v != "yes"]))
    D.loc[[(k, i) in bad_later for k, i in zip(D["item"], D.id)], ["good", "合う"]] = False
    out = []
    for (k, p), q in D[(D.v == "yes") & (D.why == "") & D.主].groupby(["item", "pic"], sort=True):
        w = q[q.good].drop_duplicates("id"); src_ = "1 マスずつの記録(FY)" if q.set.iloc[0] == "FY3" else "見た時の列(git の昔の表か絵の一覧の表)" if q.set.iloc[0] not in ("FXPIC", "FR") else "絵を描いた時の控え(step_fx_pic_scenes)" if q.set.iloc[0] == "FXPIC" else "絵のマスで写した答え"
        out.append(dict(項目=k, 絵=p, **{"○の場面の数": int((w.now == "○").sum()), "×の場面の数": int((w.now == "×").sum())},
                        いつの列の絵か=time.strftime("%m-%d %H:%M UTC", time.gmtime(int(q.t.max()))) + " の記録・" + src_, 今の主の答えと同じか=f"{int(q.drop_duplicates('id').same.sum())}/{q.id.nunique()}"))
    pd.DataFrame(out).to_csv(T / "step_fx_d15.csv", index=False)
    D[D.good][["item", "id", "now"]].drop_duplicates(["item", "id"]).to_csv(T / "step_fx_d15_seen.csv", index=False)
    # 見直しが要る絵: yes と書いた絵の場面で、見た時の答えと今の答え(--check ではつないだ後の表)が違う物。場面ごとに一番新しい記録
    seen_rows = D[(D.v == "yes") & (D.why == "") & D.主].drop_duplicates(["item", "id", "pic"], keep="last")
    last = seen_rows.drop_duplicates(["item", "id"], keep="last"); ch = last[(last["then"] != "") & (last["then"] != last.now)]
    ch[["pic", "id", "item", "then", "now"]].set_axis(["絵", "id", "項目", "見た時の答え", "今の答え"], axis=1).sort_values(["絵", "id"]).to_csv(T / f"step_fx_recheck_{x.get('mode', 'plan')}.csv", index=False)
    need = []
    for k in ITEMS:
        w = D[(D["item"] == k) & D.good].drop_duplicates("id", keep="last"); v = x[k][x["主"]]; r = dict(項目=k)
        for a in ("○", "×"): r["主の" + a] = int((v == a).sum()); r["見た" + a] = int((w.now == a).sum()); r["足りない" + a] = max(0, min(2, r["主の" + a]) - r["見た" + a])
        o = D[(D["item"] == k) & D["合う"] & ~D.主].drop_duplicates("id", keep="last"); u = x[k][~x["主"]]
        for a in ("○", "×"): r["主の外の" + a] = int((u == a).sum()); r["外の見た" + a] = int((o.now == a).sum())
        need.append(r)
    N = pd.DataFrame(need)
    # つないだ表で数えた回だけ、その表の指紋を書く(step_fn_docs は指紋が違う物を読まない)
    N["表の指紋"] = ps.sha(T / "step_ck_items3.csv.gz") if x.get("mode") == "check" else ""; N["足りない計"] = N["足りない○"] + N["足りない×"]; N.to_csv(T / "step_fx_d15_need.csv", index=False)
    drop = D[(D.v == "yes") & D.主].drop_duplicates(["set", "base"])
    return N, dict(見直しの場面=len(ch), 見直しの絵=int(ch.pic.nunique()), 見た時の答えが分からない場面=int((last["then"] == "").sum()), 絵の行=len(out), yesの絵=len(drop), 指紋などで落ちた絵=int((drop.why != "").sum()), 理由=drop.why[drop.why != ""].value_counts().to_dict())

if __name__ == "__main__":
    N, info = run(mode="check" if "--check" in sys.argv else "plan"); short = N[N.足りない計 > 0]
    print(info); print("足りない項目", len(short), "/", len(N), "足りない場面", int(N.足りない計.sum()))
    for r in short.to_dict("records"): print(r["項目"] + ":○" + str(r["足りない○"]) + "×" + str(r["足りない×"]), end=" ")
    print()
